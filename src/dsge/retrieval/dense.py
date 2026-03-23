"""Dense retrieval via embedding cosine similarity."""

from __future__ import annotations

from dsge.data.models import ChunkRecord, RetrievalHit
from dsge.embeddings.base import BaseEmbeddingProvider, cosine_similarity


class DenseRetriever:
    """Minimal dense retriever for prototype experiments."""

    def __init__(self, embeddings: BaseEmbeddingProvider) -> None:
        self.embeddings = embeddings

    def retrieve(self, query: str, chunks: list[ChunkRecord], top_k: int = 5) -> list[RetrievalHit]:
        query_embedding = self.embeddings.embed_text(query)
        scored: list[RetrievalHit] = []
        for chunk in chunks:
            chunk_embedding = self.embeddings.embed_text(chunk.text)
            score = cosine_similarity(query_embedding, chunk_embedding)
            scored.append(
                RetrievalHit(
                    chunk=chunk,
                    score=score,
                    source="dense",
                    dense_score=score,
                    metadata={"query": query},
                )
            )
        scored.sort(key=lambda hit: hit.score, reverse=True)
        return scored[:top_k]
