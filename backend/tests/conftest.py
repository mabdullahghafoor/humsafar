"""
Test fixtures.

These tests need a PostgreSQL database of their OWN. They never touch your
development database. Point TEST_DATABASE_URL at an empty database whose name
contains "test", for example:

    createdb -U postgres humsafar_test
    set TEST_DATABASE_URL=postgresql://postgres:YOUR_PASSWORD@localhost:5432/humsafar_test   (Windows cmd)
    $env:TEST_DATABASE_URL="postgresql://postgres:YOUR_PASSWORD@localhost:5432/humsafar_test"  (PowerShell)

If TEST_DATABASE_URL is not set, the database tests are skipped, not failed.
"""

import os

# The background scheduler must never run during tests (tests call the jobs directly).
os.environ.setdefault("SCHEDULER_ENABLED", "false")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

from app.core.config import get_settings
from app.core.database import Base, get_db
from app.main import app
from app.services import storage_service

TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL")


def _no_db_session():
    raise RuntimeError("no test database in this test: the storage copy must never reach the real database")


storage_service.SESSION_FACTORY = _no_db_session


def forget_stored_copies():
    """Test helper: also lose the database copies, so a file is really gone (disk and database)."""
    with storage_service._session() as s:
        s.execute(text("DELETE FROM stored_files"))
        s.commit()


@pytest.fixture(scope="session")
def engine():
    if not TEST_DATABASE_URL:
        pytest.skip("TEST_DATABASE_URL is not set; skipping database tests.")
    if TEST_DATABASE_URL == get_settings().DATABASE_URL:
        pytest.fail("TEST_DATABASE_URL must not be the same as your development DATABASE_URL.")
    if "test" not in (make_url(TEST_DATABASE_URL).database or "").lower():
        pytest.fail("Safety check: the test database name must contain 'test'.")

    eng = create_engine(TEST_DATABASE_URL, pool_pre_ping=True)
    import app.models  # noqa: F401  (register all tables)

    Base.metadata.drop_all(eng)
    Base.metadata.create_all(eng)
    storage_service.SESSION_FACTORY = sessionmaker(bind=eng, autoflush=False, autocommit=False)
    yield eng
    storage_service.SESSION_FACTORY = _no_db_session
    Base.metadata.drop_all(eng)
    eng.dispose()


@pytest.fixture(autouse=True)
def _no_rate_limit(monkeypatch):
    """Rate limits (Task 6.5) are off for the ordinary tests, which sign up and log in hundreds of times; tests/test_hardening.py turns them on."""
    from app.core import ratelimit
    monkeypatch.setattr(get_settings(), "RATE_LIMIT_ENABLED", False)
    ratelimit.reset()
    yield


@pytest.fixture()
def db(engine):
    Session = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    session = Session()
    try:
        yield session
    finally:
        session.close()
        # Clean slate for the next test.
        with engine.begin() as conn:
            names = ", ".join(f'"{t.name}"' for t in Base.metadata.sorted_tables)
            conn.execute(text(f"TRUNCATE TABLE {names} CASCADE"))


@pytest.fixture()
def client(engine, db):
    Session = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    def _override_get_db():
        s = Session()
        try:
            yield s
        finally:
            s.close()

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


# Task 6.6 (FR-N3): every audit row must say which Dependent it is about, or the Primary cannot read it.
# This guard runs in every test of the suite, so a new write site that forgets `dependent_id` fails at once.
from sqlalchemy import event as _event  # noqa: E402
from app.models import AuditLog as _AuditLog  # noqa: E402


@_event.listens_for(_AuditLog, "before_insert")
def _audit_needs_dependent(mapper, connection, target):
    if target.dependent_id is None:
        raise AssertionError(f"audit row '{target.action}' was written without dependent_id (Task 6.6)")
