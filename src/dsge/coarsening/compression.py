"""Compression stage for growth control."""

from __future__ import annotations

from dsge.core.graph_state import GraphState


class GraphCompressor:
    """Limit total node count by keeping most relevant nodes."""

    def compress(self, state: GraphState, max_nodes: int) -> GraphState:
        if len(state.nodes) <= max_nodes:
            return state
        ranked = sorted(state.nodes.values(), key=lambda node: node.relevance, reverse=True)
        keep_ids = {node.node_id for node in ranked[:max_nodes]}
        state.nodes = {node_id: node for node_id, node in state.nodes.items() if node_id in keep_ids}
        state.edges = [
            edge
            for edge in state.edges
            if edge.source_id in keep_ids and edge.target_id in keep_ids
        ]
        state.adjacency = {node_id: set() for node_id in keep_ids}
        for edge in state.edges:
            state.adjacency[edge.source_id].add(edge.target_id)
            state.adjacency[edge.target_id].add(edge.source_id)
        return state
