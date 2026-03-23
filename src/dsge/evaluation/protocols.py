"""Experiment protocol definitions and loaders."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from dsge.data.models import DocumentRecord


@dataclass(slots=True)
class EvaluationCase:
    """One query/evaluation unit inside a protocol."""

    query_id: str
    query: str
    relevant_document_ids: list[str] = field(default_factory=list)
    keywords: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class EvaluationProtocol:
    """Protocol metadata and benchmark data for reproducible runs."""

    name: str
    dataset: str
    seed: int
    documents: list[DocumentRecord]
    cases: list[EvaluationCase]
    metadata: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_json(cls, path: str | Path) -> "EvaluationProtocol":
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        documents = [
            DocumentRecord(
                document_id=str(item["document_id"]),
                text=str(item["text"]),
                title=str(item.get("title", "")),
                metadata=dict(item.get("metadata", {})),
            )
            for item in payload.get("documents", [])
        ]
        cases = [
            EvaluationCase(
                query_id=str(item["query_id"]),
                query=str(item["query"]),
                relevant_document_ids=list(item.get("relevant_document_ids", [])),
                keywords=list(item.get("keywords", [])),
                metadata=dict(item.get("metadata", {})),
            )
            for item in payload.get("cases", [])
        ]
        return cls(
            name=str(payload.get("name", Path(path).stem)),
            dataset=str(payload.get("dataset", "local_protocol")),
            seed=int(payload.get("seed", 7)),
            documents=documents,
            cases=cases,
            metadata=dict(payload.get("metadata", {})),
        )
