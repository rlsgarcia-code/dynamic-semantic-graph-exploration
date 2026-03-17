"""Iteration bookkeeping for DSGE execution loop."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(slots=True)
class IterationRecord:
    """Per-iteration diagnostics.

    TODO(paper-stage): include diffusion convergence traces and ablation flags.
    """

    step_index: int
    retrieved: int
    frontiers: int
    synthesized: int
    graph_nodes: int
    graph_edges: int
    notes: list[str] = field(default_factory=list)
