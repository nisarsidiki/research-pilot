from research_pilot.models import ResearchPaper
from research_pilot.utils.http import http_get


from typing import Optional

OPENALEX_URL = "https://api.openalex.org/works"

def _rebuild_abstract(inverted_index: Optional[dict]) -> Optional[str]:
    if not inverted_index:
        return None
    positions = {}
    for word, idxs in inverted_index.items():
        for i in idxs:
            positions[i] = word
    return " ".join(positions[i] for i in sorted(positions))

def search_openalex(query: str, limit: int = 10, year_from: Optional[int] = None) -> list[ResearchPaper]:
    params = {"search": query, "per-page": limit}
    if year_from:
        params["filter"] = f"from_publication_date:{year_from}-01-01"
    data = http_get(OPENALEX_URL, params=params).json().get("results", [])

    papers = []
    for w in data:
        doi = (w.get("doi") or "").replace("https://doi.org/", "") or None
        oa = w.get("best_oa_location") or {}
        papers.append(ResearchPaper(
            paper_id=f"openalex:{w['id'].rsplit('/', 1)[-1]}",
            title=w.get("title") or "Untitled",
            abstract=_rebuild_abstract(w.get("abstract_inverted_index")),
            authors=[a["author"]["display_name"] for a in w.get("authorships", []) if a.get("author")],
            publication_year=w.get("publication_year"),
            publication_date=w.get("publication_date"),
            source="openalex",
            doi=doi,
            url=w.get("id"),
            pdf_url=oa.get("pdf_url"),
            citation_count=w.get("cited_by_count"),
            categories=[t["display_name"] for t in (w.get("topics") or [])][:5],
        ))
    return papers
