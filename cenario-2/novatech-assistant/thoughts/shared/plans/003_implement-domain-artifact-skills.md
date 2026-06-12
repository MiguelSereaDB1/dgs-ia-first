# Implementar Domain e Artifact Skills (Ex. 2.3)

## Overview

Preencher dois arquivos de skill vazios (0 bytes) que existem apenas como stubs: `skills/domain/azure-functions-endpoint.md` e `skills/artifact/create-rag-endpoint.md`. O objetivo é elevar o score D3 de 2.8 para 3.0 no Exercício 2.3, tornando a estratégia de skills executável — não apenas descritiva.

## Current State Analysis

| Arquivo | Estado | Tamanho |
|---------|--------|---------|
| `skills/foundation/typescript-conventions.md` | Completo — padrão de referência | 8.848 bytes |
| `skills/domain/testing-patterns.md` | Completo — referência secundária | 2.950 bytes |
| `skills/domain/azure-functions-endpoint.md` | **Stub vazio** | 0 bytes |
| `skills/artifact/create-rag-endpoint.md` | **Stub vazio** | 0 bytes |

Código existente disponível para exemplos NovaTech reais:
- `src/functions/query/handler.ts` — handler com pino, ValidationError, try/catch
- `src/functions/query/validator.ts` — Zod safeParse, .trim().min(1).max(2000)
- `src/shared/errors.ts` — ValidationError com ZodIssue[]

## Desired End State

Ambos os arquivos seguem exatamente o padrão de `typescript-conventions.md`:
- Frontmatter (`name`, `description`)
- `# Título (Camada)` 
- `## Quando usar`
- `## Stack` (confirmada no repo)
- `## Regras` — ≥ 3 regras com DO/DON'T em código NovaTech real (sem foo/bar)
- `## Anti-padrões que LLMs cometem aqui` — ≥ 3, específicos de LLM neste contexto
- `## Checklist de auto-revisão`
- `## Notas` — ajustes do que existe realmente no repo

## What We're NOT Doing

- Não preencher outros stubs (`error-handling.md`, `project-structure.md`, etc.)
- Não modificar `AGENTS.md` ou `skills-strategy.md`
- Não alterar código-fonte em `src/`
- Não criar testes novos
- Não mover comentários do `mcp.json` (gap do Ex. 2.1 — fora do escopo)

---

## Phase 1: `skills/domain/azure-functions-endpoint.md`

### Overview

Domain skill ensinando o padrão de handler Azure Functions v4 no NovaTech. Não duplica `typescript-conventions.md` — foca em estrutura de endpoint, assinatura do SDK, resposta HTTP e mapeamento de erros de domínio para status HTTP.

### File to write

**Path:** `Prática 2 - V2/novatech-assistant/skills/domain/azure-functions-endpoint.md`

**Content:**

```markdown
---
name: azure-functions-endpoint
description: Implemente este handler como Azure Function v4 com o padrão do projeto
---

# Azure Functions Endpoint (Domain Skill)

## Quando usar

Use esta skill ao criar ou modificar qualquer HTTP trigger do NovaTech Assistant.
Ela cobre o padrão de registro de endpoint, assinatura do handler, estrutura de resposta e
mapeamento de erros de domínio para status HTTP. Pré-requisito implícito: `skills/foundation/typescript-conventions.md`.

## Stack (confirmada no repo)

- Azure Functions v4 SDK (`@azure/functions`) — HTTP trigger, ESM.
- Registro via `app.http()` no mesmo arquivo do handler ou em `src/app.ts`.
- Logging via pino injetado — nunca `context.log` nem `console.*`.
- Erros tipados de `src/shared/errors.ts`: `ValidationError`, `SearchError`, `CompletionError`.

## Regras

### R1 — Registro: declarar o trigger com `app.http()` no mesmo módulo do handler

**Enforcement:** revisão de código — sem `app.http()`, o Azure Functions não registra o endpoint.

✅ DO
```typescript
import { app, HttpRequest, HttpResponseInit, InvocationContext } from "@azure/functions";
import pino from "pino";
import { ValidationError } from "../../shared/errors.js";
import { validateQueryInput } from "./validator.js";

const logger = pino({ name: "query-handler" });

export async function queryHandler(
  request: HttpRequest,
  _context: InvocationContext,
): Promise<HttpResponseInit> {
  logger.info({ event: "query.request.received" }, "query request received");
  const rawBody = await request.json();
  validateQueryInput(rawBody);
  return { status: 501, jsonBody: { error: "Not implemented" } };
}

app.http("query", {
  methods: ["POST"],
  authLevel: "anonymous",
  route: "query",
  handler: queryHandler,
});
```

❌ DON'T
```typescript
// Registrar fora do módulo ou exportar sem registrar — o trigger não é inicializado.
export default async function handler(request: unknown) {
  return { body: "ok" };
}
```

---

### R2 — Assinatura: usar `HttpRequest` e `InvocationContext` do SDK; nunca tipos caseiros

**Enforcement:** `tsc --noEmit` — tipos caseiros aceitam payloads inválidos e quebram em produção.

✅ DO
```typescript
import type { HttpRequest, HttpResponseInit, InvocationContext } from "@azure/functions";

export async function queryHandler(
  request: HttpRequest,
  _context: InvocationContext,
): Promise<HttpResponseInit> {
  const raw = await request.json();
  // raw: unknown — validação obrigatória antes do uso
  return { status: 200, jsonBody: { answer: "..." } };
}
```

❌ DON'T
```typescript
// Tipo caseiro aceita qualquer objeto — perde type safety do SDK.
type QueryHttpRequest = { json(): Promise<unknown> };

export async function queryHandler(request: QueryHttpRequest): Promise<{ status: number }> {
  const raw = await request.json();
  return { status: 200 };
}
```

---

### R3 — Resposta: retornar `HttpResponseInit` com `status` e `jsonBody` sempre explícitos

**Enforcement:** revisão de código — ausência de `status` faz o Azure Functions responder 200 por padrão,
mascarando erros reais para clientes.

✅ DO
```typescript
import { ValidationError } from "../../shared/errors.js";

export async function mapErrorToResponse(error: unknown): Promise<HttpResponseInit> {
  if (error instanceof ValidationError) {
    return {
      status: 400,
      jsonBody: { error: error.message, details: error.details },
    };
  }
  throw error; // Erros não mapeados relançados — Azure Functions responde 500
}
```

❌ DON'T
```typescript
// Retornar body sem status — Azure Functions assume 200 mesmo em erros de negócio.
return { jsonBody: { error: "Falha na validação" } };

// Absorver todos os erros com 500 — impede rastreio diferenciado de ValidationError vs SearchError.
catch (error) {
  return { status: 500, jsonBody: { error: "Internal error" } };
}
```

---

### R4 — Handler = orquestração pura; delegar lógica para funções externas

**Enforcement:** revisão de código — handler com lógica inline é intestável sem instanciar o runtime do Azure.

✅ DO
```typescript
// Handler: apenas parse → validate → orchestrate → map errors
export async function queryHandler(
  request: HttpRequest,
  _context: InvocationContext,
): Promise<HttpResponseInit> {
  logger.info({ event: "query.request.received" }, "query request received");
  try {
    const rawBody = await request.json();
    const input = validateQueryInput(rawBody);         // função pura, testável
    const result = await runQueryPipeline(input);      // serviço injetável
    return { status: 200, jsonBody: result };
  } catch (error: unknown) {
    return mapErrorToResponse(error);                  // função pura, testável
  }
}
```

❌ DON'T
```typescript
// Lógica de validação e negócio inline no handler — impossível testar sem runtime.
export async function queryHandler(request: HttpRequest): Promise<HttpResponseInit> {
  const body = await request.json() as { query: string };
  if (!body.query || body.query.trim().length === 0) {
    return { status: 400, jsonBody: { error: "Query vazia" } };
  }
  // ... 50 linhas de lógica de busca e montagem de prompt inline
}
```

## Anti-padrões que LLMs cometem aqui

- Usar `req.body` estilo Express em vez de `await request.json()`.
  Problema neste projeto: `HttpRequest` do Azure Functions v4 não tem `.body` síncrono; acesso
  direto retorna `undefined` silenciosamente.
  Como evitar: sempre `await request.json()` para body JSON; `await request.text()` para body raw.
  ❌ DON'T
  ```typescript
  const body = (request as unknown as { body: unknown }).body;
  ```

- Absorver todas as exceções no handler e retornar 500 genérico.
  Problema neste projeto: `ValidationError` (status 400), `SearchError` (status 503) e
  `CompletionError` (status 503) têm semânticas distintas para o cliente; 500 genérico
  impede retry inteligente e dificulta rastreio de incidentes.
  Como evitar: mapear cada tipo de erro tipado para o status HTTP correto; relançar o restante.
  ❌ DON'T
  ```typescript
  } catch (error: unknown) {
    return { status: 500, jsonBody: { error: "Algo deu errado" } };
  }
  ```

- Esquecer de registrar o handler com `app.http()`.
  Problema neste projeto: o endpoint existe como função TypeScript mas não como trigger HTTP —
  o Azure Functions Worker ignora exports não registrados.
  Como evitar: adicionar `app.http(...)` no mesmo arquivo, logo após a definição do handler.
  ❌ DON'T
  ```typescript
  // Arquivo query/handler.ts sem app.http() — endpoint nunca ativado em produção.
  export async function queryHandler(...): Promise<HttpResponseInit> { ... }
  ```

## Checklist de auto-revisão

- [ ] Handler importa `HttpRequest`, `InvocationContext`, `HttpResponseInit` de `@azure/functions`.
- [ ] `app.http()` presente no mesmo módulo com `methods`, `authLevel` e `route` explícitos.
- [ ] Handler não contém lógica de negócio inline — apenas parse, validate, delegate, map errors.
- [ ] Cada tipo de erro tipado (`ValidationError`, `SearchError`, `CompletionError`) mapeado para status HTTP correto.
- [ ] Erros não reconhecidos são relançados — nunca absorvidos em catch genérico com 500.
- [ ] `request.json()` chamado com `await` dentro de try/catch para capturar JSON malformado.
- [ ] Nenhum `console.log/warn/error` — apenas pino com `logger.info/error({ event: "..." }, "msg")`.

## Notas

- Conflito ajustado: o `handler.ts` atual do query endpoint usa tipos caseiros (`QueryHttpRequest`,
  `QueryHttpResponse`) porque foi gerado na fase de stub (T-001). Ao implementar T-005, substituir
  pelos tipos reais do SDK `@azure/functions`.
- `@azure/functions` não está no `package.json` atual (apenas `vitest`, `zod`, `pino` e `typescript`).
  Adicionar `npm install @azure/functions` ao checklist de setup antes de T-005.
- `authLevel: "anonymous"` é correto para dev; em prod, usar `"function"` com chave gerenciada pelo
  Azure Portal (não armazenar chaves no repositório).
```

---

## Phase 2: `skills/artifact/create-rag-endpoint.md`

### Overview

Artifact skill que fornece o template completo para scaffolding de um novo endpoint RAG. Ao contrário das Domain skills (que ensinam padrões), esta skill é uma sequência passo a passo que o agente segue com desvios mínimos. Incorpora implicitamente todas as Foundation e Domain skills.

### File to write

**Path:** `Prática 2 - V2/novatech-assistant/skills/artifact/create-rag-endpoint.md`

**Content:**

```markdown
---
name: create-rag-endpoint
description: Crie um novo endpoint RAG seguindo o template do projeto
---

# Create RAG Endpoint (Artifact Skill)

## Quando usar

Use esta skill para fazer scaffold de um novo endpoint HTTP que consulta documentos NovaTech via RAG
(Retrieval-Augmented Generation). Ela gera os 3 artefatos obrigatórios — validator, handler e testes —
respeitando as restrições das ADRs 0001–0004.

Esta skill pressupõe que as seguintes skills foram aplicadas:
- `skills/foundation/typescript-conventions.md`
- `skills/foundation/error-handling.md`
- `skills/domain/azure-functions-endpoint.md`
- `skills/domain/testing-patterns.md`

## Artefatos gerados

| Arquivo | Responsabilidade |
|---------|----------------|
| `src/functions/<nome>/validator.ts` | Schema Zod + função `validate<Nome>Input` |
| `src/functions/<nome>/handler.ts` | HTTP trigger + `app.http()` |
| `tests/functions/<nome>/validator.test.ts` | Testes da função pura de validação |

## Restrições ADR obrigatórias (não negociáveis)

Estas restrições vêm das ADRs fechadas e **prevalecem sobre qualquer padrão de código**:

| Restrição | Origem | Valor |
|-----------|--------|-------|
| Máximo de chunks por query | ADR-0002 | 5 |
| Score mínimo de relevância | ADR-0002 | 0.75 |
| Estratégia de contradição | ADR-0003 | Chunk com score mais alto prevalece |
| Retry em dependências externas | ADR-0004 | Backoff exponencial: 1s → 2s → 4s |
| Citar fonte na resposta | AGENTS.md | `Fonte: <chunk-id>` |

## Template Passo a Passo

### Passo 1: `src/functions/<nome>/validator.ts`

```typescript
import { z } from "zod";
import { ValidationError } from "../../shared/errors.js";

// Schema: adaptar campos ao contrato do endpoint.
// Regra: toda string de entrada deve ter .trim().min(1) para rejeitar strings de espaços.
const <Nome>InputSchema = z.object({
  query: z.string().trim().min(1).max(2000),
  sessionId: z.string().uuid().optional(),
});

export type <Nome>Input = z.infer<typeof <Nome>InputSchema>;

export function validate<Nome>Input(raw: unknown): <Nome>Input {
  const result = <Nome>InputSchema.safeParse(raw);
  if (!result.success) {
    throw new ValidationError("Invalid <nome> input.", result.error.issues);
  }
  return result.data;
}
```

### Passo 2: `src/functions/<nome>/handler.ts`

```typescript
import { app, HttpRequest, HttpResponseInit, InvocationContext } from "@azure/functions";
import pino from "pino";
import { ValidationError, SearchError, CompletionError } from "../../shared/errors.js";
import { validate<Nome>Input } from "./validator.js";
import type { SearchService } from "../../services/search.js";
import type { CompletionService } from "../../services/completion.js";

const logger = pino({ name: "<nome>-handler" });

// Injetar serviços como parâmetros facilita testes sem mocks de módulo.
export async function <nome>Handler(
  request: HttpRequest,
  _context: InvocationContext,
  search: SearchService,
  completion: CompletionService,
): Promise<HttpResponseInit> {
  logger.info({ event: "<nome>.request.received" }, "<nome> request received");

  try {
    const rawBody = await request.json();
    const input = validate<Nome>Input(rawBody);

    // ADR-0002: máximo 5 chunks, score mínimo 0.75
    const chunks = await search.search(input.query);
    const topChunks = chunks
      .filter((c) => c.score >= 0.75)
      .sort((a, b) => b.score - a.score)
      .slice(0, 5);

    if (topChunks.length === 0) {
      return {
        status: 422,
        jsonBody: { error: "Nenhum documento relevante encontrado para a query." },
      };
    }

    const answer = await completion.complete(input.query, topChunks);

    logger.info({ event: "<nome>.request.completed", chunkCount: topChunks.length }, "<nome> completed");

    return {
      status: 200,
      jsonBody: {
        answer: answer.text,
        source: topChunks[0].id,  // ADR-0003: chunk com maior score citado como fonte
      },
    };
  } catch (error: unknown) {
    if (error instanceof ValidationError) {
      logger.info({ event: "<nome>.validation_failed", details: error.details }, "validation failed");
      return { status: 400, jsonBody: { error: error.message, details: error.details } };
    }
    if (error instanceof SearchError) {
      logger.error({ event: "<nome>.search_failed" }, "search service unavailable");
      return { status: 503, jsonBody: { error: "Serviço de busca indisponível." } };
    }
    if (error instanceof CompletionError) {
      logger.error({ event: "<nome>.completion_failed" }, "completion service unavailable");
      return { status: 503, jsonBody: { error: "Serviço de geração indisponível." } };
    }
    throw error;
  }
}

app.http("<nome>", {
  methods: ["POST"],
  authLevel: "anonymous",
  route: "<nome>",
  handler: (req, ctx) =>
    <nome>Handler(req, ctx, /* injetar SearchService */, /* injetar CompletionService */),
});
```

### Passo 3: `tests/functions/<nome>/validator.test.ts`

```typescript
import { describe, it, expect } from "vitest";
import { validate<Nome>Input } from "../../../src/functions/<nome>/validator.js";

describe("validate<Nome>Input", () => {
  it("rejeita query vazia", () => {
    expect(() => validate<Nome>Input({ query: "" })).toThrow("Invalid <nome> input.");
  });

  it("rejeita query com apenas espaços", () => {
    expect(() => validate<Nome>Input({ query: "   " })).toThrow();
  });

  it("aceita query válida sem sessionId", () => {
    const result = validate<Nome>Input({ query: "prazo de devolução PROC-042" });
    expect(result.query).toBe("prazo de devolução PROC-042");
    expect(result.sessionId).toBeUndefined();
  });

  it("aceita query válida com sessionId UUID", () => {
    const result = validate<Nome>Input({
      query: "fator de peso frete especial",
      sessionId: "123e4567-e89b-12d3-a456-426614174000",
    });
    expect(result.sessionId).toBe("123e4567-e89b-12d3-a456-426614174000");
  });

  it("rejeita objeto vazio", () => {
    expect(() => validate<Nome>Input({})).toThrow();
  });
});
```

## Anti-padrões que LLMs cometem aqui

- Não filtrar chunks por score e retornar todos os resultados da busca.
  Problema neste projeto: chunks com score < 0.75 contêm informação de versões desatualizadas
  (ex.: PROC-042v1 com fator 1.5 em vez de PROC-042v2 com fator 1.4), violando ADR-0003.
  Como evitar: sempre aplicar `.filter((c) => c.score >= 0.75)` antes de montar o prompt.
  ❌ DON'T
  ```typescript
  const chunks = await search.search(input.query);
  // Usar todos os chunks sem filtro — risco de resposta com dado desatualizado.
  const answer = await completion.complete(input.query, chunks);
  ```

- Retornar mais de 5 chunks para o modelo de completion.
  Problema neste projeto: viola o budget de contexto da ADR-0002 (máximo 512 tokens/chunk × 5 chunks),
  podendo exceder a janela de contexto do GPT-4o configurado no Azure OpenAI.
  Como evitar: `.slice(0, 5)` após ordenar por score decrescente.
  ❌ DON'T
  ```typescript
  // Sem slice — pode enviar 20+ chunks ao modelo.
  const topChunks = chunks.filter((c) => c.score >= 0.75);
  ```

- Não citar a fonte do chunk na resposta.
  Problema neste projeto: viola guardrail obrigatório do AGENTS.md ("Sempre citar a fonte do chunk
  na resposta") e impede o usuário de verificar se a resposta vem de PROC-042v1 ou v2.
  Como evitar: incluir `source: topChunks[0].id` no `jsonBody` da resposta.
  ❌ DON'T
  ```typescript
  return { status: 200, jsonBody: { answer: answer.text } };
  // Resposta sem fonte — violação de guardrail.
  ```

## Checklist Definition of Done

- [ ] `validator.ts` usa `safeParse` e lança `ValidationError` com `ZodIssue[]`.
- [ ] Toda string de entrada tem `.trim().min(1)` para rejeitar strings de espaços (lição do bug T-001).
- [ ] Handler filtra chunks com `score >= 0.75` (ADR-0002).
- [ ] Handler limita a 5 chunks máximo após ordenação por score decrescente (ADR-0002).
- [ ] Resposta inclui `source: topChunks[0].id` (guardrail AGENTS.md + ADR-0003).
- [ ] `ValidationError → 400`, `SearchError → 503`, `CompletionError → 503`, desconhecido → relança.
- [ ] `app.http()` registrado com `methods`, `authLevel` e `route` explícitos.
- [ ] Testes cobrem: query vazia, query com espaços, query válida, objeto vazio.
- [ ] `npm test && npx tsc --noEmit` passam sem erros.
```

---

## Success Criteria

### Automated Verification
- [x] `npx tsc --noEmit` — sem erros (os arquivos são `.md`, não afetam build TypeScript)
- [x] Arquivos não-vazios: tamanho > 5.000 bytes cada (8.081 e 8.414 bytes)

### Manual Verification
- [x] `azure-functions-endpoint.md` contém ≥ 4 regras com DO/DON'T em código NovaTech
- [x] `create-rag-endpoint.md` contém templates completos para os 3 artefatos (validator, handler, test)
- [x] Nenhum uso de `foo`, `bar` ou `myFunction` — todo código usa domínio NovaTech (query, chunk, PROC-042, ValidationError, etc.)
- [x] Anti-padrões LLM específicos ao contexto (score 0.75, slice(0,5), app.http())
- [x] Notas documentam conflitos reais com o repo (tipos caseiros no handler.ts stub, `@azure/functions` ausente no package.json)
- [x] Avaliador abre qualquer arquivo e encontra conteúdo acionável — não stubs

## Performance Considerations

Nenhuma: ambos os arquivos são Markdown estático sem impacto em runtime.

## Migration Notes

Após implementar as skills:
1. Referenciá-las em `docs/skills-strategy.md` está OK (já estão listadas na tabela).
2. Ao implementar T-005 (handler completo), usar `azure-functions-endpoint.md` como prompt de contexto.
3. Ao criar o próximo endpoint (ex.: `/api/feedback`), usar `create-rag-endpoint.md` como template.
