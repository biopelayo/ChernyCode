"""Tests for YAML data loader."""

from labdb.loader import load_all, load_datasets, load_labs, load_members, load_research_lines
from labdb.models import Lab, Member


class TestLoadLabs:
    def test_load_labs(self, session, sample_data_dir):
        lab_map = load_labs(session, sample_data_dir)

        assert len(lab_map) == 2
        assert "lab_alpha" in lab_map
        assert "lab_beta" in lab_map
        assert lab_map["lab_alpha"].name == "Alpha Lab"
        assert lab_map["lab_beta"].short_name == "Beta"

    def test_lab_affiliations(self, session, sample_data_dir):
        lab_map = load_labs(session, sample_data_dir)
        assert lab_map["lab_alpha"].affiliations == ["University A", "Institute B"]


class TestLoadMembers:
    def test_load_members(self, session, sample_data_dir):
        lab_map = load_labs(session, sample_data_dir)
        members = load_members(session, lab_map, sample_data_dir)

        assert len(members) == 4  # 3 from alpha + 1 from beta
        names = [m.full_name for m in members]
        assert "Alice Smith" in names
        assert "Diana Prince" in names

    def test_member_status(self, session, sample_data_dir):
        lab_map = load_labs(session, sample_data_dir)
        members = load_members(session, lab_map, sample_data_dir)

        charlie = next(m for m in members if m.full_name == "Charlie Brown")
        assert charlie.status == "alumni"
        assert charlie.years == "2018-2022"

    def test_member_lab_association(self, session, sample_data_dir):
        lab_map = load_labs(session, sample_data_dir)
        members = load_members(session, lab_map, sample_data_dir)

        alice = next(m for m in members if m.full_name == "Alice Smith")
        assert alice.lab.lab_id == "lab_alpha"


class TestLoadResearchLines:
    def test_load_research_lines(self, session, sample_data_dir):
        lab_map = load_labs(session, sample_data_dir)
        lines = load_research_lines(session, lab_map, sample_data_dir)

        assert len(lines) == 2
        line_names = [rl.name for rl in lines]
        assert "Research Line One" in line_names


class TestLoadDatasets:
    def test_load_datasets(self, session, sample_data_dir):
        lab_map = load_labs(session, sample_data_dir)
        datasets = load_datasets(session, lab_map, sample_data_dir)

        assert len(datasets) == 1
        assert datasets[0].accession == "GSE000001"
        assert datasets[0].organism == "Homo sapiens"


class TestLoadAll:
    def test_load_all(self, session, sample_data_dir):
        result = load_all(session, sample_data_dir)

        assert len(result["labs"]) == 2
        assert len(result["members"]) == 4
        assert len(result["research_lines"]) == 2
        assert len(result["datasets"]) == 1

        # Verify data is committed
        labs_in_db = session.query(Lab).count()
        assert labs_in_db == 2
        members_in_db = session.query(Member).count()
        assert members_in_db == 4
