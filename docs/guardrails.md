# DSGE Operational Guardrails (SSOT Operacional)

Este documento define as regras invariantes para qualquer trabalho realizado no repositório DSGE.

## 1. Single Source of Truth

O paper/draft do projeto é a fonte principal de verdade conceitual e metodológica.

Toda implementação deve preservar a arquitetura central do método descrito no paper.

Se houver conflito entre:
- comentários do código
- documentação secundária
- sugestões anteriores
- decisões locais de implementação

o paper prevalece.

## 2. Pipeline Algorítmico Invariável

O método deve preservar a seguinte sequência conceitual:

1. retrieval inicial
2. construção de grafo semântico
3. difusão de relevância
4. detecção de fronteiras
5. expansão do grafo
6. geração de nós de síntese
7. merge/coarsening
8. repetição iterativa

Essa ordem é o backbone do sistema.

## 3. Fronteira Científica

O sistema não deve introduzir como mecanismo central:

- treinamento de modelos
- Graph Neural Networks completas
- reinforcement learning
- aprendizado end-to-end

Esses tópicos pertencem apenas a Future Work.

## 4. Natureza do Projeto

O projeto é:
- um package Python de pesquisa
- uma plataforma experimental
- uma implementação de referência do paper
- uma base para avaliação incremental do algoritmo

O projeto não é:
- um agent framework genérico
- um produto SaaS
- um sistema distribuído
- uma aplicação orientada a UI como núcleo

## 5. Estrutura Arquitetural

O package principal é `dsge`.

A separação modular deve ser preservada:
- `config`
- `core`
- `retrieval`
- `graph`
- `diffusion`
- `frontier`
- `expansion`
- `synthesis`
- `coarsening`
- `metrics`
- `evaluation`
- `embeddings`
- `llm`
- `data`
- `viz`
- `cli`

Não colapsar módulos sem necessidade forte.

## 6. Providers e Backends

O sistema deve suportar:
- OpenAI
- Ollama

Para:
- LLM
- embeddings

Regras:
- provider explícito vence
- `auto` prefere OpenAI se `OPENAI_API_KEY` existir
- fallback para Ollama se disponível
- erro claro e acionável se nenhum backend estiver disponível

Nenhum módulo fora de `llm/` e `embeddings/` pode acessar diretamente SDKs ou endpoints de providers.

## 7. Degradação Graciosa

Se LLM não estiver disponível, o sistema deve continuar operando sempre que possível.

Exemplos:
- síntese pode degradar para modo extrativo
- answer generation pode retornar estrutura ou evidência ao invés de texto fluente

## 8. Rastreabilidade Experimental

Toda etapa importante deve preservar metadados para inspeção posterior:
- origem dos nós
- iteração de criação
- scores de relevância
- fonte de expansão
- merges realizados
- backend/modelo usado em síntese
- parâmetros da run

## 9. Visualização como Parte do Sistema

A visualização não é um extra cosmético.

Ela deve materializar:
- descoberta progressiva do espaço semântico
- difusão de relevância
- fronteiras informacionais
- síntese e merge/coarsening
- formação de silhueta semântica

A filosofia visual do projeto é:
**semantic cartography**.

## 10. Snapshots são Artefatos de Primeira Classe

Cada iteração deve poder gerar snapshots serializáveis para:
- replay
- visualização
- debugging
- comparação entre runs
- análise experimental

## 11. Princípios de Implementação

Priorizar:
- clareza
- modularidade
- alinhamento com o paper
- testabilidade
- reprodutibilidade

Evitar:
- overengineering
- infra desnecessária
- abstrações vagas
- dependências ocultas
- lógica implícita entre módulos

## 12. Política de Prompt Execution

Antes de executar qualquer prompt de implementação:
1. ler este documento
2. inspecionar o estado atual do repositório
3. identificar o que já foi produzido
4. evitar sobrescrever trabalho válido
5. registrar suposições se algo estiver ambíguo

## 13. Ordem de Precedência

Em caso de conflito, obedecer nesta ordem:

1. paper/draft
2. guardrails.md
3. documentação técnica do projeto
4. arquitetura já consolidada no repositório
5. prompts da fase atual

## 14. Regra de Não-Reinvenção

Não reinventar a arquitetura a cada fase.
Não transformar o projeto em outro tipo de sistema.
Toda evolução deve ser incremental e coerente com o que já foi definido.

## 15. Definição de Sucesso

Cada fase deve produzir artefatos que:
- mantenham coerência com o paper
- possam ser usados pela próxima fase
- sejam observáveis e reprodutíveis
- não destruam decisões arquiteturais anteriores