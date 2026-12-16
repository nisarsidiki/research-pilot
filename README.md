# ResearchPilot — Phase 2.9 modular migration

Merge the contents of this archive into the existing Google Drive ResearchPilot folder and desktop repository. Do not delete existing data, notebooks or .git. Back up conflicting files before replacement. Merge .gitignore.example into your existing .gitignore (review data/ exclusion). No credentials included.

Open notebooks/ResearchPilot_Execution.ipynb in Colab (it may be moved to your preferred notebook location). Run setup, editable install, initialization and automated tests in order. Optional live cells require network access and may use provider credentials from Colab Secrets. Review PDF URLs before downloading. Do not expose the downloader to untrusted inputs as a public service.

Core installation uses pyproject.toml; optional original broader environment: `%pip install -r requirements.txt -c constraints.txt` from project root. Full optional dependency installation has not been verified here. Set PROJECT_ROOT before importing the package. Call initialize_directories() before using storage. Restart runtime after changing configuration.

Automated tests: `PYTHONPATH=src python -m unittest discover -s tests -v` (or omit PYTHONPATH after editable install). Live discovery: `python -m tests.test_discovery_smoke` from project root. No local Python required for desktop Git operations.

Existing data layout: data/papers/pdfs, data/processed, data/processed/documents, data/vector_store, data/evaluation. Discovery returns (papers, errors); PDF batch returns (records, failures, unavailable). Future packages are placeholders only.

50 migrated automated tests passed in the build environment. Live APIs and Colab execution remain unverified. See docs/MIGRATION_MAP.md and docs/TEST_RESULTS.txt.
