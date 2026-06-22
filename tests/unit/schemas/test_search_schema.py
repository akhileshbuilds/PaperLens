"""
Unit tests for HybridSearchRequest, SearchFilters, and SearchResponse schemas.
Tests cover field validation, constraint enforcement (min_length, max_length, ge, le),
and nested model behaviour. No I/O — pure Pydantic validation.
"""

# Import standard library
import pytest
from pydantic import ValidationError

# Import internal modules
from src.schemas.api.search import HybridSearchRequest, SearchFilters, SearchHit, SearchResponse


# ── HybridSearchRequest ────────────────────────────────────────────────────────
def test_valid_minimal_request():
    req = HybridSearchRequest(query="transformers")
    assert req.query == "transformers"
    assert req.size == 10  # default
    assert req.from_ == 0  # default
    assert req.filters is None


def test_empty_query_rejected():
    with pytest.raises(ValidationError):
        HybridSearchRequest(query="")


def test_query_too_long_rejected():
    with pytest.raises(ValidationError):
        HybridSearchRequest(query="x" * 501)


def test_query_at_max_length_accepted():
    req = HybridSearchRequest(query="x" * 500)
    assert len(req.query) == 500


def test_size_zero_rejected():
    with pytest.raises(ValidationError):
        HybridSearchRequest(query="test", size=0)


def test_size_over_max_rejected():
    with pytest.raises(ValidationError):
        HybridSearchRequest(query="test", size=51)


def test_size_boundary_values_accepted():
    req_min = HybridSearchRequest(query="test", size=1)
    req_max = HybridSearchRequest(query="test", size=50)
    assert req_min.size == 1
    assert req_max.size == 50


def test_from_negative_rejected():
    with pytest.raises(ValidationError):
        HybridSearchRequest(query="test", from_=-1)


def test_valid_request_with_nested_filters():
    req = HybridSearchRequest(
        query="attention",
        size=20,
        from_=10,
        filters=SearchFilters(
            year_from=2018,
            year_to=2023,
            min_citations=100,
            fields_of_study=["Computer Science"],
            open_access_only=True,
        ),
    )
    assert req.filters.year_from == 2018
    assert req.filters.min_citations == 100
    assert req.filters.open_access_only is True


# ── SearchFilters ──────────────────────────────────────────────────────────────
def test_empty_filters_are_valid():
    filters = SearchFilters()
    assert filters.year_from is None
    assert filters.fields_of_study is None
    assert filters.open_access_only is None


def test_min_citations_zero_accepted():
    filters = SearchFilters(min_citations=0)
    assert filters.min_citations == 0


def test_min_citations_negative_rejected():
    with pytest.raises(ValidationError):
        SearchFilters(min_citations=-1)


def test_full_filters_accepted():
    filters = SearchFilters(
        year_from=2015,
        year_to=2024,
        min_citations=10,
        fields_of_study=["Physics", "Computer Science"],
        venue="ICML",
        publication_types=["JournalArticle"],
        publication_date_or_year="2020:2023",
        open_access_only=False,
    )
    assert filters.venue == "ICML"
    assert len(filters.fields_of_study) == 2
    assert filters.publication_date_or_year == "2020:2023"


# ── SearchResponse ─────────────────────────────────────────────────────────────
def test_search_response_valid():
    resp = SearchResponse(
        hits=[],
        total=0,
        took_ms=3,
        query="test query",
    )
    assert resp.total == 0
    assert resp.took_ms == 3
    assert resp.query == "test query"


def test_search_hit_optional_fields_default_none():
    hit = SearchHit(paper_id="abc123", title="Test Paper")
    assert hit.abstract is None
    assert hit.year is None
    assert hit.highlights is None
