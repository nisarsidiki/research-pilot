from research_pilot.models import ResearchPaper
from research_pilot.utils.http import http_get
import os
from typing import Optional

SEMANTIC_SCHOLAR_URL = (
    "https://api.semanticscholar.org/graph/v1/paper/search"
)

def search_semantic_scholar(
    query: str,
    limit: int = 10,
    year: Optional[str] = None
) -> list[ResearchPaper]:

    params = {
        "query": query,
        "limit": limit,
        "fields": (
            "title,abstract,authors,year,"
            "publicationDate,externalIds,"
            "url,openAccessPdf,citationCount,"
            "fieldsOfStudy"
        )
    }

    if year:
        params["year"] = year

    headers = {}
    if os.environ.get("S2_API_KEY"):
        headers["x-api-key"] = os.environ["S2_API_KEY"]

    response = http_get(
        SEMANTIC_SCHOLAR_URL,
        params=params,
        headers=headers,
        timeout=30
    )

    results = response.json().get("data", [])
    papers = []

    for item in results:
        authors = [
            author.get("name", "")
            for author in item.get("authors", [])
        ]

        external_ids = item.get("externalIds") or {}
        open_access = item.get("openAccessPdf") or {}

        paper = ResearchPaper(
            paper_id=f"s2:{item.get('paperId')}",
            title=item.get("title") or "Untitled",
            abstract=item.get("abstract"),
            authors=authors,
            publication_year=item.get("year"),
            publication_date=item.get("publicationDate"),
            source="semantic_scholar",
            doi=external_ids.get("DOI"),
            url=item.get("url"),
            pdf_url=open_access.get("url"),
            citation_count=item.get("citationCount"),
            categories=item.get("fieldsOfStudy") or []
        )
        papers.append(paper)

    return papers
