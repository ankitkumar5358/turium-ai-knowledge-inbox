
import logging
import sqlite3

from fastapi import APIRouter, HTTPException, status

from app.schemas.query import (
    QueryRequest,
    QueryResponse,
)
from app.services.ollama_service import OllamaServiceError
from app.services.rag_service import (
    RAGServiceError,
    rag_service,
)


logger = logging.getLogger(__name__)


router = APIRouter(
    prefix="/api/v1/query",
    tags=["RAG"],
)


@router.post(
    "",
    response_model=QueryResponse,
)
def query_knowledge(
    payload: QueryRequest,
) -> QueryResponse:
    """Generate an answer using retrieved knowledge and citations."""

    try:
        return rag_service.query(payload)

    except OllamaServiceError as exc:
        logger.exception("RAG model request failed")

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI generation service is unavailable",
        ) from exc

    except RAGServiceError as exc:
        logger.exception("RAG response validation failed")

        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Unable to generate a valid cited answer",
        ) from exc

    except (sqlite3.Error, ValueError) as exc:
        logger.exception("RAG processing failed")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to process the knowledge query",
        ) from exc
