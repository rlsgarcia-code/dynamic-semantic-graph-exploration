# Log de Implementacao do Prototipo DSGE

## Plano executado

1. Substituir scaffolds por contratos tipados em `config`, `data` e `core`.
2. Implementar providers minimos de LLM/embeddings com isolamento de chamadas externas.
3. Conectar pipeline iterativo: retrieval -> graph -> diffusion -> frontier -> expansion -> synthesis -> coarsening.
4. Criar interfaces funcionais basicas de metricas e avaliacao.
5. Expor CLI minima para `run-experiment` e `build-graph`.
6. Cobrir pontos criticos com testes unitarios/integracao.

## Racional tecnico

- Mantive implementacao minimalista para validar interacao entre modulos sem acoplamento forte.
- Preservei TODOs/docstrings com mapeamento para etapas do paper (SSOT).
- Segui isolamento de provider: apenas `llm/` e `embeddings/` fazem chamadas HTTP.
- Implementei degradacao graciosa no LLM para `auto` sem backend disponivel usando `NullLLMClient`.
- Para embeddings em `auto`, adicionei fallback local hash-based para permitir execucao offline do prototipo.

## Arquivos modificados

- `src/dsge/config/schema.py`
- `src/dsge/config/defaults.py`
- `src/dsge/config/__init__.py`
- `src/dsge/llm/base.py`
- `src/dsge/llm/prompts.py`
- `src/dsge/llm/answer_generation.py`
- `src/dsge/embeddings/base.py`
- `src/dsge/embeddings/local.py`
- `src/dsge/embeddings/remote.py`
- `src/dsge/data/models.py`
- `src/dsge/core/node_types.py`
- `src/dsge/core/edge_types.py`
- `src/dsge/core/graph_state.py`
- `src/dsge/retrieval/base.py`
- `src/dsge/retrieval/dense.py`
- `src/dsge/retrieval/lexical.py`
- `src/dsge/retrieval/hybrid.py`
- `src/dsge/graph/builder.py`
- `src/dsge/graph/similarity.py`
- `src/dsge/graph/adjacency.py`
- `src/dsge/graph/pruning.py`
- `src/dsge/diffusion/relevance.py`
- `src/dsge/diffusion/propagation.py`
- `src/dsge/diffusion/convergence.py`
- `src/dsge/frontier/detection.py`
- `src/dsge/frontier/scoring.py`
- `src/dsge/frontier/selection.py`
- `src/dsge/expansion/chunk_expansion.py`
- `src/dsge/expansion/neighborhood.py`
- `src/dsge/expansion/budgeting.py`
- `src/dsge/synthesis/clustering.py`
- `src/dsge/synthesis/summarizer.py`
- `src/dsge/synthesis/synthesis_nodes.py`
- `src/dsge/coarsening/merge.py`
- `src/dsge/coarsening/compression.py`
- `src/dsge/coarsening/policies.py`
- `src/dsge/core/iteration.py`
- `src/dsge/core/controller.py`
- `src/dsge/metrics/retrieval.py`
- `src/dsge/metrics/graph.py`
- `src/dsge/metrics/exploration.py`
- `src/dsge/metrics/efficiency.py`
- `src/dsge/metrics/merge.py`
- `src/dsge/metrics/stability.py`
- `src/dsge/evaluation/protocols.py`
- `src/dsge/evaluation/hypotheses.py`
- `src/dsge/evaluation/baselines.py`
- `src/dsge/evaluation/ablations.py`
- `src/dsge/evaluation/reporting.py`
- `src/dsge/cli/main.py`
- `src/dsge/cli/run_experiment.py`
- `src/dsge/cli/build_graph.py`
- `src/dsge/utils/logging.py`
- `src/dsge/utils/seeds.py`
- `src/dsge/utils/io.py`
- `src/dsge/utils/timing.py`
- `tests/conftest.py`
- `tests/unit/test_config_resolution.py`
- `tests/unit/test_backend_selection.py`
- `tests/unit/test_embeddings_interface.py`
- `tests/unit/test_graph_construction.py`
- `tests/unit/test_diffusion_convergence.py`
- `tests/integration/test_controller_smoke.py`

## Limitacoes conhecidas

- Chamadas remotas OpenAI/Ollama foram implementadas com `urllib` sem retries/backoff.
- Graph builder e coarsening sao heuristicas simples para prototipo.
- Sumarizacao e resposta ainda nao usam citacoes estruturadas por proveniencia.
- Nao ha persistencia de snapshots por iteracao.

## Proximos passos

1. Alinhar funcoes de scoring/diffusion com definicoes matematicas finais do paper.
2. Incluir chunking real de documentos longos e multi-hop expansion.
3. Adicionar testes com fixtures de corpus e cenarios de ablation.
4. Instrumentar custo/latencia de providers remotos.
