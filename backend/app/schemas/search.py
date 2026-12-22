
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.config import settings


class SearchRequest(BaseModel):
    """Request schema for semantic search."""

    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid",
    )

    query: str = Field(
        min_length=1,
        max_length=500,
    )

    top_k: int = Field(
        default=settings.top_k,
        ge=1,
        le=20,
    )

    min_score: float | None = Field(
        default=None,
        ge=-1.0,
        le=1.0,
    )


class SearchResult(BaseModel):
    """A ranked knowledge chunk."""

    chunk_id: int
    knowledge_item_id: int
    title: str
    source_type: Literal["text", "url"]
    source_url: str | None = None
    chunk_index: int
    content: str

    score: float = Field(
        ge=-1.0,
        le=1.0,
    )


class SearchResponse(BaseModel):
    """Semantic search results."""

    query: str
    results: list[SearchResult]
    count: int = Field(ge=0)
