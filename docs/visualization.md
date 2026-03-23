# Visualization

## Purpose

DSGE visualization is a replay system for **semantic cartography**, not a decorative graph viewer.

The current Phase 2 views are built downstream of saved run artifacts and are intended to show:

- growth of the semantic map
- relevance propagation across iterations
- frontier-guided expansion
- synthesis and coarsening effects
- iteration-level diagnostics over time

## Artifact Contract

Replay uses persisted run directories under `experiments/runs/<run_id>/`:

- `config.json`
- `records.json`
- `result.json`
- `snapshot-XX.json`

Current snapshots include:

- schema version
- run id
- iteration id
- stage marker
- metrics summary
- replay events
- serialized graph state with node and edge annotations

## Views

Phase 2 exports three core views:

1. Operational graph view
   - node types
   - edge types
   - frontier highlighting
   - new-node marking
   - synthesis/query distinctions

2. Semantic space view
   - stable 2D projection derived from serialized embeddings when available
   - semantic region emergence
   - relevance intensity
   - frontier emphasis

3. Timeline view
   - node count
   - frontier count
   - synthesis count
   - convergence delta

## Workflow

Run DSGE:

```bash
python -m dsge.cli.main run-experiment "How does DSGE work?" --text "..." --text "..."
```

Export replay artifacts:

```bash
python -m dsge.cli.main replay-run experiments/runs/<run_id>
```

This writes replay assets under:

```text
experiments/runs/<run_id>/viz/
```

including:

- `replay.html`
- `timeline.svg`
- `graph-XX.svg`
- `semantic-XX.svg`

## Current Limits

- layouts are stable and replay-oriented, but still intentionally simple
- semantic-space projection is deterministic rather than publication-optimized
- visualization is export-first, not a live dashboard
