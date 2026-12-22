
from app.services.ollama_service import ollama_service


def test_semantic_search(seeded_client):
    response = seeded_client.post(
        "/api/v1/search",
        json={
            "query": "Python REST API framework",
            "top_k": 2,
        },
    )

    assert response.status_code == 200

    results = response.json()["results"]

    assert len(results) == 2
    assert results[0]["title"] == "FastAPI Overview"
    assert results[0]["score"] >= results[1]["score"]


def test_top_k(seeded_client):
    response = seeded_client.post(
        "/api/v1/search",
        json={
            "query": "React components",
            "top_k": 1,
        },
    )

    assert response.status_code == 200
    assert response.json()["count"] == 1
    assert (
        response.json()["results"][0]["title"]
        == "React Overview"
    )


def test_empty_search(client):
    response = client.post(
        "/api/v1/search",
        json={"query": "FastAPI"},
    )

    assert response.status_code == 200
    assert response.json()["results"] == []


def test_irrelevant_search(seeded_client):
    response = seeded_client.post(
        "/api/v1/search",
        json={
            "query": "Capital of Japan",
            "min_score": 0.5,
        },
    )

    assert response.status_code == 200
    assert response.json()["count"] == 0


def test_rag_answer(seeded_client, monkeypatch):
    def fake_generate(prompt, system=None):
        return "FastAPI is a Python framework [S1]."

    monkeypatch.setattr(
        ollama_service,
        "generate",
        fake_generate,
    )

    response = seeded_client.post(
        "/api/v1/query",
        json={
            "query": "What is FastAPI?",
            "min_score": 0.35,
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "answered"
    assert "[S1]" in data["answer"]
    assert len(data["sources"]) == 1
    assert data["sources"][0]["citation_id"] == "S1"


def test_rag_insufficient_context(
    seeded_client,
    monkeypatch,
):
    def unexpected_generate(*args, **kwargs):
        raise AssertionError(
            "LLM should not be called without context"
        )

    monkeypatch.setattr(
        ollama_service,
        "generate",
        unexpected_generate,
    )

    response = seeded_client.post(
        "/api/v1/query",
        json={
            "query": "Capital of Japan",
            "min_score": 0.5,
        },
    )

    assert response.status_code == 200
    assert response.json()["status"] == "insufficient_context"
    assert response.json()["sources"] == []


def test_rag_invalid_citation(
    seeded_client,
    monkeypatch,
):
    def fake_generate(prompt, system=None):
        return "FastAPI is a Python framework [S99]."

    monkeypatch.setattr(
        ollama_service,
        "generate",
        fake_generate,
    )

    response = seeded_client.post(
        "/api/v1/query",
        json={"query": "What is FastAPI?"},
    )

    assert response.status_code == 502


def test_rag_model_abstention(
    seeded_client,
    monkeypatch,
):
    def fake_generate(prompt, system=None):
        return "INSUFFICIENT_CONTEXT"

    monkeypatch.setattr(
        ollama_service,
        "generate",
        fake_generate,
    )

    response = seeded_client.post(
        "/api/v1/query",
        json={
            "query": "What is the salary of a React developer?"
        },
    )

    assert response.status_code == 200
    assert response.json()["status"] == "insufficient_context"


def test_rag_citation_retry(seeded_client, monkeypatch):
    responses = iter([
        "FastAPI is a Python framework.",
        "FastAPI is a Python framework [S1].",
    ])

    def fake_generate(prompt, system=None):
        return next(responses)

    monkeypatch.setattr(
        ollama_service,
        "generate",
        fake_generate,
    )

    response = seeded_client.post(
        "/api/v1/query",
        json={"query": "What is FastAPI?"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "answered"
    assert "[S1]" in response.json()["answer"]