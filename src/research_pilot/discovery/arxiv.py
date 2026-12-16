from research_pilot.models import ResearchPaper
from research_pilot.utils.http import http_get
import re

import requests
import xml.etree.ElementTree as ET
from datetime import datetime

ARXIV_API_URL = "https://export.arxiv.org/api/query"

def build_arxiv_query(query: str) -> str:
    """'ai agents cybersecurity' -> all:ai AND all:agents AND all:cybersecurity.
    Without AND, arXiv matches ANY word, which is why your first test returned unrelated AGI papers."""
    terms = re.findall(r"[\w\-]+", query)
    return " AND ".join(f"all:{t}" for t in terms)

def search_arxiv(
    query: str,
    max_results: int = 10,
    start: int = 0
) -> list[ResearchPaper]:

    params = {
        "search_query": build_arxiv_query(query),
        "start": start,
        "max_results": max_results,
        "sortBy": "relevance",
        "sortOrder": "descending"
    }

    response = http_get(
        ARXIV_API_URL,
        params=params,
        timeout=30
    )

    root = ET.fromstring(response.content)

    namespace = {
        "atom": "http://www.w3.org/2005/Atom"
    }

    papers = []

    for entry in root.findall("atom:entry", namespace):

        title = entry.findtext(
            "atom:title",
            default="",
            namespaces=namespace
        ).strip().replace("\n", " ")

        abstract = entry.findtext(
            "atom:summary",
            default="",
            namespaces=namespace
        ).strip()

        paper_url = entry.findtext(
            "atom:id",
            default="",
            namespaces=namespace
        )

        published = entry.findtext(
            "atom:published",
            default="",
            namespaces=namespace
        )

        authors = [
            author.findtext(
                "atom:name",
                default="",
                namespaces=namespace
            )
            for author in entry.findall(
                "atom:author",
                namespace
            )
        ]

        categories = [
            category.attrib.get("term", "")
            for category in entry.findall(
                "atom:category",
                namespace
            )
        ]

        paper_id = paper_url.rstrip("/").split("/")[-1]

        pdf_url = (
            f"https://arxiv.org/pdf/{paper_id}"
            if paper_id else None
        )

        publication_year = None
        if published:
            publication_year = datetime.fromisoformat(
                published.replace("Z", "+00:00")
            ).year

        papers.append(
            ResearchPaper(
                paper_id=f"arxiv:{paper_id}",
                title=title,
                abstract=abstract,
                authors=authors,
                publication_year=publication_year,
                publication_date=published,
                source="arxiv",
                url=paper_url,
                pdf_url=pdf_url,
                categories=categories
            )
        )

    return papers
