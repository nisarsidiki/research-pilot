import hashlib, json, re
from research_pilot.models import ResearchPaper
from research_pilot.config import PROCESSED_DIR

def save_papers(papers, name: str):
    path = PROCESSED_DIR / f"{name}.jsonl"
    with open(path, "w", encoding="utf-8") as f:
        for p in papers:
            f.write(p.model_dump_json() + "\n")
    return path

def load_papers(name: str) -> list[ResearchPaper]:

    path = PROCESSED_DIR / f"{name}.jsonl"

    if not path.exists():
        return []

    with open(path, "r", encoding="utf-8") as f:

        return [
            ResearchPaper.model_validate_json(line)
            for line in f
            if line.strip()
        ]

import hashlib
import json
import re
from datetime import datetime, timezone


def normalize_query(query: str) -> str:

    return re.sub(r"\s+", " ", query.strip()).casefold()


def generate_cache_id(query: str, per_source: int) -> str:

    search_config = {
        "query": normalize_query(query),
        "per_source": per_source
    }

    serialized = json.dumps(
        search_config,
        sort_keys=True,
        ensure_ascii=False
    )

    return hashlib.sha256(
        serialized.encode("utf-8")
    ).hexdigest()
