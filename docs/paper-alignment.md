# Paper-to-Code Alignment

The paper draft remains the conceptual SSOT. This document maps the current repository to the paper’s methodological structure without claiming full mathematical fidelity.

## Core Method

| Paper Topic | Current Modules |
|---|---|
| Dynamic graph representation | `dsge/core/graph_state.py`, `dsge/core/node_types.py`, `dsge/core/edge_types.py` |
| Retrieval and graph construction | `dsge/retrieval/*`, `dsge/graph/*` |
| Relevance diffusion | `dsge/diffusion/*` |
| Frontier detection and expansion | `dsge/frontier/*`, `dsge/expansion/*` |
| Synthesis and coarsening | `dsge/synthesis/*`, `dsge/coarsening/*` |
| Iterative controller | `dsge/core/controller.py`, `dsge/core/iteration.py` |

## Observability and Semantic Cartography

| Paper Topic | Current Modules |
|---|---|
| Replayable graph state | `dsge/viz/replay.py`, `dsge/viz/snapshots.py` |
| Stable semantic projection | `dsge/viz/projection.py`, `dsge/viz/semantic_space.py` |
| Operational graph and timeline views | `dsge/viz/graph_view.py`, `dsge/viz/timeline.py`, `dsge/viz/dashboard.py` |

## Experimental Evaluation

| Paper Topic | Current Modules |
|---|---|
| Hypotheses H1-H6 | `dsge/evaluation/hypotheses.py` |
| Baseline ladder | `dsge/evaluation/baselines.py`, `experiments/configs/baselines/` |
| Ablations | `dsge/evaluation/ablations.py`, `experiments/configs/ablations/` |
| Protocols and experiment metadata | `dsge/evaluation/protocols.py`, `experiments/fixtures/mini-benchmark.json` |
| Metrics and reporting | `dsge/metrics/*`, `dsge/evaluation/reporting.py` |

## Known Gaps Relative to the Paper

- several metrics remain paper-aligned proxies rather than full benchmark-grade measurements
- the baseline ladder is functional but still evaluated on small local fixtures
- synthesis and merge quality remain heuristic
- this phase adds experiment machinery, not publication-polished results
