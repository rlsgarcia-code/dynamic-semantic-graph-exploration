"""Reporting helpers for run-level evaluation and cross-run comparison."""

from __future__ import annotations

import csv
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from dsge.evaluation.hypotheses import HypothesisSuite
from dsge.evaluation.protocols import EvaluationCase, EvaluationProtocol
from dsge.metrics.efficiency import EfficiencyMetrics
from dsge.metrics.exploration import ExplorationMetrics
from dsge.metrics.graph import GraphStructureMetrics
from dsge.metrics.merge import MergeMetrics
from dsge.metrics.retrieval import RetrievalMetrics
from dsge.metrics.stability import StabilityMetrics
from dsge.utils.io import ArtifactIO
from dsge.viz.replay import ReplayRun, load_replay_run


def _flatten_mapping(payload: dict[str, Any], prefix: str = "") -> dict[str, Any]:
    flat: dict[str, Any] = {}
    for key, value in payload.items():
        scoped = f"{prefix}.{key}" if prefix else str(key)
        if isinstance(value, dict):
            flat.update(_flatten_mapping(value, scoped))
        else:
            flat[scoped] = value
    return flat


@dataclass(slots=True)
class RunEvaluationSummary:
    """Serializable summary of a single evaluated run."""

    run_id: str
    run_dir: str
    query: str
    variant_name: str
    dataset: str | None
    query_id: str | None
    metrics: dict[str, dict[str, Any]]
    flat_metrics: dict[str, Any]
    hypotheses: dict[str, dict[str, Any]]
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class RunComparisonReport:
    """Serializable multi-run comparison report."""

    runs: list[RunEvaluationSummary]
    comparison_rows: list[dict[str, Any]]
    compared_metric_keys: list[str]
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "runs": [run.to_dict() for run in self.runs],
            "comparison_rows": self.comparison_rows,
            "compared_metric_keys": self.compared_metric_keys,
            "metadata": self.metadata,
        }


class ExperimentReporter:
    """Evaluate persisted runs and compare them across baseline or ablation variants."""

    def __init__(self) -> None:
        self.io = ArtifactIO()
        self.hypotheses = HypothesisSuite.default_hypotheses()

    def _resolve_case(
        self,
        run: ReplayRun,
        protocol: EvaluationProtocol | None,
        query_id: str | None,
    ) -> EvaluationCase | None:
        if protocol is None:
            return None
        if query_id:
            for case in protocol.cases:
                if case.query_id == query_id:
                    return case
            raise KeyError(f"Unknown protocol query_id '{query_id}'.")
        for case in protocol.cases:
            if case.query == str(run.result.get("query", "")):
                return case
        return None

    def _hypothesis_alignment(self, metrics: dict[str, dict[str, Any]]) -> dict[str, dict[str, Any]]:
        alignment: dict[str, dict[str, Any]] = {}
        for hypothesis in self.hypotheses.values():
            linked = {family: metrics.get(family, {}) for family in hypothesis.metric_families}
            alignment[hypothesis.hypothesis_id] = {
                "title": hypothesis.title,
                "description": hypothesis.description,
                "metric_families": list(hypothesis.metric_families),
                "comparison_targets": list(hypothesis.comparison_targets),
                "metrics": linked,
            }
        return alignment

    def evaluate_run(
        self,
        run_dir: str | Path,
        *,
        protocol: EvaluationProtocol | None = None,
        query_id: str | None = None,
    ) -> RunEvaluationSummary:
        run = load_replay_run(run_dir)
        case = self._resolve_case(run, protocol, query_id)
        metrics = {
            "retrieval": RetrievalMetrics().summarize(run, case),
            "graph": GraphStructureMetrics().summarize(run),
            "exploration": ExplorationMetrics().summarize(run, protocol),
            "efficiency": EfficiencyMetrics().summarize(run),
            "merge": MergeMetrics().summarize(run),
            "stability": StabilityMetrics().summarize(run),
        }
        flat_metrics = _flatten_mapping(metrics)
        variant_name = str(
            run.result.get("metadata", {}).get("variant_name")
            or run.config.get("variant", {}).get("name")
            or "unknown_variant"
        )
        metadata = {
            "experiment_name": run.config.get("experiment_name"),
            "seed": run.config.get("controller", {}).get("random_seed"),
            "llm_backend": run.config.get("llm", {}).get("backend"),
            "llm_model": run.config.get("llm", {}).get("model") or run.config.get("openai", {}).get("llm_model"),
            "embeddings_backend": run.config.get("embeddings", {}).get("backend"),
            "embeddings_model": run.config.get("embeddings", {}).get("model")
            or run.config.get("openai", {}).get("embedding_model"),
            "iterations": len(run.snapshots),
            "output_dir": str(run.result.get("output_dir", run.run_dir)),
        }
        if case is not None:
            metadata["query_keywords"] = list(case.keywords)
        return RunEvaluationSummary(
            run_id=str(run.result.get("run_id", run.run_dir.name)),
            run_dir=str(run.run_dir),
            query=str(run.result.get("query", "")),
            variant_name=variant_name,
            dataset=protocol.dataset if protocol else None,
            query_id=case.query_id if case else query_id,
            metrics=metrics,
            flat_metrics=flat_metrics,
            hypotheses=self._hypothesis_alignment(metrics),
            metadata=metadata,
        )

    def compare_runs(
        self,
        run_dirs: list[str | Path],
        *,
        protocol: EvaluationProtocol | None = None,
        query_id: str | None = None,
    ) -> RunComparisonReport:
        runs = [self.evaluate_run(run_dir, protocol=protocol, query_id=query_id) for run_dir in run_dirs]
        metric_keys = sorted({key for run in runs for key in run.flat_metrics})
        comparison_rows: list[dict[str, Any]] = []
        for run in runs:
            row = {
                "run_id": run.run_id,
                "variant_name": run.variant_name,
                "query_id": run.query_id,
                "dataset": run.dataset,
            }
            for metric_key in metric_keys:
                row[metric_key] = run.flat_metrics.get(metric_key)
            comparison_rows.append(row)
        metadata = {
            "dataset": protocol.dataset if protocol else None,
            "query_id": query_id,
            "run_count": len(runs),
        }
        return RunComparisonReport(
            runs=runs,
            comparison_rows=comparison_rows,
            compared_metric_keys=metric_keys,
            metadata=metadata,
        )

    def write_summary_json(self, summary: RunEvaluationSummary, path: str | Path) -> Path:
        target = Path(path)
        self.io.write_json(target, summary.to_dict())
        return target

    def write_comparison_json(self, report: RunComparisonReport, path: str | Path) -> Path:
        target = Path(path)
        self.io.write_json(target, report.to_dict())
        return target

    def write_comparison_csv(self, report: RunComparisonReport, path: str | Path) -> Path:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        fieldnames = ["run_id", "variant_name", "query_id", "dataset", *report.compared_metric_keys]
        with target.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=fieldnames)
            writer.writeheader()
            for row in report.comparison_rows:
                writer.writerow({key: row.get(key) for key in fieldnames})
        return target
