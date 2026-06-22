"""
API tests for POST /api/v1/hybrid-search/ endpoint.
Both the database session and OpenSearch client are mocked — no real services needed.
A local async_client fixture overrides get_db_session and get_opensearch_client.
"""

# Import standard library
from unittest.mock import AsyncMock

import pytest
from httpx import ASGITransport, AsyncClient

# Import internal modules
from src.dependencies import get_db_session, get_opensearch_client
from src.main import app
from src.services.opensearch.client import OpenSearchClient


# ── Fixtures ──────────────────────────────────────────────────────────────────
@pytest.fixture
def mock_opensearch() -> AsyncMock:
    """
    OpenSearchClient mock pre-configured with a single realistic hit.
    """

    client = AsyncMock(spec=OpenSearchClient)
    client.search_papers.return_value = {
        "hits": [
            {
                "paper_id": "abc123",
                "title": "Attention Is All You Need",
                "abstract": "We propose the Transformer architecture...",
                "score": 1.85,
                "highlights": {"title": ["<em>Attention</em> Is All You Need"]},
                "year": 2017,
                "citation_count": 50000,
                "authors": None,
                "fields_of_study": ["Computer Science"],
                "publication_date": "2017-12-06",
                "url": None,
                "venue": "NeurIPS",
                "tldr": None,
            }
        ],
        "total": 1,
        "took_ms": 5,
    }

    return client


@pytest.fixture
async def mock_db_session() -> AsyncMock:
    return AsyncMock()


@pytest.fixture
async def async_client(mock_db_session, mock_opensearch):
    """
    HTTP client with both DB and OpenSearch dependencies mocked.
    Defined locally to avoid polluting the shared conftest with OpenSearch overrides.
    """

    async def _override_db():
        yield mock_db_session

    app.dependency_overrides[get_db_session] = _override_db
    app.dependency_overrides[get_opensearch_client] = lambda: mock_opensearch

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        yield client

    app.dependency_overrides.clear()


# ── Tests ─────────────────────────────────────────────────────────────────────
async def test_valid_search_returns_200(async_client):
    response = await async_client.post(
        "/api/v1/hybrid-search/",
        json={"query": "attention mechanism"},
    )

    assert response.status_code == 200


async def test_response_has_correct_shape(async_client):
    response = await async_client.post(
        "/api/v1/hybrid-search/",
        json={"query": "transformer architecture"},
    )

    data = response.json()

    assert "hits" in data
    assert "total" in data
    assert "took_ms" in data
    assert "query" in data
    assert data["query"] == "transformer architecture"
    assert data["total"] == 1
    assert data["took_ms"] == 5


async def test_response_hit_has_expected_fields(async_client):
    response = await async_client.post(
        "/api/v1/hybrid-search/",
        json={"query": "attention"},
    )

    hits = response.json()["hits"]

    assert len(hits) == 1
    assert hits[0]["title"] == "Attention Is All You Need"
    assert hits[0]["year"] == 2017
    assert hits[0]["score"] == 1.85


async def test_empty_query_returns_422(async_client):
    response = await async_client.post(
        "/api/v1/hybrid-search/",
        json={"query": ""},
    )

    assert response.status_code == 422


async def test_missing_query_field_returns_422(async_client):
    response = await async_client.post(
        "/api/v1/hybrid-search/",
        json={},
    )

    assert response.status_code == 422


async def test_get_method_returns_405(async_client):
    response = await async_client.get("/api/v1/hybrid-search/")
    assert response.status_code == 405


async def test_search_with_filters_passes_to_opensearch(async_client, mock_opensearch):
    response = await async_client.post(
        "/api/v1/hybrid-search/",
        json={
            "query": "neural networks",
            "filters": {
                "year_from": 2020,
                "min_citations": 100,
                "fields_of_study": ["Computer Science"],
            },
        },
    )

    assert response.status_code == 200

    # Verify search_papers was called (filters flowed through)
    mock_opensearch.search_papers.assert_called_once()
