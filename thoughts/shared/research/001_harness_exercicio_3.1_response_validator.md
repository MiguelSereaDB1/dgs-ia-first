---
date: 2026-06-19T00:00:00Z
researcher: Claude
topic: "Grounding do Exercício 3.1 (structured output + guardrails determinísticos) no codebase real cenario-2/novatech-assistant"
tags: [research, codebase, harness, structured-outputs, guardrails, zod, response-validator, cenario-3]
status: complete
---

# Research: Grounding do Exercício 3.1 no codebase `novatech-assistant`

## Research Question

Pesquisar o codebase existente para fundamentar o **Exercício 3.1 — Structured output e verificações determinísticas (harness de código)** do Cenário 3: onde o endpoint de query do RAG retorna respostas hoje, como structured outputs / Zod são (ou não) usados, onde fica `/src/services/`, e quais guardrails os artefatos do cenário-2 (AGENTS.md, specs SDD, skills) já definem — para que o `response-validator.ts` possa ser construído de forma consistente.

## Summary

O codebase real fica em [cenario-2/novatech-assistant/](cenario-2/novatech-assistant/) — um projeto **Azure Functions v4 + TypeScript 5.5 strict + Zod + pino + Vitest**, com ESM (`"type": "module"`). Achados principais:

1. **`src/services/response-validator.ts` JÁ EXISTE, mas está VAZIO (0 bytes).** É um stub de scaffold. O Exercício 3.1 é, na prática, implementá-lo do zero — não há código a sobrescrever. O mesmo vale para quase todos os arquivos de `src/services/`, `src/shared/types.ts`, e `src/functions/feedback/` (todos 0 bytes).

2. **Só 3 arquivos de `src/` têm conteúdo real:** `functions/query/handler.ts` (56 linhas), `functions/query/validator.ts` (20 linhas) e `shared/errors.ts` (11 linhas). Eles são o **molde canônico** a seguir: Zod `safeParse` + `.strict()`, erro tipado `ValidationError` carregando `ZodIssue[]`, logging via `pino`, handler que mapeia erro → status HTTP.

3. **DISCREPÂNCIA CRÍTICA de contrato.** O enunciado do Exercício 3.1 pede o schema `{ answer, source_document, confidence_score }`. O contrato real do projeto (em `specs/query-endpoint/plan.md`) é **`{ answer: string; source_documents: RankedChunk[]; sessionId: string }`** — `source_documents` no **plural (array)**, com `score` por chunk, e **não existe nenhum campo `confidence_score` / `confidence`** em lugar nenhum do código ou das specs. Quem implementar precisa decidir conscientemente: seguir o enunciado do exercício (campos didáticos) ou o contrato real do projeto. Ver [Open Questions](#open-questions).

4. **Os guardrails do Product Specialist estão dentro do [AGENTS.md](cenario-2/novatech-assistant/AGENTS.md) (linhas 50–58)**, não num arquivo `guardrails.md` separado, e **não** no formato "DEVE / NÃO DEVE / QUANDO EM DÚVIDA" — esse formato aparece em `evidence/2.1-mcp-run.md` para contradições de chunk. Os dois guardrails do exercício (campo `source_document` obrigatório; "carga perigosa" + "devolução" → negativa) são uma **versão simplificada/subconjunto** das regras reais. A regra de negócio que o guardrail #2 protege está em [POL-001 §3.2](cenario-2/novatech-assistant/docs/novatech/POL-001-politica-devolucao.md): cargas perigosas classes 1–6 da ANTT **NÃO são elegíveis** para devolução pelo processo padrão.

## Detailed Findings

### Estrutura e stack do projeto

- Raiz do código: [cenario-2/novatech-assistant/](cenario-2/novatech-assistant/) (NÃO existe um `/src/` na raiz do repositório — o caminho `/src/services/response-validator.ts` do enunciado resolve para `cenario-2/novatech-assistant/src/services/response-validator.ts`).
- [package.json](cenario-2/novatech-assistant/package.json): `"type": "module"`, deps `zod ^3.23`, `pino ^10.3.1`; dev `vitest ^2.0`, `typescript ^5.5`, `typescript-eslint`. Scripts: `test` (vitest run), `lint` (eslint), `build` (tsc -p .).
- ESM puro: imports usam extensão `.js` mesmo em fonte `.ts` (ex.: `import { ValidationError } from "../../shared/errors.js"`).

### Estado dos arquivos de `src/` (scaffold em grande parte vazio)

Apenas 3 arquivos têm conteúdo; os demais são stubs de 0 bytes:

| Arquivo | Estado |
|---|---|
| `src/functions/query/handler.ts` | **56 linhas — implementado** |
| `src/functions/query/validator.ts` | **20 linhas — implementado** |
| `src/shared/errors.ts` | **11 linhas — implementado** |
| `src/services/response-validator.ts` | **VAZIO (0 bytes)** ← alvo do Ex. 3.1 |
| `src/services/completion.ts`, `search.ts`, `prompt-builder.ts` | VAZIO |
| `src/functions/query/response-builder.ts` | VAZIO |
| `src/shared/types.ts`, `config.ts`, `logger.ts` | VAZIO |
| `src/functions/feedback/handler.ts`, `validator.ts` | VAZIO ← alvo do Ex. 3.2 |
| `tests/fixtures/{chunks,expected-responses,queries}.ts` | VAZIO |

> Nota para o Ex. 3.2: o enunciado mostra um `feedback-handler.ts` "gerado pelo Copilot" para revisar, mas o `src/functions/feedback/handler.ts` real está **vazio** — o código a revisar é fornecido inline no enunciado, não está no repo.

### O molde canônico a seguir (padrões já estabelecidos)

**Zod com `.strict()` + `safeParse` + erro tipado** — [src/functions/query/validator.ts](cenario-2/novatech-assistant/src/functions/query/validator.ts):
```typescript
const queryInputSchema = z.object({
    query: z.string().trim().min(1).max(2000),
    sessionId: z.string().uuid().optional(),
}).strict();                                   // ← rejeita campos extras

export function validateQueryInput(raw: unknown): QueryInput {
    const parseResult = queryInputSchema.safeParse(raw);
    if (!parseResult.success) {
        throw new ValidationError("Invalid query input.", parseResult.error.issues);
    }
    return parseResult.data;
}
```
- `.strict()` é o padrão da casa → resposta direta para o code review do exercício ("o schema aceita campos extras?": **não deve**, use `.strict()`).
- O teste [validator.test.ts:58-61](cenario-2/novatech-assistant/tests/functions/query/validator.test.ts#L58-L61) já valida que campo desconhecido lança `ValidationError` — modelo para testar o response-validator.

**Erro tipado** — [src/shared/errors.ts](cenario-2/novatech-assistant/src/shared/errors.ts): `ValidationError extends Error` com `public readonly details: ZodIssue[]`. AGENTS.md exige também `SearchError` e `CompletionError`, mas **só `ValidationError` existe hoje**.

**Handler que mapeia erro → HTTP e loga com pino** — [src/functions/query/handler.ts](cenario-2/novatech-assistant/src/functions/query/handler.ts): `const logger = pino({ name: "query-handler" })`, structured logging (`logger.info({ event: "..." }, "msg")`), `ValidationError → 400`, e atualmente retorna **501 "Not implemented"** para payloads válidos (pipeline ainda não conectado).

### Onde o `response-validator` se encaixa no pipeline

Pipeline planejado (`specs/query-endpoint/plan.md:58-74`):
`validateQueryInput → searchChunks → buildPrompt → callCompletion → buildResponse`.
O response-validator entra **após `callCompletion`/`buildResponse`**, para verificar a resposta gerada antes do HTTP 200. Todas as funções a montante são stubs vazios hoje, então o validator pode ser construído e testado isoladamente com fixtures.

### Contrato de resposta real vs. o do enunciado

**Contrato real do projeto** (`specs/query-endpoint/plan.md:30-43`):
```typescript
{
  answer: string;
  source_documents: Array<{ id: string; title: string; excerpt: string; score: number }>; // RankedChunk[]
  sessionId: string;
}
```
- Nome do tipo: `QueryResponse`; elemento interno: `RankedChunk`.
- **Não existe** `confidence_score`/`confidence` em nenhum lugar do código ou specs. O sinal de relevância é o `score` numérico por chunk (0–1), com **threshold 0.75** (`AGENTS.md:32`) e **HTTP 422** quando nenhum chunk passa do threshold (`requirements.md:39-42`).
- Esses tipos **ainda não existem em código** — `src/shared/types.ts` está vazio. Estão apenas especificados.

**Contrato do enunciado do Ex. 3.1:** `{ answer, source_document, confidence_score }` (singular, com `confidence_score`). É uma simplificação didática que **diverge** do contrato real.

### Guardrails: onde estão e o que protegem

**Localização real:** [AGENTS.md:50-58](cenario-2/novatech-assistant/AGENTS.md#L50-L58), seção "Product Rules & Guardrails (Product Specialist)":
- Nunca responder com versão desatualizada sem avisar (ADR-0003: priorizar chunk de maior score em contradição).
- Sempre citar a fonte do chunk (ex.: `Fonte: PROC-042v2-A`).
- Nunca inventar valores numéricos (fretes, prazos, SLAs) sem fonte documentada.
- Respostas em pt-BR, formato estruturado com negrito.

**Formato "DEVE / NÃO DEVE / QUANDO EM DÚVIDA":** aparece em `evidence/2.1-mcp-run.md` (contradição PROC-042 v1 vs v2), não num `guardrails.md`.

**Regra de negócio do guardrail #2 (carga perigosa + devolução)** — [POL-001 §3.2](cenario-2/novatech-assistant/docs/novatech/POL-001-politica-devolucao.md#L22-L30):
> Cargas perigosas classificadas nas classes 1 a 6 da ANTT **NÃO são elegíveis para devolução pelo processo padrão** … o cliente deve contatar Gestão de Riscos (ramal 4500).

Portanto, uma resposta do assistente que afirme que devolução de carga perigosa é possível é **factualmente errada** segundo a fonte de verdade — exatamente o que o guardrail #2 deve bloquear.

### Convenções inegociáveis (AGENTS.md:40-48) que o code review deve cobrar

- `no-any`: proibido `as any`, `as unknown as X`, `@ts-ignore`.
- `no-console`: sempre `pino` com structured logging.
- `typed-errors`: usar erros de `src/shared/errors.ts`.
- `esm-only`: só `import/export`; proibido `require()`.
- `pure-functions`: funções sem I/O devem ser puras (testáveis sem mock).
- `safe-parse`: toda entrada externa via Zod `safeParse`.

Esses são exatamente os pontos que o Ex. 3.2 (revisão do feedback-handler) precisa apontar: `as any`, `console.log`, `require()` dinâmico, e log de `attendantEmail` (dado pessoal).

### Skills e specs de apoio (cenário 2)

- **Skills do projeto** em `skills/` (≠ `.claude/skills/`): foundation (`typescript-conventions.md` 268 ln, `error-handling.md`, `project-structure.md`), domain (`testing-patterns.md`; `azure-ai-search-integration.md` está **referenciado mas VAZIO**), artifact (templates), ps (`spec-template.md`).
- **Specs SDD** em `specs/`: só `query-endpoint/` é substantivo (`plan.md`, `requirements.md` com CA-01..CA-07, `tasks.md` T-001..T-006, `review-task1.md`). `feedback-api/`, `painel-web/`, `pipeline-ingestao/`, `teams-bot/` são stubs vazios.
- `docs/skills-strategy.md` (118 ln): hierarquia Foundation → Domain → Artifact; AGENTS.md é a "constituição" e vence em conflito.

## Code References

- `cenario-2/novatech-assistant/src/services/response-validator.ts` — **alvo do Ex. 3.1; VAZIO (0 bytes)**.
- `cenario-2/novatech-assistant/src/functions/query/validator.ts:5-19` — molde Zod `.strict()` + `safeParse` + `ValidationError`.
- `cenario-2/novatech-assistant/src/shared/errors.ts:3-11` — `ValidationError` com `ZodIssue[]`.
- `cenario-2/novatech-assistant/src/functions/query/handler.ts:18-48` — pino logger + mapeamento erro→HTTP.
- `cenario-2/novatech-assistant/tests/functions/query/validator.test.ts:58-61` — teste de rejeição de campo extra (modelo de teste).
- `cenario-2/novatech-assistant/AGENTS.md:40-58` — regras inegociáveis + guardrails do PS.
- `cenario-2/novatech-assistant/docs/novatech/POL-001-politica-devolucao.md:22-30` — exceção de carga perigosa (fonte de verdade do guardrail #2).
- `cenario-2/novatech-assistant/specs/query-endpoint/plan.md:30-43` — contrato `QueryResponse` / `RankedChunk` real.
- `cenario-2/novatech-assistant/src/functions/feedback/handler.ts` — **alvo do Ex. 3.2; VAZIO** (código a revisar vem inline no enunciado).

## Architecture Insights

- **Distinção prompt (probabilístico) vs. código (determinístico)** — exatamente o aprendizado do exercício — já está institucionalizada: o prompt/LLM produz `answer` + citação probabilisticamente; o `response-validator.ts` (Zod + checagens) é a camada determinística que rejeita o que não bate. O `query/validator.ts` é o precedente desse padrão na entrada; o response-validator é o espelho na saída.
- **"Rejeitar antes de checar conteúdo"**: o fluxo natural é `safeParse` (estrutura) → guardrails (conteúdo) → fallback seguro. Combina com o enunciado ("se não bate com o formato, rejeita-se antes de checar o conteúdo").
- **Fallback seguro em vez de exceção**: o Ex. 3.1 pede "registra o motivo em log e retorna uma resposta padrão segura". Isso difere do padrão atual do query handler (que lança/retorna 400). Decisão de design: o response-validator deve **degradar graciosamente** (substituir por mensagem padrão), não derrubar a request.
- **Tipos ainda não materializados**: `src/shared/types.ts` vazio significa que implementar o validator provavelmente exige definir o tipo da resposta ali primeiro — oportunidade de alinhar `QueryResponse`/`RankedChunk` com o schema Zod do structured output (single source of truth via `z.infer`).

## Open Questions

1. **Qual contrato seguir no schema Zod?** O enunciado pede `{ answer, source_document, confidence_score }` (singular + confidence). O projeto real usa `{ answer, source_documents[], sessionId }` com `score` por chunk e **sem** `confidence_score`. Recomendação: para o entregável do exercício, seguir o enunciado (é o que será avaliado), mas **documentar explicitamente a divergência** com o contrato real do projeto — isso demonstra a revisão crítica que o próprio cenário valoriza.
2. **`require()` no Ex. 3.2**: o enunciado mostra `require('@azure/cosmos')`, mas `@azure/cosmos` e `@azure/functions` **não estão** no `package.json` real (só `pino` e `zod`). O código inline é simulado; a reescrita precisará ou adicionar deps ou stubar a interface — coerente com o padrão "stub" do projeto.
3. **Logger compartilhado**: `src/shared/logger.ts` está vazio, mas AGENTS.md/specs assumem um `Logger` central. O response-validator deve instanciar `pino` inline (como o query handler faz) ou aguardar o logger compartilhado? Hoje o precedente é pino inline.
