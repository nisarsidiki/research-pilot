from pathlib import Path
import pymupdf

def validate_pdf(path, max_pages=1000):
    path = Path(path)
    with path.open("rb") as f:
        if b"%PDF-" not in f.read(1024):
            raise ValueError("Missing PDF signature")
    with pymupdf.open(path) as doc:
        if not doc.is_pdf or doc.needs_pass or doc.is_repaired:
            raise ValueError("Invalid, encrypted or repaired PDF")
        if not 1 <= doc.page_count <= max_pages:
            raise ValueError("Invalid PDF page count")
        return {"page_count": doc.page_count,
                "size_bytes": path.stat().st_size}
