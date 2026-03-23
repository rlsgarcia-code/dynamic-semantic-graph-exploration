# Metrics

Phase 3 implements evaluation-oriented metric families under `src/dsge/metrics/`. These metrics are designed to work primarily from persisted run artifacts and replay snapshots.

## Retrieval Metrics

Module: `src/dsge/metrics/retrieval.py`

Implemented:

- `context_precision`
- `context_recall`
- `context_precision_proxy`
- `context_recall_proxy`

Behavior:

- when a protocol case includes gold `relevant_document_ids`, precision/recall are computed against final retrieved raw chunk provenance
- when gold labels are unavailable, token-overlap proxies are emitted instead

## Graph Structure Metrics

Module: `src/dsge/metrics/graph.py`

Implemented:

- `redundancy_ratio`
- `cluster_purity_proxy`
- `graph_density`
- `graph_diameter`

Notes:

- redundancy uses high pairwise embedding similarity in the final snapshot
- cluster purity is currently a provenance-based proxy over synthesis evidence membership

## Exploration Metrics

Module: `src/dsge/metrics/exploration.py`

Implemented:

- `frontier_utilization`
- `information_gain_proxy`
- `semantic_coverage_proxy`

Notes:

- semantic coverage is exact only relative to protocol documents or observed document ids
- information gain is a graph-growth proxy, not a direct information-theoretic measurement

## Efficiency Metrics

Module: `src/dsge/metrics/efficiency.py`

Implemented:

- `elapsed_seconds`
- `seconds_per_iteration`
- `node_growth_rate`
- `token_efficiency_proxy`

Notes:

- runtime comes from persisted `result.json`
- token efficiency is currently approximated as retained graph nodes per answer token

## Merge Metrics

Module: `src/dsge/metrics/merge.py`

Implemented:

- `merge_compression_ratio`
- `merge_accuracy_proxy`

Notes:

- merge accuracy remains a proxy based on recorded merge/compression events

## Stability Metrics

Module: `src/dsge/metrics/stability.py`

Implemented:

- `diffusion_convergence_max_delta`
- `diffusion_convergence_mean_delta`
- `graph_change`

Notes:

- graph change is derived from edge-set differences across successive snapshots

## Contract Principles

- metrics are downstream of run artifacts
- exact metrics and proxies are labeled separately
- unavailable paper-grade measurements are not presented as exact science
