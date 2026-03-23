from __future__ import annotations

from dsge.config.defaults import default_config
from dsge.config.schema import Backend
from dsge.core.controller import DSGEController
from dsge.data.models import DocumentRecord
from dsge.viz.dashboard import ReplayDashboard
from dsge.viz.replay import load_replay_run


def test_replay_loader_and_dashboard_export(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr("dsge.llm.base.is_ollama_reachable", lambda _: False)
    monkeypatch.setattr("dsge.embeddings.base.is_ollama_embedding_reachable", lambda _: False)

    config = default_config()
    config.llm.backend = Backend.AUTO
    config.embeddings.backend = Backend.AUTO
    config.run.output_dir = str(tmp_path)
    config.run.persist_artifacts = True
    config.run.persist_snapshots = True

    result = DSGEController(config=config).run(
        query="How does DSGE evolve?",
        documents=[
            DocumentRecord(document_id="doc-1", text="DSGE grows a semantic map over chunk evidence."),
            DocumentRecord(document_id="doc-2", text="Frontiers and synthesis make graph evolution visible."),
        ],
    )

    replay = load_replay_run(result.output_dir)
    assert replay.iteration_ids()
    assert replay.snapshots[0].schema_version == "dsge.snapshot.v2"
    assert replay.snapshots[0].stage == "iteration_complete"
    assert replay.snapshots[0].nodes

    html_path = ReplayDashboard(replay).export()
    assert html_path.exists()
    assert (html_path.parent / "timeline.svg").exists()
    assert any(path.name.startswith("graph-") for path in html_path.parent.iterdir())
