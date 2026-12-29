"""
File for Jina Embeddings client. This module provides a client for interacting with the Jina AI Embeddings API, allowing users to generate embeddings for text data.
"""

# Import external libraries
import logging

import httpx
from httpx_retries import RetryTransport

# Import internal modules
from src.exceptions import JinaAuthenticationError, JinaEmbeddingsException
from src.schemas.embeddings.jina import EmbeddingRequest, EmbeddingResponse
from src.settings.config import JinaSettings

# Setup logging
logger = logging.getLogger(__name__)


class JinaEmbeddingsClient:
    """
    Client for interacting with Jina AI Embeddings API.
    """

    def __init__(self, settings: JinaSettings) -> None:
        """
        Initialize the JinaEmbeddingsClient with the provided settings.

        :param settings: JinaSettings object containing configuration for the Jina API.
        """

        self.settings = settings
        self.batch_size = self.settings.batch_size
        self.timeout = httpx.Timeout(
            30.0,
            connect=10.0,
        )
        self.retry_transport = RetryTransport(
            retries=3,
            backoff_factor=0.5,
            status_forcelist=[429, 500, 502, 503, 504],
        )
        self.client = httpx.AsyncClient(
            base_url=self.settings.base_url,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.settings.api_key}",
            },
            transport=self.retry_transport,
        )

    async def embed_passages(self, texts: list[str]) -> list[list[float]]:
        """
        Generate embeddings for list of texts using Jina  AI Embeddings API.

        :param texts: List of texts to be embedded.
        :return: List of embedding vectors corresponding to input texts.
        """

        # If texts is empty, return
        if not texts:
            return []

        # Loop through texts in batches and generate embeddings
        embeddings = []
        for text in range(0, len(texts), self.batch_size):
            batch = texts[text : text + self.batch_size]

            # Create EmbeddingRequest object
            request = EmbeddingRequest(
                input=batch,
                model=self.settings.embeddings_model,
                embedding_type="float",
                dimensions=self.settings.dimensions,
                task="retrieval.passage",
                truncate=True,
            )

            # Send request to Jina API
            response = await self._call_api(request=request)
            embeddings.extend(item["embedding"] for item in response.data)

        return embeddings

    async def embed_query(self, query: str) -> list[float]:
        """
        Generate embedding for a single query using Jina AI Embeddings API.

        :param query: Query text to be embedded.
        :return: Embedding vector corresponding to the input query.
        """

        # If query is empty, return
        if not query:
            return []

        # Create EmbeddingRequest object
        request = EmbeddingRequest(
            input=[query],
            model=self.settings.embeddings_model,
            embedding_type="float",
            dimensions=self.settings.dimensions,
            task="retrieval.query",
            truncate=True,
        )

        # Send request to Jina API
        response = await self._call_api(request=request)
        query_embedding = response.data[0]["embedding"] if response.data else []

        return query_embedding

    async def close(self) -> None:
        """
        Close the HTTP client session to free up resources.
        """

        await self.client.aclose()

    async def _call_api(self, request: EmbeddingRequest) -> EmbeddingResponse:
        """
        Call Jina AI Embeddings API with the provided request and return the response.

        :param request: EmbeddingRequest object containing the request data.
        :return: EmbeddingResponse object containing the response data.
        """

        try:
            response = await self.client.post(
                url="",
                json=request.model_dump(),
                timeout=self.timeout,
            )

            response.raise_for_status()
            return EmbeddingResponse.model_validate(response.json())

        except httpx.HTTPStatusError as e:
            # Handle HTTP errors based on status codes
            if e.response.status_code == 401:
                logger.error(f"Authentication failed: {e.response.text}")
                raise JinaAuthenticationError("Authentication failed. Please check necessary permissions and API key.")

            else:
                logger.error(f"HTTP error occurred: {e.response.text}")
                raise JinaEmbeddingsException(f"HTTP error occurred: {e.response.text}")

        except Exception as e:
            logger.error(f"An unexpected error occurred: {str(e)}")
            raise
