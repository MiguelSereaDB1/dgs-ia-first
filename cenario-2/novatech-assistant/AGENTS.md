# AGENTS.md — NovaTech Assistant

> Constitution do projeto. Todo agente de IA (Copilot, Claude Code) lê este arquivo antes de gerar qualquer artefato.
> As seções abaixo são preenchidas por papéis diferentes nos exercícios do Cenário 2.

## Project Overview

NovaTech Assistant é um agente de atendimento RAG (Retrieval-Augmented Generation) para a equipe logística da NovaTech. Responde perguntas sobre procedimentos internos, SLAs e regras de frete consultando documentos locais em `docs/novatech/` e o corpus de chunks em `data/retrieval-corpus/`.

**Cenário:** Prática 2 — Estruturação com IA (Cenário 2). Implementação de produção do protótipo open-source validado no Cenário 1 (Dev 1.3).

**Stack:** Azure Functions v4 · TypeScript 5.5 strict · Zod · pino · Azure AI Search (stub) · Azure OpenAI GPT-4o (stub)

## Tech Stack & Architecture

| Camada | Tecnologia | Versão | Observação |
|--------|-----------|--------|------------|
| Runtime | Azure Functions | v4 | HTTP trigger, ESM |
| Linguagem | TypeScript | 5.5, strict:true | ESNext modules |
| Validação | Zod | ^3.23 | safeParse em todas as entradas externas |
| Logging | pino | ^10.3 | Nunca console.log |
| Testes | Vitest | ^2.0 | Sem mocks de serviços externos nas unit tests |
| Busca | Azure AI Search | stub | Interface SearchService — ver skills/domain/azure-ai-search-integration.md |
| LLM | Azure OpenAI GPT-4o | stub | Interface CompletionService |

### Gerenciamento de Contexto (ADR-0002)

**Origem:** Cenário 1 Dev 1.3 — validado no protótipo open-source.

- Máximo **5 chunks** por query
- Cada chunk ≤ **512 tokens**
- Threshold mínimo de score: **0.75** (chunks abaixo são descartados)
- Contradições entre chunks: priorizar chunk com score mais alto (ADR-0003)
- Retry em dependências externas: backoff exponencial 1s → 2s → 4s (ADR-0004)

## Coding Standards (Tech Lead)

Referência completa: [`skills/foundation/typescript-conventions.md`](skills/foundation/typescript-conventions.md)

**Regras inegociáveis (bloqueiam merge):**
- `no-any`: proibido `as any`, `as unknown as X`, ou `@ts-ignore`
- `no-console`: proibido `console.log/warn/error` — sempre pino com structured logging
- `typed-errors`: sempre usar erros tipados de `src/shared/errors.ts` (ValidationError, SearchError, CompletionError)
- `esm-only`: apenas `import/export` ESM; proibido `require()`
- `pure-functions`: funções sem I/O devem ser puras (testáveis sem mock)
- `safe-parse`: toda entrada externa deve passar por `safeParse` do Zod antes de uso

**Linters configurados:** `eslint.config.js` com `typescript-eslint` strict. `tsc --noEmit` deve passar em zero erros.

## Product Rules & Guardrails (Product Specialist)

O assistente responde apenas perguntas sobre domínio logístico da NovaTech (devoluções, frete, SLA, procedimentos). Fora desse escopo, retornar mensagem de recusa educada sem tentar responder.

**Guardrails obrigatórios:**
- Nunca responder com informação de versão desatualizada sem avisar o usuário (ADR-0003: priorizar chunk com score mais alto em caso de contradição entre versões)
- Sempre citar a fonte do chunk na resposta (`Fonte: PROC-042v2-A`)
- Nunca inventar valores numéricos (fatores de frete, prazos, SLAs) sem fonte documentada
- Respostas em português brasileiro; formato estruturado com negrito para valores-chave

## Testing Standards (QA)

Referência completa: [`skills/domain/testing-patterns.md`](skills/domain/testing-patterns.md)

- Framework: Vitest com `vitest.config.ts`
- Unit tests: `tests/functions/` espelha `src/functions/`
- Sem mocks de I/O em unit tests de funções puras
- Stubs inline para interfaces (SearchService, CompletionService) nas integration tests
- Rodar antes de cada commit: `npm test && tsc --noEmit && npm run lint`
- Coverage mínimo para merge: 80% nas funções de `src/functions/query/`

## Project Management Rules (Delivery Manager)

- Tasks seguem o formato `T-XXX` definido em `specs/` — não criar tasks fora desse padrão
- Cada task deve ter spec aprovada antes de codificação iniciar
- PRs bloqueados se `tsc --noEmit` ou `npm test` falhar (CI obrigatório)
- Sem commits direto em `main` — todo código via PR com pelo menos 1 review
- Tasks T-002 a T-006 do query endpoint estão priorizadas para o próximo sprint

## Build & Deploy

```bash
npm run build   # tsc -p . → dist/
npm test        # vitest run
npm run lint    # eslint .
```

**CI/CD:** `.github/workflows/ci.yml` (build + test) e `cd.yml` (deploy Azure).
**Infra:** Bicep em `infra/` — módulos separados por recurso (functions, ai-search, cosmos, openai).
**Ambientes:** dev / staging / prod via `infra/parameters/`.
