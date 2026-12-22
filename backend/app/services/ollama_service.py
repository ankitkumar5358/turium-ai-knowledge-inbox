
import logging

import httpx

from app.config import settings


logger = logging.getLogger(__name__)


class OllamaServiceError(RuntimeError):
    """Raised when an Ollama API operation fails."""


class OllamaService:
    """Client for the local Ollama REST API."""

    def __init__(self) -> None:
        self.base_url = settings.ollama_base_url.rstrip("/")
        self.timeout = settings.ollama_timeout

    def _request(
        self,
        method: str,
        endpoint: str,
        payload: dict | None = None,
        timeout: float | None = None,
    ) -> dict:
        """Execute an Ollama API request."""
        try:
            with httpx.Client(
                    base_url=self.base_url,
                    timeout=self.timeout if timeout is None else timeout,
                    trust_env=False,
                ) as client:
                response = client.request(
                    method,
                    endpoint,
                    json=payload,
                )

                response.raise_for_status()
                data = response.json()

                if not isinstance(data, dict):
                    raise OllamaServiceError(
                        "Invalid response from Ollama"
                    )

                return data

        except httpx.TimeoutException as exc:
            logger.error("Ollama request timed out")
            raise OllamaServiceError(
                "Ollama request timed out"
            ) from exc

        except httpx.HTTPStatusError as exc:
            logger.error(
                "Ollama returned HTTP %s",
                exc.response.status_code,
            )
            raise OllamaServiceError(
                f"Ollama returned HTTP "
                f"{exc.response.status_code}"
            ) from exc

        except httpx.RequestError as exc:
            logger.error("Ollama connection failed")
            raise OllamaServiceError(
                "Unable to connect to Ollama"
            ) from exc

        except ValueError as exc:
            raise OllamaServiceError(
                "Ollama returned invalid JSON"
            ) from exc

    def list_models(self) -> list[str]:
        """Return locally available model names."""

        data = self._request(
            "GET",
            "/api/tags",
            timeout=5.0,
        )

        return [
            model["name"]
            for model in data.get("models", [])
            if "name" in model
        ]

    def is_available(self) -> bool:
        """Check whether Ollama is reachable."""
        try:
            self._request("GET", "/api/version")
            return True

        except OllamaServiceError:
            return False

    def embed(self, texts: list[str]) -> list[list[float]]:
        """Generate embeddings for multiple text inputs."""
        if not texts:
            return []

        data = self._request(
            "POST",
            "/api/embed",
            {
                "model": settings.ollama_embedding_model,
                "input": texts,
                "truncate": False,
            },
        )

        embeddings = data.get("embeddings")

        if not isinstance(embeddings, list):
            raise OllamaServiceError(
                "Ollama returned invalid embeddings"
            )

        if len(embeddings) != len(texts):
            raise OllamaServiceError(
                "Embedding count does not match input count"
            )

        return embeddings

    def generate(
        self,
        prompt: str,
        system: str | None = None,
    ) -> str:
        """Generate a non-streaming language model response."""
        if not prompt.strip():
            raise ValueError("Prompt cannot be empty")

        payload = {
            "model": settings.ollama_llm_model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": settings.llm_temperature,
                "num_ctx": settings.ollama_context_length,
            },
            "options": {
                "temperature": settings.llm_temperature,
                "num_ctx": settings.ollama_context_length,
                "num_predict": 512,
            },
        }

        if system:
            payload["system"] = system

        data = self._request(
            "POST",
            "/api/generate",
            payload,
        )

        answer = data.get("response")

        if (
            not isinstance(answer, str)
            or not answer.strip()
            or data.get("done") is not True
        ):
            raise OllamaServiceError(
                "Ollama returned an incomplete response"
            )

        return answer.strip()


ollama_service = OllamaService()
