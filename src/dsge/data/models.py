"""Typed data contracts for corpus ingestion and retrieval.

Paper SSOT mapping:
- Methods: chunk evidence nodes and provenance-ready metadata.
TODO(paper-stage): enrich with dataset/source-specific metadata schema.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(slots=True)
class DocumentRecord:
    """Raw document used as source for chunk nodes."""

    document_id: str
    text: str
    metadata: dict[str, str] = field(default_factory=dict)


@dataclass(slots=True)
class ChunkRecord:
    """Atomic retrieval unit mapped to chunk nodes in the graph."""

    chunk_id: str
    document_id: str
    text: str
    position: int = 0
    metadata: dict[str, str] = field(default_factory=dict)


@dataclass(slots=True)
class RetrievalHit:
    """Retrieval output used by graph-builder and diffusion seeding."""

    chunk: ChunkRecord
    score: float
    source: str
