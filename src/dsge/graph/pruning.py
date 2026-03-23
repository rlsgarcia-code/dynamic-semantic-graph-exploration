"""Graph pruning utilities."""

from __future__ import annotations

from dsge.core.graph_state import GraphEdge, GraphState


class GraphPruner:
    """Prune edges to cap neighborhood growth."""

    def prune_edges(self, state: GraphState, max_edges_per_node: int) -> GraphState:
        """Keep strongest edges per source node."""

        grouped: dict[str, list[GraphEdge]] = {}
        for edge in state.edges:
            grouped.setdefault(edge.source_id, []).append(edge)
        kept: list[GraphEdge] = []
        for edges in grouped.values():
            ranked = sorted(edges, key=lambda edge: edge.weight, reverse=True)[:max_edges_per_node]
            kept.extend(ranked)
        state.edges = kept
        state.edge_index = set()
        state.adjacency = {}
        for node_id in state.nodes:
            state.adjacency[node_id] = set()
        for edge in kept:
            left, right = sorted([edge.source_id, edge.target_id])
            state.edge_index.add((left, right, edge.edge_type.value))
            state.adjacency[edge.source_id].add(edge.target_id)
            state.adjacency[edge.target_id].add(edge.source_id)
        return state
