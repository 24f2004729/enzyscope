"""
Database session management and SQLite connection lifecycle.
Ensures WAL journal mode and foreign key enforcement on SQLite.
"""

from contextlib import contextmanager
from pathlib import Path
from typing import Generator, Optional
from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from enzyscope.config import settings
from enzyscope.persistence.models import Base


@event.listens_for(Engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    """Enforce foreign key constraints and WAL mode on SQLite."""
    cursor = dbapi_connection.cursor()
    try:
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA synchronous=NORMAL")
    finally:
        cursor.close()


def get_engine(db_path: Optional[Path] = None, echo: Optional[bool] = None) -> Engine:
    """Create SQLAlchemy engine for given SQLite path."""
    target_path = db_path or settings.DB_PATH
    target_path.parent.mkdir(parents=True, exist_ok=True)
    url = f"sqlite:///{target_path.as_posix()}"
    return create_engine(url, echo=echo if echo is not None else settings.SQL_ECHO)


def init_db(engine: Optional[Engine] = None) -> None:
    """Initialize database tables."""
    eng = engine or get_engine()
    Base.metadata.create_all(bind=eng)


_session_factory: Optional[sessionmaker] = None


def get_session_factory(engine: Optional[Engine] = None) -> sessionmaker:
    """Singleton session factory provider."""
    global _session_factory
    if _session_factory is None or engine is not None:
        eng = engine or get_engine()
        _session_factory = sessionmaker(bind=eng, autoflush=False, autocommit=False)
    return _session_factory


@contextmanager
def get_db_session(engine: Optional[Engine] = None) -> Generator[Session, None, None]:
    """Provide a transactional scope around a series of operations."""
    factory = get_session_factory(engine)
    session: Session = factory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
