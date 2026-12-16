from pydantic import BaseModel, Field
from typing import Optional

class ResearchPaper(BaseModel):
    paper_id: str
    title: str
    abstract: Optional[str] = None
    authors: list[str] = Field(default_factory=list)
    publication_year: Optional[int] = None
    publication_date: Optional[str] = None
    source: str
    doi: Optional[str] = None
    url: Optional[str] = None
    pdf_url: Optional[str] = None
    citation_count: Optional[int] = None
    categories: list[str] = Field(default_factory=list)
    keywords: list[str] = Field(default_factory=list)
    #new changes, to avoid deduplication
    arxiv_id: Optional[str] = None
    sources: list[str] = Field(default_factory=list)
    external_ids: dict[str, str] = Field(default_factory=dict)
