"""Baseline registry for comparative evaluation."""

from __future__ import annotations


class BaselineRegistry:
    """Register named baseline callables."""

    def __init__(self) -> None:
        self._items: dict[str, str] = {}

    def register(self, name: str, description: str) -> None:
        self._items[name] = description

    def list_all(self) -> dict[str, str]:
        return dict(self._items)
