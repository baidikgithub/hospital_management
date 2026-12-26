import os
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import psycopg
import pytest
from fastapi.testclient import TestClient

from src.config.database import Database
from src.main import create_app
from src.modules.departments.models import Department
from src.modules.tokens.schemas import RegisterIn
from src.seed import seed
from src.shared import clock


class FakeClock:
    """Starts at noon UTC so that adding an hour or two never crosses midnight."""

    def __init__(self):
        self.current = datetime(2026, 3, 10, 12, 0, tzinfo=timezone.utc)

    def advance(self, **kwargs):
        self.current += timedelta(**kwargs)


@pytest.fixture
def time(monkeypatch):
    fake = FakeClock()
    monkeypatch.setattr(clock, "now", lambda: fake.current)
    monkeypatch.setattr(clock, "hospital_tz", lambda: timezone.utc)
    return fake


@pytest.fixture
def db_url(tmp_path):
    """SQLite by default. Set TEST_DATABASE_URL to run on PostgreSQL instead: each test
    then works in a schema of its own, which is dropped afterwards."""
    server = os.getenv("TEST_DATABASE_URL")
    if not server:
        yield f"sqlite:///{tmp_path / 'test.db'}"
        return
    schema = f"test_{uuid4().hex}"
    with psycopg.connect(server, autocommit=True) as connection:
        connection.execute(f"CREATE SCHEMA {schema}")
        yield f"{server}{'&' if '?' in server else '?'}options=-csearch_path%3D{schema}"
        connection.execute(f"DROP SCHEMA {schema} CASCADE")


@pytest.fixture
def database(db_url):
    database = Database(db_url)
    database.create_tables()
    yield database
    database.engine.dispose()


@pytest.fixture
def db(database, time):
    with database.write_session() as session:
        yield session


@pytest.fixture
def department(db):
    department = Department(code="CAR", name="Cardiology", default_service_minutes=10, active=True)
    db.add(department)
    db.flush()
    return department


@pytest.fixture
def person(department):
    def build(n=1, **overrides):
        data = {"name": f"Patient {n}", "phone": f"98765{n:05d}", "department_id": department.id}
        return RegisterIn(**(data | overrides))

    return build


@pytest.fixture
def api(db_url):
    database = Database(db_url)
    seed(database, "admin1234", "staff1234")
    database.engine.dispose()
    with TestClient(create_app(db_url)) as client:
        yield client


@pytest.fixture
def login(api):
    def sign_in(username, password=None):
        response = api.post(
            "/api/auth/login",
            json={"username": username, "password": password or f"{username}1234"},
        )
        assert response.status_code == 200, response.text
        return {"Authorization": f"Bearer {response.json()['access_token']}"}

    return sign_in
