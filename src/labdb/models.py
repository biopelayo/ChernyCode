"""SQLAlchemy models for the research lab database."""

from sqlalchemy import JSON, Column, ForeignKey, Integer, String, Table, Text
from sqlalchemy.orm import DeclarativeBase, relationship


class Base(DeclarativeBase):
    """Base class for all models."""


publication_member = Table(
    "publication_member",
    Base.metadata,
    Column("publication_id", Integer, ForeignKey("publications.id"), primary_key=True),
    Column("member_id", Integer, ForeignKey("members.id"), primary_key=True),
)

research_line_member = Table(
    "research_line_member",
    Base.metadata,
    Column("research_line_id", Integer, ForeignKey("research_lines.id"), primary_key=True),
    Column("member_id", Integer, ForeignKey("members.id"), primary_key=True),
)


class Lab(Base):
    """Research laboratory."""

    __tablename__ = "labs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    lab_id = Column(String(50), unique=True, nullable=False)
    name = Column(String(200), nullable=False)
    short_name = Column(String(50), nullable=False)
    description = Column(Text)
    affiliations = Column(JSON)
    website = Column(String(500))

    members = relationship("Member", back_populates="lab")
    research_lines = relationship("ResearchLine", back_populates="lab")


class Member(Base):
    """Lab member (researcher, student, technician)."""

    __tablename__ = "members"

    id = Column(Integer, primary_key=True, autoincrement=True)
    full_name = Column(String(200), nullable=False)
    role = Column(String(200))
    email = Column(String(200))
    orcid = Column(String(50))
    status = Column(String(20), default="active")
    years = Column(String(20))
    lab_id = Column(Integer, ForeignKey("labs.id"), nullable=False)

    lab = relationship("Lab", back_populates="members")
    publications = relationship("Publication", secondary=publication_member, back_populates="members")
    research_lines = relationship("ResearchLine", secondary=research_line_member, back_populates="members")


class Publication(Base):
    """Scientific publication."""

    __tablename__ = "publications"

    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(Text, nullable=False)
    doi = Column(String(200))
    pmid = Column(String(20))
    year = Column(Integer)
    journal = Column(String(300))
    authors = Column(JSON)
    abstract = Column(Text)

    members = relationship("Member", secondary=publication_member, back_populates="publications")
    datasets = relationship("Dataset", back_populates="publication")


class Dataset(Base):
    """Public dataset (GEO, ArrayExpress, SRA)."""

    __tablename__ = "datasets"

    id = Column(Integer, primary_key=True, autoincrement=True)
    accession = Column(String(50), unique=True, nullable=False)
    source = Column(String(50), nullable=False)
    title = Column(Text)
    description = Column(Text)
    organism = Column(String(200))
    lab_id = Column(Integer, ForeignKey("labs.id"))
    publication_id = Column(Integer, ForeignKey("publications.id"))

    lab = relationship("Lab")
    publication = relationship("Publication", back_populates="datasets")


class ResearchLine(Base):
    """Research line / topic."""

    __tablename__ = "research_lines"

    id = Column(Integer, primary_key=True, autoincrement=True)
    line_id = Column(String(50), unique=True, nullable=False)
    name = Column(String(200), nullable=False)
    description = Column(Text)
    lab_id = Column(Integer, ForeignKey("labs.id"), nullable=False)

    lab = relationship("Lab", back_populates="research_lines")
    members = relationship("Member", secondary=research_line_member, back_populates="research_lines")
