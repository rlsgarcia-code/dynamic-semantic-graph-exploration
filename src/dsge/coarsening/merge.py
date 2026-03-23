"""Merge helpers for coarsening."""

from __future__ import annotations

from dsge.config.schema import CoarseningConfig
from dsge.core.graph_state import GraphState
from dsge.core.node_types import NodeType
from dsge.graph.similarity import SimilarityComputer


class GraphMerger:
    """Merge very similar chunk nodes while preserving provenance."""

    def __init__(self, config: CoarseningConfig, similarity: SimilarityComputer) -> None:
        self.config = config
        self.similarity = similarity

    def merge_similar_chunks(self, state: GraphState) -> list[str]:
        merged_ids: list[str] = []
        chunk_nodes = [node for node in state.nodes.values() if node.node_type == NodeType.RAW_CHUNK]
        for idx, left in enumerate(chunk_nodes):
            if left.node_id not in state.nodes:
                continue
            for right in chunk_nodes[idx + 1 :]:
                if right.node_id not in state.nodes:
                    continue
                if left.metadata.get("document_id") != right.metadata.get("document_id"):
                    continue
                similarity = self.similarity.text_similarity(left.text, right.text)
                if similarity < self.config.merge_similarity_threshold:
                    continue
                left.relevance = max(left.relevance, right.relevance)
                merged_from = list(left.metadata.get("merged_from", []))
                merged_from.append(right.node_id)
                left.metadata["merged_from"] = merged_from
                state.nodes.pop(right.node_id, None)
                state.adjacency.pop(right.node_id, None)
                merged_ids.append(right.node_id)
        if merged_ids:
            state.edges = [
                edge
                for edge in state.edges
                if edge.source_id not in merged_ids and edge.target_id not in merged_ids
            ]
            state.edge_index = set()
            state.adjacency = {node_id: set() for node_id in state.nodes}
            for edge in state.edges:
                left, right = sorted([edge.source_id, edge.target_id])
                state.edge_index.add((left, right, edge.edge_type.value))
                state.adjacency[edge.source_id].add(edge.target_id)
                state.adjacency[edge.target_id].add(edge.source_id)
        return merged_ids
