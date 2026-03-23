"""Relevance propagation rules."""

from __future__ import annotations

from dsge.core.graph_state import GraphState


class PropagationEngine:
    """Single-step propagation for node relevance."""

    def __init__(self, alpha: float = 0.8) -> None:
        self.alpha = alpha

    def step(self, state: GraphState) -> dict[str, float]:
        """Diffuse relevance using a restart-style update."""

        current = {node_id: node.relevance for node_id, node in state.nodes.items()}
        seeds = {node_id: max(node.seed_relevance, 0.0) for node_id, node in state.nodes.items()}
        updated = dict(current)
        out_degree = {node_id: max(1, len(state.neighbors(node_id))) for node_id in state.nodes}
        for node_id, node in state.nodes.items():
            incoming = 0.0
            for neighbor in state.neighbors(node_id):
                incoming += current.get(neighbor, 0.0) / out_degree.get(neighbor, 1)
            updated[node_id] = ((1.0 - self.alpha) * seeds.get(node_id, 0.0)) + (self.alpha * incoming)
        for node_id, value in updated.items():
            state.nodes[node_id].relevance = value
        return updated
