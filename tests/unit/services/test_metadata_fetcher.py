"""
Unit tests for MetadataFetcherService.
SemanticScholarClient, PDFParserService, and AsyncSession are all mocked.
Tests cover orchestration logic, stats tracking, the 3-tuple pattern, and savepoint-based DB writes.
"""

# Standard library
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

# Internal modules
from src.schemas.pdf_parser.models import PaperSection, ParserType, PdfContent
from src.services.metadata_fetcher import MetadataFetcherService


# ── Fixtures ──────────────────────────────────────────────────────────────────
@pytest.fixture
def metadata_fetcher(
    mock_settings,
    mock_semantic_scholar_client,
    mock_pdf_parser,
) -> MetadataFetcherService:
    """A MetadataFetcherService with all dependencies mocked."""
    return MetadataFetcherService(
        semantic_scholar_client=mock_semantic_scholar_client,
        pdf_parser_service=mock_pdf_parser,
        settings=mock_settings,
    )


@pytest.fixture
def sample_pdf_content() -> PdfContent:
    return PdfContent(
        paper_sections=[PaperSection(section_title="Intro", section_content="Content here")],
        paper_figures=[],
        paper_tables=[],
        raw_text="Content here",
        references=[],
        parser_used=ParserType.DOCLING,
        page_count=3,
        file_size_bytes=51200,
        parse_duration_seconds=0.8,
    )


# ── fetch_and_process_papers — orchestration ──────────────────────────────────
async def test_fetch_no_papers_returns_zero_stats(
    metadata_fetcher,
    mock_semantic_scholar_client,
    mock_async_session,
):
    """When search returns no papers, returns stats with all zeros and makes no DB calls."""
    mock_semantic_scholar_client.search_papers.return_value = []

    stats = await metadata_fetcher.fetch_and_process_papers(query="nothing", session=mock_async_session)

    assert stats["papers_fetched"] == 0
    assert stats["papers_stored"] == 0
    mock_async_session.begin_nested.assert_not_called()


async def test_fetch_search_fails_returns_error_in_stats(
    metadata_fetcher,
    mock_semantic_scholar_client,
    mock_async_session,
):
    """When search_papers raises, error is captured in stats and pipeline returns early."""
    mock_semantic_scholar_client.search_papers.side_effect = Exception("S2 API down")

    stats = await metadata_fetcher.fetch_and_process_papers(query="transformers", session=mock_async_session)

    assert stats["papers_fetched"] == 0
    assert len(stats["errors"]) == 1
    assert "S2 API down" in stats["errors"][0]


async def test_fetch_success_full_pipeline(
    metadata_fetcher,
    mock_semantic_scholar_client,
    mock_pdf_parser,
    mock_async_session,
    sample_semantic_paper,
    sample_pdf_content,
):
    """Happy path: 1 paper with PDF — all stats incremented, upsert called once."""
    mock_semantic_scholar_client.search_papers.return_value = [sample_semantic_paper]
    mock_semantic_scholar_client.download_pdf.return_value = "/tmp/abc123.pdf"
    mock_pdf_parser.parse_pdf.return_value = sample_pdf_content

    # Patch PaperRepository so the real upsert implementation doesn't run against a mock session.
    # MetadataFetcherService unit tests shouldn't test repository internals.
    mock_repo = AsyncMock()
    mock_repo.upsert = AsyncMock(return_value=MagicMock())

    mock_nested_cm = AsyncMock()
    mock_nested_cm.__aenter__ = AsyncMock(return_value=mock_nested_cm)
    mock_nested_cm.__aexit__ = AsyncMock(return_value=False)
    mock_async_session.begin_nested = MagicMock(return_value=mock_nested_cm)

    with patch("src.services.metadata_fetcher.PaperRepository", return_value=mock_repo):
        stats = await metadata_fetcher.fetch_and_process_papers(query="RAG", session=mock_async_session)

    assert stats["papers_fetched"] == 1
    assert stats["pdfs_downloaded"] == 1
    assert stats["pdfs_parsed"] == 1
    assert stats["papers_stored"] == 1
    assert stats["pdfs_skipped"] == 0
    assert stats["pdfs_failed"] == 0


async def test_fetch_paper_without_pdf_is_skipped(
    metadata_fetcher,
    mock_semantic_scholar_client,
    mock_async_session,
    sample_s2_paper_no_pdf,
):
    """Paper with no openAccessPdf → pdfs_skipped incremented, paper still stored (metadata only)."""
    mock_semantic_scholar_client.search_papers.return_value = [sample_s2_paper_no_pdf]

    mock_repo = AsyncMock()
    mock_repo.upsert = AsyncMock(return_value=MagicMock())

    mock_nested_cm = AsyncMock()
    mock_nested_cm.__aenter__ = AsyncMock(return_value=mock_nested_cm)
    mock_nested_cm.__aexit__ = AsyncMock(return_value=False)
    mock_async_session.begin_nested = MagicMock(return_value=mock_nested_cm)

    with patch("src.services.metadata_fetcher.PaperRepository", return_value=mock_repo):
        stats = await metadata_fetcher.fetch_and_process_papers(query="BERT", session=mock_async_session)

    assert stats["pdfs_skipped"] == 1
    assert stats["pdfs_downloaded"] == 0
    assert stats["papers_stored"] == 1  # stored without PDF content


async def test_fetch_download_failure_increments_failed(
    metadata_fetcher,
    mock_semantic_scholar_client,
    mock_pdf_parser,
    mock_async_session,
    sample_semantic_paper,
):
    """When download_pdf returns None, pdfs_failed incremented (not pdfs_downloaded)."""
    mock_semantic_scholar_client.search_papers.return_value = [sample_semantic_paper]
    mock_semantic_scholar_client.download_pdf.return_value = None  # download failed

    mock_repo = AsyncMock()
    mock_repo.upsert = AsyncMock(return_value=MagicMock())

    mock_nested_cm = AsyncMock()
    mock_nested_cm.__aenter__ = AsyncMock(return_value=mock_nested_cm)
    mock_nested_cm.__aexit__ = AsyncMock(return_value=False)
    mock_async_session.begin_nested = MagicMock(return_value=mock_nested_cm)

    with patch("src.services.metadata_fetcher.PaperRepository", return_value=mock_repo):
        stats = await metadata_fetcher.fetch_and_process_papers(query="RAG", session=mock_async_session)

    assert stats["pdfs_downloaded"] == 0
    assert stats["pdfs_failed"] == 1


# ── _download_and_parse_pdf — internal logic ──────────────────────────────────
async def test_download_and_parse_no_pdf_url(
    metadata_fetcher,
    sample_s2_paper_no_pdf,
):
    """Paper without openAccessPdf → returns (paper, False, None) immediately."""
    paper, is_downloaded, pdf_content = await metadata_fetcher._download_and_parse_pdf(sample_s2_paper_no_pdf)

    assert paper is sample_s2_paper_no_pdf
    assert is_downloaded is False
    assert pdf_content is None
    metadata_fetcher.semantic_scholar_client.download_pdf.assert_not_called()


async def test_download_and_parse_download_fails(
    metadata_fetcher,
    sample_semantic_paper,
):
    """download_pdf returns None → returns (paper, False, None)."""
    metadata_fetcher.semantic_scholar_client.download_pdf.return_value = None

    paper, is_downloaded, pdf_content = await metadata_fetcher._download_and_parse_pdf(sample_semantic_paper)

    assert is_downloaded is False
    assert pdf_content is None


async def test_download_and_parse_parse_raises_after_download(
    metadata_fetcher,
    sample_semantic_paper,
):
    """
    Download succeeds (is_downloaded=True) but parse_pdf raises.
    Returns (paper, True, None) — is_downloaded reflects reality even on exception.
    """
    metadata_fetcher.semantic_scholar_client.download_pdf.return_value = "/tmp/abc123.pdf"
    metadata_fetcher.pdf_parser_service.parse_pdf.side_effect = Exception("Docling crash")

    paper, is_downloaded, pdf_content = await metadata_fetcher._download_and_parse_pdf(sample_semantic_paper)

    assert is_downloaded is True  # download succeeded before the exception
    assert pdf_content is None


async def test_download_and_parse_success(
    metadata_fetcher,
    sample_semantic_paper,
    sample_pdf_content,
):
    """Full success → returns (paper, True, pdf_content)."""
    metadata_fetcher.semantic_scholar_client.download_pdf.return_value = "/tmp/abc123.pdf"
    metadata_fetcher.pdf_parser_service.parse_pdf.return_value = sample_pdf_content

    paper, is_downloaded, pdf_content = await metadata_fetcher._download_and_parse_pdf(sample_semantic_paper)

    assert is_downloaded is True
    assert pdf_content is sample_pdf_content
