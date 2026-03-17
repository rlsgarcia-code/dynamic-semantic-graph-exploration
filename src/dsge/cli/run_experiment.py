"""CLI command for end-to-end experiment run."""

from __future__ import annotations

import json

from dsge.core.controller import DSGEController
from dsge.data.models import DocumentRecord


def run_experiment(query: str, texts: list[str]) -> dict[str, object]:
    """Run prototype pipeline and return compact JSON-friendly payload."""

    docs = [DocumentRecord(document_id=f"doc-{idx}", text=text) for idx, text in enumerate(texts)]
    state, answer, records = DSGEController().run(query=query, documents=docs)
    return {
        "answer": answer,
        "iterations": len(records),
        "nodes": len(state.nodes),
        "edges": len(state.edges),
    }


def main() -> None:
    payload = run_experiment("What is DSGE?", ["DSGE builds a dynamic semantic graph."])
    print(json.dumps(payload))
