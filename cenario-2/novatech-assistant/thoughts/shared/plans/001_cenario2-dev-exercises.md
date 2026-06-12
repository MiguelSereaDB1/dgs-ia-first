---
date: 2026-06-11T08:13:00
researcher: Claude
topic: "Cenário 2 — Exercícios de Desenvolvedor (2.1 MCP, 2.3 Skills, 2.2 SDD)"
tags: [plan, cenario-2, mcp, sdd, skills, novatech]
status: awaiting-approval
---

# Plano Faseado — Cenário 2: Exercícios de Desenvolvedor (2.1, 2.3, 2.2)

## Visão Geral

Plano de execução para os três exercícios de DESENVOLVEDOR do Cenário 2 (Estruturação).
Ordem confirmada: **2.1 → 2.3 → 2.2** (MCP habilita acesso → Skills definem padrões → SDD implementa usando ambos).


## Decisões fechadas (grill-me)

| # | Decisão | Resultado |
|---|---------|-----------|
| 1 | Ordem das fases | 2.1 → 2.3 → 2.2 |
| 2 | Harness de evidência | Claude Code (evidência); Copilot (código em 2.2 e 2.3) |
| 3 | Captura de evidência | Screenshots + `evidence/2.1-mcp-run.md` |
| 4 | MCP servers | Todos os 4: filesystem-rw, filesystem-ro, git, memory, everything |
| 5 | Estratégia read-only | Dois servers filesystem separados |
| 6 | Pergunta de domínio (2.1) | "Qual o fator de peso para cargas acima de 3.000 kg?" — gabarito: v2=1.4 |
| 7 | Foundation skill (2.3) | `typescript-conventions.md` |
| 8 | Simulação Azure (2.2) | Stubs inline com fixtures dos Anexos A/B |

## Estado atual do repositório

- `novatech-assistant/` — git init feito, estrutura scaffolded, todos os src/ em stub
- `.mcp/mcp.json` — scaffold vazio (`"mcpServers": {}`)
- `.mcp/mcp.example.json` — referência com os 4 servers
- `skills/foundation/` — 3 stubs: typescript-conventions.md, error-handling.md, project-structure.md
- `specs/query-endpoint/plan.md` e `tasks.md` — vazios
- `src/functions/query/handler.ts` — 8 linhas com stub + TODO

## O que está fora do escopo

- Implementação de mais de 1 task no 2.2 (apenas a primeira task)
- Azure real (sem chamadas para Azure OpenAI ou AI Search)
- Configuração de GitHub/remoto
- Preenchimento de AGENTS.md (responsabilidade do Tech Lead no track paralelo)
- Exercícios de outros tracks (Product Specialist, QA, Tech Lead, Delivery Manager)

---

## F1 — MCP: Mapeamento de necessidades → tabela de servers

**Objetivo:** Mapear cada necessidade do projeto NovaTech a um MCP server local, documentando o que cada server expõe, quem consome e com qual escopo.

**Entregável:** `Prática 2 - V2/novatech-assistant/docs/adr/mcp-server-mapping.md`

**Passos:**
1. Listar as 5 necessidades do projeto via MCP (código/specs/skills, docs NovaTech, corpus RAG, histórico git, memória de decisões).
2. Para cada necessidade, identificar o server correspondente (`filesystem-rw`, `filesystem-ro`, `git`, `memory`, `everything`).
3. Para cada server, documentar: tools expostos, resources expostos, prompts expostos, quem consome (Claude Code / Copilot / ambos), escopo de pastas.
4. Justificar por que `everything` entra (demo das primitivas MCP, não operacional).
5. Salvar o mapeamento em `docs/adr/mcp-server-mapping.md`.

**Critério de aceite testável:**
- [x] O arquivo `mcp-server-mapping.md` existe e tem ≥5 linhas de necessidade mapeadas.
- [x] Cada server tem coluna "tools/resources/prompts expostos" preenchida (não vazia).
- [x] Cada server tem justificativa de escopo (1 frase mínimo por server).
- [x] `docs/novatech/` e `data/retrieval-corpus/` aparecem explicitamente como read-only.
- [x] Inspeção visual confirma que nenhuma pasta desnecessária (`.env`, `.git`) está mapeada.

**Dependências:** nenhuma — F1 é a fase inicial.

**Riscos/decisões:**
- Se `everything` não tiver valor demonstrável no contexto do projeto, pode ser removido do JSON final (mas mantido no mapeamento como "didático").

---

**GATE F1 — PARE e aguarde aprovação antes de prosseguir para F2.**

---

## F2 — MCP: `.mcp/mcp.json` com least privilege

**Objetivo:** Escrever o arquivo `.mcp/mcp.json` final com 5 server entries aplicando least privilege concreto e verificável.

**Entregável:** `Prática 2 - V2/novatech-assistant/.mcp/mcp.json` (substituindo o scaffold vazio)

**Passos:**
1. Abrir `.mcp/mcp.json` e substituir `"mcpServers": {}` pela configuração completa.
2. Configurar `filesystem-rw`: `@modelcontextprotocol/server-filesystem` apontando para `./src`, `./specs`, `./skills`, `./prompts` — escopo read-write justificado (agente escreve código e specs).
3. Configurar `filesystem-ro`: segundo server filesystem apontando **somente** para `./docs/novatech` e `./data/retrieval-corpus` — sem flag de escrita, justificativa: fontes de negócio imutáveis durante sessões de dev.
4. Configurar `git`: `mcp-server-git` apontando para `--repository .` — apenas leitura de histórico.
5. Configurar `memory`: `@modelcontextprotocol/server-memory` — sem pastas (grafo em memória), justificativa: persistir ADRs e glossário entre sessões.
6. Configurar `everything`: `@modelcontextprotocol/server-everything` — sem args extras, justificativa: demo das primitivas MCP (tools, resources, prompts) para onboarding da equipe.
7. Adicionar comentário inline (campo `_comment` por server se o schema permitir, ou seção `notes` no mapeamento) com a justificativa de escopo.

**Critério de aceite testável:**
- [x] `cat .mcp/mcp.json` mostra 5 entries com nomes distintos.
- [x] `filesystem-rw` **não** inclui `./docs/novatech` nem `./data/retrieval-corpus`.
- [x] `filesystem-ro` **não** inclui `./src` nem `./specs`.
- [x] Ambos os servers filesystem usam o mesmo command (`@modelcontextprotocol/server-filesystem`) mas args diferentes.
- [x] Nenhum server expõe o diretório raiz (`.`) como escopo.
- [x] JSON válido: `node -e "require('./.mcp/mcp.json')" && echo OK`.

**Dependências:** F1 aprovada (o mapeamento informa os escopos do JSON).

**Riscos/decisões:**
- `@modelcontextprotocol/server-filesystem` pode não ter flag `--read-only` nativa; nesse caso, o isolamento é garantido pela ausência dos paths de negócio no server rw — documentar esse comportamento.
- `mcp-server-git` requer `uvx` (Python). Se `uvx` não estiver instalado no ambiente, substituir pelo NPM equivalente e documentar.

---

**GATE F2 — PARE e aguarde aprovação antes de prosseguir para F3.**

---

## F3 — MCP: Execução real + evidência + análise de riscos

**Objetivo:** Demonstrar que o agente consegue usar os MCP servers configurados para ler docs, recuperar chunk e ler git history; capturar evidência; documentar ≥2 riscos com mitigações.

**Entregável:**
- `Prática 2 - V2/novatech-assistant/evidence/2.1-mcp-run.md` (log de execução com outputs)
- Screenshots das 3 evidências (salvar em `evidence/screenshots/`)

**Passos:**
1. Iniciar os MCP servers no Claude Code (verificar conexão via `/mcp` ou equivalente).
2. **Evidência A — Listar e ler doc:** Usar `filesystem-ro` para listar `docs/novatech/` e ler o arquivo de política de devolução (POL-001). Copiar output para `2.1-mcp-run.md`.
3. **Evidência B — Recuperar chunk:** Fazer a pergunta de domínio: *"Qual o fator de peso para cargas acima de 3.000 kg no frete especial?"*. Verificar que o agente recupera o chunk PROC-042v2-B de `data/retrieval-corpus/` e retorna **1.4** (v2, prioridade sobre v1=1.5, ADR-0003). Copiar output.
4. **Evidência C — Histórico git:** Usar `git` server para listar os últimos 5 commits do repositório `novatech-assistant`. Copiar output.
5. Tirar screenshots das 3 evidências no VSCode/terminal.
6. Escrever seção de riscos em `2.1-mcp-run.md` com ≥2 riscos específicos + mitigações:
   - Risco 1: escopo amplo do `filesystem-rw` expõe `.env` se adicionado inadvertidamente ao path.
   - Risco 2: `memory` server sem autenticação — qualquer processo local pode ler/escrever o grafo.
   - (Opcional) Risco 3: `git` server com repositório `.` expõe todo o histórico, incluindo commits com secrets acidentais.

**Critério de aceite testável:**
- [x] `evidence/2.1-mcp-run.md` existe e tem as 3 seções (A, B, C) preenchidas com output real.
- [x] Evidência B mostra resposta **1.4** (não 1.5) — priorização de v2 confirmada.
- [x] `evidence/screenshots/` contém ≥3 imagens.
- [x] Seção de riscos tem ≥2 itens, cada um com: descrição do risco + mitigação acionável.
- [x] Gabarito documentado: PROC-042v2 fator de peso >3.000kg = **1.4**; PROC-042v1 = **1.5**.

**Dependências:** F2 aprovada (servers precisam estar configurados).

**Riscos/decisões:**
- Se `uvx` não estiver disponível, o server `git` pode falhar; nesse caso, documentar o bloqueio e usar output simulado com flag explícita de "não executado por falta de dependência".

---

**GATE F3 — PARE e aguarde aprovação antes de prosseguir para F4.**

---

## F4 — Skills: Árvore Foundation → Domain → Artifact + mapeamento por papel

**Objetivo:** Definir a árvore completa de skills do projeto, com nome, frase-ativação, criador, consumidor e frequência; justificar cada skill como não-inútil.

**Entregável:** `Prática 2 - V2/novatech-assistant/docs/skills-strategy.md`

**Passos:**
1. Mapear os artefatos recorrentes do projeto (endpoints RAG, testes de integração, componentes React, docs técnicas, specs SDD) → identificar padrões repetíveis.
2. Para cada skill já scaffolded em `skills/`, confirmar se tem razão de existir ou deve ser removida.
3. Estruturar a árvore em 3 camadas:
   - **Foundation** (regras base que toda skill mais específica herda): typescript-conventions, error-handling, project-structure.
   - **Domain** (padrões de componente específicos do projeto): azure-functions-endpoint, azure-ai-search-integration, testing-patterns, react-components.
   - **Artifact** (templates copy-paste para artefatos completos): create-rag-endpoint, create-integration-test, create-react-card.
4. Para cada skill preencher tabela: nome | frase-ativação | quem cria (papel) | quem consome (papel + agente) | frequência estimada.
5. Explicitar relação com `AGENTS.md`: skills são referências de "como fazer"; AGENTS.md é a constituição de "o que é proibido/obrigatório". Skills complementam, não substituem.
6. Salvar em `docs/skills-strategy.md`.

**Critério de aceite testável:**
- [x] `skills-strategy.md` tem as 3 camadas com ≥3 skills por camada (total ≥9).
- [x] Cada skill tem frase-ativação única e não-ambígua (não pode ser "criar endpoint").
- [x] Cada skill tem papel de criador e papel de consumidor distintos ou justificados.
- [x] Nenhuma skill está marcada como "inútil" — se uma não tem frequência > 0, foi removida da árvore.
- [x] Relação com AGENTS.md está explicitada em ≥1 parágrafo.

**Dependências:** F3 aprovada (MCP completo antes de definir padrões).

**Riscos/decisões:**
- Skills de `domain/` podem ter sobreposição com `artifact/` — se uma domain skill vira template, ela migra para artifact.

---

**GATE F4 — PARE e aguarde aprovação antes de prosseguir para F5.**

---

## F5 — Skills: `typescript-conventions.md` Foundation completo

**Objetivo:** Criar o SKILL.md completo da Foundation mais importante, prescritivo o suficiente para que o Copilot não precise de instrução adicional.

**Entregável:** `Prática 2 - V2/novatech-assistant/skills/foundation/typescript-conventions.md` (substituir stub de 1 linha)

**Passos (usar Copilot para gerar, revisar e ajustar):**
1. Definir contexto da skill: stack (TypeScript 5.5, strict:true, ESNext modules, Vitest), quando ativar.
2. Escrever regras prescritivas (≥6 regras):
   - Tipos: sem `any`; preferir `unknown` + narrowing ou types explícitos.
   - Async: sempre `async/await`; sem callbacks nem `.then()` encadeado.
   - Logging: sempre `pino`; nunca `console.log/error/warn`.
   - Imports: ESM (`import`); sem `require()`; barrel imports apenas em `index.ts` de módulo.
   - Funções: pure quando possível; sem side effects em construtores.
   - Errors: sem `throw new Error(string)` genérico; sempre typed errors de `src/shared/errors.ts`.
3. Para cada regra, escrever exemplo **DO** e **DON'T** com código TypeScript real.
4. Escrever seção de anti-padrões específicos (o que o Copilot realmente comete):
   - `as any` para contornar erro de tipo
   - `console.log` para debug
   - `Promise.all` sem tipagem nos resultados
   - Importar de caminhos relativos profundos em vez de usar barrel
5. Salvar em `skills/foundation/typescript-conventions.md`.

**Critério de aceite testável:**
- [x] O arquivo tem >50 linhas (não é stub).
- [x] Seção "Regras" tem ≥6 itens com DO/DON'T em código.
- [x] Seção "Anti-padrões" tem ≥3 itens com exemplos de erro que o Copilot realmente comete.
- [x] Nenhuma regra é vaga ("escreva código limpo") — todas são verificáveis (sim/não) por linter ou code review.
- [x] Revisão manual: um dev poderia seguir esta skill sem perguntar ao Tech Lead.

**Dependências:** F4 aprovada (árvore definida antes de escrever o conteúdo).

**Riscos/decisões:**
- Se o Copilot gerar regras incompatíveis com o `tsconfig.json` existente (ex.: regras para CommonJS), ajustar para ESNext modules.

---

**GATE F5 — PARE e aguarde aprovação antes de prosseguir para F6.**

---

## F6 — SDD: `plan.md` stub + `tasks.md` atômico do query endpoint

**Objetivo:** Produzir o `tasks.md` com tasks atômicas, testáveis e com estimativa — convertendo (ou criando) o `plan.md` do query endpoint.

**Entregáveis:**
- `Prática 2 - V2/novatech-assistant/specs/query-endpoint/plan.md` (preencher stub vazio com plano técnico mínimo)
- `Prática 2 - V2/novatech-assistant/specs/query-endpoint/tasks.md` (tasks atômicas derivadas do plano)

**Passos:**
1. Ler o stub vazio de `specs/query-endpoint/plan.md` e `requirements.md`.
2. Escrever um `plan.md` mínimo baseado nas ADRs fechadas (ADR-0001 a 0004) e no stub do handler:
   - Endpoint: `POST /api/query` (Azure Functions v4, TypeScript)
   - Input: `{ query: string, sessionId?: string }`
   - Pipeline: validação Zod → busca Azure AI Search (5 chunks) → montagem de prompt (system + chunks + pergunta) → Azure OpenAI (GPT-4o) → resposta com `source_documents[]`
   - Constraints: context budget ADR-0002, tratamento de contradição ADR-0003, logging pino, retry com backoff
3. Converter o `plan.md` em tasks atômicas no `tasks.md`:
   - Cada task: ID (`T-001`), título, descrição, critérios de aceite (≥2 verificáveis), dependências, estimativa (P≤2h / M≤4h / G≤8h)
   - Granularidade: cada task deve ser implementável e testável isoladamente
   - Sequência natural: T-001 (setup endpoint + Zod) → T-002 (search service stub) → T-003 (prompt builder) → T-004 (completion service stub) → T-005 (integração end-to-end) → T-006 (testes + coverage)
4. Verificar que T-001 (a primeira task a ser implementada em F7) é a mais atômica: apenas validação de input e estrutura do handler.

**Critério de aceite testável:**
- [x] `plan.md` tem ≥5 seções: objetivo, input/output, pipeline, constraints, componentes a modificar.
- [x] `tasks.md` tem ≥5 tasks com IDs sequenciais.
- [x] Cada task tem ≥2 critérios de aceite verificáveis (não "funciona corretamente").
- [x] T-001 não depende de nenhuma outra task (dependência: nenhuma).
- [x] Estimativas somam ≥ 1 day de trabalho (plano realista, não superficial).
- [x] Tasks são realmente atômicas: nenhuma task mistura validação + busca + prompt (são layers separadas).

**Dependências:** F5 aprovada (a skill typescript-conventions é referência para os critérios de aceite das tasks).

**Riscos/decisões:**
- `specs/query-endpoint/requirements.md` está vazio — o `plan.md` será derivado diretamente das ADRs e do handler stub, sem requirements do PS. Isso é um desvio documentado do processo SDD ideal.

---

**GATE F6 — PARE e aguarde aprovação antes de prosseguir para F7.**

---

## F7 — SDD: Implementação da T-001 + revisão crítica

**Objetivo:** Implementar a primeira task (T-001: setup do endpoint + validação Zod) com Copilot, garantir testes passando, e produzir revisão crítica com ≥2 pontos reais.

**Entregáveis:**
- `Prática 2 - V2/novatech-assistant/src/functions/query/validator.ts` (implementação Zod)
- `Prática 2 - V2/novatech-assistant/src/functions/query/handler.ts` (atualizado)
- `Prática 2 - V2/novatech-assistant/tests/functions/query/validator.test.ts` (testes com stubs)
- `Prática 2 - V2/novatech-assistant/specs/query-endpoint/review-task1.md` (revisão crítica)

**Passos (usar Copilot para geração):**
1. Implementar `src/functions/query/validator.ts`:
   - Schema Zod: `{ query: z.string().min(1).max(2000), sessionId: z.string().uuid().optional() }`
   - Exportar `QueryInput` (tipo inferido) e `validateQueryInput(raw: unknown): QueryInput`
   - Seguir `typescript-conventions.md` (sem `any`, sem `console.log`, errors de `shared/errors.ts`)
2. Atualizar `src/functions/query/handler.ts`:
   - Receber request HTTP, extrair body, chamar `validateQueryInput`
   - Retornar 400 com mensagem estruturada em caso de erro de validação
   - Retornar 501 "Not implemented" para o resto (pipeline ainda não implementado)
   - Logging com pino: request recebido, erro de validação (se houver)
3. Escrever testes em `tests/functions/query/validator.test.ts`:
   - Caso válido: query presente, sessionId opcional
   - Caso inválido: query vazia, query muito longa (>2000 chars), sessionId com formato errado
   - Stubs inline: sem dependência de Azure (a validator não chama serviços externos)
4. Rodar `npm test` e verificar que os testes passam; rodar `npm run lint` e `tsc --noEmit`.
5. Escrever `specs/query-endpoint/review-task1.md` com ≥2 pontos críticos reais:
   - Exemplo de ponto real: "O handler retorna 501 mas deveria retornar 503 com `Retry-After` conforme ADR de retry"
   - Exemplo de ponto real: "O schema Zod não valida caracteres de injeção (< > & \" ') — risco XSS se o body for renderizado no painel"

**Critério de aceite testável:**
- [ ] `npm test` passa (0 failures).
- [ ] `tsc --noEmit` passa (0 errors).
- [ ] `npm run lint` passa (0 errors).
- [ ] `validator.ts` não usa `any`, não usa `console.log`.
- [ ] `handler.ts` retorna 400 para input inválido com body `{ error: string, details: ... }`.
- [ ] `review-task1.md` tem ≥2 pontos específicos (com referência a arquivo/linha ou a uma ADR).

**Dependências:** F6 aprovada (`tasks.md` define T-001 antes de implementar).

**Riscos/decisões:**
- `src/shared/errors.ts` está vazio — como parte da implementação, criar um tipo `ValidationError` mínimo inline ou no shared, a decidir no momento da fase.
- `pino` pode não estar no `package.json` — adicionar como dependência se necessário.
- Se o `tsconfig.json` ou `vitest.config.ts` precisar de ajuste para rodar os testes, é parte do escopo desta fase.

---

**GATE F7 — PARE e aguarde aprovação. Plano completo executado.**

---

## Resumo das fases

| Fase | Exercício | Entregável principal | Dependência |
|------|-----------|----------------------|-------------|
| F1 | 2.1 | `docs/adr/mcp-server-mapping.md` | — |
| F2 | 2.1 | `.mcp/mcp.json` (5 servers, least privilege) | F1 |
| F3 | 2.1 | `evidence/2.1-mcp-run.md` + screenshots | F2 |
| F4 | 2.3 | `docs/skills-strategy.md` | F3 |
| F5 | 2.3 | `skills/foundation/typescript-conventions.md` | F4 |
| F6 | 2.2 | `specs/query-endpoint/plan.md` + `tasks.md` | F5 |
| F7 | 2.2 | `validator.ts` + `handler.ts` + testes + revisão | F6 |

**Duração estimada:** F1–F3 (2.1): ~2–3h · F4–F5 (2.3): ~1.5–2h · F6–F7 (2.2): ~2–3h · **Total: ~6–8h**
