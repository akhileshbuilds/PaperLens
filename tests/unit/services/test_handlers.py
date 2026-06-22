"""
Unit tests for OpenSearchIndexHandler.
Tests cover document construction, correct field mapping (s2_paper_id → paper_id),
all content fields present, and None optional fields included (not filtered out).
"""

# Import standard library
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

# Import internal modules
from src.events.handlers import OpenSearchIndexHandler
from src.events.types import PaperIngested
from src.services.opensearch.client import OpenSearchClient


# ── Fixtures ──────────────────────────────────────────────────────────────────
@pytest.fixture
def mock_opensearch_client() -> AsyncMock:
    return AsyncMock(spec=OpenSearchClient)


@pytest.fixture
def handler(mock_opensearch_client) -> OpenSearchIndexHandler:
    return OpenSearchIndexHandler(opensearch_client=mock_opensearch_client)


@pytest.fixture
def full_paper_event() -> PaperIngested:
    return PaperIngested(
        paper_id=uuid4(),
        s2_paper_id="s2abc123",
        has_pdf=True,
        title="Attention Is All You Need",
        abstract="We propose the Transformer architecture...",
        tldr="Proposes self-attention for sequence transduction.",
        year=2017,
        citation_count=50000,
        reference_count=40,
        venue="NeurIPS",
        fields_of_study=["Computer Science"],
        publication_date="2017-12-06",
    )


# ── Tests ─────────────────────────────────────────────────────────────────────
async def test_handle_paper_ingested_calls_index_paper(handler, mock_opensearch_client, full_paper_event):
    await handler.handle_paper_ingested(full_paper_event)
    mock_opensearch_client.index_paper.assert_called_once()


async def test_document_uses_s2_paper_id_as_paper_id(handler, mock_opensearch_client, full_paper_event):
    await handler.handle_paper_ingested(full_paper_event)
    doc = mock_opensearch_client.index_paper.call_args[0][0]
    assert doc["paper_id"] == full_paper_event.s2_paper_id
    assert doc["paper_id"] != str(full_paper_event.paper_id)  # not the Postgres UUID


async def test_document_contains_all_content_fields(handler, mock_opensearch_client, full_paper_event):
    await handler.handle_paper_ingested(full_paper_event)
    doc = mock_opensearch_client.index_paper.call_args[0][0]
    assert doc["title"] == full_paper_event.title
    assert doc["abstract"] == full_paper_event.abstract
    assert doc["tldr"] == full_paper_event.tldr
    assert doc["year"] == full_paper_event.year
    assert doc["citation_count"] == full_paper_event.citation_count
    assert doc["reference_count"] == full_paper_event.reference_count
    assert doc["venue"] == full_paper_event.venue
    assert doc["fields_of_study"] == full_paper_event.fields_of_study
    assert doc["publication_date"] == full_paper_event.publication_date


async def test_document_includes_none_optional_fields(handler, mock_opensearch_client):
    """None optional fields are kept in the doc — not filtered out."""
    event = PaperIngested(
        paper_id=uuid4(),
        s2_paper_id="minimal123",
        has_pdf=False,
        title="Minimal Paper",
    )
    await handler.handle_paper_ingested(event)
    doc = mock_opensearch_client.index_paper.call_args[0][0]

    # All optional content fields are present (with None values)
    assert "abstract" in doc
    assert doc["abstract"] is None
    assert "year" in doc
    assert doc["year"] is None
    assert "venue" in doc
    assert doc["venue"] is None
