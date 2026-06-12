# Tasks — Query Endpoint (`POST /api/query`)

**Derivado de:** `specs/query-endpoint/plan.md`
**Skill de referência:** `skills/foundation/typescript-conventions.md`
**Total estimado:** ~22–24h (≈3 dias de trabalho)

---

## T-001 — Setup do endpoint + validação Zod

**Descrição:** Criar o schema Zod de input, os tipos compartilhados, os erros tipados do domínio e atualizar o handler para retornar 400 em caso de payload inválido e 501 para o restante do pipeline (ainda não implementado).

**Arquivos:**
- `src/functions/query/validator.ts` (criar)
- `src/shared/types.ts` (preencher)
- `src/shared/errors.ts` (preencher)
- `src/functions/query/handler.ts` (atualizar stub)
- `tests/functions/query/validator.test.ts` (criar)

**Critérios de aceite:**
1. `validateQueryInput(raw: unknown)` lança `ValidationError` (de `src/shared/errors.ts`) para payload inválido e retorna `QueryInput` tipado para payload válido.
2. O handler retorna HTTP 400 com corpo `{ error: string, details: ZodIssue[] }` para qualquer payload que falhe na validação.
3. O handler retorna HTTP 501 `{ error: "Not implemented" }` para payload válido (pipeline ainda ausente).
4. `tsc --noEmit` passa sem erros.
5. Os testes em `validator.test.ts` cobrem: query válida, query vazia (`""`), query com 2001 chars, sessionId UUID inválido.

**Dependências:** nenhuma

**Estimativa:** P (≤2h)

---

## T-002 — Search service: interface + stub Azure AI Search

**Descrição:** Definir a interface `SearchService` e implementar um stub que retorna fixtures estáticas de chunks, substituindo o arquivo vazio `src/services/search.ts`. O stub deve ser funcional o suficiente para os testes de integração da T-005.

**Arquivos:**
- `src/services/search.ts` (substituir stub)
- `src/shared/types.ts` (adicionar `RankedChunk` se não presente)
- `tests/services/search.test.ts` (criar)

**Critérios de aceite:**
1. `SearchService` é uma interface exportada com método `search(query: string, options: { topK: number }): Promise<RankedChunk[]>`.
2. O stub `InMemorySearchService` implementa a interface e retorna no máximo `topK` chunks das fixtures.
3. Nenhum chunk retornado ultrapassa 512 tokens (ADR-0002) — validado por contagem de palavras nos fixtures (≤400 palavras por chunk como proxy).
4. `tsc --noEmit` passa sem erros.
5. Os testes em `search.test.ts` verificam: retorno de até `topK` itens, retorno de lista vazia quando fixtures não há correspondência, `score` entre 0 e 1 em todos os chunks.

**Dependências:** T-001 (tipos `RankedChunk` definidos em `shared/types.ts`)

**Estimativa:** M (≤4h)

---

## T-003 — Prompt builder: função pura de montagem de prompt

**Descrição:** Implementar a função `buildPrompt` em `src/services/prompt-builder.ts` como função pura (sem I/O, sem estado externo). Deve incorporar o system prompt com instrução de contradição (ADR-0003) e montar o contexto de chunks respeitando o budget de tokens (ADR-0002).

**Arquivos:**
- `src/services/prompt-builder.ts` (substituir stub)
- `tests/services/prompt-builder.test.ts` (criar)

**Critérios de aceite:**
1. `buildPrompt(chunks: RankedChunk[], query: string): PromptPayload` é pura: mesmos inputs → mesmo output, sem side effects.
2. O system prompt resultante contém a instrução de contradição: `"Quando houver informações divergentes, priorize a fonte com maior relevância e indique a divergência na resposta."`.
3. Chunks são ordenados por `score` decrescente antes de serem inseridos no prompt.
4. Se `chunks.length === 0`, o prompt indica explicitamente que não foram encontradas fontes relevantes.
5. Os testes em `prompt-builder.test.ts` cobrem: 5 chunks ordenados, 0 chunks, chunks com scores iguais, query com caracteres especiais.

**Dependências:** T-001 (tipo `RankedChunk`), T-002 (entendimento da estrutura do chunk)

**Estimativa:** M (≤4h)

---

## T-004 — Completion service: interface + stub Azure OpenAI

**Descrição:** Definir a interface `CompletionService` e implementar um stub que retorna uma resposta estática configurável, substituindo o arquivo vazio `src/services/completion.ts`. Incluir retry com backoff exponencial (ADR-0004) na implementação real (o stub deve expor o mesmo contrato).

**Arquivos:**
- `src/services/completion.ts` (substituir stub)
- `src/shared/types.ts` (adicionar `PromptPayload`, `CompletionResponse` se necessário)
- `tests/services/completion.test.ts` (criar)

**Critérios de aceite:**
1. `CompletionService` é uma interface com método `complete(prompt: PromptPayload): Promise<CompletionResponse>`.
2. O stub `StubCompletionService` lança `CompletionError` quando configurado com `{ shouldFail: true }`, para simular falha de dependência.
3. A classe de implementação real (`AzureCompletionService`) declara lógica de retry 3× com delays 1000ms/2000ms/4000ms — mesmo que o código de chamada HTTP seja um `throw new Error("Not implemented")` (o contrato de retry deve estar presente no código).
4. `tsc --noEmit` passa sem erros.
5. Os testes cobrem: resposta bem-sucedida do stub, falha simulada do stub lança `CompletionError`, contrato de retry presente na implementação Azure (inspecionado via estrutura do código, não via execução real).

**Dependências:** T-001 (tipos de domínio), T-003 (tipo `PromptPayload`)

**Estimativa:** M (≤4h)

---

## T-005 — Integração end-to-end do handler

**Descrição:** Integrar os quatro componentes (validator, search, prompt-builder, completion) no handler `src/functions/query/handler.ts` e criar `src/functions/query/response-builder.ts`. O handler deve usar os stubs como implementações e retornar `QueryResponse` estruturado no HTTP 200.

**Arquivos:**
- `src/functions/query/handler.ts` (substituir implementação parcial de T-001)
- `src/functions/query/response-builder.ts` (criar)
- `tests/functions/query/handler.test.ts` (criar — testes de integração com stubs inline)

**Critérios de aceite:**
1. Uma chamada com payload válido e stubs configurados para sucesso retorna HTTP 200 com `{ answer: string, source_documents: RankedChunk[], sessionId: string }`.
2. Uma chamada com `SearchService` configurado para retornar `[]` retorna HTTP 422 com `{ error: "Nenhuma fonte relevante encontrada para a consulta." }`.
3. Uma chamada com `CompletionService` configurado para falhar retorna HTTP 503 com header `Retry-After: 30`.
4. Logging estruturado presente: início da request (com `query.length` e `sessionId`), quantidade de chunks recuperados, latência estimada de cada etapa (usando `Date.now()` antes/depois das chamadas).
5. Nenhum `console.log` ou `console.error` no código do handler.

**Dependências:** T-001, T-002, T-003, T-004

**Estimativa:** G (≤8h)

---

## T-006 — Testes de cobertura + validação final

**Descrição:** Completar a suíte de testes para garantir cobertura dos paths críticos, rodar `tsc --noEmit` e verificar conformidade com `skills/foundation/typescript-conventions.md`.

**Arquivos:**
- `tests/functions/query/handler.test.ts` (complementar T-005)
- `tests/functions/query/validator.test.ts` (complementar T-001)
- Nenhum arquivo de produção deve ser modificado nesta task

**Critérios de aceite:**
1. `npm test` passa com 0 failures.
2. `tsc --noEmit` passa com 0 errors.
3. Cobertura mínima dos paths: happy path (200), validação inválida (400), busca vazia (422), completion com falha (503).
4. Nenhum teste usa `any` explícito ou `@ts-ignore`.
5. Cada arquivo de teste tem um bloco `describe` por módulo e `it` (ou `test`) por caso de uso — sem testes anônimos `it("")`.

**Dependências:** T-001, T-002, T-003, T-004, T-005

**Estimativa:** M (≤4h)

---

## Resumo

| Task | Título | Estimativa | Dependências |
|------|--------|-----------|--------------|
| T-001 | Setup endpoint + validação Zod | P (≤2h) | — |
| T-002 | Search service: interface + stub | M (≤4h) | T-001 |
| T-003 | Prompt builder: função pura | M (≤4h) | T-001, T-002 |
| T-004 | Completion service: interface + stub | M (≤4h) | T-001, T-003 |
| T-005 | Integração end-to-end do handler | G (≤8h) | T-001–T-004 |
| T-006 | Testes de cobertura + validação final | M (≤4h) | T-001–T-005 |
