from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import services
from ..blockchain import chain
from ..config import settings
from ..companies import get_company, schema
from ..database import get_db
from ..models import PENDING, Certificate, CompanyRep
from ..schemas import CertificateDetail, CertificateShort, IssuePrepared, IssueRequest, TxHash, TxRequest
from ..security import current_rep

router = APIRouter(prefix="/api/company", tags=["company"])


@router.get("/schema")
def company_schema(rep: CompanyRep = Depends(current_rep)):
    # wallet — владелец контракта школы: фронтенд заранее проверит, что он выбран в MetaMask
    return {**schema(get_company(rep.company_code)), "wallet": chain.owner(rep.company_code),
            "chain_id": settings.chain_id}


@router.get("/certificates", response_model=list[CertificateShort])
def list_certificates(course: str | None = None, last_name: str | None = None,
                      date_from: date | None = None, date_to: date | None = None,
                      rep: CompanyRep = Depends(current_rep), db: Session = Depends(get_db)):
    certs = services.search_certificates(db, company_code=rep.company_code, course=course,
                                         last_name=last_name, date_from=date_from, date_to=date_to)
    return [services.to_short(c) for c in certs]


def _own(db: Session, cert_id: int, rep: CompanyRep) -> Certificate:
    cert = db.get(Certificate, cert_id)
    if cert is None or cert.company_code != rep.company_code:
        raise HTTPException(404, "Сертификат не найден")
    return cert


@router.get("/certificates/{cert_id}", response_model=CertificateDetail)
def get_certificate(cert_id: int, rep: CompanyRep = Depends(current_rep), db: Session = Depends(get_db)):
    return services.to_detail(_own(db, cert_id, rep))


@router.post("/certificates", response_model=IssuePrepared, status_code=201)
def issue_certificate(data: IssueRequest, rep: CompanyRep = Depends(current_rep), db: Session = Depends(get_db)):
    cert = services.prepare_issue(db, rep, data)
    return IssuePrepared(certificate_id=cert.id, tx=services.issue_tx(cert))


@router.get("/certificates/{cert_id}/issue-tx", response_model=TxRequest)
def issue_tx(cert_id: int, rep: CompanyRep = Depends(current_rep), db: Session = Depends(get_db)):
    return services.issue_tx(_own(db, cert_id, rep))


@router.post("/certificates/{cert_id}/confirm", response_model=CertificateDetail)
def confirm_issue(cert_id: int, data: TxHash, rep: CompanyRep = Depends(current_rep), db: Session = Depends(get_db)):
    cert = services.confirm_issue(db, _own(db, cert_id, rep), data.tx_hash)
    return services.to_detail(cert)


@router.delete("/certificates/{cert_id}", status_code=204)
def delete_draft(cert_id: int, rep: CompanyRep = Depends(current_rep), db: Session = Depends(get_db)):
    cert = _own(db, cert_id, rep)
    if cert.status != PENDING:
        raise HTTPException(409, "Выданный сертификат удалить нельзя")
    db.delete(cert)
    db.commit()
