"""Iteration timeline SVG for DSGE replay."""

from __future__ import annotations

from dsge.viz.replay import ReplaySnapshot


def _scale(values: list[float], minimum: float, maximum: float, height: float) -> list[float]:
    if not values:
        return []
    low = min(values + [minimum])
    high = max(values + [maximum])
    if high == low:
        return [height / 2.0 for _ in values]
    return [height - ((value - low) / (high - low) * height) for value in values]


def _polyline(xs: list[float], ys: list[float], color: str) -> str:
    points = " ".join(f"{x:.1f},{y:.1f}" for x, y in zip(xs, ys))
    return f'<polyline fill="none" stroke="{color}" stroke-width="2.5" points="{points}" />'


def render_timeline_svg(snapshots: list[ReplaySnapshot], width: int = 860, height: int = 260) -> str:
    """Render a metrics timeline across replay iterations."""

    metrics = [snapshot.metrics for snapshot in snapshots]
    xs = [50 + (index * ((width - 100) / max(1, len(metrics) - 1))) for index in range(len(metrics))]
    node_counts = [float(metric.get("graph_nodes", 0.0)) for metric in metrics]
    frontier_counts = [float(metric.get("frontiers", 0.0)) for metric in metrics]
    synth_counts = [float(metric.get("synthesized", 0.0)) for metric in metrics]
    convergence = [float(metric.get("convergence_delta", 0.0)) for metric in metrics]
    chart_height = height - 80
    ys_nodes = _scale(node_counts, 0.0, 1.0, chart_height)
    ys_frontier = _scale(frontier_counts, 0.0, 1.0, chart_height)
    ys_synth = _scale(synth_counts, 0.0, 1.0, chart_height)
    ys_conv = _scale(convergence, 0.0, 0.01, chart_height)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#f8fafc" />',
        '<text x="24" y="28" font-size="18" font-family="monospace" fill="#0f172a">Iteration Timeline</text>',
        f'<line x1="50" y1="{height - 40}" x2="{width - 40}" y2="{height - 40}" stroke="#94a3b8" />',
        f'<line x1="50" y1="44" x2="50" y2="{height - 40}" stroke="#94a3b8" />',
    ]
    parts.append(_polyline(xs, ys_nodes, "#2563eb"))
    parts.append(_polyline(xs, ys_frontier, "#e11d48"))
    parts.append(_polyline(xs, ys_synth, "#f97316"))
    parts.append(_polyline(xs, ys_conv, "#0f766e"))
    for index, snapshot in enumerate(snapshots):
        parts.append(
            f'<circle cx="{xs[index]:.1f}" cy="{ys_nodes[index]:.1f}" r="4" fill="#2563eb" />'
            f'<text x="{xs[index] - 8:.1f}" y="{height - 18}" font-size="11" font-family="monospace" fill="#334155">{snapshot.iteration_id}</text>'
        )
    parts.extend(
        [
            '<text x="620" y="28" font-size="12" font-family="monospace" fill="#2563eb">nodes</text>',
            '<text x="680" y="28" font-size="12" font-family="monospace" fill="#e11d48">frontiers</text>',
            '<text x="770" y="28" font-size="12" font-family="monospace" fill="#f97316">synthesis</text>',
            '<text x="620" y="46" font-size="12" font-family="monospace" fill="#0f766e">delta</text>',
            '</svg>',
        ]
    )
    return "".join(parts)
