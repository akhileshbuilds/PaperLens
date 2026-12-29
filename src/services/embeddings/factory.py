"""
File for Jina Embeddings client factory.
"""

# Import internal modules
from src.services.embeddings.jina_client import JinaEmbeddingsClient
from src.settings.config import get_settings


def make_embeddings_client() -> JinaEmbeddingsClient:
    """
    Factory function to create an instance of JinaEmbeddingsClient with the appropriate settings.

    :return: An instance of JinaEmbeddingsClient.
    """

    settings = get_settings()
    return JinaEmbeddingsClient(settings=settings.jina)
