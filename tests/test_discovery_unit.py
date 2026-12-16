import requests
from research_pilot.models import ResearchPaper
from research_pilot.utils.http import http_get
from research_pilot.discovery.deduplication import _norm_doi, _norm_arxiv, _norm_title, is_duplicate, deduplicate_papers
from research_pilot.discovery.cache import normalize_query, generate_cache_id
from research_pilot.discovery.arxiv import build_arxiv_query
from research_pilot.discovery.openalex import _rebuild_abstract

import unittest
from unittest.mock import patch, Mock


class TestResearchPilot(unittest.TestCase):

    # Helper function to create controlled paper objects
    def make_paper(self, **kwargs):

        data = {
            "paper_id": "arxiv:001",
            "title": "Artificial Intelligence in Cybersecurity",
            "source": "arxiv"
        }

        data.update(kwargs)

        return ResearchPaper(**data)

    # ==========================================
    # 1. IDENTIFIER NORMALIZATION
    # ==========================================

    def test_doi_normalization(self):

        self.assertEqual(
            _norm_doi("https://doi.org/10.1234/ABC"),
            "10.1234/abc"
        )

        self.assertEqual(
            _norm_doi("DOI: 10.1234/ABC"),
            "10.1234/abc"
        )

        self.assertIsNone(_norm_doi(None))

    def test_arxiv_normalization(self):

        self.assertEqual(
            _norm_arxiv("2401.12345v2"),
            "2401.12345"
        )

        self.assertIsNone(_norm_arxiv(None))

    def test_title_normalization(self):

        self.assertEqual(
            _norm_title("AI: In Cybersecurity!"),
            "ai in cybersecurity"
        )

    # ==========================================
    # 2. DEDUPLICATION
    # ==========================================

    def test_duplicate_by_doi(self):

        a = self.make_paper(
            doi="https://doi.org/10.1234/ABC"
        )

        b = self.make_paper(
            paper_id="s2:002",
            title="Different Title",
            source="semantic_scholar",
            doi="10.1234/abc"
        )

        self.assertTrue(is_duplicate(a, b))

    def test_duplicate_by_arxiv_id(self):

        a = self.make_paper(
            arxiv_id="2401.12345v1"
        )

        b = self.make_paper(
            paper_id="s2:002",
            title="Different Title",
            source="semantic_scholar",
            arxiv_id="2401.12345v2"
        )

        self.assertTrue(is_duplicate(a, b))

    def test_duplicate_by_paper_id(self):

        a = self.make_paper()

        b = self.make_paper(
            title="Different Title"
        )

        self.assertTrue(is_duplicate(a, b))

    def test_duplicate_by_title(self):

        a = self.make_paper()

        b = self.make_paper(
            paper_id="openalex:002",
            source="openalex",
            title="ARTIFICIAL INTELLIGENCE IN CYBERSECURITY!"
        )

        self.assertTrue(is_duplicate(a, b))

    def test_different_papers(self):

        a = self.make_paper()

        b = self.make_paper(
            paper_id="arxiv:002",
            title="Deep Learning in Healthcare"
        )

        self.assertFalse(is_duplicate(a, b))

    def test_conflicting_dois(self):

        a = self.make_paper(
            doi="10.1234/001"
        )

        b = self.make_paper(
            paper_id="s2:002",
            doi="10.1234/002"
        )

        # Identical titles but different DOIs
        self.assertFalse(is_duplicate(a, b))

    def test_untitled_papers(self):

        a = self.make_paper(
            title="Untitled"
        )

        b = self.make_paper(
            paper_id="arxiv:002",
            title="Untitled"
        )

        self.assertFalse(is_duplicate(a, b))

    # ==========================================
    # 3. METADATA MERGING
    # ==========================================

    def test_metadata_merging(self):

        a = self.make_paper(
            abstract=None,
            authors=[],
            pdf_url=None
        )

        b = self.make_paper(
            paper_id="s2:002",
            source="semantic_scholar",
            abstract="Sample research abstract.",
            authors=["Author One"],
            pdf_url="https://example.com/paper.pdf",
            citation_count=25,
            doi="10.1234/001"
        )

        merged = deduplicate_papers([a, b])

        self.assertEqual(len(merged), 1)

        paper = merged[0]

        self.assertEqual(
            paper.abstract,
            "Sample research abstract."
        )

        self.assertEqual(paper.authors, ["Author One"])

        self.assertEqual(
            paper.pdf_url,
            "https://example.com/paper.pdf"
        )

        self.assertEqual(paper.citation_count, 25)
        self.assertEqual(paper.doi, "10.1234/001")

        self.assertEqual(
            set(paper.sources),
            {"arxiv", "semantic_scholar"}
        )

        self.assertEqual(
            paper.external_ids["arxiv"],
            "arxiv:001"
        )

        self.assertEqual(
            paper.external_ids["semantic_scholar"],
            "s2:002"
        )

    def test_original_objects_unchanged(self):

        a = self.make_paper(abstract=None)

        b = self.make_paper(
            paper_id="s2:002",
            source="semantic_scholar",
            abstract="New abstract"
        )

        deduplicate_papers([a, b])

        self.assertIsNone(a.abstract)
        self.assertEqual(a.sources, [])
        self.assertEqual(a.external_ids, {})

    def test_existing_metadata_preserved(self):

        a = self.make_paper(
            abstract="Original abstract"
        )

        b = self.make_paper(
            paper_id="s2:002",
            source="semantic_scholar",
            abstract="Alternative abstract"
        )

        merged = deduplicate_papers([a, b])

        self.assertEqual(
            merged[0].abstract,
            "Original abstract"
        )

    def test_empty_deduplication(self):

        self.assertEqual(deduplicate_papers([]), [])

    # ==========================================
    # 4. QUERY NORMALIZATION AND CACHE ID
    # ==========================================

    def test_query_normalization(self):

        self.assertEqual(
            normalize_query("  AI   in CYBERSECURITY  "),
            "ai in cybersecurity"
        )

    def test_same_query_same_cache_id(self):

        a = generate_cache_id("AI in Cybersecurity", 8)
        b = generate_cache_id("  ai in cybersecurity ", 8)

        self.assertEqual(a, b)

    def test_different_queries_different_cache_ids(self):

        a = generate_cache_id("AI in Cybersecurity", 8)
        b = generate_cache_id("AI in Healthcare", 8)

        self.assertNotEqual(a, b)

    def test_different_search_limits(self):

        a = generate_cache_id("AI in Cybersecurity", 8)
        b = generate_cache_id("AI in Cybersecurity", 15)

        self.assertNotEqual(a, b)

    def test_cache_id_format(self):

        cache_id = generate_cache_id("AI", 10)

        self.assertRegex(cache_id, r"^[a-f0-9]{64}$")

    # ==========================================
    # 5. API RELIABILITY
    # ==========================================

    def mock_response(self, status_code, headers=None):

        response = Mock()
        response.status_code = status_code
        response.headers = headers or {}

        if status_code >= 400:

            response.raise_for_status.side_effect = (
                requests.exceptions.HTTPError(
                    f"HTTP {status_code}"
                )
            )

        return response

    @patch("time.sleep")
    @patch("requests.get")
    def test_successful_http_request(self, mock_get, mock_sleep):

        success = self.mock_response(200)
        mock_get.return_value = success

        result = http_get("https://example.com")

        self.assertIs(result, success)
        self.assertEqual(mock_get.call_count, 1)
        mock_sleep.assert_not_called()

    @patch("time.sleep")
    @patch("requests.get")
    def test_retry_http_429(self, mock_get, mock_sleep):

        success = self.mock_response(200)

        mock_get.side_effect = [
            self.mock_response(429),
            success
        ]

        result = http_get(
            "https://example.com",
            retries=3
        )

        self.assertIs(result, success)
        self.assertEqual(mock_get.call_count, 2)
        mock_sleep.assert_called_once()

    @patch("time.sleep")
    @patch("requests.get")
    def test_retry_server_error(self, mock_get, mock_sleep):

        success = self.mock_response(200)

        mock_get.side_effect = [
            self.mock_response(503),
            success
        ]

        result = http_get(
            "https://example.com",
            retries=3
        )

        self.assertIs(result, success)
        self.assertEqual(mock_get.call_count, 2)

    @patch("time.sleep")
    @patch("requests.get")
    def test_retry_timeout(self, mock_get, mock_sleep):

        success = self.mock_response(200)

        mock_get.side_effect = [
            requests.exceptions.Timeout("Timeout"),
            success
        ]

        result = http_get(
            "https://example.com",
            retries=3
        )

        self.assertIs(result, success)
        self.assertEqual(mock_get.call_count, 2)

    @patch("time.sleep")
    @patch("requests.get")
    def test_retry_connection_error(self, mock_get, mock_sleep):

        success = self.mock_response(200)

        mock_get.side_effect = [
            requests.exceptions.ConnectionError("Disconnected"),
            success
        ]

        result = http_get(
            "https://example.com",
            retries=3
        )

        self.assertIs(result, success)
        self.assertEqual(mock_get.call_count, 2)

    @patch("time.sleep")
    @patch("requests.get")
    def test_retry_exhaustion(self, mock_get, mock_sleep):

        mock_get.return_value = self.mock_response(429)

        with self.assertRaises(requests.exceptions.HTTPError):

            http_get(
                "https://example.com",
                retries=3
            )

        self.assertEqual(mock_get.call_count, 3)
        self.assertEqual(mock_sleep.call_count, 2)

    @patch("time.sleep")
    @patch("requests.get")
    def test_non_retryable_error(self, mock_get, mock_sleep):

        mock_get.return_value = self.mock_response(404)

        with self.assertRaises(requests.exceptions.HTTPError):

            http_get(
                "https://example.com",
                retries=3
            )

        self.assertEqual(mock_get.call_count, 1)
        mock_sleep.assert_not_called()

    @patch("random.uniform", return_value=0)
    @patch("time.sleep")
    @patch("requests.get")
    def test_retry_after_header(
        self, mock_get, mock_sleep, mock_random
    ):

        mock_get.side_effect = [
            self.mock_response(
                429,
                headers={"Retry-After": "5"}
            ),
            self.mock_response(200)
        ]

        http_get(
            "https://example.com",
            retries=3
        )

        mock_sleep.assert_called_once_with(5.0)

    @patch("random.uniform", return_value=0)
    @patch("time.sleep")
    @patch("requests.get")
    def test_exponential_backoff(
        self, mock_get, mock_sleep, mock_random
    ):

        mock_get.side_effect = [
            self.mock_response(429),
            self.mock_response(503),
            self.mock_response(200)
        ]

        http_get(
            "https://example.com",
            retries=3,
            backoff=2.0
        )

        delays = [
            call.args[0]
            for call in mock_sleep.call_args_list
        ]

        self.assertEqual(delays, [1.0, 2.0])

    # ==========================================
    # 6. PROVIDER UTILITIES
    # ==========================================

    def test_arxiv_query_builder(self):

        self.assertEqual(
            build_arxiv_query("ai agents cybersecurity"),
            "all:ai AND all:agents AND all:cybersecurity"
        )

    def test_openalex_abstract_reconstruction(self):

        inverted_index = {
            "research": [2],
            "AI": [0],
            "in": [1]
        }

        self.assertEqual(
            _rebuild_abstract(inverted_index),
            "AI in research"
        )

    def test_missing_abstract(self):

        self.assertIsNone(_rebuild_abstract(None))
        self.assertIsNone(_rebuild_abstract({}))
