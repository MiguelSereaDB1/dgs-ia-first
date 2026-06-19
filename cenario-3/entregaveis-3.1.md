# Entregáveis — Exercício 3.1 (Structured Output + Verificações Determinísticas)

> Cenário-Âncora 3 — Fase de Governança. Papel: Desenvolvedor. Tópico: Harness Engineering.
> Enunciado: [Cenário/cenario-3-exercicios-fase-governanca.md](../Cen%C3%A1rio/cenario-3-exercicios-fase-governanca.md) — Exercício 3.1.

**Entregável pedido:** *"O schema Zod, o código do response-validator, e o code review com as correções."*

Este arquivo é um índice apontando onde cada artefato vive no projeto.

---

## 1. Schema Zod (structured output)

Definido **inline** no topo do response-validator (campos `answer`, `source_document`, `confidence_score`, com `.strict()`):

📄 [`cenario-2/novatech-assistant/src/services/response-validator.ts` — linhas 7-13](../cenario-2/novatech-assistant/src/services/response-validator.ts#L7-L13)

```typescript
const structuredResponseSchema = z
  .object({
    answer: z.string().trim().min(1),
    source_document: z.string().trim().min(1),
    confidence_score: z.number().min(0).max(1),
  })
  .strict();
```

## 2. Código do `response-validator`

Validação contra o schema + os 2 guardrails determinísticos (`source_document` obrigatório via schema; bloqueio de "carga perigosa + devolução"), com log do motivo e retorno de resposta padrão segura em qualquer falha:

📄 [`cenario-2/novatech-assistant/src/services/response-validator.ts`](../cenario-2/novatech-assistant/src/services/response-validator.ts)

- `validateAssistantResponse(raw)` — orquestra schema → guardrail → aprovação.
- `violatesDangerousCargoRule(answer)` — guardrail #2 ([linhas 42-65](../cenario-2/novatech-assistant/src/services/response-validator.ts#L42-L65)).
- `SAFE_FALLBACK` — resposta padrão segura em rejeição ([linhas 26-32](../cenario-2/novatech-assistant/src/services/response-validator.ts#L26-L32)).

**Testes (suporte ao entregável):**
📄 [`cenario-2/novatech-assistant/tests/services/response-validator.test.ts`](../cenario-2/novatech-assistant/tests/services/response-validator.test.ts) — 9 testes cobrindo schema strict, ambos os guardrails com variações, e o fallback.

## 3. Code review com as correções

Revisão crítica (versão "ingênua estilo Copilot" → versão corrigida), com 3 problemas reais identificados e suas correções, cada um com teste de reprodução:

📄 [`cenario-3/code-review-3.1.md`](code-review-3.1.md)

| # | Problema | Severidade |
|---|----------|------------|
| 1 | Schema sem `.strict()` aceita campos alucinados | alta |
| 2 | Regex frágil no guardrail de carga perigosa + devolução (plural/acento/negação) | alta |
| 3 | `confidence_score` sem range aceita valores impossíveis (`1.5`, `-2`) | média |

Inclui ainda a **nota de divergência de contrato** (enunciado vs. contrato real do projeto) e o resultado da verificação (`lint + build + test` limpos, 18 testes passando).

---

## Documentos de apoio (processo)

- Pesquisa: [`thoughts/shared/research/001_harness_exercicio_3.1_response_validator.md`](../thoughts/shared/research/001_harness_exercicio_3.1_response_validator.md)
- Plano: [`thoughts/shared/plans/001_harness_exercicio_3.1_response_validator.md`](../thoughts/shared/plans/001_harness_exercicio_3.1_response_validator.md)
- Prompts/prints da revisão (Copilot e Claude): [`cenario-3/prompt-revisao-copilot.md`](prompt-revisao-copilot.md), [`cenario-3/prompt-resisao-claude.md`](prompt-resisao-claude.md), `revisao-copilot.png`, `resisao-claude.png`
