"""Default values and backend-resolution helpers for DSGE."""

from __future__ import annotations

from dataclasses import asdict, fields, is_dataclass, replace
from typing import Any

from dsge.config.schema import Backend, DSGEConfig

DEFAULT_CONFIG_NAME: str = "baseline_prototype"


def default_config() -> DSGEConfig:
    """Return a default config for paper stage end-to-end loop.

    TODO(paper-stage): tune these defaults after empirical calibration.
    """

    return DSGEConfig()


def with_overrides(config: DSGEConfig, **kwargs: object) -> DSGEConfig:
    """Create a shallow config copy with root-level overrides."""

    return replace(config, **kwargs)


def config_to_dict(config: DSGEConfig) -> dict[str, object]:
    """Convert config dataclasses into a JSON-serializable dictionary."""

    return asdict(config)


def apply_overrides(config: DSGEConfig, overrides: dict[str, object]) -> DSGEConfig:
    """Recursively apply dictionary overrides to nested dataclasses."""

    def _apply(target: Any, values: dict[str, object]) -> Any:
        if not is_dataclass(target):
            return target
        updates: dict[str, object] = {}
        valid_fields = {field.name: field for field in fields(target)}
        for key, value in values.items():
            if key not in valid_fields:
                continue
            current = getattr(target, key)
            if isinstance(value, dict) and is_dataclass(current):
                updates[key] = _apply(current, value)
            else:
                updates[key] = value
        return replace(target, **updates)

    return _apply(config, overrides)


def resolve_backend_policy(
    requested: Backend,
    *,
    has_openai_key: bool,
    ollama_reachable: bool,
) -> Backend:
    """Resolve backend selection for `auto/openai/ollama`.

    Policy:
    - explicit openai: requires API key.
    - explicit ollama: requires reachable base URL.
    - auto: prefer OpenAI key, else reachable Ollama, else actionable error.
    """

    if requested == Backend.OPENAI:
        if not has_openai_key:
            raise ValueError(
                "LLM/embedding backend set to 'openai' but no API key was found. "
                "Set OPENAI_API_KEY (or configured env var)."
            )
        return Backend.OPENAI

    if requested == Backend.OLLAMA:
        if not ollama_reachable:
            raise ValueError(
                "LLM/embedding backend set to 'ollama' but the Ollama server is unreachable. "
                "Start Ollama or set a valid OLLAMA_BASE_URL."
            )
        return Backend.OLLAMA

    if has_openai_key:
        return Backend.OPENAI
    if ollama_reachable:
        return Backend.OLLAMA
    raise ValueError(
        "No backend available for 'auto'. Provide OPENAI_API_KEY or start Ollama "
        "(and configure OLLAMA_BASE_URL if needed)."
    )
