import hashlib, json, tempfile, os
from pathlib import Path
from research_pilot.config import PDF_DIR
from .candidates import has_pdf_url
from .downloader import download_pdf
from .validator import validate_pdf

def pdf_cache_key(paper):
    value = json.dumps([paper.source, paper.paper_id,
                        paper.pdf_url], ensure_ascii=False)
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def acquire_pdf(paper, refresh=False):
    if not has_pdf_url(paper):
        raise ValueError("No usable PDF URL")
    path = PDF_DIR / (pdf_cache_key(paper) + ".pdf")
    if path.exists() and not refresh:
        try:
            validate_pdf(path)
            return path
        except (ValueError, OSError, RuntimeError):
            pass
    with tempfile.NamedTemporaryFile(
            dir=PDF_DIR, suffix=".part", delete=False) as f:
        temp = Path(f.name)
    try:
        download_pdf(paper.pdf_url, temp)
        validate_pdf(temp)
        os.replace(temp, path)
        return path
    finally:
        temp.unlink(missing_ok=True)
