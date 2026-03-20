"""Fetch publications from PubMed using BioPython Entrez."""

import time

import structlog
from Bio import Entrez, Medline
from sqlalchemy.orm import Session

from labdb.models import Member, Publication

logger = structlog.get_logger()

ENTREZ_EMAIL = "labdb@example.com"
RATE_LIMIT_SECONDS = 0.34  # NCBI allows ~3 requests/second


def search_pubmed(query: str, max_results: int = 100) -> list[str]:
    """Search PubMed and return a list of PMIDs.

    Args:
        query: PubMed search query.
        max_results: Maximum number of results to return.

    Returns:
        List of PMID strings.
    """
    Entrez.email = ENTREZ_EMAIL
    logger.info("pubmed_search", query=query, max_results=max_results)
    handle = Entrez.esearch(db="pubmed", term=query, retmax=max_results)
    record = Entrez.read(handle)
    handle.close()
    pmids = record.get("IdList", [])
    logger.info("pubmed_search_results", count=len(pmids))
    time.sleep(RATE_LIMIT_SECONDS)
    return pmids


def fetch_pubmed_records(pmids: list[str]) -> list[dict]:
    """Fetch detailed records from PubMed for given PMIDs.

    Args:
        pmids: List of PubMed IDs.

    Returns:
        List of Medline record dicts.
    """
    if not pmids:
        return []

    Entrez.email = ENTREZ_EMAIL
    logger.info("pubmed_fetch", count=len(pmids))

    records = []
    batch_size = 50
    for i in range(0, len(pmids), batch_size):
        batch = pmids[i : i + batch_size]
        handle = Entrez.efetch(db="pubmed", id=",".join(batch), rettype="medline", retmode="text")
        batch_records = list(Medline.parse(handle))
        handle.close()
        records.extend(batch_records)
        time.sleep(RATE_LIMIT_SECONDS)

    logger.info("pubmed_fetched", count=len(records))
    return records


def parse_record_to_publication(record: dict) -> Publication:
    """Convert a Medline record dict to a Publication object.

    Args:
        record: Medline record dict from BioPython.

    Returns:
        Publication ORM object (not yet added to session).
    """
    doi = None
    for aid in record.get("AID", []):
        if aid.endswith("[doi]"):
            doi = aid.replace(" [doi]", "").replace("[doi]", "")
            break

    authors = record.get("AU", [])
    title = record.get("TI", "Unknown")
    journal = record.get("JT", record.get("TA", ""))
    pmid = record.get("PMID", "")
    abstract = record.get("AB", "")

    year = None
    dp = record.get("DP", "")
    if dp and dp[:4].isdigit():
        year = int(dp[:4])

    return Publication(
        title=title,
        doi=doi,
        pmid=pmid,
        year=year,
        journal=journal,
        authors=authors,
        abstract=abstract,
    )


def fetch_publications_for_author(
    session: Session,
    author_query: str,
    max_results: int = 100,
) -> list[Publication]:
    """Fetch and store publications for a given author query.

    Args:
        session: SQLAlchemy session.
        author_query: PubMed author query (e.g., '"Fraga MF"[Author]').
        max_results: Maximum publications to fetch.

    Returns:
        List of Publication objects added to the database.
    """
    pmids = search_pubmed(author_query, max_results)
    records = fetch_pubmed_records(pmids)

    new_pubs: list[Publication] = []
    for record in records:
        pmid = record.get("PMID", "")
        existing = session.query(Publication).filter_by(pmid=pmid).first()
        if existing:
            continue

        pub = parse_record_to_publication(record)
        session.add(pub)
        new_pubs.append(pub)

    session.flush()
    logger.info("publications_stored", author=author_query, new_count=len(new_pubs))
    return new_pubs


def link_publications_to_members(session: Session) -> int:
    """Link existing publications to members based on author name matching.

    Args:
        session: SQLAlchemy session.

    Returns:
        Number of new links created.
    """
    members = session.query(Member).all()
    publications = session.query(Publication).all()
    links_created = 0

    for pub in publications:
        if not pub.authors:
            continue
        for member in members:
            name_parts = member.full_name.split()
            if len(name_parts) < 2:
                continue
            last_name = name_parts[-1]
            first_initial = name_parts[0][0]
            for author in pub.authors:
                if last_name in author and first_initial in author:
                    if member not in pub.members:
                        pub.members.append(member)
                        links_created += 1
                    break

    session.flush()
    logger.info("publication_member_links", count=links_created)
    return links_created
