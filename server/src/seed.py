"""Create starter departments and accounts: python -m src.seed

Reads ADMIN_PASSWORD and STAFF_PASSWORD from the environment or server/.env.
Safe to run again; anything that already exists is left alone.
"""

import os

from sqlalchemy import select

from .config.database import Database
from .config.settings import settings
from .modules.departments.models import Department
from .modules.users.models import Role, User
from .modules.users.service import hash_password

DEPARTMENTS = [
    ("GEN", "General Medicine", 8),
    ("CAR", "Cardiology", 15),
    ("ORT", "Orthopaedics", 12),
    ("PED", "Paediatrics", 10),
    ("ENT", "Ear, Nose & Throat", 10),
]


def seed(database: Database, admin_password: str, staff_password: str) -> None:
    database.create_tables()
    with database.write_session() as db:
        for code, name, minutes in DEPARTMENTS:
            if not db.scalar(select(Department.id).where(Department.code == code)):
                db.add(Department(code=code, name=name, default_service_minutes=minutes))
        for username, full_name, role, password in (
            ("admin", "OPD Administrator", Role.ADMIN, admin_password),
            ("staff", "Front Desk", Role.STAFF, staff_password),
        ):
            if db.scalar(select(User.id).where(User.username == username)):
                print(f"{username}: already exists, unchanged")
                continue
            db.add(
                User(
                    username=username,
                    full_name=full_name,
                    role=role.value,
                    password_hash=hash_password(password),
                )
            )
            print(f"{username}: created")
        db.commit()


def _required(name: str) -> str:
    value = os.getenv(name, "")
    if len(value) < 8:
        raise SystemExit(f"Set {name} in server/.env first (at least 8 characters).")
    return value


if __name__ == "__main__":
    seed(
        Database(settings.database_url),
        _required("ADMIN_PASSWORD"),
        _required("STAFF_PASSWORD"),
    )
