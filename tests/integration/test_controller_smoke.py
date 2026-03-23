from __future__ import annotations

from dsge.config.defaults import default_config
from dsge.config.schema import Backend
from dsge.core.controller import DSGEController
from dsge.data.models import DocumentRecord


def test_controller_smoke_run(monkeypatch) -> None:
    monkeypatch.setattr("dsge.llm.base.is_ollama_reachable", lambda _: False)
    monkeypatch.setattr("dsge.embeddings.base.is_ollama_embedding_reachable", lambda _: False)

    config = default_config()
    config.llm.backend = Backend.AUTO
    config.embeddings.backend = Backend.AUTO
    config.controller.max_iterations = 3
    config.run.persist_artifacts = False

    controller = DSGEController(config=config)
    documents = [
        DocumentRecord(document_id="d1", text="DSGE builds dynamic semantic graphs for iterative reasoning.\n\nIt grows context over iterations.", title="DSGE"),
        DocumentRecord(document_id="d2", text="Frontier detection selects nodes for expansion under budget.\n\nDiffusion helps surface useful evidence.", title="Frontiers"),
        DocumentRecord(document_id="d3", text="Synthesis nodes summarize local evidence clusters.\n\nCoarsening keeps the graph tractable.", title="Synthesis"),
    ]
    result = controller.run(query="What does DSGE do?", documents=documents)

    assert len(result.state.nodes) > 0
    assert len(result.state.edges) > 0
    assert isinstance(result.answer, str) and result.answer
    assert len(result.records) >= 2
    assert any(record.frontiers > 0 for record in result.records)
    assert any(record.graph_nodes > 1 for record in result.records)
