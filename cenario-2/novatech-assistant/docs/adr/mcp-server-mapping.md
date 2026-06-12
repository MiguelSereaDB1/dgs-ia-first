# MCP Server Mapping — NovaTech Assistant

## Status: Aceito
## Data: 2026-06-11

---

## Contexto

O projeto NovaTech Assistant usa agentes de IA (Claude Code e GitHub Copilot) que precisam acessar diferentes recursos: código-fonte editável, documentação de negócio imutável, corpus RAG, histórico git e memória de decisões entre sessões. O protocolo MCP (Model Context Protocol) padroniza esse acesso via servers locais, cada um com escopo e permissões definidos explicitamente.

Este documento mapeia as 5 necessidades do projeto para os servers MCP correspondentes, aplicando o princípio de **least privilege**: cada server acessa apenas o que precisa, com o nível mínimo de permissão necessário.

---

## Mapeamento de Necessidades → Servers

| # | Necessidade | Server | Justificativa de escopo |
|---|-------------|--------|------------------------|
| 1 | Leitura e escrita de código, specs e skills durante sessão de dev | `filesystem-rw` | Agentes precisam criar e modificar arquivos em `./src`, `./specs`, `./skills` e `./prompts` — escopo write justificado, fontes de negócio excluídas |
| 2 | Leitura de documentação de negócio NovaTech (POL-001, PROC-042, SLA, FAQ) | `filesystem-ro` | Fontes de negócio são imutáveis durante sessões de dev — somente leitura evita alteração acidental; path: `./docs/novatech` |
| 3 | Recuperação de chunks do corpus RAG (Anexo B) para simulação do Azure AI Search | `filesystem-ro` | Corpus é fonte de referência, não deve ser alterado por agentes; compartilha o mesmo server read-only; path: `./data/retrieval-corpus` |
| 4 | Consulta ao histórico git do repositório (commits, diffs, blame) | `git` | Permite que agentes entendam o contexto evolutivo do código sem capacidade de escrita no histórico |
| 5 | Persistência de decisões arquiteturais e glossário entre sessões de dev | `memory` | Grafo em memória sobrevive entre sessões; sem acesso a sistema de arquivos — escopo zero de paths |

> **Server adicional:** `everything` — não mapeia a uma necessidade operacional, mas é incluído como artefato didático para demonstrar as três primitivas MCP (tools, resources, prompts) durante o onboarding da equipe.

---

## Detalhamento por Server

### 1. `filesystem-rw`
- **Package:** `@modelcontextprotocol/server-filesystem`
- **Paths:** `./src`, `./specs`, `./skills`, `./prompts`
- **Tools expostos:** `read_file`, `write_file`, `create_directory`, `list_directory`, `move_file`, `search_files`, `get_file_info`, `delete_file`
- **Resources expostos:** arquivos dos paths acima como URIs `file://`
- **Prompts expostos:** nenhum (server-filesystem não define prompts)
- **Quem consome:** Claude Code (leitura + escrita de código e specs) e GitHub Copilot (leitura de skills para geração guiada)
- **Escopo justificado:** paths de desenvolvimento ativo — o agente precisa criar e editar arquivos para implementar tasks. `./docs/novatech` e `./data/retrieval-corpus` estão **excluídos** deliberadamente (cobertura do server read-only).

### 2. `filesystem-ro`
- **Package:** `@modelcontextprotocol/server-filesystem`
- **Paths:** `./docs/novatech`, `./data/retrieval-corpus`
- **Tools expostos:** `read_file`, `list_directory`, `search_files`, `get_file_info` *(sem `write_file`, `create_directory`, `delete_file` — ausência de paths de escrita garante o isolamento)*
- **Resources expostos:** documentos de negócio e chunks RAG como URIs `file://`
- **Prompts expostos:** nenhum
- **Quem consome:** Claude Code (recuperação de chunks para responder perguntas de domínio, leitura de POL-001/PROC-042/SLA/FAQ)
- **Escopo justificado:** fontes de negócio da NovaTech são a "verdade" do domínio — qualquer escrita aqui corromperia o corpus de referência. O isolamento em server separado torna a auditoria trivial.
- **Nota:** `@modelcontextprotocol/server-filesystem` não possui flag `--read-only` nativa; o isolamento é garantido pela **ausência** de `./src`, `./specs`, `./skills` nos paths deste server. Escrita nestes paths seria um bug de configuração, não um comportamento esperado.

### 3. `git`
- **Package:** `mcp-server-git` (via `uvx`)
- **Args:** `--repository .`
- **Tools expostos:** `git_log`, `git_diff`, `git_status`, `git_show`, `git_blame`, `git_branches`
- **Resources expostos:** commits e diffs como conteúdo legível
- **Prompts expostos:** nenhum
- **Quem consome:** Claude Code (contexto de decisões passadas, rastreamento de mudanças)
- **Escopo justificado:** apenas leitura do histórico — o server não expõe `git_commit`, `git_push` nem `git_checkout`. O repositório `.` é o escopo mínimo (não expõe outros repositórios do sistema).

### 4. `memory`
- **Package:** `@modelcontextprotocol/server-memory`
- **Args:** nenhum (grafo em memória, sem paths de sistema de arquivos)
- **Tools expostos:** `create_entities`, `create_relations`, `add_observations`, `read_graph`, `search_nodes`, `open_nodes`, `delete_entities`, `delete_observations`, `delete_relations`
- **Resources expostos:** grafo de conhecimento como recurso `memory://`
- **Prompts expostos:** nenhum
- **Quem consome:** Claude Code (persistir ADRs implícitos, glossário NovaTech, decisões de design entre sessões)
- **Escopo justificado:** sem acesso ao sistema de arquivos — o grafo existe apenas em memória do processo. Não há risco de exfiltração de arquivos, mas **qualquer processo local com acesso ao server pode ler/escrever o grafo** (ver seção de riscos).

### 5. `everything`
- **Package:** `@modelcontextprotocol/server-everything`
- **Args:** nenhum
- **Tools expostos:** conjunto de tools de demonstração (echo, add, longRunningOperation, sampleLLM, getTinyImage, printEnv)
- **Resources expostos:** recursos de exemplo com diferentes MIME types (texto, binário, URI templates)
- **Prompts expostos:** templates de prompt de exemplo (prompt simples, prompt com args, prompt multi-turn)
- **Quem consome:** equipe de desenvolvimento durante onboarding (aprendizado das primitivas MCP)
- **Escopo justificado:** **não operacional** — incluído exclusivamente para demonstrar que MCP suporta as três primitivas (tools, resources, prompts) em um único server. Pode ser removido do `.mcp/mcp.json` de produção sem impacto funcional.

---

## Mapeamento Visual de Escopos

```
novatech-assistant/
├── src/                  ← filesystem-rw ✏️
├── specs/                ← filesystem-rw ✏️
├── skills/               ← filesystem-rw ✏️
├── prompts/              ← filesystem-rw ✏️
├── docs/
│   ├── novatech/         ← filesystem-ro 👁️  (imutável)
│   └── adr/              (não mapeado — ADRs persistidos via memory server)
├── data/
│   └── retrieval-corpus/ ← filesystem-ro 👁️  (imutável)
├── .git/                 ← git server 📜  (histórico apenas, via mcp-server-git)
└── [raiz]               ← NÃO mapeada em nenhum server
```

> **Pastas não mapeadas intencionalmente:** `.env`, `.github`, `node_modules`, `.git` (objeto de sistema de arquivos), `dist` — nenhum server expõe o diretório raiz (`.`) como escopo de filesystem.

---

## Contexto do Cenário 1

O design do `filesystem-ro` é diretamente derivado do trabalho de RAG local validado no **Cenário 1 (Dev 1.3)**. Naquele protótipo open-source, o Azure AI Search era simulado localmente via busca semântica sobre os documentos de `docs/novatech/` e os chunks pré-indexados de `data/retrieval-corpus/`. O `filesystem-ro` é a tradução dessa abordagem para o protocolo MCP: em vez de uma chamada HTTP ao Azure AI Search, o agente lê os chunks localmente via `read_file` e `list_directory`.

A decisão de **não expor o Azure AI Search real via MCP** — mesmo que fosse tecnicamente viável via um server HTTP MCP personalizado — foi guiada pelo budget de contexto definido na **ADR-0002**: máximo de 5 chunks por query, cada chunk com ≤ 512 tokens, threshold mínimo de score 0.75. Expor o search real via MCP tornaria o controle desse budget dependente de um server externo com latência variável e custos por query. A simulação local via `filesystem-ro` reproduz o comportamento esperado dentro do budget sem introduzir dependências de rede em sessões de desenvolvimento.

Em síntese:

| Elemento | Cenário 1 (Dev 1.3) | Cenário 2 (este projeto) |
|---------|---------------------|--------------------------|
| Fonte de chunks | Azure AI Search (real, HTTP) | `filesystem-ro` via MCP (local) |
| Budget de contexto | ADR-0002: 5 chunks, ≤512 tokens | Mesma regra, aplicada no pipeline `src/functions/query/` |
| Validação | Protótipo open-source (Cenário 1) | Implementação de produção (Cenário 2) |

---

## Riscos Identificados

1. **`filesystem-rw` pode expor `.env` se adicionado inadvertidamente:** Se um dev adicionar `./` ou `./.env` aos paths do server rw, secrets de ambiente seriam acessíveis ao agente. Mitigação: revisar o `.mcp/mcp.json` em code review; adicionar `.env` ao `.gitignore` do server config.

2. **`memory` server sem autenticação:** Qualquer processo local pode ler/escrever o grafo de conhecimento. Em ambiente de dev individual isso é aceitável, mas em ambiente compartilhado (CI, pair programming remoto) representa risco de contaminação de memória. Mitigação: não usar `memory` em pipelines CI; documentar que o grafo é pessoal e não versionado.

3. **`git` server expõe histórico completo:** Commits com secrets acidentais (tokens, senhas) ficariam acessíveis ao agente via `git_show`. Mitigação: garantir que o repositório nunca contenha secrets commitados (pre-commit hook com `gitleaks` ou similar); rotacionar qualquer secret que tenha sido commitado antes de configurar o server.
