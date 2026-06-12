# Plano para Nota Máxima — Cenário 2 (Revisado pós-verificação)

**Data:** 2026-06-11
**Status:** Em execução — Fase 1 concluída

---

## Verificações realizadas antes da execução

| Ponto | Verificação | Resultado |
|-------|-------------|-----------|
| Path do config | `.mcp.json` existe na raiz do repo | ✅ Fix obrigatório: evidência citava `.mcp/mcp.json` (inexistente) |
| "Simulação" vs MCP real | Linhas 75-76 descrevem embedding + busca semântica, que `server-filesystem` não faz | ⚠️ Não renomear como "via MCP" puro — manter distinção |
| Resources no server-filesystem | `mcp-server-mapping.md` já documenta `file://` URIs para filesystem-rw e filesystem-ro | ✅ Proceder com apêndice; usar `everything` como exemplo do trio completo |
| ADR-0002 (5 chunks/512 tokens) | Confirmado em `AGENTS.md` linha 30-31 | ✅ Números corretos |
| ADR-0003 (tratamento contradição) | `AGENTS.md` diz "priorizar chunk com score mais alto" — não cita tipos distintos explicitamente | ⚠️ Reformular R6 com linguagem do AGENTS.md |
| `errors.ts` real | Contém apenas `ValidationError`; `SearchError` e `CompletionError` são referenciados mas inexistentes | ⚠️ error-handling.md deve documentar o que existe + nomear os stubs pendentes |
| ADR-0002 e ADR-0003 como arquivos | Não existem em `docs/adr/` — são seções inline do `AGENTS.md` | ✅ Referenciar como "ADR-0002 (AGENTS.md §Gerenciamento de Contexto)" |

---

## Fase 1 — Exercício 2.1 ✅ CONCLUÍDA

### Ação 1 — Fix de path `.mcp/mcp.json` → `.mcp.json` ✅
**Arquivo:** `evidence/2.1-mcp-run.md`
- Corrigidas todas as ocorrências de `.mcp/mcp.json` → `.mcp.json` (linhas 6, 12, 159, 171, 173)
- Critério D3: avaliador que abre o config pelo path citado precisa encontrar o arquivo.

### Ação 2 — Clarificar Evidência B (heading + nota MCP real vs ranking simulado) ✅
**Arquivo:** `evidence/2.1-mcp-run.md`
- Heading alterado: "Recuperação de chunks via `read_file` MCP"
- Nota adicionada distinguindo o que foi real MCP (`read_file` no corpus) do que foi simulado (ranking por relevância feito pelo agente)
- Não removido o rótulo "simulação" para o ranking — filesystem-ro não executa embeddings/busca semântica

### Ação 3 — Apêndice Tools vs Resources ✅
**Arquivo:** `evidence/2.1-mcp-run.md`
- Apêndice adicionado ao final com tabela das 3 primitivas MCP (tools, resources, prompts)
- Exemplo concreto: `everything` server como referência verificável do trio completo
- Justificativa de por que tools foram usadas em vez de resources (budget ADR-0002)

### Ação 4 — Seção Conexão com Cenário 1 ✅
**Arquivo:** `evidence/2.1-mcp-run.md`
- Seção adicionada antes de "Análise de Riscos"
- Referências confirmadas: ADR-0002 (5 chunks/512 tokens), ADR-0003 (priorização v2 sobre v1)
- Tabela comparativa: Cenário 1 (protótipo) vs Cenário 2 (produção)

---

## Fase 2 — Exercício 2.2 (pendente aprovação)

### Ação 1 — Criar `evidence/2.2-copilot-iteration.md`
**Estrutura:**
```markdown
# Iteração Copilot — Exercício 2.2 (T-001)

## Passo 0 — Contexto fornecido ao Copilot
- Arquivos: specs/query-endpoint/plan.md, specs/query-endpoint/tasks.md,
  skills/foundation/typescript-conventions.md
- Prompt: "Implemente a T-001 (validator.ts, types.ts, errors.ts, handler.ts)..."

## Draft v1 — Problemas identificados
- P1 (handler.ts): JSON malformado não aciona ValidationError — cai em 500
- P2 (validator.ts): z.object() sem .strict() aceita campos extras

## Ajustes v1 → v2
| Problema | Correção aplicada |
|----------|------------------|
| P1 | try/catch separado para SyntaxError → ValidationError |
| P2 | Adicionar .strict() ao schema Zod |

## Resultado
- 5 testes passando (ver 2.2-test-run.md)
- tsc --noEmit: 0 erros
```
- Fonte primária P1/P2: `evidence/review-task1.md` (linkar explicitamente)

### Ação 2 — Adicionar linha de justificativa T-001 em `evidence/2.2-test-run.md`
```
- [x] T-001 foi escolhida como primeira task por ser a única sem dependências
      (tasks.md: "Dependências: nenhuma") — implementação segue a fila de prioridade do plano.
```

---

## Fase 3 — Exercício 2.3 (pendente aprovação)

### Ação 1 — Vínculo R5 → ADR-0002 em `skills/foundation/typescript-conventions.md`
Adicionar no início da seção `### R5`:
> **Vínculo arquitetural (ADR-0002):** Esta regra é especialmente crítica para `buildPrompt` — o budget de 5 chunks/512 tokens (AGENTS.md §Gerenciamento de Contexto) exige montagem de prompt determinística e sem I/O para garantir resultados consistentes.

### Ação 2 — Vínculo R6 → ADR-0003 em `skills/foundation/typescript-conventions.md`
Adicionar no início da seção `### R6` (linguagem derivada diretamente do AGENTS.md):
> **Vínculo arquitetural (ADR-0003):** ADR-0003 define que em contradição entre chunks, o de score mais alto prevalece (AGENTS.md §Gerenciamento de Contexto). Para que o handler possa implementar essa regra, falhas de priorização precisam ser distinguíveis de falhas genéricas — erros tipados tornam esse mapeamento verificável em compile time.

### Ação 3 — Criar `skills/ps/spec-template.md` + atualizar `docs/skills-strategy.md`
**Pré-condição:** Atualizar linha 94 de `docs/skills-strategy.md` antes de criar a skill:
- De: `| Produto/PS | Nenhuma (PS define regras no AGENTS.md) | Indiretamente via AGENTS.md |`
- Para: `| Produto/PS | `spec-template` (Artifact) | AGENTS.md + skills/ps/ |`

**Conteúdo de `skills/ps/spec-template.md`:** ~25 linhas com frontmatter + template de user story dado/quando/então + critérios de aceite verificáveis.

### Ação 4 — Expandir `skills/foundation/error-handling.md`
**Ajuste crítico:** `errors.ts` contém apenas `ValidationError`. `SearchError` e `CompletionError` são stubs pendentes — documentar como tal.

Estrutura:
- Stack de erros com status (✅ Implementada / 🔲 Stub pendente)
- R1: catch como `unknown`; narrow antes de acessar
- R2: nunca absorver com 500 genérico quando tipo é conhecido
- R3: nunca `new Error("mensagem genérica")` onde existe erro de domínio
- Checklist de auto-revisão (4 itens)

---

## Rastreabilidade de critérios

| Critério | Fase 1 (2.1) | Fase 2 (2.2) | Fase 3 (2.3) |
|----------|-------------|-------------|-------------|
| D1 — Distinção tools/resources | Apêndice ✅ | — | Skill PS ✅ |
| D2 — Ciclo iteração Copilot | Evidência B clarificada ✅ | 2.2-copilot-iteration.md | typescript-conventions.md |
| D3 — Rastreabilidade | Path fix ✅ | Justificativa T-001 | error-handling.md com stack real |
| D5 — Conexão decisões | Cenário 1 + ADRs ✅ | — | R5/R6 → ADR-0002/0003 |
