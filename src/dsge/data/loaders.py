"""Local dataset loading for text, JSON, and directory inputs."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from dsge.data.models import DocumentRecord


def _coerce_document(item: dict[str, Any], default_id: str) -> DocumentRecord:
    text = str(item.get("text", "")).strip()
    return DocumentRecord(
        document_id=str(item.get("document_id", default_id)),
        text=text,
        title=str(item.get("title", "")),
        metadata=dict(item.get("metadata", {})) if isinstance(item.get("metadata", {}), dict) else {},
    )


class DatasetLoader:
    """Load a small local document collection for DSGE runs."""

    def load_documents(self, path: str | Path) -> list[DocumentRecord]:
        source = Path(path)
        if source.is_dir():
            return self._load_directory(source)
        suffix = source.suffix.lower()
        if suffix == ".json":
            return self._load_json(source)
        if suffix == ".jsonl":
            return self._load_jsonl(source)
        if suffix in {".txt", ".md"}:
            return [self._load_text_file(source)]
        raise ValueError(
            f"Unsupported input path '{source}'. Use a directory, .json, .jsonl, .txt, or .md file."
        )

    def _load_directory(self, path: Path) -> list[DocumentRecord]:
        documents: list[DocumentRecord] = []
        for file_path in sorted(path.rglob("*")):
            if not file_path.is_file() or file_path.suffix.lower() not in {".txt", ".md"}:
                continue
            documents.append(self._load_text_file(file_path))
        if not documents:
            raise ValueError(f"No .txt or .md documents found under '{path}'.")
        return documents

    def _load_text_file(self, path: Path) -> DocumentRecord:
        return DocumentRecord(
            document_id=path.stem,
            text=path.read_text(encoding="utf-8"),
            title=path.stem.replace("_", " "),
            metadata={"source_path": str(path)},
        )

    def _load_json(self, path: Path) -> list[DocumentRecord]:
        payload = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(payload, dict):
            raw_documents = payload.get("documents", [])
        else:
            raw_documents = payload
        if not isinstance(raw_documents, list):
            raise ValueError(f"JSON dataset '{path}' must contain a list of documents.")
        documents = [
            _coerce_document(item, default_id=f"doc-{index}")
            for index, item in enumerate(raw_documents)
            if isinstance(item, dict)
        ]
        if not documents:
            raise ValueError(f"JSON dataset '{path}' did not yield any documents.")
        return documents

    def _load_jsonl(self, path: Path) -> list[DocumentRecord]:
        documents: list[DocumentRecord] = []
        for index, line in enumerate(path.read_text(encoding="utf-8").splitlines()):
            stripped = line.strip()
            if not stripped:
                continue
            payload = json.loads(stripped)
            if not isinstance(payload, dict):
                continue
            documents.append(_coerce_document(payload, default_id=f"doc-{index}"))
        if not documents:
            raise ValueError(f"JSONL dataset '{path}' did not yield any documents.")
        return documents
