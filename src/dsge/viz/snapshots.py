"""Snapshot convenience loaders for replay-oriented visualization."""

from __future__ import annotations

from pathlib import Path

from dsge.utils.io import ArtifactIO
from dsge.viz.replay import ReplaySnapshot, normalize_snapshot


def load_snapshot(path: str | Path) -> ReplaySnapshot:
    """Load and normalize a single persisted snapshot."""

    payload = ArtifactIO().read_json(path)
    return normalize_snapshot(payload)
