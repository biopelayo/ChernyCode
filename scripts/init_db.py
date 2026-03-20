#!/usr/bin/env python3
"""Initialize the lab database with seed data from YAML files."""

import structlog

from labdb.database import DEFAULT_DB_PATH, create_tables, get_engine, get_session
from labdb.loader import load_all

logger = structlog.get_logger()


def main() -> None:
    """Create database and load all seed data."""
    logger.info("initializing_database", path=str(DEFAULT_DB_PATH))

    engine = get_engine(DEFAULT_DB_PATH)
    create_tables(engine)
    session = get_session(engine)

    try:
        result = load_all(session)
        labs = result["labs"]
        members = result["members"]
        research_lines = result["research_lines"]
        datasets = result["datasets"]

        logger.info(
            "database_initialized",
            labs=len(labs),
            members=len(members),
            research_lines=len(research_lines),
            datasets=len(datasets),
        )
    except Exception:
        session.rollback()
        logger.exception("database_initialization_failed")
        raise
    finally:
        session.close()


if __name__ == "__main__":
    main()
