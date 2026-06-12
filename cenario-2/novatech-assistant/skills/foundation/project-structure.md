---
name: project-structure
description: Siga a estrutura de pastas do projeto ao criar ou mover arquivos no NovaTech Assistant
---

# Project Structure (Foundation Skill)

## Quando usar

Use esta skill ao criar, mover ou referenciar qualquer arquivo em `src/`, `tests/` ou pastas de serviço.
Ela define onde cada tipo de módulo vive e como os testes espelham a estrutura de produção.
Skills irmãs complementares:
- `skills/foundation/typescript-conventions.md` (convenções de linguagem e imports)
- `skills/foundation/error-handling.md` (hierarquia de erros e mapeamento HTTP)

## Stack (confirmada no repo)

| Pasta | Conteúdo | Exemplos reais |
|-------|----------|----------------|
| `src/functions/<nome>/` | Um módulo por endpoint HTTP | `query/handler.ts`, `query/validator.ts`, `feedback/handler.ts` |
| `src/services/` | Um arquivo por serviço de domínio | `search.ts`, `completion.ts`, `prompt-builder.ts`, `response-validator.ts` |
| `src/shared/` | Tipos, erros e utilitários transversais | `types.ts`, `errors.ts`, `logger.ts`, `config.ts` |
| `src/bot/` | Lógica do Teams Bot (cards, adaptador) | `bot.ts`, `cards/response-card.ts` |
| `src/pipeline/` | Pipeline de indexação offline | `chunker.ts`, `embedder.ts`, `indexer.ts` |
| `tests/` | Testes espelham `src/` | `tests/functions/query/validator.test.ts` |

## Regras

### R1 — Handlers: um módulo por endpoint em `src/functions/<nome>/`

**Enforcement:** convenção de arquitetura + revisão de código. Handlers fora de subpasta não são detectados pelo Azure Functions v4 loader sem configuração manual adicional.

✅ DO
```typescript
// src/functions/query/handler.ts
import { app } from "@azure/functions";
import { validateQueryInput } from "./validator.js";

export async function queryHandler(request: HttpRequest, context: InvocationContext): Promise<HttpResponseInit> {
  // ...
}

app.http("query", {
  methods: ["POST"],
  authLevel: "function",
  handler: queryHandler,
});
```

❌ DON'T
```typescript
// src/handler.ts            ← sem subpasta: mistura todos os endpoints
// src/functions/handler.ts  ← sem subpasta de endpoint: qual endpoint é este?
```

---

### R2 — Services: um arquivo por serviço em `src/services/`

**Enforcement:** revisão de código — lógica de negócio no handler impede reutilização e torna testes unitários impossíveis sem mockar o request inteiro.

✅ DO
```typescript
// src/services/search.ts
export async function searchChunks(question: string, tenantId: string): Promise<Chunk[]> {
  // lógica de busca no Azure AI Search
}
```

```typescript
// src/functions/query/handler.ts
import { searchChunks } from "../../services/search.js";
```

❌ DON'T
```typescript
// src/functions/query/handler.ts
export async function queryHandler(request: HttpRequest): Promise<HttpResponseInit> {
  // lógica de busca inline no handler — acoplamento direto com Azure Search
  const client = new SearchClient(/* ... */);
  const results = await client.search(question);
}
```

---

### R3 — Tipos e erros compartilhados em `src/shared/`

**Enforcement:** revisão de código — declarar tipos no handler cria duplicatas e impede que outros módulos os reusem sem importar do handler.

✅ DO
```typescript
// src/shared/types.ts
export type QueryInput = {
  tenantId: string;
  question: string;
};
```

```typescript
// src/functions/query/handler.ts
import type { QueryInput } from "../../shared/types.js";
```

❌ DON'T
```typescript
// src/functions/query/handler.ts
type QueryInput = {          // ← tipo declarado no handler, não reutilizável
  tenantId: string;
  question: string;
};

class ValidationError extends Error {}  // ← duplicata de src/shared/errors.ts
```

---

### R4 — Testes espelham a estrutura de `src/` em `tests/`

**Enforcement:** convenção de time — um teste sem subpasta correspondente não deixa claro qual módulo está sendo testado e dificulta encontrar o arquivo por IDE navigation.

✅ DO
```
tests/functions/query/validator.test.ts  →  src/functions/query/validator.ts
tests/services/search.test.ts            →  src/services/search.ts
tests/shared/errors.test.ts              →  src/shared/errors.ts
```

❌ DON'T
```
src/functions/query/validator.test.ts   ← teste em src/: mistura produção e teste
tests/validator.test.ts                 ← sem subpasta: não dá pra saber qual validator
```

## Anti-padrões que LLMs cometem aqui

- Gerar `src/functions/handler.ts` (sem subpasta de endpoint).
  Problema neste projeto: o Copilot e modelos de geração de código produzem este padrão por padrão porque é o exemplo mais curto. Sem subpasta, todos os endpoints dividem o mesmo arquivo e o Azure Functions v4 perde o isolamento de módulo.
  Como evitar: sempre criar `src/functions/<nome>/handler.ts` onde `<nome>` é o slug do endpoint (ex.: `query`, `feedback`, `health`).
  ❌ DON'T
  ```
  src/
  └── functions/
      └── handler.ts   ← todos os endpoints em um arquivo
  ```

- Declarar tipos e interfaces inline no handler em vez de importar de `src/shared/types.ts`.
  Problema neste projeto: cria duplicatas silenciosas — o mesmo tipo existe em dois lugares e diverge quando um é atualizado sem o outro.
  Como evitar: verificar `src/shared/types.ts` antes de declarar qualquer tipo novo no handler; se o tipo não existe ainda, adicioná-lo em `shared/types.ts` e importar de lá.
  ❌ DON'T
  ```typescript
  // src/functions/query/handler.ts
  type QueryInput = { tenantId: string; question: string };  // duplicata
  ```

## Checklist de auto-revisão

- [ ] O novo arquivo está na pasta correta segundo R1–R4 (handler em `src/functions/<nome>/`, serviço em `src/services/`, tipo em `src/shared/`)?
- [ ] `tsc --noEmit` passa após adicionar o arquivo (sem erros de import de path inexistente)?
- [ ] Os imports usam paths relativos curtos, sem `../../..` (máximo dois níveis de `../`)?

## Notas

- Não existe `src/app.ts` para registro centralizado de triggers neste repositório. O padrão adotado é declarar `app.http()` dentro do próprio `handler.ts` do endpoint (conforme R1). Atualmente `src/functions/query/handler.ts` exporta a função mas ainda não inclui o registro `app.http()` — o registro deve ser adicionado ao completar a implementação do handler.
- Além de `src/functions/` e `src/services/`, o repositório contém `src/bot/` (Teams Bot) e `src/pipeline/` (indexação offline). Estas pastas seguem o mesmo princípio: um arquivo por responsabilidade, sem lógica cruzada com handlers de endpoint.
