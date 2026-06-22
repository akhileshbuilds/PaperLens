"""
File for OpenSearch client. This module defines the OpenSearchClient class, which provides methods for interacting with the OpenSearch service, including health checks, index setup, document indexing, and search functionality.
"""

# Import external libraries
from opensearchpy import AsyncOpenSearch
from opensearchpy.exceptions import RequestError

# Import internal modules
from src.schemas.api.search import HybridSearchRequest
from src.services.opensearch.index_config_hybrid import (
    CHUNK_INDEX_MAPPING,
    PAPER_INDEX_MAPPING,
    RRF_PIPELINE,
    RRF_PIPELINE_ID,
)
from src.services.opensearch.query_builder import OpenSearchQueryBuilder
from src.settings.config import OpenSearchSettings


class OpenSearchClient:
    """
    OpenSearch client for interacting with the OpenSearch service.
    """

    def __init__(self, settings: OpenSearchSettings) -> None:
        """
        Initialize the OpenSearch client.

        :param settings: The OpenSearch settings instance.
        """

        self._settings = settings
        self._client = AsyncOpenSearch(
            hosts=[
                {
                    "host": self._settings.host,
                    "port": self._settings.port,
                }
            ],
            http_compress=True,  # Enable HTTP compression
            timeout=30,  # Set timeout for requests
            max_retries=3,  # Set maximum number of retries
            retry_on_timeout=True,  # Retry on timeout
            verify_certs=False,  # Disable SSL cert verification (dev only),
            use_ssl=False,  # No SSL (security-disabled container)
        )

    @property
    def paper_index_name(self) -> str:
        """
        Get the name of the paper index.

        :return: The name of the paper index.
        """

        return self._settings.index_name

    @property
    def chunk_index_name(self) -> str:
        """
        Get the name of the chunk index.

        :return: The name of the chunk index.
        """

        return f"{self._settings.index_name}_{self._settings.chunk_index_suffix}"

    async def health_check(self) -> str:
        """
        Perform a health check on the OpenSearch cluster.

        :return: The health status of the cluster.
        """

        response = await self._client.cluster.health()
        return response["status"]

    async def setup_indices(self) -> None:
        """
        Set up the OpenSearch indices for papers and chunks with the appropriate mappings and settings.

        It creates paper and chunk indices if they don't already exist. If they exist, it ignores the error and continues.

        :return: None
        :raises RequestError: If there is an error creating the indices other than "resource_already_exists_exception".
        """

        # Create Paper Index
        try:
            await self._client.indices.create(
                index=self.paper_index_name,
                body=PAPER_INDEX_MAPPING,
            )
        except RequestError as e:
            if e.error != "resource_already_exists_exception":
                raise

        # Create Chunk Index
        try:
            await self._client.indices.create(
                index=self.chunk_index_name,
                body=CHUNK_INDEX_MAPPING,
            )
        except RequestError as e:
            if e.error != "resource_already_exists_exception":
                raise

        # Create RRF pipeline (PUT is idempotent - no existence check needed)
        await self._client.ingest.put_pipeline(
            id=RRF_PIPELINE_ID,
            body=RRF_PIPELINE,
        )

    async def index_paper(self, paper: dict) -> None:
        """
        Index a paper document into the paper index.

        :param paper: The paper document to index.
        """

        await self._client.index(
            index=self.paper_index_name,
            body=paper,
            id=paper["paper_id"],
        )

    async def search_papers(self, request: HybridSearchRequest) -> dict:
        """
        Perform a search for papers using the provided hybrid search request.

        :param request: The hybrid search request containing the query and optional filters.
        :return: A list of search results ranked by relevance.
        """

        # Build the OpenSearch query DSL using the query builder
        query_dsl = OpenSearchQueryBuilder.build_bm25_query(
            query=request.query,
            filters=request.filters,
            size=request.size,
            from_=request.from_,
        )

        # Execute the search query against the paper index
        response = await self._client.search(
            index=self.paper_index_name,
            body=query_dsl,
        )

        # Extract and return the search hits from the response
        hits = self._map_hits(response)
        return {
            "hits": hits,
            "total": response.get("hits", {}).get("total", {}).get("value", 0),
            "took_ms": response.get("took", 0),
        }

    @staticmethod
    def _map_hits(response: dict) -> list[dict]:
        """
        Map the search hits from the OpenSearch response to a list of dictionaries.

        :param response: The OpenSearch response containing the search hits.
        :return: A list of search hits as dictionaries.
        """

        hits = []
        for hit in response.get("hits", {}).get("hits", []):
            doc = hit.get("_source", {})
            doc["score"] = hit.get("_score", 0.0)
            doc["highlights"] = hit.get("highlight", {})
            hits.append(doc)

        return hits

    async def search_unified(self, request: HybridSearchRequest) -> list[dict]:
        """
        Perform a unified search that combines BM25 keyword search and vector search results using RRF normalization.

        :param request: The hybrid search request containing the query and optional filters.
        :return: A list of search results ranked by relevance.
        """

        raise NotImplementedError("Unified search is not implemented yet.")

    async def close(self) -> None:
        """
        Close the OpenSearch client connection.

        :return: None
        """

        await self._client.close()
