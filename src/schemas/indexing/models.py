""" """

# Import external libraries
from pydantic import BaseModel, Field


class ChunkMetadata(BaseModel):
    """
    Schema for chunk metadata used in indexing and retrieval processes.
    """

    chunk_index: int = Field(
        ...,
        description="The index of the chunk within the original document.",
    )

    section_name: str | None = Field(
        default=None,
        description="The name of the section from which the chunk was extracted.",
    )

    word_count: int = Field(
        ...,
        description="The number of words in the chunk.",
    )

    overlap_words: int = Field(
        ...,
        description="The number of overlapping words with the previous chunk.",
    )


class TextChunk(BaseModel):
    """
    Schema for a text chunk used in indexing and retrieval processes.
    """

    chunk_id: str = Field(
        ...,
        description="The unique identifier for the text chunk, typically formatted as '{paper_id}_chunk_{index}'.",
    )

    paper_id: str = Field(
        ...,
        description="The identifier of the paper from which the chunk was extracted.",
    )

    text: str = Field(
        ...,
        description="The actual text content of the chunk.",
    )

    title: str = Field(
        ...,
        description="The title of the paper from which the chunk was extracted.",
    )

    year: int | None = Field(
        default=None,
        description="The publication year of the paper from which the chunk was extracted.",
    )

    citation_count: int | None = Field(
        default=None,
        description="The number of citations for the paper from which the chunk was extracted.",
    )

    fields_of_study: list[str] | None = Field(
        default=None,
        description="The fields of study associated with the paper from which the chunk was extracted.",
    )

    metadata: ChunkMetadata = Field(
        ...,
        description="Metadata associated with the text chunk, including chunk index, section name, word count, and overlap words.",
    )
