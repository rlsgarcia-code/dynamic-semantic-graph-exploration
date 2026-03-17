"""Similarity computation for graph construction."""

from __future__ import annotations

from dsge.embeddings.base import BaseEmbeddingProvider, cosine_similarity


class SimilarityComputer:
    """Compute semantic similarity among texts."""

    def __init__(self, embeddings: BaseEmbeddingProvider) -> None:
        self.embeddings = embeddings

    def text_similarity(self, left: str, right: str) -> float:
        """Compute cosine similarity between two texts."""

        left_vec = self.embeddings.embed_text(left)
        right_vec = self.embeddings.embed_text(right)
        return cosine_similarity(left_vec, right_vec)
