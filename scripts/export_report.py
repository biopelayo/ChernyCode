#!/usr/bin/env python3
"""Export a full report of the lab database to JSON."""

from pathlib import Path

import structlog

from labdb.database import DEFAULT_DB_PATH, get_engine, get_session
from labdb.queries import export_full_report

logger = structlog.get_logger()

OUTPUT_PATH = Path(__file__).parent.parent / "report.json"


def main() -> None:
    """Generate and save a full database report."""
    engine = get_engine(DEFAULT_DB_PATH)
    session = get_session(engine)

    try:
        report = export_full_report(session, OUTPUT_PATH)
        lab_count = len(report.get("labs", []))
        pub_count = len(report.get("publications", []))
        ds_count = len(report.get("datasets", []))
        logger.info(
            "report_generated", labs=lab_count, publications=pub_count, datasets=ds_count, path=str(OUTPUT_PATH)
        )
    finally:
        session.close()


if __name__ == "__main__":
    main()
