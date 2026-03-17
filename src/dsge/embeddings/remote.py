"""Remote embedding backends (OpenAI and Ollama).

Provider isolation:
- all outbound embedding API calls are contained in this module.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request


def _post_json(url: str, payload: dict[str, object], headers: dict[str, str]) -> dict[str, object]:
    request = urllib.request.Request(
        url=url,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=10) as response:  # noqa: S310
        return json.loads(response.read().decode("utf-8"))


def is_ollama_embedding_reachable(base_url: str) -> bool:
    """Return True if the Ollama base URL responds."""

    try:
        with urllib.request.urlopen(f"{base_url.rstrip('/')}/api/tags", timeout=1.5):  # noqa: S310
            return True
    except (urllib.error.URLError, TimeoutError):
        return False


class OpenAIEmbeddingProvider:
    """Minimal OpenAI embeddings client."""

    def __init__(self, api_key: str, base_url: str, model: str) -> None:
        if not api_key:
            raise ValueError("OpenAI embedding provider requires a non-empty API key.")
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.model = model

    def embed_text(self, text: str) -> list[float]:
        payload = {"model": self.model, "input": text}
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        data = _post_json(f"{self.base_url}/embeddings", payload, headers)
        items = data.get("data", [])
        if not isinstance(items, list) or not items:
            raise RuntimeError("OpenAI embeddings response missing 'data'.")
        embedding = items[0].get("embedding", [])
        if not isinstance(embedding, list):
            raise RuntimeError("Invalid embedding payload from OpenAI.")
        return [float(value) for value in embedding]


class OllamaEmbeddingProvider:
    """Minimal Ollama embeddings client."""

    def __init__(self, base_url: str, model: str) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model

    def embed_text(self, text: str) -> list[float]:
        payload = {"model": self.model, "prompt": text}
        headers = {"Content-Type": "application/json"}
        data = _post_json(f"{self.base_url}/api/embeddings", payload, headers)
        embedding = data.get("embedding", [])
        if not isinstance(embedding, list):
            raise RuntimeError("Invalid embedding payload from Ollama.")
        return [float(value) for value in embedding]
