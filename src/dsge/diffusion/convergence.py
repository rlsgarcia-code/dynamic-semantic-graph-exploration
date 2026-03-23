"""Convergence checks for diffusion iterations."""

from __future__ import annotations


class ConvergenceChecker:
    """Compare relevance vectors across iterations."""

    def __init__(self, tolerance: float = 1e-4) -> None:
        self.tolerance = tolerance

    def has_converged(self, previous: dict[str, float], current: dict[str, float]) -> bool:
        """Return True when max absolute delta is below tolerance."""

        return self.max_delta(previous, current) <= self.tolerance

    def max_delta(self, previous: dict[str, float], current: dict[str, float]) -> float:
        """Return the maximum absolute score delta."""

        node_ids = set(previous).union(current)
        max_delta = 0.0
        for node_id in node_ids:
            delta = abs(previous.get(node_id, 0.0) - current.get(node_id, 0.0))
            max_delta = max(max_delta, delta)
        return max_delta
