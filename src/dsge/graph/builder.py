"""Graph construction from retrieval hits."""

from __future__ import annotations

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

    def from_hits(self, state: GraphState, hits: list[RetrievalHit]) -> GraphState:
        """Insert chunk nodes and semantic edges.

        TODO(paper-stage): add richer provenance edges per iteration.
        """

        for hit in hits:
            previous_relevance = state.nodes[hit.chunk.chunk_id].relevance if hit.chunk.chunk_id in state.nodes else 0.0
            node = GraphNode(
                node_id=hit.chunk.chunk_id,
                node_type=NodeType.CHUNK,
                text=hit.chunk.text,
                relevance=max(hit.score, previous_relevance),
                metadata={"document_id": hit.chunk.document_id, "source": hit.source},
            )
            state.add_node(node)

        ids = list(state.nodes)
        for idx, left_id in enumerate(ids):
            left = state.nodes[left_id]
            created = 0
            for right_id in ids[idx + 1 :]:
                right = state.nodes[right_id]
                score = self.similarity.text_similarity(left.text, right.text)
                if score < self.config.similarity_threshold:
                    continue
                if created >= self.config.max_neighbors_per_node:
                    break
                state.add_edge(
                    GraphEdge(
                        source_id=left_id,
                        target_id=right_id,
                        edge_type=EdgeType.SEMANTIC,
                        weight=score,
                    )
                )
                created += 1
        return state
