
import numpy as np
from numpy.typing import NDArray

from app.config import settings
from app.services.ollama_service import (
    OllamaServiceError,
    ollama_service,
)


Vector = NDArray[np.float32]


class EmbeddingService:
    """Generate, validate, and serialize embeddings."""

    def validate_vector(self, vector: Vector) -> None:
        """Validate embedding dimensions and values."""
        expected_shape = (settings.embedding_dimensions,)

        if vector.shape != expected_shape:
            raise ValueError(
                f"Expected embedding shape {expected_shape}, "
                f"received {vector.shape}"
            )

        if not np.all(np.isfinite(vector)):
            raise ValueError(
                "Embedding contains non-finite values"
            )

        norm = np.linalg.norm(vector)

        if not np.isfinite(norm) or norm == 0:
            raise ValueError(
                "Embedding has an invalid magnitude"
            )

    def embed_texts(
        self,
        texts: list[str],
        batch_size: int = 16,
    ) -> list[Vector]:
        """Generate validated embeddings in batches."""
        if batch_size <= 0:
            raise ValueError("Batch size must be positive")

        if any(not text.strip() for text in texts):
            raise ValueError(
                "Embedding input cannot contain empty text"
            )

        vectors: list[Vector] = []

        for start in range(0, len(texts), batch_size):
            batch = texts[start:start + batch_size]

            embeddings = ollama_service.embed(batch)

            for embedding in embeddings:
                try:
                    vector = np.asarray(
                        embedding,
                        dtype=np.float32,
                    )

                    self.validate_vector(vector)

                except (TypeError, ValueError) as exc:
                    raise OllamaServiceError(
                        "Invalid embedding returned by Ollama"
                    ) from exc

                vectors.append(vector)

        return vectors

    def embed_text(self, text: str) -> Vector:
        """Generate an embedding for a single text input."""
        return self.embed_texts([text])[0]

    def serialize(self, vector: Vector) -> bytes:
        """Convert an embedding to SQLite-compatible bytes."""
        vector = np.asarray(vector, dtype="<f4")

        self.validate_vector(vector)

        return vector.tobytes()

    def deserialize(self, data: bytes) -> Vector:
        """Restore a NumPy embedding from SQLite bytes."""
        expected_size = settings.embedding_dimensions * 4

        if len(data) != expected_size:
            raise ValueError(
                f"Expected {expected_size} bytes, "
                f"received {len(data)}"
            )

        vector = np.frombuffer(
            data,
            dtype="<f4",
        ).astype(np.float32, copy=True)

        self.validate_vector(vector)

        return vector


embedding_service = EmbeddingService()
