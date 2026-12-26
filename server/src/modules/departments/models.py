from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from ...config.database import Base


class Department(Base):
    __tablename__ = "departments"

    id: Mapped[int] = mapped_column(primary_key=True)
    # Printed on tokens ("CAR-007"), so it never changes after creation.
    code: Mapped[str] = mapped_column(String(5), unique=True)
    name: Mapped[str] = mapped_column(String(60), unique=True)
    # Used for wait estimates until enough visits have finished today.
    default_service_minutes: Mapped[int] = mapped_column(default=10)
    active: Mapped[bool] = mapped_column(default=True)
