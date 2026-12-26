from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, StringConstraints

from ..departments.schemas import DepartmentOut
from ..tokens.models import Status


class CallNextIn(BaseModel):
    counter: Annotated[
        str,
        StringConstraints(strip_whitespace=True, to_upper=True, min_length=1, max_length=20),
    ]


class CalledToken(BaseModel):
    """Shown on public screens, so it carries no personal details."""

    label: str
    counter: str
    status: Status
    call_count: int
    called_at: datetime


class QueueOut(BaseModel):
    department: DepartmentOut
    now_serving: list[CalledToken]
    next_labels: list[str]
    missed_labels: list[str]
    waiting_count: int
    estimated_wait_minutes: int


class StaffToken(BaseModel):
    id: int
    label: str
    patient_name: str
    patient_phone: str
    status: Status
    counter: str | None
    call_count: int
    no_show_count: int
    created_at: datetime
    called_at: datetime | None
    started_at: datetime | None
    estimated_wait_minutes: int | None


class StaffQueueOut(BaseModel):
    department: DepartmentOut
    at_counter: list[StaffToken]
    waiting: list[StaffToken]
    no_shows: list[StaffToken]
    completed_count: int
    average_service_minutes: float
