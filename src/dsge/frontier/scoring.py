"""Frontier scoring utilities."""

from __future__ import annotations

from dsge.core.graph_state import GraphState


class FrontierScorer:
    """Compute utility scores for frontier candidates."""

    def score(self, state: GraphState, frontier_node_ids: list[str]) -> dict[str, float]:
        """Score by relevance regularized by degree."""

        scores: dict[str, float] = {}
        for node_id in frontier_node_ids:
            node = state.nodes.get(node_id)
            if node is None:
                continue
            degree = len(state.neighbors(node_id))
            scores[node_id] = node.relevance / (1.0 + degree)
        return scores
