"""Adjacency helpers for graph updates."""

from __future__ import annotations

from dsge.core.graph_state import GraphState


class AdjacencyManager:
    """Provide adjacency-derived utilities."""

    def degree(self, state: GraphState, node_id: str) -> int:
        return len(state.neighbors(node_id))

    def has_edge(self, state: GraphState, source_id: str, target_id: str) -> bool:
        return target_id in state.neighbors(source_id)

    def shared_neighbors(self, state: GraphState, source_id: str, target_id: str) -> set[str]:
        return state.neighbors(source_id).intersection(state.neighbors(target_id))
