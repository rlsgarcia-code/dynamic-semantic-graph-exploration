from __future__ import annotations

from dsge.config.defaults import default_config
from dsge.config.schema import Backend
from dsge.core.controller import DSGEController
from dsge.data.models import DocumentRecord
from dsge.utils.io import ArtifactIO


def test_persisted_snapshot_contains_visualization_contract(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr("dsge.llm.base.is_ollama_reachable", lambda _: False)
    monkeypatch.setattr("dsge.embeddings.base.is_ollama_embedding_reachable", lambda _: False)

    config = default_config()
    config.llm.backend = Backend.AUTO
    config.embeddings.backend = Backend.AUTO
    config.run.output_dir = str(tmp_path)
    config.run.persist_artifacts = True
    config.run.persist_snapshots = True

    result = DSGEController(config=config).run(
        query="What does DSGE preserve?",
        documents=[
            DocumentRecord(document_id="doc-1", text="DSGE preserves provenance and iteration metadata."),
            DocumentRecord(document_id="doc-2", text="Visualization uses saved snapshots for replay."),
        ],
    )

    snapshot = ArtifactIO().read_json(tmp_path / result.run_id / "snapshot-00.json")
    assert snapshot["schema_version"] == "dsge.snapshot.v2"
    assert snapshot["stage"] == "iteration_complete"
    assert "events" in snapshot
    assert "metrics" in snapshot
    assert "graph" in snapshot
    assert "nodes" in snapshot["graph"]
    assert "edges" in snapshot["graph"]
    assert "is_new" in snapshot["graph"]["nodes"][0]
