"""
File for common/shared factories - async engine, session, service instances, etc. that can be used across multiple DAGs. Build once, import everywhere.
"""

# Standard library imports
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

# Internal modules imports
from src.events.factory import make_event_bus
from src.events.handlers import OpenSearchIndexHandler
from src.events.types import PaperIngested
from src.services.metadata_fetcher import MetadataFetcherService, make_metadata_fetcher_service
from src.services.opensearch.factory import make_opensearch_client
from src.services.pdf_parser.factory import make_pdf_parser_service
from src.services.semantic_scholar.factory import make_semantic_scholar_client
from src.settings.config import get_settings


def get_metadata_fetcher() -> MetadataFetcherService:
    """
    Factory function to create and return a MetadataFetcherService instance with all dependencies injected.
    """

    # Get settings from centralized config
    settings = get_settings()

    # Get Semantic Scholar client instance from factory
    semantic_scholar_client = make_semantic_scholar_client()

    # Get PDF parser service instance from factory
    pdf_parser_service = make_pdf_parser_service()

    # Get OpenSearch client instance from factory
    opensearch_client = make_opensearch_client()

    # Get event bus instance from factory
    event_bus = make_event_bus()

    # Get event handler instance for OpenSearch indexing
    os_index_handler = OpenSearchIndexHandler(opensearch_client)

    # Subscribe OpenSearch indexing handler to PaperIngested events on the event bus
    event_bus.subscribe(
        event_type=PaperIngested,
        handler=os_index_handler.handle_paper_ingested,
    )

    # Build and return MetadataFetcherService instance
    metadata_fetcher = make_metadata_fetcher_service(
        semantic_scholar_client=semantic_scholar_client,
        pdf_parser_service=pdf_parser_service,
        settings=settings,
        event_bus=event_bus,
    )

    return metadata_fetcher


@asynccontextmanager
async def get_async_session() -> AsyncGenerator[AsyncSession, None]:
    """
    Factory function to create and yield an async SQLAlchemy session for database interactions.
    """

    # Get DB URL
    settings = get_settings()
    database_url = settings.postgres_database_url

    # Create async engine
    engine = create_async_engine(
        database_url,
        echo=settings.postgres_echo_sql,
        pool_size=settings.postgres_pool_size,
        max_overflow=settings.postgres_max_overflow,
    )

    # Create session factory
    session_factory = async_sessionmaker(
        engine,
        expire_on_commit=False,
    )

    # Yield session for use in async context
    try:
        async with session_factory() as session:
            yield session
    finally:
        await engine.dispose()
