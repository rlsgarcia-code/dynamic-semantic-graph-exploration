# Algorithm

This document summarizes the DSGE loop from the paper draft SSOT.

## Iterative Loop

1. **Retrieval**
   - Obtain initial candidate chunks relevant to the query/task.
2. **Graph Construction**
   - Build or update dynamic graph structure with typed nodes/edges.
3. **Relevance Diffusion**
   - Propagate relevance signals through graph neighborhoods.
4. **Frontier Detection**
   - Identify high-utility boundaries for further exploration.
5. **Expansion**
   - Expand selected neighborhoods/chunks under a budget policy.
6. **Synthesis Nodes**
   - Create abstract nodes from clustered local evidence.
7. **Merge/Coarsening**
   - Compress graph to reduce redundancy and control growth.
8. **Iteration Control**
   - Evaluate stopping criteria and repeat until termination.

## Notes

- Implementation details belong in `src/dsge/*` modules.
- Every implementation step should reference the corresponding paper section.
