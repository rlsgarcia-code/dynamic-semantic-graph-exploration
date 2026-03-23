"""CLI command for graph-only build."""

from __future__ import annotations

import json

from dsge.cli.run_experiment import load_config, load_documents
from dsge.core.controller import DSGEController


def build_graph(
    query: str,
    input_path: str | None = None,
    texts: list[str] | None = None,
    config_path: str | None = None,
    output_dir: str | None = None,
) -> dict[str, object]:
    """Build a graph from provided texts/documents and return counts."""

    config = load_config(config_path)
    documents = load_documents(input_path=input_path, texts=texts)
    result = DSGEController(config=config).run(query=query, documents=documents, output_dir=output_dir)
    return {"run_id": result.run_id, "nodes": len(result.state.nodes), "edges": len(result.state.edges), "output_dir": result.output_dir}


def main() -> None:
    payload = build_graph("default query", texts=["Example text one", "Example text two"])
    print(json.dumps(payload))
