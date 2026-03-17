"""Retrieval interfaces and shared helpers."""

from __future__ import annotations

from typing import Protocol

from dsge.data.models import ChunkRecord, RetrievalHit


class BaseRetriever(Protocol):
    """Contract for retrieval strategies."""

    def retrieve(self, query: str, chunks: list[ChunkRecord], top_k: int = 5) -> list[RetrievalHit]:
        """Return ranked retrieval hits."""
