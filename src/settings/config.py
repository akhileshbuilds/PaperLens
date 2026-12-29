"""
Configuration file containing all the necessary settings and parameters for the project including database configurations, API keys, logging settings, and other relevant information that can be easily modified without changing the core codebase.
"""

# Import external libraries
from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Define constants
PROJECT_ROOT = Path(__file__).parent.parent
ENV_FILE_PATH = PROJECT_ROOT / ".env"


class BaseConfigSettings(BaseSettings):
    """
    Base configuration settings for the project.
    This class serves as a blueprint for all configuration settings.
    """

    model_config = SettingsConfigDict(
        env_file=[".env", str(ENV_FILE_PATH)],
        env_nested_delimiter="__",  # Support nested env variables
        extra="ignore",  # Ignore extra fields
        frozen=True,  # Make settings immutable after initialization
        case_sensitive=False,  # Environment variables are case-insensitive
    )


class OpenSearchSettings(BaseConfigSettings):
    """
    Configuration settings for OpenSearch.
    """

    model_config = SettingsConfigDict(
        env_file=[".env", str(ENV_FILE_PATH)],
        env_prefix="OPENSEARCH__",
        extra="ignore",
        frozen=True,
        case_sensitive=False,
    )

    host: str = "localhost"
    port: int = 9200
    index_name: str = "paperlens-index"
    chunk_index_suffix: str = "chunks"
    max_text_size: int = 1000000


class SemanticScholarSettings(BaseConfigSettings):
    """
    Configuration settings for Semantic Scholar API.
    """

    model_config = SettingsConfigDict(
        env_file=[".env", str(ENV_FILE_PATH)],
        env_prefix="SEMANTIC_SCHOLAR__",
        extra="ignore",
        frozen=True,
        case_sensitive=False,
    )

    base_url: str = "https://api.semanticscholar.org/graph/v1"
    api_key: str = ""  # Optional API key for higher rate limits
    max_results: int = 100
    max_concurrent_downloads: int = 5
    max_concurrent_parses: int = 1
    max_retries: int = 3
    rate_limit_delay: float = 1.0  # Delay in seconds between API calls
    pdf_cache_dir: str = str(PROJECT_ROOT / "data/scholar_pdfs")
    fields_of_study: list[str] = Field(default_factory=lambda: ["Computer Science", "Engineering", "Mathematics", "Physics"])
    queries: list[str] = Field(
        default=["RAG systems", "LLM agents", "vector search", "machine learning"],
        description="List of search queries to fetch papers from Semantic Scholar.",
    )
    paper_fields: list[str] = Field(
        default_factory=lambda: [
            "title",
            "abstract",
            "publicationDate",
            "year",
            "venue",
            "authors",
            "url",
            "fieldsOfStudy",
            "isOpenAccess",
            "openAccessPdf",
            "referenceCount",
            "citationCount",
            "tldr",
            "externalIds",
        ]
    )


class PDFParserSettings(BaseConfigSettings):
    """
    Configuration settings for PDF parser.
    """

    model_config = SettingsConfigDict(
        env_file=[".env", str(ENV_FILE_PATH)],
        env_prefix="PDF_PARSER__",
        extra="ignore",
        frozen=True,
        case_sensitive=False,
    )

    max_pages: int = 100
    max_file_size_mb: int = 50
    do_ocr: bool = False
    do_table_structure: bool = True


class JinaSettings(BaseConfigSettings):
    """
    Configuration settings for Jina AI Embeddings.
    """

    model_config = SettingsConfigDict(
        env_file=[".env", str(ENV_FILE_PATH)],
        env_prefix="JINA__",
        extra="ignore",
        frozen=True,
        case_sensitive=False,
    )

    api_key: str = ""
    base_url: str = "https://api.jina.ai/v1/embeddings"
    embeddings_model: str = "jina-embeddings-v4"
    dimensions: int = 1024
    batch_size: int = 100


class ChunkerSettings(BaseConfigSettings):
    """
    Configuration settings for text chunking.
    """

    model_config = SettingsConfigDict(
        env_file=[".env", str(ENV_FILE_PATH)],
        env_prefix="CHUNKER__",
        extra="ignore",
        frozen=True,
        case_sensitive=False,
    )

    chunk_size: int = 600
    chunk_overlap: int = 100
    chunk_min_size: int = 100
    chunk_max_size: int = 800


class Settings(BaseConfigSettings):
    """
    Main configuration settings for the project, aggregating all individual service settings.
    """

    # General settings
    app_version: str = "0.1.0"
    debug: bool = False
    environment: Literal["DEV", "UAT", "PROD"] = "DEV"
    service_name: str = "paperlens-api"

    # Database settings
    postgres_database_url: str = "postgresql+asyncpg://test_user:test_password@localhost:5432/paperlens_db"
    postgres_echo_sql: bool = False
    postgres_pool_size: int = 20
    postgres_max_overflow: int = 0

    # Ollama settings
    ollama_host: str = "http://localhost:11434"
    ollama_model: str = "llama3.2:1b"
    ollama_timeout: int = 300

    # OpenSearch settings
    opensearch: OpenSearchSettings = Field(
        default_factory=OpenSearchSettings,
        description="Configuration settings for OpenSearch service.",
    )

    # Semantic Scholar settings
    semantic_scholar: SemanticScholarSettings = Field(
        default_factory=SemanticScholarSettings,
        description="Configuration settings for Semantic Scholar API.",
    )

    # PDF parser settings
    pdf_parser: PDFParserSettings = Field(
        default_factory=PDFParserSettings,
        description="Configuration settings for PDF parser service.",
    )

    # Jina AI Embeddings settings
    jina: JinaSettings = Field(
        default_factory=JinaSettings,
        description="Configuration settings for Jina AI Embeddings service.",
    )

    # Text chunker settings
    chunker: ChunkerSettings = Field(
        default_factory=ChunkerSettings,
        description="Configuration settings for text chunking service.",
    )

    @field_validator("postgres_database_url")
    @classmethod
    def validate_database_url(cls, value: str) -> str:
        """
        Validate the database URL. The app should not start if the URL is invalid to prevent runtime errors.
        """

        if not (value.startswith("postgresql://") or value.startswith("postgresql+asyncpg://")):
            raise ValueError("Invalid database URL. It must start with 'postgresql://' or 'postgresql+asyncpg://'")

        return value


def get_settings() -> Settings:
    """
    Get application settings from .env file.
    """
    return Settings()
