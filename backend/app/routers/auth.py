from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..blockchain.hashing import student_hash
from ..companies import COMPANIES
from ..database import get_db
from ..models import CompanyRep, Student
from ..schemas import CompanyLogin, StudentLogin, StudentRegister, TokenOut
from ..security import create_token, hash_password, verify_password

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/student/register", response_model=TokenOut)
def student_register(data: StudentRegister, db: Session = Depends(get_db)):
    email = data.email.strip().lower()
    if db.scalar(select(Student).where(Student.email == email)):
        raise HTTPException(409, "Пользователь с таким email уже существует")
    student = Student(email=email, full_name=" ".join(data.full_name.split()),
                      password_hash=hash_password(data.password), student_hash=student_hash(email))
    db.add(student)
    db.commit()
    return TokenOut(access_token=create_token(student.id, "student"), role="student",
                    display_name=student.full_name)


@router.post("/student/login", response_model=TokenOut)
def student_login(data: StudentLogin, db: Session = Depends(get_db)):
    student = db.scalar(select(Student).where(Student.email == data.email.strip().lower()))
    if not student or not verify_password(data.password, student.password_hash):
        raise HTTPException(401, "Неверный email или пароль")
    return TokenOut(access_token=create_token(student.id, "student"), role="student",
                    display_name=student.full_name)


@router.post("/company/login", response_model=TokenOut)
def company_login(data: CompanyLogin, db: Session = Depends(get_db)):
    rep = db.scalar(select(CompanyRep).where(CompanyRep.login == data.login.strip()))
    if not rep or not verify_password(data.password, rep.password_hash):
        raise HTTPException(401, "Неверный логин или пароль")
    return TokenOut(access_token=create_token(rep.id, "company"), role="company",
                    display_name=COMPANIES[rep.company_code].title)
