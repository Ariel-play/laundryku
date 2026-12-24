"""Konfigurasi fixture Pytest dengan database test terpisah (PostgreSQL)."""

import os
from collections.abc import Generator

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from backend.api.config import get_settings
from backend.audit_log.tracker import memory_log_tracker
from backend.data_access.database import get_db
from backend.models import Base


def _resolve_test_db_url() -> str:
    env_url = os.getenv("TEST_DATABASE_URL", "").strip()
    if env_url:
        return env_url
    return get_settings().test_database_url


@pytest.fixture(scope="session")
def test_engine():
    """Menyiapkan engine database test PostgreSQL terpisah dari database utama."""
    db_url = _resolve_test_db_url()
    if not db_url:
        pytest.skip("TEST_DATABASE_URL belum dikonfigurasi.")
    engine = create_engine(db_url, pool_pre_ping=True, future=True)
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception as exc:
        engine.dispose()
        pytest.skip(f"PostgreSQL test database tidak dapat diakses: {exc}")

    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield engine
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture()
def db_session(test_engine) -> Generator[Session, None, None]:
    """Session bersih untuk tiap test — seluruh tabel dikosongkan setelah test selesai."""
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=test_engine, future=True)
    session = TestingSession()
    memory_log_tracker.reset()
    try:
        yield session
    finally:
        session.rollback()
        for table in reversed(Base.metadata.sorted_tables):
            session.execute(table.delete())
        session.commit()
        session.close()


@pytest.fixture()
def client(db_session: Session):
    """TestClient FastAPI yang mengarah ke database test PostgreSQL."""
    from fastapi.testclient import TestClient

    from backend.main import app

    def _override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app, raise_server_exceptions=False) as test_client:
        yield test_client
    app.dependency_overrides.clear()
