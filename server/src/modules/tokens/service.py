"""Token lifecycle.

    waiting -> called -> serving -> completed
       ^         |
       |         v
       +----- no_show          waiting -> cancelled

Every function that changes a token expects a write session, whose transaction
holds the department's lock (see the get_*_for_update functions), and leaves
committing to the caller.
"""

import secrets

from sqlalchemy import and_, case, func, or_, select
from sqlalchemy.orm import Session

from ...shared import clock
from ...shared.errors import Conflict, NotFound
from ..departments.models import Department
from ..departments.service import get_department
from ..patients.service import get_or_create_patient
from .models import AT_COUNTER, OPEN, Status, Token
from .schemas import RegisterIn


def _next_number_and_position(db: Session, department_id: int) -> tuple[int, int]:
    number, position = db.execute(
        select(func.max(Token.number), func.max(Token.queue_position)).where(
            Token.department_id == department_id, Token.service_date == clock.today()
        )
    ).one()
    return (number or 0) + 1, (position or 0) + 1


def register(db: Session, data: RegisterIn) -> tuple[str, Token]:
    """Issue a token, or hand back the one the patient already holds today."""
    department = get_department(db, data.department_id, lock=True)
    patient = get_or_create_patient(db, data.name, data.phone)

    existing = db.scalar(
        select(Token).where(
            Token.department_id == department.id,
            Token.service_date == clock.today(),
            Token.patient_id == patient.id,
            Token.status.in_([*OPEN, Status.NO_SHOW]),
        )
    )
    if existing is not None:
        if existing.status == Status.NO_SHOW:
            return "rejoined", rejoin(db, existing)
        return "existing", existing

    if not department.active:
        raise Conflict("department_closed", f"{department.name} is not taking patients right now.")

    number, position = _next_number_and_position(db, department.id)
    token = Token(
        access_code=secrets.token_urlsafe(12),
        department=department,
        patient=patient,
        service_date=clock.today(),
        number=number,
        queue_position=position,
        source=data.source.value,
        status=Status.WAITING.value,
        call_count=0,
        no_show_count=0,
        created_at=clock.now(),
    )
    db.add(token)
    db.flush()
    return "created", token


def get_by_code(db: Session, access_code: str) -> Token:
    token = db.scalar(select(Token).where(Token.access_code == access_code))
    if token is None:
        raise NotFound("token_not_found", "We could not find that token.")
    return token


def get_by_code_for_update(db: Session, access_code: str) -> Token:
    """Locks the department before reading the token, so its status cannot change under us."""
    db.execute(
        select(Department.id)
        .where(
            Department.id
            == select(Token.department_id).where(Token.access_code == access_code).scalar_subquery()
        )
        .with_for_update()
    )
    return get_by_code(db, access_code)


def get_in_department_for_update(db: Session, department_id: int, token_id: int) -> Token:
    get_department(db, department_id, lock=True)
    token = db.scalar(
        select(Token).where(Token.id == token_id, Token.department_id == department_id)
    )
    if token is None:
        raise NotFound("token_not_found", "That token is not in this department.")
    return token


def _require(token: Token, action: str, *allowed: Status) -> None:
    if token.service_date != clock.today():
        raise Conflict("token_expired", f"{token.label} is from another day.")
    if token.status not in allowed:
        state = token.status.replace("_", "-")
        raise Conflict("invalid_transition", f"Cannot {action} {token.label}: it is {state}.")


def call_next(db: Session, department_id: int, counter: str) -> Token:
    department = get_department(db, department_id, lock=True)
    # The patient already at this counter if there is one, otherwise the next in line.
    at_this_counter = and_(Token.counter == counter, Token.status.in_(AT_COUNTER))
    token = db.scalar(
        select(Token)
        .where(
            Token.department_id == department.id,
            Token.service_date == clock.today(),
            or_(at_this_counter, Token.status == Status.WAITING),
        )
        .order_by(case((at_this_counter, 0), else_=1), Token.queue_position)
        .limit(1)
    )
    if token is None:
        raise Conflict("queue_empty", f"Nobody is waiting for {department.name}.")
    if token.status != Status.WAITING:
        raise Conflict("counter_busy", f"Finish {token.label} at counter {counter} first.")

    token.status = Status.CALLED.value
    token.counter = counter
    token.call_count += 1
    token.called_at = clock.now()
    token.first_called_at = token.first_called_at or token.called_at
    db.flush()
    return token


def recall(db: Session, token: Token) -> Token:
    """Announce the same token again."""
    _require(token, "call", Status.CALLED)
    token.call_count += 1
    token.called_at = clock.now()
    db.flush()
    return token


def start(db: Session, token: Token) -> Token:
    _require(token, "start", Status.CALLED)
    token.status = Status.SERVING.value
    token.started_at = clock.now()
    db.flush()
    return token


def complete(db: Session, token: Token) -> Token:
    _require(token, "complete", Status.SERVING)
    token.status = Status.COMPLETED.value
    token.ended_at = clock.now()
    db.flush()
    return token


def mark_no_show(db: Session, token: Token) -> Token:
    _require(token, "mark as no-show", Status.CALLED)
    token.status = Status.NO_SHOW.value
    token.no_show_count += 1
    token.ended_at = clock.now()
    db.flush()
    return token


def rejoin(db: Session, token: Token) -> Token:
    """A missed patient came back: same token, end of the queue."""
    _require(token, "rejoin with", Status.NO_SHOW)
    token.status = Status.WAITING.value
    _, token.queue_position = _next_number_and_position(db, token.department_id)
    token.counter = None
    token.called_at = None
    token.ended_at = None
    db.flush()
    return token


def cancel(db: Session, token: Token) -> Token:
    _require(token, "cancel", Status.WAITING, Status.NO_SHOW)
    token.status = Status.CANCELLED.value
    token.ended_at = clock.now()
    db.flush()
    return token
