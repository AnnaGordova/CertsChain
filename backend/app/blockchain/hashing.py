import json
import secrets
from typing import Any

from web3 import Web3

from ..config import settings


def keccak_text(text: str) -> str:
    return Web3.keccak(text=text).to_0x_hex()


def new_salt() -> str:
    return secrets.token_hex(16)


def student_hash(email: str) -> str:
    return keccak_text(f"{email.strip().lower()}:{settings.student_hash_pepper}")


def personal_field_hash(value: str, salt: str) -> str:
    return keccak_text(f"{value.strip()}:{salt}")


def certificate_hash(
    *,
    company_code: str,
    student_full_name: str,
    student_email: str,
    course_name: str,
    fields: dict[str, Any],
    issued_at: str,
    salt: str,
) -> str:
    payload = {
        "company": company_code,
        "student_full_name": student_full_name.strip(),
        "student_email": student_email.strip().lower(),
        "course_name": course_name.strip(),
        "fields": fields,
        "issued_at": issued_at,
        "salt": salt,
    }
    canonical = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return keccak_text(canonical)
