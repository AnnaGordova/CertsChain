from datetime import datetime
from typing import Any

from pydantic import BaseModel, EmailStr, Field


class StudentRegister(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=6, max_length=128)


class StudentLogin(BaseModel):
    email: EmailStr
    password: str


class CompanyLogin(BaseModel):
    login: str
    password: str


class TokenOut(BaseModel):
    access_token: str
    role: str          
    display_name: str  


class IssueRequest(BaseModel):
    student_full_name: str = Field(min_length=3, max_length=255, description="Фамилия Имя Отчество")
    student_email: EmailStr
    course_name: str = Field(min_length=2, max_length=255)
    fields: dict[str, Any] = Field(default_factory=dict, description="Параметры формы компании")


class CertificateShort(BaseModel):
    id: int
    company_code: str
    company_title: str
    course_name: str
    student_full_name: str
    issued_at: datetime


class LabeledValue(BaseModel):
    label: str
    value: Any


class VerificationCheck(BaseModel):
    name: str
    ok: bool


class BlockchainInfo(BaseModel):
    verified: bool
    error: str | None = None
    checks: list[VerificationCheck] = []
    cert_hash: str
    student_hash: str
    tx_hash: str
    tx_url: str | None = None
    contract_address: str | None = None
    contract_url: str | None = None
    onchain_id: int
    onchain_issued_at: datetime | None = None
    onchain_data: list[LabeledValue] = []


class CertificateDetail(CertificateShort):
    company_description: str
    student_email: str
    fields: list[LabeledValue]
    blockchain: BlockchainInfo
