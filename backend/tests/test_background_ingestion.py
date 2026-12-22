
import sqlite3

import pytest

from app.database import init_db
from app.repositories.knowledge_repository import (
    knowledge_repository,
)
from app.schemas.knowledge import KnowledgeCreate
from app.services.ingestion_service import ingestion_service
from app.services.ollama_service import (
    OllamaServiceError,
    ollama_service,
)


def test_background_ingestion(client):
    response = client.post(
        "/api/v1/ingest",
        json={
            "title": "FastAPI",
            "source_type": "text",
            "content": "FastAPI is a Python framework.",
        },
    )

    assert response.status_code == 202

    item = response.json()

    assert item["status"] == "pending"

    stored = client.get(
        f"/api/v1/knowledge/{item['id']}"
    ).json()

    assert stored["status"] == "ready"
    assert stored["chunk_count"] == 1


def test_background_ingestion_failure(
    client,
    monkeypatch,
):
    def failed_embedding(texts):
        raise OllamaServiceError(
            "Ollama unavailable"
        )

    monkeypatch.setattr(
        ollama_service,
        "embed",
        failed_embedding,
    )

    response = client.post(
        "/api/v1/ingest",
        json={
            "source_type": "text",
            "content": "FastAPI documentation",
        },
    )

    assert response.status_code == 202

    item_id = response.json()["id"]

    stored = client.get(
        f"/api/v1/knowledge/{item_id}"
    ).json()

    assert stored["status"] == "failed"
    assert stored["error_message"]
    assert stored["chunk_count"] == 0


def test_pending_item_not_searchable(client):
    item = ingestion_service.enqueue(
        KnowledgeCreate(
            source_type="text",
            content="FastAPI documentation",
        )
    )

    assert item.status == "pending"

    response = client.post(
        "/api/v1/search",
        json={"query": "FastAPI"},
    )

    assert response.status_code == 200
    assert response.json()["count"] == 0


def test_interrupted_ingestion_recovery(client):
    item = ingestion_service.enqueue(
        KnowledgeCreate(
            source_type="text",
            content="Interrupted processing",
        )
    )

    assert knowledge_repository.mark_processing(
        item.id
    )

    init_db()

    recovered = knowledge_repository.get_by_id(item.id)

    assert recovered is not None
    assert recovered["status"] == "failed"
    assert recovered["error_message"]


def test_invalid_background_url(client):
    response = client.post(
        "/api/v1/ingest",
        json={
            "source_type": "url",
            "source_url": "http://127.0.0.1:8000",
        },
    )

    assert response.status_code == 422


def test_background_storage_rollback(client):
    item = ingestion_service.enqueue(
        KnowledgeCreate(
            source_type="text",
            content="Test rollback",
        )
    )

    assert knowledge_repository.mark_processing(
        item.id
    )

    with pytest.raises(sqlite3.IntegrityError):
        knowledge_repository.complete_processing(
            item_id=item.id,
            title="Test rollback",
            source_url=None,
            content="Test rollback",
            chunks=["First chunk", "Second chunk"],
            embeddings=[b"test-vector", None],
        )

    stored = knowledge_repository.get_by_id(item.id)

    assert stored is not None
    assert stored["status"] == "processing"
    assert knowledge_repository.get_chunks(item.id) == []
