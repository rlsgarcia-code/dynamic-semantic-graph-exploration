# Evaluation

Phase 3 turns DSGE into a lightweight experimental platform.

## Components

- `src/dsge/evaluation/hypotheses.py`: explicit H1-H6 modeling
- `src/dsge/evaluation/baselines.py`: baseline ladder definitions
- `src/dsge/evaluation/ablations.py`: ablation definitions
- `src/dsge/evaluation/protocols.py`: JSON protocol loading
- `src/dsge/evaluation/reporting.py`: per-run summaries and cross-run comparisons

## CLI Workflow

Run baseline:

```bash
python -m dsge.cli.main run-baseline baseline_5_full_dsge \
  "How does DSGE build a semantic map?" \
  --input-path experiments/fixtures/mini-benchmark.json
```

Run ablation:

```bash
python -m dsge.cli.main run-ablation ablation_without_diffusion \
  "How does DSGE build a semantic map?" \
  --input-path experiments/fixtures/mini-benchmark.json
```

Evaluate one run:

```bash
python -m dsge.cli.main report-run experiments/runs/<run_id> \
  --protocol experiments/fixtures/mini-benchmark.json \
  --query-id q-semantic-map
```

Compare runs:

```bash
python -m dsge.cli.main compare-runs experiments/runs/<run_a> experiments/runs/<run_b> \
  --protocol experiments/fixtures/mini-benchmark.json \
  --query-id q-semantic-map
```

## Design Notes

- evaluation uses saved artifacts rather than rerunning the algorithm where possible
- metric proxies are labeled as proxies
- comparison outputs are JSON/CSV friendly and intended for later reporting layers
