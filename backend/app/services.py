from datetime import date, datetime, timedelta, timezone
from typing import Any

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .blockchain import chain
from .blockchain.client import to_bytes32
from .blockchain.hashing import certificate_hash, new_salt, personal_field_hash, student_hash
from .companies import COMPANIES, Company, get_company, validate_fields
from .models import ISSUED, PENDING, Certificate, CompanyRep, iso_utc, utcnow
from .schemas import (BlockchainInfo, CertificateDetail, CertificateShort, IssueRequest, LabeledValue, TxRequest,
                      VerificationCheck)


# ------------------------------------------------------------------ выдача
def _chain_args(company: Company, fields: dict[str, Any], salt: str) -> list[Any]:
    args = []
    for f in company.fields:
        value = fields[f.key]
        args.append(to_bytes32(personal_field_hash(value, salt)) if f.personal else value)
    return args


def prepare_issue(db: Session, rep: CompanyRep, req: IssueRequest) -> Certificate:
    company = get_company(rep.company_code)
    fields = validate_fields(company, req.fields)
    full_name = " ".join(req.student_full_name.split())
    email = req.student_email.strip().lower()
    course = req.course_name.strip()
    salt = new_salt()
    issued_at = utcnow()

    s_hash = student_hash(email)
    c_hash = certificate_hash(company_code=company.code, student_full_name=full_name, student_email=email,
                              course_name=course, fields=fields, issued_at=iso_utc(issued_at), salt=salt)

    cert = Certificate(
        company_code=company.code, status=PENDING,
        student_full_name=full_name, student_email=email, student_hash=s_hash,
        course_name=course, fields=fields, salt=salt, cert_hash=c_hash,
        issued_at=issued_at, issued_by=rep.id,
        search_course=course.lower(), search_last_name=full_name.split()[0].lower(),
    )
    db.add(cert)
    db.commit()
    return cert


def issue_tx(cert: Certificate) -> TxRequest:
    if cert.status != PENDING:
        raise HTTPException(409, "Сертификат уже записан в блокчейн")
    company = get_company(cert.company_code)
    return TxRequest(**chain.issue_tx(company.code, cert.cert_hash, cert.student_hash, cert.course_name,
                                      _chain_args(company, cert.fields, cert.salt)))


def confirm_issue(db: Session, cert: Certificate, tx_hash: str) -> Certificate:
    if cert.status != PENDING:
        raise HTTPException(409, "Сертификат уже подтверждён")
    cert.onchain_id = chain.find_issued(cert.company_code, tx_hash, cert.cert_hash)
    cert.tx_hash = tx_hash
    cert.status = ISSUED
    db.commit()
    return cert


def search_certificates(db: Session, *, student_hash_value: str | None = None, company_code: str | None = None,
                        course: str | None = None, last_name: str | None = None,
                        date_from: date | None = None, date_to: date | None = None,
                        only_issued: bool = False) -> list[Certificate]:
    q = select(Certificate)
    if only_issued:
        q = q.where(Certificate.status == ISSUED)
    if student_hash_value:
        q = q.where(Certificate.student_hash == student_hash_value)
    if company_code:
        q = q.where(Certificate.company_code == company_code)
    if course:
        q = q.where(Certificate.search_course.contains(course.strip().lower(), autoescape=True))
    if last_name:
        q = q.where(Certificate.search_last_name.startswith(last_name.strip().lower(), autoescape=True))
    if date_from:
        q = q.where(Certificate.issued_at >= datetime.combine(date_from, datetime.min.time()))
    if date_to:
        q = q.where(Certificate.issued_at < datetime.combine(date_to + timedelta(days=1), datetime.min.time()))
    return list(db.scalars(q.order_by(Certificate.issued_at.desc(), Certificate.id.desc())))


def to_short(cert: Certificate) -> CertificateShort:
    return CertificateShort(
        id=cert.id, status=cert.status, company_code=cert.company_code, company_title=COMPANIES[cert.company_code].title,
        course_name=cert.course_name, student_full_name=cert.student_full_name, issued_at=cert.issued_at,
    )


def _fmt(value: Any) -> Any:
    if isinstance(value, bool):
        return "Да" if value else "Нет"
    if isinstance(value, (bytes, bytearray)):
        return "0x" + bytes(value).hex()
    return value


def _verify(cert: Certificate, company: Company) -> BlockchainInfo:
    contract_address = chain.contract_address(company.code)
    info = BlockchainInfo(
        verified=False, cert_hash=cert.cert_hash, student_hash=cert.student_hash, tx_hash=cert.tx_hash,
        tx_url=chain.tx_url(cert.tx_hash), contract_address=contract_address,
        contract_url=chain.address_url(contract_address), onchain_id=cert.onchain_id,
    )
    checks: list[VerificationCheck] = []

    recomputed = certificate_hash(company_code=cert.company_code, student_full_name=cert.student_full_name,
                                  student_email=cert.student_email, course_name=cert.course_name,
                                  fields=cert.fields, issued_at=iso_utc(cert.issued_at), salt=cert.salt)
    checks.append(VerificationCheck(name="Данные сертификата соответствуют хэшу", ok=recomputed == cert.cert_hash))

    if cert.status == PENDING:
        info.checks = checks
        info.error = "Сертификат ещё не подписан школой и не записан в блокчейн"
        return info

    try:
        reg = chain.registry_verify(cert.cert_hash)
        checks.append(VerificationCheck(name="Хэш найден в общем реестре", ok=reg["exists"]))
        checks.append(VerificationCheck(
            name=f"Выдан контрактом {company.title}",
            ok=reg["exists"] and reg["issuer"] == contract_address and reg["local_id"] == cert.onchain_id))

        onchain = chain.read_certificate(company.code, cert.onchain_id)
        expected = _chain_args(company, cert.fields, cert.salt)
        actual_fields = list(onchain[3:3 + len(company.fields)])
        checks.append(VerificationCheck(
            name="Запись в контракте компании совпадает",
            ok=("0x" + bytes(onchain[0]).hex() == cert.cert_hash
                and "0x" + bytes(onchain[1]).hex() == cert.student_hash
                and onchain[2] == cert.course_name
                and actual_fields == expected)))

        info.onchain_issued_at = datetime.fromtimestamp(onchain[-1], tz=timezone.utc).replace(tzinfo=None)
        info.onchain_data = [LabeledValue(label="Курс", value=onchain[2])] + [
            LabeledValue(label=f.label + (" (хэш)" if f.personal else ""), value=_fmt(v))
            for f, v in zip(company.fields, actual_fields)
        ]
    except Exception as exc:  # RPC недоступен, контракт не настроен и т.п.
        info.error = f"Не удалось обратиться к блокчейну: {exc}"

    info.checks = checks
    info.verified = info.error is None and all(c.ok for c in checks)
    return info


def to_detail(cert: Certificate) -> CertificateDetail:
    company = COMPANIES[cert.company_code]
    return CertificateDetail(
        **to_short(cert).model_dump(),
        company_description=company.description,
        student_email=cert.student_email,
        fields=[LabeledValue(label=f.label, value=_fmt(cert.fields.get(f.key))) for f in company.fields],
        blockchain=_verify(cert, company),
    )
