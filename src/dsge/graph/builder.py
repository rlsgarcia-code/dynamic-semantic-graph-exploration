"""Graph construction from retrieval hits."""

from __future__ import annotations

from collections import defaultdict

from dsge.config.schema import GraphConfig
from dsge.core.edge_types import EdgeType
from dsge.core.graph_state import GraphEdge, GraphNode, GraphState
from dsge.core.node_types import NodeType
from dsge.data.models import RetrievalHit
from dsge.graph.similarity import SimilarityComputer


class GraphBuilder:
    """Build or update graph nodes/edges from retrieval results."""

    def __init__(self, config: GraphConfig, similarity: SimilarityComputer) -> None:
        self.config = config
        self.similarity = similarity

    def ensure_query_node(self, state: GraphState, query: str, iteration: int) -> str:
        """Insert a query anchor node once per run."""

        query_id = "query::root"
        state.add_node(
            GraphNode(
                node_id=query_id,
                node_type=NodeType.QUERY,
                text=query,
                relevance=1.0,
                seed_relevance=1.0,
                created_iteration=iteration,
                embedding=self.similarity.embedding_for(query),
                metadata={"role": "query_anchor"},
            )
        )
        return query_id

    def from_hits(self, state: GraphState, hits: list[RetrievalHit], query: str, iteration: int) -> list[str]:
        """Insert chunk nodes, query links, semantic edges, and structural edges."""

        added_ids: list[str] = []
        query_id = self.ensure_query_node(state, query, iteration)
        for hit in hits:
            previous_relevance = state.nodes[hit.chunk.chunk_id].relevance if hit.chunk.chunk_id in state.nodes else 0.0
            node = GraphNode(
                node_id=hit.chunk.chunk_id,
                node_type=NodeType.RAW_CHUNK,
                text=hit.chunk.text,
                relevance=max(hit.score, previous_relevance),
                seed_relevance=max(hit.score, previous_relevance),
                embedding=self.similarity.embedding_for(hit.chunk.text),
                created_iteration=iteration,
                metadata={"document_id": hit.chunk.document_id, "source": hit.source},
            )
            if hit.chunk.chunk_id not in state.nodes:
                added_ids.append(hit.chunk.chunk_id)
            node.metadata.update(
                {
                    "position": hit.chunk.position,
                    "title": hit.chunk.title,
                    "start_word": hit.chunk.start_word,
                    "end_word": hit.chunk.end_word,
                    "retrieval_score": hit.score,
                    "dense_score": hit.dense_score,
                    "lexical_score": hit.lexical_score,
                    **hit.chunk.metadata,
                }
            )
            state.add_node(node)
            state.add_edge(
                GraphEdge(
                    source_id=query_id,
                    target_id=hit.chunk.chunk_id,
                    edge_type=EdgeType.PROVENANCE,
                    weight=max(hit.score, self.config.query_similarity_threshold),
                    created_iteration=iteration,
                    metadata={"relation": "retrieved_for_query", "source": hit.source},
                )
            )

        ids = [node_id for node_id, node in state.nodes.items() if node.node_type != NodeType.QUERY]
        for idx, left_id in enumerate(ids):
            left = state.nodes[left_id]
            similarities: list[tuple[float, str]] = []
            for right_id in ids[idx + 1 :]:
                right = state.nodes[right_id]
                score = self.similarity.text_similarity(left.text, right.text)
                if score < self.config.semantic_similarity_threshold:
                    continue
                similarities.append((score, right_id))
            for score, right_id in sorted(similarities, reverse=True)[: self.config.max_semantic_neighbors_per_node]:
                state.add_edge(
                    GraphEdge(
                        source_id=left_id,
                        target_id=right_id,
                        edge_type=EdgeType.SEMANTIC,
                        weight=score,
                        created_iteration=iteration,
                        metadata={"relation": "semantic_similarity"},
                    )
                )

        by_document: dict[str, list[GraphNode]] = defaultdict(list)
        for node in state.nodes.values():
            if node.node_type != NodeType.RAW_CHUNK:
                continue
            document_id = str(node.metadata.get("document_id", ""))
            if document_id:
                by_document[document_id].append(node)
        for nodes in by_document.values():
            ordered = sorted(nodes, key=lambda node: int(node.metadata.get("position", 0)))
            for left, right in zip(ordered, ordered[1:]):
                state.add_edge(
                    GraphEdge(
                        source_id=left.node_id,
                        target_id=right.node_id,
                        edge_type=EdgeType.STRUCTURAL,
                        weight=1.0,
                        created_iteration=iteration,
                        metadata={"relation": "same_document_adjacent"},
                    )
                )
        return added_ids
