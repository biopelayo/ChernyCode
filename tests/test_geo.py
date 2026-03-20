"""Tests for GEO dataset fetcher (using mocked Entrez calls)."""

from unittest.mock import MagicMock, patch

from labdb.geo import fetch_datasets_for_query, fetch_geo_summaries, search_geo
from labdb.models import Dataset, Lab


class TestSearchGeo:
    @patch("labdb.geo.Entrez")
    @patch("labdb.geo.time.sleep")
    def test_search_geo(self, mock_sleep, mock_entrez):
        mock_handle = MagicMock()
        mock_entrez.esearch.return_value = mock_handle
        mock_entrez.read.return_value = {"IdList": ["200099001", "200099002"]}

        geo_ids = search_geo("test query", max_results=10)

        assert geo_ids == ["200099001", "200099002"]
        mock_entrez.esearch.assert_called_once()


class TestFetchGeoSummaries:
    @patch("labdb.geo.Entrez")
    @patch("labdb.geo.time.sleep")
    def test_fetch_summaries(self, mock_sleep, mock_entrez):
        mock_handle = MagicMock()
        mock_entrez.esummary.return_value = mock_handle
        mock_entrez.read.return_value = [
            {
                "Accession": "GSE123456",
                "title": "Test GEO Dataset",
                "summary": "A test summary",
                "taxon": "Homo sapiens",
                "gdsType": "Expression profiling by array",
            }
        ]

        summaries = fetch_geo_summaries(["200099001"])

        assert len(summaries) == 1
        assert summaries[0]["accession"] == "GSE123456"
        assert summaries[0]["taxon"] == "Homo sapiens"

    def test_fetch_empty_list(self):
        summaries = fetch_geo_summaries([])
        assert summaries == []


class TestFetchDatasetsForQuery:
    @patch("labdb.geo.fetch_geo_summaries")
    @patch("labdb.geo.search_geo")
    def test_fetch_and_store(self, mock_search, mock_summaries, session):
        lab = Lab(lab_id="test_lab", name="Test Lab", short_name="TL")
        session.add(lab)
        session.flush()

        mock_search.return_value = ["200099001"]
        mock_summaries.return_value = [
            {
                "accession": "GSE999999",
                "title": "New Dataset",
                "summary": "Summary text",
                "taxon": "Pinus radiata",
            }
        ]

        datasets = fetch_datasets_for_query(session, "test query", lab_id=lab.id)

        assert len(datasets) == 1
        assert datasets[0].accession == "GSE999999"
        assert datasets[0].organism == "Pinus radiata"

    @patch("labdb.geo.fetch_geo_summaries")
    @patch("labdb.geo.search_geo")
    def test_skip_existing_dataset(self, mock_search, mock_summaries, session):
        lab = Lab(lab_id="test_lab", name="Test Lab", short_name="TL")
        session.add(lab)
        session.flush()

        existing = Dataset(accession="GSE999999", source="GEO", lab_id=lab.id)
        session.add(existing)
        session.flush()

        mock_search.return_value = ["200099001"]
        mock_summaries.return_value = [{"accession": "GSE999999", "title": "Existing"}]

        datasets = fetch_datasets_for_query(session, "test query", lab_id=lab.id)
        assert len(datasets) == 0

    @patch("labdb.geo.fetch_geo_summaries")
    @patch("labdb.geo.search_geo")
    def test_skip_empty_accession(self, mock_search, mock_summaries, session):
        mock_search.return_value = ["200099001"]
        mock_summaries.return_value = [{"accession": "", "title": "Bad record"}]

        datasets = fetch_datasets_for_query(session, "test query")
        assert len(datasets) == 0
