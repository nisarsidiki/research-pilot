"""Public chunking orchestration, preserving the experimental splitters."""
import json
from pathlib import Path
from research_pilot.config import settings
from .models import Chunk
from .identity import digest, source_id
from .strategies import (validate_window, windows, boundary_windows,
                         hierarchical, token_windows)
from .tokenizer import make_token_counter
from .cache import persist_chunks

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

def load_processed_document(path):
    """Read a single Phase 2 record; never interpret batch error logs as papers."""
    path = Path(path)
    with path.open(encoding="utf-8") as stream:
        records = [json.loads(line) for line in stream if line.strip()]
    if len(records) != 1:
        raise ValueError("Expected one Phase 2 document record")
    doc = records[0]
    if not isinstance(doc, dict) or doc.get("schema_version") != 1:
        raise ValueError("Unsupported document schema")
    if doc.get("status") != "processed":
        raise ValueError("Document has no usable processed text")
    return doc


def chunk_document(doc, strategy="token", size=None, overlap=None,
                   budget=None, counter=None, tokenizer_id=None):
    """Configured default for application use; primitives retain lab defaults."""
    size = settings.CHUNK_SIZE if size is None else size
    overlap = (0 if strategy == "fixed" else settings.CHUNK_OVERLAP
               ) if overlap is None else overlap
    budget = settings.CHUNK_TOKEN_BUDGET if budget is None else budget
    validate_window(size, overlap)
    if strategy == "token" and budget <= 0:
        raise ValueError("budget must be positive")
    if counter is not None and not tokenizer_id:
        raise ValueError("Provide a stable identity for a supplied counter")
    if counter is None and tokenizer_id is not None:
        raise ValueError("A tokenizer identity alone cannot count tokens")
    if strategy == "token" and counter is None:
        counter, tokenizer_id = make_token_counter(
            settings.EMBEDDING_MODEL, settings.TOKENIZER_REVISION)
    return build_chunks(doc, strategy, size, overlap, budget,
                        counter=counter, tokenizer_id=tokenizer_id)


def process_document(doc, directory=None, **options):
    """Build and persist a single document; return chunks, path, write status."""
    chunks = chunk_document(doc, **options)
    path, status = persist_chunks(
        chunks, settings.CHUNK_DIR if directory is None else directory)
    return chunks, path, status
