"""
File for search API schema. It defines the shapes of data that flow in and out of search endpoint. It owns both the ends of the router - input validation and output serialization.
"""

# Import external libraries
from typing import Optional

from pydantic import BaseModel, Field


class SearchFilters(BaseModel):
    """
    Filters for search API request.
    """

    year_from: Optional[int] = Field(
        default=None,
        description="Papers published on or after this year.",
        examples=[2015, 2020],
    )

    year_to: Optional[int] = Field(
        default=None,
        description="Papers published on or before this year.",
        examples=[2020, 2023],
    )

    min_citations: Optional[int] = Field(
        default=None,
        description="Restricts results to only include papers with the minimum number of citations.",
        ge=0,
        examples=[10, 50],
    )

    fields_of_study: Optional[list[str]] = Field(
        default=None,
        description="Filters results by fields of study.",
        examples=["Computer Science", "Physics"],
    )

    publication_types: Optional[list[str]] = Field(
        default=None,
        description="Filter by publication types",
        examples=[["Conference Paper", "Journal Article"]],
    )

    publication_date_or_year: Optional[str] = Field(
        default=None,
        description="Filter by publication date or year. Format: 'startDate:endDate'",
        examples=["2020:", ":2023", "2020:2023"],
    )

    venue: Optional[str] = Field(
        default=None,
        description="Filter by publication venue (conference, journal name)",
        examples=["NeurIPS", "ICML", "Nature"],
    )

    open_access_only: Optional[bool] = Field(
        default=None,
        description="Filter to only papers with open-access PDFs available",
    )


class HybridSearchRequest(BaseModel):
    """
    Request model for Hybrid Search API endpoint, which includes both the search query and optional filters.
    """

    query: str = Field(
        ...,
        description="The search query string.",
        min_length=1,
        max_length=500,
        examples=["What are the latest advancements in natural language processing?"],
    )

    size: Optional[int] = Field(
        default=10,
        description="Number of search results to return.",
        ge=1,
        le=50,
        examples=[10, 20],
    )

    from_: Optional[int] = Field(
        default=0,
        description="Starting index for pagination of search results.",
        ge=0,
        examples=[0, 10],
    )

    filters: Optional[SearchFilters] = Field(
        default=None,
        description="Optional filters to apply to the search query.",
    )


class SearchHit(BaseModel):
    """
    Response model for individual search hit in the search results.
    """

    paper_id: str = Field(
        ...,
        description="Unique identifier for the search hit",
        examples=["paper_12345"],
    )

    title: str = Field(
        ...,
        description="Title of the paper",
        examples=["A Novel Approach to Natural Language Processing"],
    )

    abstract: Optional[str] = Field(
        default=None,
        description="Abstract of the paper",
        examples=["This paper presents a novel approach to..."],
    )

    authors: Optional[list[str]] = Field(
        default=None,
        description="List of authors",
        examples=[["Alice Smith", "Bob Johnson"]],
    )

    fields_of_study: Optional[list[str]] = Field(
        default=None,
        description="List of fields of study",
        examples=[["Computer Science", "Physics"]],
    )

    publication_date: Optional[str] = Field(
        default=None,
        description="Publication date of the paper",
        examples=["2021-05-15"],
    )

    year: Optional[int] = Field(
        default=None,
        description="Publication year of the paper",
        examples=[2021],
    )

    url: Optional[str] = Field(
        default=None,
        description="URL of the paper",
        examples=["https://arxiv.org/abs/1234.5678"],
    )

    citation_count: Optional[int] = Field(
        default=None,
        description="Number of citations for the paper",
        examples=[10, 50],
    )

    venue: Optional[str] = Field(
        default=None,
        description="Venue where the paper was published",
        examples=["Proceedings of ACL 2021"],
    )

    tldr: Optional[str] = Field(
        default=None,
        description="TLDR summary of the paper",
        examples=["This paper introduces a new method for..."],
    )

    score: Optional[float] = Field(
        default=None,
        description="Relevance score of the search hit",
        examples=[0.85],
    )

    highlights: Optional[dict[str, list[str]]] = Field(
        default=None,
        description="List of highlighted snippets from the paper that match the search query",
        examples=[
            {
                "title": ["<em>Attention</em> Is All You Need"],
                "abstract": ["The dominant <em>sequence</em>..."],
            }
        ],
    )


class SearchResponse(BaseModel):
    """
    Response model for search API endpoint.
    """

    hits: list[SearchHit]
    total: int = Field(
        ...,
        description="Total number of search hits matching the query",
        examples=[100],
    )
    took_ms: int = Field(
        ...,
        description="Time taken to execute the search query in milliseconds",
        examples=[123],
    )
    query: str = Field(
        ...,
        description="The search query string.",
        examples=["What are the latest advancements in natural language processing?"],
    )
