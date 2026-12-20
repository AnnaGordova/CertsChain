from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import services
from ..database import get_db
from ..models import ISSUED, Certificate, Student
from ..schemas import CertificateDetail, CertificateShort
from ..security import current_student

router = APIRouter(prefix="/api/student", tags=["student"])


@router.get("/me")
def me(student: Student = Depends(current_student)):
    return {"full_name": student.full_name, "email": student.email}


@router.get("/certificates", response_model=list[CertificateShort])
def list_certificates(course: str | None = None, date_from: date | None = None, date_to: date | None = None,
                      student: Student = Depends(current_student), db: Session = Depends(get_db)):
    certs = services.search_certificates(db, student_hash_value=student.student_hash,
                                         course=course, date_from=date_from, date_to=date_to,
                                         only_issued=True)  
    return [services.to_short(c) for c in certs]


@router.get("/certificates/{cert_id}", response_model=CertificateDetail)
def get_certificate(cert_id: int, student: Student = Depends(current_student), db: Session = Depends(get_db)):
    cert = db.get(Certificate, cert_id)
    if cert is None or cert.student_hash != student.student_hash or cert.status != ISSUED:
        raise HTTPException(404, "Сертификат не найден")
    return services.to_detail(cert)
