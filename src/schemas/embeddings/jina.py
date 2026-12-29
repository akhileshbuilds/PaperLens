"""
File for Jina AI Embeddings schema.
"""

# Import external libraries
from typing import Any

from pydantic import BaseModel, Field


class EmbeddingRequest(BaseModel):
    """
    Embedding Request schema for Jina AI Embeddings API (v4).
    """

    input: list[str] = Field(
        ...,
        description="List of texts to be embedded",
    )

    model: str = Field(
        default="jina-embeddings-v4",
        description="The embedding model to use for generating embeddings.",
    )

    embedding_type: str = Field(
        default="float",
        description="Output encoding format: float, base64, binary, or ubinary. Use 'float' for knn_vector.",
    )

    dimensions: int = Field(
        default=1024,
        description="Number of dimensions for the output embedding. Range: 1-2048.",
    )

    task: str | None = Field(
        default=None,
        description=(
            "Task optimization. Pass explicitly - do not rely on default. Use 'retrieval.passage' when indexing chunks; 'retrieval.query' when embedding user queries."
        ),
    )

    truncate: bool = Field(
        default=True,
        description="If true, truncates input exceeding the model's max token limit instead of returning an error.",
    )


class EmbeddingResponse(BaseModel):
    """
    Embedding Response schema for Jina AI Embeddings API.
    """

    data: list[dict[str, Any]] = Field(
        ...,
        description="List of embedding data dictionaries, each containing the original text and its corresponding embedding vector.",
    )

    model: str = Field(
        ...,
        description="The embedding model used for generating embeddings.",
    )

    usage: dict[str, int] = Field(
        ...,
        description="Information about the usage of the embedding API, including the total number of tokens used.",
    )
