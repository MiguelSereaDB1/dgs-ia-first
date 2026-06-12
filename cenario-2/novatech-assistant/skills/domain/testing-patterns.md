# testing-patterns — Padrões de Teste NovaTech (Domain Skill)

**Frase-ativação:** "escrever testes para", "criar test suite", "adicionar coverage"
**Criado por:** QA Lead | **Consome:** Copilot, Claude Code

## Stack

Vitest ^2.0 · TypeScript strict · sem jest-dom (não há DOM) · fixtures inline (sem factory libraries)

## Estrutura de arquivo

```
tests/<camada>/<módulo>/<arquivo>.test.ts  espelha  src/<camada>/<módulo>/<arquivo>.ts
```

Exemplo: `tests/functions/query/validator.test.ts` testa `src/functions/query/validator.ts`.

## Padrões obrigatórios

### DO: Funções puras — sem mock

```typescript
import { describe, it, expect } from "vitest";
import { validateQueryInput } from "../../../src/functions/query/validator.js";

describe("validateQueryInput", () => {
  it("rejeita string com apenas espaços", () => {
    expect(() => validateQueryInput({ query: "   " })).toThrow("Invalid query input.");
  });

  it("aceita query válida", () => {
    const result = validateQueryInput({ query: "prazo de devolução" });
    expect(result.query).toBe("prazo de devolução");
  });

  it("rejeita objeto vazio", () => {
    expect(() => validateQueryInput({})).toThrow();
  });
});
```

### DO: Stubs inline para interfaces de I/O

```typescript
import { describe, it, expect } from "vitest";
import type { SearchService } from "../../../src/services/search.js";

const mockSearchService: SearchService = {
  search: async (query) => [
    { id: "PROC-042v2-A", content: "Fator de peso: 1.4", score: 0.92 },
  ],
};

describe("pipeline de query com stub de SearchService", () => {
  it("retorna o chunk com score mais alto", async () => {
    const results = await mockSearchService.search("fator de peso");
    expect(results[0].score).toBeGreaterThanOrEqual(0.75);
    expect(results[0].id).toBe("PROC-042v2-A");
  });
});
```

### DON'T: Mock de módulo inteiro

```typescript
// ❌ Não fazer — testa implementação, não contrato
vi.mock("../../../src/services/search.js");
// Isso quebra quando a implementação muda e mascara bugs de integração.
// Use injeção de dependência com stubs inline (padrão DO acima).
```

## Anti-padrões específicos de LLM

1. **Gerar tests que testam a implementação, não o contrato** — LLMs tendem a replicar a lógica interna nos expects. O teste deve verificar o *comportamento externo* (input → output), nunca checar variáveis internas ou ordem de chamadas de funções privadas.
2. **Usar `vi.mock()` em vez de injeção de dependência** — `vi.mock()` cria acoplamento oculto ao caminho do módulo. Prefira interfaces TypeScript + stubs inline; se o módulo não aceita injeção, é um sinal de design a ser corrigido.
3. **`expect(result).toBeDefined()` sem verificar o valor real** — LLMs frequentemente geram esse padrão para "passar os testes" sem verificar corretude. Sempre assert no valor real: `expect(result.query).toBe("texto esperado")`.
