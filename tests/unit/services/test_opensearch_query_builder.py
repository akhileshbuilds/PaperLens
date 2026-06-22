"""
Unit tests for OpenSearchQueryBuilder.
Tests cover BM25 query DSL construction, filter clause assembly, highlight block,
pagination, and the _parse_date_range helper. No network calls — pure dict assertions.
"""

# Import internal modules
from src.schemas.api.search import SearchFilters
from src.services.opensearch.query_builder import OpenSearchQueryBuilder


# ── Helpers ───────────────────────────────────────────────────────────────────
def get_filter_clauses(result: dict) -> list:
    """
    Extract filter clauses from a built query result.
    """
    return result["query"]["bool"].get("filter", [])


def get_must_clause(result: dict) -> dict:
    """
    Extract the multi_match clause from a built query result.
    """
    return result["query"]["bool"]["must"][0]


# ── Basic structure ───────────────────────────────────────────────────────────
def test_basic_query_returns_required_keys():
    result = OpenSearchQueryBuilder.build_bm25_query(query="transformers")
    assert "query" in result
    assert "highlight" in result
    assert "size" in result
    assert "from" in result


def test_basic_query_no_filters_omits_filter_key():
    result = OpenSearchQueryBuilder.build_bm25_query(query="transformers")
    assert "filter" not in result["query"]["bool"]


def test_multi_match_clause_structure():
    result = OpenSearchQueryBuilder.build_bm25_query(query="attention mechanism")
    multi_match = get_must_clause(result)["multi_match"]
    assert multi_match["query"] == "attention mechanism"
    assert multi_match["type"] == "best_fields"
    assert multi_match["fuzziness"] == "AUTO"
    assert "title^3" in multi_match["fields"]
    assert "abstract^2" in multi_match["fields"]


def test_highlight_block_structure():
    result = OpenSearchQueryBuilder.build_bm25_query(query="bert")
    highlight = result["highlight"]
    assert highlight["pre_tags"] == ["<em>"]
    assert highlight["post_tags"] == ["</em>"]
    assert "title" in highlight["fields"]
    assert "abstract" in highlight["fields"]
    assert "tldr" in highlight["fields"]


def test_pagination_defaults():
    result = OpenSearchQueryBuilder.build_bm25_query(query="bert")
    assert result["size"] == 10
    assert result["from"] == 0


def test_pagination_custom_values():
    result = OpenSearchQueryBuilder.build_bm25_query(query="bert", size=25, from_=50)
    assert result["size"] == 25
    assert result["from"] == 50


# ── Filter clauses ────────────────────────────────────────────────────────────
def test_fields_of_study_filter():
    filters = SearchFilters(fields_of_study=["Computer Science", "Mathematics"])
    result = OpenSearchQueryBuilder.build_bm25_query(query="test", filters=filters)
    clauses = get_filter_clauses(result)
    terms_clause = next(c for c in clauses if "terms" in c and "fields_of_study" in c["terms"])
    assert terms_clause["terms"]["fields_of_study"] == ["Computer Science", "Mathematics"]


def test_min_citations_filter():
    filters = SearchFilters(min_citations=100)
    result = OpenSearchQueryBuilder.build_bm25_query(query="test", filters=filters)
    clauses = get_filter_clauses(result)
    range_clause = next(c for c in clauses if "range" in c and "citation_count" in c["range"])
    assert range_clause["range"]["citation_count"]["gte"] == 100


def test_year_from_filter_only():
    filters = SearchFilters(year_from=2020)
    result = OpenSearchQueryBuilder.build_bm25_query(query="test", filters=filters)
    clauses = get_filter_clauses(result)
    range_clause = next(c for c in clauses if "range" in c and "year" in c["range"])
    assert range_clause["range"]["year"]["gte"] == 2020
    assert "lte" not in range_clause["range"]["year"]


def test_year_range_filter():
    filters = SearchFilters(year_from=2018, year_to=2023)
    result = OpenSearchQueryBuilder.build_bm25_query(query="test", filters=filters)
    clauses = get_filter_clauses(result)
    range_clause = next(c for c in clauses if "range" in c and "year" in c["range"])
    assert range_clause["range"]["year"]["gte"] == 2018
    assert range_clause["range"]["year"]["lte"] == 2023


def test_venue_filter():
    filters = SearchFilters(venue="NeurIPS")
    result = OpenSearchQueryBuilder.build_bm25_query(query="test", filters=filters)
    clauses = get_filter_clauses(result)
    term_clause = next(c for c in clauses if "term" in c and "venue" in c["term"])
    assert term_clause["term"]["venue"] == "NeurIPS"


def test_open_access_filter():
    filters = SearchFilters(open_access_only=True)
    result = OpenSearchQueryBuilder.build_bm25_query(query="test", filters=filters)
    clauses = get_filter_clauses(result)
    term_clause = next(c for c in clauses if "term" in c and "is_open_access" in c["term"])
    assert term_clause["term"]["is_open_access"] is True


def test_publication_date_range_filter():
    filters = SearchFilters(publication_date_or_year="2020:2023")
    result = OpenSearchQueryBuilder.build_bm25_query(query="test", filters=filters)
    clauses = get_filter_clauses(result)
    range_clause = next(c for c in clauses if "range" in c and "publication_date" in c["range"])
    assert range_clause["range"]["publication_date"]["gte"] == "2020"
    assert range_clause["range"]["publication_date"]["lte"] == "2023"


def test_empty_filters_object_omits_filter_key():
    filters = SearchFilters()
    result = OpenSearchQueryBuilder.build_bm25_query(query="test", filters=filters)
    assert "filter" not in result["query"]["bool"]


def test_multiple_filters_produce_multiple_clauses():
    filters = SearchFilters(
        fields_of_study=["Computer Science"],
        min_citations=50,
        year_from=2019,
        open_access_only=True,
    )
    result = OpenSearchQueryBuilder.build_bm25_query(query="test", filters=filters)
    clauses = get_filter_clauses(result)
    assert len(clauses) == 4


# ── _parse_date_range ─────────────────────────────────────────────────────────
def test_parse_date_range_full():
    result = OpenSearchQueryBuilder._parse_date_range("2020:2023")
    assert result == {"gte": "2020", "lte": "2023"}


def test_parse_date_range_start_only():
    result = OpenSearchQueryBuilder._parse_date_range("2020:")
    assert result == {"gte": "2020"}
    assert "lte" not in result


def test_parse_date_range_end_only():
    result = OpenSearchQueryBuilder._parse_date_range(":2023")
    assert result == {"lte": "2023"}
    assert "gte" not in result
