# Implementação de Deep Research em um chat conversacional

## Resumo executivo

Um recurso de **deep research** para chat conversacional (no estilo dos produtos de entity["company","OpenAI","ai research company"], entity["company","Microsoft","technology company"] e entity["company","Anthropic","ai research company"]) é mais bem entendido como um **workflow RAG “agentic”, porém controlado**: o sistema **planeja**, **recupera evidências** (lexical + semântica), **reordena e valida** o contexto, **gera resposta com atribuição** (proveniência/citações) e **fecha um ciclo de melhoria** com avaliação, telemetria e feedback. A literatura de RAG formaliza essa combinação entre “memória paramétrica” do LLM e “memória não-paramétrica” (índices recuperáveis), destacando factualidade, atualização e o desafio/valor de proveniência. citeturn0search0turn0search4

A estratégia moderna que tende a dar melhor relação **qualidade × custo × previsibilidade** em produção é:  
1) **classificar a necessidade de informação** (nível de complexidade) e escolher um plano de execução apropriado; 2) usar **recuperação híbrida (BM25/BM25F + densa)** com fusão leve (ex.: RRF) e, quando necessário, **reranking**; 3) aplicar **limites explícitos de passos/custo** (evitar loops caros); 4) avaliar por componente e end-to-end (RAGAS/ARES), com ressalvas para “LLM-as-judge”. citeturn13search0turn0search5turn1search2turn0search3turn8search0turn8search1turn14search2

Três restrições não informadas determinam a engenharia final: **orçamento**, **escala (QPS/concorrência/latência alvo)** e **tipos de dados** (PDF/HTML/Office/DB/áudio/imagens). O desenho abaixo assume um “caminho seguro” para evoluir do MVP para produção mantendo governança (LGPD), instrumentação e flexibilidade de stack em Python. citeturn4search0turn5search4

## Escopo, premissas e metas de produto

Deep research não é “apenas RAG”: o diferencial é **iterar com controle** (planejamento, refinamento de consultas, expansão/redução de escopo, múltiplas rodadas de recuperação e síntese) e **entregar uma resposta auditável** (o usuário consegue ver “de onde veio” cada afirmação relevante). A própria motivação de RAG ressalta atualização de conhecimento e proveniência como problemas e objetivos centrais. citeturn0search0turn0search4

Premissas explícitas deste relatório (por falta de dados de produto):  
- Você desenvolve em **Python** e quer **frameworks aderentes a práticas de mercado**. citeturn6search0turn6search1turn6search2turn6search3  
- O idioma primário é **português**, então embeddings e avaliação devem cobrir PT (e, se necessário, cross-lingual). A evidência de que embeddings variam por tarefa/idioma e não há um “vencedor universal” é parte do racional para testar no seu domínio. citeturn10search0turn10search4  
- O recurso precisa incluir **proveniência** e **segurança**; no entity["country","Brasil","south america"] isso implica LGPD e orientações da entity["organization","ANPD","data protection authority brazil"] sobre segurança e comunicação de incidentes. citeturn4search0turn5search4turn4search1

Objetivos típicos de produto para deep research, alinhados a “best practices”:
- **Respostas verificáveis** (citações/trechos + metadados de fonte) e **menos alucinação**. citeturn0search0turn8search0turn8search1  
- **Cobertura multi-documento** (síntese de várias fontes) com controle de recência/atualização. citeturn1search2turn6search8  
- **Acesso seguro a conhecimento proprietário** com isolamento por tenant/usuário e filtros por metadados/ACL na busca. citeturn2search2turn2search3turn1search3  
- **Custos e latência previsíveis** (workflows determinísticos, caching, limites). citeturn6search1turn6search2turn7search2turn3search11  

## Arquitetura de referência e fluxos de dados

A arquitetura recomendada é modular e separa ingestão/indexação do caminho crítico de pergunta-resposta. Isso reduz latência, melhora confiabilidade e permite escalar componentes independentemente. Frameworks de workflow/agents destacam justamente o valor de **caminhos pré-determinados (workflows)** versus agentes “livres” quando você precisa previsibilidade e depuração. citeturn6search1turn6search5

### Componentes modulares

- **Ingestão e normalização**: conectores → parsing → limpeza → chunking → extração de metadados → embeddings → upsert em vector store + docstore; com deduplicação e cache de transformações quando possível. citeturn6search13turn6search2turn6search15  
- **Recuperação (retrieval)**: busca lexical (BM25/BM25F), densa (embeddings) e híbrida; filtros por metadados/ACL; fusão de rankings; reranking. citeturn0search5turn0search2turn1search2turn0search3turn12search0  
- **Orquestração LLM**: roteamento por complexidade, planejamento multi-step, tool use (ex.: web/DB interna), validação de saída e geração com citações. citeturn13search0turn11search14turn11search3  
- **Caches**: cache de embeddings, cache de resultados de retrieval, cache de prompts/respostas (com cuidado de PII), cache de prefixo/serving do LLM. citeturn6search2turn7search2  
- **Feedback loop**: dados de feedback + telemetria → dataset de avaliação → ajustes de chunking/index/retriever/prompt/reranker. citeturn8search0turn8search1turn7search9  

### Diagrama de arquitetura (Mermaid)

```mermaid
flowchart TB
  U[Usuário - Chat UI] --> API[API Chat (FastAPI/ASGI)]
  API --> ORCH[Orquestrador Deep Research (workflow stateful)]

  subgraph Offline[Offline: Ingestão e Indexação]
    SRC[Fontes: PDFs/HTML/Docs/DB/APIs] --> PARSE[Parser + Normalização]
    PARSE --> CHUNK[Chunking + Metadados + ACL]
    CHUNK --> EMB[Embeddings]
    EMB --> VDB[(Vector Store)]
    CHUNK --> SPARSE[(Índice BM25/BM25F)]
    PARSE --> DOC[(Docstore - texto/artefatos)]
  end

  subgraph Online[Online: Responder]
    ORCH --> ROUTE[Roteamento por complexidade]
    ROUTE --> QREWRITE[Query rewrite / decomposição]
    QREWRITE --> RET[Retrieval híbrido + filtros (ACL)]
    RET --> VDB
    RET --> SPARSE
    RET --> DOC
    RET --> FUSE[Fusão (ex.: RRF) + Top-k]
    FUSE --> RERANK[Reranker (cross-encoder/late interaction)]
    RERANK --> CONTEXT[Montagem de contexto + citações]
    CONTEXT --> LLM[LLM (API ou self-host)]
    LLM --> OUT[Resposta estruturada + fontes]
  end

  ORCH --> OBS[(Logs/Traces/Métricas)]
  ORCH --> CACHE[(Caches)]
  OUT --> API --> U
```

(Observação prática) Para produção, o orquestrador tende a ser “workflow-first” (ex.: loops e branches explícitos), pois isso limita custo e facilita auditoria; a própria distinção workflow vs agent é enfatizada na documentação de orquestração. citeturn6search1turn6search5

## Estratégias por tipo de necessidade de informação

Uma decisão de alto impacto é **não tratar todas as perguntas do mesmo jeito**. Trabalhos recentes propõem adaptar a estratégia de RAG à complexidade da pergunta para evitar overhead em perguntas simples e, ao mesmo tempo, lidar melhor com perguntas multi-etapas. citeturn13search0turn13search2

A seguir, um guia operacional por tipo, com recomendações explícitas para: retrieval, chunking, reranking, padrões de orquestração/prompt, proveniência, score de confiança e avaliação.

### Matriz recomendada por tipo de pergunta

| Tipo de necessidade | Objetivo de resposta | Retrieval recomendado | Chunking/granularidade | Reranking | Orquestração/prompt | Proveniência no UI | “Confiança” (heurística) | Métricas e testes |
|---|---|---|---|---|---|---|---|---|
| Factual (curta, verificável) | resposta concisa + “prova” | **Híbrido** com peso maior em lexical (BM25/BM25F) + denso para sinônimos; top-k baixo; filtros fortes | chunks pequenos/médios (ex.: 200–600 tokens) para citações precisas | opcional (rerank leve ou nenhum) | 1) reescrita curta da query; 2) retrieve; 3) síntese “cite or say unknown” | 1–3 citações com highlight/página | score baseado em: consistência entre retrievers + densidade de evidências + “faithfulness judge” | Recall@k/nDCG@k; taxa de “não encontrado” correta; factualidade/faithfulness (RAGAS/ARES) |
| Síntese ampla (analítica, multi-documento) | panorama + comparação + lacunas | Híbrido com top-k maior; diversidade de fontes (MMR/diversificação); recency weighting quando aplicável | chunks médios + “parent doc” (recupera chunks, mas referência doc inteiro) | recomendado (cross-encoder/late interaction) | workflow multi-step: decompor tópicos → buscas por subtópico → agregar evidências → síntese com estrutura (sumário + análise) | bibliografia/“fontes consultadas” + citações ao longo do texto | score composto: cobertura (fontes únicas), coerência entre fontes, métricas de groundedness | Avaliar por seção; relevância e groundedness; consistência (amostras humanas + LLM-judge com cautela) |
| Context-heavy (longo, multi-step, dependências) | investigação em etapas, com refinamento | Estratégia adaptativa: começar simples e escalar para iterative RAG; fallback quando retrieval falha (ex.: buscar web) | chunking hierárquico (resumo→seção→trecho) + “multi-vector per doc” (ex.: chunk + summary embedding) | forte (rerank + filtros + validação) | planner explícito + loops limitados: plan → retrieve → avaliar evidência → refinar → synthesize; usar “retrieval evaluator”/gating | timeline de buscas/iteração + “por que esta fonte” | score por etapa + confidence intervals quando usar judges treinados (ARES) | testes de custo/latência (p95/p99), robustez a “retrieval errado”, taxa de alucinação, cobertura |

Fundamentos e objetivos dessas linhas:
- **BM25/BM25F** é referência clássica em IR e BM25F aparece como extensão para documentos com campos/estrutura. citeturn0search5turn1search2  
- **Dense retrieval** (ex.: DPR) mostrou ganhos relevantes vs BM25 em QA aberta em top-20 accuracy, justificando seu papel em perguntas com sinônimos/paráfrases. citeturn0search2turn0search6  
- **Busca híbrida** é descrita oficialmente como fusão de keyword (BM25F) + vetor e pesos configuráveis; isso sustenta a recomendação “híbrido como default”. citeturn1search2turn1search1  
- **Fusão por RRF** é um método simples/robusto para combinar rankings heterogêneos. citeturn0search3turn0search7  
- A necessidade de **estratégia adaptativa** e seleção dinâmica (do “no retrieval” ao iterative RAG) é formalizada em Adaptive-RAG. citeturn13search0turn13search4  
- Para cenários em que “retrieval vem errado”, abordagens como CRAG propõem avaliar qualidade do retrieval e acionar ações (incluindo web search) conforme confiança. citeturn13search1turn13search9  
- Para tarefas longas, Self-RAG enfatiza retrieval “on-demand” e auto-reflexão para factualidade/citações em geração longa. citeturn13search2turn13search6  

### Padrão de roteamento por complexidade (prático)

Uma implementação de mercado tende a usar um **classificador leve** (ou regras + LLM pequeno) para estimar complexidade e escalar o pipeline apenas quando necessário, pois isso reduz custo e latência em perguntas simples e reserva iteração para perguntas difíceis. Essa ideia está explicitamente alinhada à motivação de Adaptive-RAG (evitar overhead em queries simples e dar conta de multi-step). citeturn13search0turn13search8

## Recuperação, indexação, chunking e esquema de metadados

### Métodos de recuperação e fusão

**Lexical (BM25/BM25F).** BM25 é derivado do arcabouço probabilístico de relevância; BM25F é motivado por documentos estruturados e meta-dados/campos. citeturn0search5

**Denso (embeddings).** Dual encoders (como DPR) aprendem embeddings para query/passagem e podem superar BM25 em várias tarefas de QA; o ponto-chave é a robustez semântica. citeturn0search2turn0search10

**Híbrido (default recomendado).** Tanto em Weaviate quanto em Pinecone, “hybrid search” é descrito como combinar resultados de busca vetorial e keyword/lexical, com pesos e fusão configuráveis (com ressalvas operacionais quando há índices separados). citeturn1search2turn1search1turn1search9

**Fusão e diversificação.** RRF é um baseline forte para fusão; para síntese ampla, vale adicionar diversificação (ex.: MMR) para evitar top-k redundante (isso é prática comum de RAG, embora não seja “um único paper”; aqui é recomendação de engenharia baseada na necessidade de diversidade de evidências). citeturn0search3turn0search7

### Indexação ANN e trade-offs

- **HNSW** é um índice grafado com boa escalabilidade/recall em busca aproximada, com estrutura em camadas e boas propriedades empíricas. citeturn12search2turn12search9  
- **IVF_PQ** (ex.: em Milvus) é apresentado como uma escolha prática para grandes datasets por reduzir memória, ainda que possa ser menos rápido que métodos grafados em alguns cenários. citeturn1search0turn1search4  
- **FAISS** é referência para busca em grande escala e aceleração por GPU; o paper descreve cenários “billion-scale” e otimizações de PQ/GPU. citeturn2search0turn2search4  

### Chunking e estratégias de granularidade

Não existe um “chunk size universal”; a exigência de evidência/citação e o tipo de pergunta determinam o melhor trade-off. Frameworks de ingestão (ex.: LlamaIndex) tratam chunking e extração de metadados como transformações explícitas antes do armazenamento, reforçando que chunking é uma parte “de primeira classe” do pipeline. citeturn6search13turn6search6

Recomendações práticas (orientadas a deep research):
- **Factual:** chunks menores e citações precisas (facilita highlight e reduz “meia evidência”).  
- **Síntese ampla:** chunks médios + mecanismo de “parent doc” (recuperar o trecho, mas manter referência ao documento e seção para coerência). (O ecossistema de retrievers discute padrões como “parent document retriever” e “multi-vector retriever” para combinar granularidades.) citeturn6search8turn6search12  
- **Context-heavy:** chunking hierárquico (resumos por seção + chunks por parágrafo) para permitir recuperar “visão macro” e “provas micro” conforme a etapa do raciocínio. (Isto alinha-se à motivação de estratégias adaptativas e de auto-reflexão em RAG para tarefas longas.) citeturn13search0turn13search2  

### Schema recomendado de metadados por chunk

Um schema consistente é indispensável para: (1) ACL/segurança, (2) recência, (3) deduplicação/reindexação, (4) proveniência no UI e (5) auditoria. A prática de filtrar por metadados é explícita em Chroma e Pinecone; multi-tenancy/shards por tenant é explícito em Weaviate. citeturn1search3turn2search3turn2search2

Exemplo de schema (JSON) para ser armazenado junto ao chunk (vector DB) e replicado no docstore:

```json
{
  "tenant_id": "org_123",
  "doc_id": "contrato_2024_001",
  "chunk_id": "contrato_2024_001#p12#c03",
  "source_type": "pdf|html|wiki|db",
  "source_uri_or_key": "s3://.../contrato.pdf",
  "title": "Contrato de Prestação de Serviços",
  "section_path": "Cláusulas > Pagamento > Multas",
  "page_start": 12,
  "page_end": 12,
  "offset_start": 1023,
  "offset_end": 1588,
  "lang": "pt",
  "created_at": "2024-10-01T12:00:00Z",
  "updated_at": "2025-02-10T09:30:00Z",
  "content_hash": "sha256:...",
  "embedding_model": "text-embedding-3-large",
  "acl": {
    "allowed_groups": ["juridico", "financeiro"],
    "allowed_users": []
  },
  "pii_flags": {
    "contains_personal_data": true,
    "contains_sensitive_data": false
  },
  "provenance": {
    "ingestion_pipeline_version": "v0.7.2",
    "parser_version": "pdfplumber-0.11.5",
    "chunker": {"type": "sentence_splitter", "size": 512, "overlap": 64}
  }
}
```

Notas de engenharia que evitam dores futuras:
- **IDs hierárquicos** ajudam em operações de delete/migração. Em Pinecone, há orientação explícita de que deletes por filtro de metadados podem ser caros e que uma convenção hierárquica de IDs pode tornar deletes mais eficientes. citeturn2search7  
- **Hash e docstore** viabilizam deduplicação e reprocessamento: LlamaIndex descreve mecanismos de dedup por `doc_id` e hash; e caching de transformações por hashing no pipeline de ingestão. citeturn6search15turn6search2  

### Tabela comparativa de vector stores (Milvus, FAISS, Pinecone, Weaviate, Chroma)

| Opção | Perfil de uso | Vantagens para deep research | Limitações típicas | Performance (indicativo) | Custo (indicativo) | Python |
|---|---|---|---|---|---|---|
| Milvus | vector DB distribuído (self-host/managed) | múltiplos índices (ex.: IVF_PQ) e explicações de index; foco em escala | operação e tuning de índices/cluster | IVF_PQ: menos memória, pode ser mais lento que grafos em alguns cenários | infra + operação (ou managed) | SDK Python (PyMilvus) e docs oficiais |
| FAISS | biblioteca ANN embutida (in-process) | performance e opções de compressão/GPU; bom para protótipos e pipelines locais | não é DB completo: persistência/ACL/metadados ficam na aplicação | paper descreve otimizações “billion-scale” com GPU/PQ | custo de infra/engenharia (licença MIT) | wrappers Python amplamente usados |
| Pinecone | vector DB managed/serverless | docs de hybrid search + filtros; gestão de custo e pricing calculator | lock-in e custo recorrente; arquitetura híbrida pode exigir gestão de índices (depende do modo) | custo de query pode escalar com tamanho do namespace (RUs) | serverless pay-per-request (ver calculadora/guia de custos) | SDK Python oficial |
| Weaviate | vector DB open-source + cloud | hybrid search BM25F + vector nativo; multi-tenancy isolando tenant por shard | operação no self-host; desenho do multi-tenancy precisa atenção | híbrido com fusão e pesos configuráveis | open-source (BSD 3) + custos de operação/cloud | cliente Python |
| Chroma | vector store open-source (local/HTTP/cloud) | DX forte e filtros por metadados (`where`); rápido para MVP | para grande escala, depende do modo e da arquitetura ao redor | adequado para dev/MVP; produção depende do modo de execução | open-source (Apache 2.0) + opções cloud | cliente Python |

Fontes primárias para os pontos acima (seleção):  
- Weaviate: híbrido BM25F+vector e multi-tenancy “1 shard por tenant” (isolamento). citeturn1search2turn2search2  
- Pinecone: hybrid search docs; filtro por metadados; custo por query em RUs e calculadora de preços. citeturn1search1turn2search3turn3search11turn3search3  
- Chroma: filtro por metadados via `where`. citeturn1search3  
- Milvus: IVF_PQ trade-off memória vs velocidade; explicações de index e armazenamento. citeturn1search0turn1search4  
- FAISS: paper “Billion-scale…” e licença MIT no repositório. citeturn2search4turn2search1  

## Modelos, embeddings e orquestração em Python

### Embeddings (comerciais e open-source) e implicações para português

Para PT, a decisão crítica é usar embeddings multilíngues (ou PT-otimizados) e **validar com dados reais**, porque benchmarks mostram que não existe método dominante em todas as tarefas/idiomas. citeturn10search0turn10search4

Modelos comerciais relevantes (primário/official docs):
- OpenAI: `text-embedding-3-large` é descrito como modelo mais capaz para tarefas em inglês e não-inglês; a documentação também explicita dimensão padrão **3072** (e opção de reduzir dimensões via parâmetro). citeturn4search2turn4search6  
- Cohere: `embed-multilingual-v3.0` com dimensão 1024 e versão “light” mais rápida (dimensão 384), explicitado na doc. citeturn4search3  
- Vertex AI da entity["company","Google","technology company"]: documentação indica que `gemini-embedding-001` usa vetores densos 3072-dimensionais (exemplo explícito). citeturn11search1

Modelos open-source relevantes:
- Multilingual E5: relatório técnico descreve metodologia e versões; destaca também uma variante instruction-tuned. citeturn10search1turn10search13  
- BGE-M3: paper descreve multi-lingualidade, multi-funcionalidade (denso, esparso, multi-vector) e suporte a entradas longas (até 8192 tokens). citeturn10search2turn10search10  
- Sentence-BERT: paper explica por que embeddings siamese/triplet tornam busca semântica eficiente vs cruzar pares com BERT completo. citeturn10search3turn10search7  

### Tabela comparativa de modelos de embedding

| Modelo | Tipo | Pontos fortes | Limitações | Performance (dica) | Custo (dica) | Python |
|---|---|---|---|---|---|---|
| OpenAI `text-embedding-3-large` | API | boa capacidade em não-inglês; dimensões configuráveis; docs claras | dependência de fornecedor | avalie no seu corpus PT; dimensão padrão 3072 | pricing oficial por token | SDK/HTTP amplo |
| Cohere `embed-multilingual-v3.0` | API | multilíngue; variante light mais rápida | dependência de fornecedor | bom baseline multi-idioma; compare com E5/BGE no seu domínio | pricing do provedor/marketplace | cliente Python |
| Vertex `gemini-embedding-001` | API | integração com stack GCP; 3072 dims | lock-in de cloud; governança de versão | fortalecer em ambientes já-GCP | pricing GCP | SDK GCP |
| Multilingual E5 | open | forte baseline multi-idioma; recipe publicado | exige serving/infra | bom para PT; mede Recall@k | custo = infra | HF/transformers |
| BGE-M3 | open | unifica retrieval denso/esparso/multi-vector; suporta contexto longo | maior complexidade | bom para stacks que querem “um modelo para várias funções” | custo = infra | HF + ecossistema |
| Sentence-BERT | open | base consolidada; eficiente para busca | SOTA depende do checkpoint | bom baseline rápido | custo = infra | sentence-transformers |

Fontes: dimensões e descrição OpenAI; embeddings guide; anúncio e pricing; Cohere docs (dimensão); Vertex docs (3072 dims); papers E5/BGE-M3/SBERT. citeturn4search6turn11search15turn4search3turn11search1turn10search13turn10search10turn10search7

### LLMs: APIs hospedadas, open-source e serving

**API hospedada** simplifica MLOps (qualidade, escala, manutenção), mas exige governança de dados e custo por token. **Self-host** dá controle e pode atender requisitos de soberania, mas exige serving eficiente e capacidade (GPU/CPU). citeturn7search2turn7search3turn9search5turn11search0

Servidores e padrões de deployment (Python-friendly):
- vLLM: destaca throughput, PagedAttention, continuous batching, quantizações e suporte a servidor compatível com API; há docs para “OpenAI-compatible server”. citeturn7search2turn7search10turn9search8  
- Hugging Face TGI: toolkit de serving com foco em otimizações para modelos open-source. citeturn7search3turn7search11  
- Ray Serve LLM: foca em serving distribuído com compatibilidade OpenAI e integração com vLLM; docs descrevem API e compatibilidade. citeturn9search5turn9search2turn9search12  
- KServe: inferência “serverless” em Kubernetes (útil para padrões de autoscaling e implantação padronizada). citeturn9search11  

### Orquestração: frameworks em Python e padrões recomendados

Para deep research, escolha um framework que favoreça: **workflows stateful**, **tooling**, **observabilidade** e **testabilidade**.

- LangChain descreve dois caminhos: **RAG agent** (flexível) e **cadeia 2-step** (mais rápida/1 chamada LLM por query). citeturn6search0turn6search4  
- LangGraph explicita a distinção: workflows têm caminhos predefinidos; agents são dinâmicos; e ressalta benefícios como persistência/streaming/debug. citeturn6search1turn6search5  
- LlamaIndex foca em ingestão e transformações (chunking, metadados, embeddings) e inclui caching/dedup no pipeline. citeturn6search13turn6search2turn6search15  
- Haystack enfatiza pipelines de index/query com componentes reaproveitáveis e até visualização em Mermaid. citeturn6search3turn6search7turn6search11  
- Semantic Kernel traz orquestração de agentes (com nota explícita de estágio experimental na feature de Agent Orchestration). citeturn7search0turn7search8  
- DSPy propõe “compilar” pipelines de chamadas a LMs em pipelines auto-melhoráveis orientados por métrica e relata ganhos com compilação. citeturn7search9turn7search1  

### Tabela comparativa de frameworks de orquestração

| Framework | Adequação a deep research | Forças | Riscos | Custo/perf (indício) | Python |
|---|---|---|---|---|---|
| LangChain | alta (ecossistema) | integrações e padrões de RAG; agent vs chain | pode ficar frágil sem disciplina e testes | custo depende de número de chamadas LLM | sim |
| LangGraph | muito alta (workflow-first) | workflows stateful, controle de loops e depuração | curva de aprendizado do grafo/estado | ajuda a limitar custo via controle explícito | sim |
| LlamaIndex | alta (ingestão/index) | pipeline de ingestão com caching/dedup | risco de sobreposição de camadas com outros frameworks | reduz custo de reprocessamento via caching | sim |
| Haystack | alta (produção/pipelines) | pipelines/mermaid/testabilidade | agentic avançado pode exigir design adicional | bom para modularidade e testes | sim |
| Semantic Kernel | média/alta | plugins e automação enterprise | agent orchestration “experimental” | depende do cenário enterprise | sim |
| DSPy | alta para “otimização por métrica” | compila e otimiza pipelines | requer maturidade em avaliação | pode reduzir retrabalho de prompting | sim |

Fontes: docs de cada framework e paper do DSPy. citeturn6search0turn6search1turn6search2turn6search3turn7search0turn7search9

### Snippets de Python (ingestão → retrieval híbrido → multi-step)

A seguir, exemplos “mínimos” para orientar implementação. (Em produção, acrescente retries, timeouts, tracing e controle de PII.)

**Ingestão com caching/dedup (LlamaIndex-style):** a documentação descreve caching por hash de (node + transformations) e dedup via docstore/id/hash. citeturn6search2turn6search15

```python
from llama_index.core.ingestion import IngestionPipeline
from llama_index.core.node_parser import SentenceSplitter

# Exemplo com embedder comercial (substitua por HF embeddings se necessário)
from llama_index.embeddings.openai import OpenAIEmbedding

def build_ingestion(vector_store, docstore):
    return IngestionPipeline(
        transformations=[
            SentenceSplitter(chunk_size=512, chunk_overlap=64),
            OpenAIEmbedding(model="text-embedding-3-large")
        ],
        vector_store=vector_store,
        docstore=docstore,
        # o pipeline usa hashing e pode cachear transformações
    )
```

**Busca híbrida + fusão por RRF (sparse BM25 + dense):** BM25 e RRF são fundamentos clássicos para recuperação e fusão; hybrid search também é explicitamente suportado em produtos/DBs. citeturn0search5turn0search3turn1search2turn1search1

```python
from dataclasses import dataclass
from typing import List, Dict, Tuple
import math

@dataclass
class Hit:
    chunk_id: str
    score: float
    source: str  # "bm25" ou "dense"
    metadata: dict
    text: str

def rrf_fusion(rankings: Dict[str, List[str]], k: int = 60) -> Dict[str, float]:
    """
    Reciprocal Rank Fusion: score(d) = sum 1/(k + rank_i(d))
    rankings: {"bm25":[chunk_id...], "dense":[chunk_id...]}
    """
    scores = {}
    for system, docs in rankings.items():
        for rank, doc_id in enumerate(docs, start=1):
            scores[doc_id] = scores.get(doc_id, 0.0) + 1.0 / (k + rank)
    return scores

def hybrid_retrieve(query: str, bm25_retriever, dense_retriever, top_k: int = 20) -> List[Hit]:
    bm25_hits: List[Hit] = bm25_retriever.search(query, top_k=top_k)     # retorna Hit
    dense_hits: List[Hit] = dense_retriever.search(query, top_k=top_k)   # retorna Hit

    bm25_rank = [h.chunk_id for h in bm25_hits]
    dense_rank = [h.chunk_id for h in dense_hits]
    fused = rrf_fusion({"bm25": bm25_rank, "dense": dense_rank})

    # reconstituir hits + score fusionado
    by_id = {h.chunk_id: h for h in (bm25_hits + dense_hits)}
    fused_hits = []
    for chunk_id, fused_score in sorted(fused.items(), key=lambda x: x[1], reverse=True)[:top_k]:
        h = by_id[chunk_id]
        fused_hits.append(Hit(
            chunk_id=chunk_id,
            score=fused_score,
            source="rrf",
            metadata=h.metadata,
            text=h.text
        ))
    return fused_hits
```

**Orquestração multi-step (planejar → reescrever → recuperar → rerank → sintetizar):** a motivação de estratégias adaptativas e de correção quando retrieval falha aparece em Adaptive-RAG e CRAG. citeturn13search0turn13search1

```python
from typing import Any, Callable

async def deep_research_answer(
    user_question: str,
    classify_complexity: Callable[[str], str],  # "factual"|"synthesis"|"context-heavy"
    rewrite_queries: Callable[[str, str], list[str]],
    retrieve: Callable[[str, int], list[Hit]],
    rerank: Callable[[str, list[Hit]], list[Hit]],
    synthesize: Callable[[str, list[Hit], str], dict],  # retorna {"answer":..., "citations":[...]}
    max_steps: int = 3,
) -> dict:
    qtype = classify_complexity(user_question)
    plan_queries = rewrite_queries(user_question, qtype)

    # limites simples por tipo
    top_k = 8 if qtype == "factual" else 20 if qtype == "synthesis" else 30
    steps = min(max_steps, 1 if qtype == "factual" else max_steps)

    all_hits: list[Hit] = []
    for _ in range(steps):
        for q in plan_queries:
            all_hits.extend(retrieve(q, top_k))

        # rerank quando precisa (síntese/context-heavy)
        hits = all_hits
        if qtype != "factual":
            hits = rerank(user_question, hits)

        # critério simples de “evidência insuficiente”
        if hits and hits[0].score > 0.15:  # limiar heurístico (ajuste por avaliação)
            break

        # refina queries (simplificado)
        plan_queries = rewrite_queries(user_question + " (refinar)", qtype)

    final_hits = hits[:top_k]
    return await synthesize(user_question, final_hits, qtype)
```

## Avaliação, operações, segurança LGPD e roadmap

### Métricas e avaliação por componente e por tipo de pergunta

**Retrieval (por componente):**  
- Para comparar BM25 vs denso vs híbrido: use **Recall@k, MRR, nDCG@k**; são padrões em IR e refletem “quão cedo” o trecho correto aparece. (BM25 e dense retrieval têm base teórica/empírica em IR; DPR reporta ganhos vs BM25 em top-k accuracy, e isso reforça medir retrieval separadamente.) citeturn0search5turn0search2turn0search6  

**RAG end-to-end (sem ground truth):**  
- RAGAS: avaliação “reference-free” de pipelines RAG. citeturn8search0turn8search4  
- ARES: avalia relevância de contexto, relevância da resposta e faithfulness; usa judges leves e fornece intervalos via PPI (útil para “confiança” de avaliação). citeturn8search1turn8search5turn8search9  

**Alucinação:**  
- SelfCheckGPT propõe detecção de alucinação sem base externa via consistência por amostragem; pode ser útil como “sinal” adicional, especialmente em respostas longas. citeturn8search2turn8search6  

**Cuidado com LLM-as-judge:**  
LLM-avaliadores têm vieses mensuráveis (ex.: posição/ordem/autoridade/estética) e podem ser “enganados” por formato; portanto, combine (i) avaliação automatizada, (ii) amostragem humana e (iii) meta-avaliação. citeturn14search2turn14search6turn14search8  

#### Plano de testes por tipo de pergunta (recomendação específica)

- **Factual**:  
  - Dataset: perguntas curtas com “resposta canônica” e “trechos fonte” (PT).  
  - Testes: taxa de citações corretas; taxa de “não encontrado” correta; factualidade/faithfulness (ARES/RAGAS) e regressão semanal. citeturn8search1turn8search0  

- **Síntese ampla**:  
  - Dataset: tópicos com múltiplas fontes e divergências propositais; avaliar cobertura e balanceamento.  
  - Testes: groundedness por seção; diversidade de fontes; consistência entre seções. citeturn8search1turn13search2  

- **Context-heavy**:  
  - Dataset: tarefas multi-step (perguntas que exigem decomposição); incluir casos “retrieval falha” para testar robustez.  
  - Testes: custo (tokens/chamadas), latência p95/p99, taxa de falha por iteração, robustez a retrieval ruim (CRAG-like gating) e alucinação. citeturn13search1turn3search11turn7search2  

### Observabilidade, monitoramento e logging

Para deep research, a observabilidade precisa ser **por etapa** (planejamento → retrieval → rerank → síntese): medir latência, custo, cobertura de fontes e taxa de fallback. O padrão consolidado para telemetria é OpenTelemetry (traces, métricas, logs e correlação). citeturn8search3turn8search11turn8search7

Para logs com implicações de segurança, o entity["organization","NIST","us standards institute"] tem guias de log management (SP 800-92) e um catálogo amplo de controles de segurança e privacidade (SP 800-53 Rev. 5), que ajudam a estruturar retenção, auditoria e controles (inclusive “audit and accountability”). citeturn9search0turn9search1turn9search4

### Segurança, privacidade, LGPD e políticas de PII/proveniência

A LGPD estabelece princípios (incluindo **segurança**) e obrigações de adoção de medidas técnicas e administrativas para proteger dados pessoais; e também define obrigação de comunicação de incidentes à ANPD e titulares em certas condições (art. 48). citeturn4search0turn4search1

A ANPD publicou um guia orientativo de segurança da informação para agentes de tratamento de pequeno porte e um checklist com medidas (conscientização/treinamento, controles organizacionais, etc.), que pode ser usado como baseline de políticas internas. citeturn5search4turn5search1

Além da LGPD, riscos específicos de apps com LLM incluem **prompt injection** (direto/indireto). O entity["organization","OWASP","security foundation"] descreve prompt injection como risco relevante (Top 10 para LLM apps) e fornece orientações/cheat sheets; também há recomendações de “zero trust” para conteúdo inserido em prompts em guias de engenharia. citeturn15search3turn15search4turn15search13

#### Exemplos de políticas (PII e proveniência) prontas para adaptar

**Política de PII (exemplo prático):**
- Classificar e taguear chunks com `pii_flags` e **bloquear** indexação/recuperação cruzada entre tenants por filtro obrigatório (`tenant_id`) e ACL (allowed_groups/users). (Multi-tenancy e filtros por metadados são mecanismos base em DBs vetoriais.) citeturn2search2turn2search3turn1search3  
- Criptografia em trânsito (TLS) e em repouso (KMS/rotacionamento de chaves), e logs sem conteúdo sensível (ou com redaction). (A LGPD exige medidas de segurança; NIST fornece diretrizes de log management.) citeturn4search0turn9search6turn9search0  
- Retenção mínima e segregação de ambientes (dev/stage/prod), com auditoria de acessos (NIST 800-53). citeturn9search1turn9search4  

**Política de proveniência (exemplo prático):**
- Toda afirmação “factual” deve ser acompanhada de **citação estruturada** (doc_id, seção, página/offset) ou marcada como “não encontrado nas fontes”. (RAG aponta proveniência como objetivo/questão central; APIs modernas suportam recursos de citação.) citeturn0search0turn11search3  
- Exibir ao usuário: fonte, data, trecho usado, e “por que foi recuperado” (score/fusão), especialmente em perguntas context-heavy. (CRAG e hybrid retrieval reforçam o papel de avaliar qualidade de retrieval e evidência.) citeturn13search1turn1search2  

### Trade-offs de escala, latência e custo

- **Híbrido + rerank** aumenta qualidade, mas adiciona custo/latência; por isso, roteamento por complexidade reduz overhead em perguntas simples (explicitamente alinhado ao objetivo de Adaptive-RAG). citeturn13search0turn6search4  
- Em serving self-host, throughput depende de batching e otimizações; vLLM documenta continuous batching e PagedAttention; Ray Serve LLM complementa com escalabilidade distribuída e compatibilidade OpenAI. citeturn7search2turn9search2turn9search5  
- Em vector DB managed, custo pode escalar com volume e escopo consultado; Pinecone documenta custo por query em função do tamanho do namespace (RUs) e fornece calculadora. citeturn3search11turn3search3  

### Roadmap de implementação (milestones, esforço e risco)

| Marco | Entregáveis | Esforço | Risco principal | Mitigações recomendadas |
|---|---|---|---|---|
| MVP de ingestão + schema | parsing, chunking, metadados, embeddings, upsert; docstore + dedup | Médio | reindex/dedup mal definidos | usar `doc_id` estável + hash + pipeline com caching/dedup | citeturn6search15turn6search2 |
| MVP de RAG factual com citações | retrieval híbrido simples + resposta curta + citações | Médio | prompts “inventam” quando falta evidência | regra “cite or say unknown”; top-k pequeno; filtros rígidos | citeturn1search2turn0search0 |
| Síntese multi-doc com rerank | fusão (RRF) + reranker + montagem de contexto | Alto | custo/latência | rerank só para “síntese/context-heavy”; caching e limites | citeturn0search3turn12search0 |
| Orquestração multi-step controlada | planner + loops limitados + query refinement + fallback | Alto | runaway agent / loops caros | limites de passos/tokens; roteamento por complexidade | citeturn6search1turn13search0 |
| Avaliação automatizada + golden sets PT | harness (RAGAS/ARES), regressão e painéis | Médio | LLM-judge bias e overfitting | amostragem humana + meta-avaliação | citeturn8search0turn8search1turn14search2 |
| Segurança LGPD + observabilidade | políticas PII, logs/traces OTel, incident process | Médio–Alto | vazamento de dados, prompt injection | OWASP LLM Top 10 + zero-trust em prompts + filtros ACL obrigatórios | citeturn4search0turn15search3turn8search3 |

### Timeline sugerida (Mermaid)

```mermaid
gantt
  title Roadmap sugerido para Deep Research (orientativo)
  dateFormat  YYYY-MM-DD

  section Fundação
  Schema + ingestão + dedup/caching     :a1, 2026-03-24, 21d
  MVP RAG factual com citações          :a2, after a1, 14d

  section Qualidade
  Híbrido + RRF + rerank                :b1, after a2, 21d
  Harness de avaliação (RAGAS/ARES)     :b2, after a2, 21d

  section Orquestração
  Workflow multi-step + roteamento      :c1, after b1, 28d

  section Produção
  Observabilidade (OTel) + SLOs         :d1, after b1, 21d
  Segurança LGPD + OWASP mitigations    :d2, after b1, 21d
```

(Leitura final) O desenho acima “fecha o triângulo” de deep research: **capacidade** (retrieval + síntese), **confiabilidade** (avaliação + proveniência) e **governança** (segurança/LGPD + observabilidade). A evidência técnica e normativa usada aqui privilegia papers e docs oficiais (RAG/DPR/BM25/RRF/HNSW; docs de vector DBs e embeddings; guias de risco/segurança e LGPD/ANPD). citeturn0search4turn0search10turn0search5turn0search3turn12search9turn1search2turn4search6turn4search0turn5search4turn15search3
