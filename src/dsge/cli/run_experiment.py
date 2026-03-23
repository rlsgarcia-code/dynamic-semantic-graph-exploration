"""CLI command for end-to-end experiment run."""

from __future__ import annotations

import json
from pathlib import Path

from dsge.config.defaults import apply_overrides, default_config
from dsge.config.schema import DSGEConfig
from dsge.core.controller import DSGEController
from dsge.data.loaders import DatasetLoader
from dsge.data.models import DocumentRecord


def load_config(path: str | None) -> DSGEConfig:
    """Load optional JSON config overrides."""

    config = default_config()
    if not path:
        return config
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("Config override file must contain a JSON object.")
    return apply_overrides(config, payload)


def load_documents(input_path: str | None = None, texts: list[str] | None = None) -> list[DocumentRecord]:
    """Load documents from a local path or inline text arguments."""

    if input_path:
        return DatasetLoader().load_documents(input_path)
    inline_texts = texts or []
    return [DocumentRecord(document_id=f"doc-{idx}", text=text, title=f"Document {idx}") for idx, text in enumerate(inline_texts)]


def run_experiment(
    query: str,
    documents: list[DocumentRecord],
    config: DSGEConfig | None = None,
    output_dir: str | None = None,
) -> dict[str, object]:
    """Run the Phase 1 pipeline and return compact JSON-friendly payload."""

    result = DSGEController(config=config).run(query=query, documents=documents, output_dir=output_dir)
    return {
        "run_id": result.run_id,
        "answer": result.answer,
        "iterations": len(result.records),
        "nodes": len(result.state.nodes),
        "edges": len(result.state.edges),
        "output_dir": result.output_dir,
    }


def main() -> None:
    documents = load_documents(texts=["DSGE builds a dynamic semantic graph."])
    payload = run_experiment("What is DSGE?", documents)
    print(json.dumps(payload))
