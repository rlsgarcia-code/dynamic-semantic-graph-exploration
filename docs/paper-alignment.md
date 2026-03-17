# Paper-to-Code Alignment

| Paper Section | Topic | Planned Modules |
|---|---|---|
| Introduction / Related Work | Scope and positioning | `docs/`, `evaluation/` planning docs |
| Methods: Dynamic graph representation | Graph state and typed structure | `dsge/core/graph_state.py`, `dsge/core/node_types.py`, `dsge/core/edge_types.py`, `dsge/graph/*` |
| Methods: Relevance diffusion | Relevance propagation | `dsge/diffusion/relevance.py`, `dsge/diffusion/propagation.py`, `dsge/diffusion/convergence.py` |
| Methods: Frontier detection | Exploration boundaries | `dsge/frontier/detection.py`, `dsge/frontier/scoring.py`, `dsge/frontier/selection.py` |
| Methods: Graph expansion | Neighborhood growth | `dsge/expansion/chunk_expansion.py`, `dsge/expansion/neighborhood.py`, `dsge/expansion/budgeting.py` |
| Methods: Synthesis node generation | Hierarchical abstraction | `dsge/synthesis/clustering.py`, `dsge/synthesis/summarizer.py`, `dsge/synthesis/synthesis_nodes.py` |
| Methods: Merge and coarsening | Graph compression | `dsge/coarsening/merge.py`, `dsge/coarsening/compression.py`, `dsge/coarsening/policies.py` |
| Methods: End-to-end DSGE loop | Stage orchestration | `dsge/core/controller.py`, `dsge/core/iteration.py`, `dsge/cli/run_experiment.py` |
| Experimental Methodology | Hypotheses, baselines, ablations, metrics | `dsge/evaluation/*`, `dsge/metrics/*`, `docs/experiments.md`, `docs/metrics.md` |
| Appendix notes | Diffusion/frontier/merge details | `dsge/diffusion/*`, `dsge/frontier/*`, `dsge/coarsening/*` |
