
import logging
import time
from dataclasses import dataclass
from urllib.parse import urlparse

from app.repositories.knowledge_repository import (
    knowledge_repository,
)
from app.schemas.knowledge import (
    KnowledgeCreate,
    KnowledgeResponse,
)
from app.services.embedding_service import embedding_service
from app.services.ollama_service import OllamaServiceError
from app.services.url_service import URLServiceError, url_service
from app.utils.text_chunker import chunk_text, normalize_text


logger = logging.getLogger(__name__)


class IngestionServiceError(RuntimeError):
    """Raised when knowledge ingestion cannot be completed."""


@dataclass
class PreparedKnowledge:
    title: str
    source_url: str | None
    content: str
    chunks: list[str]
    embeddings: list[bytes]


class IngestionService:
    """Coordinate synchronous and background ingestion."""

    def prepare(
        self,
        payload: KnowledgeCreate,
    ) -> PreparedKnowledge:
        """Extract content, create chunks and generate embeddings."""

        source_url = None

        if payload.source_type == "url":
            if payload.source_url is None:
                raise IngestionServiceError(
                    "Source URL is required"
                )

            extracted = url_service.extract(
                str(payload.source_url)
            )

            title = payload.title or extracted.title
            content = normalize_text(extracted.content)
            source_url = extracted.source_url

        else:
            content = normalize_text(
                payload.content or ""
            )

            title = (
                payload.title
                or self.generate_title(content)
            )

        if not content:
            raise IngestionServiceError(
                "Knowledge content cannot be empty"
            )

        chunks = chunk_text(content)

        if not chunks:
            raise IngestionServiceError(
                "Unable to generate text chunks"
            )

        vectors = embedding_service.embed_texts(chunks)

        embeddings = [
            embedding_service.serialize(vector)
            for vector in vectors
        ]

        return PreparedKnowledge(
            title=title,
            source_url=source_url,
            content=content,
            chunks=chunks,
            embeddings=embeddings,
        )

    def ingest(
        self,
        payload: KnowledgeCreate,
    ) -> KnowledgeResponse:
        """Process and store a knowledge item synchronously."""

        prepared = self.prepare(payload)

        item = knowledge_repository.create(
            title=prepared.title,
            source_type=payload.source_type,
            source_url=prepared.source_url,
            content=prepared.content,
            chunks=prepared.chunks,
            embeddings=prepared.embeddings,
        )

        logger.info(
            "Knowledge item %s stored successfully",
            item["id"],
        )

        return KnowledgeResponse.model_validate(item)

    def enqueue(
        self,
        payload: KnowledgeCreate,
    ) -> KnowledgeResponse:
        """Validate and persist a pending knowledge item."""

        source_url = None
        content = ""

        if payload.source_type == "url":
            if payload.source_url is None:
                raise IngestionServiceError(
                    "Source URL is required"
                )

            source_url = str(payload.source_url)

            url_service.validate_url(source_url)

            title = (
                payload.title
                or urlparse(source_url).hostname
                or "Untitled Website"
            )

        else:
            content = normalize_text(
                payload.content or ""
            )

            if not content:
                raise IngestionServiceError(
                    "Knowledge content cannot be empty"
                )

            title = (
                payload.title
                or self.generate_title(content)
            )

        item = knowledge_repository.create_pending(
            title=title,
            source_type=payload.source_type,
            source_url=source_url,
            content=content,
        )

        logger.info(
            "Knowledge item %s queued",
            item["id"],
        )

        return KnowledgeResponse.model_validate(item)

    def process_pending(
        self,
        item_id: int,
        payload: KnowledgeCreate,
    ) -> None:
        """Process a previously queued knowledge item."""

        started_at = time.perf_counter()

        try:
            claimed = knowledge_repository.mark_processing(
                item_id
            )

            if not claimed:
                logger.warning(
                    "Knowledge item %s is no longer pending",
                    item_id,
                )
                return

            logger.info(
                "Processing knowledge item %s",
                item_id,
            )

            prepared = self.prepare(payload)

            completed = (
                knowledge_repository.complete_processing(
                    item_id=item_id,
                    title=prepared.title,
                    source_url=prepared.source_url,
                    content=prepared.content,
                    chunks=prepared.chunks,
                    embeddings=prepared.embeddings,
                )
            )

            if completed:
                logger.info(
                    "Knowledge item %s ready with %s chunks "
                    "in %.2f seconds",
                    item_id,
                    len(prepared.chunks),
                    time.perf_counter() - started_at,
                )

        except Exception as exc:
            logger.exception(
                "Knowledge item %s processing failed",
                item_id,
            )

            if isinstance(
                exc,
                (URLServiceError, IngestionServiceError),
            ):
                error_message = str(exc)

            elif isinstance(exc, OllamaServiceError):
                error_message = (
                    "AI service failed. Verify that "
                    "Ollama is running and try again."
                )

            else:
                error_message = (
                    "Knowledge processing failed. "
                    "Please try again."
                )

            try:
                knowledge_repository.mark_failed(
                    item_id,
                    error_message,
                )

            except Exception:
                logger.exception(
                    "Unable to record failure for item %s",
                    item_id,
                )

    @staticmethod
    def generate_title(content: str) -> str:
        """Derive a short title from content."""

        if not content:
            return "Untitled Knowledge"

        first_line = content.splitlines()[0].strip()

        if len(first_line) <= 80:
            return first_line

        return first_line[:77].rstrip() + "..."


ingestion_service = IngestionService()
