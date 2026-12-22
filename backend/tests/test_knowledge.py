
from app.repositories.knowledge_repository import (
    knowledge_repository,
)
from app.services.url_service import (
    ExtractedContent,
    url_service,
)


def test_health(client):
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_create_knowledge(client):
    response = client.post(
        "/api/v1/knowledge",
        json={
            "title": "FastAPI",
            "source_type": "text",
            "content": "FastAPI is a Python framework.",
        },
    )

    assert response.status_code == 201

    data = response.json()

    assert data["title"] == "FastAPI"
    assert data["chunk_count"] == 1

    chunks = knowledge_repository.get_chunks(data["id"])

    assert len(chunks) == 1
    assert len(chunks[0]["embedding"]) == 1536


def test_list_knowledge(seeded_client):
    response = seeded_client.get(
        "/api/v1/knowledge"
    )

    assert response.status_code == 200
    assert response.json()["total"] == 2


def test_get_knowledge(seeded_client):
    response = seeded_client.get(
        "/api/v1/knowledge/1"
    )

    assert response.status_code == 200
    assert response.json()["title"] == "FastAPI Overview"


def test_delete_knowledge(seeded_client):
    response = seeded_client.delete(
        "/api/v1/knowledge/1"
    )

    assert response.status_code == 200

    assert (
        knowledge_repository.get_chunks(1) == []
    )

    response = seeded_client.get(
        "/api/v1/knowledge/1"
    )

    assert response.status_code == 404


def test_missing_knowledge(client):
    response = client.get(
        "/api/v1/knowledge/99999"
    )

    assert response.status_code == 404


def test_invalid_knowledge(client):
    response = client.post(
        "/api/v1/knowledge",
        json={"source_type": "text"},
    )

    assert response.status_code == 422


def test_invalid_pagination(client):
    response = client.get(
        "/api/v1/knowledge?limit=0"
    )

    assert response.status_code == 422


def test_url_ingestion(client, monkeypatch):
    def fake_extract(url):
        return ExtractedContent(
            title="Test Website",
            content="FastAPI documentation",
            source_url=url,
        )

    monkeypatch.setattr(
        url_service,
        "extract",
        fake_extract,
    )

    response = client.post(
        "/api/v1/knowledge",
        json={
            "source_type": "url",
            "source_url": "https://example.com",
        },
    )

    assert response.status_code == 201

    data = response.json()

    assert data["title"] == "Test Website"
    assert data["source_type"] == "url"
    assert data["chunk_count"] == 1


def test_restricted_url_ingestion(client):
    response = client.post(
        "/api/v1/knowledge",
        json={
            "source_type": "url",
            "source_url": "http://127.0.0.1:8000",
        },
    )

    assert response.status_code == 400



def test_readiness_ready(client, monkeypatch):
    from app.config import settings
    from app.services.ollama_service import ollama_service

    monkeypatch.setattr(
        ollama_service,
        "list_models",
        lambda: [
            settings.ollama_llm_model,
            settings.ollama_embedding_model,
        ],
    )

    response = client.get("/api/v1/readiness")

    assert response.status_code == 200
    assert response.json()["status"] == "ready"


def test_readiness_missing_models(client, monkeypatch):
    from app.services.ollama_service import ollama_service

    monkeypatch.setattr(
        ollama_service,
        "list_models",
        lambda: [],
    )

    response = client.get("/api/v1/readiness")

    assert response.status_code == 503
    assert response.json()["ollama"] == "missing_models"
    assert len(response.json()["missing_models"]) == 2


def test_readiness_ollama_unavailable(client, monkeypatch):
    from app.services.ollama_service import (
        OllamaServiceError,
        ollama_service,
    )

    def unavailable():
        raise OllamaServiceError("Connection failed")

    monkeypatch.setattr(
        ollama_service,
        "list_models",
        unavailable,
    )

    response = client.get("/api/v1/readiness")

    assert response.status_code == 503
    assert response.json()["ollama"] == "unavailable"
