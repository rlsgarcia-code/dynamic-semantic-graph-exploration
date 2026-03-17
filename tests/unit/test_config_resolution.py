from __future__ import annotations

import pytest

from dsge.config.defaults import resolve_backend_policy
from dsge.config.schema import Backend


def test_resolve_backend_policy_openai_requires_key() -> None:
    with pytest.raises(ValueError, match="OPENAI_API_KEY"):
        resolve_backend_policy(Backend.OPENAI, has_openai_key=False, ollama_reachable=True)


def test_resolve_backend_policy_ollama_requires_reachable() -> None:
    with pytest.raises(ValueError, match="Ollama server is unreachable"):
        resolve_backend_policy(Backend.OLLAMA, has_openai_key=True, ollama_reachable=False)


def test_resolve_backend_policy_auto_priority() -> None:
    assert resolve_backend_policy(Backend.AUTO, has_openai_key=True, ollama_reachable=True) == Backend.OPENAI
    assert resolve_backend_policy(Backend.AUTO, has_openai_key=False, ollama_reachable=True) == Backend.OLLAMA
