
import numpy as np
import pytest
from pydantic import ValidationError

from app.schemas.knowledge import KnowledgeCreate
from app.services.embedding_service import embedding_service
from app.services.url_service import (
    URLServiceError,
    url_service,
)
from app.utils.text_chunker import (
    chunk_text,
    normalize_text,
)



def test_non_allowlisted_host():
    with pytest.raises(
        URLServiceError,
        match="allowed list",
    ):
        url_service.validate_url(
            "https://unapproved.invalid"
        )


def test_http_url_rejected():
    with pytest.raises(
        URLServiceError,
        match="HTTPS",
    ):
        url_service.validate_url(
            "http://example.com"
        )


def test_allowed_host_with_public_ip(monkeypatch):
    import socket

    monkeypatch.setattr(
        socket,
        "getaddrinfo",
        lambda *args, **kwargs: [
            (
                socket.AF_INET,
                socket.SOCK_STREAM,
                0,
                "",
                ("8.8.8.8", 443),
            )
        ],
    )

    url_service.validate_url(
        "https://example.com"
    )


def test_allowed_host_with_private_ip(monkeypatch):
    import socket

    monkeypatch.setattr(
        socket,
        "getaddrinfo",
        lambda *args, **kwargs: [
            (
                socket.AF_INET,
                socket.SOCK_STREAM,
                0,
                "",
                ("127.0.0.1", 443),
            )
        ],
    )

    with pytest.raises(
        URLServiceError,
        match="restricted network",
    ):
        url_service.validate_url(
            "https://example.com"
        )


def test_normalize_text():
    assert normalize_text("  Hello    World  ") == "Hello World"


def test_empty_text():
    assert chunk_text("") == []


def test_short_text():
    assert chunk_text("Hello world") == ["Hello world"]


def test_chunk_overlap():
    chunks = chunk_text(
        "ABCDEFGHIJKLMNOPQRSTUVWXYZ",
        chunk_size=10,
        overlap=3,
    )

    assert chunks == [
        "ABCDEFGHIJ",
        "HIJKLMNOPQ",
        "OPQRSTUVWX",
        "VWXYZ",
    ]


def test_invalid_chunk_configuration():
    with pytest.raises(ValueError):
        chunk_text(
            "Example content",
            chunk_size=10,
            overlap=10,
        )


def test_text_requires_content():
    with pytest.raises(ValidationError):
        KnowledgeCreate(source_type="text")


def test_url_requires_source_url():
    with pytest.raises(ValidationError):
        KnowledgeCreate(source_type="url")


def test_embedding_serialization():
    vector = np.ones(384, dtype=np.float32)

    serialized = embedding_service.serialize(vector)
    restored = embedding_service.deserialize(serialized)

    assert len(serialized) == 1536
    assert np.array_equal(vector, restored)


def test_invalid_embedding_dimensions():
    vector = np.ones(100, dtype=np.float32)

    with pytest.raises(ValueError):
        embedding_service.serialize(vector)


def test_html_extraction():
    html = """
    <html>
        <head><title>Test Page</title></head>
        <body>
            <nav>Navigation</nav>
            <main>Useful content</main>
            <footer>Footer</footer>
        </body>
    </html>
    """

    result = url_service.extract_html(
        html,
        "https://example.com",
    )

    assert result.title == "Test Page"
    assert result.content == "Useful content"


@pytest.mark.parametrize(
    "url",
    [
        "http://127.0.0.1:8000",
        "http://127.0.0.1",
        "http://192.168.1.1",
        "file:///etc/passwd",
    ],
)
def test_restricted_urls(url):
    with pytest.raises(URLServiceError):
        url_service.validate_url(url)
