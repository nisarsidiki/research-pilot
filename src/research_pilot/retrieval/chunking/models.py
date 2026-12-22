"""Immutable page-local chunk contract from cell 73."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Chunk:
    chunk_id: str
    paper_id: str
    title: str
    pdf_sha256: str
    source_id: str
    page_number: int
    start: int
    end: int
    text: str
    strategy: str
    config_id: str
    ordinal: int
    token_count: int | None = None
