# Dynamic Semantic Graph Exploration (DSGE)

DSGE is a research-oriented Python package implementing a modular prototype of **Dynamic Semantic Graph Exploration: Iterative Context Building via Diffusion, Frontiers, and Hierarchical Synthesis**.

The conceptual SSOT is the draft PDF in `docs/`. The operational SSOT is `docs/guardrails.md`.

## Current Phase

The repository is now a **Phase 3 experimental evaluation prototype**:

- Phase 1: end-to-end core algorithm over local document collections
- Phase 2: replay/export visualization and semantic cartography
- Phase 3: baseline ladder, ablation toggles, metric summaries, and artifact-driven experiment reporting

## Invariant Pipeline

1. retrieval
2. graph construction
3. relevance diffusion
4. frontier detection
5. graph expansion
6. synthesis node generation
7. merge/coarsening
8. iterative repetition

## What Works Today

- local ingestion from `.txt`, `.md`, `.json`, `.jsonl`, or directories
- typed config surface and OpenAI/Ollama backend resolution for LLMs and embeddings
- degraded mode when LLM is unavailable
- persisted run artifacts and replayable snapshots
- replay/export views under `viz/`
- hypothesis-aligned metrics under `src/dsge/metrics/`
- runnable baseline ladder and ablations under `src/dsge/evaluation/`
- JSON/CSV reporting over saved runs

## Quick Start

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .[dev]
pytest
```

Run the full pipeline on inline text:

```bash
python -m dsge.cli.main run-experiment "How does DSGE work?" \
  --text "DSGE begins with retrieval over chunked evidence." \
  --text "Diffusion and frontier detection guide graph expansion." \
  --text "Synthesis and coarsening stabilize the semantic map."
```

Run a named baseline:

```bash
python -m dsge.cli.main run-baseline baseline_5_full_dsge \
  "How does DSGE build a semantic map?" \
  --input-path experiments/fixtures/mini-benchmark.json
```

Evaluate a saved run:

```bash
python -m dsge.cli.main report-run experiments/runs/<run_id> \
  --protocol experiments/fixtures/mini-benchmark.json \
  --query-id q-semantic-map
```

Compare multiple runs:

```bash
python -m dsge.cli.main compare-runs experiments/runs/<run_a> experiments/runs/<run_b> \
  --protocol experiments/fixtures/mini-benchmark.json \
  --query-id q-semantic-map \
  --output experiments/reports/comparison.json \
  --csv experiments/reports/comparison.csv
```

Export replay artifacts:

```bash
python -m dsge.cli.main replay-run experiments/runs/<run_id>
```

## Repository Structure

- `src/dsge/`: core package
- `tests/`: unit and integration tests
- `experiments/`: configs, fixtures, reports, and persisted runs
- `docs/`: architecture, algorithm, metrics, experiments, reproducibility, and status audit

## Current Limits

- metrics are still a mix of exact measures and paper-aligned proxies
- the bundled benchmark assets are intentionally small
- synthesis/merge quality remains heuristic relative to the paper’s long-term ambition

See `docs/experiments.md`, `docs/metrics.md`, `docs/reproducibility.md`, and `docs/status-audit.md` for details.
