"""Iteration bookkeeping for DSGE execution loop."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from dsge.core.graph_state import GraphState


@dataclass(slots=True)
class IterationRecord:
    """Per-iteration diagnostics and observability metadata."""

    step_index: int
    retrieved: int
    frontiers: int
    synthesized: int
    graph_nodes: int
    graph_edges: int
    convergence_delta: float = 0.0
    expanded: int = 0
    merged: int = 0
    frontier_ids: list[str] = field(default_factory=list)
    added_chunk_ids: list[str] = field(default_factory=list)
    synthesized_ids: list[str] = field(default_factory=list)
    merged_ids: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "step_index": self.step_index,
            "retrieved": self.retrieved,
            "frontiers": self.frontiers,
            "synthesized": self.synthesized,
            "expanded": self.expanded,
            "merged": self.merged,
            "graph_nodes": self.graph_nodes,
            "graph_edges": self.graph_edges,
            "convergence_delta": self.convergence_delta,
            "frontier_ids": self.frontier_ids,
            "added_chunk_ids": self.added_chunk_ids,
            "synthesized_ids": self.synthesized_ids,
            "merged_ids": self.merged_ids,
            "notes": self.notes,
        }


@dataclass(slots=True)
class DSGERunResult:
    """Final controller output with artifacts required for observability."""

    run_id: str
    query: str
    state: GraphState
    answer: str
    records: list[IterationRecord]
    snapshots: list[dict[str, Any]]
    elapsed_seconds: float = 0.0
    metadata: dict[str, Any] = field(default_factory=dict)
    output_dir: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "run_id": self.run_id,
            "query": self.query,
            "answer": self.answer,
            "elapsed_seconds": self.elapsed_seconds,
            "metadata": self.metadata,
            "output_dir": self.output_dir,
            "records": [record.to_dict() for record in self.records],
            "final_graph": self.state.snapshot(),
        }
