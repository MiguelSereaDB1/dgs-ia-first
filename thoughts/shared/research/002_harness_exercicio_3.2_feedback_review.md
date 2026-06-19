---
date: 2026-06-19T00:00:00Z
researcher: Claude
topic: "Grounding do Exercício 3.2 (revisão crítica do feedback-handler gerado por IA) no codebase real cenario-2/novatech-assistant"
tags: [research, codebase, harness, code-review, ai-generated, agents-md, feedback, cosmos, cenario-3]
status: complete
---

# Research: Grounding do Exercício 3.2 no codebase `novatech-assistant`

## Research Question

Pesquisar o codebase existente para fundamentar o **Exercício 3.2 — Revisão crítica de código gerado por IA** do Cenário 3: onde fica o módulo de feedback (`/src/functions/feedback/handler.ts`), quais regras do AGENTS.md o código gerado pelo Copilot viola, qual o padrão canônico que a reescrita deve seguir, e quais dependências (`@azure/functions`, `@azure/cosmos`, `pino`, `zod`) realmente existem no projeto — para que a revisão aponte problemas **reais** (não inventados) e a reescrita seja consistente com o que já existe.

## Summary

O alvo do exercício — [`cenario-2/novatech-assistant/src/functions/feedback/handler.ts`](../../../cenario-2/novatech-assistant/src/functions/feedback/handler.ts) — e seu irmão `validator.ts` estão **VAZIOS (0 bytes)**. O código "gerado pelo Copilot" a ser revisado é fornecido **inline no enunciado**, não está no repo. A reescrita preencherá os stubs do zero.

Achados principais:

1. **As 4 violações que o critério de avaliação exige são todas reais e ancoradas no [AGENTS.md](../../../cenario-2/novatech-assistant/AGENTS.md):** `as any` (regra `no-any`, AGENTS.md:41), `console.log` (regra `no-console`, AGENTS.md:42 + tabela de stack:21), `require()` dinâmico (regra `esm-only`, AGENTS.md:44), e log de `attendantEmail` (dado pessoal — guardrail "Nunca logar dados pessoais", citado no enunciado e implícito no projeto). Nenhuma é inventada.

2. **Há violações ADICIONAIS verificáveis além das 4 mínimas**, que distinguem uma revisão crítica de uma checklist: ausência de `safeParse` do Zod na entrada (`body as any` pula a validação inteira — regra `safe-parse`, AGENTS.md:46); ausência de erro tipado (`ValidationError`/`typed-errors`, AGENTS.md:43); ausência de `try/catch` em torno do I/O do Cosmos (a `container.items.create` pode lançar e derrubar a request com 500 não tratado); e instanciação do `CosmosClient` por requisição (deveria ser singleton/lazy).

3. **O molde canônico a seguir é [`src/functions/query/handler.ts`](../../../cenario-2/novatech-assistant/src/functions/query/handler.ts) + [`query/validator.ts`](../../../cenario-2/novatech-assistant/src/functions/query/validator.ts).** Eles demonstram exatamente o padrão correto: schema Zod `.strict()` + `safeParse` no validator, erro tipado `ValidationError(msg, issues)`, `pino` com structured logging (`logger.info({ event: "..." }, "msg")`), e handler com `try/catch` mapeando `ValidationError → 400`. A reescrita do feedback deve ser o espelho desse par para o endpoint POST `/feedback`.

4. **`@azure/functions` e `@azure/cosmos` NÃO estão no [package.json](../../../cenario-2/novatech-assistant/package.json).** As únicas deps são `pino` (dependency) e `zod` (devDependency). Ou seja, os imports do código "Copilot" sequer resolvem hoje — o projeto inteiro trabalha com **stubs e tipos locais** (o query handler define `QueryHttpRequest`/`QueryHttpResponse` à mão, não importa de `@azure/functions`). A reescrita coerente com o projeto deve **stubar a interface HTTP localmente** (como o query handler) e/ou abstrair o acesso ao Cosmos atrás de uma interface, em vez de instanciar o SDK direto no handler.

## Detailed Findings

### Estado do alvo (stubs vazios)

| Arquivo | Estado | Papel no Ex. 3.2 |
|---|---|---|
| `src/functions/feedback/handler.ts` | **VAZIO (0 bytes)** | Alvo da reescrita |
| `src/functions/feedback/validator.ts` | **VAZIO (0 bytes)** | Onde mora o schema Zod do feedback |
| `src/shared/logger.ts` | **VAZIO (0 bytes)** | Logger compartilhado ainda não existe |
| `src/shared/types.ts` | VAZIO | — |
| `specs/feedback-api/{requirements,plan,tasks}.md` | **VAZIOS** | Spec SDD do feedback não foi escrita |
| `src/bot/cards/feedback-card.ts` | VAZIO | Card do Teams não materializado |

> O enunciado mostra `feedback-handler.ts` "gerado pelo Copilot" como código a revisar, mas ele **não está no repo** — vem inline no exercício. A reescrita preenche `handler.ts` (e idealmente `validator.ts`) do zero.

### As violações exigidas pelo critério — todas ancoradas no AGENTS.md

Regras inegociáveis em [AGENTS.md:40-48](../../../cenario-2/novatech-assistant/AGENTS.md#L40-L48) (seção "Coding Standards", "bloqueiam merge"):

| # | Problema no código Copilot | Regra violada | Âncora |
|---|---|---|---|
| 1 | `const body = await request.json() as any` | `no-any` ("proibido `as any`") | AGENTS.md:41 |
| 2 | `console.log('Feedback recebido:', ...)` | `no-console` ("sempre pino com structured logging") | AGENTS.md:42, AGENTS.md:21 |
| 3 | `const { CosmosClient } = require('@azure/cosmos')` | `esm-only` ("proibido `require()`") | AGENTS.md:44 |
| 4 | `attendantEmail` dentro do objeto logado | "Nunca logar dados pessoais (e-mail, nome)" | enunciado + intenção do projeto |

**Classificação para a revisão (formato pedido na Tarefa 1):**
- `as any` → **violação do AGENTS.md** (`no-any`) **+ bug potencial** (pula validação; `body.rating` pode ser qualquer coisa).
- `console.log` → **violação do AGENTS.md** (`no-console`).
- `require()` dinâmico → **violação do AGENTS.md** (`esm-only`).
- log de `attendantEmail` → **problema de segurança/privacidade** (PII em log) **+ violação do AGENTS.md**.

### Violações adicionais (elevam a revisão acima da checklist mínima)

Estas são verificáveis e reais — boas para a comparação "humano vs Claude" mostrar profundidade:

1. **Sem validação Zod da entrada (`safe-parse`, AGENTS.md:46).** `body as any` significa que `queryId`, `rating`, `comment`, `attendantEmail` entram sem nenhuma checagem. O guardrail real do projeto é `safeParse` em **toda** entrada externa — exatamente o que [`query/validator.ts:12-19`](../../../cenario-2/novatech-assistant/src/functions/query/validator.ts#L12-L19) faz. Esta é a causa-raiz do `as any`.
2. **Sem erro tipado (`typed-errors`, AGENTS.md:43).** O projeto exige erros de `src/shared/errors.ts` (`ValidationError` já existe lá). Entrada inválida deveria virar `ValidationError → 400`, não passar silenciosamente.
3. **Sem `try/catch` no I/O do Cosmos.** `await container.items.create(feedback)` pode lançar (rede, throttling 429, container ausente). Sem tratamento, a request derruba com 500 não estruturado. O query handler trata erros e mapeia para status; o feedback não.
4. **`CosmosClient` instanciado por requisição.** `new CosmosClient(...)` dentro do handler cria conexão a cada chamada — deveria ser singleton/lazy fora do handler. Custo de performance + esgotamento de conexões.
5. **Resposta fraca:** `body: 'OK'` (string) em vez de `jsonBody` estruturado, divergindo do padrão `{ jsonBody: {...} }` do query handler. E `request.json()` sem try/catch para JSON malformado (o query handler trata: [handler.ts:25-29](../../../cenario-2/novatech-assistant/src/functions/query/handler.ts#L25-L29)).
6. **`@azure/functions`/`@azure/cosmos` ausentes do package.json** (ver abaixo) — o código nem compila/resolve hoje.

### O molde canônico — `query/handler.ts` + `query/validator.ts`

**Validator (entrada) — o espelho a copiar para o feedback** ([query/validator.ts](../../../cenario-2/novatech-assistant/src/functions/query/validator.ts)):
```typescript
import { z } from "zod";
import { ValidationError } from "../../shared/errors.js";  // import estático, extensão .js (ESM)

const queryInputSchema = z.object({
    query: z.string().trim().min(1).max(2000),
    sessionId: z.string().uuid().optional(),
}).strict();                                    // rejeita campos extras

export type QueryInput = z.infer<typeof queryInputSchema>;

export function validateQueryInput(raw: unknown): QueryInput {
    const parseResult = queryInputSchema.safeParse(raw);
    if (!parseResult.success) {
        throw new ValidationError("Invalid query input.", parseResult.error.issues);
    }
    return parseResult.data;
}
```
→ O `feedback/validator.ts` deve definir `feedbackInputSchema` (`queryId`, `rating`, `comment`, `attendantEmail`) com `.strict()` + `safeParse` exatamente nesse formato.

**Handler — pino + try/catch + mapeamento de erro** ([query/handler.ts](../../../cenario-2/novatech-assistant/src/functions/query/handler.ts)):
```typescript
import pino from "pino";
import { ValidationError } from "../../shared/errors.js";
import { validateQueryInput } from "./validator.js";

type QueryHttpRequest = { json(): Promise<unknown>; };          // tipo LOCAL — não importa @azure/functions
type QueryHttpResponse = { status: number; jsonBody: {...}; };

const logger = pino({ name: "query-handler" });                  // pino inline, NÃO console.log

export async function queryHandler(request: QueryHttpRequest): Promise<QueryHttpResponse> {
  logger.info({ event: "query.request.received" }, "query request received");
  try {
    let rawBody: unknown;
    try { rawBody = await request.json(); }
    catch { throw new ValidationError("Corpo da requisição não é JSON válido", []); }
    validateQueryInput(rawBody);
  } catch (error: unknown) {
    if (error instanceof ValidationError) {
      logger.info({ event: "query.request.validation_failed", details: error.details }, "...");
      return { status: 400, jsonBody: { error: error.message, details: error.details } };
    }
    throw error;
  }
  return { status: 501, jsonBody: { error: "Not implemented" } };
}
```

**Observações decisivas para a reescrita:**
- O handler **NÃO importa `@azure/functions`** nem usa `app.http(...)`. Define `QueryHttpRequest`/`QueryHttpResponse` como **tipos locais**. A reescrita do feedback deve fazer o mesmo (ou stubar minimamente), em vez de copiar o `import { app, HttpRequest } from '@azure/functions'` do código Copilot.
- `pino` é instanciado **inline** (`pino({ name: "..." })`) — não há logger compartilhado (`src/shared/logger.ts` está vazio). A reescrita deve seguir o precedente: `pino({ name: "feedback-handler" })`.
- Structured logging com campo `event`: `logger.info({ event: "feedback.received" }, "...")` — e **sem `attendantEmail`** no objeto logado (omitir, ou logar só um hash/derivado se rastreabilidade for necessária).

### Dependências reais vs. o que o código Copilot importa

[package.json](../../../cenario-2/novatech-assistant/package.json):
```json
"dependencies":    { "pino": "^10.3.1" }
"devDependencies": { "zod": "^3.23.0", "typescript": "^5.5.0", "vitest": "^2.0.0",
                     "typescript-eslint": "^8.61.0", "eslint": "^10.4.1", "@eslint/js": "^10.0.1" }
```
- **`@azure/functions` e `@azure/cosmos` NÃO existem.** Os dois primeiros `import`/`require` do código Copilot não resolvem. Isso é uma observação legítima da revisão: além do `require()` violar `esm-only`, o pacote sequer está declarado.
- `"type": "module"` confirma ESM puro → `require()` é duplamente errado (estilo + runtime ESM não tem `require` por default).
- O padrão do projeto para dependências externas (Azure Search, OpenAI) é **interface + stub** (AGENTS.md:23-24, tabela de stack). A reescrita idiomática abstrai o Cosmos atrás de uma interface (`FeedbackRepository`) injetável, mantendo o handler testável sem mock de I/O (regra `pure-functions` / "sem mocks de I/O em unit tests", AGENTS.md:45,66).

### Onde o código deveria morar e como testar

- **Local:** `src/functions/feedback/handler.ts` (handler) + `src/functions/feedback/validator.ts` (schema Zod). Confirmado pelo enunciado e pela estrutura existente (`feedback/` já tem os dois stubs).
- **Testes:** o padrão é `tests/functions/<area>/` espelhando `src/functions/<area>/`. Já existem [`tests/functions/query/handler.test.ts`](../../../cenario-2/novatech-assistant/tests/functions/query/handler.test.ts) e `validator.test.ts` como molde. O `handler.test.ts` mostra como stubar o request: `{ json: async () => ({...}) }` e asserta o `status`. Uma suíte `tests/functions/feedback/` deve cobrir: payload válido → 200/201; campo faltante/extra → 400; **asserção de que o log NÃO contém o e-mail** (verificável capturando a saída do pino).
- A suíte do Ex. 3.1 ([`tests/services/response-validator.test.ts`](../../../cenario-2/novatech-assistant/tests/services/response-validator.test.ts), 9 testes) é o precedente recente de cobertura.

## Code References

- `cenario-2/novatech-assistant/src/functions/feedback/handler.ts` — **alvo do Ex. 3.2; VAZIO (0 bytes)**. Código a revisar vem inline no enunciado.
- `cenario-2/novatech-assistant/src/functions/feedback/validator.ts` — **VAZIO**; onde o schema Zod do feedback deve ir.
- `cenario-2/novatech-assistant/AGENTS.md:40-48` — regras inegociáveis (`no-any`, `no-console`, `typed-errors`, `esm-only`, `pure-functions`, `safe-parse`) — base de todas as violações.
- `cenario-2/novatech-assistant/AGENTS.md:21` — "pino ^10.3 | Nunca console.log" (tabela de stack).
- `cenario-2/novatech-assistant/src/functions/query/handler.ts:18-55` — molde canônico: pino inline, tipos HTTP locais, try/catch, erro→HTTP.
- `cenario-2/novatech-assistant/src/functions/query/validator.ts:5-19` — molde Zod `.strict()` + `safeParse` + `ValidationError`.
- `cenario-2/novatech-assistant/src/shared/errors.ts:3-11` — `ValidationError` com `ZodIssue[]` (erro tipado a reusar).
- `cenario-2/novatech-assistant/package.json:11-21` — só `pino` + `zod`; `@azure/functions`/`@azure/cosmos` ausentes.
- `cenario-2/novatech-assistant/tests/functions/query/handler.test.ts:5-23` — molde de teste de handler (stub de request, asserção de status).
- `cenario-2/novatech-assistant/CLAUDE.md` — regra de MCP (`filesystem-ro` para `docs/novatech/`, `filesystem-rw` para `src/`) — relevante se a reescrita tocar fontes de negócio.

## Architecture Insights

- **Simetria entrada/saída do harness:** o `query/validator.ts` valida a **entrada** do usuário; o `response-validator.ts` (Ex. 3.1) valida a **saída** do modelo; o `feedback/validator.ts` (Ex. 3.2) valida a **entrada** do feedback. Os três são a mesma forma: `z.object(...).strict()` + `safeParse` + erro tipado / fallback. A reescrita do feedback deve encaixar nesse padrão estabelecido, não inventar um novo.
- **"Stub e interface" é a convenção para I/O externo.** Azure Search, OpenAI e (por extensão) Cosmos não são instanciados diretamente; são interfaces injetáveis com stub. O código Copilot instanciar `new CosmosClient()` dentro do handler quebra essa convenção e impede teste sem mock — contra `pure-functions` (AGENTS.md:45) e a regra de testes (AGENTS.md:66-67).
- **Tipos HTTP locais, não `@azure/functions`.** O projeto deliberadamente não acopla os handlers ao SDK do Azure Functions nos tipos (usa shapes locais mínimos). Isso mantém os handlers testáveis com um objeto literal `{ json: async () => ... }`. A reescrita deve preservar isso.
- **PII como concern de primeira classe:** o guardrail "nunca logar dados pessoais" não é cosmético — `attendantEmail` em log claro é exposição de PII auditável (os logs MCP/sistema são citados no CLAUDE.md como auditáveis). A correção idiomática é **omitir** o e-mail do structured log, persistindo-o apenas no store com acesso controlado (Cosmos), ou logar um identificador derivado (hash) se rastreabilidade for requisito.
- **A revisão humana ANTES do Claude (Tarefa 1) é o ponto pedagógico:** o exercício quer a fronteira entre o que um humano pega de cara (`console.log`, `as any`) e o que uma segunda revisão por IA acrescenta (Cosmos por-request, falta de try/catch, deps ausentes). A comparação "honesta" valorizada pelo critério é justamente registrar o que cada um pegou — não fingir que a lista humana já era completa.

## Open Questions

1. **Status code de sucesso:** o código Copilot retorna `200 'OK'`. Para criação de recurso, `201` seria mais correto, e `jsonBody` estruturado (`{ status: "ok", id }`) alinharia com o padrão do query handler. Decisão de design da reescrita.
2. **Persistência real vs. stub:** seguir a convenção "interface + stub" (abstrair `FeedbackRepository`) ou adicionar `@azure/cosmos` ao package.json e instanciar como singleton? A convenção do projeto favorece a interface/stub (testável, sem dep nova) — recomendado para o entregável, deixando a integração real fora do escopo da fase, como foi feito no Ex. 3.1.
3. **Logger compartilhado:** `src/shared/logger.ts` segue vazio. A reescrita usa `pino` inline (precedente do query handler) ou aproveita o exercício para criar o logger central? O precedente atual é inline — manter consistência sugere inline, com nota de que centralizar é um follow-up.
4. **Validação de `rating`:** o enunciado não especifica o domínio de `rating`. Um schema crítico definiria (ex.: `z.number().int().min(1).max(5)` ou `z.enum(["up","down"])`) em vez de aceitar qualquer número/string — exatamente o tipo de aperto que distingue a reescrita de um simples "tirar o `as any`".
