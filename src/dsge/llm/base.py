"""LLM clients and backend resolution for DSGE prototype."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Protocol

from dsge.config.defaults import resolve_backend_policy
from dsge.config.schema import Backend, LLMConfig, OllamaSettings, OpenAISettings


def _post_json(url: str, payload: dict[str, object], headers: dict[str, str]) -> dict[str, object]:
    request = urllib.request.Request(
        url=url,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=15) as response:  # noqa: S310
        return json.loads(response.read().decode("utf-8"))


def is_ollama_reachable(base_url: str) -> bool:
    """Check if the Ollama HTTP endpoint is reachable."""

    try:
        with urllib.request.urlopen(f"{base_url.rstrip('/')}/api/tags", timeout=1.5):  # noqa: S310
            return True
    except (urllib.error.URLError, TimeoutError):
        return False


class BaseLLMClient(Protocol):
    """Contract for text generation providers."""

    def complete(self, prompt: str, system_prompt: str = "") -> str:
        """Generate a text completion."""


@dataclass(slots=True)
class NullLLMClient:
    """Graceful no-backend fallback.

    TODO(paper-stage): replace with stronger extractive summarizer baseline.
    """

    reason: str

    def complete(self, prompt: str, system_prompt: str = "") -> str:
        del system_prompt
        trimmed = " ".join(prompt.split())[:220]
        return f"[degraded-llm] {self.reason}. Contexto parcial: {trimmed}"


class OpenAILLMClient:
    """Minimal OpenAI chat-completions adapter."""

    def __init__(self, api_key: str, base_url: str, model: str, temperature: float, max_tokens: int) -> None:
        if not api_key:
            raise ValueError("OpenAI LLM client requires API key.")
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens

    def complete(self, prompt: str, system_prompt: str = "") -> str:
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt or "You are a concise research assistant."},
                {"role": "user", "content": prompt},
            ],
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
        }
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        data = _post_json(f"{self.base_url}/chat/completions", payload, headers)
        choices = data.get("choices", [])
        if not isinstance(choices, list) or not choices:
            raise RuntimeError("OpenAI response missing 'choices'.")
        message = choices[0].get("message", {})
        content = message.get("content", "")
        return str(content).strip()


class OllamaLLMClient:
    """Minimal Ollama generate API adapter."""

    def __init__(self, base_url: str, model: str, temperature: float) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.temperature = temperature

    def complete(self, prompt: str, system_prompt: str = "") -> str:
        payload = {
            "model": self.model,
            "system": system_prompt,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": self.temperature},
        }
        headers = {"Content-Type": "application/json"}
        data = _post_json(f"{self.base_url}/api/generate", payload, headers)
        return str(data.get("response", "")).strip()


def resolve_llm_client(config: LLMConfig, openai: OpenAISettings, ollama: OllamaSettings) -> BaseLLMClient:
    """Resolve client backend from explicit policy or auto-detection."""

    key = os.getenv(openai.api_key_env_var, "").strip()
    ollama_url = os.getenv(ollama.base_url_env_var, ollama.base_url)
    try:
        chosen = resolve_backend_policy(
            config.backend,
            has_openai_key=bool(key),
            ollama_reachable=is_ollama_reachable(ollama_url),
        )
    except ValueError as exc:
        if config.backend == Backend.AUTO and config.allow_auto_degrade:
            return NullLLMClient(reason=str(exc))
        raise

    if chosen == Backend.OPENAI:
        return OpenAILLMClient(
            api_key=key,
            base_url=openai.base_url,
            model=config.model or openai.llm_model,
            temperature=config.temperature,
            max_tokens=config.max_tokens,
        )
    return OllamaLLMClient(
        base_url=ollama_url,
        model=config.model or ollama.llm_model,
        temperature=config.temperature,
    )
