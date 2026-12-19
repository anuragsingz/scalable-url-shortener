from __future__ import annotations

from collections.abc import Generator
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings

_engine: Engine | None = None
_session_factory: sessionmaker[Session] | None = None


def ensure_utc(dt: datetime | None) -> datetime | None:
    """Normalize datetimes returned from SQLite (naive) or PostgreSQL (aware) to UTC."""
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _create_engine_from_settings() -> Engine:
    settings = get_settings()
    kwargs: dict[str, Any] = {
        "future": True,
        "pool_pre_ping": True,
    }
    if settings.is_sqlite:
        kwargs["connect_args"] = {"check_same_thread": False}
    else:
        kwargs.update(
            pool_size=settings.db_pool_size,
            max_overflow=settings.db_max_overflow,
            pool_timeout=settings.db_pool_timeout,
            pool_recycle=settings.db_pool_recycle,
        )

    engine = create_engine(settings.database_url, **kwargs)

    # Enable foreign keys on SQLite for parity with PostgreSQL
    if settings.is_sqlite:
        @event.listens_for(engine, "connect")
        def _set_sqlite_pragma(dbapi_conn: Any, _connection_record: Any) -> None:
            cursor = dbapi_conn.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    return engine


def get_engine() -> Engine:
    global _engine
    if _engine is None:
        _engine = _create_engine_from_settings()
    return _engine


def get_session_factory() -> sessionmaker[Session]:
    global _session_factory
    if _session_factory is None:
        _session_factory = sessionmaker(
            bind=get_engine(),
            autocommit=False,
            autoflush=False,
            expire_on_commit=False,
        )
    return _session_factory


def reset_db_engine(engine: Engine | None = None) -> None:
    """Reset global engine/session factory (used by tests)."""
    global _engine, _session_factory
    if _engine is not None and _engine is not engine:
        _engine.dispose()
    _engine = engine
    _session_factory = (
        sessionmaker(bind=engine, autocommit=False, autoflush=False, expire_on_commit=False)
        if engine is not None
        else None
    )


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency providing a transactional DB session per request."""
    session = get_session_factory()()
    try:
        yield session
    finally:
        session.close()
