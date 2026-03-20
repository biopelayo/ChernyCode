"""Tests for SQLAlchemy models."""

from labdb.models import Dataset, Lab, Member, Publication, ResearchLine


class TestLab:
    def test_create_lab(self, session):
        lab = Lab(lab_id="test_lab", name="Test Lab", short_name="TL", description="A test lab", affiliations=["Uni A"])
        session.add(lab)
        session.flush()

        assert lab.id is not None
        assert lab.lab_id == "test_lab"
        assert lab.affiliations == ["Uni A"]

    def test_lab_members_relationship(self, session):
        lab = Lab(lab_id="test_lab", name="Test Lab", short_name="TL")
        session.add(lab)
        session.flush()

        member = Member(full_name="Test Person", role="PI", lab_id=lab.id)
        session.add(member)
        session.flush()

        assert len(lab.members) == 1
        assert lab.members[0].full_name == "Test Person"


class TestMember:
    def test_create_member(self, session):
        lab = Lab(lab_id="test_lab", name="Test Lab", short_name="TL")
        session.add(lab)
        session.flush()

        member = Member(
            full_name="Jane Doe",
            role="Postdoc",
            email="jane@example.com",
            orcid="0000-0001-0000-0001",
            status="active",
            lab_id=lab.id,
        )
        session.add(member)
        session.flush()

        assert member.id is not None
        assert member.full_name == "Jane Doe"
        assert member.lab.name == "Test Lab"

    def test_member_alumni_status(self, session):
        lab = Lab(lab_id="test_lab", name="Test Lab", short_name="TL")
        session.add(lab)
        session.flush()

        member = Member(full_name="Former Person", status="alumni", years="2018-2022", lab_id=lab.id)
        session.add(member)
        session.flush()

        assert member.status == "alumni"
        assert member.years == "2018-2022"


class TestPublication:
    def test_create_publication(self, session):
        pub = Publication(
            title="Test Publication",
            doi="10.1000/test",
            pmid="12345678",
            year=2024,
            journal="Test Journal",
            authors=["Smith A", "Jones B"],
            abstract="Test abstract",
        )
        session.add(pub)
        session.flush()

        assert pub.id is not None
        assert pub.authors == ["Smith A", "Jones B"]

    def test_publication_member_link(self, session):
        lab = Lab(lab_id="test_lab", name="Test Lab", short_name="TL")
        session.add(lab)
        session.flush()

        member = Member(full_name="Alice Smith", lab_id=lab.id)
        pub = Publication(title="Pub 1", year=2024)
        pub.members.append(member)
        session.add_all([member, pub])
        session.flush()

        assert member in pub.members
        assert pub in member.publications


class TestDataset:
    def test_create_dataset(self, session):
        ds = Dataset(
            accession="GSE123456",
            source="GEO",
            title="Test Dataset",
            organism="Homo sapiens",
        )
        session.add(ds)
        session.flush()

        assert ds.id is not None
        assert ds.accession == "GSE123456"


class TestResearchLine:
    def test_create_research_line(self, session):
        lab = Lab(lab_id="test_lab", name="Test Lab", short_name="TL")
        session.add(lab)
        session.flush()

        rl = ResearchLine(line_id="rl_test", name="Test Line", description="Desc", lab_id=lab.id)
        session.add(rl)
        session.flush()

        assert rl.id is not None
        assert rl in lab.research_lines
