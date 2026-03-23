"""Research hypothesis definitions for Phase 3 evaluation."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class HypothesisDefinition:
    """Paper-aligned hypothesis definition."""

    hypothesis_id: str
    title: str
    description: str
    metric_families: list[str]
    comparison_targets: list[str]


class HypothesisSuite:
    """Store and enumerate experiment hypotheses."""

    def __init__(self, hypotheses: list[HypothesisDefinition] | None = None) -> None:
        self.hypotheses = hypotheses or self._default_definitions()

    @staticmethod
    def _default_definitions() -> list[HypothesisDefinition]:
        return [
            HypothesisDefinition(
                hypothesis_id="H1",
                title="Context Quality Improvement",
                description="Iterative graph exploration should improve contextual relevance over flat retrieval.",
                metric_families=["retrieval"],
                comparison_targets=["baseline_1_retrieval_only", "baseline_5_full_dsge"],
            ),
            HypothesisDefinition(
                hypothesis_id="H2",
                title="Structural Organization of Context",
                description="Synthesis and coarsening should organize graph structure and reduce redundancy.",
                metric_families=["graph", "merge"],
                comparison_targets=["baseline_3_plus_diffusion", "baseline_5_full_dsge"],
            ),
            HypothesisDefinition(
                hypothesis_id="H3",
                title="Efficient Exploration of Semantic Space",
                description="Frontier-guided expansion should use expansion budget more effectively than local expansion.",
                metric_families=["exploration"],
                comparison_targets=["baseline_2_retrieval_plus_local_expansion", "baseline_5_full_dsge"],
            ),
            HypothesisDefinition(
                hypothesis_id="H4",
                title="Improved Token Efficiency",
                description="Structured condensation should improve information retained per answer token.",
                metric_families=["efficiency"],
                comparison_targets=["baseline_4_plus_synthesis", "baseline_5_full_dsge"],
            ),
            HypothesisDefinition(
                hypothesis_id="H5",
                title="Controlled Graph Growth",
                description="Merge/coarsening should bound node growth while preserving useful structure.",
                metric_families=["merge", "graph"],
                comparison_targets=["baseline_4_plus_synthesis", "baseline_5_full_dsge"],
            ),
            HypothesisDefinition(
                hypothesis_id="H6",
                title="Diffusion Stability",
                description="Diffusion should converge and graph changes should stabilize across iterations.",
                metric_families=["stability"],
                comparison_targets=["baseline_2_retrieval_plus_local_expansion", "baseline_3_plus_diffusion"],
            ),
        ]

    @classmethod
    def default_hypotheses(cls) -> "HypothesisSuite":
        return cls(cls._default_definitions())

    def list_all(self) -> list[HypothesisDefinition]:
        return list(self.hypotheses)

    def values(self) -> list[HypothesisDefinition]:
        return list(self.hypotheses)
