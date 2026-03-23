"""Lexical retrieval using token overlap."""

from __future__ import annotations

from dsge.data.models import ChunkRecord, RetrievalHit


def _tokenize(text: str) -> set[str]:
    return {token for token in text.lower().split() if token}


class LexicalRetriever:
    """Sparse overlap-based retriever."""

    def retrieve(self, query: str, chunks: list[ChunkRecord], top_k: int = 5) -> list[RetrievalHit]:
        query_tokens = _tokenize(query)
        scored: list[RetrievalHit] = []
        for chunk in chunks:
            chunk_tokens = _tokenize(chunk.text)
            overlap = len(query_tokens.intersection(chunk_tokens))
            denom = max(1, len(query_tokens.union(chunk_tokens)))
            score = overlap / denom
            scored.append(
                RetrievalHit(
                    chunk=chunk,
                    score=score,
                    source="lexical",
                    lexical_score=score,
                    metadata={"overlap": overlap},
                )
            )
        scored.sort(key=lambda hit: hit.score, reverse=True)
        return scored[:top_k]
