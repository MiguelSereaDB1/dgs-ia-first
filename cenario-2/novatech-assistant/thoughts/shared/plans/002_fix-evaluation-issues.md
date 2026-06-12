---
date: 2026-06-11
researcher: Claude
topic: "Correção pós-avaliação — Exercícios 2.1, 2.2 e 2.3 do novatech-assistant"
tags: [plan, fix, mcp, sdd, skills, novatech, evaluation]
status: implemented
---

# Plano de Correção Pós-Avaliação — Exercícios 2.1, 2.2 e 2.3

## Overview

Resolver os três problemas críticos identificados na avaliação dos exercícios do Cenário 2 para elevar a média de **2.67 → 3.0**.

| Exercício | Problema crítico | Score atual | Score alvo |
|-----------|-----------------|-------------|------------|
| 2.1 MCP | D2 vulnerável: MCP servers não demonstrados em execução | 2.6 (risco 2.2) | 2.8+ |
| 2.2 SDD | 2 bugs identificados na própria revisão não corrigidos | 3.0 | 3.0 mantido |
| 2.3 Skills | AGENTS.md vazio + skills Domain são stubs de 1 linha | 2.4 | 2.8+ |

## Estado Atual

- `.mcp/mcp.json`: 5 servers configurados, mas `git` usa `uvx` (não instalado → falhou)
- `src/functions/query/handler.ts:27`: `await request.json()` fora do try/catch → bug real
- `src/functions/query/validator.ts:6`: `z.string().min(1)` sem `.trim()` → bug real
- `AGENTS.md`: 7 seções, todas `<!-- TODO -->` — constituição vazia
- `skills/domain/testing-patterns.md`: arquivo existe, conteúdo vazio
- `docs/onboarding.md`: apenas `<!-- TODO -->`

## O que NÃO está no escopo

- Implementar as tasks T-002 a T-006 do query endpoint
- Preencher skills Artifact (create-rag-endpoint, create-integration-test, create-react-card)
- Implementar skills Foundation restantes (error-handling, project-structure)
- Corrigir stubs de serviços (search.ts, completion.ts, prompt-builder.ts)
- Adicionar autenticação ao memory server (risco documentado, não mitigado aqui)

---

## Fase 1 — Corrigir bugs do Ex 2.2 (risco zero, 15 min)

**Objetivo:** Corrigir os 2 bugs que a própria revisão identificou. Não corrigir bugs que a revisão encontrou enfraquece a narrativa do D4=3.

### 1.1 — handler.ts: mover `request.json()` para dentro do try/catch

**Arquivo:** `src/functions/query/handler.ts`

**Problema:** `await request.json()` está na linha 27, antes do `try` na linha 29. JSON malformado lança exceção não capturada → HTTP 500 em vez de 400.

**Mudança:**

```typescript
// ANTES (bugado)
export async function queryHandler(request: QueryHttpRequest): Promise<QueryHttpResponse> {
  logger.info({ event: "query.request.received" }, "query request received");

  const rawBody = await request.json();   // ← fora do try/catch

  try {
    validateQueryInput(rawBody);
  } catch (error: unknown) {

// DEPOIS (correto)
export async function queryHandler(request: QueryHttpRequest): Promise<QueryHttpResponse> {
  logger.info({ event: "query.request.received" }, "query request received");

  try {
    const rawBody = await request.json(); // ← dentro do try/catch
    validateQueryInput(rawBody);
  } catch (error: unknown) {
```

**Critério de aceite:**
- [x] `await request.json()` está dentro do bloco `try`
- [x] O handler retorna HTTP 400 (não 500) para JSON malformado
- [x] `tsc --noEmit` passa sem erros

### 1.2 — validator.ts: adicionar `.trim()` antes de `.min(1)`

**Arquivo:** `src/functions/query/validator.ts`

**Problema:** `z.string().min(1)` aceita `"   "` (apenas espaços) como query válida.

**Mudança:**

```typescript
// ANTES
query: z.string().min(1).max(2000),

// DEPOIS
query: z.string().trim().min(1).max(2000),
```

**Critério de aceite:**
- [x] `z.string().trim().min(1).max(2000)` na linha do campo `query`
- [x] `tsc --noEmit` passa sem erros

### 1.3 — review-task1.md: corrigir referência de linha

**Arquivo:** `specs/query-endpoint/review-task1.md`

**Problema menor:** O arquivo referencia `validator.ts:5`, mas o campo `query` está na linha 6 (`const queryInputSchema` está na l.5, o campo `query:` está na l.6).

**Mudança:** Atualizar referência de `:5` → `:6` na seção de Bug #2.

**Critério de aceite:**
- [x] Referência aponta para `validator.ts:6`

---

**GATE F1 — verificar `tsc --noEmit` antes de continuar.**

---

## Fase 2 — Consertar demonstração do Ex 2.1 MCP (risco principal, 45–60 min)

**Objetivo:** Demonstrar MCP servers em execução com chamadas às ferramentas MCP reais (não ferramentas nativas do Claude Code).

**Risco atual:** O avaliador pode aplicar a regra de corte D2 ≤ 1 porque:
1. `git` server falhou (uvx não instalado)
2. Screenshots A e B usam Glob/Read nativos, não `list_directory`/`read_file` do filesystem MCP

### 2.1 — Resolver o servidor git

**Opção A (preferida):** Verificar se `uvx` está instalado. Se não, substituir o comando no `.mcp/mcp.json`:

```json
// Substituição se uvx não disponível
"git": {
  "command": "npx",
  "args": ["-y", "mcp-server-git", "--repository", "."],
  "_scope": "Leitura de histórico git..."
}
```

Verificar no PyPI/npm se existe wrapper npm para `mcp-server-git`. Se não existir, usar a alternativa documentada abaixo.

**Opção B (fallback):** Se não houver wrapper npm disponível, remover o server `git` do mcp.json e documentar explicitamente no ADR:
- Adicionar seção no `docs/adr/mcp-server-mapping.md`: "Server git: não operacional por ausência de uvx no ambiente. Requer instalação de uv (`pip install uv` ou `winget install astral-sh.uv`) ou wrapper npm equivalente."
- Manter os outros 4 servers funcionais (filesystem-rw, filesystem-ro, memory, everything)

### 2.2 — Capturar evidência dos MCP tools em execução

**O que capturar (mínimo para D2=3):**

| Evidência | Server | Tool MCP | O que demonstra |
|-----------|--------|----------|-----------------|
| Screenshot D | filesystem-ro | `list_directory` | Listar `docs/novatech/` via MCP, não via Glob nativo |
| Screenshot E | filesystem-ro | `read_file` | Ler `POL-001-politica-devolucao.md` via MCP |
| Screenshot F | git | `git_log` | Últimos 5 commits via MCP (se server funcionar) |

**Como capturar:**
1. Reiniciar Claude Code com o `.mcp/mcp.json` atualizado
2. Verificar servers ativos em `/mcp` ou equivalente
3. Pedir explicitamente ao Claude Code para usar `list_directory` (não Glob): *"Use a ferramenta list_directory do servidor filesystem-ro para listar docs/novatech/"*
4. Pedir `read_file` do servidor filesystem-ro para ler POL-001
5. Pedir `git_log` do servidor git (se disponível)
6. Capturar screenshots mostrando o nome da ferramenta MCP sendo chamada (ex: `list_directory`, não `Glob`)

**Critério de aceite:**
- [ ] Screenshots mostram nome da ferramenta como `list_directory` ou `read_file` (não `Glob`/`Read`)
- [ ] Screenshot mostra server ativo no painel MCP (Tool: filesystem-ro)
- [ ] `evidence/2.1-mcp-run.md` atualizado com as novas evidências

### 2.3 — Adicionar conexão com Cenário 1 no ADR

**Arquivo:** `docs/adr/mcp-server-mapping.md`

Adicionar seção "Contexto do Cenário 1" com 1–2 parágrafos:
- `filesystem-ro` para `docs/novatech/` → substituto local do Azure AI Search do Dev 1.3
- Context budget ADR-0002 (5 chunks, ≤512 tokens) como razão para não expor o Azure Search real via MCP
- Decisão de RAG local validada no protótipo open-source do Cenário 1

**Critério de aceite:**
- [x] ADR tem seção referenciando ADR-0002 e o contexto do Cenário 1
- [x] Conexão filesystem-ro ↔ Azure AI Search está explícita

---

**GATE F2 — screenshots capturados antes de continuar.**

---

## Fase 3 — Preencher AGENTS.md e 1 skill Domain do Ex 2.3 (45–60 min)

**Objetivo:** Fazer AGENTS.md ser uma constituição operacional real, não um skeleton de TODOs.

### 3.1 — AGENTS.md: seções obrigatórias

**Arquivo:** `AGENTS.md` (raiz do projeto)

Preencher as 6 seções (substituindo os `<!-- TODO -->`):

#### Section: Project Overview
```markdown
## Project Overview

NovaTech Assistant é um agente de atendimento RAG (Retrieval-Augmented Generation) para a equipe logística da NovaTech. Responde perguntas sobre procedimentos internos, SLAs e regras de frete consultando documentos locais em `docs/novatech/` e o corpus de chunks em `data/retrieval-corpus/`.

**Cenário:** Prática 2 — Estruturação com IA (Cenário 2). Implementação de produção do protótipo open-source validado no Cenário 1 (Dev 1.3).

**Stack:** Azure Functions v4 · TypeScript 5.5 strict · Zod · pino · Azure AI Search (stub) · Azure OpenAI GPT-4o (stub)
```

#### Section: Tech Stack & Architecture
```markdown
## Tech Stack & Architecture

| Camada | Tecnologia | Versão | Observação |
|--------|-----------|--------|------------|
| Runtime | Azure Functions | v4 | HTTP trigger, ESM |
| Linguagem | TypeScript | 5.5, strict:true | ESNext modules |
| Validação | Zod | ^3.23 | safeParse em todas as entradas externas |
| Logging | pino | ^10.3 | Nunca console.log |
| Testes | Vitest | ^2.0 | Sem mocks de serviços externos nas unit tests |
| Busca | Azure AI Search | stub | Interface SearchService — ver skills/domain/azure-ai-search-integration.md |
| LLM | Azure OpenAI GPT-4o | stub | Interface CompletionService |

### Gerenciamento de Contexto (ADR-0002)

**Origem:** Cenário 1 Dev 1.3 — validado no protótipo open-source.

- Máximo **5 chunks** por query
- Cada chunk ≤ **512 tokens**
- Threshold mínimo de score: **0.75** (chunks abaixo são descartados)
- Contradições entre chunks: priorizar chunk com score mais alto (ADR-0003)
- Retry em dependências externas: backoff exponencial 1s → 2s → 4s (ADR-0004)
```

#### Section: Coding Standards
```markdown
## Coding Standards

Referência completa: [`skills/foundation/typescript-conventions.md`](skills/foundation/typescript-conventions.md)

**Regras inegociáveis (bloqueiam merge):**
- `no-any`: proibido `as any`, `as unknown as X`, ou `@ts-ignore`
- `no-console`: proibido `console.log/warn/error` — sempre pino com structured logging
- `typed-errors`: sempre usar erros tipados de `src/shared/errors.ts` (ValidationError, SearchError, CompletionError)
- `esm-only`: apenas `import/export` ESM; proibido `require()`
- `pure-functions`: funções sem I/O devem ser puras (testáveis sem mock)
- `safe-parse`: toda entrada externa deve passar por `safeParse` do Zod antes de uso

**Linters configurados:** `eslint.config.js` com `typescript-eslint` strict. `tsc --noEmit` deve passar em zero erros.
```

#### Section: Testing Standards
```markdown
## Testing Standards

Referência completa: [`skills/domain/testing-patterns.md`](skills/domain/testing-patterns.md)

- Framework: Vitest com `vitest.config.ts`
- Unit tests: `tests/functions/` espelha `src/functions/`
- Sem mocks de I/O em unit tests de funções puras
- Stubs inline para interfaces (SearchService, CompletionService) nas integration tests
- Rodar antes de cada commit: `npm test && tsc --noEmit && npm run lint`
- Coverage mínimo para merge: 80% nas funções de `src/functions/query/`
```

#### Section: Build & Deploy
```markdown
## Build & Deploy

```bash
npm run build   # tsc -p . → dist/
npm test        # vitest run
npm run lint    # eslint .
```

**CI/CD:** `.github/workflows/ci.yml` (build + test) e `cd.yml` (deploy Azure).
**Infra:** Bicep em `infra/` — módulos separados por recurso (functions, ai-search, cosmos, openai).
**Ambientes:** dev / staging / prod via `infra/parameters/`.
```

**Critério de aceite:**
- [x] AGENTS.md não tem nenhum `<!-- TODO -->` nas seções obrigatórias
- [x] Seção Tech Stack menciona explicitamente ADR-0002 (5 chunks, 512 tokens)
- [x] Seção Coding Standards referencia `skills/foundation/typescript-conventions.md`
- [x] Seção Testing Standards referencia `skills/domain/testing-patterns.md`

### 3.2 — Implementar `testing-patterns.md` (Domain skill)

**Arquivo:** `skills/domain/testing-patterns.md`

Implementar 1 skill Domain real para demonstrar o multi-papel documentado no skills-strategy.md. Esta skill é criada pelo "QA Lead".

**Conteúdo (20–30 linhas):**

```markdown
# testing-patterns — Padrões de Teste NovaTech (Domain Skill)

**Frase-ativação:** "escrever testes para", "criar test suite", "adicionar coverage"
**Criado por:** QA Lead | **Consome:** Copilot, Claude Code

## Stack
Vitest ^2.0 · TypeScript strict · sem jest-dom (não há DOM) · fixtures inline (sem factory libraries)

## Estrutura de arquivo

tests/<camada>/<módulo>/<arquivo>.test.ts espelha src/<camada>/<módulo>/<arquivo>.ts

## Padrões obrigatórios

### DO: Funções puras — sem mock
[...código de exemplo com it(), describe(), expect()]

### DO: Stubs inline para interfaces de I/O
[...código com interface stub para SearchService]

### DON'T: Mock de módulo inteiro
[...exemplo do que não fazer]

## Anti-padrões específicos de LLM
1. Gerar tests que testam a implementação, não o contrato
2. Usar vi.mock() em vez de injeção de dependência
3. expect(result).toBeDefined() sem verificar o valor real
```

**Critério de aceite:**
- [x] `testing-patterns.md` tem >20 linhas (não é stub)
- [x] Tem pelo menos 1 exemplo DO e 1 DON'T com código TypeScript/Vitest real
- [x] Seção de anti-padrões tem ≥2 itens específicos de LLM

### 3.3 — docs/onboarding.md: 3–4 bullets mínimos

**Arquivo:** `docs/onboarding.md`

```markdown
# Onboarding — Como iniciar uma sessão de dev com o Copilot

1. Verifique que os MCP servers estão ativos (`/mcp` no Claude Code) — filesystem-rw, filesystem-ro, memory são obrigatórios para sessões de dev.
2. Leia `AGENTS.md` antes de pedir ao agente para gerar código — ele define o que é proibido (no any, no console.log) e o context budget (ADR-0002).
3. Para criar endpoints: ative a skill `create-rag-endpoint` referenciando `skills/artifact/create-rag-endpoint.md` no prompt.
4. Para criar testes: ative a skill `testing-patterns` referenciando `skills/domain/testing-patterns.md` no prompt.
```

---

**GATE F3 — revisão final antes de commit.**

---

## Checklist Final de Entrega

### Ex 2.1 MCP
- [x] F1: `await request.json()` movido para dentro do try/catch em handler.ts
- [x] F1: `.trim()` adicionado no schema Zod em validator.ts
- [x] F2: MCP git server funcional (uvx 0.10.7 instalado — server operacional sem alteração)
- [ ] F2: Screenshot mostrando `list_directory` ou `read_file` como tool MCP (não Glob nativo) — **requer captura manual no Claude Code**
- [x] F2: ADR atualizado com conexão ao Cenário 1 e ADR-0002

### Ex 2.2 SDD
- [x] handler.ts sem bug de JSON parsing
- [x] validator.ts com `.trim()` no schema
- [x] review-task1.md com referência de linha corrigida (`:6`)
- [x] `tsc --noEmit` passa em zero erros

### Ex 2.3 Skills
- [x] AGENTS.md sem `<!-- TODO -->` nas 5 seções principais
- [x] AGENTS.md menciona ADR-0002 (5 chunks, 512 tokens)
- [x] `skills/domain/testing-patterns.md` com >20 linhas e exemplos reais
- [x] `docs/onboarding.md` com ≥3 bullets sobre sessão Copilot

## Estimativa

| Fase | Tarefa | Estimativa |
|------|--------|-----------|
| F1 | Corrigir 2 bugs + linha errada | 15 min |
| F2 | Resolver git server + novos screenshots + atualizar ADR | 45–60 min |
| F3 | Preencher AGENTS.md + testing-patterns.md + onboarding.md | 45–60 min |
| **Total** | | **~2h** |

## Riscos

| Risco | Probabilidade | Mitigação |
|-------|--------------|-----------|
| uvx não instalado e sem npm equivalente para mcp-server-git | Média | Usar Opção B: documentar no ADR e demonstrar os outros 4 servers |
| Claude Code não mostra nome de ferramenta MCP no screenshot | Baixa | Usar o painel Tools do VS Code ou solicitar output verbose |
| AGENTS.md muito longo afasta avaliadores | Baixa | Manter seções concisas, referências externas em vez de repetição inline |
