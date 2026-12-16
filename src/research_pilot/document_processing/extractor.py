import pymupdf
from .validator import validate_pdf

def extract_pdf_pages(path):
    validate_pdf(path)
    pages = []
    with pymupdf.open(path) as doc:
        for number, page in enumerate(doc, start=1):
            text = page.get_text("text", sort=True)
            pages.append({
                "page_number": number,
                "raw_text": text,
                "needs_ocr": not bool(text.strip())
            })
    return pages
