# Dynamic Semantic Graph Exploration (DSGE)

DSGE is a research-oriented Python package scaffold for implementing the method described in the draft paper **"Dynamic Semantic Graph Exploration: Iterative Context Building via Diffusion, Frontiers, and Hierarchical Synthesis"**.

The paper draft is treated as the **single source of truth (SSOT)** for algorithm behavior. This repository currently provides architecture, module boundaries, and documentation-ready placeholders so the implementation can proceed with traceability and reproducibility.

## Project Goal

- Build an iterative semantic exploration system over a dynamic graph.
- Organize retrieval, diffusion, frontier expansion, synthesis, and coarsening into clear modules.
- Enable rigorous experimentation with hypotheses, baselines, ablations, and metrics.

## Relation to the Paper

- Method definitions come from `docs/deep-research-report.md`.
- Repository architecture is guided by `docs/recommended_repo_structure.md`.
- When there is ambiguity, **paper definitions take precedence**.

## Algorithm Overview

At a high level, each iteration follows:

1. Retrieve seed chunks from the corpus.
2. Build/update the semantic graph.
3. Diffuse relevance over nodes/edges.
4. Detect exploration frontiers.
5. Expand promising neighborhoods under budget.
6. Create synthesis nodes from local evidence.
7. Merge/coarsen graph regions to control growth.
8. Check stopping criteria and continue if needed.

## Repository Structure

- `src/dsge/`: package source code (scaffold only; no algorithm logic yet).
- `tests/`: unit, integration, and fixture organization.
- `experiments/`: run configs, outputs, reports, and notebooks.
- `docs/`: architecture, algorithm, metrics, experiments, and alignment docs.
- `paper/`: manuscript support files, notes, and assets.
- `scripts/`: helper scripts for setup and experiment routines.

## Quick Start

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .[dev]
make test
```

## Research Scope

This scaffold intentionally excludes production logic, model implementations, and external API integrations. It is designed to support:

- staged algorithm implementation with section-level traceability;
- experiment-first development;
- reproducible research workflows.

## License

See `LICENSE`.
