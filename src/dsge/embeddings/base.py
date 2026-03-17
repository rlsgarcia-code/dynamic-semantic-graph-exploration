"""Embedding provider interfaces and resolver utilities.

Paper SSOT mapping:
- Methods: dense retrieval and semantic similarity dependencies.
TODO(paper-stage): support batching/token accounting for large corpora.
"""

from __future__ import annotations

import math
import os
from typing import Protocol

from dsge.config.defaults import resolve_backend_policy
from dsge.config.schema import Backend, EmbeddingConfig, OllamaSettings, OpenAISettings
from dsge.embeddings.local import LocalEmbeddingProvider
from dsge.embeddings.remote import (
    OllamaEmbeddingProvider,
    OpenAIEmbeddingProvider,
    is_ollama_embedding_reachable,
)


class BaseEmbeddingProvider(Protocol):
    """Contract for embedding providers."""

    def embed_text(self, text: str) -> list[float]:
        """Return deterministic embedding for one text."""


def cosine_similarity(left: list[float], right: list[float]) -> float:
    """Compute cosine similarity for equally-sized vectors."""

    if not left or not right or len(left) != len(right):
        return 0.0
    dot = sum(a * b for a, b in zip(left, right))
    left_norm = math.sqrt(sum(a * a for a in left))
    right_norm = math.sqrt(sum(b * b for b in right))
    if left_norm == 0.0 or right_norm == 0.0:
        return 0.0
    return dot / (left_norm * right_norm)


def resolve_embedding_provider(
    config: EmbeddingConfig,
    openai: OpenAISettings,
    ollama: OllamaSettings,
) -> BaseEmbeddingProvider:
    """Resolve backend with policy `auto/openai/ollama`.

    Provider isolation note:
    network reachability checks are kept in `embeddings/` modules.
    """

    key = os.getenv(openai.api_key_env_var, "")
    ollama_url = os.getenv(ollama.base_url_env_var, ollama.base_url)
    try:
        chosen = resolve_backend_policy(
            config.backend,
            has_openai_key=bool(key.strip()),
            ollama_reachable=is_ollama_embedding_reachable(ollama_url),
        )
    except ValueError:
        if config.backend == Backend.AUTO:
            return LocalEmbeddingProvider(dimension=config.local_dimension)
        raise

    if chosen == Backend.OPENAI:
        model = config.model or openai.embedding_model
        return OpenAIEmbeddingProvider(api_key=key, base_url=openai.base_url, model=model)

    if chosen == Backend.OLLAMA:
        model = config.model or ollama.embedding_model
        return OllamaEmbeddingProvider(base_url=ollama_url, model=model)

    return LocalEmbeddingProvider(dimension=config.local_dimension)
