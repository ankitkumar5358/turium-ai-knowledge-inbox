
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.config import settings
from app.schemas.search import SearchResult


class QueryRequest(BaseModel):
    """Request schema for RAG answer generation."""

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
        le=5,
    )

    min_score: float = Field(
        default=0.35,
        ge=0.0,
        le=1.0,
    )


class SourceCitation(SearchResult):
    """A retrieved chunk cited in the generated answer."""

    citation_id: str


class QueryResponse(BaseModel):
    """Response schema for RAG answer generation."""

    query: str
    answer: str
    sources: list[SourceCitation]

    status: Literal[
        "answered",
        "insufficient_context",
    ]

    model: str
