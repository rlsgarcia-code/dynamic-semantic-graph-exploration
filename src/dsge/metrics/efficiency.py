"""Efficiency metric interfaces."""

from __future__ import annotations


class EfficiencyMetrics:
    """Report runtime-oriented metrics."""

    def summarize(self, elapsed_seconds: float, iterations: int) -> dict[str, float]:
        per_iteration = elapsed_seconds / max(1, iterations)
        return {"elapsed_seconds": elapsed_seconds, "seconds_per_iteration": per_iteration}
