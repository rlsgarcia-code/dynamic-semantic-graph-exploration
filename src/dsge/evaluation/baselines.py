"""Baseline ladder for comparative evaluation."""

from __future__ import annotations

from dataclasses import dataclass

from dsge.config.defaults import apply_overrides
from dsge.config.schema import DSGEConfig


@dataclass(slots=True)
class BaselineDefinition:
    """Named baseline variant definition."""

    name: str
    description: str
    overrides: dict[str, object]


class BaselineRegistry:
    """Register baseline variants as config overrides."""

    def __init__(self, baselines: list[BaselineDefinition] | None = None) -> None:
        self._items = {
            baseline.name: baseline
            for baseline in (baselines or self._default_definitions())
        }

    @staticmethod
    def _default_definitions() -> list[BaselineDefinition]:
        return [
            BaselineDefinition(
                name="baseline_1_retrieval_only",
                description="Initial retrieval only, no iterative graph reasoning stages.",
                overrides={
                    "controller": {"max_iterations": 1},
                    "variant": {
                        "name": "baseline_1_retrieval_only",
                        "enable_diffusion": False,
                        "enable_frontier_prioritization": False,
                        "enable_synthesis": False,
                        "enable_coarsening": False,
                    },
                },
            ),
            BaselineDefinition(
                name="baseline_2_retrieval_plus_local_expansion",
                description="Retrieval plus local expansion without diffusion or frontier prioritization.",
                overrides={
                    "variant": {
                        "name": "baseline_2_retrieval_plus_local_expansion",
                        "enable_diffusion": False,
                        "enable_frontier_prioritization": False,
                        "enable_synthesis": False,
                        "enable_coarsening": False,
                    },
                },
            ),
            BaselineDefinition(
                name="baseline_3_plus_diffusion",
                description="Adds diffusion on top of retrieval plus local expansion.",
                overrides={
                    "variant": {
                        "name": "baseline_3_plus_diffusion",
                        "enable_diffusion": True,
                        "enable_frontier_prioritization": False,
                        "enable_synthesis": False,
                        "enable_coarsening": False,
                    },
                },
            ),
            BaselineDefinition(
                name="baseline_4_plus_synthesis",
                description="Adds synthesis while leaving merge/coarsening disabled.",
                overrides={
                    "variant": {
                        "name": "baseline_4_plus_synthesis",
                        "enable_diffusion": True,
                        "enable_frontier_prioritization": True,
                        "enable_synthesis": True,
                        "enable_coarsening": False,
                    },
                },
            ),
            BaselineDefinition(
                name="baseline_5_full_dsge",
                description="Full DSGE pipeline with diffusion, frontier prioritization, synthesis, and coarsening.",
                overrides={
                    "variant": {
                        "name": "baseline_5_full_dsge",
                        "enable_diffusion": True,
                        "enable_frontier_prioritization": True,
                        "enable_synthesis": True,
                        "enable_coarsening": True,
                    },
                },
            ),
        ]

    @classmethod
    def default_baselines(cls) -> "BaselineRegistry":
        return cls(cls._default_definitions())

    def list_all(self) -> dict[str, str]:
        return {name: baseline.description for name, baseline in self._items.items()}

    def get(self, name: str) -> BaselineDefinition:
        return self._items[name]

    def apply(self, config: DSGEConfig, name: str) -> DSGEConfig:
        return apply_overrides(config, self.get(name).overrides)

    def build_config(self, name: str, config: DSGEConfig) -> DSGEConfig:
        return self.apply(config, name)
