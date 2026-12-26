"""Engine, sessions and the declarative base."""

import re
import time
from datetime import datetime, timezone

from sqlalchemy import DateTime, Engine, create_engine, event
from sqlalchemy.exc import DisconnectionError
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.pool import NullPool
from sqlalchemy.types import TypeDecorator

from .settings import settings


class Base(DeclarativeBase):
    pass


class UTCDateTime(TypeDecorator):
    """Stores aware datetimes as UTC and always returns them aware (SQLite drops the zone)."""

    impl = DateTime(timezone=True)
    cache_ok = True

    def process_bind_param(self, value: datetime | None, dialect):
        if value is None:
            return None
        if value.tzinfo is None:
            raise ValueError("naive datetime")
        return value.astimezone(timezone.utc)

    def process_result_value(self, value: datetime | None, dialect):
        if value is None:
            return None
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


PING_AFTER_IDLE_SECONDS = 30


def make_postgres_engine(url: str) -> Engine:
    # Hosting providers hand out postgres:// or postgresql://; name the driver explicitly.
    url = re.sub(r"^postgres(ql)?://", "postgresql+psycopg://", url)
    engine = create_engine(
        url,
        pool_size=10,
        max_overflow=10,
        # Transaction poolers (Neon, PgBouncer) cannot keep prepared statements.
        connect_args={"prepare_threshold": None, "connect_timeout": 15},
    )

    # Hosted databases drop idle connections. Checking on every request would cost a
    # network round trip each time, so only connections that sat idle are checked.
    @event.listens_for(engine, "checkin")
    def on_checkin(_dbapi_connection, record):
        record.info["idle_since"] = time.monotonic()

    @event.listens_for(engine, "checkout")
    def on_checkout(dbapi_connection, record, _proxy):
        idle_since = record.info.get("idle_since")
        if idle_since is None or time.monotonic() - idle_since < PING_AFTER_IDLE_SECONDS:
            return
        try:
            engine.dialect.do_ping(dbapi_connection)
        except engine.dialect.loaded_dbapi.Error as error:
            raise DisconnectionError from error  # the pool retries with a new connection

    return engine


def make_engine(url: str) -> Engine:
    if not url.startswith("sqlite"):
        return make_postgres_engine(url)

    engine = create_engine(
        url,
        poolclass=NullPool,
        connect_args={"check_same_thread": False, "timeout": 15},
    )

    @event.listens_for(engine, "connect")
    def on_connect(dbapi_connection, _record):
        # Hand transaction control to the "begin" hook below.
        dbapi_connection.isolation_level = None
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys = ON")
        cursor.execute("PRAGMA journal_mode = WAL")
        cursor.close()

    @event.listens_for(engine, "begin")
    def on_begin(connection):
        # A write transaction takes the lock *before* it reads. Otherwise two
        # requests could both read "next number is 8" and both try to use it.
        write = connection.get_execution_options().get("write", False)
        connection.exec_driver_sql("BEGIN IMMEDIATE" if write else "BEGIN")

    return engine


class Database:
    def __init__(self, url: str):
        self.engine = make_engine(url)
        # On PostgreSQL, reads skip BEGIN and ROLLBACK: two network round trips saved.
        reads = self.engine
        if self.engine.dialect.name == "postgresql":
            reads = self.engine.execution_options(isolation_level="AUTOCOMMIT")
        self.read_session = sessionmaker(reads, expire_on_commit=False)
        self.write_session = sessionmaker(
            self.engine.execution_options(write=True), expire_on_commit=False
        )

    def create_tables(self) -> None:
        # Importing the models registers them on Base.metadata.
        from ..modules.departments import models as _d  # noqa: F401
        from ..modules.patients import models as _p  # noqa: F401
        from ..modules.tokens import models as _t  # noqa: F401
        from ..modules.users import models as _u  # noqa: F401

        Base.metadata.create_all(self.engine)


__all__ = ["Base", "Database", "Session", "UTCDateTime", "settings"]
