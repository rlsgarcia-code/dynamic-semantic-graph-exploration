"""Compatibility wrapper for graph replay views."""

from __future__ import annotations

from pathlib import Path

from dsge.viz.dashboard import ReplayDashboard


class GraphPlotter:
    """Export graph replay artifacts for an existing run directory."""

    def export(self, run_dir: str | Path, output_dir: str | Path | None = None) -> Path:
        dashboard = ReplayDashboard.from_run_dir(run_dir)
        return dashboard.export(output_dir=output_dir)
