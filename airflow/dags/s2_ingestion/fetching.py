"""
Metadata fetching module for Airflow DAG.

This module handles the asynchronous fetching and processing of research paper metadata from Semantic Scholar based on configured queries. It provides the main Airflow task operator that orchestrates metadata retrieval, error handling, and result aggregation, pushing results to XCom for downstream task dependencies.
"""

# Standard library imports
import asyncio
import logging
from datetime import datetime, timezone

# Internal modules imports
from airflow.dags.s2_ingestion.common import get_async_session, get_metadata_fetcher
from src.settings.config import get_settings

# Configure logging
logger = logging.getLogger(__name__)


async def _async_fetch() -> dict:
    """
    Async function to perform the metadata fetching task, including error handling and logging.

    :return: A dictionary containing summary statistics of the fetching process
    """

    # Get settings
    settings = get_settings()

    # Get MetadataFetcherService instance
    metadata_fetcher = get_metadata_fetcher()

    # List to hold stats for all queries
    all_stats = []
    errors = []

    # Fetch metadata for all papers
    async with get_async_session() as session:
        for query in settings.semantic_scholar.queries:
            try:
                # Fetch metadata for the query
                stats = await metadata_fetcher.fetch_and_process_papers(
                    query=query,
                    session=session,
                )

                all_stats.append({
                    "query": query,
                    "stats": stats,
                })

                logger.info(f"Successfully fetched metadata for query: '{query}': {stats['papers_fetched']} papers fetched")

            except Exception as e:
                logger.error(f"Error fetching metadata for query '{query}': {e}")
                errors.append({
                    "query": query,
                    "error": str(e),
                })

    if len(errors) == len(settings.semantic_scholar.queries):
        logger.error("All queries failed to fetch metadata.")
        raise RuntimeError("All queries failed to fetch metadata - aborting task")

    # Log summary of results
    summary_stats = {
        "query_results": all_stats,
        "error_count": len(errors),
        "total_queries": len(settings.semantic_scholar.queries),
    }
    logger.info(f"Summary of metadata fetching: {summary_stats}")

    return summary_stats


def fetch_papers(**context) -> None:
    """
    Fetch research paper metadata asynchronously and push results to XCom.

    :param context: Airflow context dictionary
    :return: None
    """

    # Get TaskInstance from context
    ti = context["ti"]

    # Run the async fetching function and get results
    results = asyncio.run(_async_fetch())

    # Push results to XCom for downstream tasks
    ti.xcom_push(
        key="fetch_results",
        value=results,
    )

    # Log summary of results
    total_papers_stored = sum(r["stats"]["papers_stored"] for r in results["query_results"])
    logger.info(f"Total papers stored across all queries: {total_papers_stored}")
