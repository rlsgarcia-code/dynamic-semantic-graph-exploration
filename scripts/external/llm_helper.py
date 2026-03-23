from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import requests


@dataclass(slots=True)
class LLMResult:
    ok: bool
    content: dict[str, Any] | None
    provider: str | None
    model: str | None
    error: str | None = None


class LLMHelper:
    _env_loaded = False

    def __init__(self, provider: str, model: str, timeout_seconds: int) -> None:
        self._load_env()
        self.provider = provider
        self.model = model
        self.timeout_seconds = timeout_seconds
        self._availability_checked = False
        self._available_provider: str | None = None

    def is_enabled(self) -> bool:
        chosen = self._choose_provider()
        return chosen is not None

    def classify(self, prompt: str) -> LLMResult:
        provider = self._choose_provider()
        if provider is None:
            return LLMResult(False, None, None, None, "no_provider_available")
        if provider == "openai":
            return self._classify_openai(prompt)
        if provider in {"ollama", "chatollama"}:
            return self._classify_chatollama(prompt)
        return LLMResult(False, None, provider, self.model, "unsupported_provider")

    @classmethod
    def _load_env(cls) -> None:
        if cls._env_loaded:
            return
        candidates = [
            Path.cwd() / ".env",
            Path(__file__).resolve().parents[2] / ".env",
        ]
        for path in candidates:
            if not path.exists():
                continue
            for line in path.read_text(encoding="utf-8").splitlines():
                stripped = line.strip()
                if not stripped or stripped.startswith("#") or "=" not in stripped:
                    continue
                key, value = stripped.split("=", 1)
                key = key.strip()
                value = value.strip().strip("'\"")
                os.environ.setdefault(key, value)
        cls._env_loaded = True

    def _choose_provider(self) -> str | None:
        if self._availability_checked:
            return self._available_provider
        chosen = self._probe_provider()
        self._availability_checked = True
        self._available_provider = chosen
        return chosen

    def _probe_provider(self) -> str | None:
        configured_provider = os.getenv("EXTERNAL_IR_LLM_PROVIDER", self.provider).lower()
        providers = [configured_provider] if configured_provider in {"openai", "ollama", "chatollama"} else ["openai", "chatollama"]
        for provider in providers:
            if provider == "openai" and self._probe_openai():
                return provider
            if provider in {"ollama", "chatollama"} and self._probe_ollama():
                return provider
        return None

    def _probe_openai(self) -> bool:
        return bool(os.getenv("OPENAI_API_KEY"))

    def _probe_ollama(self) -> bool:
        host = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434")
        try:
            response = requests.get(f"{host.rstrip('/')}/api/tags", timeout=min(self.timeout_seconds, 2))
            return response.ok
        except Exception:
            return False

    def _classify_openai(self, prompt: str) -> LLMResult:
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            return LLMResult(False, None, "openai", self.model, "missing_openai_api_key")
        configured_model = os.getenv("EXTERNAL_IR_OPENAI_MODEL") or os.getenv("OPENAI_MODEL")
        model = self.model if self.model != "auto" else (configured_model or "gpt-4.1-mini")
        try:
            response = requests.post(
                "https://api.openai.com/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": model,
                    "temperature": 0,
                    "response_format": {"type": "json_object"},
                    "messages": [
                        {
                            "role": "system",
                            "content": (
                                "Return compact JSON only. "
                                "Fields: page_type, section, year, title_hint, language, "
                                "document_type, confidence."
                            ),
                        },
                        {"role": "user", "content": prompt},
                    ],
                },
                timeout=self.timeout_seconds,
            )
            response.raise_for_status()
            payload = response.json()
            content = payload["choices"][0]["message"]["content"]
            return LLMResult(True, json.loads(content), "openai", model)
        except Exception as exc:
            return LLMResult(False, None, "openai", model, str(exc))

    def _classify_chatollama(self, prompt: str) -> LLMResult:
        host = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434")
        configured_model = os.getenv("EXTERNAL_IR_OLLAMA_MODEL") or os.getenv("OLLAMA_MODEL")
        model = self.model if self.model != "auto" else (configured_model or "llama3.1")
        try:
            response = requests.post(
                f"{host.rstrip('/')}/api/chat",
                json={
                    "model": model,
                    "stream": False,
                    "format": "json",
                    "messages": [
                        {
                            "role": "system",
                            "content": (
                                "Return compact JSON only. "
                                "Fields: page_type, section, year, title_hint, language, "
                                "document_type, confidence, keep_page, relevance."
                            ),
                        },
                        {"role": "user", "content": prompt},
                    ],
                },
                timeout=self.timeout_seconds,
            )
            response.raise_for_status()
            payload = response.json()
            raw = payload.get("message", {}).get("content", "{}")
            return LLMResult(True, json.loads(raw), "chatollama", model)
        except Exception as exc:
            return LLMResult(False, None, "chatollama", model, str(exc))
