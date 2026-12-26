"""Read side of the queue: who is next, who is being served, how long it takes."""

from dataclasses import dataclass
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from ...shared import clock
from ..departments.models import Department
from ..departments.service import get_department, list_departments
from ..tokens.models import AT_COUNTER, Status, Token
from .estimates import average_service_minutes, estimate_wait
from .schemas import CalledToken, QueueOut, StaffQueueOut, StaffToken

# A counter that called someone this recently still counts as open while it is idle.
COUNTER_IDLE_AFTER = timedelta(minutes=30)
RECENT_VISITS = 10
NEXT_SHOWN = 6


@dataclass
class Pace:
    average: float
    counters_free_in: list[float]

    def wait(self, people_ahead: int) -> int:
        return estimate_wait(people_ahead, self.average, self.counters_free_in)


def _todays_tokens(db: Session, *conditions) -> list[Token]:
    """Everything a screen needs in one query; the rest is arithmetic on this list.

    The database may be far away, so each extra query is a visible delay.
    """
    return list(
        db.scalars(
            select(Token)
            .where(Token.service_date == clock.today(), *conditions)
            .order_by(Token.queue_position)
        )
    )


def _pace(department: Department, tokens: list[Token]) -> Pace:
    now = clock.now()
    finished = sorted(
        (t for t in tokens if t.status == Status.COMPLETED), key=lambda t: t.ended_at, reverse=True
    )
    average = average_service_minutes(
        [(t.ended_at - t.started_at).total_seconds() / 60 for t in finished[:RECENT_VISITS]],
        department.default_service_minutes,
    )

    free_in: dict[str, float] = {}
    for token in tokens:
        if token.status == Status.CALLED:
            remaining = average
        elif token.status == Status.SERVING:
            elapsed = (now - token.started_at).total_seconds() / 60
            remaining = max(0.0, average - elapsed)
        elif token.counter and token.called_at and token.called_at >= now - COUNTER_IDLE_AFTER:
            remaining = 0.0
        else:
            continue
        free_in[token.counter] = max(free_in.get(token.counter, 0.0), remaining)
    return Pace(average, list(free_in.values()))


def place_in_queue(db: Session, token: Token) -> tuple[int | None, int | None]:
    """(people ahead, estimated minutes), or (None, None) when not waiting today."""
    if token.status != Status.WAITING or token.service_date != clock.today():
        return None, None
    tokens = _todays_tokens(db, Token.department_id == token.department_id)
    ahead = sum(
        t.status == Status.WAITING and t.queue_position < token.queue_position for t in tokens
    )
    return ahead, _pace(token.department, tokens).wait(ahead)


def _public_queue(department: Department, tokens: list[Token]) -> QueueOut:
    waiting = [t for t in tokens if t.status == Status.WAITING]
    at_counter = sorted(
        (t for t in tokens if t.status in AT_COUNTER), key=lambda t: t.called_at, reverse=True
    )
    return QueueOut(
        department=department,
        now_serving=[
            CalledToken(
                label=t.label,
                counter=t.counter,
                status=t.status,
                call_count=t.call_count,
                called_at=t.called_at,
            )
            for t in at_counter
        ],
        next_labels=[t.label for t in waiting[:NEXT_SHOWN]],
        missed_labels=[t.label for t in tokens if t.status == Status.NO_SHOW],
        waiting_count=len(waiting),
        estimated_wait_minutes=_pace(department, tokens).wait(len(waiting)),
    )


def all_public_queues(db: Session) -> list[QueueOut]:
    departments = list_departments(db)
    by_department: dict[int, list[Token]] = {d.id: [] for d in departments}
    for token in _todays_tokens(db, Token.department_id.in_(by_department)):
        by_department[token.department_id].append(token)
    return [_public_queue(d, by_department[d.id]) for d in departments]


def staff_queue(db: Session, department_id: int) -> StaffQueueOut:
    department = get_department(db, department_id)
    tokens = _todays_tokens(db, Token.department_id == department.id)
    pace = _pace(department, tokens)
    waiting = [t for t in tokens if t.status == Status.WAITING]
    return StaffQueueOut(
        department=department,
        at_counter=[staff_token(t) for t in tokens if t.status in AT_COUNTER],
        waiting=[staff_token(t, pace.wait(ahead)) for ahead, t in enumerate(waiting)],
        no_shows=[staff_token(t) for t in tokens if t.status == Status.NO_SHOW],
        completed_count=sum(t.status == Status.COMPLETED for t in tokens),
        average_service_minutes=round(pace.average, 1),
    )


def staff_token(token: Token, wait: int | None = None) -> StaffToken:
    return StaffToken(
        id=token.id,
        label=token.label,
        patient_name=token.patient.name,
        patient_phone=token.patient.phone,
        status=token.status,
        counter=token.counter,
        call_count=token.call_count,
        no_show_count=token.no_show_count,
        created_at=token.created_at,
        called_at=token.called_at,
        started_at=token.started_at,
        estimated_wait_minutes=wait,
    )
