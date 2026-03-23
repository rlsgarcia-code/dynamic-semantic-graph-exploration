from __future__ import annotations

from pathlib import Path

from dsge.cli.evaluate import compare_runs, report_run, run_named_ablation, run_named_baseline
from dsge.evaluation.reporting import ExperimentReporter
from dsge.evaluation.protocols import EvaluationProtocol


def _disable_remote_backends(monkeypatch) -> None:
    monkeypatch.setattr("dsge.llm.base.is_ollama_reachable", lambda _: False)
    monkeypatch.setattr("dsge.embeddings.base.is_ollama_embedding_reachable", lambda _: False)


def test_report_run_evaluates_saved_artifacts_with_protocol(tmp_path, monkeypatch) -> None:
    _disable_remote_backends(monkeypatch)
    dataset_path = Path("experiments/fixtures/mini-benchmark.json")
    protocol = EvaluationProtocol.from_json(dataset_path)

    baseline_payload = run_named_baseline(
        baseline="baseline_5_full_dsge",
        query=protocol.cases[0].query,
        input_path=str(dataset_path),
        texts=None,
        output_dir=str(tmp_path),
    )

    summary = report_run(
        run_dir=str(baseline_payload["output_dir"]),
        protocol_path=str(dataset_path),
        query_id="q-semantic-map",
    )

    assert summary["variant_name"] == "baseline_5_full_dsge"
    assert summary["dataset"] == "mini_local_docs_v1"
    assert summary["query_id"] == "q-semantic-map"
    assert "retrieval" in summary["metrics"]
    assert "graph" in summary["metrics"]
    assert "H1" in summary["hypotheses"]
    assert summary["metrics"]["retrieval"]["context_precision"] is not None


def test_compare_runs_exports_json_and_csv(tmp_path, monkeypatch) -> None:
    _disable_remote_backends(monkeypatch)
    dataset_path = Path("experiments/fixtures/mini-benchmark.json")
    protocol = EvaluationProtocol.from_json(dataset_path)

    baseline_payload = run_named_baseline(
        baseline="baseline_5_full_dsge",
        query=protocol.cases[0].query,
        input_path=str(dataset_path),
        texts=None,
        output_dir=str(tmp_path),
    )
    ablation_payload = run_named_ablation(
        ablation="ablation_without_diffusion",
        query=protocol.cases[0].query,
        input_path=str(dataset_path),
        texts=None,
        output_dir=str(tmp_path),
    )

    json_path = tmp_path / "comparison.json"
    csv_path = tmp_path / "comparison.csv"
    report = compare_runs(
        run_dirs=[str(baseline_payload["output_dir"]), str(ablation_payload["output_dir"])],
        protocol_path=str(dataset_path),
        query_id="q-semantic-map",
        output_path=str(json_path),
        csv_path=str(csv_path),
    )

    assert report["metadata"]["run_count"] == 2
    assert len(report["comparison_rows"]) == 2
    assert json_path.exists()
    assert csv_path.exists()
    assert any(row["variant_name"] == "ablation_without_diffusion" for row in report["comparison_rows"])


def test_experiment_reporter_can_compare_existing_run_dirs() -> None:
    reporter = ExperimentReporter()
    report = reporter.compare_runs(
        [
            Path("experiments/runs/run-0334fae40af4"),
            Path("experiments/runs/run-20878baa63ba"),
        ]
    )

    assert len(report.runs) == 2
    assert len(report.comparison_rows) == 2
    assert "graph.graph_density" in report.compared_metric_keys
