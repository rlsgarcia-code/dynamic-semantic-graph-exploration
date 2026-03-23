"""Frontier scoring utilities."""

from __future__ import annotations

from dsge.config.schema import FrontierConfig
from dsge.core.graph_state import GraphState


class FrontierScorer:
    """Compute utility scores for frontier candidates."""

    def __init__(self, config: FrontierConfig) -> None:
        self.config = config

    def score(self, state: GraphState, frontier_node_ids: list[str]) -> dict[str, float]:
        """Score by relevance regularized by degree."""

        scores: dict[str, float] = {}
        for node_id in frontier_node_ids:
            node = state.nodes.get(node_id)
            if node is None:
                continue
            degree = len(state.neighbors(node_id))
            novelty = 1.0 / (1.0 + degree)
            seed_bonus = 0.1 * node.seed_relevance
            scores[node_id] = (
                ((1.0 - self.config.novelty_weight) * node.relevance)
                + (self.config.novelty_weight * novelty)
                + seed_bonus
            )
        return scores
