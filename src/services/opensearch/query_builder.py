"""
File for OpenSearch query builder. It defines the logic to convert search API request parameters into OpenSearch query DSL format.
"""

# Import internal modules
from src.schemas.api.search import SearchFilters


class OpenSearchQueryBuilder:
    """
    Builder class to convert search API request params into OpenSearch query DSL format.
    """

    SEARCH_FIELDS = ["title^3", "abstract^2", "tldr^1.5"]
    HIGHLIGHT_FIELDS = ["title", "abstract", "tldr"]

    @staticmethod
    def build_bm25_query(
        query: str,
        filters: SearchFilters | None = None,
        size: int = 10,
        from_: int = 0,
    ) -> dict:
        """
        Build OpenSearch query DSL for BM25 keyword search.

        :param query: The search query string.
        :param filters: Optional filters to apply to the search query.
        :param size: Number of search results to return.
        :param from_: Starting index for pagination of search results.
        :return: OpenSearch query DSL as a dictionary.
        """

        # Build the multi-match clause
        multi_match_clause = {
            "multi_match": {
                "query": query,
                "fields": OpenSearchQueryBuilder.SEARCH_FIELDS,
                "type": "best_fields",
                "fuzziness": "AUTO",
            }
        }

        # Build filter_clauses list
        filter_clauses = []
        if filters:
            if filters.fields_of_study:
                filter_clauses.append({
                    "terms": {
                        "fields_of_study": filters.fields_of_study,
                    }
                })

            if filters.min_citations is not None:
                filter_clauses.append({
                    "range": {
                        "citation_count": {
                            "gte": filters.min_citations,
                        }
                    }
                })

            if filters.year_from or filters.year_to:
                year_range = {}
                if filters.year_from:
                    year_range["gte"] = filters.year_from

                if filters.year_to:
                    year_range["lte"] = filters.year_to

                filter_clauses.append({
                    "range": {
                        "year": year_range,
                    }
                })

            if filters.publication_date_or_year:
                date_range = OpenSearchQueryBuilder._parse_date_range(filters.publication_date_or_year)
                if date_range:
                    filter_clauses.append({
                        "range": {
                            "publication_date": date_range,
                        }
                    })

            if filters.publication_types:
                filter_clauses.append({
                    "terms": {
                        "publication_type": filters.publication_types,
                    }
                })

            if filters.venue:
                filter_clauses.append({
                    "term": {
                        "venue": filters.venue,
                    }
                })

            if filters.open_access_only:
                filter_clauses.append({
                    "term": {
                        "is_open_access": True,
                    }
                })

        # Assmeble bool query
        bool_query: dict = {
            "must": [multi_match_clause],
        }
        if filter_clauses:
            bool_query["filter"] = filter_clauses

        # Add highlight block
        highlight_block = {
            "pre_tags": ["<em>"],
            "post_tags": ["</em>"],
            "fields": {field: {} for field in OpenSearchQueryBuilder.HIGHLIGHT_FIELDS},
        }

        # Assemble and return the final query DSL
        final_query = {
            "query": {
                "bool": bool_query,
            },
            "highlight": highlight_block,
            "size": size,
            "from": from_,
        }

        return final_query

    @staticmethod
    def _parse_date_range(
        value: str,
    ) -> dict:
        """
        Helper method to parse publication_date_or_year filter value into OpenSearch range query format.

        :param value: The publication date or year filter value in the format 'startDate:endDate'.
        :return: A dictionary representing the OpenSearch range query for the date field.
        """

        parts = value.split(":")
        range_clause = {}

        if parts[0]:
            range_clause["gte"] = parts[0]

        if len(parts) > 1 and parts[1]:
            range_clause["lte"] = parts[1]

        return range_clause
