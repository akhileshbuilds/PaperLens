"""
File for OpenSearch client factory.
"""

# Import internal modules
from src.services.opensearch.client import OpenSearchClient
from src.settings.config import get_settings


def make_opensearch_client() -> OpenSearchClient:
    """
    Factory function to create an instance of OpenSearchClient with the appropriate settings.

    :return: An instance of OpenSearchClient.
    """

    settings = get_settings()
    return OpenSearchClient(settings=settings.opensearch)
