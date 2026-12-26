from datetime import date, datetime
from enum import StrEnum

from sqlalchemy import ForeignKey, Index, String, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ...config.database import Base, UTCDateTime
from ..departments.models import Department
from ..patients.models import Patient


class Status(StrEnum):
    WAITING = "waiting"
    CALLED = "called"
    SERVING = "serving"
    COMPLETED = "completed"
    NO_SHOW = "no_show"
    CANCELLED = "cancelled"


AT_COUNTER = (Status.CALLED, Status.SERVING)
OPEN = (Status.WAITING, *AT_COUNTER)

_OPEN_SQL = text("status IN ('waiting', 'called', 'serving')")
_AT_COUNTER_SQL = text("status IN ('called', 'serving')")


class Token(Base):
    __tablename__ = "tokens"
    __table_args__ = (
        # The database itself refuses duplicates, whatever the application does.
        UniqueConstraint("department_id", "service_date", "number", name="uq_token_number"),
        Index(
            "uq_one_open_token_per_patient",
            "department_id", "service_date", "patient_id",
            unique=True, sqlite_where=_OPEN_SQL, postgresql_where=_OPEN_SQL,
        ),
        Index(
            "uq_one_patient_per_counter",
            "department_id", "service_date", "counter",
            unique=True, sqlite_where=_AT_COUNTER_SQL, postgresql_where=_AT_COUNTER_SQL,
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    # Unguessable handle for the patient's own link; numbers are public, this is not.
    access_code: Mapped[str] = mapped_column(String(32), unique=True)
    department_id: Mapped[int] = mapped_column(ForeignKey("departments.id"))
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id"), index=True)
    service_date: Mapped[date] = mapped_column(index=True)
    number: Mapped[int]
    # Order in the queue. Differs from number once a missed patient rejoins at the back.
    queue_position: Mapped[int]
    source: Mapped[str] = mapped_column(String(10))
    status: Mapped[str] = mapped_column(String(10), default=Status.WAITING.value)
    counter: Mapped[str | None] = mapped_column(String(20))
    call_count: Mapped[int] = mapped_column(default=0)
    no_show_count: Mapped[int] = mapped_column(default=0)

    created_at: Mapped[datetime] = mapped_column(UTCDateTime)
    first_called_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    called_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    started_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    ended_at: Mapped[datetime | None] = mapped_column(UTCDateTime)

    department: Mapped[Department] = relationship(lazy="joined")
    patient: Mapped[Patient] = relationship(lazy="joined")

    @property
    def label(self) -> str:
        return f"{self.department.code}-{self.number:03d}"
