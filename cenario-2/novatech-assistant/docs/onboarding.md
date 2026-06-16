# Onboarding — Como iniciar uma sessão de dev com o Copilot

1. Use `.mcp.json` (raiz) como fonte de verdade dos servidores MCP do projeto. `.mcp/mcp.example.json` é um exemplo/variante Windows (`npx.cmd`).
2. No VS Code, abra o painel MCP da extensao em uso e carregue a configuracao do workspace apontando para `.mcp.json` (raiz).
3. Verifique que os MCP servers estão ativos (`/mcp` no Claude Code, quando aplicavel) — `filesystem-rw`, `filesystem-ro` e `memory` são obrigatórios para sessões de dev; `git` requer `uvx` instalado (`uvx --version`).
4. Leia `AGENTS.md` antes de pedir ao agente para gerar código — ele define o que é proibido (`no-any`, `no-console`) e o context budget (ADR-0002: 5 chunks, ≤512 tokens).
5. Para criar endpoints: ative a skill `create-rag-endpoint` referenciando `skills/artifact/create-rag-endpoint.md` no prompt.
6. Para criar testes: ative a skill `testing-patterns` referenciando `skills/domain/testing-patterns.md` no prompt.
7. Antes de abrir um PR: rode `npm test && tsc --noEmit && npm run lint` — os três devem passar sem erros.
