# Estratégias para implementar um recurso de Deep Research em um chat conversacional

## Resumo executivo

Um recurso de “deep research” em um chat conversacional (no estilo de ChatGPT/Copilot/Claude) é, na prática, um **pipeline “agentic RAG”**: o sistema **planeja**, **busca** (em fontes internas e/ou web), **lê/segmenta**, **recupera evidências**, **re-ordena**, **gera uma resposta fundamentada** e **exibe atribuição/proveniência** (citações) com boa observabilidade e controles de custo/latência. A literatura de RAG formaliza a ideia central: combinar “memória paramétrica” do modelo com “memória não-paramétrica” via um índice recuperável, com benefícios em factualidade, atualização e potencial de proveniência. citeturn0search0turn0search4

As decisões arquiteturais variam fortemente com três restrições não especificadas: **orçamento**, **escala esperada (QPS/concor­rência)** e **tipos de dados** (PDFs, HTML, documentos office, e-mails, bases SQL, tickets, etc.). Este relatório assume um cenário típico de produto: (i) multiusuário, (ii) necessidade de **baixa alucinação** e **citações**, (iii) crescimento gradual de volume de dados e tráfego, e (iv) desenvolvimento em **Python** com frameworks consolidados (LangChain/LangGraph, LlamaIndex, Haystack, Semantic Kernel, DSPy), e bancos vetoriais (Milvus, Pinecone, Weaviate, Chroma/FAISS). citeturn3search23turn3search12turn3search1turn7search5

Recomendação síntese (para “melhor prática de mercado” com flexibilidade): começar com **RAG híbrido (BM25 + denso)**, incluir **reranking** e **instrumentação completa** desde o MVP; usar uma **orquestração baseada em workflow** (ex.: LangGraph ou pipelines Haystack) para tornar o deep research determinístico, auditável e escalável; escolher o **vetor store** conforme escala/operação (FAISS/Chroma para protótipo e dev local; Milvus/Weaviate para self-host/cloud com mais controle; Pinecone para “managed”/serverless com menor carga operacional) e implementar uma camada de **governança LGPD** (classificação/PII, criptografia, controle de acesso, trilha de auditoria, incidentes), alinhada às diretrizes da ANPD e boas práticas de logs/controles. citeturn1search2turn9search6turn10search0turn10search4turn10search11turn10search3

---

## Objetivos e casos de uso

O “deep research” geralmente aparece quando as respostas precisam ser **(a)** mais confiáveis, **(b)** verificáveis (com fontes), **(c)** abrangentes (multi-documento/multi-fonte) e **(d)** atualizáveis (mudam com o tempo). Em RAG clássico, o sistema busca alguns trechos e gera uma resposta; em “deep research”, o sistema tende a operar em **múltiplos passos**, refinando consultas, combinando estratégias de recuperação e às vezes acionando fallback (ex.: web search) quando a base interna não atende. Essa diferenciação está explícita em guias modernos: por exemplo, uma abordagem “RAG agent” que decide quando recuperar vs. responder diretamente, contrastando com cadeias mais simples de 1–2 chamadas de LLM. citeturn3search30turn7search16turn3search31

Em produto, os objetivos típicos podem ser organizados por “risco” e “valor”:

**Fidelidade e redução de alucinação (high-stakes QA).** RAG e suas variantes são frequentemente motivados por reduzir dependência do conhecimento “fixo” do modelo e apoiar respostas com contexto recuperado. Frameworks de avaliação de RAG também tratam explicitamente “faithfulness”/fidelidade e relevância de contexto como dimensões críticas. citeturn0search0turn6search0turn6search2

**Pesquisa corporativa e suporte ao trabalho (enterprise search + chat).** O chat se torna uma “camada de linguagem natural” sobre documentos, wikis, tickets, contratos e repositórios. Isso exige isolamento por usuário/tenant e filtragem por metadados/permissões durante a recuperação. Funcionalidades nativas como multi-tenancy com isolamento por shard são relevantes nesse cenário. citeturn2search2turn2search14turn1search7

**Síntese e relatórios com citações (reports-as-output).** Deep research normalmente produz um artefato (resumo executivo + análise) com notas, citações e rastreabilidade. Isso se aproxima do que a comunidade chama de “agentic RAG” (pipeline com planejamento, múltiplas consultas e fallback), e é suportado por frameworks com orquestração e persistência de estado. citeturn7search5turn3search24

**Atualização e auditoria contínuas.** O modelo não “aprende” automaticamente seus documentos novos; a pipeline de ingestão/indexação precisa ser confiável e reprocessável. Frameworks de ingestão destacam estágios típicos (carregar → transformar → indexar/armazenar), e alguns oferecem deduplicação e cache de transformações. citeturn3search19turn3search9

**Consideração de idioma (Português).** Para português, dois pontos são decisivos: (1) qualidade de embeddings multilíngues e (2) tokenização/stemming para busca lexical (BM25). Modelos multilíngues recentes (open e comerciais) enfatizam desempenho fora do inglês, e benchmarks amplos mostram que não há um único embedding “dominante” em todas as tarefas, reforçando a necessidade de validação empírica no seu domínio. citeturn4search0turn5search2turn6search1

---

## Arquiteturas de referência e componentes modulares

A forma mais útil de pensar arquitetura é separar “deep research” em **componentes intercambiáveis**, com contratos claros (inputs/outputs) e instrumentação transversal. Isso permite evoluir do MVP para produção sem reescrever tudo.

### Opções de arquitetura

**Monólito modular (início rápido).** Uma API (ex.: FastAPI) chama um “Research Orchestrator” no mesmo serviço; ingestão roda em background (fila simples) e o vetor store pode ser local (Chroma/FAISS). É mais simples para iterar, mas tende a pressionar o runtime quando o volume cresce.

**Serviços separados (produção).** Separar: (a) serviço de chat/sessões, (b) serviço de orquestração (workflows), (c) serviço de recuperação (retrieval + rerank), (d) ingestão/indexação (ETL), (e) armazenamentos (docstore + vector store). Essa separação facilita escalonar ingestão e retrieval independentemente e aplicar políticas de segurança por camada. A prática de “agent/workflow frameworks” (p.ex., LangGraph) enfatiza persistência e execução durável para fluxos long-running. citeturn7search5turn7search21

**Pipeline determinística vs. agente livre.** Para “deep research”, é comum preferir workflow com nós bem definidos (query rewrite → retrieve → rerank → synthesize → cite) e rotas condicionais, em vez de um agente totalmente livre, por previsibilidade e custo. Essa distinção aparece explicitamente na documentação (“Workflows têm caminhos pré-determinados; agents são dinâmicos”). citeturn7search2

### Componentes recomendados (com responsabilidades)

**Ingestão e normalização.** Conectores (arquivos, web, APIs), parsing (PDF/HTML), limpeza, enriquecimento (idioma, data, autor), chunking, embeddings, upsert no vector store, e armazenamento do texto “fonte” em docstore. A visão “load → transform → index/store” é padrão em frameworks de contexto/“RAG loading”. citeturn3search19

**Retrieval (sparse/dense/hybrid) + reranking.** Recuperar candidatos com BM25/denso/híbrido, aplicar filtros de metadados/permissões e então rerank (cross-encoder, ColBERT-style, ou reranker dedicado). A própria noção de combinar “keyword (BM25F)” com “vector” e fundir resultados é documentada em vector DBs modernos. citeturn1search2turn1search10turn9search6

**Orquestração LLM (prompts, ferramentas, roteamento, memória).** Gerenciar chamadas a modelos, tool-calling (busca web, navegadores, conectores), templates, validação/estruturação de saída, streaming e fallback. Frameworks como Semantic Kernel dão ênfase a plugins/funções orquestráveis e agentes; LangChain/LangGraph fornecem primitivas de RAG e fluxos stateful. citeturn3search2turn3search8turn7search16turn3search30

**Caching.** Cache de embeddings (evitar recomputar), cache de resultados de retrieval, cache semântico de respostas e cache de transformações na ingestão. Alguns pipelines de ingestão expõem cache e deduplicação via docstore. citeturn3search9

**Feedback loop.** Coletar sinais (👍/👎, “fontes insuficientes”, correções), logs estruturados e datasets para reavaliação automática (RAGAS/ARES) e ajustes (chunking, retriever, modelos). O ecossistema tem frameworks dedicados a medir relevância/fidelidade do RAG sem ground truth e a produzir diagnósticos por componente. citeturn6search0turn6search2turn6search3

### Diagramas de referência (Mermaid)

```mermaid
flowchart TB
  U[Usuário no Chat UI] --> API[Chat API]
  API --> ORCH[Research Orchestrator / Workflow]

  ORCH -->|1. Entender tarefa e planejar| PLAN[Planner / Query Router]
  PLAN -->|2. Consultas| RET[Retrieval Service]

  subgraph Knowledge[Knowledge Layer]
    DOC[(Docstore: texto/artefatos)] 
    VDB[(Vector Store: embeddings + metadados)]
    SPARSE[(Índice lexical: BM25/BM25F)]
  end

  RET -->|BM25| SPARSE
  RET -->|Dense| VDB
  RET -->|Filtros/ACL| VDB
  RET -->|Buscar texto fonte| DOC
  RET -->|Top-k + evidências| ORCH

  ORCH -->|3. Rerank e construir contexto| CTX[Context Builder + Reranker]
  CTX -->|4. Prompt com evidências| LLM[LLM Provider / Hosting]
  LLM -->|Resposta + citações estruturadas| ORCH

  ORCH -->|5. Resposta| API --> U

  ORCH --> OBS[Observabilidade: logs/traces/metrics]
  ORCH --> CACHE[(Caches: emb/retrieval/LLM)]
  ING[Ingestão/Indexação] --> DOC
  ING --> VDB
  ING --> SPARSE
```

```mermaid
sequenceDiagram
  participant User as Usuário
  participant App as Chat API
  participant Orch as Orquestrador
  participant Ret as Retrieval
  participant VDB as Vector DB
  participant LLM as LLM
  participant Obs as Observabilidade

  User->>App: Pergunta (modo deep research)
  App->>Orch: Criar job de pesquisa + contexto da conversa
  Orch->>Ret: Query rewrite + busca híbrida (sparse+dense) + filtros ACL
  Ret->>VDB: topK dense query + where(metadata)
  Ret->>Ret: BM25/BM25F + fusão (RRF/score fusion)
  Ret-->>Orch: Evidências (trechos + metadados + scores)
  Orch->>LLM: Prompt com evidências + instruções de citação
  LLM-->>Orch: Resposta estruturada (texto + lista de fontes)
  Orch->>Obs: Logs/Traços (latência, custo, cobertura de fontes)
  Orch-->>App: Resposta final + cards de proveniência
  App-->>User: Resposta com citações
```

---

## Recuperação, indexação e desenho de esquema

Esta seção trata do “motor” do deep research: como os documentos entram, como são indexados e como são recuperados com precisão e bom custo.

### Recuperação esparsa (BM25/BM25F)

BM25 é um dos algoritmos mais bem estabelecidos no arcabouço probabilístico de IR. A revisão “BM25 and Beyond” descreve a base conceitual e variantes como BM25F (campos), que são diretamente relevantes quando seus documentos têm estrutura (título, seção, corpo). citeturn0search5turn0search21

**Quando BM25 brilha no deep research:** nomes próprios, termos exatos, códigos, linguagem jurídica/contratual (“cláusula 12.3”), e consultas onde a palavra literal importa. Em prática, sistemas modernos combinam BM25/BM25F com vetores (híbrido) porque os pontos fortes são complementares. citeturn1search2turn1search10

### Recuperação densa (dense retrieval)

Dense retrieval com dual-encoders tornou-se padrão moderno para recuperar passagens semanticamente relevantes. O trabalho clássico de dense passage retrieval demonstra que embeddings treinados para consulta/passagem podem superar BM25 em tarefas de QA aberta, mostrando ganhos em top-k accuracy. citeturn0search2turn0search6

**Quando denso brilha:** paráfrases, linguagem natural, sinônimos, consultas vagas (“por que isso aconteceu?”) e cenários multilíngues (consultas em PT recuperando docs em PT). citeturn5search2turn6search1

### Recuperação híbrida (sparse + dense) e fusão

Sistemas de produção frequentemente adotam híbrido por robustez: executam **busca vetorial** e **busca lexical (BM25F)** em paralelo e fundem resultados, com pesos configuráveis. Isso é descrito diretamente na documentação de hybrid search de alguns bancos vetoriais. citeturn1search2turn1search10

Do ponto de vista algorítmico, uma fusão simples e efetiva é **Reciprocal Rank Fusion (RRF)**, proposta em SIGIR’09 como um método leve de combinar rankings heterogêneos, evitando dores de “normalização de scores”. citeturn9search6turn9search2

### Reranking e “late interaction”

Recuperar top-k é apenas metade do jogo. Rerankers (cross-encoder, LLM-judge, ColBERT-like) frequentemente elevam relevância do contexto usado na geração. ColBERT, por exemplo, propõe “late interaction” para equilibrar qualidade e eficiência, com representações pré-computáveis e interação barata no tempo de consulta. citeturn9search0turn9search4

Para “aprendizado esparso” (representações esparsas aprendidas com capacidade de expansão lexical), famílias como SPLADE apontam um caminho interessante para combinar vantagens de índice invertido com ganhos neurais, e têm resultados competitivos em benchmarks como BEIR. citeturn9search5turn9search29

### Indexação vetorial e trade-offs (HNSW, IVF, PQ)

Os índices aproximados (ANN) determinam latência/custo. Dois pilares:

**HNSW (graph-based).** O artigo fundacional descreve um grafo em camadas com boa escalabilidade e desempenho, frequentemente associado a latências baixas e bons recalls em práticas modernas. citeturn1search1turn1search17

**IVF + PQ (quantização).** Em bases muito grandes, quantização e particionamento reduzem memória. A documentação de IVF_PQ em Milvus caracteriza explicitamente o trade-off: tende a usar menos memória e ser prático para datasets grandes, embora nem sempre seja o mais rápido. citeturn2search0turn2search4

Em bibliotecas como FAISS, há ênfase em compressão/quantização para escalar a bilhões de vetores, além de suporte a GPU e indexação eficiente em grande escala. citeturn1search0turn1search32turn11search29

### Chunking, metadados e schema design

“Chunking” (segmentação) é uma variável de alta sensibilidade porque altera: recall, custo do contexto do LLM e qualidade de citações. Frameworks de ingestão expõem explicitamente a possibilidade de controlar chunking e metadados em nível de “nodes” (chunks). citeturn3search3turn3search13

Um **schema mínimo recomendado** (para cada chunk) costuma incluir:

- `doc_id`: id estável do documento fonte (para dedup e reindex).
- `chunk_id`: id estável do chunk.
- `text`: o chunk.
- `source`: (tipo + identificador) ex.: “wiki interna”, “url”, “pdf”.
- `locators`: página/offset/linha (para highlight e auditoria).
- `lang`: idioma (pt/en/…).
- `created_at` / `updated_at`: para freshness e cache invalidation.
- `permissions`: ACL/tenant/user groups (para segurança).
- `content_hash`: para deduplicação e detecção de drift.
- `embedding_model`: para rastrear compatibilidade e migração.

Em bancos vetoriais e stores de embeddings modernos, **filtragem por metadados** é um requisito central para isolamento por usuário/tenant e para redução de ruído. A documentação do Pinecone e do Chroma descreve filtragem por metadados como parte do fluxo de query. citeturn1search7turn2search1turn12search3

### Comparativo de vector stores (Milvus, FAISS, Pinecone, Weaviate, Chroma)

A tabela abaixo foca em recursos que impactam diretamente “deep research”: escalabilidade, filtros, híbrido, operação e suporte em Python. (Nomes de produtos foram mantidos como solicitados; referências citam documentação/artefatos oficiais e repositórios.)

| Opção | Posição típica na arquitetura | Pontos fortes para deep research | Limitações comuns | Custo/Operação (indício) | Suporte Python |
|---|---|---|---|---|---|
| FAISS | Biblioteca local/in-process (ANN) | Excelente para protótipos e pipelines locais; suporte a GPU/quantização; alta performance de busca aproximada em biblioteca | Não é um “DB” completo: persistência/replicação/ACL ficam a cargo da aplicação; metadados e filtros exigem camada adicional | Baixo custo de licença (MIT), mas custo de infra e engenharia para produção | Wrappers Python; projeto mantido pela Meta |
| Milvus | Vector DB distribuído (self-host/cloud) | Banco vetorial “cloud-native”; múltiplos tipos de índice (IVF, IVF_PQ etc.); adequado para grandes volumes; ecossistema forte | Operação mais complexa que soluções embutidas; tuning de índice e cluster | Open-source (Apache 2.0); custo depende de self-host vs cloud | PyMilvus e API docs |
| Pinecone | Vector DB managed/serverless | Menor carga operacional; serverless e features de produção; suporta híbrido e filtros/namespace; oferece migração de pods→serverless | Vendor lock-in e custos recorrentes; dependência de SLA externo | Preços em páginas oficiais e calculadora; tende a ser “pay-per-use” | SDK Python oficial |
| Weaviate | Vector DB open-source (self-host/cloud) | Híbrido (BM25F+vector) nativo; multi-tenancy (isolamento); combinação de busca vetorial e filtros estruturados | Operação e sizing ainda existem no self-host; recursos exatos variam por modo cloud | Open-source (BSD 3); custo depende de self-host vs cloud | Cliente Python v4 |
| Chroma | Vector store open-source (local/HTTP) | Excelente DX: rápido para começar; metadados e filtros; recomendado client HTTP para produção; suporta retrieval de metadata | Para escalas maiores pode exigir arquitetura adicional; features enterprise/hosted podem ter custos | Open-source (Apache 2.0); opção hosted/enterprise dependendo do fornecedor | Cliente Python (sync/async/HTTP) |

Fontes principais para os itens acima: licenças e descrições oficiais (Milvus Apache 2.0; Chroma Apache 2.0; FAISS MIT; Weaviate BSD 3). citeturn11search4turn11search7turn11search5turn11search6  
Híbrido (Weaviate BM25F+vector; Pinecone hybrid search) e filtros por metadados (Pinecone/Chroma). citeturn1search2turn1search3turn1search7turn2search1  
Multi-tenancy (Weaviate) e suporte Python (clientes/SDKs oficiais). citeturn2search2turn12search2turn12search1turn12search0turn12search3

---

## Modelos, embeddings e orquestração

### Embeddings: escolhas e implicações

Embeddings são o “ponto comum” entre seus dados e a recuperação densa. Para português, priorize modelos **multilíngues** e valide em um conjunto de consultas reais (idealmente com métricas tipo Recall@k e nDCG@k). Benchmarks amplos como MTEB existem justamente porque desempenho varia por tarefa/domínio/idioma e nenhum método domina sempre. citeturn6search1turn6search5

Uma tendência forte é embeddings “instruction-tuned” (o próprio modelo recebe indicação do tipo de tarefa: `search_query` vs `search_document`), presente em modelos open e comerciais. citeturn5search2turn4search17

### Comparativo de modelos de embedding (open e comerciais)

| Modelo (categoria) | Idiomas | Dimensão / contexto (indicativo) | Pontos fortes | Limitações típicas | Custo (indício) | Python/ecossistema |
|---|---|---|---|---|---|---|
| OpenAI `text-embedding-3-large` (API) | Multi-idioma | (documentado como “mais capaz” e voltado a tarefas EN e não-EN) | Bom desempenho geral; operação simples via API; foco em multilingual | Custos por token e dependência de fornecedor | Ver precificação oficial | SDK/HTTP; integrações amplas |
| Cohere `embed-multilingual-v3.0` (API/Cloud) | Multi-idioma | 1024 (doc) | Bom para busca/classificação; versão “light” para baixa latência | Custos e dependência de provedor; verificar limites de input | Depende do canal (Cohere/AWS/Azure/…) | Cliente e integrações |
| Google Vertex AI `gemini-embedding-001` (API) | Multi-idioma | 3072 dims (exemplo em doc) | Integração com stack GCP; embeddings como serviço | Mudanças/deprecações de modelos legacy exigem governança de migração | Pricing GCP conforme tabela oficial | SDKs GCP; integração |
| `multilingual-e5-large` / `-instruct` (open) | Multi-idioma | 1024 (modelo) | Open-source; bom baseline multilíngue; recipe e relatório técnico publicados | Exige infra para servir; tuning e batching são seus | Custo = infra | Transformers/sentence-transformers |
| `bge-m3` (open) | 100+ línguas | até 8192 tokens (paper) | Modelo “M3”: multi-lingual + multi-funcional (dense/sparse/multi-vector); útil para padronizar stack de retrieval | Mais complexo (multi-funcional); requer validação e capacidade | Custo = infra | Integrações via HF; ecossistema forte |
| Sentence-BERT / sentence-transformers (open) | Variável | depende do checkpoint | Ótimo para protótipos e tarefas de embedding em geral; histórico consolidado | SOTA depende do checkpoint; pode perder para modelos mais novos | Custo = infra | Muito difundido em Python |

Fontes principais: docs de embeddings da entity["organization","OpenAI","ai research lab"] e modelos `text-embedding-3-*`. citeturn4search4turn4search0turn4search24  
Cohere Embed v3 (dimensões e variantes). citeturn4search1turn4search29  
Vertex AI embeddings (exemplo com `gemini-embedding-001` e vetores densos). citeturn4search2turn4search6turn4search18  
Relatório técnico do multilingual E5 e modelo (HF). citeturn5search2turn4search3turn5search14  
BGE-M3 paper (multi-lingual/multi-funcional/multi-granular). citeturn5search1turn5search17  
Sentence-BERT paper. citeturn5search0turn5search4  
MTEB (motivação e variação por tarefa/idioma). citeturn6search1turn6search5

### LLMs: open-source vs APIs hospedadas

Para deep research, o LLM costuma ser usado em três papéis: **(1) roteamento e reescrita de consulta**, **(2) síntese e escrita final com evidências**, **(3) avaliação/auto-checagem**.

**APIs hospedadas (menor overhead de MLOps).** Você ganha escala, qualidade e manutenção do modelo; perde controle fino e pode ter restrições de dados. Algumas estratégias para mitigar lock-in incluem gateways que padronizam chamadas e roteamento entre provedores. Um exemplo no ecossistema Python é o LiteLLM, que explicita suporte a múltiplos provedores via formato compatível com OpenAI, com tracking de custos e load balancing. citeturn7search3turn7search28turn7search11

**Open-source/self-host (mais controle e privacidade).** Você ganha controle sobre dados e previsibilidade local; paga com complexidade de serving (GPU, batching, KV cache, quantização). Motores como vLLM focam em throughput e eficiência de memória (PagedAttention, continuous batching) e oferecem servidor compatível com API. citeturn8search0turn8search12turn8search20  
Alternativas como Hugging Face TGI também se posicionam como toolkit de serving de LLMs com otimizações de produção. citeturn8search1turn8search5

### Fine-tuning vs instruction-tuning vs RAG

Para deep research, uma heurística robusta é:

- **RAG primeiro** para factualidade/atualização e para reduzir “conhecimento congelado” (o próprio paper de RAG discute atualização de conhecimento e proveniência como motivação). citeturn0search0turn0search16  
- **Fine-tuning** (SFT/LoRA) quando você precisa: estilo consistente, formatos rígidos, vocabulário interno, ou comportamento repetível — mas evitar usar fine-tuning como “banco de dados”.  
- **Instruction-tuning** é mais relevante no âmbito de embeddings e tarefas (“instruct embeddings”) e também na forma como você estrutura prompts e ferramentas; modelos como multilingual E5-instruct mostram a direção “instrução + embedding”. citeturn5search2turn4search7

### Orquestração: frameworks e trade-offs

| Framework | Força principal no deep research | Onde costuma brilhar | Riscos/limitações | Performance/custo (indício) | Suporte Python |
|---|---|---|---|---|---|
| LangChain | Integrações e blocos de RAG/agents | Prototipagem rápida, conectores, retrievers, chains | Pode ficar “brittle” sem disciplina de design; exige boas práticas de tracing/testes | Custo depende do modelo e do número de chamadas | Sim (docs oficiais) |
| LangGraph | Workflows stateful e execução durável | Agentic RAG controlado, loops, persistência, HITL | Curva de aprendizado de grafos/estado | Ajuda a controlar custo por fluxo determinístico | Sim (docs oficiais) |
| LlamaIndex | Ingestão/indexação e “context augmentation” | Pipelines de ingestão, nodes/metadados, integração VDB | Pode exigir escolhas claras para não duplicar camadas com LangChain | Bom para padronizar ingestão e indexing | Sim (docs oficiais) |
| Haystack | Pipelines “produção-first” e avaliabilidade | RAG modular e testável; suporte a componentes; visualização (Mermaid) | Menos “agentic” por default (embora exista agentic RAG) | Forte para produção e pipelines | Sim (pip install) |
| Semantic Kernel | Plugins/funções e orquestração de agentes (enterprise) | Integração com funções e automação; governança | Ecossistema e padrões próprios; features agentic podem ser “experimental” | Bom quando há catálogo de ferramentas/ações | Sim (SDK) |
| DSPy | Otimização/compilação de pipelines por métrica | “Self-improving pipelines” e tuning sistemático | Requer mentalidade de avaliação/compilação; não é “plug and play” | Pode reduzir retrabalho de prompt e aumentar qualidade | Sim (paper + GitHub) |

Fontes: LangChain RAG docs e padrões de retrieval. citeturn3search12turn3search30  
LangGraph (overview, benefícios como persistência/streaming/debug). citeturn7search5turn7search2turn7search21  
LlamaIndex (ingestion pipeline, nodes/metadados, context augmentation). citeturn3search0turn3search13turn3search23  
Haystack (pipelines e tutorial RAG; Mermaid para visualizar pipeline). citeturn3search10turn3search24turn3search1  
Semantic Kernel (plugins e agent orchestration). citeturn3search2turn3search8turn3search15  
DSPy paper e repo. citeturn7search0turn7search1

### Snippets Python (componentes-chave)

Abaixo vão exemplos “mínimos” e adaptáveis. A ideia não é escolher uma stack única, mas mostrar **pontos de integração** (ingestão → embedding → armazenamento → retrieval → RAG). Ajuste para seus tipos de dados, ACL e provedores.

```python
"""
Exemplo: Ingestão com LlamaIndex (carregar -> chunk -> embedd -> upsert)
Troque o embedder (OpenAI vs open-source) e o vector store conforme seu cenário.
"""

from llama_index.core import Document
from llama_index.core.ingestion import IngestionPipeline
from llama_index.core.node_parser import SentenceSplitter

# Exemplo de embedder comercial (troque por HuggingFaceEmbedding p/ open-source)
from llama_index.embeddings.openai import OpenAIEmbedding

def build_ingestion_pipeline(vector_store):
    pipeline = IngestionPipeline(
        transformations=[
            SentenceSplitter(chunk_size=512, chunk_overlap=64),
            OpenAIEmbedding(model="text-embedding-3-large"),
        ],
        vector_store=vector_store,
        # opcional: cache e docstore para dedup, dependendo da sua arquitetura
    )
    return pipeline

def ingest_texts(texts: list[str], vector_store):
    docs = [Document(text=t, metadata={"lang": "pt", "source": "internal"}) for t in texts]
    pipeline = build_ingestion_pipeline(vector_store)
    nodes = pipeline.run(documents=docs, show_progress=True)
    return nodes
```

```python
"""
Exemplo: Retrieval + RAG simples com LangChain.
Mostra a estrutura: retriever -> prompt -> LLM -> resposta.
"""

from langchain_core.prompts import ChatPromptTemplate

# Substitua pelo seu provedor (OpenAI, Anthropic, self-host via OpenAI-compatible, etc.)
from langchain_openai import ChatOpenAI

def answer_with_rag(question: str, retriever):
    prompt = ChatPromptTemplate.from_messages([
        ("system", "Você é um assistente de pesquisa. Responda em português e cite as fontes do contexto."),
        ("human", "Pergunta: {question}\n\nContexto (trechos):\n{context}\n\nResposta:")
    ])

    llm = ChatOpenAI(model="gpt-4.1-mini", temperature=0.2)  # exemplo

    docs = retriever.get_relevant_documents(question)
    context = "\n\n".join(
        f"[{i}] {d.page_content}\nMETADATA={d.metadata}"
        for i, d in enumerate(docs, start=1)
    )

    chain = prompt | llm
    return chain.invoke({"question": question, "context": context})
```

```python
"""
Exemplo: Roteamento de modelos (LLM routing) com LiteLLM (ideia geral).
Objetivo: usar modelos menores para etapas baratas e maiores para síntese final.
"""

from litellm import completion

def call_llm(model: str, messages: list[dict], **kwargs) -> str:
    resp = completion(model=model, messages=messages, **kwargs)
    return resp["choices"][0]["message"]["content"]

def deep_research_two_stage(question: str, evidence: str) -> str:
    # 1) Modelo menor: reescrita/planejamento
    plan = call_llm(
        model="openai/gpt-4o-mini",
        messages=[{"role": "user", "content": f"Crie um plano de busca e subperguntas para: {question}"}],
        temperature=0.2,
    )

    # 2) Modelo maior: síntese final
    answer = call_llm(
        model="openai/gpt-4o",
        messages=[{"role": "user", "content": f"Plano:\n{plan}\n\nEvidências:\n{evidence}\n\nResponda com citações."}],
        temperature=0.2,
    )
    return answer
```

---

## Avaliação, operação e governança

### Métricas: qualidade, alucinação, latência e custo

Uma avaliação rigorosa separa **métricas por componente** e **métricas end-to-end**.

**Retrieval (componente):** Recall@k, MRR, nDCG@k (particularmente em híbrido + rerank). A necessidade de medir retrieval é reforçada por trabalhos que mostram a variabilidade de desempenho e a importância de alinhar com a tarefa (ex.: MTEB para embeddings e benchmarks de IR). citeturn6search1turn0search5turn0search2

**RAG (end-to-end, sem ground truth):** RAGAS propõe métricas “reference-free” para avaliar pipelines de RAG em dimensões como relevância e fidelidade; ARES foca em avaliar componentes e fornece intervalos de confiança via PPI, além de cobrir relevância de contexto, relevância da resposta e fidelidade. citeturn6search0turn6search2turn6search10

**Alucinação e cheque de consistência:** além de métricas de RAG, existem métodos de detecção/checagem como SelfCheckGPT (amostragem e consistência) para avaliar factualidade sem base externa. citeturn13search1turn13search5

**Latência percebida:** para chat, não basta “tempo total”; métricas como **TTFT (time to first token)** e throughput (tokens/s) importam. Documentação de serving/benchmarking de LLMs enfatiza TTFT/throughput para tuning e medição realista. citeturn8search11turn8search3

**Custo:** em produção, custo é função de (i) número de chamadas ao LLM, (ii) tokens de entrada/saída, (iii) volume de embeddings armazenados, (iv) consultas ao vector DB e (v) estágios adicionais como reranking. Páginas de precificação e calculadoras (quando existentes) são a “fonte de verdade” para estimar custo em serviços gerenciados. citeturn2search23turn2search7turn4search24

### Plano de testes (recomendação prática)

Um plano enxuto, mas robusto, costuma ter quatro camadas:

1) **Golden set (manual) + testes de regressão.** 100–300 perguntas representativas (PT), com “documentos corretos esperados” (quando possível) e critérios de aceitação para resposta (clareza, completude, citações).  

2) **Avaliação automatizada por componente.**  
- Retrieval: Recall@k/nDCG@k em corpora internos; comparar BM25 vs denso vs híbrido vs rerank. citeturn0search5turn0search2turn1search2  
- RAG: RAGAS/ARES para medir relevância/fidelidade e apontar gargalos. citeturn6search0turn6search2  

3) **Testes de carga e latência do caminho crítico.** Separar P50/P95/P99 do retrieval e do LLM; observar TTFT; simular concorrência e “long context”. citeturn8search11turn8search12  

4) **Testes de segurança/privacidade.** Injeção de prompt (tentativas de exfiltrar dados fora da ACL), vazamento de PII, e validação de logs (não registrar conteúdo sensível). (Esta parte se conecta diretamente à seção LGPD abaixo.)

### Observabilidade: logs, métricas, tracing e “explicabilidade”

Para deep research, observabilidade precisa ser **por etapa**: o sistema deve responder “quais fontes usei?”, “que consultas executei?”, “quais chunks compuseram o contexto?”, “qual foi o custo e a latência por nó?”. Um padrão industrial para tracing distribuído é OpenTelemetry (APIs, SDKs e especificação). citeturn13search3turn13search31turn13search15

Para logs de segurança, há guias específicos: NIST SP 800-92 (log management) e o catálogo NIST SP 800-53 (controles de segurança e privacidade) são referências fortes para estruturação de auditoria, retenção e controles. citeturn10search11turn10search3turn10search7

### Segurança, privacidade e conformidade (LGPD)

A **LGPD (Lei 13.709/2018)** define regras para tratamento de dados pessoais e tem implicações diretas para chat + deep research: você estará potencialmente processando conteúdo gerado por usuário e documentos internos, ambos suscetíveis a conter dados pessoais. citeturn0search3turn0search15

Dois pontos altamente práticos:

**PII handling e minimização.** Classificar dados, restringir ingestão de PII quando desnecessário, aplicar mascaramento/anonymization onde possível e evitar armazenar prompts/respostas com dados sensíveis em logs. Diretrizes da entity["organization","ANPD","brazil data authority"] e materiais de segurança enfatizam obrigações e boas práticas, sobretudo para agentes de tratamento. citeturn10search0turn10search9

**Incidentes e notificação.** A obrigação de comunicar incidentes que possam acarretar risco ou dano relevante ao titular aparece como ponto relevante em materiais da ANPD e também em orientações sobre incidentes de segurança com dados pessoais. citeturn10search0turn10search4

Adicionalmente, padrões de controle e auditoria (ex.: NIST 800-53) sustentam práticas como: controle de acesso (least privilege), trilhas de auditoria, gestão de chaves e segregação de ambientes. A referência oficial do entity["organization","NIST","us standards agency"] descreve a natureza e o propósito do catálogo de controles. citeturn10search7turn10search3

**Isolamento por tenant e ACL por query.** No nível de banco vetorial, multi-tenancy e filtragem por metadados são mecanismos fundamentais para impedir “data leakage” entre usuários/contas. Ex.: Weaviate descreve que cada tenant fica em shard separado e não é visível a outros; Pinecone descreve filtros por metadados/namespace; Chroma expõe `where` filters. citeturn2search2turn1search7turn2search1

### Escalabilidade, latência, custo e padrões de deployment

Escolhas de deployment dependem de pico de tráfego (QPS), tamanho do corpus e requisitos de soberania de dados:

**On-prem / VPC (mais controle).** Útil quando dados são sensíveis/regulados. Aqui, Milvus/Weaviate e serving de LLM (vLLM/TGI) são comuns; mas exigem maturidade de operação, autoscaling e tuning (índices, cache, GPU). citeturn8search0turn8search1turn2search4turn11search6

**Cloud gerenciado (menor carga operacional).** Pinecone enfatiza serverless e precificação por consumo; alguns provedores oferecem BYOC (“zero-access operating model”) como alternativa para soberania. citeturn2search35turn2search7turn2search3

**Serving de modelos e autoscaling.**  
- vLLM: foco em throughput e eficiência com PagedAttention/continuous batching. citeturn8search0turn8search12  
- TGI: toolkit de deployment/serving de LLMs usado em produção. citeturn8search5turn8search1  
- Ray Serve LLM: framework para servir LLMs em produção com recursos de escalabilidade e compatibilidade OpenAI. citeturn8search3turn8search7  
- KServe: inferência “serverless” em Kubernetes e suporte a recursos como canary rollouts. citeturn8search18turn8search6

### Considerações de UX: chat UI, proveniência e controles

Para deep research, UX não é “cosmética”; ela reduz risco e melhora confiança:

**Modo explícito de pesquisa.** Um “toggle” (ex.: “Pesquisa profunda”) comunica que haverá mais latência/custo e que a resposta virá com fontes.

**Proveniência como parte do contrato.** A resposta deve carregar: lista de fontes, trechos citados (ou referências por página/offset), data de acesso e, idealmente, um “mapa” de quais trechos suportam quais afirmações. A motivação de proveniência como problema aberto e desejável aparece na discussão fundacional de RAG. citeturn0search0turn0search4

**Exibição de evidências.** Cards colapsáveis com (i) título/autor/data, (ii) trecho usado, (iii) botão “abrir fonte”, (iv) indicador de confiança (com cautela).

**Fallback transparente.** Se não houver evidência suficiente, o sistema deve dizer “não encontrado” e oferecer ações (“buscar na web”, “refinar pergunta”, “enviar documento”). Padrões agentic RAG com fallback (ex.: web search quando a base não contém resposta) aparecem em exemplos de pipelines. citeturn3search31

### Roadmap recomendado (milestones, esforço, risco)

| Marco | Entregáveis | Esforço | Risco | Observações práticas |
|---|---|---|---|---|
| Fundamentos de ingestão e schema | Pipeline: load→chunk→embed→store; schema com metadados + ACL; reprocessamento | Médio | Médio | Definir doc_id/chunk_id e estratégia de dedup é crítico; se errar, migrações ficam caras. citeturn3search19turn3search9 |
| MVP de RAG com citações | Retrieval denso + filtros; resposta com fontes; logging básico | Médio | Médio | Comece com top-k e prompt simples; depois adicione rerank/híbrido. citeturn3search12turn2search1 |
| Híbrido + reranking + avaliação | BM25/denso + fusão; reranker; harness de avaliação (RAGAS/ARES); golden set PT | Alto | Médio–Alto | Híbrido melhora robustez, mas aumenta complexidade; avaliação automatizada reduz regressões. citeturn1search2turn9search6turn6search2 |
| Orquestração “deep research” (workflows) | Workflow com passos (plan→retrieve→rerank→synthesize); estado persistente; streaming | Alto | Alto | O risco está em explosão de custo/loops; use grafos determinísticos e limites. citeturn7search5turn7search2 |
| Observabilidade e governança LGPD | Tracing OTel; auditoria; política de logs; PII controls; incident playbook | Médio | Alto | Sem isso, você perde confiança e abre risco regulatório. citeturn13search3turn10search0turn0search15 |
| Escala e deployment “prod-grade” | Separação de serviços (retrieval/orch/ingest); cache; autoscaling; SLOs | Alto | Alto | O caminho depende de QPS e do modelo (API vs self-host). citeturn8search3turn2search7turn8search18 |

**Limites e guardrails recomendados (para evitar “runaway agents”).**  
- Teto de passos por pesquisa; teto de tokens por etapa; teto de custo por job.  
- Cache por consulta normalizada e por embeddings.  
- Detecção de “sem evidência”: se retrieval retorna baixo score/cobertura, não “inventar”, e sim pedir refino ou acionar fallback. citeturn6search0turn3search31turn3search30

**Nota sobre avaliação com LLM-as-judge.** LLMs avaliadores podem ter vieses (sensibilidade a contexto auxiliar, perturbações e bias), então combine avaliação automática com amostras humanas e meta-avaliação. citeturn13search16turn13search8turn13search12

---

### Referências-chave (seleção orientada a “fontes primárias”)

- RAG (fundacional): “Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks”. citeturn0search0turn0search4  
- BM25 (revisão): “The Probabilistic Relevance Framework: BM25 and Beyond”. citeturn0search5turn0search21  
- Dense retrieval: “Dense Passage Retrieval for Open-Domain Question Answering”. citeturn0search2turn0search6  
- HNSW (ANN): “Efficient and robust approximate nearest neighbor search using HNSW”. citeturn1search1turn1search17  
- IVF/PQ (trade-offs de memória): Milvus IVF_PQ docs. citeturn2search0turn2search4  
- Avaliação RAG: RAGAS e ARES. citeturn6search0turn6search2  
- Embeddings multilíngues: multilingual E5 (relatório técnico) e BGE-M3. citeturn5search2turn5search1  
- LGPD e diretrizes ANPD: Lei 13.709/2018 e guias ANPD. citeturn0search15turn10search0turn10search4
