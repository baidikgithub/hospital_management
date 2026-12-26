from datetime import date, datetime
from enum import StrEnum
from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints, field_validator

from ..patients.service import name_key, normalize_phone
from .models import Status


class Source(StrEnum):
    KIOSK = "kiosk"
    PHONE = "phone"


class RegisterIn(BaseModel):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=80)]
    phone: str = Field(max_length=25, examples=["+91 98765 43210"])
    department_id: int
    source: Source = Source.PHONE

    @field_validator("name")
    @classmethod
    def name_has_letters(cls, value: str) -> str:
        if not any(ch.isalpha() for ch in name_key(value)):
            raise ValueError("Enter the patient's name.")
        return value

    @field_validator("phone")
    @classmethod
    def valid_phone(cls, value: str) -> str:
        return normalize_phone(value)


class TokenOut(BaseModel):
    """What a patient sees about their own token."""

    access_code: str
    label: str
    department_id: int
    department_name: str
    service_date: date
    status: Status
    expired: bool = Field(description="True once the token's day is over")
    counter: str | None
    call_count: int
    created_at: datetime
    called_at: datetime | None
    people_ahead: int | None = Field(description="Only while waiting")
    estimated_wait_minutes: int | None = Field(description="Only while waiting")


class RegisterOut(BaseModel):
    outcome: str = Field(
        description="`created`: new token. `existing`: the patient already had an open token here "
        "today and gets that one. `rejoined`: they had missed their call and are back in the queue."
    )
    token: TokenOut
