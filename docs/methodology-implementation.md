# Implementação da Metodologia DSGE

Este documento descreve **como a metodologia do paper** (SSOT em `docs/deep-research-report.md`) está implementada no repositório, com referências explícitas a **código** e **documentação**. Serve como revisão do estado atual e guia de rastreabilidade paper→código→docs.

---

## 1. Visão geral e SSOT

- **Paper SSOT:** `docs/deep-research-report.md` — seção **Methods** define representação dinâmica do grafo, tipos de nó/aresta, difusão de relevância, detecção de fronteira, expansão, síntese e coarsening.
- **Alinhamento paper→código:** `docs/paper-alignment.md` — tabela de tópicos do paper vs módulos atuais.
- **Arquitetura:** `docs/architecture.md` — princípios, tipos de nó/aresta, mapeamento de módulos e camada de visualização.
- **Loop do algoritmo:** `docs/algorithm.md` — resumo das 8 etapas do pipeline iterativo.

O orquestrador que encadeia todas as etapas é a classe **`DSGEController`** em `src/dsge/core/controller.py`. O método **`run()`** (linhas 138–341) executa o loop end-to-end e retorna um **`DSGERunResult`** (definido em `src/dsge/core/iteration.py`), contendo estado do grafo, registros por iteração, snapshots e resposta final.

---

## 2. Representação dinâmica do grafo (Paper: Methods — Dynamic graph representation)

O paper define \( G(t) = (V(t), E(t)) \) evoluindo ao longo de iterações discretas \( t \).

### 2.1 Estruturas de dados

| Conceito no paper | Implementação | Referência |
|-------------------|---------------|------------|
| Conjunto de nós \( V(t) \) | `state.nodes: dict[str, GraphNode]` | `src/dsge/core/graph_state.py` — classe `GraphState` (linhas 38–48) |
| Conjunto de arestas \( E(t) \) | `state.edges: list[GraphEdge]` + `state.edge_index` | `graph_state.py` — mesmo dataclass |
| Identidade e proveniência de nós | `GraphNode.node_id`, `metadata` (document_id, position, etc.) | `graph_state.py` — classe `GraphNode` (linhas 12–24) |
| Adjacência para difusão | `state.adjacency: dict[str, set[str]]` | `graph_state.py` — `neighbors(node_id)` (linhas 82–84) |

- **Inserção/atualização:** `GraphState.add_node()` e `GraphState.add_edge()` (linhas 50–78) garantem que nós duplicados tenham relevância e metadados mesclados e que arestas não duplicadas sejam indexadas.
- **Snapshot serializável:** `GraphState.snapshot()` (linhas 101–136) produz um dicionário JSON-serializável com nós, arestas e contagens, usado por observabilidade e por `docs/architecture.md` (Runtime Shape).

### 2.2 Tipos de nó (Paper: Node types)

| Tipo no paper | Enum / uso no código | Arquivo |
|---------------|----------------------|---------|
| RawChunkNodes (\( v_c \)) | `NodeType.RAW_CHUNK` (alias `CHUNK`) | `src/dsge/core/node_types.py` (linhas 6–13) |
| SynthesisNodes (\( v_s \)) | `NodeType.SYNTHESIS` | idem |
| Nó âncora da query (seed para difusão) | `NodeType.QUERY` | idem |
| Controle / metadado | `NodeType.CONTROL` | idem |

Cada **`GraphNode`** carrega `node_type`, `text`, `relevance`, `seed_relevance`, `embedding` (opcional) e `metadata` — alinhado à descrição do paper (conteúdo, embedding, proveniência, estatísticas locais).

### 2.3 Tipos de aresta (Paper: Edge types)

| Tipo no paper | Enum / uso no código | Onde é criado |
|---------------|----------------------|----------------|
| Semantic edges (similaridade acima de limiar) | `EdgeType.SEMANTIC` | `src/dsge/graph/builder.py` — `from_hits()` ao conectar chunks por similaridade (linhas 82–101) |
| Structural edges (mesmo documento / adjacência) | `EdgeType.STRUCTURAL` | `builder.py` — adjacência por documento e posição (linhas 103–124) |
| Derivation edges (síntese ← evidência) | `EdgeType.DERIVATION` (alias `HIERARCHICAL`) | `src/dsge/synthesis/synthesis_nodes.py` — `add_synthesis_node()` (linhas 34–45) |
| Provenance (query→chunk recuperado) | `EdgeType.PROVENANCE` | `builder.py` — query→chunk nos hits (linhas 70–79) |

Definição dos enums: `src/dsge/core/edge_types.py` (linhas 6–14).

---

## 3. Corpus, chunking e retrieval (Paper: Dynamic graph representation, Related Work — RAG/DPR/BM25)

### 3.1 Corpus e chunking

- **Documentos:** `DocumentRecord` em `src/dsge/data/models.py` (linhas 9–16) — `document_id`, `text`, `title`, `metadata`.
- **Chunks:** `ChunkRecord` (linhas 29–41) — `chunk_id`, `document_id`, `text`, `position`, `start_word`, `end_word`, etc. Chunking é feito por **`ChunkingStrategy`** (`src/dsge/data/chunking.py`), configurado por **`DataConfig`** em `src/dsge/config/schema.py` (chunk_size_words, chunk_overlap_words, paragraph_first).
- O controller obtém chunks com `self.chunker.chunk_documents(documents)` antes do loop (`controller.py` linha 143).

### 3.2 Retrieval inicial e híbrido

- **Contrato:** `BaseRetriever` em `src/dsge/retrieval/base.py` — `retrieve(query, chunks, top_k)` → `list[RetrievalHit]`.
- **Dense:** `DenseRetriever` em `src/dsge/retrieval/dense.py` — usa **`BaseEmbeddingProvider`** para embedar query e chunks e **`cosine_similarity`** (`src/dsge/embeddings/base.py`); retorna `RetrievalHit` com `dense_score`. Alinhado ao paper (embedding \( \mathbf{e}(c) \), similaridade densa).
- **Lexical:** `LexicalRetriever` em `src/dsge/retrieval/lexical.py` — scoring lexical (token overlap) sobre o mesmo corpus de chunks.
- **Híbrido:** `HybridRetriever` em `src/dsge/retrieval/hybrid.py` — combina dense e lexical com pesos `dense_weight` e `lexical_weight` de **`RetrievalConfig`**, aplica `min_score` e ordena por score fusionado. Usado no controller para **retrieval inicial** (step 0) e para **expansão** (steps > 0).

Configuração: `RetrievalConfig` em `config/schema.py` (top_k, expansion_top_k, dense_weight, lexical_weight, min_score).

---

## 4. Construção do grafo (Paper: Dynamic graph representation, Edge types)

### 4.1 Inserção a partir de retrieval

- **`GraphBuilder`** em `src/dsge/graph/builder.py`:
  - **`ensure_query_node()`** (linhas 21–37): insere um nó `NodeType.QUERY` com id `query::root`, relevância/seed 1.0, usado como semente na difusão.
  - **`from_hits(state, hits, query, iteration)`** (linhas 39–125):
    - Garante o nó query.
    - Para cada hit, cria ou atualiza **RawChunkNode** com `relevance`/`seed_relevance` = score do hit, embedding via **`SimilarityComputer`**.
    - Cria aresta **PROVENANCE** query→chunk com peso baseado no score.
    - Entre chunks, calcula similaridade com **`SimilarityComputer.text_similarity()`**; adiciona **SEMANTIC** edges acima de `semantic_similarity_threshold`, limitando a `max_semantic_neighbors_per_node` por nó.
    - Agrupa chunks por `document_id` e adiciona **STRUCTURAL** edges entre posições adjacentes no mesmo documento.

### 4.2 Similaridade

- **`SimilarityComputer`** em `src/dsge/graph/similarity.py` — usa o **embedding provider** (interface em `embeddings/base.py`) para obter vetores, com cache por texto, e **`cosine_similarity`** para pesos das arestas semânticas. Nenhum módulo fora de `graph/` e `embeddings/` chama APIs de embedding (isolamento de provider).

### 4.3 Pruning

- **`GraphPruner`** em `src/dsge/graph/pruning.py` — `prune_edges(state, max_edges_per_node)` mantém as arestas de maior peso por nó e reconstrói `edge_index` e `adjacency`. O controller chama com `max_semantic_neighbors_per_node + max_structural_edges_per_node` (linha 211), implementando controle de crescimento de vizinhança (paper: growth control).

Configuração: **`GraphConfig`** em `config/schema.py` (semantic_similarity_threshold, query_similarity_threshold, max_semantic_neighbors_per_node, max_structural_edges_per_node).

---

## 5. Difusão de relevância (Paper: Relevance diffusion)

O paper define atualização no estilo PageRank/RWR: \( \boldsymbol{\phi}_t \leftarrow \alpha P_t^\top \boldsymbol{\phi}_t + (1-\alpha)\mathbf{s}_t \), com vetor de semente \( \mathbf{s}_t \) e matriz estocástica \( P_t \).

### 5.1 Inicialização e semente

- **Seed relevance:** Cada chunk recebe `seed_relevance` no **GraphBuilder** a partir do score de retrieval (e do nó query 1.0). Esse valor é usado como semente pessoalizada na difusão.

### 5.2 Propagação

- **`PropagationEngine`** em `src/dsge/diffusion/propagation.py`:
  - **`step(state)`** (linhas 14–27): lê `relevance` atual e `seed_relevance` de cada nó; para cada nó, agrega relevância dos vizinhos normalizada pelo grau de saída (transição tipo random walk); atualiza \( \phi \) com \( (1-\alpha)\,\text{seed} + \alpha\,\text{incoming} \); escreve de volta em `state.nodes[node_id].relevance`. Corresponde à fórmula de restart do paper com matriz derivada da adjacência ponderada.
- **`RelevanceDiffuser`** em `src/dsge/diffusion/relevance.py`:
  - Usa **`DiffusionConfig`** (alpha, max_steps, tolerance).
  - Itera chamando `PropagationEngine.step()` até **ConvergenceChecker** indicar convergência ou atingir `max_steps`.
  - Retorna `(state, convergence_delta)`.

### 5.3 Convergência

- **`ConvergenceChecker`** em `src/dsge/diffusion/convergence.py` — `max_delta(previous, current)` é o máximo dos \( |\phi_{t+1}(v) - \phi_t(v)| \); `has_converged` é True quando max_delta ≤ tolerance. Alinhado ao paper (critério de parada e Appendix — diffusion details).

O controller só executa difusão se **`config.variant.enable_diffusion`** for True; caso contrário anota `diffusion_disabled` no registro da iteração (ablations).

---

## 6. Detecção de fronteira (Paper: Frontier detection)

O paper define nós de fronteira como alta relevância \( \phi_t(v) \) e alto potencial de expansão (ex.: baixa redundância, cobertura esparsa), com score \( F_t(v) = \phi_t(v) \cdot U_t(v) \).

### 6.1 Detecção

- **`FrontierDetector`** em `src/dsge/frontier/detection.py`:
  - **`detect(state)`**: considera apenas `NodeType.RAW_CHUNK`; exclui nós já marcados `metadata["expanded"]`; exige `relevance >= min_relevance` e `degree <= max_degree`. Retorna lista de node_ids candidatos à fronteira. Implementa a noção de “relevância alta + utilidade de expansão” (grau limitado como proxy de região ainda expansível).

### 6.2 Scoring

- **`FrontierScorer`** em `src/dsge/frontier/scoring.py` — **`score(state, frontier_node_ids)`**: combina relevância com “novelty” \( 1/(1+\text{degree}) \) e um bônus de seed_relevance, usando **`FrontierConfig.novelty_weight`**. Equivalente a um proxy para \( U_t(v) \) no paper.

### 6.3 Seleção

- **`FrontierSelector`** em `src/dsge/frontier/selection.py` — **`select(scores, top_k)`**: ordena por score e retorna os `frontier_top_k` primeiros. O controller usa isso para definir os alvos de expansão (`frontier_ids`).

Configuração: **`FrontierConfig`** (min_relevance, max_degree, novelty_weight, frontier_top_k). O controller pode desativar priorização com **`enable_frontier_prioritization`** (fallback: primeiros `frontier_top_k` da lista de fronteira).

---

## 7. Expansão do grafo (Paper: Graph expansion)

O paper prevê formação de queries de expansão a partir dos nós de fronteira e recuperação de até \( k_{\text{expand}} \) novos chunks por fronteira, sujeito a um orçamento global.

### 7.1 Expansão por conteúdo da fronteira

- **`ChunkExpander`** em `src/dsge/expansion/chunk_expansion.py`:
  - **`expand(query, frontier_texts, candidates, already_present_ids, budget)`**: tokeniza query + frontier_texts; para cada candidato fora de `already_present_ids`, calcula overlap lexical (Jaccard-like) com os tokens da fronteira; combina com pesos `lexical_overlap_weight` e `dense_similarity_weight` (ambos aplicados ao mesmo score lexical no código atual); retorna lista ordenada `(score, ChunkRecord)` até o budget. Ou seja, a “expansion query” é implícita via overlap com os textos da fronteira.

### 7.2 Orçamento

- **`ExpansionBudgetManager`** em `src/dsge/expansion/budgeting.py` — `remaining_budget()`, `consume(amount)`; o controller instancia com `max_new_chunks_per_iteration` e consome ao aceitar chunks expandidos.

No controller (linhas 186–205): no step 0 usa retrieval híbrido sobre todo o corpus; nos steps > 0 usa textos dos nós de fronteira selecionados para obter `frontier_texts`, chama o expander com candidatos ainda não vistos e budget; faz retrieval híbrido sobre os chunks expandidos (query + frontier_texts concatenados) e depois **`builder.from_hits()`** para adicionar novos nós/arestas. Há fallback se nenhum chunk for expandido.

Configuração: **`ExpansionConfig`** (max_new_chunks_per_iteration, lexical_overlap_weight, dense_similarity_weight, expansion_hop_limit).

---

## 8. Síntese de nós (Paper: Synthesis node generation)

O paper prevê formação de clusters locais (ex.: estilo DBSCAN), geração de um resumo por cluster e criação de nós de síntese com arestas de derivação.

### 8.1 Clustering

- **`SynthesisClusterer`** em `src/dsge/synthesis/clustering.py`:
  - **`cluster(state, seed_node_ids)`**: para cada seed (nó de fronteira selecionado), forma vizinhança = seed + vizinhos no grafo; descarta se tamanho < `min_cluster_size`; evita clusters muito sobrepostos (Jaccard > 0.6 com clusters já vistos); limita a `max_clusters_per_iteration`. Retorna lista de listas de node_ids. Implementação heurística de “cluster local em torno de fronteiras”, alinhada à ideia de regiões densas no paper.

### 8.2 Resumo

- **`SynthesisSummarizer`** em `src/dsge/synthesis/summarizer.py`:
  - **`summarize(evidence_texts, max_chars)`**: usa **`PromptTemplateRegistry.synthesis_prompt()`** e **`BaseLLMClient.complete()`**; se a resposta for vazia ou degradada (`[degraded-llm]`), usa **`_extractive_summary()`** (concatenação de trechos até max_chars). Respeita degradação graciosa quando não há backend LLM (paper: síntese modular, sem treino).

### 8.3 Inserção de nós de síntese

- **`SynthesisNodeBuilder`** em `src/dsge/synthesis/synthesis_nodes.py`:
  - **`add_synthesis_node(state, synthesis_id, summary, evidence_ids)`**: cria um **`GraphNode`** com `NodeType.SYNTHESIS`, texto = summary, relevância = máximo das relevâncias dos nós de evidência; adiciona **DERIVATION** edges evidência→síntese com metadata `synthesized_from`. Preserva proveniência (paper: derivation edges e pointers para chunks).

O controller só cria síntese se **`enable_synthesis`** for True; caso contrário anota `synthesis_disabled`.

Configuração: **`SynthesisConfig`** (min_cluster_size, max_clusters_per_iteration, max_summary_chars).

---

## 9. Merge e coarsening (Paper: Merge and coarsening, Growth control)

O paper prevê merge de nós muito similares (redundância) e coarsening para limitar tamanho do grafo.

### 9.1 Política de remoção

- **`CoarseningPolicy`** em `src/dsge/coarsening/policies.py` — **`should_remove(node)`**: retorna False para nó query se `preserve_query_node`; caso contrário retorna True se `relevance < min_relevance`. O controller usa isso para definir um conjunto de nós “removíveis” (respeitando nós que ainda têm vizinhos e um piso de chunk nodes preservados).

### 9.2 Merge de chunks similares

- **`GraphMerger`** em `src/dsge/coarsening/merge.py`:
  - **`merge_similar_chunks(state)`**: entre pares de nós RAW_CHUNK do mesmo `document_id`, calcula similaridade de texto via **SimilarityComputer**; se ≥ `merge_similarity_threshold`, consolida no nó da esquerda (relevância máxima, metadata `merged_from`), remove o nó da direita e atualiza edges/adjacency/edge_index. Retorna lista de node_ids mergidos. Alinhado ao paper (merge por similaridade \( \theta_{\text{merge}} \), preservação de proveniência).

### 9.3 Compressão por orçamento de nós

- **`GraphCompressor`** em `src/dsge/coarsening/compression.py`:
  - **`compress(state)`**: se `len(nodes) > max_total_nodes`, ordena nós (prioridade: query > synthesis > chunks por relevância), mantém os primeiros `max_total_nodes`; garante pelo menos **`min_preserved_chunk_nodes`** chunks; remove os demais e reconstrói edges/adjacency. Implementa o “node budget” \( |V(t)| \le B \) do paper.

O controller executa merge e compressão apenas se **`enable_coarsening`** for True; caso contrário anota `coarsening_disabled`.

Configuração: **`CoarseningConfig`** (min_relevance, merge_similarity_threshold, max_total_nodes, min_preserved_chunk_nodes, preserve_query_node).

---

## 10. Controle de iteração e critérios de parada (Paper: Growth control and stopping criteria, End-to-end DSGE loop)

### 10.1 Loop no controller

Em **`DSGEController.run()`** (`controller.py`):

1. **Seed e chunking:** `set_global_seed()`, `chunker.chunk_documents(documents)`.
2. **Retrieval inicial (step 0):** `hybrid.retrieve(query, all_chunks, top_k)`.
3. **Steps > 0:** expansão via `ChunkExpander` + `ExpansionBudgetManager`, depois `hybrid.retrieve()` sobre chunks expandidos.
4. **Graph:** `builder.from_hits(state, candidate_hits, query, iteration)` → `GraphPruner.prune_edges(...)`.
5. **Diffusion:** `diffuser.diffuse(state)` (se habilitado).
6. **Frontier:** `detector.detect(state)` → `scorer.score(state, frontier)` → `selector.select(scores, frontier_top_k)` (ou slice direto se priorização desabilitada).
7. **Synthesis:** para cada cluster de `clusterer.cluster(state, selected)`, `summarizer.summarize()` e `synth_nodes.add_synthesis_node()`.
8. **Coarsening:** política → remoção de nós isolados/removíveis (respeitando piso de chunks) → `merger.merge_similar_chunks(state)` → `compressor.compress(state)`.
9. **Registro:** `IterationRecord` com contagens, ids de fronteira, chunks adicionados, sínteses, merges, `convergence_delta`, `notes`.
10. **Snapshot:** `_build_snapshot()` para visualização/replay; opcionalmente persistência em `output_dir` via **`ArtifactIO`**.
11. **Parada:** se `stop_if_no_new_nodes` e `step + 1 >= min_meaningful_iterations` e nenhum chunk novo foi adicionado, sai do loop.

Após o loop: **`AnswerGenerator.generate(query, state, top_k)`** se **`enable_answer_generation`** for True; senão resposta vazia e nota no último record.

### 10.2 Resultado e observabilidade

- **`DSGERunResult`** (`src/dsge/core/iteration.py`): `run_id`, `query`, `state`, `answer`, `records`, `snapshots`, `elapsed_seconds`, `metadata`, `output_dir`. **`IterationRecord`** inclui `frontier_ids`, `added_chunk_ids`, `synthesized_ids`, `merged_ids`, `convergence_delta`, `notes` — permitindo rastrear por que nós foram adicionados, qual retrieval/iteração os trouxe e qual merge/síntese os alterou (paper: research traceability).

Configuração: **`ControllerConfig`** (max_iterations, random_seed, stop_if_no_new_nodes, min_meaningful_iterations); **`VariantConfig`** (enable_diffusion, enable_frontier_prioritization, enable_synthesis, enable_coarsening, enable_answer_generation) para ablations; **`RunConfig`** (output_dir, persist_artifacts, persist_snapshots).

---

## 11. Geração de resposta e backends (Paper: synthesis/answer; não treino)

- **`AnswerGenerator`** em `src/dsge/llm/answer_generation.py`: ordena nós por relevância, monta contexto com os `top_k` textos, chama **`PromptTemplateRegistry.answer_prompt()`** e **`BaseLLMClient.complete()`**. Em modo degradado devolve texto baseado em evidências. Nenhum algoritmo fora de `llm/` chama APIs de LLM (isolamento de provider).
- **Backends LLM/embedding:** resolvidos em **`llm/base.py`** e **`embeddings/base.py`** com política configurável (openai / ollama / auto); defaults em **`config/defaults.py`**. Documentado em README e em `docs/getting-started.md` (quick start e variáveis de ambiente).

---

## 12. Métricas e avaliação (Paper: Experimental methodology)

- **Hipóteses H1–H6:** definidas em **`src/dsge/evaluation/hypotheses.py`** (classe **`HypothesisSuite`**, **`HypothesisDefinition`** com hypothesis_id, title, description, metric_families, comparison_targets). Alinhadas ao texto do paper em `docs/deep-research-report.md` (Research hypotheses).
- **Métricas:** módulos em **`src/dsge/metrics/`** — retrieval, graph, exploration, efficiency, merge, stability. Descrição do que está implementado (incluindo proxies) em **`docs/metrics.md`** (context precision/recall, redundancy, density, frontier utilization, convergence, etc.).
- **Baselines e ablations:** **`dsge/evaluation/baselines.py`** e **`ablations.py`** definem variantes; **`VariantConfig`** no schema permite desligar difusão, priorização de fronteira, síntese, coarsening e geração de resposta, compatível com o ablation plan do paper. **`docs/experiments.md`** descreve hipóteses, escada de baselines e plano de ablations.

---

## 13. Documentos de referência cruzada

| Documento | Conteúdo |
|-----------|----------|
| `docs/deep-research-report.md` | Paper SSOT — Methods, Experimental methodology, Appendix |
| `docs/paper-alignment.md` | Tabela paper topic → módulos; gaps conhecidos |
| `docs/architecture.md` | Grafo dinâmico, tipos de nó/aresta, runtime shape, viz, module mapping |
| `docs/algorithm.md` | As 8 etapas do loop em prosa |
| `docs/metrics.md` | Famílias de métricas e contratos (retrieval, graph, exploration, efficiency, merge, stability) |
| `docs/experiments.md` | Hipóteses, baselines, ablations, reprodutibilidade |
| `docs/implementation-log.md` | Log de implementação (plano, racional, arquivos, limitações, próximos passos) |

---

## 14. Resumo do mapeamento código ↔ paper

| Etapa do paper | Módulo(s) principal(is) | Classe / função chave |
|----------------|---------------------------|------------------------|
| Dynamic graph \( G(t) \) | `core/graph_state.py` | `GraphState`, `GraphNode`, `GraphEdge` |
| Node/edge types | `core/node_types.py`, `core/edge_types.py` | `NodeType`, `EdgeType` |
| Retrieval (dense/lexical/hybrid) | `retrieval/*.py` | `DenseRetriever`, `LexicalRetriever`, `HybridRetriever` |
| Graph construction | `graph/builder.py`, `graph/similarity.py`, `graph/pruning.py` | `GraphBuilder.from_hits()`, `SimilarityComputer`, `GraphPruner` |
| Relevance diffusion | `diffusion/relevance.py`, `diffusion/propagation.py`, `diffusion/convergence.py` | `RelevanceDiffuser.diffuse()`, `PropagationEngine.step()`, `ConvergenceChecker` |
| Frontier detection | `frontier/detection.py`, `frontier/scoring.py`, `frontier/selection.py` | `FrontierDetector.detect()`, `FrontierScorer.score()`, `FrontierSelector.select()` |
| Graph expansion | `expansion/chunk_expansion.py`, `expansion/budgeting.py` | `ChunkExpander.expand()`, `ExpansionBudgetManager` |
| Synthesis nodes | `synthesis/clustering.py`, `synthesis/summarizer.py`, `synthesis/synthesis_nodes.py` | `SynthesisClusterer.cluster()`, `SynthesisSummarizer.summarize()`, `SynthesisNodeBuilder.add_synthesis_node()` |
| Merge/coarsening | `coarsening/merge.py`, `coarsening/compression.py`, `coarsening/policies.py` | `GraphMerger.merge_similar_chunks()`, `GraphCompressor.compress()`, `CoarseningPolicy.should_remove()` |
| End-to-end loop | `core/controller.py`, `core/iteration.py` | `DSGEController.run()`, `DSGERunResult`, `IterationRecord` |

Este documento deve ser atualizado quando novos módulos forem implementados ou quando a metodologia do paper for refinada, mantendo as referências a arquivos e linhas consistentes com o código atual.
