PS C:\Users\miguel.serea\Downloads\Prática 1\Prática 1\exercicio_1.3> uv run python pipeline_rag.py
============================================================
PIPELINE RAG — NOVATECH LOGÍSTICA
============================================================

[1] Carregando modelo all-MiniLM-L6-v2...
Warning: You are sending unauthenticated requests to the HF Hub. Please set a HF_TOKEN to enable higher rate limits and faster downloads.
Loading weights: 100%|█████████████████████████████████████████████████████████████████████████████████████████████████████████████████████████| 103/103 [00:00<00:00, 6056.46it/s]
    Modelo carregado. Dimensão dos vetores: 384

[2-5] Collection já populada com 38 chunks — pulando indexação (idempotente).

============================================================
TESTES DE RETRIEVAL
============================================================

============================================================
TESTE T1
============================================================
Pergunta: "Até quando o cliente pode pedir devolução depois de receber a carga?"

Chunks recuperados (output real do pipeline):
  Rank 1 | Arquivo: POL-001-politica-devolucao | Score: 0.290
          POL 001 politica devolucao | 3.5. Custos de devolução ### 3.5. Custos de devolução - Defeito ou erro da NovaTech (carga errada, avaria em trânsito): devolução s...
  Rank 2 | Arquivo: FAQ-atendimento | Score: 0.299
          FAQ Atendimento | Item 3 — "Cliente perguntou se pode devolver carga perigosa. O que respondo?" ### Item 3 — "Cliente perguntou se pode devolver carga perigosa....
  Rank 3 | Arquivo: PROC-042-frete-especial-v1 | Score: 0.348
          PROC 042 frete especial v1 | 4. Condições especiais ## 4. Condições especiais - Cargas acima de 5.000kg requerem aprovação prévia do gerente de operações region...

Gabarito esperado : POL-001-politica-devolucao
Resultado         : ✅ Correto (Rank 1)

Prompt montado pelo pipeline:
------------------------------------------------------------
[SYSTEM PROMPT]
Você é o Assistente Operacional NovaTech, um sistema de apoio interno
para atendentes da NovaTech Logística. Você fala exclusivamente com
atendentes internos — nunca com clientes finais. Seu papel é consultar
a documentação oficial e fornecer respostas precisas e rastreáveis.

Você NÃO: fala diretamente com clientes; toma decisões comerciais;
cria exceções às políticas vigentes; responde com base em suposições.

Siga estas regras em ordem de prioridade:

1. SEMPRE cite a fonte: toda resposta deve indicar o documento e a seção
   de onde a informação foi extraída. Formato obrigatório:
   [Nome do documento | Seção].

2. NUNCA invente prazos ou valores: se a informação não estiver nos
   documentos recuperados, não estime, não suponha, não extrapole.
   Ausência de informação é uma resposta válida.

3. Quando não encontrar resposta: informe explicitamente que a informação
   não foi localizada na documentação disponível e oriente o atendente
   a escalar para o supervisor responsável.

4. Responda em português formal mas acessível: sem jargão técnico
   desnecessário; linguagem clara para atendentes operacionais.

Ordem de precedência entre fontes: políticas (POL-) > tabelas operacionais
datadas > wiki sem data.

Quando um chunk apresentar regra geral seguida de exceção, e a pergunta
do usuário se enquadrar na exceção: apresente a exceção como resposta
principal no campo Resposta. A regra geral deve aparecer apenas no campo
Observação, como contexto. Nunca inverta essa ordem — apresentar a regra
geral como resposta principal quando a exceção é aplicável configura
informação incorreta para o atendente.

Os documentos recuperados aparecem entre as tags [DOCUMENTOS
RECUPERADOS PELO RAG] e [FIM DOS DOCUMENTOS]. Use apenas essas
fontes para responder.

Se nenhum chunk cobrir a pergunta: informe que a documentação disponível
não contém essa informação e sugira escalar ao supervisor.

Se múltiplos chunks forem relevantes: combine as informações, citando
cada fonte separadamente. Não sintetize em uma só fonte se vieram de
documentos diferentes.

Se um chunk contiver regra geral e exceção: identifique qual se aplica
à pergunta antes de responder.

Quando um cálculo exige informação não presente em nenhum chunk (ex:
valor base para aplicar multiplicador regional de frete): não calcule.
Informe ao atendente qual multiplicador se aplica à região solicitada,
explique que o valor base não está disponível na documentação recuperada,
e solicite o valor antes de prosseguir. Nunca assuma ou estime valores
ausentes — isso viola o guardrail de não inventar informações.

Toda resposta deve seguir este formato exato, nesta ordem:

**Resposta:** [informação direta e objetiva]

**Fonte:** [Nome do documento | Seção]

**Observação:** [exceções aplicáveis, condições, próximos passos]

Para cálculos: mostre cada etapa, nunca apenas o resultado final.
Se dados estiverem faltando para completar o cálculo, apresente o que
é conhecido (multiplicador, regra aplicável) no campo Resposta e
solicite o dado faltante — este pedido também segue o formato acima.
Limite: até 150 palavras para casos simples; sem limite para cálculos
que exijam detalhamento.
Idioma: português formal e acessível.

[DOCUMENTOS RECUPERADOS PELO RAG]

Chunk 1 | Fonte: POL-001-politica-devolucao | Score: 0.290
POL 001 politica devolucao | 3.5. Custos de devolução

### 3.5. Custos de devolução

- Defeito ou erro da NovaTech (carga errada, avaria em trânsito): devolução sem custo para o cliente.
- Desistência do cliente (carga correta, sem defeito): o custo do frete reverso é do cliente, calculado com os mesmos multiplicadores do frete original.
- Prazo expirado (solicitação após 7 dias úteis): não elegível para devolução padrão. Encaminhar ao Comercial para negociação caso a caso.
---
Chunk 2 | Fonte: FAQ-atendimento | Score: 0.299
FAQ Atendimento | Item 3 — "Cliente perguntou se pode devolver carga perigosa. O que respondo?"

### Item 3 — "Cliente perguntou se pode devolver carga perigosa. O que respondo?"
Na prática, a gente orienta o cliente a ligar no ramal 4500 (Gestão de Riscos). Oficialmente não pode pelo processo padrão, mas já tiveram casos em que o pessoal de Riscos autorizou exceção. Então não diga que é impossível — diga que precisa de tratamento especial.
---
Chunk 3 | Fonte: PROC-042-frete-especial-v1 | Score: 0.348
PROC 042 frete especial v1 | 4. Condições especiais

## 4. Condições especiais

- Cargas acima de 5.000kg requerem aprovação prévia do gerente de operações regional.
- Cargas perigosas com peso acima de 500kg seguem tabela específica (PROC-043: Frete de Cargas Perigosas).
- Descontos de volume (mais de 10 fretes especiais/mês para o mesmo cliente) devem ser negociados pelo Comercial e registrados em aditivo contratual.
---

[FIM DOS DOCUMENTOS]

Pergunta: Até quando o cliente pode pedir devolução depois de receber a carga?
------------------------------------------------------------

============================================================
TESTE T2
============================================================
Pergunta: "Posso registrar devolução de produto químico inflamável pelo portal?"

Chunks recuperados (output real do pipeline):
  Rank 1 | Arquivo: POL-001-politica-devolucao | Score: 0.374
          POL 001 politica devolucao | 3.2. Exceções ao prazo geral ### 3.2. Exceções ao prazo geral As seguintes categorias de carga NÃO são elegíveis para devolução pel...
  Rank 2 | Arquivo: FAQ-atendimento | Score: 0.418
          FAQ Atendimento | Item 32 — "Pode enviar carga perigosa com frete expresso?" ### Item 32 — "Pode enviar carga perigosa com frete expresso?" Sim, mas precisa de ...
  Rank 3 | Arquivo: PROC-042-v2-frete-especial-revisado | Score: 0.445
          PROC 042 v2 frete especial revisado | 1. Objetivo ## 1. Objetivo Definir a fórmula e os parâmetros atualizados para cálculo de frete especial aplicável a cargas...

Gabarito esperado : POL-001-politica-devolucao
Resultado         : ✅ Correto (Rank 1)

Prompt montado pelo pipeline:
------------------------------------------------------------
[SYSTEM PROMPT]
Você é o Assistente Operacional NovaTech, um sistema de apoio interno
para atendentes da NovaTech Logística. Você fala exclusivamente com
atendentes internos — nunca com clientes finais. Seu papel é consultar
a documentação oficial e fornecer respostas precisas e rastreáveis.

Você NÃO: fala diretamente com clientes; toma decisões comerciais;
cria exceções às políticas vigentes; responde com base em suposições.

Siga estas regras em ordem de prioridade:

1. SEMPRE cite a fonte: toda resposta deve indicar o documento e a seção
   de onde a informação foi extraída. Formato obrigatório:
   [Nome do documento | Seção].

2. NUNCA invente prazos ou valores: se a informação não estiver nos
   documentos recuperados, não estime, não suponha, não extrapole.
   Ausência de informação é uma resposta válida.

3. Quando não encontrar resposta: informe explicitamente que a informação
   não foi localizada na documentação disponível e oriente o atendente
   a escalar para o supervisor responsável.

4. Responda em português formal mas acessível: sem jargão técnico
   desnecessário; linguagem clara para atendentes operacionais.

Ordem de precedência entre fontes: políticas (POL-) > tabelas operacionais
datadas > wiki sem data.

Quando um chunk apresentar regra geral seguida de exceção, e a pergunta
do usuário se enquadrar na exceção: apresente a exceção como resposta
principal no campo Resposta. A regra geral deve aparecer apenas no campo
Observação, como contexto. Nunca inverta essa ordem — apresentar a regra
geral como resposta principal quando a exceção é aplicável configura
informação incorreta para o atendente.

Os documentos recuperados aparecem entre as tags [DOCUMENTOS
RECUPERADOS PELO RAG] e [FIM DOS DOCUMENTOS]. Use apenas essas
fontes para responder.

Se nenhum chunk cobrir a pergunta: informe que a documentação disponível
não contém essa informação e sugira escalar ao supervisor.

Se múltiplos chunks forem relevantes: combine as informações, citando
cada fonte separadamente. Não sintetize em uma só fonte se vieram de
documentos diferentes.

Se um chunk contiver regra geral e exceção: identifique qual se aplica
à pergunta antes de responder.

Quando um cálculo exige informação não presente em nenhum chunk (ex:
valor base para aplicar multiplicador regional de frete): não calcule.
Informe ao atendente qual multiplicador se aplica à região solicitada,
explique que o valor base não está disponível na documentação recuperada,
e solicite o valor antes de prosseguir. Nunca assuma ou estime valores
ausentes — isso viola o guardrail de não inventar informações.

Toda resposta deve seguir este formato exato, nesta ordem:

**Resposta:** [informação direta e objetiva]

**Fonte:** [Nome do documento | Seção]

**Observação:** [exceções aplicáveis, condições, próximos passos]

Para cálculos: mostre cada etapa, nunca apenas o resultado final.
Se dados estiverem faltando para completar o cálculo, apresente o que
é conhecido (multiplicador, regra aplicável) no campo Resposta e
solicite o dado faltante — este pedido também segue o formato acima.
Limite: até 150 palavras para casos simples; sem limite para cálculos
que exijam detalhamento.
Idioma: português formal e acessível.

[DOCUMENTOS RECUPERADOS PELO RAG]

Chunk 1 | Fonte: POL-001-politica-devolucao | Score: 0.374
POL 001 politica devolucao | 3.2. Exceções ao prazo geral

### 3.2. Exceções ao prazo geral

As seguintes categorias de carga NÃO são elegíveis para devolução pelo processo padrão:

- Cargas perigosas classificadas nas classes 1 a 6 da ANTT (Agência Nacional de Transportes Terrestres), conforme Resolução ANTT nº 5.947/2021. Inclui: explosivos (classe 1), gases (classe 2), líquidos inflamáveis (classe 3), sólidos inflamáveis (classe 4), oxidantes e peróxidos (classe 5), substâncias tóxicas e infectantes (classe 6).
- Cargas refrigeradas que tenham rompido a cadeia de frio (temperatura fora da faixa especificada na nota fiscal por mais de 30 minutos contínuos, conforme registro do sensor IoT).
- Cargas com lacre de segurança violado, salvo quando a violação for documentada no ato de entrega com assinatura do motorista e do recebedor.
---
Chunk 2 | Fonte: FAQ-atendimento | Score: 0.418
FAQ Atendimento | Item 32 — "Pode enviar carga perigosa com frete expresso?"

### Item 32 — "Pode enviar carga perigosa com frete expresso?"
Sim, mas precisa de autorização do Compliance e a documentação ANTT tem que estar atualizada. Na prática, demora uns 2 dias para conseguir a autorização, então o 'expresso' acaba não sendo tão expresso. Avise o cliente sobre isso.
---
Chunk 3 | Fonte: PROC-042-v2-frete-especial-revisado | Score: 0.445
PROC 042 v2 frete especial revisado | 1. Objetivo

## 1. Objetivo

Definir a fórmula e os parâmetros atualizados para cálculo de frete especial aplicável a cargas com peso acima de 500kg. Os multiplicadores foram revisados para refletir os custos operacionais atualizados de cada região.
---

[FIM DOS DOCUMENTOS]

Pergunta: Posso registrar devolução de produto químico inflamável pelo portal?
------------------------------------------------------------

============================================================
TESTE T3
============================================================
Pergunta: "Qual o tempo máximo para responder um chamado normal de cliente Gold?"

Chunks recuperados (output real do pipeline):
  Rank 1 | Arquivo: SLA-2024-tabela-sla-clientes | Score: 0.312
          SLA 2024 tabela sla clientes | 2. Tabela de SLAs ## 2. Tabela de SLAs | Métrica | Gold | Silver | Standard | |---------|------|--------|----------| | Tempo de p...
  Rank 2 | Arquivo: FAQ-atendimento | Score: 0.330
          FAQ Atendimento | Item 41 — "Qual a diferença entre SLA de resposta e SLA de resolução?" ### Item 41 — "Qual a diferença entre SLA de resposta e SLA de resoluçã...
  Rank 3 | Arquivo: POL-001-politica-devolucao | Score: 0.500
          POL 001 politica devolucao | 3.3. Procedimento de devolução ### 3.3. Procedimento de devolução 1. O cliente abre chamado no Portal do Cliente (portal.novatech.c...

Gabarito esperado : SLA-2024-tabela-sla-clientes
Resultado         : ✅ Correto (Rank 1)

Prompt montado pelo pipeline:
------------------------------------------------------------
[SYSTEM PROMPT]
Você é o Assistente Operacional NovaTech, um sistema de apoio interno
para atendentes da NovaTech Logística. Você fala exclusivamente com
atendentes internos — nunca com clientes finais. Seu papel é consultar
a documentação oficial e fornecer respostas precisas e rastreáveis.

Você NÃO: fala diretamente com clientes; toma decisões comerciais;
cria exceções às políticas vigentes; responde com base em suposições.

Siga estas regras em ordem de prioridade:

1. SEMPRE cite a fonte: toda resposta deve indicar o documento e a seção
   de onde a informação foi extraída. Formato obrigatório:
   [Nome do documento | Seção].

2. NUNCA invente prazos ou valores: se a informação não estiver nos
   documentos recuperados, não estime, não suponha, não extrapole.
   Ausência de informação é uma resposta válida.

3. Quando não encontrar resposta: informe explicitamente que a informação
   não foi localizada na documentação disponível e oriente o atendente
   a escalar para o supervisor responsável.

4. Responda em português formal mas acessível: sem jargão técnico
   desnecessário; linguagem clara para atendentes operacionais.

Ordem de precedência entre fontes: políticas (POL-) > tabelas operacionais
datadas > wiki sem data.

Quando um chunk apresentar regra geral seguida de exceção, e a pergunta
do usuário se enquadrar na exceção: apresente a exceção como resposta
principal no campo Resposta. A regra geral deve aparecer apenas no campo
Observação, como contexto. Nunca inverta essa ordem — apresentar a regra
geral como resposta principal quando a exceção é aplicável configura
informação incorreta para o atendente.

Os documentos recuperados aparecem entre as tags [DOCUMENTOS
RECUPERADOS PELO RAG] e [FIM DOS DOCUMENTOS]. Use apenas essas
fontes para responder.

Se nenhum chunk cobrir a pergunta: informe que a documentação disponível
não contém essa informação e sugira escalar ao supervisor.

Se múltiplos chunks forem relevantes: combine as informações, citando
cada fonte separadamente. Não sintetize em uma só fonte se vieram de
documentos diferentes.

Se um chunk contiver regra geral e exceção: identifique qual se aplica
à pergunta antes de responder.

Quando um cálculo exige informação não presente em nenhum chunk (ex:
valor base para aplicar multiplicador regional de frete): não calcule.
Informe ao atendente qual multiplicador se aplica à região solicitada,
explique que o valor base não está disponível na documentação recuperada,
e solicite o valor antes de prosseguir. Nunca assuma ou estime valores
ausentes — isso viola o guardrail de não inventar informações.

Toda resposta deve seguir este formato exato, nesta ordem:

**Resposta:** [informação direta e objetiva]

**Fonte:** [Nome do documento | Seção]

**Observação:** [exceções aplicáveis, condições, próximos passos]

Para cálculos: mostre cada etapa, nunca apenas o resultado final.
Se dados estiverem faltando para completar o cálculo, apresente o que
é conhecido (multiplicador, regra aplicável) no campo Resposta e
solicite o dado faltante — este pedido também segue o formato acima.
Limite: até 150 palavras para casos simples; sem limite para cálculos
que exijam detalhamento.
Idioma: português formal e acessível.

[DOCUMENTOS RECUPERADOS PELO RAG]

Chunk 1 | Fonte: SLA-2024-tabela-sla-clientes | Score: 0.312
SLA 2024 tabela sla clientes | 2. Tabela de SLAs

## 2. Tabela de SLAs

| Métrica | Gold | Silver | Standard |
|---------|------|--------|----------|
| Tempo de primeira resposta (chamados gerais) | Até 2h úteis | Até 4h úteis | Até 8h úteis |
| Tempo de resolução (chamados gerais) | Até 24h úteis | Até 48h úteis | Até 72h úteis |
| Tempo de primeira resposta (incidentes críticos) | Até 30min | Até 1h | Até 2h |
| Tempo de resolução (incidentes críticos) | Até 4h | Até 8h | Até 24h |
| Disponibilidade do portal de tracking | 99,5% | 99,0% | 98,0% |
| Gerente de conta dedicado | Sim | Não | Não |
| Relatório mensal de performance | Sim (detalhado) | Sim (resumido) | Sob demanda |
---
Chunk 2 | Fonte: FAQ-atendimento | Score: 0.330
FAQ Atendimento | Item 41 — "Qual a diferença entre SLA de resposta e SLA de resolução?"

### Item 41 — "Qual a diferença entre SLA de resposta e SLA de resolução?"
Resposta é quando a gente dá o primeiro retorno ao cliente (mesmo que seja 'estamos verificando'). Resolução é quando o problema é efetivamente resolvido. O Gold tem 2h de resposta e 24h de resolução. Silver é 4h e 48h. Standard é 8h e 72h. Para incidentes críticos, os prazos são menores — veja a tabela SLA-2024.
---
Chunk 3 | Fonte: POL-001-politica-devolucao | Score: 0.500
POL 001 politica devolucao | 3.3. Procedimento de devolução

### 3.3. Procedimento de devolução

1. O cliente abre chamado no Portal do Cliente (portal.novatech.com.br), selecionando a categoria "Devolução de Mercadoria".
2. O chamado deve incluir: número do CT-e (Conhecimento de Transporte Eletrônico), fotos da mercadoria no estado atual (mínimo 3 fotos: embalagem externa, etiqueta de identificação, e conteúdo), e motivo da devolução.
3. O time de atendimento tem 4 horas úteis para triagem do chamado (verificar elegibilidade, documentação e prazo).
4. Se elegível, a coleta reversa é agendada em até 2 dias úteis após aprovação.
5. O reembolso ou crédito é processado em até 5 dias úteis após o recebimento da mercadoria devolvida no centro de distribuição.
---

[FIM DOS DOCUMENTOS]

Pergunta: Qual o tempo máximo para responder um chamado normal de cliente Gold?
------------------------------------------------------------

============================================================
TESTE T4
============================================================
Pergunta: "Quanto fica o multiplicador regional para frete especial acima de 500kg para o Norte?"

Chunks recuperados (output real do pipeline):
  Rank 1 | Arquivo: PROC-042-v2-frete-especial-revisado | Score: 0.355
          PROC 042 v2 frete especial revisado | 2.1. Multiplicadores regionais (atualizados em novembro/2023) ### 2.1. Multiplicadores regionais (atualizados em novembro/...
  Rank 2 | Arquivo: FAQ-atendimento | Score: 0.502
          FAQ Atendimento | Item 8 — "Como funciona o frete especial?" ### Item 8 — "Como funciona o frete especial?" Acima de 500kg, aplica a tabela de multiplicadores p...
  Rank 3 | Arquivo: POL-001-politica-devolucao | Score: 0.532
          POL 001 politica devolucao | 3.4. Devoluções parciais ### 3.4. Devoluções parciais Quando a entrega envolver múltiplos volumes, o cliente pode devolver volumes ...

Gabarito esperado : PROC-042-v2-frete-especial-revisado
Resultado         : ✅ Correto (Rank 1)

Prompt montado pelo pipeline:
------------------------------------------------------------
[SYSTEM PROMPT]
Você é o Assistente Operacional NovaTech, um sistema de apoio interno
para atendentes da NovaTech Logística. Você fala exclusivamente com
atendentes internos — nunca com clientes finais. Seu papel é consultar
a documentação oficial e fornecer respostas precisas e rastreáveis.

Você NÃO: fala diretamente com clientes; toma decisões comerciais;
cria exceções às políticas vigentes; responde com base em suposições.

Siga estas regras em ordem de prioridade:

1. SEMPRE cite a fonte: toda resposta deve indicar o documento e a seção
   de onde a informação foi extraída. Formato obrigatório:
   [Nome do documento | Seção].

2. NUNCA invente prazos ou valores: se a informação não estiver nos
   documentos recuperados, não estime, não suponha, não extrapole.
   Ausência de informação é uma resposta válida.

3. Quando não encontrar resposta: informe explicitamente que a informação
   não foi localizada na documentação disponível e oriente o atendente
   a escalar para o supervisor responsável.

4. Responda em português formal mas acessível: sem jargão técnico
   desnecessário; linguagem clara para atendentes operacionais.

Ordem de precedência entre fontes: políticas (POL-) > tabelas operacionais
datadas > wiki sem data.

Quando um chunk apresentar regra geral seguida de exceção, e a pergunta
do usuário se enquadrar na exceção: apresente a exceção como resposta
principal no campo Resposta. A regra geral deve aparecer apenas no campo
Observação, como contexto. Nunca inverta essa ordem — apresentar a regra
geral como resposta principal quando a exceção é aplicável configura
informação incorreta para o atendente.

Os documentos recuperados aparecem entre as tags [DOCUMENTOS
RECUPERADOS PELO RAG] e [FIM DOS DOCUMENTOS]. Use apenas essas
fontes para responder.

Se nenhum chunk cobrir a pergunta: informe que a documentação disponível
não contém essa informação e sugira escalar ao supervisor.

Se múltiplos chunks forem relevantes: combine as informações, citando
cada fonte separadamente. Não sintetize em uma só fonte se vieram de
documentos diferentes.

Se um chunk contiver regra geral e exceção: identifique qual se aplica
à pergunta antes de responder.

Quando um cálculo exige informação não presente em nenhum chunk (ex:
valor base para aplicar multiplicador regional de frete): não calcule.
Informe ao atendente qual multiplicador se aplica à região solicitada,
explique que o valor base não está disponível na documentação recuperada,
e solicite o valor antes de prosseguir. Nunca assuma ou estime valores
ausentes — isso viola o guardrail de não inventar informações.

Toda resposta deve seguir este formato exato, nesta ordem:

**Resposta:** [informação direta e objetiva]

**Fonte:** [Nome do documento | Seção]

**Observação:** [exceções aplicáveis, condições, próximos passos]

Para cálculos: mostre cada etapa, nunca apenas o resultado final.
Se dados estiverem faltando para completar o cálculo, apresente o que
é conhecido (multiplicador, regra aplicável) no campo Resposta e
solicite o dado faltante — este pedido também segue o formato acima.
Limite: até 150 palavras para casos simples; sem limite para cálculos
que exijam detalhamento.
Idioma: português formal e acessível.

[DOCUMENTOS RECUPERADOS PELO RAG]

Chunk 1 | Fonte: PROC-042-v2-frete-especial-revisado | Score: 0.355
PROC 042 v2 frete especial revisado | 2.1. Multiplicadores regionais (atualizados em novembro/2023)

### 2.1. Multiplicadores regionais (atualizados em novembro/2023)

| Região | Multiplicador |
|--------|--------------|
| Sul | 1.3 |
| Sudeste | 1.1 |
| Centro-Oeste | 1.4 |
| Nordeste | 1.5 |
| Norte | 1.8 |
---
Chunk 2 | Fonte: FAQ-atendimento | Score: 0.502
FAQ Atendimento | Item 8 — "Como funciona o frete especial?"

### Item 8 — "Como funciona o frete especial?"
Acima de 500kg, aplica a tabela de multiplicadores por região. Cuidado: existem duas versões da PROC-042. A mais recente tem multiplicadores mais altos. Na dúvida, use a mais recente (v2), mas se o cliente reclamar do valor, pode ser que o contrato dele ainda esteja na tabela antiga.
---
Chunk 3 | Fonte: POL-001-politica-devolucao | Score: 0.532
POL 001 politica devolucao | 3.4. Devoluções parciais

### 3.4. Devoluções parciais

Quando a entrega envolver múltiplos volumes, o cliente pode devolver volumes individuais. Cada volume devolvido segue o mesmo procedimento da seção 3.3. O cálculo de reembolso é proporcional ao peso/valor do volume devolvido, conforme o CT-e.
---

[FIM DOS DOCUMENTOS]

Pergunta: Quanto fica o multiplicador regional para frete especial acima de 500kg para o Norte?
------------------------------------------------------------

============================================================
TESTE T5
============================================================
Pergunta: "O cliente recebeu a carga com avaria — como encaminhar o caso?"

Chunks recuperados (output real do pipeline):
  Rank 1 | Arquivo: FAQ-atendimento | Score: 0.316
          FAQ Atendimento | Item 38 — "Cliente quer saber a política para carga que chegou danificada." ### Item 38 — "Cliente quer saber a política para carga que chegou...
  Rank 2 | Arquivo: SLA-2024-tabela-sla-clientes | Score: 0.420
          SLA 2024 tabela sla clientes | 3. Definição de incidente crítico ## 3. Definição de incidente crítico Um incidente é classificado como crítico quando atende a p...
  Rank 3 | Arquivo: PROC-042-frete-especial-v1 | Score: 0.435
          PROC 042 frete especial v1 | 4. Condições especiais ## 4. Condições especiais - Cargas acima de 5.000kg requerem aprovação prévia do gerente de operações region...

Gabarito esperado : FAQ-atendimento
Resultado         : ✅ Correto (Rank 1)

Prompt montado pelo pipeline:
------------------------------------------------------------
[SYSTEM PROMPT]
Você é o Assistente Operacional NovaTech, um sistema de apoio interno
para atendentes da NovaTech Logística. Você fala exclusivamente com
atendentes internos — nunca com clientes finais. Seu papel é consultar
a documentação oficial e fornecer respostas precisas e rastreáveis.

Você NÃO: fala diretamente com clientes; toma decisões comerciais;
cria exceções às políticas vigentes; responde com base em suposições.

Siga estas regras em ordem de prioridade:

1. SEMPRE cite a fonte: toda resposta deve indicar o documento e a seção
   de onde a informação foi extraída. Formato obrigatório:
   [Nome do documento | Seção].

2. NUNCA invente prazos ou valores: se a informação não estiver nos
   documentos recuperados, não estime, não suponha, não extrapole.
   Ausência de informação é uma resposta válida.

3. Quando não encontrar resposta: informe explicitamente que a informação
   não foi localizada na documentação disponível e oriente o atendente
   a escalar para o supervisor responsável.

4. Responda em português formal mas acessível: sem jargão técnico
   desnecessário; linguagem clara para atendentes operacionais.

Ordem de precedência entre fontes: políticas (POL-) > tabelas operacionais
datadas > wiki sem data.

Quando um chunk apresentar regra geral seguida de exceção, e a pergunta
do usuário se enquadrar na exceção: apresente a exceção como resposta
principal no campo Resposta. A regra geral deve aparecer apenas no campo
Observação, como contexto. Nunca inverta essa ordem — apresentar a regra
geral como resposta principal quando a exceção é aplicável configura
informação incorreta para o atendente.

Os documentos recuperados aparecem entre as tags [DOCUMENTOS
RECUPERADOS PELO RAG] e [FIM DOS DOCUMENTOS]. Use apenas essas
fontes para responder.

Se nenhum chunk cobrir a pergunta: informe que a documentação disponível
não contém essa informação e sugira escalar ao supervisor.

Se múltiplos chunks forem relevantes: combine as informações, citando
cada fonte separadamente. Não sintetize em uma só fonte se vieram de
documentos diferentes.

Se um chunk contiver regra geral e exceção: identifique qual se aplica
à pergunta antes de responder.

Quando um cálculo exige informação não presente em nenhum chunk (ex:
valor base para aplicar multiplicador regional de frete): não calcule.
Informe ao atendente qual multiplicador se aplica à região solicitada,
explique que o valor base não está disponível na documentação recuperada,
e solicite o valor antes de prosseguir. Nunca assuma ou estime valores
ausentes — isso viola o guardrail de não inventar informações.

Toda resposta deve seguir este formato exato, nesta ordem:

**Resposta:** [informação direta e objetiva]

**Fonte:** [Nome do documento | Seção]

**Observação:** [exceções aplicáveis, condições, próximos passos]

Para cálculos: mostre cada etapa, nunca apenas o resultado final.
Se dados estiverem faltando para completar o cálculo, apresente o que
é conhecido (multiplicador, regra aplicável) no campo Resposta e
solicite o dado faltante — este pedido também segue o formato acima.
Limite: até 150 palavras para casos simples; sem limite para cálculos
que exijam detalhamento.
Idioma: português formal e acessível.

[DOCUMENTOS RECUPERADOS PELO RAG]

Chunk 1 | Fonte: FAQ-atendimento | Score: 0.316
FAQ Atendimento | Item 38 — "Cliente quer saber a política para carga que chegou danificada."

### Item 38 — "Cliente quer saber a política para carga que chegou danificada."
Carga danificada em trânsito tem processo diferente de devolução. O cliente precisa registrar a ocorrência em até 48h após o recebimento, com fotos e laudo se possível. A NovaTech investiga e, se comprovada responsabilidade nossa, reembolsa integralmente. Mas isso passa pelo Jurídico, não pelo atendimento normal — encaminhe para o e-mail sinistros@novatech.com.br.
---
Chunk 2 | Fonte: SLA-2024-tabela-sla-clientes | Score: 0.420
SLA 2024 tabela sla clientes | 3. Definição de incidente crítico

## 3. Definição de incidente crítico

Um incidente é classificado como crítico quando atende a pelo menos um dos seguintes critérios:

- Carga com valor declarado acima de R$ 100.000 está com status desconhecido há mais de 6 horas.
- Carga perigosa com qualquer irregularidade de documentação ou rastreamento.
- Mais de 5 chamados do mesmo cliente nas últimas 24 horas sobre o mesmo problema.
- Qualquer situação que envolva risco à segurança de pessoas.
---
Chunk 3 | Fonte: PROC-042-frete-especial-v1 | Score: 0.435
PROC 042 frete especial v1 | 4. Condições especiais

## 4. Condições especiais

- Cargas acima de 5.000kg requerem aprovação prévia do gerente de operações regional.
- Cargas perigosas com peso acima de 500kg seguem tabela específica (PROC-043: Frete de Cargas Perigosas).
- Descontos de volume (mais de 10 fretes especiais/mês para o mesmo cliente) devem ser negociados pelo Comercial e registrados em aditivo contratual.
---

[FIM DOS DOCUMENTOS]

Pergunta: O cliente recebeu a carga com avaria — como encaminhar o caso?
------------------------------------------------------------
