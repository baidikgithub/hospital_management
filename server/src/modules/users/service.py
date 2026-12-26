"""Accounts, passwords and sign-in sessions."""

import hashlib
import hmac
import secrets
from datetime import datetime, timedelta

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from ...config.settings import settings
from ...shared import clock
from ...shared.errors import Conflict, NotFound, Unauthorized
from ..departments.models import Department
from .models import User, UserSession
from .schemas import UserCreate, UserUpdate

_SCRYPT = {"n": 2**14, "r": 8, "p": 1}


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    return f"{salt.hex()}${hashlib.scrypt(password.encode(), salt=salt, **_SCRYPT).hex()}"


def verify_password(password: str, stored: str) -> bool:
    salt, expected = stored.split("$")
    actual = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), **_SCRYPT)
    return hmac.compare_digest(actual, bytes.fromhex(expected))


# Checked when the username is unknown, so both failures take the same time.
_DUMMY_HASH = hash_password(secrets.token_hex(16))


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def login(db: Session, username: str, password: str) -> tuple[str, datetime, User]:
    user = db.scalar(select(User).where(User.username == username.strip().lower()))
    password_ok = verify_password(password, user.password_hash if user else _DUMMY_HASH)
    if not user or not password_ok or not user.active:
        raise Unauthorized("bad_credentials", "Wrong username or password.")

    now = clock.now()
    db.execute(delete(UserSession).where(UserSession.expires_at <= now))
    token = secrets.token_urlsafe(32)
    expires_at = now + timedelta(hours=settings.session_hours)
    db.add(UserSession(token_hash=_hash_token(token), user_id=user.id, expires_at=expires_at))
    db.flush()
    return token, expires_at, user


def logout(db: Session, token: str) -> None:
    db.execute(delete(UserSession).where(UserSession.token_hash == _hash_token(token)))


def user_for_session(db: Session, token: str) -> User:
    user = db.scalar(
        select(User)
        .join(UserSession, UserSession.user_id == User.id)
        .where(
            UserSession.token_hash == _hash_token(token),
            UserSession.expires_at > clock.now(),
            User.active,
        )
    )
    if user is None:
        raise Unauthorized("session_expired", "Your session has ended. Sign in again.")
    return user


def list_users(db: Session) -> list[User]:
    return list(db.scalars(select(User).order_by(User.full_name)))


def _check_department(db: Session, department_id: int | None) -> None:
    if department_id is not None and db.get(Department, department_id) is None:
        raise NotFound("department_not_found", "That department does not exist.")


def create_user(db: Session, data: UserCreate) -> User:
    _check_department(db, data.department_id)
    if db.scalar(select(User.id).where(User.username == data.username)):
        raise Conflict("username_taken", f"The username “{data.username}” is already in use.")
    user = User(
        username=data.username,
        full_name=data.full_name,
        password_hash=hash_password(data.password),
        role=data.role.value,
        department_id=data.department_id,
        active=True,
    )
    db.add(user)
    db.flush()
    return user


def update_user(db: Session, user_id: int, data: UserUpdate, acting_user_id: int) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise NotFound("user_not_found", "That account does not exist.")
    if data.active is False and user.id == acting_user_id:
        raise Conflict("cannot_disable_self", "You cannot disable your own account.")

    if "department_id" in data.model_fields_set:
        _check_department(db, data.department_id)
        user.department_id = data.department_id
    if data.full_name is not None:
        user.full_name = data.full_name
    if data.active is not None:
        user.active = data.active
    if data.password is not None:
        user.password_hash = hash_password(data.password)
    if data.active is False or data.password is not None:
        # Sign the account out everywhere.
        db.execute(delete(UserSession).where(UserSession.user_id == user.id))
    db.flush()
    return user
