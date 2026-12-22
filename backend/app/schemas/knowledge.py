
from datetime import datetime
from typing import Literal, Self

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    HttpUrl,
    model_validator,
)

KnowledgeStatus = Literal[
    "pending",
    "processing",
    "ready",
    "failed",
]

class KnowledgeCreate(BaseModel):
    """Request schema for creating a knowledge item."""

    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid",
    )

    title: str | None = Field(
        default=None,
        min_length=1,
        max_length=255,
    )

    source_type: Literal["text", "url"]

    content: str | None = Field(
        default=None,
        min_length=1,
        max_length=100_000,
    )

    source_url: HttpUrl | None = None

    @model_validator(mode="after")
    def validate_source(self) -> Self:
        if self.source_type == "text":
            if not self.content:
                raise ValueError(
                    "Content is required for text sources"
                )

            if self.source_url is not None:
                raise ValueError(
                    "Source URL is not allowed for text sources"
                )

        elif self.source_type == "url":
            if self.source_url is None:
                raise ValueError(
                    "Source URL is required for URL sources"
                )

            if self.content is not None:
                raise ValueError(
                    "Content must be extracted from the URL"
                )

        return self


class KnowledgeResponse(BaseModel):
    """Response schema for a knowledge item."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    source_type: Literal["text", "url"]
    source_url: str | None = None
    content: str
    created_at: datetime
    chunk_count: int = Field(ge=0)

    status: KnowledgeStatus = "ready"
    error_message: str | None = None


class KnowledgeListResponse(BaseModel):
    """Paginated knowledge item response."""

    items: list[KnowledgeResponse]
    total: int = Field(ge=0)
    limit: int = Field(gt=0)
    offset: int = Field(ge=0)
    ready_count: int = Field(ge=0)
    active_count: int = Field(ge=0)


class KnowledgeDeleteResponse(BaseModel):
    """Response returned after deleting a knowledge item."""

    id: int
    message: str
