import unittest, tempfile
from unittest.mock import patch, Mock
from pathlib import Path
import pymupdf
from research_pilot.models import ResearchPaper
from research_pilot.document_processing.cache import acquire_pdf
from research_pilot.document_processing.candidates import filter_pdf_candidates
from research_pilot.document_processing.validator import validate_pdf
from research_pilot.document_processing.cleaner import clean_page_text
from research_pilot.document_processing.pipeline import process_paper, load_document, process_papers
class TestPDFPipeline(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.paper = ResearchPaper(
            paper_id="test:1", title="Test", source="arxiv",
            pdf_url="https://example.com/test.pdf")
        scope = patch.dict(acquire_pdf.__globals__, {
            "PDF_DIR": self.root, "DOCUMENT_DIR": self.root})
        scope.start()
        pipeline_patch = patch("research_pilot.document_processing.pipeline.DOCUMENT_DIR", self.root)
        pipeline_patch.start()
        self.addCleanup(pipeline_patch.stop)
        self.addCleanup(scope.stop)

    def fixture(self, url, destination):
        with pymupdf.open() as doc:
            doc.new_page().insert_text((72, 72), "AI research")
            doc.save(destination)
        return Path(destination).stat().st_size

    def test_candidates(self):
        missing = self.paper.model_copy(update={"pdf_url": None})
        self.assertEqual(filter_pdf_candidates([self.paper, missing]),
                         ([self.paper], [missing]))

    def test_invalid_pdf(self):
        path = self.root / "bad.pdf"
        path.write_text("<html>Login</html>")
        with self.assertRaises(ValueError):
            validate_pdf(path)

    def test_cleaning(self):
        self.assertEqual(clean_page_text(" A   B\n\n\nC "),
                         "A B\n\nC")

    def test_cache_and_refresh(self):
        with patch.dict(acquire_pdf.__globals__, {
                "download_pdf": Mock(side_effect=self.fixture)}):
            first = acquire_pdf(self.paper)
            self.assertEqual(acquire_pdf(self.paper), first)
            acquire_pdf.__globals__["download_pdf"].assert_called_once()
            before = first.read_bytes()
            acquire_pdf.__globals__["download_pdf"].side_effect = ValueError("Failed")
            with self.assertRaises(ValueError):
                acquire_pdf(self.paper, refresh=True)
            self.assertEqual(first.read_bytes(), before)

    def test_persistence(self):
        with patch.dict(acquire_pdf.__globals__, {
                "download_pdf": self.fixture}):
            record = process_paper(self.paper)
            self.assertEqual(load_document(self.paper), record)
            self.assertEqual(record["pages"][0]["page_number"], 1)
            self.assertIn("AI research", record["pages"][0]["text"])

    def test_partial_batch(self):
        bad = self.paper.model_copy(update={"paper_id": "bad"})
        with patch.dict(process_papers.__globals__, {
                "process_paper": Mock(side_effect=[
                    {"status": "processed"}, ValueError("bad")])}):
            records, failures, skipped = process_papers([self.paper, bad])
            self.assertEqual((len(records), len(failures), len(skipped)),
                             (1, 1, 0))
            self.assertTrue((self.root / "latest_errors.jsonl").exists())
