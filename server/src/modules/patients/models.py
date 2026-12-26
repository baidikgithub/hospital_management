from sqlalchemy import String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from ...config.database import Base


class Patient(Base):
    """A person is identified by phone *and* name, because families share a phone."""

    __tablename__ = "patients"
    __table_args__ = (UniqueConstraint("phone_key", "name_key"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80))
    phone: Mapped[str] = mapped_column(String(15))
    phone_key: Mapped[str] = mapped_column(String(10))
    name_key: Mapped[str] = mapped_column(String(80))
