from __future__ import annotations

import pytest

from dsge.config.schema import Backend, EmbeddingConfig, OllamaSettings, OpenAISettings
from dsge.embeddings.base import resolve_embedding_provider
from dsge.embeddings.local import LocalEmbeddingProvider


def test_local_embedding_provider_is_deterministic() -> None:
    provider = LocalEmbeddingProvider(dimension=16)
    first = provider.embed_text("dynamic semantic graph")
    second = provider.embed_text("dynamic semantic graph")
    assert first == second
    assert len(first) == 16


def test_resolve_embedding_openai_without_key_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("dsge.embeddings.base.is_ollama_embedding_reachable", lambda _: True)
    config = EmbeddingConfig(backend=Backend.OPENAI)
    with pytest.raises(ValueError, match="OPENAI_API_KEY"):
        resolve_embedding_provider(config, OpenAISettings(), OllamaSettings())


def test_resolve_embedding_auto_falls_back_local(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("dsge.embeddings.base.is_ollama_embedding_reachable", lambda _: False)
    config = EmbeddingConfig(backend=Backend.AUTO, local_dimension=20)
    provider = resolve_embedding_provider(config, OpenAISettings(), OllamaSettings())
    assert isinstance(provider, LocalEmbeddingProvider)
    assert len(provider.embed_text("fallback")) == 20
