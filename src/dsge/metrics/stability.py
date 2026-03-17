"""Stability metrics for diffusion outputs."""

from __future__ import annotations


class StabilityMetrics:
    """Track changes between two relevance vectors."""

    def summarize(self, previous: dict[str, float], current: dict[str, float]) -> dict[str, float]:
        ids = set(previous).union(current)
        deltas = [abs(previous.get(node_id, 0.0) - current.get(node_id, 0.0)) for node_id in ids]
        max_delta = max(deltas) if deltas else 0.0
        mean_delta = (sum(deltas) / len(deltas)) if deltas else 0.0
        return {"max_delta": max_delta, "mean_delta": mean_delta}
