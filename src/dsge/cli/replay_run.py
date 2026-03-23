"""CLI command for replay/export of persisted DSGE runs."""

from __future__ import annotations

from pathlib import Path

from dsge.viz.dashboard import ReplayDashboard
from dsge.viz.replay import load_replay_run


def replay_run(run_dir: str, output_dir: str | None = None) -> dict[str, object]:
    """Load a saved run and export replay artifacts."""

    dashboard = ReplayDashboard.from_run_dir(run_dir)
    html_path = dashboard.export(output_dir=output_dir)
    run = load_replay_run(run_dir)
    return {
        "run_dir": str(Path(run_dir)),
        "iterations": len(run.snapshots),
        "html_path": str(html_path),
    }
