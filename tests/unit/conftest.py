"""
Shared pytest fixtures for testing services in PaperLens.
"""

# Standard library
import sys
from unittest.mock import AsyncMock, MagicMock

import pytest

# ── Block Docling ML model loading at import time ─────────────────────────────
# Docling's DocumentConverter loads large ML models on first import. We stub out the relevant modules in sys.modules BEFORE any src imports, so the model is never initialised during the test session.
_docling_mocks = [
    "docling",
    "docling.datamodel",
    "docling.datamodel.base_models",
    "docling.datamodel.pipeline_options",
    "docling.document_converter",
    "docling.pipeline",
    "docling.backend",
]

for _mod in _docling_mocks:
    if _mod not in sys.modules:
        sys.modules[_mod] = MagicMock()

# Import internal modules
from src.schemas.semantic_scholar.paper import SemanticScholarPaper
from src.services.pdf_parser.parser import PDFParserService
from src.services.semantic_scholar.client import SemanticScholarClient
from src.settings.config import SemanticScholarSettings, Settings


@pytest.fixture
def semantic_scholar_settings() -> SemanticScholarSettings:
    """
    Provides a mock settings object with default values for testing.
    """

    return SemanticScholarSettings(
        base_url="https://api.semanticscholar.org/graph/v1",
        api_key="",
        max_results=10,
        max_concurrent_downloads=2,
        max_concurrent_parses=1,
        max_retries=2,
        rate_limit_delay=0.0,  # zero delay so tests don't sleep
        pdf_cache_dir="/tmp/test_pdfs",
        queries=["test query"],
        fields_of_study=["Computer Science"],
        paper_fields=["title", "abstract", "paperId"],
    )


@pytest.fixture
def mock_settings(semantic_scholar_settings) -> MagicMock:
    """
    Creates a mock Settings object with the provided SemanticScholarSettings. This allows tests to use settings without relying on .env files or actual configuration.
    """

    settings = MagicMock(spec=Settings)  # creates a mock having same attributes as Settings, but doesn't read .env
    settings.semantic_scholar = semantic_scholar_settings
    return settings


@pytest.fixture
def mock_semantic_scholar_client() -> AsyncMock:
    """
    Creates a mock SemanticScholarClient for testing purposes.
    This mock can be used to simulate API responses without making real HTTP calls.
    """

    return AsyncMock(spec=SemanticScholarClient)


@pytest.fixture
def mock_pdf_parser() -> AsyncMock:
    """
    Creates a mock PDFParserService for testing purposes.
    This mock can be used to simulate PDF parsing without actually reading files.
    """

    return AsyncMock(spec=PDFParserService)


@pytest.fixture
def mock_async_session() -> AsyncMock:
    """
    Creates a mock async database session. This is used to mock the database session in tests without needing a real database connection.
    """

    return AsyncMock()


@pytest.fixture
def sample_semantic_paper() -> SemanticScholarPaper:
    """
    Provides a sample SemanticScholarPaper object for testing.
    """

    # A valid paper dict — construct via alias since the schema uses aliases
    return SemanticScholarPaper(**{
        "paperId": "abc123",
        "title": "Attention Is All You Need",
        "abstract": "The dominant sequence...",
        "isOpenAccess": True,
        "openAccessPdf": {"url": "https://arxiv.org/pdf/1706.03762.pdf", "status": "GREEN"},
        "fieldsOfStudy": ["Computer Science"],
        "referenceCount": 40,
        "citationCount": 80000,
        "tldr": {"model": "tldr@v2.0.0", "text": "A transformer-based model."},
    })


@pytest.fixture
def sample_s2_paper_no_pdf() -> SemanticScholarPaper:

    return SemanticScholarPaper(**{
        "paperId": "def456",
        "title": "BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding",
        "abstract": "We introduce a new language representation model called BERT...",
        "isOpenAccess": False,
        "openAccessPdf": None,
        "fieldsOfStudy": ["Computer Science"],
        "referenceCount": 50,
        "citationCount": 90000,
        "tldr": {"model": "tldr@v2.0.0", "text": "A transformer-based model for NLP."},
    })
