from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import services
from ..companies import get_company, schema
from ..database import get_db
from ..models import Certificate, CompanyRep
from ..schemas import CertificateDetail, CertificateShort, IssueRequest
from ..security import current_rep

router = APIRouter(prefix="/api/company", tags=["company"])


@router.get("/schema")
def company_schema(rep: CompanyRep = Depends(current_rep)):
    return schema(get_company(rep.company_code))


@router.get("/certificates", response_model=list[CertificateShort])
def list_certificates(course: str | None = None, last_name: str | None = None,
                      date_from: date | None = None, date_to: date | None = None,
                      rep: CompanyRep = Depends(current_rep), db: Session = Depends(get_db)):
    certs = services.search_certificates(db, company_code=rep.company_code, course=course,
                                         last_name=last_name, date_from=date_from, date_to=date_to)
    return [services.to_short(c) for c in certs]


@router.get("/certificates/{cert_id}", response_model=CertificateDetail)
def get_certificate(cert_id: int, rep: CompanyRep = Depends(current_rep), db: Session = Depends(get_db)):
    cert = db.get(Certificate, cert_id)
    if cert is None or cert.company_code != rep.company_code:
        raise HTTPException(404, "Сертификат не найден")
    return services.to_detail(cert)


@router.post("/certificates", response_model=CertificateDetail, status_code=201)
def issue_certificate(data: IssueRequest, rep: CompanyRep = Depends(current_rep), db: Session = Depends(get_db)):
    cert = services.issue_certificate(db, rep, data)
    return services.to_detail(cert)
