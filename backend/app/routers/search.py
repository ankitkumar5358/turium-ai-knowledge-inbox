
import logging
import sqlite3

from fastapi import APIRouter, HTTPException, status

from app.schemas.search import (
    SearchRequest,
    SearchResponse,
)
from app.services.ollama_service import OllamaServiceError
from app.services.retrieval_service import retrieval_service


logger = logging.getLogger(__name__)


router = APIRouter(
    prefix="/api/v1/search",
    tags=["Search"],
)


@router.post(
    "",
    response_model=SearchResponse,
)
def semantic_search(
    payload: SearchRequest,
) -> SearchResponse:
    """Search stored knowledge using semantic similarity."""

    try:
        return retrieval_service.search(payload)

    except OllamaServiceError as exc:
        logger.exception("Search embedding generation failed")

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI embedding service is unavailable",
        ) from exc

    except (sqlite3.Error, ValueError) as exc:
        logger.exception("Semantic retrieval failed")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to search stored knowledge",
        ) from exc
