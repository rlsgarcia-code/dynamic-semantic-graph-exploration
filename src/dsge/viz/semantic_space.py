"""Semantic-space SVG view for DSGE replay."""

from __future__ import annotations

from html import escape

from dsge.viz.projection import StableProjector
from dsge.viz.replay import ReplaySnapshot


def render_semantic_space_svg(snapshot: ReplaySnapshot, width: int = 860, height: int = 560) -> str:
    """Render a semantic cartography view for one snapshot."""

    projector = StableProjector()
    positions = projector.project_snapshot(snapshot)
    max_relevance = max((node.relevance for node in snapshot.nodes), default=1.0) or 1.0
    parts: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#fffdf7" />',
        f'<text x="24" y="28" font-size="18" font-family="monospace" fill="#422006">Semantic Space | iteration {snapshot.iteration_id}</text>',
        '<rect x="24" y="44" width="812" height="492" rx="16" fill="#fffbeb" stroke="#f59e0b" stroke-opacity="0.35" />',
    ]
    for node in snapshot.nodes:
        x, y = positions.get(node.node_id, (0.5, 0.5))
        px = x * width
        py = y * height
        intensity = node.relevance / max_relevance if max_relevance else 0.0
        glow_radius = 18 + (48 * intensity)
        glow_color = "#2563eb" if not node.is_synthesis else "#f97316"
        parts.append(
            f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{glow_radius:.1f}" fill="{glow_color}" opacity="{0.06 + (0.14 * intensity):.2f}" />'
        )
        if node.is_frontier:
            parts.append(
                f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{glow_radius + 10:.1f}" fill="none" stroke="#e11d48" stroke-width="2" opacity="0.85" />'
            )
    for node in snapshot.nodes:
        x, y = positions.get(node.node_id, (0.5, 0.5))
        px = x * width
        py = y * height
        fill = "#0f172a" if node.is_query else "#1d4ed8"
        if node.is_synthesis:
            fill = "#f97316"
        size = 6 + (16 * (node.relevance / max_relevance if max_relevance else 0.0))
        parts.append(
            f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{size:.1f}" fill="{fill}" opacity="0.85" />'
        )
        parts.append(
            f'<text x="{px + size + 4:.1f}" y="{py - 6:.1f}" font-size="12" font-family="monospace" fill="#422006">{escape(node.preview[:32])}</text>'
        )
    parts.append("</svg>")
    return "".join(parts)
