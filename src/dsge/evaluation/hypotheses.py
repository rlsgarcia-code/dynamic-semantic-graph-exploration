"""Research hypothesis registry."""

from __future__ import annotations


class HypothesisSuite:
    """Store and enumerate experiment hypotheses."""

    def __init__(self, hypotheses: list[str] | None = None) -> None:
        self.hypotheses = hypotheses or []

    def list_all(self) -> list[str]:
        return list(self.hypotheses)
