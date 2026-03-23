# DSGE Status Audit

Date: 2026-03-17

## Repository Summary

DSGE is now a **usable Phase 3 experimental evaluation prototype**. The repository preserves the modular Phase 1 core algorithm, the Phase 2 replay/export visualization stack, and now adds a first runnable evaluation layer over persisted artifacts.

Current maturity:

- core algorithm: usable prototype
- replay/visualization: usable prototype
- evaluation: usable first-pass research machinery

## Module-by-Module Status

| Area | Status | Notes |
|---|---|---|
| Config | Usable | Typed dataclasses, backend policy resolution, and `variant` toggles for baselines/ablations |
| LLM backends | Partial-to-usable | OpenAI/Ollama isolation plus degraded mode; still lightweight prompt/report semantics |
| Embeddings backends | Partial-to-usable | OpenAI/Ollama isolation and deterministic local fallback |
| Data | Usable | Real local ingestion and chunking for small corpora |
| Retrieval | Usable prototype | Dense, lexical, and hybrid retrieval work on local chunk collections |
| Graph construction | Usable prototype | Non-empty graph state with provenance-carrying nodes and edges |
| Diffusion | Usable prototype | Iterative relevance propagation with convergence diagnostics |
| Frontier detection | Partial | Heuristic but functional frontier scoring/selection |
| Expansion | Partial | Budgeted local expansion exists, still heuristic |
| Synthesis | Partial | Real synthesis nodes exist, with degraded summarization path |
| Coarsening | Partial | Functional minimum with preservation floor, still heuristic |
| Controller | Usable | Multi-iteration runs, structured artifacts, snapshot persistence, variant-aware stage gating |
| Visualization | Usable prototype | Replay loader, stable projection, graph/space/timeline views, HTML export |
| Metrics | Usable first pass | Retrieval, graph, exploration, efficiency, merge, and stability families implemented |
| Evaluation | Usable first pass | Hypotheses, baselines, ablations, protocols, reporting, and comparison over saved runs |
| CLI | Usable | Core runs, replay export, baseline/ablation execution, single-run report, multi-run compare |
| Tests | Usable | Core, replay, evaluation variants, and reporting contracts covered |
| Docs | Partial-to-usable | Updated for current phases; still conservative about remaining research gaps |

## Architectural Consistency Check

Consistent with the paper and `docs/guardrails.md`:

- the invariant pipeline remains explicit in the controller
- provider isolation remains limited to `llm/` and `embeddings/`
- evaluation is downstream of persisted artifacts
- visualization remains downstream of persisted artifacts
- modular package boundaries are preserved

Current paper-aligned but simplified areas:

- frontier utility modeling
- synthesis quality
- merge/coarsening semantics
- several evaluation metrics, which are implemented as explicit proxies rather than benchmark-grade measurements

## Risks

1. Metric quality is mixed. Several reported values are intentionally proxies.
2. Experimental fixtures are still small and toy-oriented.
3. Baseline and ablation machinery is now runnable, but not yet exercised over a broader benchmark suite.
4. Synthesis and merge provenance are usable but still thinner than an eventual paper-ready methodology would require.

## Recommended Next Actions

1. Expand protocol and dataset assets under `experiments/` without changing the current contracts.
2. Improve frontier, synthesis, and merge provenance only where evaluation quality clearly benefits.
3. Add richer benchmark-oriented metrics once stronger datasets are available.
4. Keep docs conservative and avoid claiming publication-ready results before the experiment suite matures.
