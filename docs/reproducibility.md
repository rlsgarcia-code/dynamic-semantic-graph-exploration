# Reproducibility

## Artifact Contract

Each persisted run under `experiments/runs/<run_id>/` is the primary reproducibility unit.

Current artifacts:

- `config.json`
- `records.json`
- `result.json`
- `snapshot-00.json`, `snapshot-01.json`, ...
- optional replay exports under `viz/`

## Required Metadata for Comparison

Phase 3 reporting expects the run artifacts to preserve:

- `run_id`
- query text
- effective config
- iteration summaries
- final graph snapshot
- variant name
- elapsed runtime

Additional comparison context is taken from:

- evaluation protocol dataset name
- query id
- seed
- backend/model fields in the saved config

## Protocols

Evaluation protocols are JSON files loaded via `src/dsge/evaluation/protocols.py`.

They define:

- a named dataset
- a seed
- documents
- evaluation cases
- optional metadata

## Recommended Workflow

1. Run DSGE, a baseline, or an ablation with persisted artifacts enabled.
2. Keep the run directory unchanged.
3. Evaluate the run with `report-run`.
4. Compare multiple runs with `compare-runs`.
5. Save JSON/CSV reports under `experiments/reports/`.

## Practical Notes

- deterministic seeds are already recorded in the config
- comparisons are fairest when runs use the same protocol and query id
- replay/export artifacts remain downstream and should not be treated as the source of metric truth
