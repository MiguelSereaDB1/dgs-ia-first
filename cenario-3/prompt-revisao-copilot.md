Preciso que você audite um arquivo de plano/revisão quanto à COBERTURA dos
problemas encontrados num exercício de revisão de código gerado por IA.

== Passo 1: leia o arquivo ==
Leia: thoughts/shared/plans/002_harness_exercicio_3.2_feedback_review.md
(se o caminho não existir, procure por arquivos com "3.2" e "feedback" em
thoughts/shared/plans/ e thoughts/shared/research/ e me diga qual usou).

== Passo 2: conjunto de referência de problemas ==
Compare o conteúdo do arquivo contra TODOS os problemas abaixo, encontrados na
revisão do módulo de feedback gerado pelo Copilot.

Violações mínimas exigidas:

await request.json() as any — viola no-any e pula a validação.
console.log(...) em vez de pino — viola no-console.
require('@azure/cosmos') dinâmico — viola esm-only.
attendantEmail (PII) sendo logado — segurança/privacidade.
Achados estruturais adicionais:
5. Sem safeParse da entrada (causa-raiz do as any) — viola safe-parse.
6. Sem erro tipado (entrada inválida deveria virar ValidationError → 400).
7. Sem try/catch no I/O do Cosmos (429/rede derrubam a request com 500 cru).
8. CosmosClient instanciado por requisição (deveria ser singleton/lazy;
impede teste sem mock — viola pure-functions).
9. Resposta fraca body: 'OK' (string) em vez de jsonBody estruturado;
request.json() sem try/catch para JSON malformado.
10. @azure/functions/@azure/cosmos ausentes do package.json (nem compila).

== Passo 3: auditoria de cobertura ==
Produza uma tabela: para cada problema (1–10), indique
COBERTO / PARCIAL / NÃO COBERTO,
com a citação textual (trecho + nº de linha aproximado) do arquivo que prova a
cobertura. Se for PARCIAL, explique o que falta. Seja honesto e literal — não
dê crédito por algo só "implícito".

Liste também quaisquer problemas que o ARQUIVO menciona mas que NÃO estão na
minha lista de referência (achados extras que eu deveria considerar).

== Passo 4: saída ==

Se TODOS os 10 estiverem COBERTOS: diga isso claramente e não crie arquivo.
Se houver QUALQUER lacuna (PARCIAL ou NÃO COBERTO): crie o arquivo
thoughts/shared/research/003_gaps_exercicio_3.2.md contendo SOMENTE as
lacunas, estruturado para virar insumo de um novo plano:
uma seção por lacuna, com: descrição do problema, regra/âncora violada,
por que o plano atual não trata, e o que um novo plano precisaria
especificar para resolver (mudança concreta em arquivo/teste).
no topo, um resumo de 3–5 linhas das lacunas.
Ao final, me mostre o caminho do arquivo criado e o resumo.
Não reescreva o plano nem o código nesta tarefa — só audite e registre as lacunas.

Phase 1: Documento de Revisão (entregável central)
Overview
Capturar a revisão humana, a revisão do Claude e a comparação honesta. Arquivo: thoughts/shared/plans/code-review-3.2.md.

Conteúdo mínimo:
Seção A — Revisão humana (ANTES do Claude). O que um dev pega de cara, cada item classificado:

as any → violação AGENTS.md (no-any) + bug (pula validação).
console.log(...) → violação AGENTS.md (no-console).
require('@azure/cosmos') → violação AGENTS.md (esm-only).
attendantEmail logado → segurança/privacidade (PII) + violação AGENTS.md.
Seção B — Revisão do Claude (segunda passada). Acrescenta os achados estruturais: sem safeParse (causa-raiz do as any), sem erro tipado, sem try/catch no I/O do Cosmos, CosmosClient por requisição, resposta 'OK' não estruturada, deps ausentes do package.json.

Seção C — Comparação honesta. Tabela do que cada revisão pegou; registrar honestamente o que o humano não pegou de primeira (ex.: Cosmos por-request, deps ausentes) — o ponto pedagógico é a fronteira humano × IA, não fingir lista humana completa.

Success Criteria:
Manual:
 ≥ 4 violações mínimas presentes e classificadas.
 Achados adicionais reais (reproduzíveis), não inventados.
 Comparação honesta (registra o que o humano não pegou de primeira).
ao executar as correções de fase atualize o plano thoughts\shared\plans\002_harness_exercicio_3.2_feedback_review.md marcando [ ] com um x
