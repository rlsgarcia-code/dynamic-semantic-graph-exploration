"""Default values and backend-resolution helpers for DSGE."""

from __future__ import annotations

from dataclasses import replace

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
