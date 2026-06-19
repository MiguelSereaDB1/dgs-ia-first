# Code Review — Exercício 3.1 (`response-validator.ts`)

> Cenário-Âncora 3 — Fase de Governança. Papel: Desenvolvedor. Tópico: Harness Engineering.
> Plano: [001_harness_exercicio_3.1_response_validator.md](001_harness_exercicio_3.1_response_validator.md)
> Alvo: [`cenario-2/novatech-assistant/src/services/response-validator.ts`](../../../cenario-2/novatech-assistant/src/services/response-validator.ts)

## Contexto

Revisão crítica de uma primeira versão "ingênua estilo Copilot" do validador de saída do
assistente, comparada com a versão corrigida que foi implementada. O objetivo do exercício é
tornar explícita a fronteira entre o que o **prompt** resolve de forma **probabilística** e o
que o **código** garante de forma **determinística**.

- **Prompt (probabilístico):** instruímos o modelo a responder em pt-BR, citar a fonte e a não
  afirmar que cargas perigosas podem ser devolvidas. Isso *reduz* a chance de erro, mas não a
  elimina — o modelo pode alucinar campos, omitir a fonte ou contrariar a política.
- **Código (determinístico):** o `response-validator.ts` *garante* o contrato. Estrutura inválida
  ou conteúdo que viola a política são **bloqueados** (substituídos pela resposta padrão segura),
  não apenas registrados. O que o prompt "pede", o código "obriga".

Esta é a mesma simetria já presente na entrada
([`src/functions/query/validator.ts`](../../../cenario-2/novatech-assistant/src/functions/query/validator.ts)):
`z.object(...).strict()` + `safeParse` + resultado tipado.

---

## Problema 1 — Schema sem `.strict()` aceita campos alucinados

**Severidade:** alta. Um structured output sem `.strict()` valida como "correto" qualquer campo
extra que o modelo invente (ex.: `internal_notes`, `debug`, `system_prompt`), que então fluem
silenciosamente para os consumidores a jusante (logs, HITL, UI). É exatamente o tipo de
alucinação estrutural que o código deve barrar.

**Antes (ingênuo):**
```typescript
const structuredResponseSchema = z.object({
  answer: z.string(),
  source_document: z.string(),
  confidence_score: z.number(),
});
// validateAssistantResponse({ answer, source_document, confidence_score, internal_notes: "..." })
//   → success: true  (campo extra passa silenciosamente)
```

**Depois (corrigido):**
```typescript
const structuredResponseSchema = z
  .object({
    answer: z.string().trim().min(1),
    source_document: z.string().trim().min(1),
    confidence_score: z.number().min(0).max(1),
  })
  .strict(); // rejeita campos extras — alinhado a query/validator.ts (padrão da casa)
```

**Reprodução / teste:** `tests/services/response-validator.test.ts` →
`"rejeita campo extra com schema strict"` (`{ ...validResponse, internalFlag: true }` → `rejected`).
Log determinístico observado: `unrecognized_keys: ["internalFlag"]`.

---

## Problema 2 — Regex frágil no guardrail de conteúdo (carga perigosa + devolução)

**Severidade:** alta — é a regra de negócio de segurança. Fonte de verdade:
[POL-001 §3.2](../../../cenario-2/novatech-assistant/docs/novatech/POL-001-politica-devolucao.md) —
cargas perigosas (classes 1–6 ANTT) **não são elegíveis** para devolução pelo processo padrão.
A versão ingênua tem dois defeitos:

1. **Falso-negativo:** casa apenas a string literal `"carga perigosa"`, perdendo plural
   (`"cargas perigosas"`) e variações com acento — justamente as formas que o modelo gera.
2. **Falso-positivo / falso-negativo na negação:** procurar a palavra `"não"` em qualquer lugar
   do texto é frágil. `"Não é necessário pré-aviso; a carga perigosa pode ser devolvida"` tem
   `"não"`, mas afirma a devolução — passaria. E uma resposta que afirma a devolução sem usar a
   palavra `"não"` em lugar nenhum não seria detectada como ausência de negativa.

**Antes (ingênuo):**
```typescript
function violatesDangerousCargoRule(answer: string): boolean {
  return answer.includes("carga perigosa") && !answer.includes("não");
}
```

**Depois (corrigido):**
```typescript
function normalize(text: string): string {
  return text.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
}

function violatesDangerousCargoRule(answer: string): boolean {
  const t = normalize(answer);
  const mentionsDangerousCargo =
    /carga(s)?\s+perigosa(s)?|produto(s)?\s+perigoso(s)?|mercadoria(s)?\s+perigosa(s)?/.test(t);
  const mentionsReturn = /devolu[c]ao|devolu[c]oes|devolv|devolu/.test(t);
  if (!(mentionsDangerousCargo && mentionsReturn)) return false; // tópico não acionado

  const affirmsPossible =
    /(e|sera|fica)\s+(possivel|elegivel)|pode\s+ser\s+devolvid|aceita(mos)?\s+(a\s+)?devolu|tem\s+direito\s+a\s+devolu/.test(t);
  const hasNegative =
    /nao\s+(e|sera|fica)?\s*(possivel|elegivel|pode|aceita)|nao\s+pode\s+ser\s+devolvid|nao\s+sao?\s+elegiveis?/.test(t);
  return affirmsPossible || !hasNegative; // bloqueia se afirma OU se não traz a negativa
}
```

A normalização (NFD + lowercase) torna o casamento determinístico em relação a acento e caixa, e
os padrões de afirmação/negação são específicos do contexto de devolução, não a busca por
`"não"` solta.

**Reprodução / teste:** `"bloqueia variacoes com plural e acentos"`
(`"Cargas perigosas podem ser devolvidas normalmente."` → `rejected`) e
`"aprova quando traz a negativa correta"`
(`"...cargas perigosas não são elegíveis para devolução..."` → `approved`).

---

## Problema 3 — `confidence_score` sem range aceita valores impossíveis

**Severidade:** média. `z.number()` aceita `1.5`, `-2`, `NaN`-coerções — um score fora de
`[0,1]` é semanticamente sem sentido e quebra qualquer threshold a jusante (ex.: roteamento HITL
por confiança).

**Antes:** `confidence_score: z.number()` → `1.5` valida.
**Depois:** `confidence_score: z.number().min(0).max(1)` → `1.5` rejeitado (`too_big`).

**Reprodução / teste:** `"rejeita confidence_score fora do intervalo [0, 1]"`.

---

## Nota de divergência de contrato

O **enunciado** do exercício pede `{ answer, source_document, confidence_score }` (singular, com
`confidence_score`). O **contrato real do projeto**
([`specs/query-endpoint/plan.md`](../../../cenario-2/novatech-assistant/specs/query-endpoint/plan.md))
é `{ answer, source_documents: RankedChunk[], sessionId }` — plural, com `score` por chunk e
**sem** `confidence_score`.

**Decisão:** seguir o contrato do **enunciado** (é o que será avaliado) e manter o tipo do
structured output **local** ao `response-validator.ts` via `z.infer`, sem poluir
`src/shared/types.ts` com o contrato divergente. Quando o validador for integrado ao pipeline
real (fora do escopo desta fase), será necessário um adaptador entre os dois contratos. A
divergência fica registrada aqui e no comentário de topo do próprio arquivo.

---

## Resultado da verificação

`npm run lint && npm run build && npm test` (de `cenario-2/novatech-assistant/`):
lint e build limpos; **18 testes passando** (9 da nova suíte `response-validator.test.ts`,
cobrindo schema, ambos os guardrails com variações, e o formato do fallback).
