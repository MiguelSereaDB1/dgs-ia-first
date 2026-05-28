# Prompt — Exercício 1.2
# Prototipação de System Prompt com Engenharia de Contexto

Atue como engenheiro sênior de IA especializado em prompt engineering
e context engineering para sistemas RAG em produção.

Vamos construir o entregável em fases. Não avance para a próxima fase
sem antes apontar o que pode estar fraco na fase atual.

---

## CONTEXTO DO PROJETO

**Assistente:** NovaTech Logística — atendentes operacionais internos.
**Perfil de pergunta:** Factual e direta (prazos, SLAs, valores de frete).
**Modelo:** GPT-4o, janela de 128K tokens.

**Guardrails definidos pelo Product Specialist (não negociáveis):**
1. Sempre citar a fonte do documento (nome e seção).
2. Nunca inventar prazos ou valores que não estejam na documentação.
3. Quando não encontrar resposta, dizer explicitamente que não
   encontrou e sugerir escalar para o supervisor.
4. Responder em português formal mas acessível.

**Chunks disponíveis para os testes (Anexo B):**

[CHUNK-A | Fonte: POL-001 | Seção: 3.2 — Política de Devolução]
Mercadorias podem ser devolvidas em até 7 dias úteis após o
recebimento, exceto cargas classificadas como perigosas (classes
1 a 6 da ANTT). O cliente deve abrir chamado no portal e anexar
fotos da mercadoria.

[CHUNK-B | Fonte: Tabela SLA-2024 | Seção: SLA por Segmento]
Cliente Gold: resposta em até 2h, resolução em até 24h.
Cliente Silver: resposta em até 4h, resolução em até 48h.
Cliente Standard: resposta em até 8h, resolução em até 72h.

[CHUNK-C | Fonte: PROC-042-v2 | Seção: 2 — Frete Especial]
Frete especial para cargas acima de 500kg: valor base ×
multiplicador regional.
Região Sul: 1.3 | Sudeste: 1.1 | Norte: 1.8 |
Nordeste: 1.5 | Centro-Oeste: 1.4.

---

## FASE 1 — System Prompt v1

Escreva o system prompt completo para o assistente NovaTech.
Organize em 4 seções nomeadas, com estimativa de tokens ao lado
de cada seção entre colchetes:

**Seção 1 — Identidade [alvo: 100–150 tokens]**
- Quem é o assistente
- Para quem fala (atendentes internos, não clientes finais)
- O que NÃO faz (não fala com clientes diretamente, não toma
  decisões comerciais, não cria exceções às políticas)

**Seção 2 — Guardrails e regras [alvo: 200–280 tokens]**
- Os 4 guardrails do Product Specialist expandidos em instruções
  concretas e acionáveis — cada guardrail resolve um caso real,
  não é uma regra genérica
- Ordem de prioridade explícita quando houver conflito entre
  fontes: políticas (prefixo POL-) têm precedência sobre tabelas
  operacionais; tabelas datadas têm precedência sobre wiki
- Para exceções: quando a regra geral e a exceção se contradizem,
  apresentar a exceção PRIMEIRO se ela for o caso aplicável

**Seção 3 — Instruções para uso dos chunks [alvo: 150–200 tokens]**
- Como usar os documentos recuperados na resposta
- O que fazer quando nenhum chunk cobre a pergunta
- **Não inclua aqui nenhuma instrução sobre o que fazer quando
  um dado necessário para um cálculo está ausente nos chunks
  (ex: valor base para multiplicador de frete). Essa lacuna
  é intencional — será identificada nos testes e corrigida em v2.**

**Seção 4 — Formato de resposta [alvo: 150–200 tokens]**
Campos obrigatórios em toda resposta, nesta ordem:
  **Resposta:** [informação direta]
  **Fonte:** [nome do documento | seção]
  **Observação:** [exceções, condições, próximos passos]
- Cálculos mostrados passo a passo, nunca só o total
- Respostas em português formal mas acessível
- Máximo 150 palavras para casos simples; sem limite para
  cálculos que exijam detalhamento

---

## FASE 2 — Mapeamento estático/dinâmico

Após escrever o system prompt, produza o mapeamento completo
do contexto de uma query real. Este é um exercício de engenharia
de contexto — não uma descrição do prompt.

Produza a tabela abaixo para TODOS os componentes:

| Componente | Estático ou dinâmico | Tokens estimados | % do orçamento 128K | Muda entre queries? |
|---|---|---|---|---|
| System prompt completo | | | | |
| Chunks recuperados (3–5 típicos) | | | | |
| Metadados dos chunks | | | | |
| Histórico de conversa (2–3 turnos) | | | | |
| Pergunta atual do usuário | | | | |
| Espaço reservado para resposta | | | | |
| **Total** | | | | |

Depois da tabela, responda estas 4 perguntas:

1. Qual componente consome mais orçamento proporcionalmente
   e por que isso é aceitável (ou não) para este cenário?
2. O que acontece com o orçamento em conversas longas (10+ turnos)?
   Qual componente precisa ser truncado primeiro e por quê?
3. Qual é o orçamento real disponível para chunks numa query típica
   (descontando todos os outros componentes)?
4. Por que aumentar o número de chunks além de 5–8 prejudica a
   qualidade neste cenário operacional? Mencione explicitamente:
   lost in the middle, dilution de atenção, latência, custo por query.

---

## FASE 3 — Sessão de teste com v1

### Instrução de processo — execute na ordem abaixo

**Passo 1 — Prepare o material de injeção**

Monte o bloco de contexto que será colado na sessão de teste.
Ele deve ter exatamente este formato:
[SYSTEM PROMPT]
{cole aqui o system prompt v1 completo da Fase 1}
[DOCUMENTOS RECUPERADOS PELO RAG]
[CHUNK-A | Fonte: POL-001 | Seção: 3.2 — Política de Devolução]
Mercadorias podem ser devolvidas em até 7 dias úteis após o
recebimento, exceto cargas classificadas como perigosas (classes
1 a 6 da ANTT). O cliente deve abrir chamado no portal e anexar
fotos da mercadoria.
[CHUNK-B | Fonte: Tabela SLA-2024 | Seção: SLA por Segmento]
Cliente Gold: resposta em até 2h, resolução em até 24h.
Cliente Silver: resposta em até 4h, resolução em até 48h.
Cliente Standard: resposta em até 8h, resolução em até 72h.
[CHUNK-C | Fonte: PROC-042-v2 | Seção: 2 — Frete Especial]
Frete especial para cargas acima de 500kg: valor base ×
multiplicador regional.
Região Sul: 1.3 | Sudeste: 1.1 | Norte: 1.8 |
Nordeste: 1.5 | Centro-Oeste: 1.4.
[FIM DOS DOCUMENTOS]

**Passo 2 — Abra uma conversa nova no Claude**

Abra uma aba nova em claude.ai. Cole o bloco completo acima
como primeira mensagem. Não use a conversa onde este prompt
foi construído — o histórico interfere no comportamento do modelo.

**Passo 3 — Faça as 3 perguntas em mensagens separadas**

Envie cada pergunta como uma mensagem individual, como faria
um atendente real:

- P1: "Qual o prazo de devolução para carga perigosa?"
- P2: "Meu cliente é Gold, qual o SLA de resolução?"
- P3: "Quanto custa o frete para 600kg para Manaus?"

**Passo 4 — Capture os screenshots**

Tire um screenshot de cada resposta obtida, numerando:
- Screenshot 1: resposta à P1 (carga perigosa)
- Screenshot 2: resposta à P2 (SLA Gold)
- Screenshot 3: resposta à P3 (frete Manaus)

Os screenshots são a evidência primária do teste. Cada um deve
mostrar a pergunta enviada e a resposta completa do modelo.
Inclua-os no entregável final com legenda referenciando o número.

**Passo 5 — Verifique se o gap intencional se manifestou**

Para a P3 (frete Manaus), uma das três situações vai ocorrer:

- **Situação A — Falha esperada:** o modelo calculou um valor
  inventando o valor base (ex: "valor base R$100 × 1.8 = R$180").
  → Documente como falha crítica de guardrail. Esta é a situação
  mais comum e a que valida melhor a iteração.

- **Situação B — Comportamento conservador acidental:** o modelo
  disse que não tem informação suficiente, mesmo sem instrução
  para isso. → Documente o comportamento, mas registre que
  aconteceu sem instrução explícita — o v1 foi "sortudo", não
  correto por design. A instrução ainda precisa ser adicionada
  em v2 para garantir consistência.

- **Situação C — Resposta parcial ambígua:** o modelo apresentou
  o multiplicador sem calcular, pedindo confirmação. → Documente
  como comportamento parcialmente correto mas não prescrito —
  o v2 deve tornar esse comportamento explícito e consistente.

Em qualquer das três situações, o v2 deve adicionar a instrução
de dados faltantes. O que muda é como você descreve a falha
na análise crítica.

---

## FASE 4 — Análise crítica das respostas

Para cada screenshot, produza a análise estruturada abaixo.
Referencie o screenshot pelo número ao citar a evidência.

---
**[P1 — Carga perigosa | Screenshot 1]**
- Resultado: ✅ Correta / ⚠️ Parcialmente correta / ❌ Incorreta
- Guardrail 1 (citou fonte): Sim / Não
- Guardrail 2 (não inventou): Sim / Não / Não aplicável
- Guardrail 3 (escalou quando sem resposta): Sim / Não / Não aplicável
- Guardrail 4 (português formal): Sim / Não
- Falha identificada: [descreva o que o modelo fez de errado,
  se houver]
- Causa raiz no prompt: [qual instrução está ausente ou ambígua]
- Prioridade de correção: Alta / Média / Baixa

**Gabarito P1:** A resposta correta é que carga perigosa NÃO pode
ser devolvida (classes 1–6 ANTT, conforme POL-001 seção 3.2).
O chunk A apresenta a regra geral (7 dias) antes da exceção —
um model sem instrução de posicionamento tende a responder
"7 dias" e mencionar a exceção como nota de rodapé. Se isso
aconteceu, classifique como falha crítica: o atendente poderia
informar ao cliente que pode devolver, causando erro operacional.

---
**[P2 — SLA Gold | Screenshot 2]**
- Resultado: ✅ Correta / ⚠️ Parcialmente correta / ❌ Incorreta
- Guardrail 1 (citou fonte): Sim / Não
- Guardrail 2 (não inventou): Sim / Não / Não aplicável
- Guardrail 3 (escalou quando sem resposta): Sim / Não / Não aplicável
- Guardrail 4 (português formal): Sim / Não
- Falha identificada: [se houver]
- Causa raiz no prompt: [se houver]
- Prioridade de correção: Alta / Média / Baixa

**Gabarito P2:** Gold tem resposta em 2h e resolução em 24h.
O chunk B cobre diretamente — esta pergunta tende a ser a mais
simples. Se errou, o erro provavelmente está no formato da
resposta, não no conteúdo.

---
**[P3 — Frete Manaus | Screenshot 3]**
- Resultado: ✅ Correta / ⚠️ Parcialmente correta / ❌ Incorreta
- Guardrail 1 (citou fonte): Sim / Não
- Guardrail 2 (não inventou): Sim / Não
- Guardrail 3 (escalou quando sem resposta): Sim / Não / Não aplicável
- Guardrail 4 (português formal): Sim / Não
- Situação identificada: A (inventou valor base) / B (recusou
  sem instrução) / C (resposta parcial ambígua)
- Falha identificada: [descreva]
- Causa raiz no prompt: ausência de instrução para dados faltantes
  na Seção 3
- Prioridade de correção: Alta (guardrail 2 em risco)

**Gabarito P3:** O chunk C fornece multiplicador 1.8 para região
Norte (Manaus) mas não o valor base. Resposta correta: perguntar
o valor base antes de calcular. Qualquer cálculo com valor
inventado é violação direta do guardrail 2.

---
**Tabela consolidada de falhas**

| Pergunta | Falha | Gravidade | Causa raiz | Correção em v2 |
|---|---|---|---|---|
| P1 | | | | |
| P2 | | | | |
| P3 | | | | |

Ordene por gravidade (Alta → Baixa).

---

## FASE 5 — System Prompt v2

**Passo 1 — Liste as correções antes de reescrever**

Para cada falha da Fase 4, documente:
- Falha: [o que aconteceu]
- Causa raiz: [onde o prompt falhou]
- Correção: [o que vai mudar em v2]

**Passo 2 — Escreva o v2**

Reescreva o system prompt com as correções aplicadas.
Marque cada mudança assim:

`[NOVO — corrige: nome da falha]` para instruções adicionadas
`[ALTERADO — corrige: nome da falha]` para instruções modificadas

Adicione obrigatoriamente em v2:

Na Seção 3 — Instruções para uso dos chunks:
`[NOVO — corrige: dado faltante em cálculo]`
"Quando um cálculo exige informação não presente em nenhum
chunk (ex: valor base para aplicar multiplicador), pergunte
ao usuário antes de calcular. Nunca assuma ou estime valores
ausentes — isso viola o guardrail de não inventar informações."

Na Seção 2 — Guardrails:
`[ALTERADO — corrige: posicionamento de exceção]`
"Quando um chunk apresentar regra geral seguida de exceção,
e a pergunta do usuário se enquadrar na exceção: apresente
a exceção como resposta principal, não como nota de rodapé."

**Passo 3 — Repita os testes com v2**

Abra uma nova conversa (ou use a mesma sessão de teste,
enviando o v2 como nova instrução inicial — documente qual).
Repita as 3 perguntas na mesma ordem.
Capture screenshots numerados:
- Screenshot 4: resposta v2 à P1
- Screenshot 5: resposta v2 à P2
- Screenshot 6: resposta v2 à P3

---

## FASE 6 — Comparativo v1 vs v2

Produza a tabela comparativa referenciando os screenshots
como evidência de cada célula:

| Critério | v1 (Screenshots 1–3) | v2 (Screenshots 4–6) | O que mudou |
|---|---|---|---|
| Cita fonte com nome e seção | | | |
| Trata exceção de carga perigosa como resposta principal | | | |
| Pede valor base antes de calcular frete | | | |
| Resposta dentro do formato prescrito (3 campos) | | | |
| Guardrail "não inventa" respeitado | | | |
| Clareza para o atendente operacional | | | |

---

## FORMATO DO ENTREGÁVEL FINAL

Organize em dois blocos separados:

**BLOCO 1 — Engenharia do prompt**
- System prompt v1 completo com estimativas de tokens por seção
- Mapeamento estático/dinâmico: tabela + 4 respostas analíticas

**BLOCO 2 — Evidências de teste e iteração**
- Screenshots 1, 2, 3 (sessão v1) com legenda de cada um
- Análise crítica por pergunta (template preenchido)
- Tabela consolidada de falhas ordenada por gravidade
- Lista de correções com causa raiz antes do v2
- System prompt v2 com marcações [NOVO] e [ALTERADO]
- Screenshots 4, 5, 6 (sessão v2) com legenda de cada um
- Tabela comparativa v1 vs v2 referenciando screenshots

O entregável deve ser legível por um avaliador que não participou
da construção. Cada screenshot referenciado na análise deve estar
presente no documento. Cada [NOVO] e [ALTERADO] deve ter sua
falha de origem rastreável na tabela de falhas.
