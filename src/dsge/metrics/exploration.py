"""Exploration process metrics."""

from __future__ import annotations

from dsge.core.iteration import IterationRecord


class ExplorationMetrics:
    """Summarize frontier/synthesis behavior across iterations."""

    def summarize(self, records: list[IterationRecord]) -> dict[str, float]:
        if not records:
            return {"iterations": 0.0, "frontiers": 0.0, "synthesized": 0.0}
        return {
            "iterations": float(len(records)),
            "frontiers": float(sum(record.frontiers for record in records)),
            "synthesized": float(sum(record.synthesized for record in records)),
        }
