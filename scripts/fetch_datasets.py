#!/usr/bin/env python3
"""Fetch public datasets from GEO for both labs."""

import structlog

from labdb.database import DEFAULT_DB_PATH, get_engine, get_session
from labdb.geo import fetch_datasets_for_query
from labdb.models import Lab

logger = structlog.get_logger()

# GEO search queries for each lab
LAB_QUERIES = {
    "ispa_cinn": [
        "Fraga MF epigenetics",
        "Fernandez AF cancer epigenetics",
    ],
    "valmeilab": [
        "Valledor L Pinus proteomics",
        "Meijon M plant stress",
    ],
}


def main() -> None:
    """Fetch GEO datasets for all configured lab queries."""
    engine = get_engine(DEFAULT_DB_PATH)
    session = get_session(engine)

    try:
        total_new = 0
        for lab_id_str, queries in LAB_QUERIES.items():
            lab = session.query(Lab).filter_by(lab_id=lab_id_str).first()
            if not lab:
                logger.warning("lab_not_found", lab_id=lab_id_str)
                continue

            for query in queries:
                datasets = fetch_datasets_for_query(session, query, lab_id=lab.id)
                total_new += len(datasets)

        session.commit()
        logger.info("geo_fetch_complete", new_datasets=total_new)
    except Exception:
        session.rollback()
        logger.exception("geo_fetch_failed")
        raise
    finally:
        session.close()


if __name__ == "__main__":
    main()
