import re

from concurrent.futures import ThreadPoolExecutor, as_completed

#New Code to avoid dedpulication (previously only working on title, but now added doi and arxiv id as well)
def _norm_doi(doi):
    if not doi:
        return None

    doi = doi.strip().lower()

    return re.sub(
        r"^(https?://(dx\.)?doi\.org/|doi:\s*)",
        "",
        doi
    )


def _norm_arxiv(arxiv_id):
    if not arxiv_id:
        return None

    return re.sub(
        r"v\d+$", "", arxiv_id.strip()
    )

def _norm_title(t: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", t.lower()).strip()

def is_duplicate(a, b):

    doi_a = _norm_doi(a.doi)
    doi_b = _norm_doi(b.doi)

    if doi_a and doi_b:
        return doi_a == doi_b

    arxiv_a = _norm_arxiv(a.arxiv_id)
    arxiv_b = _norm_arxiv(b.arxiv_id)

    if arxiv_a and arxiv_b:
        return arxiv_a == arxiv_b

    if a.paper_id == b.paper_id:
        return True

    title = _norm_title(a.title)

    return (
        bool(title)
        and title != "untitled"
        and title == _norm_title(b.title)
    )
#Meta Data Merging
def deduplicate_papers(papers):

    unique = []

    for paper in papers:

        paper = paper.model_copy(deep=True)

        paper.sources = sorted(
            set(paper.sources + [paper.source])
        )

        paper.external_ids.setdefault(
            paper.source, paper.paper_id
        )

        match = next(
            (p for p in unique if is_duplicate(p, paper)),
            None
        )

        if match is None:
            unique.append(paper)
            continue

        for field in (
            "abstract", "pdf_url", "doi",
            "citation_count", "publication_year",
            "publication_date", "arxiv_id",
            "authors"
        ):
            old = getattr(match, field)
            new = getattr(paper, field)

            if (old is None or old == "" or old == []) \
                    and new is not None:
                setattr(match, field, new)

        match.sources = sorted(
            set(match.sources + paper.sources)
        )

        match.external_ids.update(paper.external_ids)

    return unique
