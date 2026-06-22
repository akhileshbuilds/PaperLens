"""
File for Event types. Each event type is a subclass of BaseEvent and defines the specific fields for that event.
"""

# Import external libraries
from uuid import UUID

from pydantic import Field

# Import internal modules
from src.events.base import BaseEvent


class PaperIngested(BaseEvent):
    """
    Event type for when a paper is ingested into the system.
    """

    # Set event_type for this event subclass
    event_type: str = Field(default="paper.ingested")

    # Identity
    paper_id: UUID  # PostgreSQL row UUID
    s2_paper_id: str  # Semantic Scholar ID - becomes OS doc paper_id + _id

    # Ingestion metadata
    has_pdf: bool  # whether PDF was downloaded
    chunk_count: int = 0  # populated after parsing (0 if no PDF)

    # Full paper content (all Optional except title)
    title: str
    abstract: str | None = None
    tldr: str | None = None
    year: int | None = None
    citation_count: int | None = None
    reference_count: int | None = None
    venue: str | None = None
    fields_of_study: list[str] | None = None
    publication_date: str | None = None
