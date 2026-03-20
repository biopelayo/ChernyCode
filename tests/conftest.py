"""Shared test fixtures."""

from pathlib import Path

import pytest
import yaml
from sqlalchemy.orm import Session

from labdb.database import create_tables, get_engine, get_session


@pytest.fixture
def engine():
    """Create an in-memory SQLite engine with tables."""
    eng = get_engine(db_path=None)
    create_tables(eng)
    return eng


@pytest.fixture
def session(engine) -> Session:
    """Create a database session for testing."""
    sess = get_session(engine)
    yield sess
    sess.close()


@pytest.fixture
def sample_data_dir(tmp_path: Path) -> Path:
    """Create a temporary directory with sample YAML data."""
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    members_dir = data_dir / "members"
    members_dir.mkdir()

    labs_data = {
        "labs": [
            {
                "id": "lab_alpha",
                "name": "Alpha Lab",
                "short_name": "Alpha",
                "description": "Test lab alpha",
                "affiliations": ["University A", "Institute B"],
                "website": "https://alpha.example.com",
            },
            {
                "id": "lab_beta",
                "name": "Beta Lab",
                "short_name": "Beta",
                "description": "Test lab beta",
                "affiliations": ["University C"],
                "website": "https://beta.example.com",
            },
        ]
    }

    members_alpha = {
        "lab_id": "lab_alpha",
        "members": [
            {
                "full_name": "Alice Smith",
                "role": "PI",
                "email": "alice@example.com",
                "orcid": "0000-0001-0000-0001",
                "status": "active",
            },
            {
                "full_name": "Bob Jones",
                "role": "Postdoc",
                "email": "bob@example.com",
                "orcid": None,
                "status": "active",
            },
            {
                "full_name": "Charlie Brown",
                "role": "Former member",
                "email": None,
                "orcid": None,
                "status": "alumni",
                "years": "2018-2022",
            },
        ],
    }

    members_beta = {
        "lab_id": "lab_beta",
        "members": [
            {
                "full_name": "Diana Prince",
                "role": "PI",
                "email": "diana@example.com",
                "orcid": None,
                "status": "active",
            },
        ],
    }

    research_lines_data = {
        "research_lines": [
            {
                "id": "rl_one",
                "lab_id": "lab_alpha",
                "name": "Research Line One",
                "description": "Description of RL one",
            },
            {
                "id": "rl_two",
                "lab_id": "lab_beta",
                "name": "Research Line Two",
                "description": "Description of RL two",
            },
        ]
    }

    datasets_data = {
        "datasets": [
            {
                "accession": "GSE000001",
                "source": "GEO",
                "title": "Test Dataset",
                "description": "A test dataset",
                "organism": "Homo sapiens",
                "lab_id": "lab_alpha",
            },
        ]
    }

    with open(data_dir / "labs.yaml", "w") as f:
        yaml.dump(labs_data, f)
    with open(members_dir / "lab_alpha.yaml", "w") as f:
        yaml.dump(members_alpha, f)
    with open(members_dir / "lab_beta.yaml", "w") as f:
        yaml.dump(members_beta, f)
    with open(data_dir / "research_lines.yaml", "w") as f:
        yaml.dump(research_lines_data, f)
    with open(data_dir / "datasets.yaml", "w") as f:
        yaml.dump(datasets_data, f)

    return data_dir
