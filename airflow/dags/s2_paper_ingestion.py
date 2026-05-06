"""
Module for orchestrating the ingestion of metadata from the Semantic Scholar API, including setup, fetching, and reporting tasks.
"""

# Standard library imports
from datetime import datetime, timedelta  # noqa: I001

from airflow import DAG
from airflow.operators.python import PythonOperator

# Internal modules imports
from airflow.dags.s2_ingestion.fetching import fetch_papers
from airflow.dags.s2_ingestion.reporting import generate_report
from airflow.dags.s2_ingestion.setup import setup_environment


# Define default arguments for the DAG
default_args = {
    "owner": "paperlens",
    "retries": 2,
    "retry_delay": timedelta(minutes=5),
}

# Define the DAG
with DAG(
    dag_id="semantic_scholar_paper_ingestion",
    description="DAG to ingest research paper metadata from Semantic Scholar based on configured queries",
    schedule="0 6 * * 1-5",  # every weekday at 6:00 AM UTC
    start_date=datetime(2026, 5, 6),
    catchup=False,
    max_active_runs=1,
    default_args=default_args,
    tags=["paperlens", "semantic_scholar", "ingestion"],
) as dag:
    # Task 1: Setup environment
    setup_task = PythonOperator(
        task_id="setup_environment",
        python_callable=setup_environment,
    )

    # Task 2: Fetch papers metadata
    fetch_task = PythonOperator(
        task_id="fetch_papers",
        python_callable=fetch_papers,
    )

    # Task 3: Generate report
    report_task = PythonOperator(
        task_id="generate_report",
        python_callable=generate_report,
    )

    # Define task dependencies
    setup_task >> fetch_task >> report_task
