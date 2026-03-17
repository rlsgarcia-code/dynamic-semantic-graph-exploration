"""CLI command for graph-only build."""

from __future__ import annotations

import json

from dsge.core.controller import DSGEController
from dsge.data.models import DocumentRecord


def build_graph(query: str, texts: list[str]) -> dict[str, int]:
    """Build a graph from provided texts and return counts."""

    docs = [DocumentRecord(document_id=f"doc-{idx}", text=text) for idx, text in enumerate(texts)]
    state, _, _ = DSGEController().run(query=query, documents=docs)
    return {"nodes": len(state.nodes), "edges": len(state.edges)}


def main() -> None:
    payload = build_graph("default query", ["Example text one", "Example text two"])
    print(json.dumps(payload))
