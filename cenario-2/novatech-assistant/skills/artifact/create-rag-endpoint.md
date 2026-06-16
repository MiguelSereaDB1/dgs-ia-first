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
// Regra: encerrar com .strict() para rejeitar campos não declarados (lição do bug P2 da T-001).
const <Nome>InputSchema = z.object({
  query: z.string().trim().min(1).max(2000),
  sessionId: z.string().uuid().optional(),
}).strict();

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

- Usar `z.object({...})` sem `.strict()` no schema de validação.
  Problema neste projeto: sem `.strict()`, o Zod usa o modo permissivo padrão e payloads com campos
  não declarados (ex.: `{ query: "ok", internalFlag: true }`) passam silenciosamente na validação —
  exatamente o bug P2 da T-001. Campos extras podem mascarar erros de contrato ou injetar dados não esperados.
  Como evitar: sempre encerrar o schema com `.strict()` para gerar `ZodError` (`unrecognized_keys`) em campos extras.
  ❌ DON'T
  ```typescript
  const <Nome>InputSchema = z.object({
    query: z.string().trim().min(1).max(2000),
  }); // sem .strict() — campos extras passam silenciosamente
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
- [ ] Schema usa `.strict()` para rejeitar campos não declarados (lição do bug P2 da T-001).
- [ ] Handler filtra chunks com `score >= 0.75` (ADR-0002).
- [ ] Handler limita a 5 chunks máximo após ordenação por score decrescente (ADR-0002).
- [ ] Resposta inclui `source: topChunks[0].id` (guardrail AGENTS.md + ADR-0003).
- [ ] `ValidationError → 400`, `SearchError → 503`, `CompletionError → 503`, desconhecido → relança.
- [ ] `app.http()` registrado com `methods`, `authLevel` e `route` explícitos.
- [ ] Testes cobrem: query vazia, query com espaços, query válida, objeto vazio.
- [ ] `npm test && npx tsc --noEmit` passam sem erros.
