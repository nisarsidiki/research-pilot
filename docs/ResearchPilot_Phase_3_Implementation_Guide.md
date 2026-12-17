# ResearchPilot — Phase 3 implementation guide

Companion to the executable Colab notebook. Each Python block corresponds to a notebook cell.


# ResearchPilot | Phase 3 — Document chunking
**Colab-first implementation handbook and executable lab**

Run one numbered section at a time. Read the explanation, predict the result, execute the cell, inspect the output, then continue. Do not modify Phase 2 files. This lab is based on the actual Phase 2.9 archive: `document_processing/pipeline.py`, `extractor.py`, `cleaner.py`, `config.py`, and `utils/storage.py`.

## 3.1 — Setup and inspect the input
A chunk is a bounded excerpt of a document. Embedding entire papers loses local specificity and may exceed model input limits. Small chunks improve specificity but may lose context. We will compare strategies before choosing a default. Phase 2 stores one JSON record per paper with `paper`, `pdf_sha256`, `pages`, `status` and `schema_version`. Each page has `page_number` (1-based physical PDF page), `raw_text`, cleaned `text`, and `needs_ocr`. Use cleaned text without modifying it, so offsets remain reproducible. Empty pages are skipped, not invented. No new PDF downloads are necessary.

Open a new Colab notebook in Drive. Run the next cell; the package is not needed for the experimental algorithms, only the existing document files. The path below matches the archived default configuration; adjust if you customized DOCUMENT_DIR.

```python
from google.colab import drive
drive.mount('/content/drive')
from pathlib import Path
import json, hashlib, re, statistics, tempfile, os
from dataclasses import dataclass, asdict
ROOT = Path('/content/drive/MyDrive/ResearchPilot')
DOCUMENT_DIR = ROOT / 'data/processed/documents'
LAB_DIR = ROOT / 'data/processed/chunk_lab'
assert DOCUMENT_DIR.is_dir(), DOCUMENT_DIR
files = sorted(p for p in DOCUMENT_DIR.glob('*.jsonl')
               if p.name != 'latest_errors.jsonl')
assert files, 'Run Phase 2 PDF processing first.'
for i, path in enumerate(files):
    print(i, path.name)
```

```python
# Choose the index of your 27-page document, if available.
selected = files[0]
with selected.open(encoding='utf-8') as f:
    records = [json.loads(line) for line in f if line.strip()]
assert len(records) == 1
record = records[0]
assert record['schema_version'] == 1
assert record['status'] == 'processed'
print(record['paper']['title'])
print('Pages:', len(record['pages']))
print('First page keys:', record['pages'][0].keys())
print(record['pages'][0]['text'][:1000])
```

**Checkpoint:** Confirm the title, page count and readable text. If you have multiple documents, change `files[0]` to the desired index. If a page is scanned, Phase 2 may flag it for OCR; OCR is outside this phase. PDF text order, tables and equations can be imperfect. Do not silently clean them again.

## 3.2 — Data model and identity
Use a frozen dataclass during experimentation to learn the contract without framework overhead. In integration we can retain it or convert to Pydantic. Each chunk stores exact text, paper ID, title, PDF hash, physical page, start/end offsets (Python Unicode characters, end exclusive), strategy, configuration hash and ordinal. Page-local chunks simplify citations; they cannot span pages, a deliberate initial limitation. IDs include a hash of the cleaned source and configuration so changed text or parameters cannot reuse stale chunks. The document fingerprint includes metadata because cached chunks contain title.

```python
def digest(value):
    payload = json.dumps(value, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(payload.encode('utf-8')).hexdigest()

def source_id(doc):
    return digest({'paper': doc['paper'], 'pdf': doc['pdf_sha256'],
                   'pages': [(p['page_number'], p['text'])
                             for p in doc['pages']]})

@dataclass(frozen=True)
class Chunk:
    chunk_id: str
    paper_id: str
    title: str
    pdf_sha256: str
    source_id: str
    page_number: int
    start: int
    end: int
    text: str
    strategy: str
    config_id: str
    ordinal: int
    token_count: int | None = None
```

## 3.3 — Fixed-size character baseline
Slice text into consecutive intervals. Python slicing uses [start, end), so the last chunk can be shorter. This baseline is fast and deterministic but may split words or sentences. Return offsets, not copied strings, so all strategies share a provenance contract.

```python
def validate_window(size, overlap):
    if not isinstance(size, int) or not isinstance(overlap, int):
        raise ValueError('size and overlap must be integers')
    if size <= 0 or not 0 <= overlap < size:
        raise ValueError('Require size > 0 and 0 <= overlap < size')

def windows(text, size=800, overlap=0):
    validate_window(size, overlap)
    start = 0
    while start < len(text):
        end = min(start + size, len(text))
        yield start, end
        if end == len(text):
            break
        start = end - overlap

sample = 'ABCDEFGHIJKLMNO'
print([sample[a:b] for a,b in windows(sample, 5)])
assert list(windows(sample, 5)) == [(0,5),(5,10),(10,15)]
```

## 3.4 — Sliding windows
Overlap repeats the tail of one chunk in the next. With size 5 and overlap 2, stride = 3. This helps when an important statement crosses a boundary, at the cost of redundant embeddings and retrieval results. The existing settings use 800 characters and 150 overlap; treat these as experiment parameters, not token limits. Stop immediately when the end is reached to avoid redundant trailing chunks.

```python
print([sample[a:b] for a,b in windows(sample, 5, 2)])
assert list(windows('abcdefgh', 5, 2)) == [(0,5),(3,8)]
assert list(windows('', 5, 2)) == []
```

## 3.5 — Sentence-aware boundaries
A simple regex recognizes punctuation followed by whitespace. It is intentionally imperfect for abbreviations, decimals, citations and equations. Prefer a sentence boundary within the window, but fall back to a hard cut if no useful boundary exists. Overlap is measured in characters and can begin mid-sentence; this is a boundary-aware baseline, not a linguistic parser. The minimum fill fraction avoids very short chunks except at the end.

```python
def boundary_windows(text, size=800, overlap=150,
                     separators=(r'[.!?]\s+',)):
    validate_window(size, overlap)
    boundaries = [[m.end() for m in re.finditer(pattern, text)]
                  for pattern in separators]
    start = 0
    while start < len(text):
        limit = min(start + size, len(text))
        end = limit
        if limit < len(text):
            minimum = start + max(overlap + 1, size // 2)
            for group in boundaries:
                candidates = [b for b in group if minimum <= b <= limit]
                if candidates:
                    end = candidates[-1]
                    break
        yield start, end
        if end == len(text):
            break
        start = end - overlap

example = 'First sentence. Second sentence is longer. Third sentence.'
print([example[a:b] for a,b in boundary_windows(example, 30, 5)])
```

## 3.6 — Paragraph and hierarchical fallback
Prefer paragraph breaks, then sentence breaks, then whitespace, then characters. This is a bounded hierarchical boundary-selection implementation (a recursive-splitter-inspired alternative, not LangChain's exact recursive algorithm). It preserves contiguous source slices and avoids losing separators. PDF extraction may not preserve paragraphs reliably, so compare the output rather than assuming it is superior.

```python
def hierarchical(text, size=800, overlap=150):
    return boundary_windows(text, size, overlap,
                            (r'\n\s*\n', r'[.!?]\s+', r'\s+'))
print([example[a:b] for a,b in hierarchical(example, 30, 5)])
```

## 3.7 — Token-aware chunking
Characters are not model tokens. A tokenizer maps text to model-specific subword IDs. Our archived configuration names `sentence-transformers/all-MiniLM-L6-v2`; its Sentence Transformers input limit is 256 tokens, including special tokens. Use a conservative total budget of 220, including special tokens. Verify the actual model limit in Phase 4; tokenizer.model_max_length alone may differ from the embedding wrapper limit. Install only the tokenizer library, not the embedding model. The first download requires network access. No token is normally required for this public model.

Use character windows as candidates and shrink any oversized slice until its actual encoded length fits. This is a conservative token-budget strategy, not exact token-stride chunking. Overlap remains in characters; it is reduced when necessary to guarantee forward progress. Token counts are measured on the exact text that will be embedded.

```python
%pip install -q "transformers>=4.45,<5"
```

```python
from transformers import AutoTokenizer
MODEL = 'sentence-transformers/all-MiniLM-L6-v2'
REVISION = 'main'  # replace with a verified commit hash before production
TOKEN_BUDGET = 220
tokenizer = AutoTokenizer.from_pretrained(MODEL, revision=REVISION)
print('Tokenizer limit:', tokenizer.model_max_length)

def count_tokens(text):
    return len(tokenizer.encode(text, add_special_tokens=True,
                                truncation=False))

def token_windows(text, size=800, overlap=150, budget=220,
                  counter=count_tokens):
    validate_window(size, overlap)
    if budget <= 0:
        raise ValueError('budget must be positive')
    start = 0
    while start < len(text):
        end = min(start + size, len(text))
        while end > start and counter(text[start:end]) > budget:
            end = start + (end - start) // 2
        if end == start:
            raise ValueError('Token budget cannot fit one character')
        yield start, end
        if end == len(text):
            break
        start = max(start + 1, end - overlap)

print(count_tokens(example))
print(list(token_windows(example, 30, 5, 220)))
```

## 3.8 — Build chunks and preserve provenance
A single orchestration function accepts the Phase 2 record and a strategy configuration. It skips wholly blank pages, validates unique positive page numbers, and generates deterministic IDs. Whitespace-only slices inside nonblank pages are retained for exact coverage; filter them before embedding in Phase 4. Offsets refer to cleaned page text, not raw PDF bytes. Never claim these are printed page labels. Page-local chunks cannot recover context across page breaks; a future cross-page strategy must store multiple source spans.

```python
def build_chunks(doc, strategy='hierarchical', size=800,
                 overlap=150, budget=220, counter=None,
                 tokenizer_id=None):
    validate_window(size, overlap)
    if strategy not in {'fixed','sliding','sentence','hierarchical','token'}:
        raise ValueError('Unknown strategy')
    if strategy == 'fixed' and overlap != 0:
        raise ValueError('Fixed strategy requires overlap=0')
    if strategy == 'token' and (counter is None or not tokenizer_id):
        raise ValueError('Token strategy needs counter and tokenizer identity')
    if doc['schema_version'] != 1 or doc['status'] != 'processed':
        raise ValueError('Unsupported or unprocessed document')
    cfg = digest({'version': 1, 'strategy': strategy, 'size': size,
                  'overlap': overlap, 'budget': budget,
                  'tokenizer': tokenizer_id})
    sid = source_id(doc)
    result, seen = [], set()
    for page in doc['pages']:
        number, text = page['page_number'], page['text']
        if not isinstance(number, int) or number < 1 or number in seen:
            raise ValueError('Invalid or duplicate page number')
        seen.add(number)
        if not text.strip():
            continue
        if strategy in {'fixed','sliding'}:
            spans = windows(text, size, overlap)
        elif strategy == 'sentence':
            spans = boundary_windows(text, size, overlap)
        elif strategy == 'hierarchical':
            spans = hierarchical(text, size, overlap)
        else:
            spans = token_windows(text, size, overlap, budget, counter)
        for a,b in spans:
            excerpt = text[a:b]
            cid = digest([sid, cfg, number, a, b])
            result.append(Chunk(cid, doc['paper']['paper_id'],
                doc['paper']['title'], doc['pdf_sha256'], sid, number,
                a,b,excerpt,strategy,cfg,len(result),
                counter(excerpt) if counter else None))
    return result

chunks = build_chunks(record)
assert chunks
print(asdict(chunks[0]))
```

## 3.9 — Persistence and cache identity
Use one JSONL file per source/configuration, in a separate experimental directory. Each line is one chunk. Write atomically using a temporary file in the same directory and replace only after success. A cache hit is accepted only if its contents match the expected chunk records; this educational implementation recomputes chunks for verification, so it demonstrates persistence rather than a speed optimization. Production should validate a manifest and checksum before skipping work. No existing document files are overwritten.

```python
def persist_chunks(chunks, directory):
    if not chunks:
        raise ValueError('No chunks to persist')
    first = chunks[0]
    if any((c.source_id,c.config_id) != (first.source_id,first.config_id)
           for c in chunks):
        raise ValueError('Mixed source or configuration')
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f'{first.source_id}_{first.config_id}.jsonl'
    expected = [asdict(c) for c in chunks]
    if path.exists():
        try:
            if [asdict(c) for c in read_chunks(path)] == expected:
                return path, 'verified existing'
        except (ValueError, TypeError, OSError):
            pass
    temp = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8',
                dir=directory, delete=False) as f:
            temp = Path(f.name)
            for row in expected:
                f.write(json.dumps(row, ensure_ascii=False) + '\n')
        os.replace(temp, path)
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)
    return path, 'written'

def read_chunks(path):
    with Path(path).open(encoding='utf-8') as f:
        return [Chunk(**json.loads(line)) for line in f if line.strip()]

path, status = persist_chunks(chunks, LAB_DIR)
print(status, path)
assert read_chunks(path) == chunks
```

## 3.10 — Compare quality and cost
Coverage is the union of chunk spans divided by the characters of nonblank pages. Redundancy is total chunk characters divided by unique covered characters. A value of 1.2 means 20% repeated characters. Also measure count, mean/max length and token overflow. These metrics establish structural correctness, not semantic retrieval quality. Retrieval recall, precision and citation faithfulness belong to later phases. Compare excerpts manually: do they preserve a methodology statement, an equation explanation or a result?

```python
def evaluate(doc, chunks, budget=220):
    pages = {p['page_number']:p['text'] for p in doc['pages']}
    masks = {k:bytearray(len(v)) for k,v in pages.items() if v.strip()}
    for c in chunks:
        assert 0 <= c.start < c.end <= len(pages[c.page_number])
        assert pages[c.page_number][c.start:c.end] == c.text
        masks[c.page_number][c.start:c.end] = b'\x01' * len(c.text)
    covered = sum(sum(m) for m in masks.values())
    total = sum(map(len,masks.values()))
    lengths = [len(c.text) for c in chunks]
    tokens = [c.token_count for c in chunks if c.token_count is not None]
    return {'chunks':len(chunks), 'coverage':covered/total if total else 1,
            'redundancy':sum(lengths)/covered if covered else 0,
            'mean_chars':statistics.mean(lengths) if lengths else 0,
            'max_chars':max(lengths,default=0),
            'max_tokens':max(tokens) if tokens else None,
            'over_budget':sum(t>budget for t in tokens) if tokens else None}

import pandas as pd
experiments = {}
for strategy in ('fixed','sliding','sentence','hierarchical','token'):
    experiments[strategy] = build_chunks(record,strategy,
        overlap=0 if strategy=='fixed' else 150,
        counter=count_tokens, tokenizer_id=MODEL+'@'+REVISION)
comparison = pd.DataFrame({k:evaluate(record,v)
                           for k,v in experiments.items()}).T
print(comparison.to_string())
for name, items in experiments.items():
    print('\n',name, repr(items[0].text[-180:]))
```

**Experiment:** repeat with sizes 400, 800 and 1200 and overlaps 0, 75 and 150 (always less than size). Record the tradeoffs. Do not select a winner solely by chunk count. Token strategy is the initial safe candidate for Phase 4, subject to manual quality and actual model validation. A future hybrid can prefer natural boundaries while enforcing a token budget.

## 3.11 — Automated tests and live regression
Use unittest, consistent with earlier phases. Synthetic documents isolate edge cases from network and PDF extraction. Then test the actual selected paper. The following tests use a fake token counter for deterministic offline checks; real tokenizer behavior is checked separately.

```python
import unittest
from copy import deepcopy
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

suite=unittest.defaultTestLoader.loadTestsFromTestCase(TestChunking)
result=unittest.TextTestRunner(verbosity=2).run(suite)
assert result.wasSuccessful()
```

```python
# Live acceptance gate: execute only after the comparison and tests pass.
for name, cs in experiments.items():
    metrics=evaluate(record,cs)
    assert cs and metrics['coverage']==1, name
    assert len({c.chunk_id for c in cs})==len(cs)
    assert all(len(c.text)<=800 for c in cs)
    if name=='token':
        assert all(count_tokens(c.text)<=TOKEN_BUDGET for c in cs)
chosen=experiments['token']
path,status=persist_chunks(chosen,LAB_DIR)
assert read_chunks(path)==chosen
print('Live structural checks passed:',len(chosen),'chunks')
print('Saved:',path,status)
```

## 3.12 — Integration plan (do not execute yet)
After reviewing the Colab outputs, migrate only the validated implementation. Proposed destinations under `src/research_pilot/`: `document_processing/chunking.py` for pure splitters and orchestration; `models.py` for the chunk contract; `document_processing/chunk_cache.py` for persistence; `evaluation/chunking.py` for metrics. Keep the tokenizer lazy-loaded and injectable. Add `CHUNK_DIR` in `config.py`, create it in `initialize_directories`, and distinguish character size/overlap from token budget. Update dependency declarations and constraints only after verifying compatible versions in Colab. Reuse `utils.storage.atomic_jsonl` where appropriate. Add `tests/test_chunking.py`; move synthetic tests out of the notebook. Add a thin execution cell after PDF processing; no changes to discovery APIs. Keep the lab notebook for learning. Add `data/processed/chunk_lab/` and production chunk outputs to ignore rules if not already covered.

Before integration: verify real tokenizer revision, inspect all pages for extraction issues, compare configurations, and choose a default explicitly. Run existing Phase 1/2 regression tests plus new tests in Colab. Confirm a second run reads persisted chunks. Update the main README progress rather than replacing it. Copy validated files from Drive to desktop and commit from Git Bash only after reviewing `git status` and `git diff`. Suggested commit: `Complete Phase 3: document chunking and provenance`.

**Exit criteria:** all automated tests pass; full coverage of nonblank cleaned pages; exact source slices and page references; deterministic IDs; token budget respected for the chosen strategy; persistence round-trip; manual inspection of research excerpts; no regressions in Phase 1/2. No claim of retrieval quality until Phase 4/5 evaluation. Share the comparison table, test output, and a sample chunk before integration.
