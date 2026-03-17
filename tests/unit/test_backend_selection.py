from __future__ import annotations

import pytest

from dsge.config.schema import Backend, LLMConfig, OllamaSettings, OpenAISettings
from dsge.llm.base import NullLLMClient, resolve_llm_client


def test_openai_backend_explicit_without_key_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("dsge.llm.base.is_ollama_reachable", lambda _: True)
    config = LLMConfig(backend=Backend.OPENAI)
    with pytest.raises(ValueError, match="OPENAI_API_KEY"):
        resolve_llm_client(config, OpenAISettings(), OllamaSettings())


def test_ollama_backend_explicit_unreachable_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("dsge.llm.base.is_ollama_reachable", lambda _: False)
    config = LLMConfig(backend=Backend.OLLAMA)
    with pytest.raises(ValueError, match="unreachable"):
        resolve_llm_client(config, OpenAISettings(), OllamaSettings())


def test_auto_backend_degrades_to_null_llm(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("dsge.llm.base.is_ollama_reachable", lambda _: False)
    config = LLMConfig(backend=Backend.AUTO, allow_auto_degrade=True)
    client = resolve_llm_client(config, OpenAISettings(), OllamaSettings())
    assert isinstance(client, NullLLMClient)
