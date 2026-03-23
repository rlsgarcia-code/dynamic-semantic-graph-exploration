from __future__ import annotations

from pathlib import Path

from dsge.config.defaults import default_config
from dsge.evaluation.ablations import AblationSuite
from dsge.evaluation.baselines import BaselineRegistry
from dsge.evaluation.protocols import EvaluationProtocol


def test_baseline_registry_applies_expected_stage_toggles() -> None:
    config = BaselineRegistry.default_baselines().build_config("baseline_1_retrieval_only", default_config())

    assert config.variant.name == "baseline_1_retrieval_only"
    assert config.variant.enable_diffusion is False
    assert config.variant.enable_frontier_prioritization is False
    assert config.variant.enable_synthesis is False
    assert config.variant.enable_coarsening is False
    assert config.controller.max_iterations == 1


def test_ablation_registry_applies_expected_stage_toggles() -> None:
    config = AblationSuite.default_ablations().build_config("ablation_without_merge", default_config())

    assert config.variant.name == "ablation_without_merge"
    assert config.variant.enable_diffusion is True
    assert config.variant.enable_synthesis is True
    assert config.variant.enable_coarsening is False


def test_protocol_fixture_loads_cases_and_documents() -> None:
    protocol = EvaluationProtocol.from_json(Path("experiments/fixtures/mini-benchmark.json"))

    assert protocol.dataset == "mini_local_docs_v1"
    assert len(protocol.documents) == 3
    assert len(protocol.cases) == 2
    assert protocol.cases[0].query_id == "q-semantic-map"
