# novatech-assistant — Instruções para o Claude Code

## MCP servers disponíveis

Este projeto usa dois servidores MCP de filesystem:

| Server | Paths expostos | Uso |
|---|---|---|
| `filesystem-ro` | `docs/novatech/`, `data/retrieval-corpus/` | Fontes de negócio NovaTech — **somente leitura** |
| `filesystem-rw` | `src/`, `specs/`, `skills/`, `prompts/` | Código e artefatos de desenvolvimento |

## Regra obrigatória: acesso às fontes de negócio via MCP

**Ao acessar qualquer arquivo em `docs/novatech/` ou `data/retrieval-corpus/`, use SEMPRE as ferramentas do servidor MCP `filesystem-ro`**, nunca as ferramentas nativas do Claude Code (Glob, Read, Grep).

- Para listar arquivos: `filesystem-ro: list_directory`
- Para ler um arquivo: `filesystem-ro: read_file`
- Para buscar conteúdo: `filesystem-ro: search_files`

Isso é necessário para que o roteamento de contexto RAG funcione corretamente e para que as chamadas MCP sejam auditáveis nos logs do sistema.

## Regra para código e specs

Para arquivos em `src/`, `specs/`, `skills/` e `prompts/`, as ferramentas nativas (Read, Edit, Write, Glob, Grep) são preferidas sobre o `filesystem-rw` para operações de edição — o MCP `filesystem-rw` é exposto principalmente para ferramentas externas ao Claude Code.
