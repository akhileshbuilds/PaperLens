"""
Module for generating summary reports of the ingestion pipeline results.
"""

# Standard library imports
import json
import logging
from datetime import datetime, timezone

# Configure logging
logger = logging.getLogger(__name__)


def generate_report(**context) -> None:
    """
    Generate a report summarizing the results of the metadata fetching task, including totals and per-query statistics, and push it to XCom for potential downstream use.

    :param context: Airflow context dictionary
    :return: None
    """

    # Get TaskInstance from context
    ti = context["ti"]

    # Pull stats from XCom
    setup_info = (
        ti.xcom_pull(
            key="setup_info",
            task_ids="setup_environment",
        )
        or {}
    )

    fetch_results = (
        ti.xcom_pull(
            key="fetch_results",
            task_ids="fetch_papers",
        )
        or {}
    )

    # Extract query results
    query_results = fetch_results.get("query_results", [])

    # Aggregate totals by summing across all query result dicts
    total_papers_fetched = sum(r["stats"]["papers_fetched"] for r in query_results)
    total_pdfs_downloaded = sum(r["stats"]["pdfs_downloaded"] for r in query_results)
    total_pdfs_parsed = sum(r["stats"]["pdfs_parsed"] for r in query_results)
    total_papers_stored = sum(r["stats"]["papers_stored"] for r in query_results)
    total_pdfs_skipped = sum(r["stats"]["pdfs_skipped"] for r in query_results)
    total_pdfs_failed = sum(r["stats"]["pdfs_failed"] for r in query_results)

    # Build report dict
    report = {
        "run_at": datetime.now(timezone.utc).isoformat(),
        "db_host": setup_info.get("db_host"),
        "total_queries_run": len(query_results),
        "error_count": fetch_results.get("error_count", 0),
        "totals": {
            "papers_fetched": total_papers_fetched,
            "pdfs_downloaded": total_pdfs_downloaded,
            "pdfs_parsed": total_pdfs_parsed,
            "papers_stored": total_papers_stored,
            "pdfs_skipped": total_pdfs_skipped,
            "pdfs_failed": total_pdfs_failed,
        },
        "per_query_results": query_results,
    }

    # Push report to XCom for potential downstream use
    ti.xcom_push(
        key="daily_report",
        value=report,
    )

    # Log the report
    logger.info(f"Daily report generated:\n{json.dumps(report, indent=2)}")
