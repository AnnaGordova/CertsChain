from datetime import datetime, timezone

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None, microsecond=0)


def iso_utc(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


class Student(Base):
    __tablename__ = "students"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String(255))
    password_hash: Mapped[str] = mapped_column(String(255))
    student_hash: Mapped[str] = mapped_column(String(66), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class CompanyRep(Base):
    __tablename__ = "company_reps"

    id: Mapped[int] = mapped_column(primary_key=True)
    login: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    company_code: Mapped[str] = mapped_column(String(32))


# статусы сертификатов
PENDING = "pending"  #  ждет подписи в метамаск
ISSUED = "issued"    # записан в блокчейн


class Certificate(Base):

    __tablename__ = "certificates"

    id: Mapped[int] = mapped_column(primary_key=True)
    company_code: Mapped[str] = mapped_column(String(32), index=True)
    status: Mapped[str] = mapped_column(String(16), default=PENDING, index=True)
    onchain_id: Mapped[int | None] = mapped_column(Integer, nullable=True) 

    student_full_name: Mapped[str] = mapped_column(String(255))
    student_email: Mapped[str] = mapped_column(String(255))
    student_hash: Mapped[str] = mapped_column(String(66), index=True)
    course_name: Mapped[str] = mapped_column(String(255))
    fields: Mapped[dict] = mapped_column(JSON)

    salt: Mapped[str] = mapped_column(String(64))
    cert_hash: Mapped[str] = mapped_column(String(66), unique=True)
    tx_hash: Mapped[str | None] = mapped_column(String(66), nullable=True)
    issued_at: Mapped[datetime] = mapped_column(DateTime, index=True)
    issued_by: Mapped[int] = mapped_column(ForeignKey("company_reps.id"))

    search_course: Mapped[str] = mapped_column(String(255), index=True)
    search_last_name: Mapped[str] = mapped_column(String(255), index=True)
