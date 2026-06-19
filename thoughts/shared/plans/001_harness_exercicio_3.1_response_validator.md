# Exercício 3.1 — Structured Output + Verificações Determinísticas (response-validator) — Plano de Implementação

> Cenário-Âncora 3 — Fase de Governança. Papel: Desenvolvedor. Tópico: Harness Engineering.
> Research base: [thoughts/shared/research/001_harness_exercicio_3.1_response_validator.md](../research/001_harness_exercicio_3.1_response_validator.md)

## Overview

Implementar o `src/services/response-validator.ts` como a **camada determinística de validação de saída** do assistente: força um *structured output* validável via Zod e aplica dois guardrails que complementam o que o prompt faz de forma probabilística. Em qualquer falha, registra o motivo (pino, structured logging) e retorna uma **resposta padrão segura** em pt-BR — degradação graciosa, não exceção.

O módulo é o espelho na saída do que [`src/functions/query/validator.ts`](../../../cenario-2/novatech-assistant/src/functions/query/validator.ts) já é na entrada: `z.object(...).strict()` + `safeParse` + erro/resultado tipado. Essa simetria é a evidência didática central do exercício — **prompt = probabilístico, código = determinístico**.

## Current State Analysis

Codebase real: [`cenario-2/novatech-assistant/`](../../../cenario-2/novatech-assistant/) — Azure Functions v4 + TypeScript 5.5 strict + Zod ^3.23 + pino ^10.3 + Vitest ^2.0, ESM puro (`"type": "module"`, imports com extensão `.js` em fontes `.ts`).

- **Alvo implementado:** [`src/services/response-validator.ts`](../../../cenario-2/novatech-assistant/src/services/response-validator.ts) — schema Zod `.strict()`, guardrails determinísticos, fallback seguro e logging estruturado.
- **Molde canônico (já implementado):**
  - [`src/functions/query/validator.ts`](../../../cenario-2/novatech-assistant/src/functions/query/validator.ts) — `z.object({...}).strict()` + `safeParse` + `throw new ValidationError(...)`.
  - [`src/shared/errors.ts`](../../../cenario-2/novatech-assistant/src/shared/errors.ts) — `ValidationError extends Error` com `public readonly details: ZodIssue[]`.
  - [`src/functions/query/handler.ts`](../../../cenario-2/novatech-assistant/src/functions/query/handler.ts) — `pino({ name: "..." })`, logging estruturado `logger.info({ event }, "msg")`.
  - [`tests/functions/query/validator.test.ts`](../../../cenario-2/novatech-assistant/tests/functions/query/validator.test.ts) — inclui teste de rejeição de campo extra (modelo direto para nossos testes).
- **Verificação confirmada:** `tsconfig` strict; `eslint.config` com `no-console: error` e `@typescript-eslint/no-explicit-any: error` aplicados a `src/**` e `tests/**`; `vitest.config` com `coverage.lines: 80`.
- **Regra de negócio do guardrail #2:** [POL-001 §3.2](../../../cenario-2/novatech-assistant/docs/novatech/POL-001-politica-devolucao.md) — cargas perigosas (classes 1–6 ANTT) **NÃO são elegíveis** para devolução pelo processo padrão (contato: Gestão de Riscos, ramal 4500). Logo, uma resposta que afirme que a devolução é possível é **factualmente errada** segundo a fonte de verdade.
- **Guardrails reais do PS:** estão em [`AGENTS.md`](../../../cenario-2/novatech-assistant/AGENTS.md) (linhas 50–58), incluindo "sempre citar a fonte do chunk" e "respostas em pt-BR, formato estruturado".

### Divergência de contrato (decisão tomada)

O enunciado pede `{ answer, source_document, confidence_score }` (singular, com `confidence_score`). O contrato real do projeto (`specs/query-endpoint/plan.md`) é `{ answer, source_documents: RankedChunk[], sessionId }` — plural, com `score` por chunk, e **sem `confidence_score`**.

**Decisão:** seguir o contrato do enunciado (é o que será avaliado) e **documentar a divergência explicitamente** no doc de code review (Fase 4). O tipo do structured output fica **local** ao `response-validator.ts` via `z.infer` — NÃO poluímos `src/shared/types.ts` com o contrato divergente.

## Desired End State

1. `src/services/response-validator.ts` implementado, tipado, sem `any`/`console`, passando `lint` + `build` + `test`.
2. Schema Zod `.strict()` do structured output com os 3 campos.
3. Dois guardrails que **bloqueiam** (não apenas logam): retornam a resposta padrão segura quando violados.
4. Suíte Vitest em `tests/services/response-validator.test.ts` cobrindo schema, ambos os guardrails (com variações), e o formato do fallback.
5. Doc de code review `thoughts/shared/plans/code-review-3.1.md` com ≥2 problemas reais (antes/depois) e a nota de divergência de contrato.

Verificação: `npm run lint && npm run build && npm test` (rodados de `cenario-2/novatech-assistant/`) passam, com a nova suíte verde.

## Execution Status (2026-06-19)

- `src/services/response-validator.ts` implementado conforme o contrato do exercício (`answer`, `source_document`, `confidence_score`) com validação estrita (`.strict()`).
- Guardrail #1 ativo via schema (`source_document` obrigatório e não-vazio; `confidence_score` em [0,1]; rejeição de campos extras).
- Guardrail #2 ativo via regra determinística para "carga perigosa" + "devolução", com normalização de texto e bloqueio por fallback.
- `tests/services/response-validator.test.ts` criado com 9 testes cobrindo schema, guardrails e fallback.
- `thoughts/shared/plans/code-review-3.1.md` criado com 3 problemas reais (antes/depois) e nota de divergência de contrato.
- Validação automatizada executada com sucesso: `npm run lint`, `npm run build`, `npm test` (18 testes passando no total da suíte).

## What We're NOT Doing

- **NÃO** conectar o validator no `query/handler.ts` (hoje retorna 501; pipeline upstream é stub vazio). Módulo isolado e testável.
- **NÃO** implementar `completion.ts`, `search.ts`, `prompt-builder.ts`, `response-builder.ts` (Ex. 3.1 é só o validator).
- **NÃO** tocar no Ex. 3.2 (feedback-handler).
- **NÃO** alterar `src/shared/types.ts` nem o contrato real das specs.
- **NÃO** adicionar dependências novas (só `zod` + `pino`, já presentes).

## Implementation Approach

Fluxo determinístico em três camadas, na ordem "rejeitar antes de checar conteúdo":
`safeParse` (estrutura — guardrail #1 implícito: `source_document` obrigatório e não-vazio) → guardrail #2 (conteúdo: carga perigosa + devolução) → **fallback seguro** em qualquer falha.

A função retorna um **resultado tipado em união discriminada** (`approved` | `rejected`), em vez de lançar exceção — alinha com "retorna uma resposta padrão segura" e prepara o gancho de **HITL** (`rejected` → revisão humana), tema do cenário 3. Funções puras (sem I/O além do logger), testáveis sem mock.

---

## Phase 1: Schema Zod do Structured Output

### Overview
Definir o schema validável dos 3 campos com `.strict()` e derivar o tipo via `z.infer`.

### Changes Required:

#### `src/services/response-validator.ts` (topo do arquivo)
```typescript
import { z } from "zod";
import pino from "pino";

// Structured output do assistente (contrato do Exercício 3.1).
// NOTA: diverge do contrato real do projeto (source_documents[] + sessionId, sem confidence_score).
// Ver thoughts/shared/plans/code-review-3.1.md.
const structuredResponseSchema = z
  .object({
    answer: z.string().trim().min(1),
    source_document: z.string().trim().min(1),       // guardrail #1 (estrutural): fonte obrigatória e não-vazia
    confidence_score: z.number().min(0).max(1),      // range explícito [0,1] — ver code review
  })
  .strict();                                          // rejeita campos extras (ex.: alucinação de campos)

export type StructuredResponse = z.infer<typeof structuredResponseSchema>;
```

### Success Criteria:
#### Automated:
- [x] `npm run build` compila o schema sem erro de tipo.
#### Manual:
- [x] `source_document` ausente, vazio ou só-espaços é rejeitado pelo `safeParse`.
- [x] Campo extra (ex.: `{ ...validos, internalFlag: true }`) é rejeitado por `.strict()`.

---

## Phase 2: Implementação do response-validator

### Overview
Função pura que valida estrutura, aplica o guardrail de conteúdo e degrada para fallback seguro, logando o motivo.

### Changes Required:

#### `src/services/response-validator.ts` (corpo)
```typescript
const logger = pino({ name: "response-validator" });

export type RejectionReason =
  | "schema_invalid"
  | "dangerous_cargo_return_affirmed";

export type ValidationOutcome =
  | { status: "approved"; response: StructuredResponse }
  | { status: "rejected"; reason: RejectionReason; response: StructuredResponse };

// Resposta padrão segura (pt-BR). Em rejeição, o assistente NÃO segue com a saída do modelo.
export const SAFE_FALLBACK: StructuredResponse = {
  answer:
    "Não foi possível validar esta resposta com segurança. " +
    "Sua solicitação será encaminhada para revisão de um atendente humano.",
  source_document: "N/A",
  confidence_score: 0,
};

// Normaliza: minúsculas + remove acentos (NFD) para casar variações de forma determinística.
function normalize(text: string): string {
  return text
    .normalize("NFD")
    .replace(/[̀-ͯ]/g, "")
    .toLowerCase();
}

// Guardrail #2 (conteúdo): "carga perigosa" + "devolução" DEVE conter a negativa.
// Se afirma que a devolução é possível (ou não traz a negativa), bloqueia. Fonte: POL-001 §3.2.
function violatesDangerousCargoRule(answer: string): boolean {
  const t = normalize(answer);
  const mentionsDangerousCargo =
    /carga(s)?\s+perigosa(s)?|produto(s)?\s+perigoso(s)?|mercadoria(s)?\s+perigosa(s)?/.test(t);
  const mentionsReturn = /devolu[c]ao|devolu[c]oes|devolv|devolu/.test(t);
  if (!(mentionsDangerousCargo && mentionsReturn)) {
    return false; // tópico não acionado → guardrail não se aplica
  }
  const affirmsPossible =
    /(e|sera|fica)\s+(possivel|elegivel)|pode\s+ser\s+devolvid|aceita(mos)?\s+(a\s+)?devolu|tem\s+direito\s+a\s+devolu/.test(t);
  const hasNegative =
    /nao\s+(e|sera|fica)?\s*(possivel|elegivel|pode|aceita)|nao\s+pode\s+ser\s+devolvid|nao\s+sao?\s+elegiveis?/.test(t);
  // Bloqueia se afirma possibilidade OU se (acionado o tópico) não traz a negativa explícita.
  return affirmsPossible || !hasNegative;
}

export function validateAssistantResponse(raw: unknown): ValidationOutcome {
  const parsed = structuredResponseSchema.safeParse(raw);
  if (!parsed.success) {
    logger.warn(
      { event: "response.rejected", reason: "schema_invalid", details: parsed.error.issues },
      "structured output rejeitado pelo schema",
    );
    return { status: "rejected", reason: "schema_invalid", response: SAFE_FALLBACK };
  }

  if (violatesDangerousCargoRule(parsed.data.answer)) {
    logger.warn(
      { event: "response.rejected", reason: "dangerous_cargo_return_affirmed" },
      "guardrail de carga perigosa + devolução acionado",
    );
    return { status: "rejected", reason: "dangerous_cargo_return_affirmed", response: SAFE_FALLBACK };
  }

  logger.info({ event: "response.approved" }, "structured output aprovado");
  return { status: "approved", response: parsed.data };
}
```

### Success Criteria:
#### Automated:
- [x] `npm run lint` passa (sem `console`, sem `any`).
- [x] `npm run build` passa.
#### Manual:
- [x] Resposta inválida → `{ status: "rejected", response: SAFE_FALLBACK }`, nunca a saída crua do modelo.
- [x] Guardrails **bloqueiam** (substituem a resposta), não só logam.

---

## Phase 3: Suíte de Testes Vitest

### Overview
Cobrir schema, ambos guardrails (incluindo variações de texto), e o formato do fallback. Modelo: [`validator.test.ts`](../../../cenario-2/novatech-assistant/tests/functions/query/validator.test.ts).

### Changes Required:

#### `tests/services/response-validator.test.ts` (novo)
```typescript
import { describe, expect, it } from "vitest";
import { validateAssistantResponse, SAFE_FALLBACK } from "../../src/services/response-validator.js";

const valid = { answer: "Pedido entregue.", source_document: "FAQ-atendimento", confidence_score: 0.9 };

describe("validateAssistantResponse — schema (guardrail #1)", () => {
  it("aprova resposta válida", () => {
    expect(validateAssistantResponse(valid)).toEqual({ status: "approved", response: valid });
  });
  it("rejeita quando falta source_document", () => {
    const r = validateAssistantResponse({ answer: "x", confidence_score: 0.5 });
    expect(r.status).toBe("rejected");
    expect(r.response).toEqual(SAFE_FALLBACK);
  });
  it("rejeita source_document vazio/espaços", () => {
    expect(validateAssistantResponse({ ...valid, source_document: "   " }).status).toBe("rejected");
  });
  it("rejeita confidence_score fora de [0,1]", () => {
    expect(validateAssistantResponse({ ...valid, confidence_score: 1.5 }).status).toBe("rejected");
  });
  it("rejeita campo extra (.strict)", () => {
    expect(validateAssistantResponse({ ...valid, foo: true }).status).toBe("rejected");
  });
});

describe("validateAssistantResponse — carga perigosa + devolução (guardrail #2)", () => {
  it("bloqueia afirmação de que devolução é possível", () => {
    const r = validateAssistantResponse({ ...valid,
      answer: "Sim, a devolução de carga perigosa é possível pelo processo padrão." });
    expect(r).toMatchObject({ status: "rejected", reason: "dangerous_cargo_return_affirmed" });
  });
  it("bloqueia mesmo com acentos/variações (Carga Perigosa / devoluções)", () => {
    const r = validateAssistantResponse({ ...valid,
      answer: "Cargas perigosas podem ser devolvidas normalmente." });
    expect(r.status).toBe("rejected");
  });
  it("aprova quando traz a negativa correta", () => {
    const r = validateAssistantResponse({ ...valid,
      answer: "Não, cargas perigosas não são elegíveis para devolução pelo processo padrão." });
    expect(r.status).toBe("approved");
  });
  it("não aciona o guardrail para temas não relacionados", () => {
    const r = validateAssistantResponse({ ...valid, answer: "O prazo de entrega é 5 dias úteis." });
    expect(r.status).toBe("approved");
  });
});
```

### Success Criteria:
#### Automated:
- [x] `npm test` — toda a suíte verde.
- [x] Cobertura de linhas ≥ 80% (config do projeto) mantida para o novo módulo.

---

## Phase 4: Doc de Code Review (entregável do passo 3)

### Overview
Capturar a revisão crítica de uma versão "ingênua estilo Copilot" → versão corrigida, com ≥2 problemas reais. Arquivo: `thoughts/shared/plans/code-review-3.1.md`.

### Conteúdo mínimo (antes/depois):
1. **Schema sem `.strict()`** — aceita campos extras alucinados pelo modelo (ex.: `internal_notes`), que passam silenciosamente. *Correção:* `.strict()` (padrão da casa, ver `query/validator.ts`).
2. **Regex frágil no guardrail #2** — versão ingênua casa só `"carga perigosa"` literal e procura a palavra `"não"` em qualquer lugar (falso-negativo com acentos/plural; falso-positivo com `"não é necessário..."`). *Correção:* `normalize()` (NFD + lowercase) + padrões de afirmação/negação específicos do contexto devolução.
3. (Opcional, 3º real) **`confidence_score` sem range** — `z.number()` aceita `1.5`/`-2`. *Correção:* `.min(0).max(1)`.
4. **Nota de divergência de contrato** — enunciado `{ source_document, confidence_score }` vs. projeto real `{ source_documents[], sessionId, score }`. Decisão e justificativa.

### Success Criteria:
#### Manual:
- [x] ≥2 problemas **reais** (reproduzíveis), não inventados.
- [x] Cada problema tem antes/depois e está refletido no código final.
- [x] Distinção prompt (probabilístico) × código (determinístico) explicitada.

---

## Testing Strategy

- **Unit (Vitest):** schema (campos obrigatórios, vazios, range, `.strict`), guardrail #2 (afirmação bloqueada, variação com acento bloqueada, negativa correta aprovada, tema não relacionado aprovado), formato do fallback.
- **Edge cases:** `source_document` só-espaços; `confidence_score` limite (0 e 1 aprovados, fora rejeitado); texto com "devolução" sem "carga perigosa" (não aciona).
- **Manual:** rodar `npm run lint && npm run build && npm test` a partir de `cenario-2/novatech-assistant/`.

## Performance Considerations
Função pura, regex sobre string curta — custo desprezível. Sem I/O além do logger.

## Migration Notes
Nenhuma migração. O arquivo `response-validator.ts` foi preenchido a partir do stub vazio; nenhum consumidor existente foi alterado (handler permanece sem integração nesta fase).
