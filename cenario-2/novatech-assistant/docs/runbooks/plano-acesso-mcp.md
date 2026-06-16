# Plano para tornar MCP acessivel no projeto

Data: 2026-06-11
Status: aplicado (parcial, com pendencia de validacao no painel MCP do VS Code)

## Diagnostico rapido

- Arquivo de configuracao presente: .mcp.json (raiz; fonte canonica). .mcp/mcp.example.json e exemplo/variante Windows (npx.cmd).
- Servidores configurados: filesystem-rw, filesystem-ro, git, memory, everything
- Binarios locais disponiveis: npx e uvx
- Validacao de inicializacao local concluida:
  - server-filesystem iniciou em stdio
  - server-memory iniciou em stdio
  - server-everything iniciou em stdio
  - mcp-server-git respondeu ao help

Conclusao: os servidores MCP estao executaveis localmente. O bloqueio atual e de integracao do cliente de chat/agente com a configuracao MCP do workspace.

## Objetivo

Permitir que o agente no VS Code use os MCP servers definidos em .mcp.json (raiz) durante sessoes de desenvolvimento.

## Execucao realizada em 2026-06-11

- Fonte de verdade mantida em .mcp.json (raiz).
- Compatibilidade Windows: a config canonica .mcp.json (raiz) usa cmd /c npx (variante evidenciada como funcional). A variante npx.cmd esta documentada em .mcp/mcp.example.json para clientes que prefiram esse comando.
- Espelhamento opcional para cliente Claude aplicado em .claude/settings.json.
- Escopo minimo e seguranca preservados:
  - filesystem-rw: src, specs, skills, prompts.
  - filesystem-ro: docs/novatech e data/retrieval-corpus.
  - Sem mapeamento da raiz e sem .env.
- Evidencia existente mantida em evidence/2.1-mcp-run.md e screenshots em evidence/screenshots/.

## Pendencia manual (cliente VS Code)

- Abrir o painel de MCP no VS Code e carregar .mcp.json (raiz) como configuracao do workspace.
- Confirmar status conectado para os servidores obrigatorios (filesystem-rw, filesystem-ro, git, memory).
- Executar ao menos um tool call por servidor no painel e anexar screenshot adicional, se necessario.

## Plano de execucao

1. Padronizar arquivo de entrada MCP por cliente
- Manter .mcp.json (raiz) como fonte da verdade do projeto.
- Opcional: duplicar para .claude/settings.json apenas se o cliente Claude exigir este caminho.

2. Verificar descoberta de MCP no VS Code
- Abrir o painel de MCP no VS Code (gerenciador de servidores MCP da extensao em uso).
- Confirmar se ha opcao de carregar configuracao a partir do workspace.
- Selecionar o arquivo .mcp.json (raiz).

3. Ajustar comandos para compatibilidade Windows
- Se houver falha de spawn no cliente, trocar para comando explicito npx.cmd em vez de cmd /c npx.
- Para git, manter uvx com mcp-server-git --repository .

4. Definir escopo minimo e seguranca
- filesystem-rw apenas com src, specs, skills e prompts.
- filesystem-ro apenas com docs/novatech e data/retrieval-corpus.
- Nao mapear raiz do repositorio e nao incluir .env.

5. Validacao funcional (smoke test)
- filesystem-ro: listar docs/novatech e ler POL-001.
- filesystem-rw: ler um arquivo em src e criar arquivo temporario em specs.
- git: executar log curto de commits.
- memory: criar e ler uma entidade de teste.

6. Evidencia e checklist
- Registrar resultados em evidence/2.1-mcp-run.md com data e outputs.
- Capturar screenshots do painel MCP com status conectado.

## Criterios de pronto

- Todos os servidores obrigatorios visiveis e conectados no cliente.
- Pelo menos um tool call bem sucedido por servidor obrigatorio.
- Sem acesso indevido fora dos paths definidos.

## Plano B

Se o cliente atual nao suportar MCP de workspace:
- Executar MCP via cliente que suporte nativamente (Claude Code com /mcp).
- Manter Copilot no modo tools nativos para codigo.
- Registrar limitacao no onboarding e abrir tarefa para adocao do cliente com suporte MCP.
