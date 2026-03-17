"""Frontier node detection from relevance/degree signals."""

from __future__ import annotations

from dsge.core.graph_state import GraphState


class FrontierDetector:
    """Detect nodes likely to expand novel context."""

    def detect(self, state: GraphState, min_relevance: float = 0.1) -> list[str]:
        """Return node ids with high relevance but sparse local degree."""

        frontier: list[str] = []
        for node_id, node in state.nodes.items():
            degree = len(state.neighbors(node_id))
            if node.relevance >= min_relevance and degree <= 2:
                frontier.append(node_id)
        return frontier
