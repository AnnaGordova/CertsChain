from dataclasses import dataclass, field
from typing import Any

from fastapi import HTTPException


@dataclass(frozen=True)
class Field:
    key: str
    label: str
    type: str
    min: int | None = None
    max: int | None = None
    options: list[str] = field(default_factory=list)
    personal: bool = False


@dataclass(frozen=True)
class Company:
    code: str
    title: str
    description: str
    contract_name: str
    fields: list[Field]


COMPANIES: dict[str, Company] = {
    "codecamp": Company(
        code="codecamp",
        title="CodeCamp",
        description="Школа программирования",
        contract_name="CodeCampCertificates",
        fields=[
            Field("duration_hours", "Длительность, часов", "int", min=1, max=65535),
            Field("score", "Итоговый балл (0–100)", "int", min=0, max=100),
            Field("tech_stack", "Стек технологий", "str"),
        ],
    ),
    "linguapro": Company(
        code="linguapro",
        title="LinguaPro",
        description="Языковая онлайн-школа",
        contract_name="LinguaProCertificates",
        fields=[
            Field("language", "Язык", "str"),
            Field("level", "Уровень (CEFR)", "select", options=["A1", "A2", "B1", "B2", "C1", "C2"]),
            Field("duration_hours", "Длительность, часов", "int", min=1, max=65535),
        ],
    ),
    "bizschool": Company(
        code="bizschool",
        title="BizSchool",
        description="Бизнес-школа",
        contract_name="BizSchoolCertificates",
        fields=[
            Field("modules_completed", "Пройдено модулей", "int", min=1, max=255),
            Field("with_honors", "С отличием", "bool"),
            Field("supervisor_name", "ФИО руководителя программы", "str", personal=True),
        ],
    ),
}


def get_company(code: str) -> Company:
    if code not in COMPANIES:
        raise HTTPException(404, "Неизвестная компания")
    return COMPANIES[code]


def validate_fields(company: Company, raw: dict[str, Any]) -> dict[str, Any]:
    """Проверяет и приводит типы параметров формы компании. Лишние ключи отбрасываются."""
    clean: dict[str, Any] = {}
    for f in company.fields:
        value = raw.get(f.key)
        if f.type == "bool":
            clean[f.key] = bool(value)
            continue
        if value is None or (isinstance(value, str) and not value.strip()):
            raise HTTPException(422, f"Поле «{f.label}» обязательно")
        if f.type == "int":
            try:
                value = int(value)
            except (TypeError, ValueError):
                raise HTTPException(422, f"Поле «{f.label}» должно быть числом")
            if (f.min is not None and value < f.min) or (f.max is not None and value > f.max):
                raise HTTPException(422, f"Поле «{f.label}»: допустимо от {f.min} до {f.max}")
        else:
            value = str(value).strip()
            if f.type == "select" and value not in f.options:
                raise HTTPException(422, f"Поле «{f.label}»: недопустимое значение")
        clean[f.key] = value
    return clean


def schema(company: Company) -> dict:
    """Описание формы для фронтенда."""
    return {
        "code": company.code,
        "title": company.title,
        "description": company.description,
        "fields": [
            {"key": f.key, "label": f.label, "type": f.type, "min": f.min, "max": f.max,
             "options": f.options, "personal": f.personal}
            for f in company.fields
        ],
    }
