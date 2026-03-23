"""Compression stage for growth control."""

from __future__ import annotations

from dsge.config.schema import CoarseningConfig
from dsge.core.graph_state import GraphState
from dsge.core.node_types import NodeType


class GraphCompressor:
    """Limit total node count by keeping most relevant nodes."""

    def __init__(self, config: CoarseningConfig) -> None:
        self.config = config

    def compress(self, state: GraphState) -> list[str]:
        if len(state.nodes) <= self.config.max_total_nodes:
            return []
        ranked = sorted(
            state.nodes.values(),
            key=lambda node: (
                node.node_type != NodeType.QUERY,
                node.node_type != NodeType.SYNTHESIS,
                -node.relevance,
            ),
        )
        keep_ids = {node.node_id for node in ranked[: self.config.max_total_nodes]}
        chunk_keep = [
            node_id
            for node_id, node in state.nodes.items()
            if node.node_type == NodeType.RAW_CHUNK and node_id in keep_ids
        ]
        if len(chunk_keep) < self.config.min_preserved_chunk_nodes:
            chunk_nodes = sorted(
                [node for node in state.nodes.values() if node.node_type == NodeType.RAW_CHUNK],
                key=lambda node: node.relevance,
                reverse=True,
            )
            for node in chunk_nodes[: self.config.min_preserved_chunk_nodes]:
                keep_ids.add(node.node_id)
        removed_ids = [node_id for node_id in state.nodes if node_id not in keep_ids]
        state.nodes = {node_id: node for node_id, node in state.nodes.items() if node_id in keep_ids}
        state.edges = [
            edge
            for edge in state.edges
            if edge.source_id in keep_ids and edge.target_id in keep_ids
        ]
        state.adjacency = {node_id: set() for node_id in keep_ids}
        state.edge_index = set()
        for edge in state.edges:
            left, right = sorted([edge.source_id, edge.target_id])
            state.edge_index.add((left, right, edge.edge_type.value))
            state.adjacency[edge.source_id].add(edge.target_id)
            state.adjacency[edge.target_id].add(edge.source_id)
        return removed_ids
