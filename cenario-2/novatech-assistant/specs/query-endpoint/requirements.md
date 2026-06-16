# Requisitos — Query Endpoint (`POST /api/query`)

**Data:** 2026-06-16
**Status:** Preenchido a posteriori (ver nota de desvio em `plan.md`). Derivado do `plan.md` aprovado e das ADRs 0001–0004; não introduz requisitos novos fora do plano.

## História

Como atendente da NovaTech,
quero fazer uma pergunta em linguagem natural sobre políticas, procedimentos e SLAs e receber uma resposta com a fonte citada,
para que eu atenda o cliente com a informação correta e verificável sem consultar manualmente os documentos de negócio.

## Critérios de aceite

### CA-01 — Input inválido retorna 400
**Dado** que o atendente envia um payload com `query` vazia ou com mais de 2000 caracteres
**Quando** o endpoint valida a entrada (`validateQueryInput`, T-001)
**Então** a resposta é HTTP 400 com corpo `{ error: string, details: ZodIssue[] }` (plan.md §2, tabela de erros)

### CA-02 — Campo não declarado é rejeitado
**Dado** que o atendente envia um payload com um campo fora do contrato (ex.: `{ query: "ok", internalFlag: true }`)
**Quando** o schema Zod estrito (`.strict()`) valida a entrada
**Então** a resposta é HTTP 400 (parse estrito exigido em plan.md §2; lição do bug P2 da T-001)

### CA-03 — Corpo não-JSON retorna 400
**Dado** que o atendente envia um corpo de requisição que não é JSON válido
**Quando** o handler tenta desserializar o corpo (`request.json()`)
**Então** a resposta é HTTP 400 estruturado, não 500 (correção do bug P1 da T-001)

### CA-04 — Resposta cita a fonte
**Dado** que existem chunks relevantes (score ≥ 0.75) para a query
**Quando** o assistente responde com HTTP 200
**Então** o corpo inclui `source_documents` com ao menos um item contendo `id`, `title`, `excerpt` e `score` (guardrail AGENTS.md; plan.md §2 output)

### CA-05 — Contradição entre versões prioriza maior score
**Dado** que o corpus retorna chunks conflitantes sobre o mesmo documento (ex.: PROC-042v1 fator 1.5 e PROC-042v2 fator 1.4)
**Quando** ambas as versões são recuperadas para a mesma query
**Então** a resposta usa a fonte de maior `score` e inclui a nota de contradição definida em plan.md §3 (ADR-0003)

### CA-06 — Query sem chunks relevantes retorna 422
**Dado** que a query é processável mas nenhum chunk atinge o threshold de score (índice vazio ou abaixo de 0.75)
**Quando** a etapa de busca retorna zero chunks elegíveis
**Então** a resposta é HTTP 422 (plan.md §2, tabela de erros; ADR-0002)

### CA-07 — Dependência externa indisponível retorna 503 com Retry-After
**Dado** que o Azure AI Search ou o Azure OpenAI falham após as 3 tentativas com backoff 1s/2s/4s
**Quando** a chamada externa esgota os retries
**Então** a resposta é HTTP 503 com header `Retry-After: 30` (ADR-0004; plan.md §2 e §4)

## Fora do escopo

- Autenticação / autorização (sem token de API neste exercício) — plan.md §6
- Configuração real de Azure AI Search e Azure OpenAI (stubs inline com fixtures) — plan.md §6
- Painel web (spec separada) — plan.md §6
- Pipeline de ingestão de documentos (spec separada) — plan.md §6
- Cálculo do valor total do frete (apenas a recuperação/citação da regra, não o cálculo)

## Perguntas em aberto

- [ ] Para chamados em aberto anteriores à vigência da PROC-042v2, a resposta deve usar v1 ou v2? (mesma dúvida do exemplo da skill `spec-template`)
- [ ] Quando `sessionId` é omitido, o endpoint deve gerar um UUID v4 novo e espelhá-lo no output (plan.md §2 sugere "gerado") — confirmar formato e persistência.
- [ ] Limite de latência p95 esperado para a resposta 200 (não definido no plan.md; necessário para CA verificável de performance, se exigido).
