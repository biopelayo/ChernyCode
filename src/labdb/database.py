"""Database configuration and session management."""

from pathlib import Path

import structlog
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from labdb.models import Base

logger = structlog.get_logger()

DEFAULT_DB_PATH = Path(__file__).parent.parent.parent / "labdb.sqlite"


def get_engine(db_path: Path | str | None = None, echo: bool = False):
    """Create a SQLAlchemy engine.

    Args:
        db_path: Path to SQLite database. None for in-memory database.
        echo: Whether to echo SQL statements.

    Returns:
        SQLAlchemy engine instance.
    """
    if db_path is None:
        url = "sqlite:///:memory:"
    else:
        url = f"sqlite:///{db_path}"
    logger.info("creating_engine", url=url)
    return create_engine(url, echo=echo)


def create_tables(engine) -> None:
    """Create all tables in the database."""
    Base.metadata.create_all(engine)
    logger.info("tables_created")


def get_session(engine) -> Session:
    """Create a new database session."""
    session_factory = sessionmaker(bind=engine)
    return session_factory()
