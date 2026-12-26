import re

from sqlalchemy.dialects import postgresql, sqlite
from sqlalchemy.orm import Session

from .models import Patient


def normalize_phone(raw: str) -> str:
    """Digits only. Raises ValueError when it cannot be a phone number."""
    if not re.fullmatch(r"[\d\s()+.\-]+", raw):
        raise ValueError("Enter a valid phone number.")
    digits = re.sub(r"[^0-9]", "", raw)
    if not 7 <= len(digits) <= 15:
        raise ValueError("Enter a valid phone number.")
    return digits


def phone_key(digits: str) -> str:
    """The last 10 digits, so +91 98765 43210, 098765 43210 and 9876543210 all match."""
    return digits[-10:]


def name_key(name: str) -> str:
    """Ignores case, spacing and punctuation: "R. Kumar" equals "r  kumar"."""
    words = "".join(ch if ch.isalnum() or not ch.isascii() else " " for ch in name.casefold())
    return " ".join(words.split())


def get_or_create_patient(db: Session, name: str, phone: str) -> Patient:
    """One statement, so two departments registering the same new person cannot collide."""
    digits = normalize_phone(phone)
    insert = postgresql.insert if db.get_bind().dialect.name == "postgresql" else sqlite.insert
    statement = insert(Patient).values(
        name=" ".join(name.split()),
        phone=digits,
        phone_key=phone_key(digits),
        name_key=name_key(name),
    )
    return db.scalar(
        statement.on_conflict_do_update(
            index_elements=[Patient.phone_key, Patient.name_key],
            set_={"phone_key": statement.excluded.phone_key},  # no change; returns the row
        ).returning(Patient)
    )
