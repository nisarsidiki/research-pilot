import time
from research_pilot.models import ResearchPaper
from research_pilot.discovery.service import discover_papers
from research_pilot.discovery.deduplication import is_duplicate
def smoke_test_discovery(
    query="retrieval augmented generation",
    per_source=3
):

    print("=" * 60)
    print("RESEARCHPILOT — DISCOVERY SMOKE TEST")
    print("=" * 60)

    expected_sources = {
        "arxiv",
        "semantic_scholar",
        "openalex"
    }

    start_time = time.perf_counter()

    papers, errors = discover_papers(
        query=query,
        per_source=per_source
    )

    elapsed = time.perf_counter() - start_time

    # Track test results
    results = {}

    # 1. Provider connectivity
    for source in sorted(expected_sources):

        results[f"{source} connectivity"] = (
            source not in errors
        )

    # 2. Validate returned objects
    results["Papers retrieved"] = len(papers) > 0

    results["Valid paper objects"] = bool(papers) and all(
        isinstance(p, ResearchPaper)
        for p in papers
    )

    results["Valid paper IDs"] = bool(papers) and all(
        p.paper_id.strip()
        for p in papers
    )

    results["Valid titles"] = bool(papers) and all(
        p.title.strip() and p.title != "Untitled"
        for p in papers
    )

    # 3. Validate provider metadata
    results["Source metadata"] = bool(papers) and all(
        p.source in p.sources
        for p in papers
    )

    results["External ID metadata"] = bool(papers) and all(
        p.source in p.external_ids
        for p in papers
    )

    # 4. Check remaining duplicates
    results["No duplicate papers"] = bool(papers) and not any(
        is_duplicate(a, b)
        for i, a in enumerate(papers)
        for b in papers[i + 1:]
    )

    # 5. Provider contribution counts
    print("\nProvider contributions:")

    for source in sorted(expected_sources):

        count = sum(
            source in p.sources
            for p in papers
        )

        print(f" - {source}: {count} papers")

    # 6. Display test results
    print("\nTest results:")

    for test, passed in results.items():

        status = "PASS" if passed else "FAIL"
        print(f"[{status}] {test}")

    # 7. Report provider errors
    if errors:

        print("\nProvider errors:")

        for source, error in errors.items():
            print(f" - {source}: {error}")

    # 8. Final summary
    passed_count = sum(results.values())
    total_tests = len(results)

    print("\n" + "=" * 60)
    print(f"Unique papers: {len(papers)}")
    print(f"Execution time: {elapsed:.2f} seconds")
    print(f"Tests passed: {passed_count}/{total_tests}")

    if all(results.values()):
        print("OVERALL STATUS: PASSED")
    else:
        print("OVERALL STATUS: FAILED")

    print("=" * 60)

    return results
if __name__ == "__main__":
    assert all(smoke_test_discovery().values())
