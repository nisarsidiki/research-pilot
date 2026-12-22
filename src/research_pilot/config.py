from pathlib import Path
import os
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import model_validator

class Settings(BaseSettings):
    PROJECT_NAME: str = "ResearchPilot"
    PROJECT_ROOT: Path = Path(__file__).resolve().parents[2]
    PAPERS_DIR: Path | None = None
    PROCESSED_DIR: Path | None = None
    VECTOR_STORE_DIR: Path | None = None
    CHUNK_DIR: Path | None = None
    EMBEDDING_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"
    LLM_PROVIDER: str = "huggingface"
    LLM_MODEL: str = ""
    MAX_SEARCH_RESULTS: int = 10
    CHUNK_SIZE: int = 800
    CHUNK_OVERLAP: int = 150
    CHUNK_TOKEN_BUDGET: int = 220
    TOKENIZER_REVISION: str = "main"
    TOP_K: int = 5
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @model_validator(mode="after")
    def resolve_paths(self):
        self.PAPERS_DIR = self.PAPERS_DIR or self.PROJECT_ROOT / "data/papers"
        self.PROCESSED_DIR = self.PROCESSED_DIR or self.PROJECT_ROOT / "data/processed"
        self.VECTOR_STORE_DIR = self.VECTOR_STORE_DIR or self.PROJECT_ROOT / "data/vector_store"
        self.CHUNK_DIR = self.CHUNK_DIR or self.PROCESSED_DIR / "chunks"
        return self

settings = Settings()
PROJECT_ROOT = settings.PROJECT_ROOT
DATA_DIR = PROJECT_ROOT / "data"
PAPERS_DIR = settings.PAPERS_DIR
PROCESSED_DIR = settings.PROCESSED_DIR
VECTOR_STORE_DIR = settings.VECTOR_STORE_DIR
EVALUATION_DIR = DATA_DIR / "evaluation"
SRC_DIR = PROJECT_ROOT / "src"
APP_DIR = PROJECT_ROOT / "app"
TESTS_DIR = PROJECT_ROOT / "tests"
NOTEBOOKS_DIR = PROJECT_ROOT / "notebooks"
PDF_DIR = PAPERS_DIR / "pdfs"
DOCUMENT_DIR = PROCESSED_DIR / "documents"
CHUNK_DIR = settings.CHUNK_DIR

def initialize_directories():
    for directory in (PAPERS_DIR, PROCESSED_DIR, VECTOR_STORE_DIR, EVALUATION_DIR, PDF_DIR, DOCUMENT_DIR, CHUNK_DIR, SRC_DIR, APP_DIR, TESTS_DIR, NOTEBOOKS_DIR):
        directory.mkdir(parents=True, exist_ok=True)
