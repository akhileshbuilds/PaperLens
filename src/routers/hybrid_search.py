""" """

# Import external libraries
from fastapi import APIRouter

# Import internal modules
from src.dependencies import OpenSearchClientDependency
from src.schemas.api.search import HybridSearchRequest, SearchHit, SearchResponse

hybrid_search_router = APIRouter(
    prefix="/hybrid-search",
    tags=["search"],
)


@hybrid_search_router.post("/", response_model=SearchResponse)
async def search_papers(
    request: HybridSearchRequest,
    opensearch: OpenSearchClientDependency,
) -> SearchResponse:
    """
    Hybrid search endpoint that combines traditional keyword-based search with vector-based semantic search to provide more relevant results.

    :param request: The search request containing the query and optional filters.
    :param opensearch: The OpenSearch client dependency injected by FastAPI.
    :return: A SearchResponse containing the search results and metadata.
    """

    # Perform the search using OpenSearch client
    result = await opensearch.search_papers(request)
    return SearchResponse(
        hits=[SearchHit(**hit) for hit in result["hits"]],
        total=result["total"],
        took_ms=result["took_ms"],
        query=request.query,
    )
