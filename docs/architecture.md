# Architecture

## Dynamic Graph Representation

DSGE models context exploration as an evolving semantic graph where each iteration updates node relevance, discovers frontiers, and optionally compresses structure.

Primary representation concerns:
- node identity and provenance
- typed edges with semantic meaning
- per-iteration graph state snapshots

## Node Types

- **Raw chunk nodes**: atomic evidence units from retrieval/chunking.
- **Synthesis nodes**: higher-level abstractions generated from clustered evidence.
- **Query nodes**: anchors for query relevance and diffusion seeding.
- **Control nodes**: reserved for future execution metadata.

## Edge Types

- **Semantic edges**: similarity or relatedness links among content nodes.
- **Structural edges**: same-document adjacency links among chunk nodes.
- **Derivation edges**: parent-child abstraction links between evidence and synthesis.
- **Provenance edges**: lineage and traceability across iterations and merges.

## Runtime Shape

The current prototype implements:

- local document loading and chunking in `dsge.data`
- hybrid initial retrieval plus frontier-driven expansion retrieval
- query-anchor insertion, semantic edges, and structural edges
- restart-style relevance diffusion over the evolving graph
- frontier scoring based on relevance and novelty proxies
- synthesis node creation with LLM-backed or extractive degraded summaries
- merge/compression with run snapshots saved per iteration
- visualization-ready snapshots with stage markers and replay events
- replay/export tooling that renders graph, semantic-space, and timeline views from saved runs

## Visualization Layer

Visualization stays downstream of the algorithm:

1. run DSGE
2. persist artifacts and snapshots
3. load snapshots through `dsge.viz.replay`
4. derive stable 2D positions with `dsge.viz.projection`
5. render replay/export artifacts with `dsge.viz.dashboard`

This preserves modularity and keeps semantic cartography inspectable and reproducible.

## Module Mapping

- `dsge.core`: graph state, iteration records, and top-level controller.
- `dsge.retrieval`: dense/lexical/hybrid retrieval interfaces.
- `dsge.graph`: graph building, adjacency updates, similarity, pruning.
- `dsge.diffusion`: relevance propagation and convergence checks.
- `dsge.frontier`: frontier detection, scoring, and selection.
- `dsge.expansion`: neighborhood/chunk expansion with budgeting.
- `dsge.synthesis`: clustering, summarization, synthesis node creation.
- `dsge.coarsening`: merge/compression and policy definitions.
- `dsge.metrics`: retrieval/graph/exploration/efficiency/merge/stability metrics.
- `dsge.evaluation`: hypotheses, baselines, ablations, protocols, reporting.
- `dsge.embeddings`, `dsge.llm`, `dsge.data`, `dsge.viz`, `dsge.utils`, `dsge.cli`: supporting layers.
