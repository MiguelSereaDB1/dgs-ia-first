# Exercício 3.2 — Revisão Crítica de Código Gerado por IA (feedback-handler) — Plano de Implementação

> Cenário-Âncora 3 — Fase de Governança. Papel: Desenvolvedor. Tópico: Revisão Crítica de Outputs de IA.
> Research base: [thoughts/shared/research/002_harness_exercicio_3.2_feedback_review.md](../research/002_harness_exercicio_3.2_feedback_review.md)

## Overview

Revisar criticamente o módulo de feedback "gerado pelo Copilot" (fornecido inline no enunciado) e **reescrevê-lo** de forma a obedecer ao [`AGENTS.md`](../../../cenario-2/novatech-assistant/AGENTS.md). O exercício tem dois lados:

1. **Revisão crítica** — produzir três artefatos textuais: a revisão humana (feita ANTES do Claude), a revisão do Claude, e a comparação honesta entre as duas. As 4 violações mínimas do critério são todas reais e ancoradas no AGENTS.md; a profundidade vem dos achados adicionais que uma segunda passada acrescenta.
2. **Reescrita** — preencher os stubs vazios `src/functions/feedback/handler.ts` e `src/functions/feedback/validator.ts` seguindo o padrão canônico do projeto (espelho de `query/handler.ts` + `query/validator.ts`), com suíte de testes.

A reescrita encaixa na **simetria do harness** já estabelecida: `query/validator.ts` valida a *entrada do usuário*; `response-validator.ts` (Ex. 3.1) valida a *saída do modelo*; `feedback/validator.ts` valida a *entrada do feedback*. Os três têm a mesma forma: `z.object(...).strict()` + `safeParse` + erro tipado / fallback.

## Current State Analysis

Codebase real: [`cenario-2/novatech-assistant/`](../../../cenario-2/novatech-assistant/) — Azure Functions v4 + TypeScript 5.5 strict + Zod ^3.23 + pino ^10.3 + Vitest ^2.0, ESM puro (`"type": "module"`, imports com extensão `.js` em fontes `.ts`).

- **Alvos da reescrita (VAZIOS, 0 bytes):**
  - [`src/functions/feedback/handler.ts`](../../../cenario-2/novatech-assistant/src/functions/feedback/handler.ts) — handler a preencher do zero.
  - [`src/functions/feedback/validator.ts`](../../../cenario-2/novatech-assistant/src/functions/feedback/validator.ts) — onde mora o schema Zod do feedback.
  - O código "gerado pelo Copilot" a revisar **não está no repo** — vem inline no enunciado.
- **Molde canônico (já implementado):**
  - [`src/functions/query/validator.ts`](../../../cenario-2/novatech-assistant/src/functions/query/validator.ts) — `z.object({...}).strict()` + `safeParse` + `throw new ValidationError(...)`.
  - [`src/functions/query/handler.ts`](../../../cenario-2/novatech-assistant/src/functions/query/handler.ts) — tipos HTTP **locais** (NÃO importa `@azure/functions`), `pino({ name: "..." })` inline, try/catch mapeando `ValidationError → 400`.
  - [`src/shared/errors.ts`](../../../cenario-2/novatech-assistant/src/shared/errors.ts) — `ValidationError extends Error` com `public readonly details: ZodIssue[]`.
  - [`tests/functions/query/handler.test.ts`](../../../cenario-2/novatech-assistant/tests/functions/query/handler.test.ts) — molde de teste de handler (stub `{ json: async () => ... }`, asserção de `status`).
  - [`src/services/response-validator.ts`](../../../cenario-2/novatech-assistant/src/services/response-validator.ts) — precedente recente do Ex. 3.1 (mesmo padrão, mesma casa de testes).
- **Regras inegociáveis** ([AGENTS.md:40-48](../../../cenario-2/novatech-assistant/AGENTS.md#L40-L48)): `no-any`, `no-console`, `typed-errors`, `esm-only`, `pure-functions`, `safe-parse`. "Bloqueiam merge."
- **Dependências reais** ([package.json](../../../cenario-2/novatech-assistant/package.json)): só `pino` (dep) + `zod` (devDep). **`@azure/functions` e `@azure/cosmos` NÃO existem** — os imports do código Copilot sequer resolvem hoje.

### As 4 violações exigidas — todas ancoradas (não inventadas)

| # | Problema no código Copilot | Regra violada | Âncora |
|---|---|---|---|
| 1 | `await request.json() as any` | `no-any` | AGENTS.md:41 (+ pula validação → bug) |
| 2 | `console.log('Feedback recebido:', ...)` | `no-console` | AGENTS.md:42, :21 |
| 3 | `require('@azure/cosmos')` dinâmico | `esm-only` | AGENTS.md:44 (+ pacote ausente) |
| 4 | `attendantEmail` dentro do objeto logado | "Nunca logar dados pessoais" | enunciado + PII |

### Achados adicionais (elevam a revisão acima da checklist)

Verificáveis e reais — material para a comparação "humano vs Claude" mostrar profundidade:
1. **Sem `safeParse` da entrada** (`safe-parse`, AGENTS.md:46) — causa-raiz do `as any`; `queryId`/`rating`/`comment` entram sem checagem.
2. **Sem erro tipado** (`typed-errors`, AGENTS.md:43) — entrada inválida deveria virar `ValidationError → 400`.
3. **Sem `try/catch` no I/O do Cosmos** — `container.items.create` pode lançar (rede, throttling 429) e derrubar a request com 500 não estruturado.
4. **`CosmosClient` instanciado por requisição** — deveria ser singleton/lazy; quebra a convenção "interface + stub" e impede teste sem mock (`pure-functions`).
5. **Resposta fraca** `body: 'OK'` (string) em vez de `jsonBody` estruturado; `request.json()` sem try/catch para JSON malformado.
6. **`@azure/functions`/`@azure/cosmos` ausentes do package.json** — o código nem compila.

## Desired End State

1. Documento de revisão `thoughts/shared/plans/code-review-3.2.md` com três seções: **revisão humana**, **revisão do Claude**, **comparação honesta** — cobrindo no mínimo as 4 violações exigidas, cada uma classificada (violação do AGENTS.md / segurança / bug potencial).
2. `src/functions/feedback/validator.ts` — `feedbackInputSchema` (`queryId`, `rating`, `comment`, `attendantEmail`) `.strict()` + `safeParse` + `ValidationError`.
3. `src/functions/feedback/handler.ts` — tipos HTTP locais, `pino` inline **sem PII em log**, `FeedbackRepository` (interface + stub) para persistência, try/catch → `ValidationError → 400`, sucesso → `201` com `jsonBody` estruturado.
4. Suíte `tests/functions/feedback/` cobrindo: payload válido → 201; campo faltante/extra/`rating` inválido → 400; **asserção de que o log NÃO contém o e-mail**.
5. `npm run lint && npm run build && npm test` (rodados de `cenario-2/novatech-assistant/`) passam, com a nova suíte verde.

## Decisões de design (resolvidas)

- **Persistência: interface + stub.** Definir `FeedbackRepository` injetável no handler, com stub in-memory. Sem dependência nova, handler testável sem mock de I/O — alinha com a convenção `SearchService`/`CompletionService` (AGENTS.md:23-24). Integração real com Cosmos fica fora de escopo, como no Ex. 3.1.
- **`rating`: inteiro limitado 1–5** (`z.number().int().min(1).max(5)`). Rejeita lixo (`"great"`, `99`) no schema — é o tipo de aperto que distingue a reescrita de só remover o `as any`.
- **Logger: `pino` inline** (`pino({ name: "feedback-handler" })`) — segue o precedente do query handler; `src/shared/logger.ts` permanece vazio (centralizar é follow-up, anotado).
- **Sucesso: `201` + `jsonBody` estruturado** (`{ status: "ok", id }`) — criação de recurso, alinhado ao padrão do query handler.
- **PII: omitir `attendantEmail` do structured log** — persistido apenas no store (acesso controlado). Logar só um identificador não-PII (`queryId`).

## What We're NOT Doing

- **NÃO** adicionar `@azure/functions` nem `@azure/cosmos` ao package.json (convenção: tipos HTTP locais + interface/stub).
- **NÃO** integrar o handler com Cosmos real, nem implementar Bicep/infra.
- **NÃO** criar/registrar `app.http(...)` (o projeto não acopla handlers ao SDK).
- **NÃO** preencher `src/shared/logger.ts` (pino inline, como o query handler).
- **NÃO** tocar no Ex. 3.1 (`response-validator.ts`) nem nas specs SDD.
- **NÃO** escrever a spec SDD `specs/feedback-api/` (fora do escopo desta tarefa).

## Implementation Approach

Primeiro a **revisão** (Phase 1) — é o entregável pedagógico e deve preceder a reescrita, espelhando o fluxo do exercício (revisão humana ANTES do Claude). Depois a **reescrita** em camadas espelhando o par `query/`: validator (entrada) → handler (orquestração + I/O abstraído) → testes. Funções de validação puras; I/O isolado atrás de `FeedbackRepository` para o handler permanecer testável com stub inline.

---

## Phase 1: Documento de Revisão (entregável central)

### Overview
Capturar a revisão humana, a revisão do Claude e a comparação honesta. Arquivo: `thoughts/shared/plans/code-review-3.2.md`.

### Conteúdo mínimo:

**Seção A — Revisão humana (ANTES do Claude).** O que um dev pega de cara, cada item classificado:
- `as any` → violação AGENTS.md (`no-any`) + bug (pula validação).
- `console.log(...)` → violação AGENTS.md (`no-console`).
- `require('@azure/cosmos')` → violação AGENTS.md (`esm-only`).
- `attendantEmail` logado → segurança/privacidade (PII) + violação AGENTS.md.

**Seção B — Revisão do Claude (segunda passada).** Acrescenta os achados estruturais: sem `safeParse` (causa-raiz do `as any`), sem erro tipado, sem try/catch no I/O do Cosmos, `CosmosClient` por requisição, resposta `'OK'` não estruturada, deps ausentes do package.json.

**Seção C — Comparação honesta.** Tabela do que cada revisão pegou; registrar honestamente o que o humano *não* pegou de primeira (ex.: Cosmos por-request, deps ausentes) — o ponto pedagógico é a fronteira humano × IA, não fingir lista humana completa.

### Success Criteria:
#### Manual:
- [x] ≥ 4 violações mínimas presentes e classificadas.
- [x] Achados adicionais reais (reproduzíveis), não inventados.
- [x] Comparação honesta (registra o que o humano não pegou de primeira).

---

## Phase 2: `feedback/validator.ts` (schema de entrada)

### Overview
Espelho de [`query/validator.ts`](../../../cenario-2/novatech-assistant/src/functions/query/validator.ts): schema `.strict()` + `safeParse` + `ValidationError`.

### Changes Required:

#### `src/functions/feedback/validator.ts` (novo)
```typescript
import { z } from "zod";

import { ValidationError } from "../../shared/errors.js";

const feedbackInputSchema = z
  .object({
    queryId: z.string().uuid(),
    rating: z.number().int().min(1).max(5),          // domínio explícito: rejeita lixo no schema
    comment: z.string().trim().max(2000).optional(),
    attendantEmail: z.string().email(),              // validado, mas NUNCA logado (ver handler)
  })
  .strict();                                          // rejeita campos extras

export type FeedbackInput = z.infer<typeof feedbackInputSchema>;

export function validateFeedbackInput(raw: unknown): FeedbackInput {
  const parseResult = feedbackInputSchema.safeParse(raw);

  if (!parseResult.success) {
    throw new ValidationError("Invalid feedback input.", parseResult.error.issues);
  }

  return parseResult.data;
}
```

### Success Criteria:
#### Automated:
- [x] `npm run build` compila sem erro de tipo.
#### Manual:
- [x] Campo faltante, `rating` fora de 1–5, e-mail inválido, ou campo extra → rejeitado pelo `safeParse`.

---

## Phase 3: `feedback/handler.ts` (orquestração)

### Overview
Espelho de [`query/handler.ts`](../../../cenario-2/novatech-assistant/src/functions/query/handler.ts): tipos HTTP locais, pino inline sem PII, try/catch → erro tipado → status, persistência via interface injetável.

### Changes Required:

#### `src/functions/feedback/handler.ts` (novo)
```typescript
import pino from "pino";

import { ValidationError } from "../../shared/errors.js";
import { validateFeedbackInput, type FeedbackInput } from "./validator.js";

// Tipos HTTP LOCAIS — o projeto NÃO acopla handlers a @azure/functions (ver query/handler.ts).
type FeedbackHttpRequest = {
  json(): Promise<unknown>;
};

type FeedbackHttpResponse = {
  status: number;
  jsonBody: {
    status?: string;
    id?: string;
    error?: string;
    details?: unknown;
  };
};

// Persistência abstraída (convenção "interface + stub" do projeto — sem instanciar SDK no handler).
export interface FeedbackRepository {
  save(feedback: FeedbackInput & { timestamp: string }): Promise<{ id: string }>;
}

const logger = pino({ name: "feedback-handler" });

export async function feedbackHandler(
  request: FeedbackHttpRequest,
  repository: FeedbackRepository,
  now: () => string,            // injetado p/ testabilidade (Date.now é impuro)
): Promise<FeedbackHttpResponse> {
  // NOTA: queryId é seguro logar; attendantEmail (PII) é deliberadamente omitido do log.
  logger.info({ event: "feedback.request.received" }, "feedback request received");

  let input: FeedbackInput;
  try {
    let rawBody: unknown;
    try {
      rawBody = await request.json();
    } catch {
      throw new ValidationError("Corpo da requisição não é JSON válido", []);
    }
    input = validateFeedbackInput(rawBody);
  } catch (error: unknown) {
    if (error instanceof ValidationError) {
      logger.info(
        { event: "feedback.request.validation_failed", details: error.details },
        "feedback request validation failed",
      );
      return { status: 400, jsonBody: { error: error.message, details: error.details } };
    }
    throw error;
  }

  try {
    const { id } = await repository.save({ ...input, timestamp: now() });
    // structured log SEM PII: queryId/id ok, attendantEmail NUNCA.
    logger.info({ event: "feedback.persisted", queryId: input.queryId, id }, "feedback persisted");
    return { status: 201, jsonBody: { status: "ok", id } };
  } catch (error: unknown) {
    logger.error({ event: "feedback.persist_failed" }, "failed to persist feedback");
    return { status: 500, jsonBody: { error: "Não foi possível registrar o feedback." } };
  }
}
```

#### Stub in-memory (em teste ou `feedback/repository.ts`, opcional)
A reescrita pode incluir um stub mínimo de `FeedbackRepository` para uso real e testes — a integração Cosmos real fica fora de escopo (como o stub de Search/Completion).

### Success Criteria:
#### Automated:
- [ ] `npm run lint` passa (sem `console`, sem `any`, sem `require`).
- [x] `npm run build` passa.
#### Manual:
- [x] Nenhum import de `@azure/functions`/`@azure/cosmos`.
- [x] `attendantEmail` não aparece em nenhuma chamada de log.

---

## Phase 4: Suíte de Testes `tests/functions/feedback/`

### Overview
Espelho de [`tests/functions/query/handler.test.ts`](../../../cenario-2/novatech-assistant/tests/functions/query/handler.test.ts). Stub de request inline + stub de `FeedbackRepository`. Inclui a asserção-chave de PII.

### Changes Required:

#### `tests/functions/feedback/handler.test.ts` (novo)
```typescript
import { describe, it, expect } from "vitest";

import { feedbackHandler, type FeedbackRepository } from "../../../src/functions/feedback/handler.js";

const validBody = {
  queryId: "11111111-1111-1111-1111-111111111111",
  rating: 5,
  comment: "Resposta excelente.",
  attendantEmail: "atendente@novatech.com.br",
};

const okRepo: FeedbackRepository = { save: async () => ({ id: "fb-1" }) };
const now = () => "2026-06-19T00:00:00.000Z";

describe("feedbackHandler", () => {
  it("retorna 400 quando o corpo não é JSON válido", async () => {
    const req = { json: async () => { throw new SyntaxError("bad json"); } };
    expect((await feedbackHandler(req, okRepo, now)).status).toBe(400);
  });

  it("retorna 400 quando rating está fora de 1–5", async () => {
    const req = { json: async () => ({ ...validBody, rating: 99 }) };
    expect((await feedbackHandler(req, okRepo, now)).status).toBe(400);
  });

  it("retorna 400 para campo extra (.strict)", async () => {
    const req = { json: async () => ({ ...validBody, foo: true }) };
    expect((await feedbackHandler(req, okRepo, now)).status).toBe(400);
  });

  it("retorna 201 e id para payload válido", async () => {
    const req = { json: async () => validBody };
    const res = await feedbackHandler(req, okRepo, now);
    expect(res.status).toBe(201);
    expect(res.jsonBody).toMatchObject({ status: "ok", id: "fb-1" });
  });

  it("NUNCA inclui o e-mail do atendente nos logs (PII)", async () => {
    const lines: string[] = [];
    const repo: FeedbackRepository = {
      save: async (f) => { lines.push(JSON.stringify(f)); return { id: "fb-2" }; },
    };
    // captura stdout do pino durante a chamada
    const original = process.stdout.write.bind(process.stdout);
    const captured: string[] = [];
    process.stdout.write = ((chunk: string | Uint8Array) => {
      captured.push(chunk.toString()); return true;
    }) as typeof process.stdout.write;
    try {
      await feedbackHandler({ json: async () => validBody }, repo, now);
    } finally {
      process.stdout.write = original;
    }
    expect(captured.join("")).not.toContain(validBody.attendantEmail);
  });
});
```

> Nota: a captura de stdout do pino acima é uma abordagem; alternativa mais limpa é injetar o logger ou usar um destino pino em memória. A asserção decisiva é: **o e-mail não vaza para o log**. Validar a abordagem na implementação.

### Success Criteria:
#### Automated:
- [x] `npm test` — toda a suíte verde (incluindo a suíte do Ex. 3.1 que já existe).
#### Manual:
- [x] O teste de PII falha se alguém reintroduzir `attendantEmail` no log (guarda de regressão).

---

## Testing Strategy

### Unit Tests:
- **Validator:** payload válido aceito; `queryId` não-UUID, `rating` fora de 1–5/não-inteiro, e-mail inválido, campo extra → rejeitados.
- **Handler:** JSON malformado → 400; validação falha → 400; sucesso → 201 + `id`; falha de persistência → 500; **e-mail nunca no log**.

### Manual Testing Steps:
1. `cd cenario-2/novatech-assistant`
2. `npm run lint && npm run build && npm test` — tudo verde.
3. Inspecionar visualmente a saída de log de um caso de sucesso e confirmar ausência do e-mail.

## Performance Considerations
Handler com I/O abstraído (stub). Validação Zod sobre payload pequeno — custo desprezível. `FeedbackRepository` como interface evita conexão por requisição (o anti-padrão do código Copilot original).

## Migration Notes
Nenhuma migração. `handler.ts` e `validator.ts` são preenchidos a partir de stubs vazios; nenhum consumidor existente é alterado. `src/shared/logger.ts` permanece vazio (pino inline, como o query handler).
