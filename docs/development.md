# Development

## Principles

- The paper draft is SSOT for algorithm behavior.
- `docs/guardrails.md` is the operational SSOT.
- Implement incrementally, one module/stage at a time.
- Keep tests and docs updated with each implementation step.
- Preserve modular boundaries and provider isolation.

## Commands

```bash
make install
make test
PYTHONPATH=src python -m dsge.cli.main run-experiment "What is DSGE?" --text "DSGE builds semantic graphs."
```

Current verification baseline:

- meaningful end-to-end controller execution on toy corpora
- structured run artifacts saved under `experiments/runs/<run_id>/`
- unit/integration coverage for data loading, chunking, retrieval, graphing, diffusion, frontier selection, synthesis fallback, and non-empty controller runs
