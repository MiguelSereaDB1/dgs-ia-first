# Correção dos Achados da Avaliação (Dev — Cenário 2) — Plano de Implementação

## Overview

Corrigir as duas incoerências materiais apontadas na avaliação dos exercícios 2.1 e 2.2, e fechar dois gaps relacionados (skill artifact e `requirements.md`). O objetivo é que **código entregue, evidências e documentação fiquem consistentes entre si**.

Achados endereçados:
1. **2.2 — código ≠ evidência:** a evidência `evidence/2.2-copilot-iteration.md` descreve uma "v2 aceita" com `.strict()` no validator e try/catch de JSON no handler, mas o código no repositório ainda tem os dois bugs (P1 retorna 500 em vez de 400; P2 aceita campos extras).
2. **2.1 — dois configs MCP divergentes:** `.mcp.json` (raiz, válido, `filesystem-ro`) vs `.mcp/mcp.json` (com comentários `//` → JSON inválido, server renomeado para `filesystem-business`). Docs apontam `.mcp/mcp.json` como fonte da verdade, contradizendo CLAUDE.md.
3. **2.3 — skill artifact não previne o bug que ocorreu:** `skills/artifact/create-rag-endpoint.md` ensina `.trim()` mas não `.strict()`.
4. **2.2 — `requirements.md` vazio:** quebra da cadeia SDD (requirements → plan → tasks → código).

## Current State Analysis

- `src/functions/query/validator.ts:5` — `z.object({...})` sem `.strict()`; tem `.trim()`. Usa `safeParse`.
- `src/functions/query/handler.ts:24-42` — `await request.json()` dentro do `try` principal; `SyntaxError` cai em `throw error` (linha 42) → 500. Assinatura atual: `queryHandler(request: QueryHttpRequest)` (não a assinatura Azure completa).
- `src/shared/errors.ts` — `ValidationError(message: string, details: ZodIssue[])`. Permite `[]` como details.
- `tests/functions/query/validator.test.ts` — 5 testes; **não** cobre campos extras (strict) nem JSON malformado. Não existe `handler.test.ts`.
- `.mcp.json` (raiz) — válido, `filesystem-rw` + `filesystem-ro` + git + memory + everything, comando `cmd /c npx`. Bate com `CLAUDE.md`.
- `.mcp/mcp.json` — comentários `//` (JSONC, inválido em parser estrito), server `filesystem-business`, `${workspaceFolder}`, `npx` puro. **Única ocorrência** de `filesystem-business` no repo (`.mcp/mcp.json:18`).
- `.mcp/mcp.example.json` — já correto (`filesystem-ro`, `npx.cmd` para Windows). Serve como exemplo documentado.
- Docs que apontam `.mcp/mcp.json` como fonte da verdade: `README.md:12,37`; `docs/onboarding.md:3,4`; `docs/runbooks/plano-acesso-mcp.md:8,21,25,39,46,52`. Referências genéricas em `docs/adr/mcp-server-mapping.md:76,119`.
- `specs/query-endpoint/requirements.md` — vazio (0 linhas de conteúdo). `plan.md:5` documenta o desvio honestamente.
- `skills/ps/spec-template.md` — template pronto (História + CA-XX Gherkin + Fora do escopo + Perguntas em aberto), com exemplo do fator de peso PROC-042.
- `package.json` scripts: `test` (vitest run), `lint` (eslint .), `build` (tsc -p .). Sem script `typecheck` → usar `npx tsc --noEmit`. `eslint.config.js` existe.

## Desired End State

- `validator.ts` rejeita campos extras (`.strict()`); `handler.ts` retorna 400 para JSON malformado.
- Testes cobrem campo extra e JSON malformado; `npm test` e `npx tsc --noEmit` verdes.
- `evidence/2.2-copilot-iteration.md` passa a ser literalmente verdadeiro contra o código; `evidence/2.2-test-run.md` reflete a nova contagem de testes.
- Um único config MCP canônico (`.mcp.json` raiz); `.mcp/mcp.json` removido; docs apontam para a raiz + `.mcp/mcp.example.json` como exemplo. Nenhuma ocorrência de `filesystem-business`.
- `create-rag-endpoint.md` previne o bug do `.strict()`.
- `requirements.md` do query-endpoint preenchido via `spec-template`.

## What We're NOT Doing

- Não mudar a assinatura de `queryHandler` para a forma Azure completa (`request, context`) — fora de escopo; o fix do JSON é independente disso.
- Não implementar T-002..T-006 (search, prompt-builder, completion, integração). Continuam stubs.
- Não trocar o estilo de comando do `.mcp.json` raiz (`cmd /c npx`) — é a config evidenciada como funcional; o `mcp.example.json` documenta a variante `npx.cmd`.
- Não reescrever as ADRs nem o conteúdo conceitual das skills além do ajuste do `.strict()`.

## Implementation Approach

Corrigir o código primeiro (torna a evidência 2.2 verdadeira), depois testes, depois alinhar evidência/docs/skills, por fim config MCP e `requirements.md`. Cada fase é verificável isoladamente.

---

## Phase 1: Corrigir o código do query-endpoint (P1 + P2)

### Overview
Aplicar de fato a "v2" descrita na evidência.

### Changes Required:

#### 1. Validator — schema estrito
**File**: `src/functions/query/validator.ts`
**Changes**: Adicionar `.strict()` ao schema.

```typescript
const queryInputSchema = z.object({
    query: z.string().trim().min(1).max(2000),
    sessionId: z.string().uuid().optional(),
}).strict();
```

#### 2. Handler — JSON malformado vira 400
**File**: `src/functions/query/handler.ts`
**Changes**: Envolver `request.json()` em try/catch próprio, convertendo o erro de parse em `ValidationError` (que o catch principal já mapeia para 400).

```typescript
  try {
    let rawBody: unknown;
    try {
      rawBody = await request.json();
    } catch {
      throw new ValidationError("Corpo da requisição não é JSON válido", []);
    }
    validateQueryInput(rawBody);
  } catch (error: unknown) {
    if (error instanceof ValidationError) {
      // ...mantém o bloco 400 atual...
    }
    throw error;
  }
```

### Success Criteria:

#### Automated Verification:
- [x] Type checking passa: `npx tsc --noEmit`
- [x] Lint passa: `npm run lint`

#### Manual Verification:
- [x] `validator.ts` tem `.strict()`; `handler.ts` tem o try/catch aninhado de JSON.

---

## Phase 2: Testes de regressão (campo extra + JSON malformado)

### Overview
Cobrir exatamente os dois bugs, para que não regridam.

### Changes Required:

#### 1. Teste de campo extra (strict)
**File**: `tests/functions/query/validator.test.ts`
**Changes**: Adicionar caso que rejeita payload com campo não declarado.

```typescript
it("throws ValidationError when an unknown field is present", () => {
  expect(() => validateQueryInput({ query: "ok", internalFlag: true }))
    .toThrowError(ValidationError);
});
```

#### 2. Teste do handler para JSON malformado
**File**: `tests/functions/query/handler.test.ts` (criar)
**Changes**: Stub de `request.json()` que lança, mais um caso de payload inválido (400) e um válido (501), respeitando a assinatura atual `queryHandler(request)`.

```typescript
import { describe, it, expect } from "vitest";
import { queryHandler } from "../../../src/functions/query/handler.js";

describe("queryHandler", () => {
  it("returns 400 when body is not valid JSON", async () => {
    const req = { json: async () => { throw new SyntaxError("bad json"); } };
    const res = await queryHandler(req);
    expect(res.status).toBe(400);
  });

  it("returns 400 when payload fails validation", async () => {
    const req = { json: async () => ({ query: "" }) };
    const res = await queryHandler(req);
    expect(res.status).toBe(400);
  });

  it("returns 501 for a valid payload (pipeline not implemented)", async () => {
    const req = { json: async () => ({ query: "Qual o prazo de devolução?" }) };
    const res = await queryHandler(req);
    expect(res.status).toBe(501);
  });
});
```

### Success Criteria:

#### Automated Verification:
- [x] `npm test` passa com 0 failures (contagem nova de testes ≥ 9)
- [x] `npx tsc --noEmit` passa
- [x] Nenhum teste usa `any` ou `@ts-ignore`

#### Manual Verification:
- [x] O teste de JSON malformado falharia sem o fix da Phase 1 (confirma que cobre o bug).

---

## Phase 3: Alinhar evidências de 2.2

### Overview
Com o código corrigido, a evidência de iteração já fica verdadeira; resta atualizar a contagem de testes e o DoD.

### Changes Required:

#### 1. Atualizar resultado de testes
**File**: `evidence/2.2-test-run.md`
**Changes**: Re-rodar `npm test` e `npx tsc --noEmit`, colar a nova saída (nova contagem), e atualizar o checklist DoD (incluir "handler retorna 400 para JSON malformado — coberto por handler.test.ts").

#### 2. Nota de rastreabilidade
**File**: `evidence/2.2-copilot-iteration.md`
**Changes**: Acrescentar nota curta no fim confirmando que a v2 está aplicada em `validator.ts`/`handler.ts` e coberta por `tests/functions/query/handler.test.ts` (fecha o gap evidência↔código).

### Success Criteria:

#### Manual Verification:
- [x] Os trechos "v2" da evidência batem linha-a-linha com o código (nota de fidelidade adicionada quanto à assinatura).
- [x] `2.2-test-run.md` mostra a contagem real atual.

---

## Phase 4: Atualizar skill artifact com a lição do `.strict()`

### Overview
A skill que gera novos endpoints RAG deve prevenir o bug que escapou.

### Changes Required:

#### 1. Template + DoD + anti-padrão
**File**: `skills/artifact/create-rag-endpoint.md`
**Changes**:
- Passo 1 (validator): adicionar `.strict()` ao schema do template.
- Checklist DoD: novo item "Schema usa `.strict()` para rejeitar campos não declarados (lição do bug P2 da T-001)".
- Seção "Anti-padrões": adicionar `z.object()` sem `.strict()` como anti-padrão, com o porquê (payloads com campos extras passam silenciosamente).

### Success Criteria:

#### Manual Verification:
- [x] Template, DoD e anti-padrão mencionam `.strict()` de forma consistente com `validator.ts`.

---

## Phase 5: Unificar configuração MCP (raiz canônica)

### Overview
`.mcp.json` (raiz) vira a única fonte da verdade; remover o config quebrado e alinhar docs.

### Changes Required:

#### 1. Remover config divergente
**File**: `.mcp/mcp.json` (deletar)
**Changes**: Remover o arquivo com comentários `//` e o server `filesystem-business`. Manter `.mcp/mcp.example.json` (já correto) como exemplo documentado.

#### 2. Apontar docs para a raiz
**Files**: `README.md` (12, 37), `docs/onboarding.md` (3, 4), `docs/runbooks/plano-acesso-mcp.md` (8, 21, 25, 39, 46, 52)
**Changes**: Substituir referências a `.mcp/mcp.json` como fonte da verdade por `.mcp.json` (raiz), citando `.mcp/mcp.example.json` como exemplo/variante Windows (`npx.cmd`).

#### 3. Consistência no ADR
**File**: `docs/adr/mcp-server-mapping.md` (76, 119)
**Changes**: Trocar menções a `.mcp/mcp.json` por `.mcp.json` para consistência.

### Success Criteria:

#### Automated Verification:
- [x] `grep -r filesystem-business` não retorna nada (em código/config/docs; só sobra em `thoughts/` histórico)
- [x] `.mcp.json` é JSON válido (parse sem erro)
- [x] Nenhuma referência a `.mcp/mcp.json` como "fonte da verdade" permanece (docs apontam para a raiz)

#### Manual Verification:
- [x] Server nomeado `filesystem-ro` em config, CLAUDE.md, ADR e docs — nome único em todo o repo.

---

## Phase 6: Preencher requirements.md (fechar cadeia SDD)

### Overview
Usar a skill `spec-template` para escrever os requisitos que o `plan.md` já pressupõe.

### Changes Required:

#### 1. Requisitos do query-endpoint
**File**: `specs/query-endpoint/requirements.md`
**Changes**: Preencher seguindo `skills/ps/spec-template.md` — História (atendente NovaTech consulta domínio), CA-XX em Gherkin derivados do `plan.md` e das ADRs (400 input inválido, 422 sem chunks, 503 dependência indisponível com `Retry-After`, citação de fonte, priorização v2 sobre v1 por score — ADR-0003), Fora do escopo e Perguntas em aberto.

#### 2. Atualizar nota de desvio no plan
**File**: `specs/query-endpoint/plan.md:5`
**Changes**: Trocar "`requirements.md` está vazio" pela referência ao requirements.md agora preenchido (manter histórico de que foi adicionado depois).

### Success Criteria:

#### Manual Verification:
- [x] Cada CA é verificável por QA sem perguntar ao PS (regra da skill).
- [x] CAs rastreiam para tasks/ADRs existentes (sem inventar requisitos novos fora do plan).

---

## Testing Strategy

### Unit Tests:
- Validator: campo extra rejeitado (`.strict()`), além dos 5 casos atuais.
- Handler: JSON malformado → 400, payload inválido → 400, payload válido → 501.

### Manual Testing Steps:
1. `npm test` e `npx tsc --noEmit` — verdes.
2. Reverter temporariamente o fix da Phase 1 e confirmar que o teste de JSON malformado falha (prova de cobertura), depois reaplicar.
3. `grep -r filesystem-business .` — sem resultados.
4. Abrir `.mcp.json` e validar parse JSON.

## Migration Notes

Remoção de `.mcp/mcp.json` exige que quem usa VS Code recarregue o config a partir de `.mcp.json` (raiz) — documentar no runbook (Phase 5).

## Ordem de execução sugerida

Phases 1 → 2 → 3 (código e evidência 2.2) podem ir juntas; 4, 5 e 6 são independentes entre si e podem ser feitas em qualquer ordem depois.
