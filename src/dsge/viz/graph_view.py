"""SVG operational graph view for DSGE replay."""

from __future__ import annotations

from html import escape

from dsge.viz.projection import StableProjector
from dsge.viz.replay import ReplaySnapshot

NODE_COLORS = {
    "query": "#0f172a",
    "raw_chunk": "#2563eb",
    "synthesis": "#f97316",
    "control": "#64748b",
}

EDGE_COLORS = {
    "semantic": "#94a3b8",
    "structural": "#0ea5e9",
    "derivation": "#f59e0b",
    "provenance": "#475569",
    "diffusion": "#a855f7",
}


def render_graph_svg(snapshot: ReplaySnapshot, width: int = 860, height: int = 560) -> str:
    """Render the operational graph view for one replay snapshot."""

    projector = StableProjector()
    positions = projector.project_snapshot(snapshot)
    max_relevance = max((node.relevance for node in snapshot.nodes), default=1.0) or 1.0
    parts: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#f8fafc" />',
        f'<text x="24" y="28" font-size="18" font-family="monospace" fill="#0f172a">Operational Graph | iteration {snapshot.iteration_id}</text>',
    ]
    for edge in snapshot.edges:
        if edge.source_id not in positions or edge.target_id not in positions:
            continue
        x1, y1 = positions[edge.source_id]
        x2, y2 = positions[edge.target_id]
        color = EDGE_COLORS.get(edge.edge_type, "#cbd5e1")
        stroke_width = 1.0 + (2.0 * min(edge.weight, 1.0))
        parts.append(
            f'<line x1="{x1 * width:.1f}" y1="{y1 * height:.1f}" x2="{x2 * width:.1f}" y2="{y2 * height:.1f}" '
            f'stroke="{color}" stroke-width="{stroke_width:.2f}" opacity="0.65" />'
        )
    for node in snapshot.nodes:
        x, y = positions.get(node.node_id, (0.5, 0.5))
        px = x * width
        py = y * height
        fill = NODE_COLORS.get(node.node_type, "#64748b")
        radius = 8.0 + (18.0 * (node.relevance / max_relevance if max_relevance else 0.0))
        stroke = "#16a34a" if node.is_new else "#0f172a"
        stroke_width = 3 if node.is_frontier else 1.5
        opacity = 0.55 + (0.45 * (node.relevance / max_relevance if max_relevance else 0.0))
        if node.is_synthesis:
            points = [
                f"{px:.1f},{py - radius:.1f}",
                f"{px + radius:.1f},{py:.1f}",
                f"{px:.1f},{py + radius:.1f}",
                f"{px - radius:.1f},{py:.1f}",
            ]
            parts.append(
                f'<polygon points="{" ".join(points)}" fill="{fill}" fill-opacity="{opacity:.2f}" '
                f'stroke="{stroke}" stroke-width="{stroke_width:.1f}" />'
            )
        elif node.is_query:
            parts.append(
                f'<rect x="{px - radius:.1f}" y="{py - radius:.1f}" width="{2 * radius:.1f}" height="{2 * radius:.1f}" '
                f'rx="4" fill="{fill}" fill-opacity="{opacity:.2f}" stroke="{stroke}" stroke-width="{stroke_width:.1f}" />'
            )
        else:
            parts.append(
                f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{radius:.1f}" fill="{fill}" fill-opacity="{opacity:.2f}" '
                f'stroke="{stroke}" stroke-width="{stroke_width:.1f}" />'
            )
        if node.is_frontier:
            parts.append(
                f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{radius + 6:.1f}" fill="none" stroke="#e11d48" stroke-width="2" stroke-dasharray="4 4" />'
            )
        parts.append(
            f'<text x="{px + radius + 4:.1f}" y="{py + 4:.1f}" font-size="12" font-family="monospace" fill="#0f172a">{escape(node.label[:28])}</text>'
        )
    parts.append("</svg>")
    return "".join(parts)
