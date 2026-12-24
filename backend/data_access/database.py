"""Koneksi database SQLAlchemy 2 berbasis DATABASE_URL dari environment variable."""

from collections.abc import Generator
from typing import Any

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from backend.api.config import get_settings


class Base(DeclarativeBase):
    """Base class seluruh model ORM SQLAlchemy LaundryKu."""


def create_db_engine(database_url: str):
    """Membuat SQLAlchemy engine dengan pengaturan pool yang aman."""
    connect_args: dict[str, Any] = {}
    if database_url.startswith("sqlite"):
        connect_args["check_same_thread"] = False
    engine = create_engine(
        database_url,
        pool_pre_ping=True,
        connect_args=connect_args,
        future=True,
    )
    if database_url.startswith("sqlite"):
        @event.listens_for(engine, "connect")
        def _enable_sqlite_fk(dbapi_connection, _connection_record) -> None:
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()
    return engine


settings = get_settings()
_default_url = settings.database_url or "postgresql+psycopg2://postgres:postgres@localhost:5432/laundryku_db"
engine = create_db_engine(_default_url)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)


def get_db() -> Generator[Session, None, None]:
    """Dependency FastAPI untuk menyediakan session database per request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def save_audit_log_to_db(payload: dict[str, Any]) -> None:
    """Sink callback dari middleware Audit Log ke tabel PostgreSQL audit_logs."""
    from backend.models.entities import AuditLog

    db = SessionLocal()
    try:
        record = AuditLog(
            ip_address=str(payload.get("ip_address", "unknown"))[:64],
            endpoint=str(payload.get("endpoint", ""))[:255],
            method=str(payload.get("method", "GET"))[:10],
            status_code=int(payload.get("status_code", 200)),
            user_id=payload.get("user_id"),
            action=str(payload.get("action", ""))[:100],
            detail=str(payload.get("detail", ""))[:500],
        )
        db.add(record)
        db.commit()
    except Exception:
        db.rollback()
    finally:
        db.close()
