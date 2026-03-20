"""Load YAML seed data into the database."""

from pathlib import Path

import structlog
import yaml
from sqlalchemy.orm import Session

from labdb.models import Dataset, Lab, Member, ResearchLine

logger = structlog.get_logger()

DATA_DIR = Path(__file__).parent.parent.parent / "data"


def load_labs(session: Session, data_dir: Path | None = None) -> dict[str, Lab]:
    """Load labs from YAML into the database.

    Args:
        session: SQLAlchemy session.
        data_dir: Path to data directory.

    Returns:
        Dict mapping lab_id string to Lab ORM object.
    """
    data_dir = data_dir or DATA_DIR
    labs_file = data_dir / "labs.yaml"
    with open(labs_file) as f:
        data = yaml.safe_load(f)

    lab_map: dict[str, Lab] = {}
    for lab_data in data["labs"]:
        lab = Lab(
            lab_id=lab_data["id"],
            name=lab_data["name"],
            short_name=lab_data["short_name"],
            description=lab_data.get("description", ""),
            affiliations=lab_data.get("affiliations", []),
            website=lab_data.get("website"),
        )
        session.add(lab)
        session.flush()
        lab_map[lab_data["id"]] = lab
        logger.info("lab_loaded", lab_id=lab_data["id"], name=lab_data["name"])

    return lab_map


def load_members(session: Session, lab_map: dict[str, Lab], data_dir: Path | None = None) -> list[Member]:
    """Load members from YAML into the database.

    Args:
        session: SQLAlchemy session.
        lab_map: Dict mapping lab_id string to Lab ORM object.
        data_dir: Path to data directory.

    Returns:
        List of loaded Member objects.
    """
    data_dir = data_dir or DATA_DIR
    members_dir = data_dir / "members"
    all_members: list[Member] = []

    for yaml_file in sorted(members_dir.glob("*.yaml")):
        with open(yaml_file) as f:
            data = yaml.safe_load(f)

        lab_id_str = data["lab_id"]
        lab = lab_map.get(lab_id_str)
        if lab is None:
            logger.warning("lab_not_found", lab_id=lab_id_str, file=str(yaml_file))
            continue

        for member_data in data["members"]:
            member = Member(
                full_name=member_data["full_name"],
                role=member_data.get("role"),
                email=member_data.get("email"),
                orcid=member_data.get("orcid"),
                status=member_data.get("status", "active"),
                years=member_data.get("years"),
                lab_id=lab.id,
            )
            session.add(member)
            all_members.append(member)

        logger.info("members_loaded", lab_id=lab_id_str, count=len(data["members"]))

    session.flush()
    return all_members


def load_research_lines(session: Session, lab_map: dict[str, Lab], data_dir: Path | None = None) -> list[ResearchLine]:
    """Load research lines from YAML into the database.

    Args:
        session: SQLAlchemy session.
        lab_map: Dict mapping lab_id string to Lab ORM object.
        data_dir: Path to data directory.

    Returns:
        List of loaded ResearchLine objects.
    """
    data_dir = data_dir or DATA_DIR
    rl_file = data_dir / "research_lines.yaml"
    with open(rl_file) as f:
        data = yaml.safe_load(f)

    lines: list[ResearchLine] = []
    for rl_data in data["research_lines"]:
        lab = lab_map.get(rl_data["lab_id"])
        if lab is None:
            logger.warning("lab_not_found", lab_id=rl_data["lab_id"])
            continue

        rl = ResearchLine(
            line_id=rl_data["id"],
            name=rl_data["name"],
            description=rl_data.get("description", ""),
            lab_id=lab.id,
        )
        session.add(rl)
        lines.append(rl)

    session.flush()
    logger.info("research_lines_loaded", count=len(lines))
    return lines


def load_datasets(session: Session, lab_map: dict[str, Lab], data_dir: Path | None = None) -> list[Dataset]:
    """Load datasets from YAML into the database.

    Args:
        session: SQLAlchemy session.
        lab_map: Dict mapping lab_id string to Lab ORM object.
        data_dir: Path to data directory.

    Returns:
        List of loaded Dataset objects.
    """
    data_dir = data_dir or DATA_DIR
    ds_file = data_dir / "datasets.yaml"
    with open(ds_file) as f:
        data = yaml.safe_load(f)

    datasets: list[Dataset] = []
    for ds_data in data.get("datasets", []):
        lab = lab_map.get(ds_data.get("lab_id"))
        ds = Dataset(
            accession=ds_data["accession"],
            source=ds_data["source"],
            title=ds_data.get("title"),
            description=ds_data.get("description"),
            organism=ds_data.get("organism"),
            lab_id=lab.id if lab else None,
        )
        session.add(ds)
        datasets.append(ds)

    session.flush()
    logger.info("datasets_loaded", count=len(datasets))
    return datasets


def load_all(session: Session, data_dir: Path | None = None) -> dict:
    """Load all seed data into the database.

    Args:
        session: SQLAlchemy session.
        data_dir: Path to data directory.

    Returns:
        Dict with labs, members, research_lines, and datasets.
    """
    lab_map = load_labs(session, data_dir)
    members = load_members(session, lab_map, data_dir)
    research_lines = load_research_lines(session, lab_map, data_dir)
    datasets = load_datasets(session, lab_map, data_dir)
    session.commit()
    logger.info("all_data_loaded")
    return {
        "labs": lab_map,
        "members": members,
        "research_lines": research_lines,
        "datasets": datasets,
    }
