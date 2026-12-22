# ResearchPilot – AI-Powered Research Assistant

ResearchPilot is an AI-powered research assistant designed to simplify academic research through **Retrieval-Augmented Generation (RAG), AI Agents, and Multi-Agent Orchestration**.

The project aims to help researchers explore academic literature, discover relevant publications, analyze research papers, compare methodologies, identify potential research gaps, and generate evidence-based literature reviews.

ResearchPilot is being developed incrementally with an emphasis on understanding and implementing the underlying concepts before adopting high-level frameworks.

**Current milestone:** Academic discovery, PDF processing and document chunking implemented. Next: embeddings and vector storage, after Phase 3 Colab regression and Git checkpoint.

## Project Objectives

- Accept research topics and objectives in natural language.
- Generate relevant research questions and search queries.
- Retrieve academic publications from arXiv, Semantic Scholar and OpenAlex.
- Collect and organize research paper metadata.
- Download and process legally accessible research papers.
- Extract text and preserve page-level document structure and references.
- Implement different document chunking strategies.
- Generate embeddings and build searchable document indexes.
- Implement vector search, keyword search, and hybrid retrieval.
- Develop a RAG pipeline that generates answers grounded in academic literature.
- Use AI agents to plan research, analyze papers, compare findings, and identify candidate research gaps.
- Generate structured literature reviews with traceable citations.
- Evaluate retrieval quality, answer faithfulness, citation accuracy, and agent performance.

## Planned Architecture

```text
                 Research Objective
                         |
                         v
                Research Planning
                         |
                         v
                Academic Discovery
              /          |          \
           arXiv   Semantic Scholar  OpenAlex
              \          |          /
                         v
                Metadata Processing
                         |
                         v
                 PDF Acquisition
                         |
                         v
                Document Processing
                         |
                         v
                  Text Chunking
                         |
                         v
                    Embeddings
                         |
                         v
                 Document Index
                         |
                         v
                 Hybrid Retrieval
                         |
                         v
                  RAG Pipeline
                         |
                         v
                AI Agent Workflows
                         |
                         v
                Research Analysis
                         |
                         v
              Literature Review Report
```

The discovery, metadata processing, PDF acquisition, page-level document processing and document chunking components are implemented. Research planning and the downstream retrieval, generation and agent workflows remain planned.

## Implemented Capabilities

### Academic Discovery

- Concurrent searches across arXiv, Semantic Scholar and OpenAlex.
- Validated research paper metadata using Pydantic.
- Metadata normalization, duplicate detection and merging across providers.
- HTTP retry handling and provider-level error reporting.
- JSONL persistence and query-based caching, including partial-result handling.

### PDF Acquisition and Document Processing

- Identification of candidate PDF URLs.
- PDF downloading, validation and caching.
- Page-level text extraction using PyMuPDF.
- Text cleaning and structured document persistence with page references.
- Batch processing with reporting of failures and skipped documents.

### Document Chunking

- Fixed-size, sliding-window, sentence-aware, hierarchical and token-budget-aware strategies.
- Immutable chunks with physical PDF page numbers and exact cleaned-text offsets.
- Deterministic source, configuration and chunk identifiers; JSONL round trips.
- Token-aware default using the MiniLM tokenizer (220-token experimental budget).
- Structural metrics for coverage, redundancy and token-limit compliance.
- On the original 27-page experiment: 243 token-aware chunks, 100% nonblank-page coverage, 0 recorded token-budget violations. This does not establish retrieval superiority.

### Modular Python Architecture

- Independent discovery, document processing and chunking packages.
- Centralized configuration, shared models and reusable utilities.
- Explicit module imports and editable package installation.
- Independent automated tests and a lightweight Colab execution notebook.

## Technology Stack

| Component | Technologies | Status |
|---|---|---|
| Programming Language | Python | Implemented |
| Development Environment | Google Colab, Google Drive | In use |
| Data Validation | Pydantic, Pydantic Settings | Implemented |
| Academic Discovery | arXiv API, Semantic Scholar API, OpenAlex API | Implemented |
| HTTP and Persistence | Requests, JSON, JSONL | Implemented |
| PDF Processing | PyMuPDF | Implemented |
| Automated Testing | unittest, unittest.mock | Implemented |
| Data Processing | NumPy, Pandas | Pandas used for chunking comparisons |
| Document Chunking | Python, dataclasses, Transformers tokenizer | Implemented |
| Embeddings | Sentence Transformers | Planned |
| Vector Database | ChromaDB | Planned |
| Keyword Retrieval | BM25 | Planned |
| LLMs | Hugging Face models and APIs | Planned |
| Agent Orchestration | Custom implementation, LangChain, LangGraph | Planned |
| User Interface | Gradio | Planned |
| Deployment | Hugging Face Spaces | Planned |
| Version Control | Git and GitHub | In use |

*The technology stack may evolve as development progresses.*

## Development Roadmap

ResearchPilot is being developed in independent modules. Each module will be implemented and tested before integration.

| Phase | Milestone | Status |
|---|---|---|
| 1 | Academic paper discovery and metadata processing | Completed |
| 2 | PDF acquisition and document processing | Completed |
| 2.9 | Modularization and refactoring | Completed |
| 3 | Document chunking | Implemented; modular Colab validation pending |
| 4 | Embeddings and vector storage | Next |
| 5 | Advanced retrieval and RAG | Planned |
| 6 | AI agents and multi-agent orchestration | Planned |
| 7 | Evaluation and optimization | Planned |
| 8 | Application development and deployment | Planned |

- [x] Project planning and architecture
- [x] Initial development environment setup
- [x] Project directory structure
- [x] Configuration and credential management
- [x] Research paper data model
- [x] arXiv API integration
- [x] Semantic Scholar API integration
- [x] OpenAlex API integration
- [x] Metadata normalization and deduplication
- [x] Metadata persistence and discovery caching
- [x] PDF acquisition and processing
- [x] PDF validation and caching
- [x] Text extraction and page-level document structure preservation
- [x] Modular Python package and automated test migration
- [x] Document chunking strategies
- [x] Token-budget enforcement and page-level chunk provenance
- [x] Chunk persistence and structural evaluation
- [x] Phase 3 modular implementation and offline regression
- [ ] Embedding generation
- [ ] Custom vector search implementation
- [ ] ChromaDB integration
- [ ] BM25 keyword retrieval
- [ ] Hybrid retrieval
- [ ] Reranking
- [ ] RAG pipeline
- [ ] RAG evaluation
- [ ] Custom AI agent implementation
- [ ] Research planning agent
- [ ] Literature analysis agent
- [ ] Multi-agent orchestration
- [ ] LangChain and LangGraph integration
- [ ] Literature review generation
- [ ] Gradio interface
- [ ] Hugging Face Spaces deployment
- [ ] End-to-end evaluation

## Development Philosophy

ResearchPilot follows a learning-first development approach.

Rather than immediately relying on frameworks, important concepts will initially be implemented from scratch to understand their internal working.

Examples include:

- Implementing cosine similarity before using a vector database.
- Building top-k document retrieval before adopting advanced retrievers.
- Developing a basic ReAct agent before using LangChain agents.
- Understanding workflow state and routing before implementing LangGraph.
- Evaluating individual components before integrating the complete system.

The goal is to develop both a functional research assistant and a practical understanding of modern AI research systems.

## Development Environment

The project is developed using Google Colab to take advantage of its accessible computing resources. Core application logic resides in independent Python modules stored on Google Drive, while notebooks are used for execution, experimentation and testing. A desktop repository is maintained for Git and GitHub synchronization; local Python installation is not required for this workflow.

The planned deployment platform is Hugging Face Spaces, with Hugging Face ZeroGPU considered for selected GPU-intensive operations where supported.

### Initial Setup

Clone the repository if maintaining a local Git copy:

```bash
git clone https://github.com/nisarsidiki/research-pilot.git
cd research-pilot
```

For Colab development, copy the project files into `MyDrive/ResearchPilot/` on Google Drive, preserving the directory structure. Open `notebooks/ResearchPilot_Execution.ipynb` in Colab, or use the following setup cells.

Mount Google Drive and configure the project root:

```python
from google.colab import drive
from pathlib import Path
import os

drive.mount("/content/drive")
PROJECT_ROOT = Path("/content/drive/MyDrive/ResearchPilot")
os.environ["PROJECT_ROOT"] = str(PROJECT_ROOT)
os.chdir(PROJECT_ROOT)
```

Install the package and its current dependencies in editable mode:

```python
%pip install -e "/content/drive/MyDrive/ResearchPilot[lab]"
```

Refresh package discovery in the running Colab interpreter after installation:

```python
import site
import importlib

for directory in site.getsitepackages():
    site.addsitedir(directory)

importlib.invalidate_caches()
```

Configure optional `S2_API_KEY` and `HF_TOKEN` in Colab Secrets, granting notebook access as needed. Load them before importing application modules:

```python
from google.colab import userdata

for key in ("S2_API_KEY", "HF_TOKEN"):
    try:
        value = userdata.get(key)
        if value:
            os.environ[key] = value
    except Exception:
        print(f"Optional secret {key} unavailable")

from research_pilot.config import initialize_directories
initialize_directories()
```

The current package dependencies are declared in `pyproject.toml`. Additional dependencies for future phases will be introduced as required. See `requirements.txt` and `constraints.txt` for dependency management files.

### Example Usage

```python
from research_pilot.discovery.service import get_papers
from research_pilot.document_processing.candidates import filter_pdf_candidates
from research_pilot.document_processing.pipeline import process_papers

papers, errors = get_papers("retrieval augmented generation security", per_source=8)
candidates, unavailable = filter_pdf_candidates(papers)
print(f"Discovered: {len(papers)}, PDF candidates: {len(candidates)}")

# Review the candidate URL and access permissions before downloading.
if candidates:
    print(candidates[0].pdf_url)
```

After reviewing the candidate, process it in a separate cell:

```python
if candidates:
    records, failures, skipped = process_papers(candidates[:1])
    print("Processed:", len(records), "Failures:", failures)
```

### Chunk an existing processed document

The integrated notebook lists processed-document files so you can select the desired paper. The token-based strategy is used by default. The first run may download tokenizer files.

```python
from research_pilot.config import DOCUMENT_DIR
from research_pilot.retrieval.chunking import (
    load_processed_document, process_document, evaluate, read_chunks
)

files = sorted(p for p in DOCUMENT_DIR.glob("*.jsonl")
               if p.name != "latest_errors.jsonl")
if files:
    record = load_processed_document(files[0])  # select the desired document
    chunks, path, status = process_document(record)
    print(evaluate(record, chunks))
    assert read_chunks(path) == chunks
```

Production chunk files live under `data/processed/chunks/` by default. Experimental lab files stay in `data/processed/chunk_lab/`. A repeat run verifies the reconstructed records and reuses the file when unchanged; it does not skip chunk generation. Tokenizer revision `main` preserves the experiment's identity convention; pin a verified revision before building a durable index.

## Project Structure

```text
research-pilot/
├── src/
│   └── research_pilot/
│       ├── __init__.py
│       ├── config.py
│       ├── models.py
│       ├── utils/
│       │   ├── http.py
│       │   └── storage.py
│       ├── discovery/
│       │   ├── arxiv.py
│       │   ├── semantic_scholar.py
│       │   ├── openalex.py
│       │   ├── deduplication.py
│       │   ├── cache.py
│       │   └── service.py
│       ├── document_processing/
│       │   ├── candidates.py
│       │   ├── downloader.py
│       │   ├── validator.py
│       │   ├── cache.py
│       │   ├── extractor.py
│       │   ├── cleaner.py
│       │   └── pipeline.py
│       ├── retrieval/
│       │   └── chunking/
│       │       ├── models.py
│       │       ├── identity.py
│       │       ├── strategies.py
│       │       ├── tokenizer.py
│       │       ├── cache.py
│       │       ├── evaluation.py
│       │       └── pipeline.py
│       ├── agents/
│       ├── workflows/
│       ├── evaluation/
│       └── reporting/
├── notebooks/
│   └── ResearchPilot_Execution.ipynb
├── tests/
│   ├── test_discovery_unit.py
│   ├── test_discovery_integration.py
│   ├── test_discovery_smoke.py
│   ├── test_pdf_pipeline.py
│   └── test_chunking.py
├── docs/
│   ├── ARCHITECTURE.md
│   ├── MIGRATION_MAP.md
│   ├── TEST_RESULTS.txt
│   └── PHASE_3_MIGRATION.md
├── app/                       # Future application
├── data/                      # Runtime data (not committed)
│   ├── papers/
│   │   └── pdfs/
│   ├── processed/
│   │   ├── documents/
│   │   └── chunks/
│   ├── vector_store/
│   └── evaluation/
├── pyproject.toml
├── requirements.txt
├── constraints.txt
├── .env.example
├── .gitignore
└── README.md
```

Package initialization files are omitted from subdirectories for brevity. Future subsystems are initialized but not yet implemented. Runtime directories are created by the configuration module.

Research datasets, downloaded papers, processed documents, vector indexes, and API credentials should not be committed to the public repository.

## Testing and Validation

Run the automated tests from the project root after package installation:

```bash
python -m unittest discover -s tests -v
```

In Colab, the execution notebook runs the same test suite using a Python subprocess.

| Test suite | Recorded migration result |
|---|---:|
| Discovery unit tests | 31/31 passed |
| Discovery integration tests | 13/13 passed |
| PDF pipeline tests | 6/6 passed |
| Original chunking tests | 9/9 passed |
| Additional chunking integration tests | 6/6 passed |
| Total automated regression tests | 65/65 passed |

The original notebook also recorded 10 successful live discovery smoke checks. Following modularization, live discovery and PDF processing were successfully exercised in Colab, including a PDF with 27 extracted pages. Live checks depend on external provider availability and are separate from the automated regression suite.

The Phase 3 migration revalidated the four character strategies on the supplied processed paper and checked the 243 saved token chunks for source slices, offsets, stored token counts and filename compatibility. Fresh tokenizer execution and dependency installation remain to be verified in Colab.

Further technical details are available in [Architecture](docs/ARCHITECTURE.md), [Migration Map](docs/MIGRATION_MAP.md), and [Test Results](docs/TEST_RESULTS.txt).

## Responsible Research and Limitations

ResearchPilot is intended to assist academic research, not replace critical evaluation by researchers.

- Research findings must be verified against original publications.
- Citations must refer to actual supporting evidence.
- Potential research gaps are suggestions based on the available literature, not automatically proven gaps.
- PDF acquisition must respect copyright, open-access licenses, and source-provider terms.
- Model-generated summaries and conclusions may contain errors and require verification.
- Academic provider coverage, API availability and PDF accessibility may vary.
- Page-level text extraction does not guarantee accurate reconstruction of complex layouts or scanned documents.

## Project Status

**Current Stage:** Modular Document Chunking (Phase 3)

Phases 1, 2 and 2.9 are working in Colab. Phase 3 was implemented and tested in the learning notebook and migrated into the modular package. Offline regression tests passed; rerun the integrated notebook in Colab and commit the verified patch.

**Next Stage:** Phase 4 — Embeddings and Vector Storage. We will verify the model input limit, generate embeddings and develop vector retrieval before integrating ChromaDB. Advanced RAG and agent workflows remain future milestones.

## Author

**Nisar Ahmed Siddiqui**

Computer Science | Artificial Intelligence | Machine Learning | Research

---

*ResearchPilot – Making academic research more intelligent, organized, and accessible.*
