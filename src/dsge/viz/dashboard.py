"""Replay dashboard and HTML export for DSGE runs."""

from __future__ import annotations

import json
from html import escape
from pathlib import Path

from dsge.utils.io import ArtifactIO
from dsge.viz.graph_view import render_graph_svg
from dsge.viz.replay import ReplayRun, load_replay_run
from dsge.viz.semantic_space import render_semantic_space_svg
from dsge.viz.timeline import render_timeline_svg


class ReplayDashboard:
    """Export lightweight replay artifacts for a persisted DSGE run."""

    def __init__(self, run: ReplayRun) -> None:
        self.run = run
        self.io = ArtifactIO()

    @classmethod
    def from_run_dir(cls, run_dir: str | Path) -> "ReplayDashboard":
        return cls(load_replay_run(run_dir))

    def export(self, output_dir: str | Path | None = None) -> Path:
        """Write HTML and SVG replay artifacts for the run."""

        target = Path(output_dir) if output_dir else self.run.run_dir / "viz"
        target.mkdir(parents=True, exist_ok=True)
        frames: list[dict[str, object]] = []
        for snapshot in self.run.snapshots:
            graph_svg = render_graph_svg(snapshot)
            semantic_svg = render_semantic_space_svg(snapshot)
            graph_name = f"graph-{snapshot.iteration_id:02d}.svg"
            semantic_name = f"semantic-{snapshot.iteration_id:02d}.svg"
            self.io.write_json(target / f"snapshot-{snapshot.iteration_id:02d}.json", snapshot.raw)
            (target / graph_name).write_text(graph_svg, encoding="utf-8")
            (target / semantic_name).write_text(semantic_svg, encoding="utf-8")
            frames.append(
                {
                    "iteration_id": snapshot.iteration_id,
                    "metrics": snapshot.metrics,
                    "graph_svg": graph_svg,
                    "semantic_svg": semantic_svg,
                }
            )
        timeline_svg = render_timeline_svg(self.run.snapshots)
        (target / "timeline.svg").write_text(timeline_svg, encoding="utf-8")
        html = self._html_document(frames=frames, timeline_svg=timeline_svg)
        html_path = target / "replay.html"
        html_path.write_text(html, encoding="utf-8")
        return html_path

    def _html_document(self, *, frames: list[dict[str, object]], timeline_svg: str) -> str:
        serialized_frames = json.dumps(frames)
        title = escape(f"DSGE Replay {self.run.run_dir.name}")
        return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <title>{title}</title>
  <style>
    body {{ font-family: ui-monospace, SFMono-Regular, Menlo, monospace; margin: 0; background: #f8fafc; color: #0f172a; }}
    header {{ padding: 20px 24px 12px; }}
    main {{ padding: 0 24px 24px; }}
    .controls {{ display: flex; gap: 12px; align-items: center; margin-bottom: 16px; }}
    .panel {{ background: white; border: 1px solid #e2e8f0; border-radius: 12px; padding: 12px; margin-bottom: 16px; }}
    .metrics {{ white-space: pre-wrap; font-size: 12px; }}
  </style>
</head>
<body>
  <header>
    <h1>{title}</h1>
    <p>Semantic cartography replay generated from persisted DSGE artifacts.</p>
  </header>
  <main>
    <div class="panel">{timeline_svg}</div>
    <div class="controls">
      <label for="iteration">Iteration</label>
      <input id="iteration" type="range" min="0" max="{max(0, len(frames) - 1)}" value="0" step="1" />
      <span id="iteration-label">0</span>
    </div>
    <div class="panel" id="metrics"></div>
    <div class="panel" id="graph"></div>
    <div class="panel" id="semantic"></div>
  </main>
  <script>
    const frames = {serialized_frames};
    const slider = document.getElementById("iteration");
    const label = document.getElementById("iteration-label");
    const metrics = document.getElementById("metrics");
    const graph = document.getElementById("graph");
    const semantic = document.getElementById("semantic");
    function render(index) {{
      const frame = frames[index];
      label.textContent = frame.iteration_id;
      metrics.innerHTML = "<div class='metrics'>" + JSON.stringify(frame.metrics, null, 2) + "</div>";
      graph.innerHTML = frame.graph_svg;
      semantic.innerHTML = frame.semantic_svg;
    }}
    slider.addEventListener("input", (event) => render(Number(event.target.value)));
    render(0);
  </script>
</body>
</html>
"""
