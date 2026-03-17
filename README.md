# Dynamic Semantic Graph Exploration (DSGE)

DSGE is a research-oriented Python package implementing a first functional prototype of the method described in the draft paper **"Dynamic Semantic Graph Exploration: Iterative Context Building via Diffusion, Frontiers, and Hierarchical Synthesis"**.

The paper draft is treated as the **single source of truth (SSOT)** for algorithm behavior. This repository provides a modular prototype with end-to-end loop orchestration, while preserving traceability and experimentability.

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

- `src/dsge/`: package source code for the first working prototype.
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

This prototype intentionally avoids production-grade infrastructure and focuses on research iteration. It is designed to support:

- section-level traceability to the paper;
- experiment-first development and ablations;
- reproducible research workflows with configurable backends.

## License

See `LICENSE`.
