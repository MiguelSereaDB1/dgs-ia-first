# Skills Strategy — NovaTech Assistant

## Data: 2026-06-11
## Status: Aprovado

---

## Visão Geral

Skills são arquivos Markdown que descrevem **como** gerar um artefato específico no projeto NovaTech. Elas são carregadas como contexto pelo GitHub Copilot e pelo Claude Code antes de qualquer geração de código ou documentação. A estrutura em três camadas garante herança de padrões: skills de camadas superiores são pré-requisito implícito das camadas inferiores.

---

## Relação com AGENTS.md

`AGENTS.md` é a **constituição** do projeto: define o que é proibido, o que é obrigatório e quem tem autoridade para decidir o quê. Skills **complementam** o AGENTS.md, não o substituem.

- **AGENTS.md responde:** "Este agente está autorizado a fazer X?" → regras de autorização, limites de contexto (ADR-0002), tratamento de contradição (ADR-0003), padrões de segurança obrigatórios.
- **Skills respondem:** "Como devo implementar X corretamente neste projeto?" → padrões de código, exemplos DO/DON'T, templates reutilizáveis.

Um agente que segue uma skill sem ler o AGENTS.md pode violar regras constitucionais. Um agente que lê apenas o AGENTS.md sem skills gera código tecnicamente válido mas inconsistente com os padrões do projeto. **Ambos são necessários.**

Quando houver conflito entre uma skill e o AGENTS.md, **o AGENTS.md prevalece sempre.**

---

## Árvore de Skills em 3 Camadas

### Camada 1 — Foundation (regras base, herdadas por todas as skills)

Skills Foundation estabelecem os padrões fundamentais que qualquer artefato gerado neste projeto deve seguir. São pré-requisito implícito para Domain e Artifact skills.

| Nome | Arquivo | Frase de ativação | Quem cria | Quem consome | Frequência |
|------|---------|-------------------|-----------|--------------|------------|
| `typescript-conventions` | `skills/foundation/typescript-conventions.md` | "Siga as convenções TypeScript do projeto ao gerar este código" | Tech Lead | Copilot + Claude Code (toda geração de `.ts`) | Alta — toda task de código |
| `error-handling` | `skills/foundation/error-handling.md` | "Use o padrão de tratamento de erros do projeto" | Tech Lead | Copilot + Claude Code (handlers, services, validators) | Alta — toda camada com I/O |
| `project-structure` | `skills/foundation/project-structure.md` | "Crie o arquivo no path correto segundo a estrutura do projeto" | Tech Lead | Copilot + Claude Code (criação de novos módulos) | Média — ao criar arquivos novos |

**Regra de herança:** Toda Domain skill e Artifact skill pressupõe que as 3 Foundation skills foram aplicadas. Não é necessário mencioná-las explicitamente na ativação, mas o agente deve tê-las em contexto.

---

### Camada 2 — Domain (padrões de componente específicos do projeto)

Skills Domain descrevem como implementar um tipo específico de componente NovaTech. São mais específicas que Foundation, mas não geram artefatos completos.

| Nome | Arquivo | Frase de ativação | Quem cria | Quem consome | Frequência |
|------|---------|-------------------|-----------|--------------|------------|
| `azure-functions-endpoint` | `skills/domain/azure-functions-endpoint.md` | "Implemente este handler como Azure Function v4 com o padrão do projeto" | Tech Lead | Copilot (geração de handlers) | Alta — todo endpoint novo |
| `azure-ai-search-integration` | `skills/domain/azure-ai-search-integration.md` | "Integre com Azure AI Search usando o padrão de busca do projeto" | Tech Lead | Copilot (serviços de busca) | Média — ao adicionar/modificar busca |
| `testing-patterns` | `skills/domain/testing-patterns.md` | "Escreva os testes seguindo os padrões de teste do projeto (Vitest, stubs inline)" | QA Lead | Copilot + Claude Code (geração de testes) | Alta — toda task inclui testes |
| `react-components` | `skills/domain/react-components.md` | "Crie este componente React seguindo os padrões do painel web NovaTech" | Frontend Dev | Copilot (geração de componentes UI) | Média — ao trabalhar no painel web |

---

### Camada 3 — Artifact (templates copy-paste para artefatos completos)

Skills Artifact geram um artefato inteiro, ponta a ponta. São as mais opinionadas: o agente deve seguir o template com desvios mínimos e documentados.

| Nome | Arquivo | Frase de ativação | Quem cria | Quem consome | Frequência |
|------|---------|-------------------|-----------|--------------|------------|
| `create-rag-endpoint` | `skills/artifact/create-rag-endpoint.md` | "Crie um novo endpoint RAG seguindo o template do projeto" | Tech Lead | Copilot (scaffolding de endpoint completo) | Baixa — a cada endpoint RAG novo |
| `create-integration-test` | `skills/artifact/create-integration-test.md` | "Gere um teste de integração completo para este serviço" | QA Lead | Copilot + Claude Code (testes de integração) | Média — por serviço novo |
| `create-react-card` | `skills/artifact/create-react-card.md` | "Crie um card React completo para este dado de negócio" | Frontend Dev | Copilot (componentes card do painel) | Baixa — a cada card novo |

---

## Fluxo de Herança

```
Foundation Skills
    ↓ herdadas implicitamente por
Domain Skills
    ↓ herdadas implicitamente por
Artifact Skills
```

**Exemplo:** Ao ativar `create-rag-endpoint`, o agente aplica implicitamente:
- `typescript-conventions` (sem `any`, sem `console.log`, ESM imports)
- `error-handling` (erros tipados de `shared/errors.ts`)
- `project-structure` (path correto: `src/functions/<nome>/handler.ts`)
- `azure-functions-endpoint` (estrutura do handler Azure Functions v4)
- `azure-ai-search-integration` (cliente de busca configurado via env vars)

---

## Camada PS — Skills de Especificação

Skills PS ajudam o Product Specialist a escrever requisitos no formato que o Tech Lead e o QA Lead conseguem consumir diretamente, sem perguntas de esclarecimento. Diferem das demais camadas por não gerarem código: geram artefatos de especificação (`requirements.md`).

| Nome | Arquivo | Frase de ativação | Quem cria | Quem consome | Frequência |
|------|---------|-------------------|-----------|--------------|------------|
| `spec-template` | `skills/ps/spec-template.md` | "Escreva os requisitos da funcionalidade usando o template de spec do projeto NovaTech" | PS | PS (preencher requirements.md) + QA (derivar critérios de aceite) | Média — a cada funcionalidade nova no backlog |

> **Relação com AGENTS.md:** O PS usa a skill para escrever os requisitos; o AGENTS.md continua sendo a constituição (o que é proibido, obrigatório, quem decide o quê). As duas peças são complementares: a skill é o "como escrever", o AGENTS.md é o "o que vale".

---

## Papéis e Responsabilidades

| Papel | Cria skills | Consome skills |
|-------|------------|----------------|
| Tech Lead | Foundation, Domain (Azure), Artifact (RAG endpoint) | Raramente — revisa saída do Copilot |
| QA Lead | Domain (testing-patterns), Artifact (integration test) | Claude Code para geração de specs de teste |
| Frontend Dev | Domain (react-components), Artifact (react-card) | Copilot para scaffolding UI |
| Produto/PS | PS (`spec-template`) | PS para escrever requirements.md; indiretamente via AGENTS.md |

---

## Critérios de Qualidade de uma Skill

Uma skill é válida se e somente se:
1. **Tem frase-ativação única** — não pode ser "crie um componente" (ambíguo), deve ser específica ao contexto.
2. **É verificável** — o Copilot pode checar se seguiu ou não (linter, tsc, review manual).
3. **Tem frequência > 0** — se nunca for usada, é removida da árvore.
4. **Não duplica o AGENTS.md** — regras constitucionais ficam no AGENTS.md; padrões de implementação ficam na skill.

Skills que não atendem estes critérios devem ser removidas ou fundidas com outra skill.
