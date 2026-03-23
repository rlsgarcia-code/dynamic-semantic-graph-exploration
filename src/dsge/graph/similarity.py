"""Similarity computation for graph construction."""

from __future__ import annotations

from collections import defaultdict

from dsge.embeddings.base import BaseEmbeddingProvider, cosine_similarity


class SimilarityComputer:
    """Compute semantic similarity among texts."""

    def __init__(self, embeddings: BaseEmbeddingProvider) -> None:
        self.embeddings = embeddings
        self._cache: dict[str, list[float]] = {}

    def embedding_for(self, text: str) -> list[float]:
        """Return cached embedding for repeated similarity calls."""

        if text not in self._cache:
            self._cache[text] = self.embeddings.embed_text(text)
        return self._cache[text]

    def text_similarity(self, left: str, right: str) -> float:
        """Compute cosine similarity between two texts."""

        left_vec = self.embedding_for(left)
        right_vec = self.embedding_for(right)
        return cosine_similarity(left_vec, right_vec)
