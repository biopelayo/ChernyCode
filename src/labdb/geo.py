"""Fetch dataset information from NCBI GEO."""

import time

import structlog
from Bio import Entrez
from sqlalchemy.orm import Session

from labdb.models import Dataset

logger = structlog.get_logger()

ENTREZ_EMAIL = "labdb@example.com"
RATE_LIMIT_SECONDS = 0.34


def search_geo(query: str, max_results: int = 50) -> list[str]:
    """Search GEO DataSets and return a list of GEO IDs.

    Args:
        query: GEO search query.
        max_results: Maximum number of results.

    Returns:
        List of GEO ID strings.
    """
    Entrez.email = ENTREZ_EMAIL
    logger.info("geo_search", query=query, max_results=max_results)
    handle = Entrez.esearch(db="gds", term=query, retmax=max_results)
    record = Entrez.read(handle)
    handle.close()
    geo_ids = record.get("IdList", [])
    logger.info("geo_search_results", count=len(geo_ids))
    time.sleep(RATE_LIMIT_SECONDS)
    return geo_ids


def fetch_geo_summaries(geo_ids: list[str]) -> list[dict]:
    """Fetch summary information for GEO datasets.

    Args:
        geo_ids: List of GEO dataset IDs.

    Returns:
        List of summary dicts with title, accession, summary, taxon.
    """
    if not geo_ids:
        return []

    Entrez.email = ENTREZ_EMAIL
    logger.info("geo_fetch_summaries", count=len(geo_ids))

    summaries = []
    batch_size = 20
    for i in range(0, len(geo_ids), batch_size):
        batch = geo_ids[i : i + batch_size]
        handle = Entrez.esummary(db="gds", id=",".join(batch))
        records = Entrez.read(handle)
        handle.close()

        for record in records:
            summary = {
                "accession": record.get("Accession", ""),
                "title": record.get("title", ""),
                "summary": record.get("summary", ""),
                "taxon": record.get("taxon", ""),
                "gds_type": record.get("gdsType", ""),
            }
            summaries.append(summary)

        time.sleep(RATE_LIMIT_SECONDS)

    logger.info("geo_summaries_fetched", count=len(summaries))
    return summaries


def fetch_datasets_for_query(
    session: Session,
    query: str,
    lab_id: int | None = None,
    max_results: int = 50,
) -> list[Dataset]:
    """Fetch and store GEO datasets for a given search query.

    Args:
        session: SQLAlchemy session.
        query: GEO search query.
        lab_id: Optional lab ID to associate datasets with.
        max_results: Maximum datasets to fetch.

    Returns:
        List of new Dataset objects added to the database.
    """
    geo_ids = search_geo(query, max_results)
    summaries = fetch_geo_summaries(geo_ids)

    new_datasets: list[Dataset] = []
    for summary in summaries:
        accession = summary["accession"]
        if not accession:
            continue

        existing = session.query(Dataset).filter_by(accession=accession).first()
        if existing:
            continue

        ds = Dataset(
            accession=accession,
            source="GEO",
            title=summary.get("title"),
            description=summary.get("summary"),
            organism=summary.get("taxon"),
            lab_id=lab_id,
        )
        session.add(ds)
        new_datasets.append(ds)

    session.flush()
    logger.info("geo_datasets_stored", query=query, new_count=len(new_datasets))
    return new_datasets
