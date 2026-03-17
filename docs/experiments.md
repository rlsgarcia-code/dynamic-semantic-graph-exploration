# Experiments

## Research Hypotheses

- H1: Iterative graph exploration improves contextual relevance.
- H2: Synthesis/coarsening improves structure without harming quality.
- H3: Frontier-driven expansion is more efficient than naive expansion.

## Baseline Ladder

- Dense-only retrieval baseline
- Hybrid retrieval baseline
- Non-diffusion graph expansion baseline
- Full DSGE pipeline baseline

## Ablation Plan

- Remove diffusion stage
- Remove frontier utility scoring
- Remove synthesis nodes
- Remove merge/coarsening stage

## Reproducibility Notes

- Fix random seeds and log all configs.
- Track dataset versions and prompt templates.
- Store run metadata in `experiments/runs/`.
