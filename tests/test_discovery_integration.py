import json
from research_pilot.models import ResearchPaper
from research_pilot.discovery.service import get_papers
from research_pilot.discovery.cache import generate_cache_id

import unittest
import tempfile
import io

from pathlib import Path
from unittest.mock import patch
from contextlib import redirect_stdout


class TestDiscoveryIntegration(unittest.TestCase):

    # ==========================================
    # TEST ENVIRONMENT
    # ==========================================

    def setUp(self):

        # Create isolated temporary storage
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)

        self.test_dir = Path(self.temp_dir.name)

        # Redirect production storage to temporary storage
        self.storage_patch = patch.dict(
            get_papers.__globals__,
            {"PROCESSED_DIR": self.test_dir}
        )

        self.storage_patch.start()
        cache_patch = patch("research_pilot.discovery.cache.PROCESSED_DIR", self.test_dir)
        cache_patch.start()
        self.addCleanup(cache_patch.stop)
        self.addCleanup(self.storage_patch.stop)

        # Suppress routine search messages
        self.output = io.StringIO()

        self.output_patch = redirect_stdout(self.output)
        self.output_patch.__enter__()

        self.addCleanup(
            self.output_patch.__exit__,
            None, None, None
        )

        self.query = "AI in Cybersecurity"
        self.per_source = 3

        self.paper = ResearchPaper(
            paper_id="arxiv:001",
            title="AI in Cybersecurity",
            source="arxiv",
            sources=["arxiv"],
            external_ids={"arxiv": "arxiv:001"}
        )

    # Helper to retrieve generated file paths
    def cache_paths(self, query=None, per_source=None):

        query = query if query is not None else self.query

        per_source = (
            per_source if per_source is not None
            else self.per_source
        )

        name = generate_cache_id(query, per_source)

        return (
            self.test_dir / f"{name}.jsonl",
            self.test_dir / f"{name}.meta.json",
            self.test_dir / f"{name}.failed.json"
        )

    # Helper to read metadata
    def read_metadata(self, path):

        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)

    # ==========================================
    # 1. INITIAL SEARCH AND PERSISTENCE
    # ==========================================

    @patch("research_pilot.discovery.service.discover_papers")
    def test_initial_search(self, mock_discover):

        mock_discover.return_value = ([self.paper], {})

        papers, errors = get_papers(
            self.query, self.per_source
        )

        papers_path, meta_path, _ = self.cache_paths()

        self.assertTrue(papers_path.exists())
        self.assertTrue(meta_path.exists())

        self.assertEqual(len(papers), 1)
        self.assertEqual(errors, {})

        metadata = self.read_metadata(meta_path)

        self.assertEqual(metadata["status"], "completed")
        self.assertEqual(metadata["paper_count"], 1)
        self.assertEqual(metadata["query"], self.query)
        self.assertEqual(metadata["errors"], {})

        mock_discover.assert_called_once()

    # ==========================================
    # 2. CACHE RETRIEVAL
    # ==========================================

    @patch("research_pilot.discovery.service.discover_papers")
    def test_cached_search(self, mock_discover):

        mock_discover.return_value = ([self.paper], {})

        original, _ = get_papers(
            self.query, self.per_source
        )

        mock_discover.reset_mock()

        cached, errors = get_papers(
            self.query, self.per_source
        )

        mock_discover.assert_not_called()

        self.assertEqual(cached, original)
        self.assertEqual(errors, {})

    # ==========================================
    # 3. NORMALIZED QUERY CACHE MATCHING
    # ==========================================

    @patch("research_pilot.discovery.service.discover_papers")
    def test_normalized_query_cache(self, mock_discover):

        mock_discover.return_value = ([self.paper], {})

        get_papers(self.query, self.per_source)

        mock_discover.reset_mock()

        papers, _ = get_papers(
            "  AI   IN cybersecurity  ",
            self.per_source
        )

        mock_discover.assert_not_called()
        self.assertEqual(papers, [self.paper])

    # ==========================================
    # 4. DIFFERENT QUERY ISOLATION
    # ==========================================

    @patch("research_pilot.discovery.service.discover_papers")
    def test_different_queries(self, mock_discover):

        second_paper = self.paper.model_copy(
            update={
                "paper_id": "arxiv:002",
                "title": "AI in Healthcare"
            }
        )

        mock_discover.side_effect = [
            ([self.paper], {}),
            ([second_paper], {})
        ]

        get_papers(self.query, self.per_source)

        get_papers("AI in Healthcare", self.per_source)

        self.assertEqual(mock_discover.call_count, 2)

        first_path, _, _ = self.cache_paths()

        second_path, _, _ = self.cache_paths(
            query="AI in Healthcare"
        )

        self.assertNotEqual(first_path, second_path)

        self.assertTrue(first_path.exists())
        self.assertTrue(second_path.exists())

        # Verify original cache remains unchanged
        original, _ = get_papers(
            self.query, self.per_source
        )

        self.assertEqual(original, [self.paper])
        self.assertEqual(mock_discover.call_count, 2)

    # ==========================================
    # 5. DIFFERENT SEARCH LIMITS
    # ==========================================

    @patch("research_pilot.discovery.service.discover_papers")
    def test_different_search_limits(self, mock_discover):

        mock_discover.return_value = ([self.paper], {})

        get_papers(self.query, per_source=3)
        get_papers(self.query, per_source=5)

        self.assertEqual(mock_discover.call_count, 2)

        path_a, _, _ = self.cache_paths(per_source=3)
        path_b, _, _ = self.cache_paths(per_source=5)

        self.assertNotEqual(path_a, path_b)

        self.assertTrue(path_a.exists())
        self.assertTrue(path_b.exists())

    # ==========================================
    # 6. PARTIAL FAILURE PERSISTENCE
    # ==========================================

    @patch("research_pilot.discovery.service.discover_papers")
    def test_partial_failure(self, mock_discover):

        expected_errors = {
            "semantic_scholar": "HTTP 429"
        }

        mock_discover.return_value = (
            [self.paper], expected_errors
        )

        papers, errors = get_papers(
            self.query, self.per_source
        )

        papers_path, meta_path, _ = self.cache_paths()

        self.assertTrue(papers_path.exists())
        self.assertTrue(meta_path.exists())

        self.assertEqual(papers, [self.paper])
        self.assertEqual(errors, expected_errors)

        metadata = self.read_metadata(meta_path)

        self.assertEqual(metadata["status"], "partial")
        self.assertEqual(metadata["errors"], expected_errors)
        self.assertEqual(metadata["paper_count"], 1)

    # ==========================================
    # 7. RELOAD PARTIAL RESULTS
    # ==========================================

    @patch("research_pilot.discovery.service.discover_papers")
    def test_reload_partial_cache(self, mock_discover):

        expected_errors = {
            "semantic_scholar": "HTTP 429"
        }

        mock_discover.return_value = (
            [self.paper], expected_errors
        )

        get_papers(self.query, self.per_source)

        mock_discover.reset_mock()

        papers, errors = get_papers(
            self.query, self.per_source
        )

        mock_discover.assert_not_called()

        self.assertEqual(papers, [self.paper])
        self.assertEqual(errors, expected_errors)

    # ==========================================
    # 8. SUCCESSFUL REFRESH
    # ==========================================

    @patch("research_pilot.discovery.service.discover_papers")
    def test_successful_refresh(self, mock_discover):

        second_paper = self.paper.model_copy(
            update={
                "paper_id": "arxiv:002",
                "title": "New Cybersecurity Research"
            }
        )

        mock_discover.side_effect = [
            ([self.paper], {"semantic_scholar": "HTTP 429"}),
            ([self.paper, second_paper], {})
        ]

        get_papers(self.query, self.per_source)

        papers, errors = get_papers(
            self.query,
            self.per_source,
            refresh=True
        )

        self.assertEqual(mock_discover.call_count, 2)
        self.assertEqual(len(papers), 2)
        self.assertEqual(errors, {})

        _, meta_path, _ = self.cache_paths()

        metadata = self.read_metadata(meta_path)

        self.assertEqual(metadata["status"], "completed")
        self.assertEqual(metadata["paper_count"], 2)
        self.assertEqual(metadata["errors"], {})

        cached, _ = get_papers(
            self.query, self.per_source
        )

        self.assertEqual(cached, papers)
        self.assertEqual(mock_discover.call_count, 2)

    # ==========================================
    # 9. FAILED REFRESH AND CACHE PRESERVATION
    # ==========================================

    @patch("research_pilot.discovery.service.discover_papers")
    def test_failed_refresh(self, mock_discover):

        expected_errors = {
            "arxiv": "Timeout",
            "semantic_scholar": "HTTP 429",
            "openalex": "HTTP 503"
        }

        mock_discover.side_effect = [
            ([self.paper], {}),
            ([], expected_errors)
        ]

        get_papers(self.query, self.per_source)

        papers_path, meta_path, failed_path = (
            self.cache_paths()
        )

        original_papers = papers_path.read_bytes()
        original_metadata = meta_path.read_bytes()

        papers, errors = get_papers(
            self.query,
            self.per_source,
            refresh=True
        )

        self.assertEqual(papers, [])
        self.assertEqual(errors, expected_errors)

        self.assertTrue(failed_path.exists())

        self.assertEqual(
            papers_path.read_bytes(),
            original_papers
        )

        self.assertEqual(
            meta_path.read_bytes(),
            original_metadata
        )

        failure_metadata = self.read_metadata(failed_path)

        self.assertEqual(failure_metadata["status"], "failed")

        self.assertEqual(
            failure_metadata["errors"],
            expected_errors
        )

        cached, _ = get_papers(
            self.query, self.per_source
        )

        self.assertEqual(cached, [self.paper])
        self.assertEqual(mock_discover.call_count, 2)

    # ==========================================
    # 10. RECOVERY AFTER FAILED REFRESH
    # ==========================================

    @patch("research_pilot.discovery.service.discover_papers")
    def test_recovery_after_failure(self, mock_discover):

        mock_discover.side_effect = [
            ([self.paper], {}),
            ([], {
                "arxiv": "Timeout",
                "semantic_scholar": "HTTP 429",
                "openalex": "HTTP 503"
            }),
            ([self.paper], {})
        ]

        get_papers(self.query, self.per_source)

        get_papers(
            self.query, self.per_source, refresh=True
        )

        _, _, failed_path = self.cache_paths()

        self.assertTrue(failed_path.exists())

        get_papers(
            self.query, self.per_source, refresh=True
        )

        self.assertFalse(failed_path.exists())

    # ==========================================
    # 11. SUCCESSFUL SEARCH WITH ZERO RESULTS
    # ==========================================

    @patch("research_pilot.discovery.service.discover_papers")
    def test_empty_search_results(self, mock_discover):

        mock_discover.return_value = ([], {})

        papers, errors = get_papers(
            self.query, self.per_source
        )

        self.assertEqual(papers, [])
        self.assertEqual(errors, {})

        papers_path, meta_path, _ = self.cache_paths()

        self.assertTrue(papers_path.exists())

        metadata = self.read_metadata(meta_path)

        self.assertEqual(metadata["status"], "completed")
        self.assertEqual(metadata["paper_count"], 0)

        mock_discover.reset_mock()

        cached, errors = get_papers(
            self.query, self.per_source
        )

        mock_discover.assert_not_called()

        self.assertEqual(cached, [])
        self.assertEqual(errors, {})

    # ==========================================
    # 12. INVALID QUERY
    # ==========================================

    @patch("research_pilot.discovery.service.discover_papers")
    def test_invalid_query(self, mock_discover):

        with self.assertRaises(ValueError):

            get_papers("   ", self.per_source)

        mock_discover.assert_not_called()

    # ==========================================
    # 13. INVALID SEARCH LIMIT
    # ==========================================

    @patch("research_pilot.discovery.service.discover_papers")
    def test_invalid_search_limit(self, mock_discover):

        with self.assertRaises(ValueError):

            get_papers(self.query, per_source=0)

        mock_discover.assert_not_called()
