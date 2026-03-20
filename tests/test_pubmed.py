"""Tests for PubMed fetcher (using mocked Entrez calls)."""

from unittest.mock import MagicMock, patch

from labdb.models import Lab, Member, Publication
from labdb.pubmed import link_publications_to_members, parse_record_to_publication


class TestParseRecord:
    def test_parse_basic_record(self):
        record = {
            "TI": "Test Publication Title",
            "PMID": "12345678",
            "DP": "2024 Jan",
            "JT": "Journal of Testing",
            "AU": ["Smith A", "Jones B"],
            "AB": "This is an abstract.",
            "AID": ["10.1000/test [doi]"],
        }
        pub = parse_record_to_publication(record)

        assert pub.title == "Test Publication Title"
        assert pub.pmid == "12345678"
        assert pub.year == 2024
        assert pub.journal == "Journal of Testing"
        assert pub.doi == "10.1000/test"
        assert pub.authors == ["Smith A", "Jones B"]
        assert pub.abstract == "This is an abstract."

    def test_parse_record_missing_doi(self):
        record = {
            "TI": "No DOI Paper",
            "PMID": "99999999",
            "DP": "2023",
            "AU": ["Author X"],
        }
        pub = parse_record_to_publication(record)

        assert pub.doi is None
        assert pub.year == 2023

    def test_parse_record_no_year(self):
        record = {"TI": "Undated Paper", "PMID": "11111111"}
        pub = parse_record_to_publication(record)

        assert pub.year is None

    def test_parse_record_empty_authors(self):
        record = {"TI": "Solo Paper", "PMID": "22222222", "DP": "2020"}
        pub = parse_record_to_publication(record)

        assert pub.authors == []


class TestLinkPublicationsToMembers:
    def test_link_matching_author(self, session):
        lab = Lab(lab_id="test", name="Test Lab", short_name="TL")
        session.add(lab)
        session.flush()

        member = Member(full_name="Mario Fraga", role="PI", lab_id=lab.id)
        pub = Publication(title="Test Pub", authors=["Fraga MF", "Smith A"], year=2024)
        session.add_all([member, pub])
        session.flush()

        links = link_publications_to_members(session)

        assert links == 1
        assert member in pub.members

    def test_no_match_different_author(self, session):
        lab = Lab(lab_id="test", name="Test Lab", short_name="TL")
        session.add(lab)
        session.flush()

        member = Member(full_name="Mario Fraga", role="PI", lab_id=lab.id)
        pub = Publication(title="Test Pub", authors=["Smith A", "Jones B"], year=2024)
        session.add_all([member, pub])
        session.flush()

        links = link_publications_to_members(session)

        assert links == 0

    def test_no_duplicate_links(self, session):
        lab = Lab(lab_id="test", name="Test Lab", short_name="TL")
        session.add(lab)
        session.flush()

        member = Member(full_name="Mario Fraga", role="PI", lab_id=lab.id)
        pub = Publication(title="Test Pub", authors=["Fraga MF"], year=2024)
        pub.members.append(member)
        session.add_all([member, pub])
        session.flush()

        links = link_publications_to_members(session)
        assert links == 0


class TestSearchPubmed:
    @patch("labdb.pubmed.Entrez")
    @patch("labdb.pubmed.time.sleep")
    def test_search_pubmed(self, mock_sleep, mock_entrez):
        from labdb.pubmed import search_pubmed

        mock_handle = MagicMock()
        mock_entrez.esearch.return_value = mock_handle
        mock_entrez.read.return_value = {"IdList": ["111", "222", "333"]}

        pmids = search_pubmed('"Test Author"[Author]', max_results=10)

        assert pmids == ["111", "222", "333"]
        mock_entrez.esearch.assert_called_once()


class TestFetchPubmedRecords:
    @patch("labdb.pubmed.Medline")
    @patch("labdb.pubmed.Entrez")
    @patch("labdb.pubmed.time.sleep")
    def test_fetch_records(self, mock_sleep, mock_entrez, mock_medline):
        from labdb.pubmed import fetch_pubmed_records

        mock_handle = MagicMock()
        mock_entrez.efetch.return_value = mock_handle
        mock_medline.parse.return_value = [{"PMID": "111", "TI": "Paper 1"}]

        records = fetch_pubmed_records(["111"])

        assert len(records) == 1
        assert records[0]["PMID"] == "111"

    def test_fetch_empty_list(self):
        from labdb.pubmed import fetch_pubmed_records

        records = fetch_pubmed_records([])
        assert records == []
