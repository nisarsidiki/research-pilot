from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import json
from research_pilot.config import PROCESSED_DIR
from .arxiv import search_arxiv
from .semantic_scholar import search_semantic_scholar
from .openalex import search_openalex
from .deduplication import deduplicate_papers
from .cache import save_papers, load_papers, normalize_query, generate_cache_id

def discover_papers(query: str, per_source: int = 10,
                    sources=("arxiv", "semantic_scholar", "openalex")):
    runners = {
        "arxiv": lambda: search_arxiv(query, max_results=per_source),
        "semantic_scholar": lambda: search_semantic_scholar(query, limit=per_source),
        "openalex": lambda: search_openalex(query, limit=per_source),
    }
    found, errors = [], {}
    with ThreadPoolExecutor(max_workers=len(sources)) as pool:
        futures = {pool.submit(runners[s]): s for s in sources}
        for fut in as_completed(futures):
            name = futures[fut]
            try:
                found.extend(fut.result())
            except Exception as e:
                errors[name] = f"{type(e).__name__}: {e}"

    return deduplicate_papers(found), errors

def get_papers(query: str, per_source: int = 10,
               refresh: bool = False):

    # 1. Validate input
    if not query.strip():
        raise ValueError("Search query cannot be empty.")

    if per_source < 1:
        raise ValueError("per_source must be at least 1.")

    # 2. Generate automatic cache identifier
    normalized_query = normalize_query(query)
    name = generate_cache_id(query, per_source)

    meta_path = PROCESSED_DIR / f"{name}.meta.json"
    papers_path = PROCESSED_DIR / f"{name}.jsonl"
    failed_path = PROCESSED_DIR / f"{name}.failed.json"

    # 3. Check existing cache
    if not refresh and meta_path.exists() and papers_path.exists():

        with open(meta_path, "r", encoding="utf-8") as f:
            metadata = json.load(f)

        if (
            metadata["normalized_query"] == normalized_query
            and metadata["per_source"] == per_source
        ):
            papers = load_papers(name)
            errors = metadata.get("errors", {})

            print("Loaded papers from cache.")
            print(f"Query: {query}")
            print(f"Status: {metadata['status'].upper()}")
            print(f"Papers retrieved: {len(papers)}")
            print(f"Last searched: {metadata['timestamp']}")

            if errors:
                print("\nWarning: Cached results are incomplete.")

                for source, error in errors.items():
                    print(f" - {source}: {error}")

                print("\nUse refresh=True to retry the search.")

            if failed_path.exists():
                print("\nWarning: A subsequent refresh failed.")
                print("Previously cached results are being used.")

            return papers, errors

    # 4. Fetch fresh results
    print("Searching external repositories...")

    papers, errors = discover_papers(
        query.strip(),
        per_source=per_source
    )

    # Ensure errors are JSON serializable
    errors = {
        source: str(error)
        for source, error in errors.items()
    }

    # 5. Determine search status
    if not errors:
        status = "completed"
    elif papers:
        status = "partial"
    else:
        status = "failed"

    # 6. Prepare search metadata
    metadata = {
        "cache_id": name,
        "query": query,
        "normalized_query": normalized_query,
        "per_source": per_source,
        "status": status,
        "paper_count": len(papers),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "errors": errors
    }

    # 7. Save results or preserve previous cache
    if status == "failed":

        with open(failed_path, "w", encoding="utf-8") as f:
            json.dump(metadata, f, indent=4, ensure_ascii=False)

        if papers_path.exists():
            print("Previous cached results have been preserved.")

    else:

        save_papers(papers, name)

        with open(meta_path, "w", encoding="utf-8") as f:
            json.dump(metadata, f, indent=4, ensure_ascii=False)

        # Remove outdated failure record
        failed_path.unlink(missing_ok=True)

    # 8. Report search outcome
    print(f"\nSearch status: {status.upper()}")
    print(f"Papers retrieved: {len(papers)}")

    if papers:
        print("Papers saved successfully.")

    if errors:
        print("\nProvider errors:")

        for source, error in errors.items():
            print(f" - {source}: {error}")

        print("\nUse refresh=True to retry the search.")

    return papers, errors
