"""CLI helpers for baselines, ablations, and artifact-driven evaluation."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from dsge.cli.run_experiment import load_documents
from dsge.config.defaults import apply_overrides, default_config
from dsge.core.controller import DSGEController
from dsge.evaluation.ablations import AblationSuite
from dsge.evaluation.baselines import BaselineRegistry
from dsge.evaluation.protocols import EvaluationProtocol
from dsge.evaluation.reporting import ExperimentReporter


def load_protocol(path: str | None) -> EvaluationProtocol | None:
    """Load an optional evaluation protocol from JSON."""

    if not path:
        return None
    return EvaluationProtocol.from_json(path)


def run_named_baseline(
    *,
    baseline: str,
    query: str,
    input_path: str | None,
    texts: list[str] | None,
    config_overrides: dict[str, object] | None = None,
    output_dir: str | None = None,
) -> dict[str, Any]:
    """Run a registered baseline variant over local documents."""

    config = BaselineRegistry.default_baselines().build_config(baseline, default_config())
    if config_overrides:
        config = apply_overrides(config, config_overrides)
    documents = load_documents(input_path=input_path, texts=texts)
    result = DSGEController(config=config).run(query=query, documents=documents, output_dir=output_dir)
    return result.to_dict()


def run_named_ablation(
    *,
    ablation: str,
    query: str,
    input_path: str | None,
    texts: list[str] | None,
    config_overrides: dict[str, object] | None = None,
    output_dir: str | None = None,
) -> dict[str, Any]:
    """Run a registered ablation variant over local documents."""

    config = AblationSuite.default_ablations().build_config(ablation, default_config())
    if config_overrides:
        config = apply_overrides(config, config_overrides)
    documents = load_documents(input_path=input_path, texts=texts)
    result = DSGEController(config=config).run(query=query, documents=documents, output_dir=output_dir)
    return result.to_dict()


def report_run(
    *,
    run_dir: str,
    protocol_path: str | None = None,
    query_id: str | None = None,
    output_path: str | None = None,
) -> dict[str, Any]:
    """Evaluate a single saved run and optionally persist the summary."""

    protocol = load_protocol(protocol_path)
    reporter = ExperimentReporter()
    summary = reporter.evaluate_run(run_dir, protocol=protocol, query_id=query_id)
    if output_path:
        reporter.write_summary_json(summary, output_path)
    return summary.to_dict()


def compare_runs(
    *,
    run_dirs: list[str],
    protocol_path: str | None = None,
    query_id: str | None = None,
    output_path: str | None = None,
    csv_path: str | None = None,
) -> dict[str, Any]:
    """Compare multiple saved runs and optionally export JSON/CSV summaries."""

    protocol = load_protocol(protocol_path)
    reporter = ExperimentReporter()
    report = reporter.compare_runs(run_dirs, protocol=protocol, query_id=query_id)
    if output_path:
        reporter.write_comparison_json(report, output_path)
    if csv_path:
        reporter.write_comparison_csv(report, csv_path)
    return report.to_dict()


def load_json_object(path: str | None) -> dict[str, object] | None:
    """Load optional JSON overrides for CLI experiment commands."""

    if not path:
        return None
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("JSON override file must contain an object.")
    return payload
