"""
File for Base Event handlers.

Each handler is a class that defines the logic for handling a specific event type. Handlers are registered with the EventBus and are called when an event of the corresponding type is published.
"""

# Import internal modules
from src.events.types import PaperIngested
from src.services.opensearch.client import OpenSearchClient


class OpenSearchIndexHandler:
    """
    Event handler for indexing events into OpenSearch.
    """

    def __init__(self, opensearch_client: OpenSearchClient) -> None:
        """
        Initialize the OpenSearchIndexHandler.

        :param opensearch_client: The OpenSearch client instance.
        """

        self._opensearch_client = opensearch_client

    async def handle_paper_ingested(self, event: PaperIngested) -> None:
        """
        Handle the PaperIngested event.

        :param event: The PaperIngested event instance.
        """

        # Build document dict from event fields
        doc = {
            "paper_id": event.s2_paper_id,
            "title": event.title,
            "abstract": event.abstract,
            "tldr": event.tldr,
            "year": event.year,
            "citation_count": event.citation_count,
            "reference_count": event.reference_count,
            "venue": event.venue,
            "fields_of_study": event.fields_of_study,
            "publication_date": event.publication_date,
        }

        # Index the document into OpenSearch
        await self._opensearch_client.index_paper(doc)
