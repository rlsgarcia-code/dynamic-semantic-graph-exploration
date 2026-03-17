"""Experiment protocol container."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class EvaluationProtocol:
    """Minimal protocol metadata for reproducible runs."""

    name: str
    dataset: str
    seed: int
