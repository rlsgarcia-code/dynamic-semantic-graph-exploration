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
    config.controller.max_iterations = 2

    controller = DSGEController(config=config)
    documents = [
        DocumentRecord(document_id="d1", text="DSGE builds dynamic semantic graphs for iterative reasoning."),
        DocumentRecord(document_id="d2", text="Frontier detection selects nodes for expansion under budget."),
    ]
    state, answer, records = controller.run(query="What does DSGE do?", documents=documents)

    assert len(state.nodes) > 0
    assert isinstance(answer, str) and answer
    assert len(records) == 2
