"""
Unit tests for the SemanticScholarClient service.
Tests cover search, batch fetch, PDF download, rate limiting, retry logic, and error handling.
All HTTP calls are mocked — no real API calls are made.
"""

# Standard library
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

# Internal modules
from src.exceptions import (
    SemanticScholarBadRequest,
    SemanticScholarRateLimitError,
)
from src.services.semantic_scholar.client import SemanticScholarClient
from src.settings.config import SemanticScholarSettings


# ── Helpers ───────────────────────────────────────────────────────────────────
def _make_mock_http_client(status_code: int, json_data) -> MagicMock:
    """
    Build a mock httpx.AsyncClient whose .request() returns a response
    with the given status_code and json_data.
    """

    mock_response = MagicMock()
    mock_response.status_code = status_code
    mock_response.json.return_value = json_data
    mock_response.text = str(json_data)
    mock_response.headers = {"Content-Type": "application/json"}

    mock_client = AsyncMock()
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)
    mock_client.request = AsyncMock(return_value=mock_response)

    return mock_client


# ── search_papers ─────────────────────────────────────────────────────────────
@patch("src.services.semantic_scholar.client.httpx.AsyncClient")
async def test_search_papers_success(mock_httpx_class, semantic_scholar_settings):
    """
    Returns a list of SemanticScholarPaper instances on success.
    """

    mock_httpx_class.return_value = _make_mock_http_client(
        status_code=200,
        json_data={"data": [{"paperId": "abc123", "title": "Attention Is All You Need"}]},
    )

    client = SemanticScholarClient(settings=semantic_scholar_settings)
    papers = await client.search_papers(query="transformers", fields=["title"])

    assert len(papers) == 1
    assert papers[0].semantic_scholar_id == "abc123"
    assert papers[0].title == "Attention Is All You Need"


@patch("src.services.semantic_scholar.client.httpx.AsyncClient")
async def test_search_papers_empty_result(mock_httpx_class, semantic_scholar_settings):
    """
    Returns empty list when API returns no results.
    """

    mock_httpx_class.return_value = _make_mock_http_client(
        status_code=200,
        json_data={"data": []},
    )

    client = SemanticScholarClient(settings=semantic_scholar_settings)
    papers = await client.search_papers(query="zzz", fields=["title"])

    assert papers == []


@patch("src.services.semantic_scholar.client.httpx.AsyncClient")
async def test_search_papers_raises_on_400(mock_httpx_class, semantic_scholar_settings):
    """
    Raises SemanticScholarBadRequest on 400 — no retry.
    """

    mock_httpx_class.return_value = _make_mock_http_client(
        status_code=400,
        json_data={"error": "Bad request"},
    )

    client = SemanticScholarClient(settings=semantic_scholar_settings)

    with pytest.raises(SemanticScholarBadRequest):
        await client.search_papers(query="bad query", fields=["title"])

    # Only 1 attempt — 400 is not retried
    assert mock_httpx_class.return_value.request.call_count == 1


@patch("src.services.semantic_scholar.client.httpx.AsyncClient")
async def test_search_papers_raises_after_max_retries_on_rate_limit(mock_httpx_class, semantic_scholar_settings):
    """
    Raises SemanticScholarRateLimitError after exhausting max_retries (set to 2 in fixture).
    Total attempts = max_retries + 1 = 3.
    """

    mock_httpx_class.return_value = _make_mock_http_client(
        status_code=429,
        json_data={"error": "Rate limit exceeded"},
    )

    client = SemanticScholarClient(settings=semantic_scholar_settings)

    with pytest.raises(SemanticScholarRateLimitError):
        await client.search_papers(query="transformers", fields=["title"])

    # max_retries=2 → 3 total attempts
    assert mock_httpx_class.return_value.request.call_count == semantic_scholar_settings.max_retries + 1


@patch("src.services.semantic_scholar.client.httpx.AsyncClient")
async def test_search_papers_retries_then_succeeds(mock_httpx_class, semantic_scholar_settings):
    """
    Retries on 429, succeeds on second attempt.
    """

    rate_limit_response = MagicMock()
    rate_limit_response.status_code = 429
    rate_limit_response.json.return_value = {"error": "Rate limit"}
    rate_limit_response.text = "Rate limit"
    rate_limit_response.headers = {}

    success_response = MagicMock()
    success_response.status_code = 200
    success_response.json.return_value = {"data": [{"paperId": "abc123", "title": "Test Paper"}]}
    success_response.headers = {}

    mock_client = AsyncMock()
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)
    mock_client.request = AsyncMock(side_effect=[rate_limit_response, success_response])
    mock_httpx_class.return_value = mock_client

    client = SemanticScholarClient(settings=semantic_scholar_settings)
    papers = await client.search_papers(query="transformers", fields=["title"])

    assert len(papers) == 1
    assert mock_client.request.call_count == 2


# ── get_papers_batch ──────────────────────────────────────────────────────────
@patch("src.services.semantic_scholar.client.httpx.AsyncClient")
async def test_get_papers_batch_filters_nulls(mock_httpx_class, semantic_scholar_settings):
    """
    Null entries in batch response are silently filtered out.
    """
    
    mock_httpx_class.return_value = _make_mock_http_client(
        status_code=200,
        json_data=[
            {"paperId": "abc123", "title": "Paper One"},
            None,
            {"paperId": "def456", "title": "Paper Two"},
        ],
    )

    client = SemanticScholarClient(settings=semantic_scholar_settings)
    papers = await client.get_papers_batch(paper_ids=["abc123", "missing", "def456"], fields=["title"])

    assert len(papers) == 2
    assert papers[0].semantic_scholar_id == "abc123"
    assert papers[1].semantic_scholar_id == "def456"


# ── download_pdf ──────────────────────────────────────────────────────────────
@patch("src.services.semantic_scholar.client.httpx.AsyncClient")
async def test_download_pdf_skips_if_file_exists(mock_httpx_class, semantic_scholar_settings, tmp_path):
    """
    If PDF already exists at the cache path, returns path without any HTTP call.
    """

    # Use model_copy(update=...) to override a field on a frozen Pydantic model
    settings = semantic_scholar_settings.model_copy(update={"pdf_cache_dir": str(tmp_path)})

    # Create the pre-existing file at the exact path download_pdf would check
    existing_pdf = tmp_path / "abc123.pdf"
    existing_pdf.write_bytes(b"%PDF-1.4 fake content")

    client = SemanticScholarClient(settings=settings)
    result = await client.download_pdf(paper_id="abc123", paper_url="https://example.com/paper.pdf")

    assert result == str(existing_pdf)
    mock_httpx_class.assert_not_called()


@patch("src.services.semantic_scholar.client.httpx.AsyncClient")
async def test_download_pdf_returns_none_on_non_pdf_response(mock_httpx_class, semantic_scholar_settings, tmp_path):
    """
    Returns None when server returns 200 but Content-Type is not application/pdf.
    """
    
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.headers = {"Content-Type": "text/html; charset=utf-8"}

    mock_client = AsyncMock()
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)
    mock_client.get = AsyncMock(return_value=mock_response)
    mock_httpx_class.return_value = mock_client

    settings = semantic_scholar_settings.model_copy(update={"pdf_cache_dir": str(tmp_path)})
    client = SemanticScholarClient(settings=settings)
    result = await client.download_pdf(paper_id="xyz789", paper_url="https://example.com/paper.pdf")

    assert result is None
