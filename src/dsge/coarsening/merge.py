"""Merge helpers for coarsening."""

from __future__ import annotations

from dsge.core.graph_state import GraphState


class GraphMerger:
    """Remove low-value isolated nodes."""

    def merge_isolated(self, state: GraphState, removable_ids: set[str]) -> GraphState:
        for node_id in list(removable_ids):
            if state.neighbors(node_id):
                continue
            state.nodes.pop(node_id, None)
            state.adjacency.pop(node_id, None)
        return state
