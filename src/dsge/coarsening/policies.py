"""Coarsening policies for merge/compression decisions."""

from __future__ import annotations

from dsge.core.graph_state import GraphNode


class CoarseningPolicy:
    """Minimal policy driven by relevance threshold."""

    def __init__(self, min_relevance: float = 0.02) -> None:
        self.min_relevance = min_relevance

    def should_remove(self, node: GraphNode) -> bool:
        return node.relevance < self.min_relevance
