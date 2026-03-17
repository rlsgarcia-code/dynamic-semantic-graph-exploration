"""Synthesis-node construction and graph insertion."""

from __future__ import annotations

from dsge.core.edge_types import EdgeType
from dsge.core.graph_state import GraphEdge, GraphNode, GraphState
from dsge.core.node_types import NodeType


class SynthesisNodeBuilder:
    """Insert synthesis nodes linked to evidence nodes."""

    def add_synthesis_node(
        self,
        state: GraphState,
        synthesis_id: str,
        summary: str,
        evidence_ids: list[str],
    ) -> None:
        """Create a synthesis node and hierarchical edges."""

        if not summary.strip():
            return
        state.add_node(
            GraphNode(node_id=synthesis_id, node_type=NodeType.SYNTHESIS, text=summary, relevance=0.0)
        )
        for evidence_id in evidence_ids:
            if evidence_id not in state.nodes:
                continue
            state.add_edge(
                GraphEdge(
                    source_id=evidence_id,
                    target_id=synthesis_id,
                    edge_type=EdgeType.HIERARCHICAL,
                    weight=1.0,
                )
            )
