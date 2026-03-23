from __future__ import annotations

from dsge.viz.projection import StableProjector
from dsge.viz.replay import ReplayNode, ReplaySnapshot


def _snapshot() -> ReplaySnapshot:
    return ReplaySnapshot(
        schema_version="dsge.snapshot.v2",
        run_id="run-test",
        query="query",
        iteration_id=0,
        stage="iteration_complete",
        metrics={"step_index": 0},
        events=[],
        counts={"nodes": 2, "edges": 0},
        nodes=[
            ReplayNode(
                node_id="a",
                node_type="raw_chunk",
                label="A",
                preview="alpha",
                relevance=0.5,
                seed_relevance=0.5,
                created_iteration=0,
                embedding=[0.1, 0.3, 0.9],
                is_frontier=False,
                is_new=True,
                is_synthesis=False,
                is_query=False,
                was_merged=False,
                cluster_id=None,
            ),
            ReplayNode(
                node_id="b",
                node_type="raw_chunk",
                label="B",
                preview="beta",
                relevance=0.2,
                seed_relevance=0.2,
                created_iteration=0,
                embedding=[0.2, 0.1, 0.4],
                is_frontier=True,
                is_new=False,
                is_synthesis=False,
                is_query=False,
                was_merged=False,
                cluster_id=None,
            ),
        ],
        edges=[],
    )


def test_projection_is_stable_for_same_snapshot() -> None:
    projector = StableProjector()
    snapshot = _snapshot()
    left = projector.project_snapshot(snapshot)
    right = projector.project_snapshot(snapshot)
    assert left == right
    assert all(0.0 <= x <= 1.0 and 0.0 <= y <= 1.0 for x, y in left.values())
