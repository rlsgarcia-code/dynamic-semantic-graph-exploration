"""Merge/coarsening metrics."""

from __future__ import annotations


class MergeMetrics:
    """Simple merge effectiveness interface."""

    def summarize(self, before_nodes: int, after_nodes: int) -> dict[str, float]:
        reduced = max(0, before_nodes - after_nodes)
        ratio = (reduced / before_nodes) if before_nodes else 0.0
        return {"nodes_reduced": float(reduced), "reduction_ratio": ratio}
