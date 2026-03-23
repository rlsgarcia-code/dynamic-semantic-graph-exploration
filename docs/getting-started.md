# Getting Started

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .[dev]
pytest
```

## Run the Core Pipeline

```bash
python -m dsge.cli.main run-experiment "How does DSGE work?" \
  --text "DSGE starts with retrieval over chunks." \
  --text "Diffusion and frontier detection guide expansion." \
  --text "Synthesis and coarsening consolidate the graph."
```

## Run a Baseline or Ablation

```bash
python -m dsge.cli.main run-baseline baseline_5_full_dsge \
  "How does DSGE build a semantic map?" \
  --input-path experiments/fixtures/mini-benchmark.json
```

```bash
python -m dsge.cli.main run-ablation ablation_without_diffusion \
  "How does DSGE build a semantic map?" \
  --input-path experiments/fixtures/mini-benchmark.json
```

## Evaluate and Compare Runs

```bash
python -m dsge.cli.main report-run experiments/runs/<run_id> \
  --protocol experiments/fixtures/mini-benchmark.json \
  --query-id q-semantic-map
```

```bash
python -m dsge.cli.main compare-runs experiments/runs/<run_a> experiments/runs/<run_b> \
  --protocol experiments/fixtures/mini-benchmark.json \
  --query-id q-semantic-map \
  --output experiments/reports/comparison.json \
  --csv experiments/reports/comparison.csv
```

## Replay a Run Visually

```bash
python -m dsge.cli.main replay-run experiments/runs/<run_id>
```
