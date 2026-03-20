"""Tests for query functions."""

from labdb.loader import load_all
from labdb.models import Publication
from labdb.queries import (
    export_full_report,
    get_all_datasets,
    get_lab_summary,
    get_members_by_lab,
    get_publications_by_year,
)


class TestGetLabSummary:
    def test_summary_existing_lab(self, session, sample_data_dir):
        load_all(session, sample_data_dir)
        summary = get_lab_summary(session, "lab_alpha")

        assert summary["lab_id"] == "lab_alpha"
        assert summary["name"] == "Alpha Lab"
        assert summary["active_members"] == 2
        assert summary["alumni"] == 1
        assert len(summary["research_lines"]) == 1
        assert summary["datasets_count"] == 1

    def test_summary_nonexistent_lab(self, session, sample_data_dir):
        load_all(session, sample_data_dir)
        summary = get_lab_summary(session, "nonexistent")
        assert summary == {}


class TestGetMembersByLab:
    def test_all_members(self, session, sample_data_dir):
        load_all(session, sample_data_dir)
        members = get_members_by_lab(session, "lab_alpha")

        assert len(members) == 3
        names = [m["full_name"] for m in members]
        assert "Alice Smith" in names

    def test_active_only(self, session, sample_data_dir):
        load_all(session, sample_data_dir)
        members = get_members_by_lab(session, "lab_alpha", status="active")

        assert len(members) == 2
        names = [m["full_name"] for m in members]
        assert "Charlie Brown" not in names

    def test_alumni_only(self, session, sample_data_dir):
        load_all(session, sample_data_dir)
        members = get_members_by_lab(session, "lab_alpha", status="alumni")

        assert len(members) == 1
        assert members[0]["full_name"] == "Charlie Brown"

    def test_nonexistent_lab(self, session, sample_data_dir):
        load_all(session, sample_data_dir)
        members = get_members_by_lab(session, "nonexistent")
        assert members == []


class TestGetPublicationsByYear:
    def test_get_all_publications(self, session, sample_data_dir):
        load_all(session, sample_data_dir)
        pub1 = Publication(title="Pub 2024", year=2024, journal="J1")
        pub2 = Publication(title="Pub 2023", year=2023, journal="J2")
        session.add_all([pub1, pub2])
        session.flush()

        pubs = get_publications_by_year(session)
        assert len(pubs) == 2
        assert pubs[0]["year"] == 2024  # Ordered desc

    def test_filter_by_year(self, session, sample_data_dir):
        load_all(session, sample_data_dir)
        pub1 = Publication(title="Pub 2024", year=2024)
        pub2 = Publication(title="Pub 2023", year=2023)
        session.add_all([pub1, pub2])
        session.flush()

        pubs = get_publications_by_year(session, year=2023)
        assert len(pubs) == 1
        assert pubs[0]["title"] == "Pub 2023"


class TestGetAllDatasets:
    def test_get_datasets(self, session, sample_data_dir):
        load_all(session, sample_data_dir)
        datasets = get_all_datasets(session)

        assert len(datasets) == 1
        assert datasets[0]["accession"] == "GSE000001"


class TestExportFullReport:
    def test_export_to_dict(self, session, sample_data_dir):
        load_all(session, sample_data_dir)
        report = export_full_report(session)

        assert "labs" in report
        assert "publications" in report
        assert "datasets" in report
        assert len(report["labs"]) == 2

    def test_export_to_file(self, session, sample_data_dir, tmp_path):
        load_all(session, sample_data_dir)
        output = tmp_path / "report.json"
        report = export_full_report(session, output)

        assert output.exists()
        assert len(report["labs"]) == 2

    def test_report_contains_members(self, session, sample_data_dir):
        load_all(session, sample_data_dir)
        report = export_full_report(session)

        alpha_lab = next(lab for lab in report["labs"] if lab["lab_id"] == "lab_alpha")
        assert len(alpha_lab["members"]) == 3
