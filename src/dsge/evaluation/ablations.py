"""Ablation suite definitions."""

from __future__ import annotations

from dataclasses import dataclass

from dsge.config.defaults import apply_overrides
from dsge.config.schema import DSGEConfig


@dataclass(slots=True)
class AblationDefinition:
    """Config-driven ablation variant."""

    name: str
    description: str
    overrides: dict[str, object]


class AblationSuite:
    """Track named ablations for an experiment."""

    def __init__(self, ablations: list[AblationDefinition] | None = None) -> None:
        self._items = {
            ablation.name: ablation
            for ablation in (ablations or self._default_definitions())
        }

    @staticmethod
    def _default_definitions() -> list[AblationDefinition]:
        return [
            AblationDefinition(
                name="ablation_without_diffusion",
                description="Disable diffusion while keeping the rest of the pipeline intact.",
                overrides={"variant": {"name": "ablation_without_diffusion", "enable_diffusion": False}},
            ),
            AblationDefinition(
                name="ablation_without_synthesis",
                description="Disable synthesis node creation.",
                overrides={"variant": {"name": "ablation_without_synthesis", "enable_synthesis": False}},
            ),
            AblationDefinition(
                name="ablation_without_merge",
                description="Disable merge/coarsening.",
                overrides={"variant": {"name": "ablation_without_merge", "enable_coarsening": False}},
            ),
            AblationDefinition(
                name="ablation_without_frontier_prioritization",
                description="Disable frontier prioritization and use local frontier order only.",
                overrides={"variant": {"name": "ablation_without_frontier_prioritization", "enable_frontier_prioritization": False}},
            ),
        ]

    @classmethod
    def default_ablations(cls) -> "AblationSuite":
        return cls(cls._default_definitions())

    def list_all(self) -> dict[str, str]:
        return {name: ablation.description for name, ablation in self._items.items()}

    def get(self, name: str) -> AblationDefinition:
        return self._items[name]

    def apply(self, config: DSGEConfig, name: str) -> DSGEConfig:
        return apply_overrides(config, self.get(name).overrides)

    def build_config(self, name: str, config: DSGEConfig) -> DSGEConfig:
        return self.apply(config, name)
