"""Predefined queries for the lab database."""

import json
from pathlib import Path

import structlog
from sqlalchemy.orm import Session

from labdb.models import Dataset, Lab, Member, Publication, ResearchLine

logger = structlog.get_logger()


def get_lab_summary(session: Session, lab_id_str: str) -> dict:
    """Get a summary of a lab including member count and publication count.

    Args:
        session: SQLAlchemy session.
        lab_id_str: Lab identifier string (e.g., 'ispa_cinn').

    Returns:
        Dict with lab info, member counts, publication counts.
    """
    lab = session.query(Lab).filter_by(lab_id=lab_id_str).first()
    if not lab:
        return {}

    active_members = session.query(Member).filter_by(lab_id=lab.id, status="active").count()
    alumni = session.query(Member).filter_by(lab_id=lab.id, status="alumni").count()
    research_lines = session.query(ResearchLine).filter_by(lab_id=lab.id).all()
    datasets = session.query(Dataset).filter_by(lab_id=lab.id).count()

    return {
        "lab_id": lab.lab_id,
        "name": lab.name,
        "short_name": lab.short_name,
        "description": lab.description,
        "affiliations": lab.affiliations,
        "website": lab.website,
        "active_members": active_members,
        "alumni": alumni,
        "research_lines": [{"name": rl.name, "description": rl.description} for rl in research_lines],
        "datasets_count": datasets,
    }


def get_members_by_lab(session: Session, lab_id_str: str, status: str | None = None) -> list[dict]:
    """Get all members of a lab, optionally filtered by status.

    Args:
        session: SQLAlchemy session.
        lab_id_str: Lab identifier string.
        status: Optional filter ('active' or 'alumni').

    Returns:
        List of member dicts.
    """
    lab = session.query(Lab).filter_by(lab_id=lab_id_str).first()
    if not lab:
        return []

    query = session.query(Member).filter_by(lab_id=lab.id)
    if status:
        query = query.filter_by(status=status)

    return [
        {
            "full_name": m.full_name,
            "role": m.role,
            "email": m.email,
            "orcid": m.orcid,
            "status": m.status,
            "years": m.years,
        }
        for m in query.all()
    ]


def get_publications_by_year(session: Session, year: int | None = None) -> list[dict]:
    """Get publications, optionally filtered by year.

    Args:
        session: SQLAlchemy session.
        year: Optional year filter.

    Returns:
        List of publication dicts.
    """
    query = session.query(Publication)
    if year:
        query = query.filter_by(year=year)
    query = query.order_by(Publication.year.desc())

    return [
        {
            "title": p.title,
            "doi": p.doi,
            "pmid": p.pmid,
            "year": p.year,
            "journal": p.journal,
            "authors": p.authors,
        }
        for p in query.all()
    ]


def get_all_datasets(session: Session) -> list[dict]:
    """Get all datasets in the database.

    Args:
        session: SQLAlchemy session.

    Returns:
        List of dataset dicts.
    """
    datasets = session.query(Dataset).all()
    return [
        {
            "accession": ds.accession,
            "source": ds.source,
            "title": ds.title,
            "description": ds.description,
            "organism": ds.organism,
        }
        for ds in datasets
    ]


def export_full_report(session: Session, output_path: Path | None = None) -> dict:
    """Export a complete report of all data in the database.

    Args:
        session: SQLAlchemy session.
        output_path: Optional path to save JSON report.

    Returns:
        Complete report dict.
    """
    labs = session.query(Lab).all()
    report = {"labs": []}

    for lab in labs:
        lab_data = get_lab_summary(session, lab.lab_id)
        lab_data["members"] = get_members_by_lab(session, lab.lab_id)
        report["labs"].append(lab_data)

    report["publications"] = get_publications_by_year(session)
    report["datasets"] = get_all_datasets(session)

    if output_path:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w") as f:
            json.dump(report, f, indent=2, ensure_ascii=False)
        logger.info("report_exported", path=str(output_path))

    return report
