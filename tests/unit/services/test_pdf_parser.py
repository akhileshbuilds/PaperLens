"""
Unit tests for DoclingParser and PDFParserService.
Docling ML models are blocked via sys.modules stubs in tests/unit/conftest.py.
All tests use real filesystem paths (tmp_path) for validation logic.
"""

# Standard library
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

# Internal modules
from src.exceptions import PDFParsingException, PDFValidationError
from src.schemas.pdf_parser.models import PaperSection, ParserType, PdfContent
from src.services.pdf_parser.docling import DoclingParser
from src.services.pdf_parser.parser import PDFParserService


# ── Fixtures ──────────────────────────────────────────────────────────────────
@pytest.fixture
def docling_parser() -> DoclingParser:
    """
    DoclingParser instance — DocumentConverter is a MagicMock because the docling
    module was stubbed in sys.modules before import. No ML models are loaded.
    """

    return DoclingParser(max_pages=50, max_file_size_mb=10)


@pytest.fixture
def pdf_parser_service(docling_parser) -> PDFParserService:
    """
    PDFParserService whose inner DoclingParser is controllable in tests.
    """

    service = PDFParserService(max_pages=50, max_file_size_mb=10)
    service.docling_parser = docling_parser
    return service


@pytest.fixture
def sample_pdf_content() -> PdfContent:
    """
    A valid PdfContent instance for use as a mock return value.
    """

    return PdfContent(
        paper_sections=[
            PaperSection(section_title="Introduction", section_content="This paper presents..."),
        ],
        paper_figures=[],
        paper_tables=[],
        raw_text="This paper presents...",
        references=[],
        parser_used=ParserType.DOCLING,
        page_count=5,
        file_size_bytes=102400,
        parse_duration_seconds=1.2,
    )


# ── PDFParserService ──────────────────────────────────────────────────────────
async def test_parse_pdf_raises_if_file_not_found(pdf_parser_service, tmp_path):
    """
    Raises PDFValidationError when the file does not exist.
    """

    missing_path = tmp_path / "nonexistent.pdf"

    with pytest.raises(PDFValidationError, match="not found"):
        await pdf_parser_service.parse_pdf(pdf_path=missing_path)


async def test_parse_pdf_success(pdf_parser_service, tmp_path, sample_pdf_content):
    """
    Returns PdfContent when DoclingParser succeeds.
    """
    
    pdf_path = tmp_path / "paper.pdf"
    pdf_path.write_bytes(b"%PDF-1.4 fake")

    pdf_parser_service.docling_parser.parse_pdf = MagicMock(return_value=sample_pdf_content)

    result = await pdf_parser_service.parse_pdf(pdf_path=pdf_path)

    assert result is sample_pdf_content
    pdf_parser_service.docling_parser.parse_pdf.assert_called_once_with(pdf_path)


async def test_parse_pdf_returns_none_when_docling_returns_none(pdf_parser_service, tmp_path):
    """
    Returns None (graceful skip) when DoclingParser returns None — e.g. file too large.
    """
    
    pdf_path = tmp_path / "huge.pdf"
    pdf_path.write_bytes(b"%PDF-1.4 fake")

    pdf_parser_service.docling_parser.parse_pdf = MagicMock(return_value=None)

    result = await pdf_parser_service.parse_pdf(pdf_path=pdf_path)

    assert result is None


async def test_parse_pdf_uses_to_thread(pdf_parser_service, tmp_path, sample_pdf_content):
    """Docling parse runs in a thread pool (asyncio.to_thread), not on the event loop."""
    pdf_path = tmp_path / "paper.pdf"
    pdf_path.write_bytes(b"%PDF-1.4 fake")

    pdf_parser_service.docling_parser.parse_pdf = MagicMock(return_value=sample_pdf_content)

    with patch(
        "src.services.pdf_parser.parser.asyncio.to_thread", new=AsyncMock(return_value=sample_pdf_content)
    ) as mock_to_thread:
        await pdf_parser_service.parse_pdf(pdf_path=pdf_path)
        mock_to_thread.assert_called_once_with(
            pdf_parser_service.docling_parser.parse_pdf,
            pdf_path,
        )


# ── DoclingParser._validate_pdf ───────────────────────────────────────────────
def test_validate_pdf_raises_on_empty_file(docling_parser, tmp_path):
    """Empty file raises PDFValidationError."""
    empty_pdf = tmp_path / "empty.pdf"
    empty_pdf.write_bytes(b"")

    with pytest.raises(PDFValidationError, match="empty"):
        docling_parser._validate_pdf(empty_pdf)


def test_validate_pdf_raises_on_missing_header(docling_parser, tmp_path):
    """File without %PDF- header raises PDFValidationError."""
    bad_pdf = tmp_path / "notapdf.pdf"
    bad_pdf.write_bytes(b"This is not a PDF file at all")

    with pytest.raises(PDFValidationError, match="header"):
        docling_parser._validate_pdf(bad_pdf)


def test_validate_pdf_raises_on_oversized_file(tmp_path):
    """File exceeding max_file_size_mb raises PDFValidationError."""
    parser = DoclingParser(max_pages=50, max_file_size_mb=1)  # 1 MB limit

    big_pdf = tmp_path / "big.pdf"
    # Write %PDF- header + 2MB of padding
    big_pdf.write_bytes(b"%PDF-1.4 " + b"x" * (2 * 1024 * 1024))

    with pytest.raises(PDFValidationError, match="exceeds limit"):
        parser._validate_pdf(big_pdf)
