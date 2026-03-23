"""Hybrid retrieval fusing dense and lexical scores."""

from __future__ import annotations

from dsge.config.schema import RetrievalConfig
from dsge.data.models import ChunkRecord, RetrievalHit
from dsge.retrieval.dense import DenseRetriever
from dsge.retrieval.lexical import LexicalRetriever


class HybridRetriever:
    """Combine dense and lexical signals with weighted fusion."""

    def __init__(self, dense: DenseRetriever, lexical: LexicalRetriever, config: RetrievalConfig) -> None:
        self.dense = dense
        self.lexical = lexical
        self.config = config

    def retrieve(self, query: str, chunks: list[ChunkRecord], top_k: int | None = None) -> list[RetrievalHit]:
        k = top_k or self.config.top_k
        dense_hits = {hit.chunk.chunk_id: hit for hit in self.dense.retrieve(query, chunks, top_k=k * 2)}
        lexical_hits = {hit.chunk.chunk_id: hit for hit in self.lexical.retrieve(query, chunks, top_k=k * 2)}
        ids = set(dense_hits).union(lexical_hits)
        merged: list[RetrievalHit] = []
        for chunk_id in ids:
            dense_score = dense_hits.get(
                chunk_id,
                RetrievalHit(chunk=lexical_hits[chunk_id].chunk, score=0.0, source="dense"),
            ).score if chunk_id in lexical_hits else dense_hits[chunk_id].score
            lexical_score = lexical_hits.get(
                chunk_id,
                RetrievalHit(chunk=dense_hits[chunk_id].chunk, score=0.0, source="lexical"),
            ).score if chunk_id in dense_hits else lexical_hits[chunk_id].score
            chunk = dense_hits.get(chunk_id, lexical_hits[chunk_id]).chunk
            score = (self.config.dense_weight * dense_score) + (self.config.lexical_weight * lexical_score)
            merged.append(
                RetrievalHit(
                    chunk=chunk,
                    score=score,
                    source="hybrid",
                    dense_score=dense_score,
                    lexical_score=lexical_score,
                    metadata={"query": query},
                )
            )
        merged.sort(key=lambda hit: hit.score, reverse=True)
        floor = self.config.min_score
        filtered = [hit for hit in merged if hit.score >= floor]
        if filtered:
            return filtered[:k]
        return merged[: min(k, len(merged))]
