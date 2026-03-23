"""Typed data contracts for corpus ingestion, retrieval, and runs."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class DocumentRecord:
    """Raw document used as source for chunk nodes."""

    document_id: str
    text: str
    title: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class QueryRecord:
    """Query used to drive a DSGE run."""

    text: str
    query_id: str = "query"
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class ChunkRecord:
    """Atomic retrieval unit mapped to chunk nodes in the graph."""

    chunk_id: str
    document_id: str
    text: str
    title: str = ""
    position: int = 0
    start_word: int = 0
    end_word: int = 0
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class RetrievalHit:
    """Retrieval output used by graph-builder and diffusion seeding."""

    chunk: ChunkRecord
    score: float
    source: str
    dense_score: float = 0.0
    lexical_score: float = 0.0
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class DatasetRecord:
    """Minimal dataset metadata used by local runs."""

    name: str
    documents: list[DocumentRecord]
    metadata: dict[str, Any] = field(default_factory=dict)
