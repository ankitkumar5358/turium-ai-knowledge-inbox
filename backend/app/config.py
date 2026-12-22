
import os
from pathlib import Path

from pydantic import BaseModel, Field


BASE_DIR = Path(__file__).resolve().parent.parent


def load_env_file() -> None:
    """Load local environment variables without overriding system values."""
    env_path = BASE_DIR / ".env"

    if not env_path.exists():
        return

    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()

        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip())


load_env_file()


class Settings(BaseModel):
    app_name: str = "Turium AI Knowledge Inbox"
    app_version: str = "1.0.0"
    app_env: str = "development"

    host: str = "127.0.0.1"
    port: int = Field(default=8000, ge=1, le=65535)

    database_path: Path = BASE_DIR / "data" / "turium.db"

    ollama_base_url: str = "http://localhost:11434"
    ollama_llm_model: str = "qwen2.5:3b"
    ollama_embedding_model: str = "all-minilm"
    ollama_timeout: float = Field(default=120, gt=0)
    ollama_context_length: int = Field(default=4096, gt=0)

    embedding_dimensions: int = Field(default=384, gt=0)

    chunk_size: int = Field(default=1000, gt=0)
    chunk_overlap: int = Field(default=200, ge=0)
    top_k: int = Field(default=3, gt=0)
    llm_temperature: float = Field(default=0.2, ge=0, le=2)

    cors_origins: list[str] = ["http://localhost:5173"]
    url_allowed_hosts: list[str] = Field(
    default_factory=lambda: [
        "example.com",
        "example.org",
        "iana.org",
        "www.iana.org",
        "react.dev",
        "docs.python.org",
        "fastapi.tiangolo.com",
    ]
)


settings = Settings(
    app_name=os.getenv("APP_NAME", "Turium AI Knowledge Inbox"),
    app_version=os.getenv("APP_VERSION", "1.0.0"),
    app_env=os.getenv("APP_ENV", "development"),
    host=os.getenv("HOST", "127.0.0.1"),
    port=os.getenv("PORT", "8000"),
    database_path=BASE_DIR / os.getenv(
        "DATABASE_PATH", "data/turium.db"
    ),
    ollama_base_url=os.getenv(
        "OLLAMA_BASE_URL", "http://localhost:11434"
    ),
    ollama_llm_model=os.getenv(
        "OLLAMA_LLM_MODEL", "qwen2.5:3b"
    ),
    ollama_embedding_model=os.getenv(
        "OLLAMA_EMBEDDING_MODEL", "all-minilm"
    ),
    ollama_timeout=os.getenv("OLLAMA_TIMEOUT", "120"),
    ollama_context_length=os.getenv("OLLAMA_CONTEXT_LENGTH", "4096"),
    embedding_dimensions=os.getenv("EMBEDDING_DIMENSIONS", "384"),
    chunk_size=os.getenv("CHUNK_SIZE", "1000"),
    chunk_overlap=os.getenv("CHUNK_OVERLAP", "200"),
    top_k=os.getenv("TOP_K", "3"),
    llm_temperature=os.getenv("LLM_TEMPERATURE", "0.2"),
    cors_origins=[
        origin.strip()
        for origin in os.getenv(
            "CORS_ORIGINS", "http://localhost:5173"
        ).split(",")
        if origin.strip()
    ],
    url_allowed_hosts=[
        host.strip().lower().rstrip(".")
        for host in os.getenv(
            "URL_ALLOWED_HOSTS",
            "example.com,example.org,iana.org,www.iana.org,"
            "react.dev,docs.python.org,fastapi.tiangolo.com",
        ).split(",")
        if host.strip()
    ],
)

if settings.chunk_overlap >= settings.chunk_size:
    raise ValueError("CHUNK_OVERLAP must be smaller than CHUNK_SIZE")
