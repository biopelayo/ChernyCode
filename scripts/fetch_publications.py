#!/usr/bin/env python3
"""Fetch publications from PubMed for all lab PIs."""

import structlog

from labdb.database import DEFAULT_DB_PATH, get_engine, get_session
from labdb.pubmed import fetch_publications_for_author, link_publications_to_members

logger = structlog.get_logger()

# Author queries for PubMed (PIs from both labs)
AUTHOR_QUERIES = [
    '"Fraga MF"[Author]',
    '"Fernandez AF"[Author] AND epigenetics',
    '"Valledor L"[Author] AND plant',
    '"Meijon M"[Author] AND plant',
]


def main() -> None:
    """Fetch publications for all configured authors."""
    engine = get_engine(DEFAULT_DB_PATH)
    session = get_session(engine)

    try:
        total_new = 0
        for query in AUTHOR_QUERIES:
            pubs = fetch_publications_for_author(session, query, max_results=200)
            total_new += len(pubs)

        links = link_publications_to_members(session)
        session.commit()

        logger.info("fetch_complete", new_publications=total_new, member_links=links)
    except Exception:
        session.rollback()
        logger.exception("fetch_failed")
        raise
    finally:
        session.close()


if __name__ == "__main__":
    main()
