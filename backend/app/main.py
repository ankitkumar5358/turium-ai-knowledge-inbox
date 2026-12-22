
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.database import check_db_connection, init_db
from app.routers.knowledge import router as knowledge_router
from app.routers.search import router as search_router
from app.routers.query import router as query_router
from app.services.ollama_service import (OllamaServiceError,ollama_service)
from app.routers.ingest import router as ingest_router

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application startup and shutdown."""
    logger.info("Starting %s", settings.app_name)

    init_db()

    logger.info("Database initialized successfully")

    yield

    logger.info("Application shutdown completed")


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "A local AI-powered knowledge inbox for storing, "
        "retrieving, and querying information using RAG."
    ),
    lifespan=lifespan,
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(knowledge_router)
app.include_router(search_router)
app.include_router(query_router)
app.include_router(ingest_router)

@app.get("/", tags=["General"])
def root():
    """Return basic application information."""
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "environment": settings.app_env,
        "docs": "/docs",
    }


@app.get("/api/v1/health", tags=["Health"])
def health_check():
    """Return application and database health status."""
    database_connected = check_db_connection()

    return JSONResponse(
        status_code=(
            status.HTTP_200_OK
            if database_connected
            else status.HTTP_503_SERVICE_UNAVAILABLE
        ),
        content={
            "status": (
                "healthy"
                if database_connected
                else "unhealthy"
            ),
            "version": settings.app_version,
            "database": (
                "connected"
                if database_connected
                else "disconnected"
            ),
        },
    )



@app.get("/api/v1/readiness", tags=["Health"])
def readiness_check():
    """Check database, Ollama and model readiness."""

    database_connected = check_db_connection()

    required_models = [
        settings.ollama_llm_model,
        settings.ollama_embedding_model,
    ]

    def normalize_model_name(name: str) -> str:
        if ":" not in name.rsplit("/", 1)[-1]:
            return f"{name}:latest"

        return name

    missing_models = None

    try:
        available_models = {
            normalize_model_name(name)
            for name in ollama_service.list_models()
        }

        missing_models = [
            model
            for model in required_models
            if normalize_model_name(model)
            not in available_models
        ]

        ollama_status = (
            "missing_models"
            if missing_models
            else "ready"
        )

    except OllamaServiceError:
        ollama_status = "unavailable"

    is_ready = (
        database_connected
        and ollama_status == "ready"
    )

    return JSONResponse(
        status_code=(
            status.HTTP_200_OK
            if is_ready
            else status.HTTP_503_SERVICE_UNAVAILABLE
        ),
        content={
            "status": "ready" if is_ready else "not_ready",
            "database": (
                "connected"
                if database_connected
                else "disconnected"
            ),
            "ollama": ollama_status,
            "required_models": required_models,
            "missing_models": missing_models,
        },
    )
