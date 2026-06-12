---
name: error-handling
description: Use o padrão de tratamento de erros do projeto ao gerar este código
---

# Error Handling (Foundation Skill)

## Quando usar

Use esta skill em qualquer handler, service ou validator do NovaTech Assistant.
Ela cobre a hierarquia de erros do domínio, o mapeamento para status HTTP e as regras de narrowing em `catch`.
Pré-requisito implícito: `skills/foundation/typescript-conventions.md` (R6 detalha o narrowing de `unknown` em catch).

## Stack (confirmada no repo)

| Classe | Arquivo | Status |
|--------|---------|--------|
| `ValidationError` | `src/shared/errors.ts` | ✅ Implementada |
| `SearchError` | `src/shared/errors.ts` | 🔲 Stub pendente — classe não existe ainda; referências no handler devem aguardar implementação |
| `CompletionError` | `src/shared/errors.ts` | 🔲 Stub pendente — classe não existe ainda; referências no handler devem aguardar implementação |

- TypeScript strict — `catch (error: unknown)` obrigatório; acesso a `.message` sem narrowing não compila.
- Mapeamento de erro para status HTTP feito no handler, não nos serviços.

## Hierarquia de erros do domínio

```
Error
├── ValidationError   → HTTP 400  (input inválido — Zod, JSON malformado)   ✅ Implementada
├── SearchError       → HTTP 503  (Azure AI Search indisponível após retries) 🔲 Stub pendente
└── CompletionError   → HTTP 503  (Azure OpenAI indisponível após retries)   🔲 Stub pendente
```

Erros não mapeados (qualquer outro `Error`) são relançados — o Azure Functions responde 500.

> **Nota de implementação:** Enquanto `SearchError` e `CompletionError` não existirem em `errors.ts`, handlers devem relançar esses erros como `Error` genérico (→ 500). A hierarquia completa acima representa o design alvo, não o estado atual.

## Regras

### R1 — Lançar erro tipado do domínio, nunca `new Error` genérico em camadas de negócio

**Enforcement:** revisão de código — `new Error("mensagem")` não é instanceOf de nenhum tipo do domínio e cai no catch genérico do handler, tornando o rastreio de incidentes impossível.

✅ DO
```typescript
import { ValidationError } from "../../shared/errors.js";
import { z } from "zod";

export function validateQueryInput(raw: unknown) {
  const result = QueryInputSchema.safeParse(raw);
  if (!result.success) {
    throw new ValidationError("Input inválido", result.error.issues);
  }
  return result.data;
}
```

❌ DON'T
```typescript
export function validateQueryInput(raw: unknown) {
  const result = QueryInputSchema.safeParse(raw);
  if (!result.success) {
    throw new Error("Input inválido"); // ← não é ValidationError; handler retorna 500
  }
  return result.data;
}
```

---

### R2 — Mapear cada tipo de erro para o status HTTP correto no handler; não absorver com 500 genérico

**Enforcement:** revisão de código + testes de integração que verificam o status HTTP por tipo de erro.

✅ DO (estado atual — apenas `ValidationError` implementada)
```typescript
import { ValidationError } from "../../shared/errors.js";

export async function mapErrorToResponse(error: unknown): Promise<HttpResponseInit> {
  if (error instanceof ValidationError) {
    return { status: 400, jsonBody: { error: error.message, details: error.details } };
  }
  // SearchError e CompletionError são stubs pendentes — erros de serviço viram 500 por ora
  throw error; // erros não mapeados relançados — Azure Functions responde 500
}
```

✅ DO (design alvo — quando `SearchError` e `CompletionError` existirem)
```typescript
import { ValidationError, SearchError, CompletionError } from "../../shared/errors.js";

export async function mapErrorToResponse(error: unknown): Promise<HttpResponseInit> {
  if (error instanceof ValidationError) {
    return { status: 400, jsonBody: { error: error.message, details: error.details } };
  }
  if (error instanceof SearchError || error instanceof CompletionError) {
    return { status: 503, headers: { "Retry-After": "30" }, jsonBody: { error: error.message } };
  }
  throw error;
}
```

❌ DON'T
```typescript
} catch (error: unknown) {
  // Absorver tudo em 500 impede retry inteligente e dificulta rastreio de incidentes
  return { status: 500, jsonBody: { error: "Algo deu errado" } };
}
```

---

### R3 — Fazer narrowing antes de acessar qualquer propriedade do erro capturado

**Enforcement:** `tsc --noEmit` — com strict, `error.message` dentro de `catch (error: unknown)` não compila sem narrowing.

✅ DO
```typescript
function isDomainError(value: unknown): value is { name: string; message: string } {
  return (
    typeof value === "object" &&
    value !== null &&
    "name" in value &&
    "message" in value
  );
}

export function logError(logger: Logger, error: unknown): void {
  if (isDomainError(error)) {
    logger.error({ errorName: error.name }, error.message);
  } else {
    logger.error({ error: String(error) }, "Erro inesperado não tipado");
  }
}
```

❌ DON'T
```typescript
} catch (error: unknown) {
  logger.error(error.message); // ← não compila em strict: Object is of type 'unknown'
}
```

## Anti-padrões que LLMs cometem aqui

- Usar `as Error` para contornar o strict do catch.
  Problema neste projeto: o cast mascara erros não-Error (strings, objetos) que chegam de dependências externas.
  Como evitar: usar type guard com verificação de `"message" in value`.
  ❌ DON'T
  ```typescript
  } catch (error: unknown) {
    logger.error((error as Error).message); // cast sem verificação
  }
  ```

- Absorver `ValidationError` e retornar 200 silenciosamente.
  Problema neste projeto: o cliente interpreta 200 como resposta válida e não retenta nem exibe erro ao atendente.
  Como evitar: `ValidationError` deve sempre resultar em 400 — nunca em resposta de sucesso.

## Checklist de auto-revisão

- [ ] Todos os `throw` em camadas de negócio usam `ValidationError` (✅ implementada); `SearchError`/`CompletionError` só quando implementadas — não inventar antes.
- [ ] O handler mapeia cada tipo de erro implementado para o status HTTP correto antes de relançar o restante como 500.
- [ ] Nenhum `catch (error: unknown)` acessa propriedades do erro sem narrowing.
- [ ] Erros de parse JSON (`SyntaxError`) são capturados separadamente e convertidos em `ValidationError` (→ 400), não relançados como 500.
