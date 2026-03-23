"""Replay loader for persisted DSGE runs."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from dsge.utils.io import ArtifactIO


@dataclass(slots=True)
class ReplayNode:
    node_id: str
    node_type: str
    label: str
    preview: str
    relevance: float
    seed_relevance: float
    created_iteration: int
    embedding: list[float]
    is_frontier: bool
    is_new: bool
    is_synthesis: bool
    is_query: bool
    was_merged: bool
    cluster_id: str | None
    provenance: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class ReplayEdge:
    edge_id: str
    source_id: str
    target_id: str
    edge_type: str
    weight: float
    created_iteration: int
    is_new: bool
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class ReplaySnapshot:
    schema_version: str
    run_id: str
    query: str
    iteration_id: int
    stage: str
    metrics: dict[str, Any]
    events: list[dict[str, Any]]
    counts: dict[str, int]
    nodes: list[ReplayNode]
    edges: list[ReplayEdge]
    raw: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class ReplayRun:
    run_dir: Path
    config: dict[str, Any]
    result: dict[str, Any]
    records: list[dict[str, Any]]
    snapshots: list[ReplaySnapshot]

    def iteration_ids(self) -> list[int]:
        return [snapshot.iteration_id for snapshot in self.snapshots]

    def snapshot_at(self, iteration_id: int) -> ReplaySnapshot:
        for snapshot in self.snapshots:
            if snapshot.iteration_id == iteration_id:
                return snapshot
        raise KeyError(f"Unknown iteration_id {iteration_id}.")

    def metrics_series(self) -> list[dict[str, Any]]:
        return [snapshot.metrics for snapshot in self.snapshots]


def _normalize_node(node: dict[str, Any], metrics: dict[str, Any]) -> ReplayNode:
    provenance = dict(node.get("provenance") or node.get("metadata") or {})
    return ReplayNode(
        node_id=str(node["node_id"]),
        node_type=str(node["node_type"]),
        label=str(node.get("label") or node["node_id"]),
        preview=str(node.get("preview") or node.get("text", ""))[:120],
        relevance=float(node.get("relevance", 0.0)),
        seed_relevance=float(node.get("seed_relevance", 0.0)),
        created_iteration=int(node.get("created_iteration", 0)),
        embedding=[float(value) for value in node.get("embedding") or []],
        is_frontier=bool(node.get("is_frontier") or str(node["node_id"]) in set(metrics.get("frontier_ids", []))),
        is_new=bool(node.get("is_new") or str(node["node_id"]) in set(metrics.get("added_chunk_ids", []))),
        is_synthesis=bool(node.get("is_synthesis") or str(node.get("node_type")) == "synthesis"),
        is_query=bool(node.get("is_query") or str(node.get("node_type")) == "query"),
        was_merged=bool(node.get("was_merged") or str(node["node_id"]) in set(metrics.get("merged_ids", []))),
        cluster_id=str(node.get("cluster_id")) if node.get("cluster_id") is not None else None,
        provenance=provenance,
    )


def _normalize_edge(edge: dict[str, Any], iteration_id: int) -> ReplayEdge:
    return ReplayEdge(
        edge_id=str(edge.get("edge_id") or f"{edge['edge_type']}:{edge['source_id']}:{edge['target_id']}"),
        source_id=str(edge["source_id"]),
        target_id=str(edge["target_id"]),
        edge_type=str(edge["edge_type"]),
        weight=float(edge.get("weight", 1.0)),
        created_iteration=int(edge.get("created_iteration", 0)),
        is_new=bool(edge.get("is_new") or int(edge.get("created_iteration", -1)) == iteration_id),
        metadata=dict(edge.get("metadata", {})),
    )


def normalize_snapshot(payload: dict[str, Any]) -> ReplaySnapshot:
    """Normalize older and newer snapshot payloads into a replay contract."""

    metrics = dict(payload.get("metrics") or payload.get("iteration") or {})
    graph = dict(payload.get("graph", {}))
    iteration_id = int(payload.get("iteration_id", metrics.get("step_index", graph.get("iteration_id", 0))))
    events = list(payload.get("events") or [])
    nodes = [_normalize_node(node, metrics) for node in graph.get("nodes", [])]
    edges = [_normalize_edge(edge, iteration_id) for edge in graph.get("edges", [])]
    return ReplaySnapshot(
        schema_version=str(payload.get("schema_version", "dsge.snapshot.v1")),
        run_id=str(payload.get("run_id", graph.get("run_id", ""))),
        query=str(payload.get("query", graph.get("query_text", ""))),
        iteration_id=iteration_id,
        stage=str(payload.get("stage", "iteration_complete")),
        metrics=metrics,
        events=events,
        counts=dict(graph.get("counts", {})),
        nodes=nodes,
        edges=edges,
        raw=payload,
    )


def load_replay_run(run_dir: str | Path) -> ReplayRun:
    """Load a persisted run and normalize its replay snapshots."""

    io = ArtifactIO()
    root = Path(run_dir)
    config = io.read_json(root / "config.json")
    result = io.read_json(root / "result.json")
    records = io.read_json(root / "records.json")
    snapshot_paths = sorted(root.glob("snapshot-*.json"))
    snapshots = [normalize_snapshot(io.read_json(path)) for path in snapshot_paths]
    return ReplayRun(run_dir=root, config=config, result=result, records=list(records), snapshots=snapshots)
