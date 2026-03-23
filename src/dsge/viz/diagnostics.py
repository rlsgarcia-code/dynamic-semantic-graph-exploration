"""Compatibility wrapper for replay dashboard exports."""

from __future__ import annotations

from pathlib import Path

from dsge.viz.dashboard import ReplayDashboard


class DiagnosticsDashboard:
    """Build a lightweight replay dashboard for a saved run."""

    def export(self, run_dir: str | Path, output_dir: str | Path | None = None) -> Path:
        dashboard = ReplayDashboard.from_run_dir(run_dir)
        return dashboard.export(output_dir=output_dir)
