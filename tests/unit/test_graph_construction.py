from __future__ import annotations

from dsge.config.schema import GraphConfig
from dsge.core.graph_state import GraphState
from dsge.data.models import ChunkRecord, RetrievalHit
from dsge.embeddings.local import LocalEmbeddingProvider
from dsge.graph.builder import GraphBuilder
from dsge.graph.similarity import SimilarityComputer


def test_graph_builder_creates_nodes_and_edges() -> None:
    hits = [
        RetrievalHit(
            chunk=ChunkRecord(chunk_id="c1", document_id="d1", text="semantic graph exploration"),
            score=0.9,
            source="hybrid",
        ),
        RetrievalHit(
            chunk=ChunkRecord(chunk_id="c2", document_id="d1", text="graph exploration dynamics"),
            score=0.8,
            source="hybrid",
        ),
    ]
    state = GraphState()
    builder = GraphBuilder(
        GraphConfig(semantic_similarity_threshold=0.0, max_semantic_neighbors_per_node=2),
        SimilarityComputer(LocalEmbeddingProvider(dimension=16)),
    )
    added = builder.from_hits(state, hits, query="semantic graph", iteration=0)
    assert len(added) == 2
    assert len(state.nodes) >= 3
    assert len(state.edges) >= 1
