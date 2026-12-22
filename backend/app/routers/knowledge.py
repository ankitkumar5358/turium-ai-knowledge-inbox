
import logging
import sqlite3
from typing import Annotated

from fastapi import (
    APIRouter,
    HTTPException,
    Path,
    Query,
    status,
)

from app.repositories.knowledge_repository import (
    knowledge_repository,
)
from app.schemas.knowledge import (
    KnowledgeCreate,
    KnowledgeDeleteResponse,
    KnowledgeListResponse,
    KnowledgeResponse,
)
from app.services.ingestion_service import (
    IngestionServiceError,
    ingestion_service,
)
from app.services.ollama_service import OllamaServiceError
from app.services.url_service import URLServiceError


logger = logging.getLogger(__name__)


router = APIRouter(
    prefix="/api/v1/knowledge",
    tags=["Knowledge"],
)


@router.post(
    "",
    response_model=KnowledgeResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_knowledge(
    payload: KnowledgeCreate,
) -> KnowledgeResponse:
    """Ingest and store text or website content."""

    try:
        return ingestion_service.ingest(payload)

    except (IngestionServiceError, URLServiceError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    except OllamaServiceError as exc:
        logger.exception("AI service failed during ingestion")

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI service could not process the content",
        ) from exc

    except sqlite3.Error as exc:
        logger.exception("Database error during ingestion")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to store knowledge item",
        ) from exc


@router.get(
    "",
    response_model=KnowledgeListResponse,
)


def list_knowledge(
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> KnowledgeListResponse:
    """Retrieve paginated knowledge and processing counts."""

    items, total = knowledge_repository.list_items(
        limit=limit,
        offset=offset,
    )

    ready_count, active_count = (
        knowledge_repository.get_processing_counts()
    )

    return KnowledgeListResponse(
        items=[
            KnowledgeResponse.model_validate(item)
            for item in items
        ],
        total=total,
        limit=limit,
        offset=offset,
        ready_count=ready_count,
        active_count=active_count,
    )



@router.get(
    "/{item_id}",
    response_model=KnowledgeResponse,
)
def get_knowledge(
    item_id: Annotated[int, Path(gt=0)],
) -> KnowledgeResponse:
    """Retrieve an individual knowledge item."""

    item = knowledge_repository.get_by_id(item_id)

    if item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Knowledge item not found",
        )

    return KnowledgeResponse.model_validate(item)


@router.delete(
    "/{item_id}",
    response_model=KnowledgeDeleteResponse,
)
def delete_knowledge(
    item_id: Annotated[int, Path(gt=0)],
) -> KnowledgeDeleteResponse:
    """Delete a knowledge item and its chunks."""

    deleted = knowledge_repository.delete(item_id)

    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Knowledge item not found",
        )

    return KnowledgeDeleteResponse(
        id=item_id,
        message="Knowledge item deleted successfully",
    )
