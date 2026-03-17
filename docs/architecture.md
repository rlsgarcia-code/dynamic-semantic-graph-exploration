# Architecture

## Dynamic Graph Representation

DSGE models context exploration as an evolving semantic graph where each iteration updates node relevance, discovers frontiers, and optionally compresses structure.

Primary representation concerns:
- node identity and provenance
- typed edges with semantic meaning
- per-iteration graph state snapshots

## Node Types

- **Chunk nodes**: atomic evidence units from retrieval/chunking.
- **Synthesis nodes**: higher-level abstractions generated from clustered evidence.
- **Query/control nodes**: optional anchors for prompts, intents, or run metadata.

## Edge Types

- **Semantic edges**: similarity or relatedness links among content nodes.
- **Hierarchical edges**: parent-child abstraction links (chunk to synthesis).
- **Provenance edges**: lineage and traceability across iterations and merges.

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
