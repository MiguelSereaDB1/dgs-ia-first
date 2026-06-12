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
