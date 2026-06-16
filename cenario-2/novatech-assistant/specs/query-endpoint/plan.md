# Plano Técnico — Query Endpoint (`POST /api/query`)

**Data:** 2026-06-11
**Status:** Aprovado
**Desvio documentado (resolvido):** este plano foi originalmente derivado direto das ADRs fechadas (ADR-0001 a 0004) e do stub do handler porque `requirements.md` estava vazio na época. O `requirements.md` foi preenchido a posteriori (2026-06-16), via skill `spec-template`, com CAs rastreáveis a este plano e às ADRs — fechando a cadeia SDD (requirements → plan → tasks → código). A ordem ideal continua sendo PS preencher `requirements.md` antes desta fase.

---

## 1. Objetivo

A stack Azure Functions + RAG foi validada no protótipo open-source do Cenário 1 (Dev 1.3); este exercício representa a implementação de produção com os mesmos fundamentos arquiteturais, agora sob as ADRs fechadas e com contrato de API formal.

Implementar o endpoint HTTP `POST /api/query` que recebe uma pergunta em linguagem natural, recupera os chunks mais relevantes via Azure AI Search, monta um prompt estruturado e retorna a resposta gerada pelo Azure OpenAI (GPT-4o) junto com os documentos-fonte utilizados.

---

## 2. Input / Output

### Input

```typescript
{
  query: string;      // min 1 char, max 2000 chars — obrigatório
  sessionId?: string; // UUID v4 — opcional, usado para contexto de sessão
}
```

**Validação:** Zod schema com parse estrito. Payload inválido retorna HTTP 400 com corpo estruturado `{ error: string, details: ZodIssue[] }`.

### Output (HTTP 200)

```typescript
{
  answer: string;
  source_documents: Array<{
    id: string;
    title: string;
    excerpt: string;
    score: number;
  }>;
  sessionId: string; // espelhado da entrada ou gerado (UUID v4)
}
```

### Erros HTTP

| Código | Situação |
|--------|----------|
| 400 | Input inválido (Zod parse falhou) |
| 422 | Query processável mas sem chunks recuperados (índice vazio ou fora de score threshold) |
| 500 | Falha interna não recuperável após retries |
| 503 | Dependência externa indisponível (Azure Search / OpenAI) — inclui `Retry-After: 30` (ADR-0004) |

---

## 3. Pipeline de Processamento

```
Request HTTP
    ↓
validateQueryInput(raw) → QueryInput     [Zod, lança ValidationError]
    ↓
searchChunks(query, { topK: 5 })         [Azure AI Search — stub em T-002]
    → RankedChunk[]  (≥0 itens)
    ↓
buildPrompt(systemPrompt, chunks, query) [puro, sem I/O — T-003]
    → PromptPayload
    ↓
callCompletion(prompt)                   [Azure OpenAI GPT-4o — stub em T-004]
    → string (answer)
    ↓
buildResponse(answer, chunks, sessionId) [puro]
    → QueryResponse (HTTP 200)
```

**Contradição entre chunks (ADR-0003):** Quando dois chunks retornados contêm informações conflitantes sobre o mesmo documento de política, o prompt deve instruir o modelo a priorizar o chunk com maior `score` e indicar explicitamente a contradição na resposta (`"Nota: fontes divergentes encontradas — resposta baseada na fonte com maior relevância."`).

---

## 4. Constraints (ADRs fechadas)

| ADR | Constraint | Impacto neste endpoint |
|-----|-----------|------------------------|
| ADR-0001 | Stack: Azure Functions v4, TypeScript ESNext strict | Handler exportado como `app.http(...)`, sem `module.exports` |
| ADR-0002 | Context budget: máximo 5 chunks, cada chunk ≤ 512 tokens | `searchChunks` retorna `topK: 5`; `buildPrompt` trunca chunk se necessário |
| ADR-0003 | Tratamento de contradição: priorizar score mais alto | Instrução explícita no system prompt; documentar na resposta se detectado |
| ADR-0004 | Retry com backoff exponencial em dependências externas | `searchChunks` e `callCompletion` têm retry 3× com backoff 1s/2s/4s; falha final retorna 503 |

**Logging:** Usar logger injetado (interface `Logger` de `src/shared/logger.ts`). Nunca `console.log`. Logar: request recebido, quantidade de chunks recuperados, latência de cada etapa, erros com contexto.

---

## 5. Componentes a Modificar / Criar

| Arquivo | Ação | Responsável (task) |
|---------|------|-------------------|
| `src/functions/query/handler.ts` | Substituir stub — integrar validação + pipeline | T-001, T-005 |
| `src/functions/query/validator.ts` | Criar — schema Zod + tipo inferido + função de validação | T-001 |
| `src/functions/query/response-builder.ts` | Criar — montar `QueryResponse` a partir dos outputs | T-005 |
| `src/services/search.ts` | Substituir stub — interface + implementação stub Azure Search | T-002 |
| `src/services/prompt-builder.ts` | Substituir stub — função pura de montagem de prompt | T-003 |
| `src/services/completion.ts` | Substituir stub — interface + implementação stub Azure OpenAI | T-004 |
| `src/shared/errors.ts` | Preencher — `ValidationError`, `SearchError`, `CompletionError` | T-001 |
| `src/shared/types.ts` | Preencher — `QueryInput`, `QueryResponse`, `RankedChunk` | T-001 |
| `tests/functions/query/validator.test.ts` | Criar — testes Vitest da função de validação | T-001 |
| `tests/services/search.test.ts` | Criar — testes do serviço de busca (stub inline) | T-002 |
| `tests/services/prompt-builder.test.ts` | Criar — testes da função pura de prompt | T-003 |
| `tests/functions/query/handler.test.ts` | Criar — testes de integração do handler (stubs inline) | T-006 |

---

## 6. Fora do Escopo deste Plano

- Autenticação / autorização (sem token de API neste exercício)
- Configuração real de Azure AI Search e Azure OpenAI (stubs inline com fixtures)
- Painel web (spec separada)
- Pipeline de ingestão (spec separada)
