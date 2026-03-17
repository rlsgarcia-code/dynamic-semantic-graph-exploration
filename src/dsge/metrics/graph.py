"""Graph structure metrics."""

from __future__ import annotations

from dsge.core.graph_state import GraphState


class GraphStructureMetrics:
    """Compute basic graph-level diagnostics."""

    def summarize(self, state: GraphState) -> dict[str, float]:
        node_count = len(state.nodes)
        edge_count = len(state.edges)
        density = 0.0
        if node_count > 1:
            density = (2 * edge_count) / (node_count * (node_count - 1))
        return {"nodes": float(node_count), "edges": float(edge_count), "density": density}
