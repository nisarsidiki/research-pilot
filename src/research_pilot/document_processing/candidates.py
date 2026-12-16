from urllib.parse import urlparse
from research_pilot.models import ResearchPaper

def has_pdf_url(paper: ResearchPaper) -> bool:
    try:
        u = urlparse((paper.pdf_url or "").strip())
        return (u.scheme in {"http", "https"}
                and bool(u.hostname)
                and not u.username and not u.password)
    except ValueError:
        return False

def filter_pdf_candidates(papers):
    candidates, unavailable = [], []
    for paper in papers:
        (candidates if has_pdf_url(paper)
         else unavailable).append(paper)
    return candidates, unavailable
