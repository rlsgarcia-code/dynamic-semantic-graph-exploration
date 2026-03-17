"""Ablation suite interfaces."""

from __future__ import annotations


class AblationSuite:
    """Track enabled/disabled components for an experiment."""

    def __init__(self, disabled_components: list[str] | None = None) -> None:
        self.disabled_components = set(disabled_components or [])

    def is_enabled(self, component_name: str) -> bool:
        return component_name not in self.disabled_components
