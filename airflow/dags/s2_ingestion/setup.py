"""
File for Setup module to validate environment configuration and external dependencies.
Fails fast on misconfiguration or service issues to avoid wasted DAG execution time.
"""

# Standard library imports
import asyncio  # noqa: I001
import logging
from datetime import datetime, timezone
from urllib.parse import urlparse

from airflow.models import TaskInstance
from sqlalchemy import text

# Internal modules imports
from airflow.dags.s2_ingestion.common import get_async_session
from src.settings.config import get_settings

# Configure logging
logger = logging.getLogger(__name__)


async def _async_setup(ti: TaskInstance) -> None:
    """
    Async function to perform environment setup tasks, such as validating configuration and checking database connectivity.

    :param ti: Airflow TaskInstance for pushing XComs
    :return: None
    """

    # Get settings, verify it loads without errors
    settings = get_settings()

    # Verify database connectivity
    async with get_async_session() as session:
        result = await session.execute(text("SELECT 1"))
        logger.info(f"Database connectivity verified: {result.scalar()}")

    # extract DB host from DB URL
    parsed_url = urlparse(str(settings.postgres_database_url))

    # Push to XCom
    ti.xcom_push(
        key="setup_info",
        value={
            "db_host": parsed_url.hostname,
            "db_connected": True,  # only if SELECT 1 succeeds
            "checked_at": datetime.now(timezone.utc).isoformat(),
        },
    )
    logger.info("Environment setup completed successfully - DB connected")


def setup_environment(**context) -> None:
    """
    Synchronous wrapper for the async environment setup function.

    :param context: Airflow context dictionary
    :return: None
    """

    # Get TaskInstance from context
    ti = context["ti"]

    # Run async setup function in event loop
    asyncio.run(_async_setup(ti))
