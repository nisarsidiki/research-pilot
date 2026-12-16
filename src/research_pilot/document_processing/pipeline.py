import hashlib, json
from datetime import datetime, timezone
from research_pilot.config import DOCUMENT_DIR
from research_pilot.utils.storage import atomic_jsonl
from .cache import acquire_pdf, pdf_cache_key
from .extractor import extract_pdf_pages
from .cleaner import structure_pages
from .candidates import filter_pdf_candidates

def process_paper(paper, refresh=False):
    path = acquire_pdf(paper, refresh=refresh)
    pages = structure_pages(extract_pdf_pages(path))
    with path.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    record = {
        "schema_version": 1,
        "paper": paper.model_dump(mode="json"),
        "pdf_file": path.name,
        "pdf_sha256": digest,
        "processed_at": datetime.now(timezone.utc).isoformat(),
        "pages": pages,
        "status": "processed" if any(p["text"] for p in pages)
                  else "no_extractable_text"
    }
    output = DOCUMENT_DIR / (pdf_cache_key(paper) + ".jsonl")
    atomic_jsonl(output, [record])
    return record

def load_document(paper):
    path = DOCUMENT_DIR / (pdf_cache_key(paper) + ".jsonl")
    with path.open(encoding="utf-8") as f:
        return json.loads(f.readline())

def process_papers(papers, refresh=False):
    records, failures = [], []
    candidates, unavailable = filter_pdf_candidates(papers)
    for paper in candidates:
        try:
            records.append(process_paper(paper, refresh))
        except Exception as exc:
            failures.append({"paper_id": paper.paper_id,
                             "error": str(exc)})
    atomic_jsonl(DOCUMENT_DIR / "latest_errors.jsonl", failures)
    return records, failures, unavailable
