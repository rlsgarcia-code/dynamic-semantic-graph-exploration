"""Compatibility wrapper for semantic-space frontier views."""

from __future__ import annotations

from dsge.viz.replay import ReplaySnapshot
from dsge.viz.semantic_space import render_semantic_space_svg


class FrontierPlotter:
    """Render the semantic-space view with frontier emphasis."""

    def render(self, snapshot: ReplaySnapshot) -> str:
        return render_semantic_space_svg(snapshot)
