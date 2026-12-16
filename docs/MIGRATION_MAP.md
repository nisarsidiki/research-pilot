# Migration map — AI_ResearchPilot(4).ipynb
Zero-based indices including markdown.

| Cells | Destination |
|---|---|
| 4–6, 12, 48 paths | config.py and execution notebook |
| 8–10, 46 | constraints, requirements, packaging |
| 13, 21 | execution notebook secrets |
| 16 | models.py |
| 17 | utils/http.py |
| 19, 22, 25 | discovery/arxiv.py, semantic_scholar.py, openalex.py |
| 27–28 | discovery/deduplication.py |
| 30–32 | discovery/cache.py and service.py |
| 35–36 | live discovery smoke |
| 38–42 | discovery unit and integration tests |
| 48 | document_processing/candidates.py |
| 50, 52, 54 | downloader.py, validator.py, cache.py |
| 57, 59 | extractor.py, cleaner.py |
| 61 | utils/storage.py and document_processing/pipeline.py |
| 63 | PDF pipeline tests |
| 55, 65 | optional live execution |

Function bodies retained except configuration and test namespace adaptations. Notebook demos and installation commands excluded from importable modules. Existing provider identifier limitations, cache concurrency limitations and PDF download security limitations are not addressed by this migration. No production deployment implied.
