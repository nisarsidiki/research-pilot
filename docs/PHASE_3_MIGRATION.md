# Phase 3 migration

Source: AI_ResearchPilot(5).ipynb, 90 cells, zero-based cell indices, and the supplied research-pilot.zip. The archive contains old folders and runtime files; the patch contains only new/changed source, notebook and documentation. Merge it over MyDrive/ResearchPilot and the desktop repository; never delete data/ or .git/. The archive contained an older migration-only README, so the earlier project-wide README was restored and updated. The archive did not contain ResearchPilot_Execution.ipynb, so this patch supplies that integrated notebook.

| Cell | Responsibility | Destination under retrieval/chunking |
|---|---|---|
| 69,71 | Drive setup, document listing/loading | execution notebook, pipeline.py loader |
| 73 | Chunk, digest, source_id | models.py, identity.py |
| 75,77,79 | Window validation, fixed/sliding, sentence, hierarchical | strategies.py |
| 81 | Tokenizer, token counting, token windows | tokenizer.py, strategies.py |
| 83 | Build page-local chunks | pipeline.py |
| 85 | Persist and read JSONL | cache.py |
| 87 | Metrics, comparison | evaluation.py and execution notebook |
| 89 | 9 original tests and live gate | tests/test_chunking.py, execution notebook |

All five splitter bodies preserve the original algorithms; token_windows now requires an explicit counter. build_chunks retains its hierarchical default while chunk_document and process_document use the configured token default. The counter is lazy and injectable. Evaluation replaces assertions with explicit exceptions for invalid source spans. The model, cache hashing and filenames remain compatible. Added 6 integration tests for configured default, offline fixed strategy, token count contract, file-to-cache integration, configuration and invalid input. No new chunking algorithm was introduced.

Config additions: CHUNK_DIR (default PROCESSED_DIR/chunks), CHUNK_TOKEN_BUDGET=220, TOKENIZER_REVISION=main. Transformer dependency matches the lab; pandas optional lab extra. Canonical setuptools package include prevents shipping the legacy duplicate src/researchpilot package. Keep old directories until you have backed up and verified them. The original notebook is untouched; docs restored because the supplied archive had no docs directory.

Verification: 50 previous tests passed against the original source snapshot; 65 tests passed after merging the patch (50 + 9 + 6). Python 3.12 environment, requests and urllib3 supplied by installed system packages; no fresh API calls or model downloads. Editable install tested with --no-deps --no-build-isolation in a separate environment. Real 27-page source regenerated the four non-token strategies' recorded counts and structural statistics; exact hierarchical saved-record equality (203 chunks). All 243 saved token chunks were verified for exact page offsets, identity, coverage, stored token counts <=220, and JSONL roundtrip/filename compatibility. Fresh tokenization must be rerun in Colab, so the previous stored counts are not presented as a new model result.

Limitations: character offsets refer to cleaned physical pages; no cross-page chunks, OCR, paragraph reconstruction guarantees, or semantic retrieval evaluation. Token-aware splitting uses character candidate windows and shrinkage, not exact token strides. Cache verifies after recomputing instead of optimizing runtime. Mutable main revision is provisional; pin the verified tokenizer revision for production. No concurrency/security redesign. Future embedding model input limit must be checked independently. Phase 4 is not implemented.
