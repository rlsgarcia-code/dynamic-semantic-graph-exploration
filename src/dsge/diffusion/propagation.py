"""Relevance propagation rules."""

from __future__ import annotations

from dsge.core.graph_state import GraphState


class PropagationEngine:
    """Single-step propagation for node relevance."""

    def __init__(self, alpha: float = 0.8) -> None:
        self.alpha = alpha

    def step(self, state: GraphState) -> dict[str, float]:
        """Diffuse relevance to neighbors and update node values."""

        current = {node_id: node.relevance for node_id, node in state.nodes.items()}
        updated = dict(current)
        for node_id, node in state.nodes.items():
            neighbors = state.neighbors(node_id)
            if not neighbors:
                continue
            neighbor_mean = sum(current.get(neighbor, 0.0) for neighbor in neighbors) / len(neighbors)
            updated[node_id] = (self.alpha * node.relevance) + ((1 - self.alpha) * neighbor_mean)
        for node_id, value in updated.items():
            state.nodes[node_id].relevance = value
        return updated
