from sqlalchemy import select
from sqlalchemy.orm import Session

from .blockchain.hashing import student_hash
from .companies import COMPANIES
from .config import settings
from .models import CompanyRep, Student
from .security import hash_password

DEMO_STUDENT = {"email": "ivanov@example.com", "full_name": "Иванов Иван Иванович", "password": "student123"}


def seed(db: Session) -> None:
    for code in COMPANIES:
        login = settings.company_value(code, "rep_login")
        if not db.scalar(select(CompanyRep).where(CompanyRep.login == login)):
            db.add(CompanyRep(login=login, company_code=code,
                              password_hash=hash_password(settings.company_value(code, "rep_password"))))

    if not db.scalar(select(Student).where(Student.email == DEMO_STUDENT["email"])):
        db.add(Student(email=DEMO_STUDENT["email"], full_name=DEMO_STUDENT["full_name"],
                       password_hash=hash_password(DEMO_STUDENT["password"]),
                       student_hash=student_hash(DEMO_STUDENT["email"])))
    db.commit()
