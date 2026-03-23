"""Compatibility wrapper for iteration timeline views."""

from __future__ import annotations

from dsge.viz.replay import ReplayRun
from dsge.viz.timeline import render_timeline_svg


class DiffusionPlotter:
    """Render a timeline-oriented diffusion/convergence view."""

    def render(self, run: ReplayRun) -> str:
        return render_timeline_svg(run.snapshots)
