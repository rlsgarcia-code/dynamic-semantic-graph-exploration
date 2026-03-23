from __future__ import annotations

from dsge.config.defaults import default_config
from dsge.config.schema import Backend
from dsge.core.controller import DSGEController
from dsge.data.models import DocumentRecord


def test_controller_persists_structured_run_artifacts(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr("dsge.llm.base.is_ollama_reachable", lambda _: False)
    monkeypatch.setattr("dsge.embeddings.base.is_ollama_embedding_reachable", lambda _: False)

    config = default_config()
    config.llm.backend = Backend.AUTO
    config.embeddings.backend = Backend.AUTO
    config.run.output_dir = str(tmp_path)
    config.run.persist_artifacts = True
    config.run.persist_snapshots = True

    result = DSGEController(config=config).run(
        query="How does DSGE evolve context?",
        documents=[
            DocumentRecord(document_id="doc-1", text="DSGE starts with retrieval and builds a semantic graph."),
            DocumentRecord(document_id="doc-2", text="Diffusion and frontier detection guide expansion."),
        ],
    )

    assert result.output_dir is not None
    output_dir = tmp_path / result.run_id
    assert output_dir.exists()
    assert (output_dir / "config.json").exists()
    assert (output_dir / "records.json").exists()
    assert (output_dir / "result.json").exists()
    assert any(path.name.startswith("snapshot-") for path in output_dir.iterdir())
