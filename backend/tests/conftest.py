
import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.main import app
from app.services.ollama_service import ollama_service
import re

@pytest.fixture
def client(tmp_path, monkeypatch):
    """Create an isolated API test client."""

    monkeypatch.setattr(
        settings,
        "database_path",
        tmp_path / "test.db",
    )


    def fake_embed(texts):
        """Generate deterministic test embeddings."""

        vectors = []

        backend_keywords = {
            "fastapi",
            "python",
            "rest",
            "api",
            "apis",
        }

        frontend_keywords = {
            "react",
            "javascript",
            "component",
            "components",
            "interface",
            "interfaces",
        }

        for text in texts:
            vector = [0.0] * settings.embedding_dimensions

            tokens = set(
                re.findall(r"\b\w+\b", text.lower())
            )

            if tokens & backend_keywords:
                vector[0] = 1.0

            elif tokens & frontend_keywords:
                vector[1] = 1.0

            else:
                vector[2] = 1.0

            vectors.append(vector)

        return vectors


    monkeypatch.setattr(
        ollama_service,
        "embed",
        fake_embed,
    )

    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def seeded_client(client):
    """Create a knowledge base with two test documents."""

    documents = [
        {
            "title": "FastAPI Overview",
            "source_type": "text",
            "content": (
                "FastAPI is a Python framework "
                "for building REST APIs."
            ),
        },
        {
            "title": "React Overview",
            "source_type": "text",
            "content": (
                "React is a JavaScript library "
                "for building reusable UI components."
            ),
        },
    ]

    for document in documents:
        response = client.post(
            "/api/v1/knowledge",
            json=document,
        )

        assert response.status_code == 201

    return client
