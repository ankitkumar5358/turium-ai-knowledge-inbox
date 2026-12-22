
import logging
import sqlite3

from fastapi import (
    APIRouter,
    BackgroundTasks,
    HTTPException,
    status,
)

from app.schemas.knowledge import (
    KnowledgeCreate,
    KnowledgeResponse,
)
from app.services.ingestion_service import (
    IngestionServiceError,
    ingestion_service,
)
from app.services.url_service import URLServiceError


logger = logging.getLogger(__name__)


router = APIRouter(
    prefix="/api/v1",
    tags=["Ingestion"],
)


@router.post(
    "/ingest",
    response_model=KnowledgeResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
def ingest_knowledge(
    payload: KnowledgeCreate,
    background_tasks: BackgroundTasks,
) -> KnowledgeResponse:
    """Queue knowledge for background processing."""

    try:
        item = ingestion_service.enqueue(payload)

        background_tasks.add_task(
            ingestion_service.process_pending,
            item.id,
            payload,
        )

        return item

    except (
        URLServiceError,
        IngestionServiceError,
    ) as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc

    except sqlite3.Error as exc:
        logger.exception("Unable to queue knowledge item")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to queue knowledge item",
        ) from exc
