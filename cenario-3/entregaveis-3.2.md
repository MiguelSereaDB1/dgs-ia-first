# Entregáveis — Exercício 3.2 (Revisão Crítica de Código Gerado por IA — feedback)

> Cenário-Âncora 3 — Fase de Governança. Papel: Desenvolvedor. Tópico: Revisão Crítica de Outputs de IA.
> Enunciado: [Cenário/cenario-3-exercicios-fase-governanca.md](../Cen%C3%A1rio/cenario-3-exercicios-fase-governanca.md) — Exercício 3.2.

**Entregável pedido:** *"Sua revisão, a revisão do Claude, a comparação, e o código reescrito."*

Este arquivo é um índice apontando onde cada artefato vive no projeto.

> **Nota:** diferente do 3.1, **não há um `code-review-3.2.md` consolidado**. O conteúdo da revisão (humana + Claude + comparação) está distribuído entre o **plano 002** (texto consolidado), os **prompts** e os **prints** abaixo.

---

## 1. Sua revisão (humana — ANTES do Claude)

Levantamento das violações "de superfície" que um dev pega de cara, cada uma classificada:

- 📄 Prompt usado: [`cenario-3/prompt-revisao-copilot.md`](prompt-revisao-copilot.md)
- 🖼️ Print da saída: [`cenario-3/revisao-copilot.png`](revisao-copilot.png)
- 📄 Texto consolidado no plano — tabela **"As 4 violações exigidas"**: [`thoughts/shared/plans/002_harness_exercicio_3.2_feedback_review.md` (Seção A / linhas 32-39)](../thoughts/shared/plans/002_harness_exercicio_3.2_feedback_review.md#L32-L39)

Cobre o mínimo exigido: `as any` sem Zod, `console.log` vs pino, `require` dinâmico, `attendantEmail` (PII) logado.

## 2. Revisão do Claude (segunda passada)

Acrescenta os achados **estruturais** (causa-raiz, testabilidade, resiliência de I/O):

- 📄 Prompt usado: [`cenario-3/prompt-resisao-claude.md`](prompt-resisao-claude.md)
- 🖼️ Print da saída: [`cenario-3/resisao-claude.png`](resisao-claude.png)
- 📄 Texto consolidado no plano — **"Achados adicionais"**: [`thoughts/shared/plans/002_harness_exercicio_3.2_feedback_review.md` (Seção B / linhas 41-49)](../thoughts/shared/plans/002_harness_exercicio_3.2_feedback_review.md#L41-L49)

Acrescenta: sem `safeParse` (causa-raiz do `as any`), sem erro tipado, sem try/catch no I/O do Cosmos, `CosmosClient` por requisição, resposta `'OK'` não estruturada, deps ausentes do package.json.

## 3. Comparação (humano × Claude)

- 📄 Plano — **Seção C, "Comparação honesta"**: [`thoughts/shared/plans/002_harness_exercicio_3.2_feedback_review.md` (linhas 95-97)](../thoughts/shared/plans/002_harness_exercicio_3.2_feedback_review.md#L95-L97)
- 🖼️ Auditoria de cobertura (10 problemas, COBERTO/PARCIAL/NÃO COBERTO): [`cenario-3/resisao-claude.png`](resisao-claude.png)

Registra honestamente o que o humano **não** pegou de primeira (ex.: `CosmosClient` por-request, deps ausentes do package.json) — a fronteira humano × IA.

## 4. Código reescrito (segue o AGENTS.md)

Reescrita em camadas espelhando o par `query/` — validação pura + I/O isolado atrás de interface:

| Artefato | Local | O que resolve |
|---|---|---|
| **Validator** | [`src/functions/feedback/validator.ts`](../cenario-2/novatech-assistant/src/functions/feedback/validator.ts) | `z.object(...).strict()` + `safeParse` + `ValidationError` (resolve `as any` / `safe-parse`) |
| **Handler** | [`src/functions/feedback/handler.ts`](../cenario-2/novatech-assistant/src/functions/feedback/handler.ts) | pino sem PII, tipos HTTP locais, `FeedbackRepository` injetável, try/catch → 400/500, sucesso → 201 |
| **Testes** | [`tests/functions/feedback/handler.test.ts`](../cenario-2/novatech-assistant/tests/functions/feedback/handler.test.ts) | JSON malformado → 400, `rating` inválido → 400, campo extra → 400, payload válido → 201, **e-mail nunca no log** |

Destaques que atendem aos critérios de avaliação:
- Sem `any`, sem `console.log`, sem `require` dinâmico (imports estáticos no topo).
- `attendantEmail` é validado mas **omitido do log** — só `queryId`/`id` (não-PII) são logados: [handler.ts:67](../cenario-2/novatech-assistant/src/functions/feedback/handler.ts#L67).
- I/O atrás de `FeedbackRepository` ([handler.ts:20-22](../cenario-2/novatech-assistant/src/functions/feedback/handler.ts#L20-L22)) — testável sem mock pesado, sem `CosmosClient` por requisição.

---

## Documentos de apoio (processo)

- Pesquisa: [`thoughts/shared/research/002_harness_exercicio_3.2_feedback_review.md`](../thoughts/shared/research/002_harness_exercicio_3.2_feedback_review.md)
- Plano completo (revisão + reescrita, com fases): [`thoughts/shared/plans/002_harness_exercicio_3.2_feedback_review.md`](../thoughts/shared/plans/002_harness_exercicio_3.2_feedback_review.md)
