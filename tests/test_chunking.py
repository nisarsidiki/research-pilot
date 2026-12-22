"""Nine original lab tests, plus module integration regressions."""
import unittest
from copy import deepcopy
from pathlib import Path
import tempfile
import json
from unittest.mock import patch, Mock
from research_pilot.config import Settings
from research_pilot.retrieval.chunking import (
    build_chunks, chunk_document, process_document, load_processed_document,
    evaluate, persist_chunks, read_chunks)
from research_pilot.retrieval.chunking.strategies import windows, hierarchical
from research_pilot.retrieval.chunking.tokenizer import make_token_counter

fixture = {'schema_version':1,'status':'processed',
           'paper':{'paper_id':'test','title':'Test paper'},
           'pdf_sha256':'a'*64,
           'pages':[{'page_number':1,'text':'Alpha. Beta. Gamma. '*30},
                    {'page_number':2,'text':'   '},
                    {'page_number':3,'text':'Unicode café. '*20}]}

class TestChunking(unittest.TestCase):
    def test_fixed(self):
        self.assertEqual(list(windows('abcdef',3)),[(0,3),(3,6)])
    def test_overlap(self):
        self.assertEqual(list(windows('abcdefgh',5,2)),[(0,5),(3,8)])
    def test_empty(self):
        self.assertEqual(list(windows('',5)),[])
    def test_invalid(self):
        for size,overlap in [(0,0),(5,5),(5,-1)]:
            with self.assertRaises(ValueError):
                list(windows('abc',size,overlap))
    def test_coverage(self):
        for s in ('fixed','sliding','sentence','hierarchical','token'):
            cs=build_chunks(fixture,s,40,0 if s=='fixed' else 5,
                15,counter=len,tokenizer_id='fake')
            self.assertEqual(evaluate(fixture,cs)['coverage'],1)
            self.assertTrue(all(len(c.text)<=40 for c in cs))
            self.assertNotIn(2,{c.page_number for c in cs})
            self.assertEqual(len(cs),len({c.chunk_id for c in cs}))
            if s=='token':
                self.assertTrue(all(c.token_count<=15 for c in cs))
    def test_identity(self):
        a=build_chunks(fixture)
        self.assertEqual(a,build_chunks(fixture))
        self.assertNotEqual(a[0].chunk_id,build_chunks(fixture,size=400)[0].chunk_id)
        changed=deepcopy(fixture)
        changed['pages'][0]['text']+='new'
        self.assertNotEqual(a[0].chunk_id,build_chunks(changed)[0].chunk_id)
    def test_long_unbroken(self):
        self.assertEqual(list(hierarchical('x'*9,5,2)),[(0,5),(3,8),(6,9)])
    def test_bad_page(self):
        changed=deepcopy(fixture)
        changed['pages'][1]['page_number']=1
        with self.assertRaises(ValueError):
            build_chunks(changed)
    def test_roundtrip(self):
        cs=build_chunks(fixture)
        with tempfile.TemporaryDirectory() as tmp:
            path,status=persist_chunks(cs,tmp)
            self.assertEqual(read_chunks(path),cs)
            self.assertEqual(persist_chunks(cs,tmp)[1],'verified existing')
            path.write_text('broken',encoding='utf-8')
            self.assertEqual(persist_chunks(cs,tmp)[1],'written')
            self.assertEqual(read_chunks(path),cs)

class TestChunkingIntegration(unittest.TestCase):
    @patch("research_pilot.retrieval.chunking.pipeline.make_token_counter",
           return_value=(len, "fake@v1"))
    def test_default_token(self, factory):
        chunks = chunk_document(fixture, size=40, overlap=5, budget=15)
        factory.assert_called_once()
        self.assertTrue(all(c.strategy == "token" and
                            c.token_count <= 15 for c in chunks))
        self.assertEqual(evaluate(fixture, chunks)["coverage"], 1)

    @patch("research_pilot.retrieval.chunking.pipeline.make_token_counter")
    def test_fixed_does_not_load_tokenizer(self, factory):
        chunks = chunk_document(fixture, strategy="fixed", size=40)
        factory.assert_not_called()
        self.assertEqual(evaluate(fixture, chunks)["redundancy"], 1)

    @patch("research_pilot.retrieval.chunking.tokenizer.load_tokenizer")
    def test_real_counter_contract(self, loader):
        tokenizer = Mock()
        tokenizer.encode.return_value = [101, 9, 102]
        loader.return_value = tokenizer
        counter, identity = make_token_counter("model", "revision")
        self.assertEqual(counter("abc"), 3)
        self.assertEqual(identity, "model@revision")
        tokenizer.encode.assert_called_once_with(
            "abc", add_special_tokens=True, truncation=False)

    def test_phase2_file_to_chunk_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "paper.jsonl"
            path.write_text(json.dumps(fixture)+"\n", encoding="utf-8")
            doc = load_processed_document(path)
            chunks, out, status = process_document(doc, directory=Path(tmp)/"chunks",
                size=40, overlap=5, budget=15, counter=len, tokenizer_id="fake")
            self.assertEqual(status, "written")
            self.assertEqual(read_chunks(out), chunks)
            self.assertEqual(process_document(doc, directory=out.parent, size=40,
                overlap=5, budget=15, counter=len, tokenizer_id="fake")[2],
                "verified existing")

    def test_config_directory(self):
        cfg = Settings(PROJECT_ROOT=Path("/tmp/researchpilot-test"),
                       PROCESSED_DIR=Path("/tmp/researchpilot-test/processed"),
                       CHUNK_DIR=None)
        self.assertEqual(cfg.CHUNK_DIR, cfg.PROCESSED_DIR / "chunks")

    def test_invalid_source_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "latest_errors.jsonl"
            path.write_text('{"error":"example"}\n', encoding="utf-8")
            with self.assertRaises(ValueError):
                load_processed_document(path)
