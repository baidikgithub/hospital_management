"""The only place the server asks for the time, so tests can control it."""

from datetime import date, datetime, timezone, tzinfo
from zoneinfo import ZoneInfo

from ..config.settings import settings


def now() -> datetime:
    return datetime.now(timezone.utc)


def hospital_tz() -> tzinfo | None:
    """None makes astimezone() use the machine's own timezone."""
    return ZoneInfo(settings.hospital_tz) if settings.hospital_tz else None


def to_local(moment: datetime) -> datetime:
    return moment.astimezone(hospital_tz())


def today() -> date:
    return to_local(now()).date()
