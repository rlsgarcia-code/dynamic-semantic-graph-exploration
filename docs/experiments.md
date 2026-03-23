# Experiments

## Phase 3 Scope

The repository now supports **artifact-driven experimental evaluation** over persisted DSGE runs. The evaluation layer is downstream of the controller and uses saved `config.json`, `records.json`, `result.json`, and `snapshot-*.json` artifacts.

## Hypotheses

The paper-aligned hypotheses are modeled explicitly in `src/dsge/evaluation/hypotheses.py`:

- `H1`: Context Quality Improvement
- `H2`: Structural Organization of Context
- `H3`: Efficient Exploration of Semantic Space
- `H4`: Improved Token Efficiency
- `H5`: Controlled Graph Growth
- `H6`: Diffusion Stability

Each hypothesis maps to metric families and comparison targets.

## Baseline Ladder

Runnable baselines are defined in `src/dsge/evaluation/baselines.py` and mirrored by JSON configs under `experiments/configs/baselines/`:

- `baseline_1_retrieval_only`
- `baseline_2_retrieval_plus_local_expansion`
- `baseline_3_plus_diffusion`
- `baseline_4_plus_synthesis`
- `baseline_5_full_dsge`

These variants preserve the same package architecture and controller path while toggling stages through `config.variant`.

## Ablations

Runnable ablations are defined in `src/dsge/evaluation/ablations.py` and mirrored by JSON configs under `experiments/configs/ablations/`:

- `ablation_without_diffusion`
- `ablation_without_synthesis`
- `ablation_without_merge`
- `ablation_without_frontier_prioritization`

## Protocols and Fixtures

`src/dsge/evaluation/protocols.py` loads evaluation protocols from JSON. The repository includes a minimal fixture:

- `experiments/fixtures/mini-benchmark.json`

This fixture provides:

- a small document collection
- multiple query cases
- gold `relevant_document_ids`
- optional keyword metadata

## Reporting Workflow

Single-run reporting:

```bash
python -m dsge.cli.main report-run experiments/runs/<run_id> \
  --protocol experiments/fixtures/mini-benchmark.json \
  --query-id q-semantic-map
```

Cross-run comparison:

```bash
python -m dsge.cli.main compare-runs experiments/runs/<run_a> experiments/runs/<run_b> \
  --protocol experiments/fixtures/mini-benchmark.json \
  --query-id q-semantic-map \
  --output experiments/reports/comparison.json \
  --csv experiments/reports/comparison.csv
```

## Outputs

Current Phase 3 reporting produces:

- nested run metric summaries
- flattened metric dictionaries for comparison
- hypothesis-to-metric alignment blocks
- JSON comparison reports
- CSV comparison tables

## Current Limits

- the bundled protocol is intentionally small and toy-sized
- some metrics remain proxies rather than benchmark-grade measurements
- there is not yet a large-scale experiment orchestrator or final paper-table generator
