# Algorithm

This document summarizes the DSGE loop from the paper draft SSOT.

## Iterative Loop

1. **Retrieval**
   - Chunk a local document collection.
   - Run hybrid retrieval over chunk records to seed the graph.
2. **Graph Construction**
   - Add query, chunk, and synthesis-capable node structures.
   - Add semantic, structural, and provenance/derivation edges.
3. **Relevance Diffusion**
   - Propagate node energy with a restart-style update seeded by query retrieval scores.
4. **Frontier Detection**
   - Identify relevant chunk nodes that still have expansion utility.
5. **Expansion**
   - Retrieve unseen chunks using frontier text plus the original query under an explicit budget.
6. **Synthesis Nodes**
   - Group local neighborhoods and summarize them into synthesis nodes.
7. **Merge/Coarsening**
   - Merge near-duplicate chunk nodes and compress the graph while preserving a minimum chunk floor.
8. **Iteration Control**
   - Save iteration records and graph snapshots, then stop on controller criteria.

## Notes

- Implementation details belong in `src/dsge/*` modules.
- Every implementation step should reference the corresponding paper section.
- The current prototype favors inspectable heuristics over maximal mathematical fidelity where the paper is still underspecified for a first robust prototype.
