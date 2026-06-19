# Análise de Viabilidade Técnica — RAG + Context Engineering
**Projeto:** Assistente IA — NovaTech Logística
**Modelo target:** GPT-4o (128K tokens)
**Usuários:** Atendentes operacionais internos
**Fontes:** ~800 PDFs · ~400 páginas Confluence · ~50 planilhas Excel

---

## Fase 1 — Análise por tipo de fonte

### 1.1 PDFs com tabelas de frete (15+ colunas)

**Desafio concreto**

Tabelas de frete com 15+ colunas geram linhas com dezenas de células. Qualquer estratégia de chunking por *sliding window* fixa (ex: 500 tokens, overlap de 50) inevitavelmente separa o cabeçalho de coluna dos valores correspondentes. O embedding resultante representa "R$ 42,50" sem saber que essa célula é a coluna "Frete Peso Excedente kg" para a rota "SP→MG". O modelo recupera o chunk com score alto para "frete SP→MG", mas a célula sem contexto de coluna produz resposta incompleta ou errada.

Problema adicional: tabelas em PDF não são estrutura nativa — são primitivos gráficos (linhas, retângulos, texto por coordenada). Parsers como PyMuPDF ou pdfplumber reconhecem a geometria, mas falham em tabelas com células mescladas ou cabeçalhos de duas linhas (frequentes em tabelas de frete com sub-colunas como "Entrega Padrão / Expresso").

**Impacto na qualidade das respostas**

Atendente pergunta: *"Qual o frete de 30kg de São Paulo para Cuiabá via aérea?"*. O sistema retorna o valor correto para a rota SP→MT mas referente ao modal rodoviário, porque o chunk com "SP→Cuiabá" veio de um chunk sem o cabeçalho de modal. Ou retorna "R$8,90/kg" sem especificar se é o excedente ou o base — levando o atendente a informar frete errado ao cliente.

**Estratégia recomendada** `[REVISADO]`

**Table-aware chunking:** usar parser estrutural (pdfplumber + heurística de merge para células mescladas) para extrair cada tabela como objeto independente. Serializar em Markdown com cabeçalhos completos repetidos em cada chunk de linhas. Estratégia de "row-group chunk": cada chunk contém o cabeçalho completo + N linhas, onde N é calibrado para manter o chunk abaixo de 400 tokens.

> **Trade-off:** Repetir o cabeçalho em cada chunk aumenta o volume total do índice em ~30–40% para tabelas densas. Melhora drasticamente a precisão de recuperação de valores específicos. *O que não resolve:* tabelas com estrutura hierárquica de três níveis (modal → região → faixa de peso) exigem chunking hierárquico parent-child adicional, que aumenta a complexidade de ingestão.

---

### 1.2 PDFs escaneados (OCR necessário)

**Desafio concreto**

OCR introduz erros sistemáticos correlacionados com qualidade de digitalização e fonte. Tabelas escaneadas são o pior caso: OCR lê célula por célula sem garantia de ordem de leitura correta (leitura em Z vs. leitura em colunas). Resultado: "R$" vira "RS", "42,50" vira "4250" ou "42.50", e "kg" vira "kp". Esses tokens corrompidos ficam no embedding como ruído — o modelo busca "frete kg" e não acha match porque o índice tem "frete kp".

Problema oculto: ~30% dos PDFs logísticos têm tabelas com fundo colorido ou linhas de grade em cinza escuro que aumentam a taxa de erro de OCR mesmo com motores modernos (Tesseract 5, AWS Textract). Documentos com carimbo sobre texto são particularmente problemáticos. `[REVISADO]` O custo de re-ingestão quando documentos são corrigidos ou redigitalizados não foi considerado originalmente — ver Fase 5.

**Impacto na qualidade das respostas**

Atendente pergunta sobre prazo de entrega para Manaus. O documento original diz "5 dias úteis". OCR leu "5 dias liteis" (confusão de 'ú' com 'li' em fonte serifada escaneada). O chunk é recuperado, mas o modelo — tentando corrigir o ruído — interpola "5 dias" e perde a qualificação "úteis", informando prazo errado que gera reclamação de SLA.

**Estratégia recomendada**

**Pipeline OCR em duas etapas:** (1) classificação automática de página (texto nativo vs. escaneada, via análise de stream PDF), aplicando OCR apenas onde necessário; (2) pós-processamento com modelo de correção de domínio — dicionário de termos logísticos para normalização (unidades de medida, siglas de estado, formatos de valor monetário). Usar AWS Textract para tabelas (melhor preservação de geometria de célula vs. Tesseract).

> **Trade-off:** AWS Textract tem custo por página (~$0.015/página para tabelas). Para 800 PDFs × 10 páginas = 8.000 páginas de OCR ≈ $120 de ingestão inicial — aceitável. O problema é re-ingestão incremental: qualquer documento atualizado precisa re-OCR, re-chunk e re-embed. *O que não resolve:* documentos muito degradados (fotocópias de fotocópias) podem ter taxa de erro >15% mesmo com Textract — esses precisam de revisão manual ou exclusão do índice.

---

### 1.3 Wiki Confluence — links internos e macros customizadas

**Desafio concreto**

Páginas Confluence com links internos criam *conhecimento distribuído*: uma página "Política de Frete Expresso" diz apenas "veja os prazos conforme Tabela Regional" com link para outra página. Se as duas páginas são ingeridas como chunks independentes, o chunk da política não contém os prazos — é semanticamente incompleto. A pergunta "qual o prazo de entrega expresso para o Nordeste?" recupera o chunk da política (alta relevância semântica) mas sem a informação real.

Macros customizadas (painéis coloridos, abas, tabelas dinâmicas de status) são exportadas como HTML estruturado via API Confluence, mas as macros do tipo "status" e "info" ficam como divs com classes CSS — não como texto semântico. O conteúdo `Prazo: 3 dias | Status: ATIVO` dentro de uma macro panel vira `<div class="confluence-information-macro">` no export, que parsers ingênuos ignoram ou corrompem.

**Impacto na qualidade das respostas**

Respostas parciais que são factualmente incompletas mas parecem completas — o pior tipo de falha em assistente operacional. "A política de entrega expressa cobre o Nordeste" (verdade) sem "com prazo de 5 dias úteis e taxa adicional de R$12/kg" (omitido porque estava em outra página).

**Estratégia recomendada**

**Link expansion no momento da ingestão:** ao processar cada página, resolver links internos e incluir um resumo (2–3 sentenças) da página linkada no chunk da página de origem — estratégia de "inline stub". Para macros: pré-processamento do HTML exportado para converter macro panels em texto estruturado plano antes do chunking. Mapear classes CSS de macro para marcadores de texto (`[AVISO]`, `[PRAZO]`, `[STATUS]`).

> **Trade-off:** Link expansion aumenta redundância no índice e pode criar loops (página A linka B que linka A). Implementar com profundidade máxima de 1 nível e deduplicação por hash de conteúdo. *O que não resolve:* conteúdo gerado por macros dinâmicas (ex: macro que puxa lista de issues do Jira em tempo real) não pode ser ingerido estaticamente — precisa de tratamento especial ou exclusão.

---

### 1.4 Planilhas Excel — fórmulas interdependentes

**Desafio concreto**

Fórmulas Excel são lógica computacional, não dados. Uma célula com `=SE(B3>50;C5*0.85;C5)` não tem valor semântico para embedding — o que importa é o *resultado* e o *contexto de quando essa fórmula se aplica*. Planilhas com abas interdependentes (ex: aba "Tabela_Base" alimenta "Calculo_Frete" que alimenta "Resumo_Regiao") criam grafos de dependência que, se quebrados, produzem valores `#REF!` ou `#VALOR!` no momento de extração.

Problema de representação: uma célula calculada como "R$127,50" só faz sentido com o contexto de qual linha (rota), qual coluna (tipo de serviço) e qual premissa da aba-base (ex: combustível a R$5,90/L). Extrair apenas os valores calculados sem o contexto das premissas gera chunks que parecem corretos mas ficam desatualizados quando as premissas mudam.

**Impacto na qualidade das respostas**

Atendente pergunta o frete calculado para 100kg SP→RJ. O sistema retorna R$127,50 — valor correto em março, mas a planilha foi atualizada em abril com novo índice de combustível e o valor correto agora é R$134,20. O índice vetorial tem o valor antigo porque a re-ingestão incremental de planilhas não foi implementada.

**Estratégia recomendada** `[REVISADO]`

**Materialização dos valores calculados:** usar `openpyxl` com `data_only=True` para ler valores calculados em vez de fórmulas. Para cada aba relevante, gerar uma versão "snapshot" em CSV com valores materializados + metadados de premissas (data de extração, versão do arquivo, valores das células de parâmetro). Chunks são criados a partir do CSV, não do XLSX bruto. Implementar rotina de re-ingestão automática disparada por modificação do arquivo no SharePoint (via webhook ou polling diário).

> **Trade-off:** `data_only=True` requer que o arquivo tenha sido salvo com valores calculados — arquivos nunca abertos no Excel podem ter campos em branco. *O que não resolve:* fórmulas que dependem de add-ins proprietários ou funções de array dinâmico (XLOOKUP, FILTER) podem não ser reconhecidas pelo openpyxl e retornar `None` silenciosamente, sem aviso de erro. Recomendação: validar cobertura antes de produção (contar células `None` no output como proxy de fórmulas não resolvidas).

---

### Maior risco oculto do projeto

> ⚠️ **PDFs escaneados com tabelas** é a combinação mais perigosa. É o único ponto onde dois problemas de alta complexidade se somam: falha de OCR (que produz dados errados silenciosamente) + falha de estruturação de tabela (que perde o contexto de coluna). O risco é *oculto* porque não falha com erro explícito — o sistema responde com confiança, mas com dados incorretos. Em contexto logístico (frete, prazo, SLA), dados incorretos têm custo direto: reembolso, multa contratual, perda de cliente. A magnitude do risco é proporcional à proporção de PDFs escaneados no total — se for >30% do acervo, pode invalidar o caso de negócio sem tratamento dedicado.

---

## Fase 2 — Estimativa de tokens

### Premissas declaradas

**PDFs — palavras por página (base: 300 palavras/página)**

Justificativa: PDFs de logística com tabelas densas têm densidade diferente de texto corrido. Uma página A4 de texto corrido tem ~400–500 palavras. Uma página de tabela de frete com 15 colunas e 20 linhas tem ~150–200 "palavras" (a maioria são valores numéricos curtos como "R$42,50" ou "SP→MG" que tokenizam em 3–5 tokens cada). Páginas mistas (texto + tabela) ficam em ~250–350 palavras. Overhead de Markdown para representação estruturada de tabelas adiciona ~20–30% em tokens (pipes, hifens de separação, cabeçalhos repetidos por chunk).

**Excel — células com valor `[REVISADO]`**

Premissa base: 500 células com valor por planilha (excluindo fórmulas e células vazias). Cada célula materializada como entrada CSV equivale a ~8 tokens (valor + vírgula + contexto de linha/coluna). Premissa original de 200 células/planilha era subestimada para planilhas de cálculo de frete enterprise.

**Taxa de conversão:** 1 token ≈ 0,75 palavras → 1,33 tokens/palavra

---

### Cálculos — Cenário base

```
PDFs brutos:
  800 arquivos × 10 páginas × 300 palavras     = 2.400.000 palavras
  2.400.000 × 1,33 tokens/palavra              = 3.192.000 tokens

Overhead Markdown (tabelas):
  60% das páginas contêm tabelas com overhead médio de 25%:
  3.192.000 × (1 + 0,60 × 0,25)               = 3.192.000 × 1,15
                                               = 3.670.800 tokens PDF

Confluence:
  400 páginas × 1.500 palavras × 1,33          = 798.000 tokens

Excel (materializado):
  50 planilhas × 500 células × 8 tokens        = 200.000 tokens
  + headers e contexto de aba: 50 × 500        =  25.000 tokens
  Total Excel                                  = 225.000 tokens

──────────────────────────────────────────────────────────
TOTAL BRUTO (base)                             ≈ 4.693.800 tokens
──────────────────────────────────────────────────────────

Deduplicação + limpeza:
  Documentos duplicados / versões anteriores:  −8%
  Conteúdo estrutural repetitivo:              −5%
  Filtro de qualidade OCR:                     −3%
  Total de redução:                            ~16%

TOTAL ESTIMADO APÓS LIMPEZA (base)             ≈ 3.943.000 tokens
```

---

### Cenários

| Cenário | Premissa PDF | Premissa Excel | Total estimado |
|---|---|---|---|
| Otimista | 150 pal/pág | 300 células | ~2,9M tokens |
| **Base** | **300 pal/pág** | **500 células** | **~3,9M tokens** |
| Pessimista | 450 pal/pág | 800 células + redundância elevada | ~5,8M tokens |

> O cenário pessimista (5,8M tokens) cruza o limiar de documentação enterprise densa. A diferença entre cenários otimista e pessimista é 2× — margem típica para este tipo de estimativa. Recomenda-se usar o cenário base para planejamento de infraestrutura e o pessimista para dimensionamento de custo de embedding.

---

### Estimativa de chunks e índice vetorial

```
Chunk target: 400 tokens (com cabeçalho incluído para tabelas)
Overlap: 50 tokens (apenas texto corrido; tabelas sem overlap)

Total estimado (base):                         3.943.000 tokens
Tokens médios por chunk efetivo:               ~380 tokens
  (considerando overlap e chunks menores em finais de seção)

Número estimado de chunks: 3.943.000 / 380    ≈ 10.376 chunks

Tamanho do índice vetorial:
  Modelo: text-embedding-3-large → 3.072 dimensões × float32 (4 bytes)
  Por chunk: 3.072 × 4                        = 12.288 bytes ≈ 12 KB
  10.376 chunks × 12 KB                       = 124 MB de vetores
  Metadados (fonte, página, data, tipo):       ≈ 5 MB (~500 bytes/chunk)
  ─────────────────────────────────────────────────────────────
  TOTAL ÍNDICE (base)                          ≈ 130 MB
  Cenário pessimista (15.000+ chunks)          ≈ 185 MB

Custo de embedding inicial (base):
  text-embedding-3-large @ $0.13/1M tokens
  3.943.000 tokens                             ≈ $0,51 (embedding)
  + OCR Textract para PDFs escaneados          ≈ $120 (estimativa)
```

---

## Fase 3 — Análise de orçamento de contexto

### Decomposição do consumo por query

| Componente | Tokens estimados | Observação |
|---|---|---|
| System prompt + instruções | ~2.000 | Persona, regras de resposta, formato esperado |
| Metadados dos chunks | ~150–300 | Fonte, página, data por chunk (15–30 tokens × N chunks) |
| Histórico de conversa | 0–8.000 | Atendente operacional: geralmente 1–3 turnos; ~2.000 tokens médios em produção |
| Query do usuário | ~50–150 | Perguntas operacionais são curtas e diretas |
| Formatação e delimitadores | ~200–400 | Tags XML, separadores entre chunks, labels de fonte |
| Espaço para resposta do modelo | ~500–1.500 | Respostas factuais curtas; reservar ~800 tokens |
| **Overhead total (sem chunks)** | **~5.500 tokens** | Conservador; cresce com histórico |

---

### Capacidade técnica vs. capacidade útil

```
Janela total GPT-4o:                           128.000 tokens
Overhead total (conservador):                    5.500 tokens
Espaço técnico disponível para chunks:         122.500 tokens

Chunks de 400 tokens que cabem tecnicamente:
  122.500 / 400                                ≈ 306 chunks

→ Usar todos os 306 chunks seria uma estratégia ruim.
```

---

### Por que usar todo o espaço é uma estratégia ruim

1. **Efeito "lost in the middle":** LLMs têm viés de atenção para início e fim do contexto. Experimentos (Liu et al., 2023) mostram que informações inseridas no meio de contextos longos são recuperadas com precisão significativamente menor. Com 300 chunks, a maioria da informação relevante fica no "buraco de atenção" do meio.

2. **Dilution de atenção:** contexto com 120K tokens de chunks dilui o sinal da pergunta e do chunk relevante. O modelo "perde foco" e tende a produzir respostas mais genéricas ou a mesclar informações de múltiplos chunks de forma incorreta — especialmente perigoso com tabelas de frete similares para rotas diferentes.

3. **Latência de inferência:** latência de geração escala com o tamanho do contexto de entrada. 120K tokens vs. 6K tokens resulta em latência ~15–20× maior na fase de pré-fill. Para atendente operacional que precisa de resposta em <3s, contextos longos são inaceitáveis.

4. **Custo por query em volume:** GPT-4o cobra por token de entrada. 120K tokens × 500 queries/dia = 60M tokens de entrada/dia ≈ $900/dia apenas em input. Com 6K tokens por query: $67/dia. A diferença é **13× no custo operacional**.

---

### Número ideal de chunks para o perfil NovaTech

**Recomendação: 5–8 chunks por query**

Justificativa pelo tipo de pergunta:

Perguntas operacionais da NovaTech são do tipo: *"Qual o frete de 50kg de Campinas para Recife?"* ou *"Qual o prazo máximo para entrega padrão no Acre?"*. Essas perguntas têm resposta em 1–2 células de uma tabela. A resposta completa e precisa existe em 1 chunk bem construído. Recuperar 5–8 chunks adiciona contexto de segurança (rotas próximas, regras gerais, exceções de política) sem sobrecarregar o modelo.

Acima de 10 chunks, o risco de o modelo sintetizar incorretamente valores de chunks diferentes supera o benefício de cobertura adicional — especialmente para tabelas de frete com valores parecidos para rotas similares.

```
Contexto total estimado por query com 6 chunks de 400 tokens:
  5.500 (overhead) + 2.400 (chunks)           = ~7.900 tokens
  Custo GPT-4o (input + output)               ≈ $0,02/query
  Latência estimada                           < 3s (compatível com uso operacional)
```

---

## Fase 4 — Estratégia de chunking

### Mapeamento por fonte

| Fonte | Estratégia | Tamanho / Overlap | Adequação ao perfil operacional |
|---|---|---|---|
| PDF tabelas de frete | Table-aware + row-group: extração estruturada, serialização com cabeçalho repetido por chunk de linhas | 300–400 tokens · **sem overlap** (contexto de célula é dado pelo cabeçalho, não pela linha anterior) | Perguntas de valor pontual exigem chunk com célula + contexto de coluna sempre coexistindo |
| PDF texto (políticas) | Section-aware: chunking por seção lógica identificada por hierarquia de títulos | 400–500 tokens · overlap de 50 tokens (preserva continuidade entre parágrafos) | Perguntas de política exigem chunk com a seção completa da regra, sem corte no meio |
| PDF escaneado | Page-level após OCR + correção: chunk por página, pois geometria de seção não é confiável após OCR | Variável (200–450 tokens pós-OCR) · **sem overlap** | Páginas logísticas geralmente contêm uma unidade de informação completa; chunk por página minimiza fragmentação da estrutura já degradada pelo OCR |
| Confluence | Hierarchical parent-child: parent = resumo da página (150 tokens) · children = seções individuais (300–400 tokens). Links resolvidos como stubs inline. | Parent: 150 tokens · Child: 300–400 tokens · **sem overlap entre seções** | Perguntas de política cruzada podem exigir informação de duas páginas linkadas; parent-chunk com stub do link evita respostas parciais |
| Excel materializado | Row-group com contexto de aba: grupo de linhas do CSV materializado com header completo + metadado de premissas (data, versão, parâmetros-base) | 350–400 tokens · **sem overlap** | Valores calculados precisam de contexto de premissa; metadado de versão permite ao modelo alertar sobre possível desatualização |

---

### Exemplo concreto — estratégia errada aplicada

**Cenário:** sliding window fixo de 500 tokens aplicado a uma tabela de frete de 15 colunas.

**O que acontece na ingestão:**

A tabela tem 15 colunas e 30 linhas. A linha de cabeçalho consome ~120 tokens. O sliding window de 500 tokens encaixa o cabeçalho + 8 linhas no primeiro chunk, depois avança 450 tokens (overlap de 50). O segundo chunk começa na linha 7 — sem incluir o cabeçalho de coluna, que ficou no chunk anterior.

**O que o embedding representa:**

Chunk 2 tem tokens como `SP→MG | 42,50 | 89,00 | 3 | 5 | Padrão | Expresso | ...` — sem saber que "42,50" é "Frete Base (R$/kg)", "89,00" é "Frete Seguro (R$/kg)", "3" é "Prazo Padrão (dias úteis)".

**O que o usuário recebe:**

Atendente pergunta *"qual o frete seguro de SP para MG?"*. O sistema recupera Chunk 2 com score alto (contém "SP→MG" e valores). O modelo recebe `SP→MG | 42,50 | 89,00` sem contexto de coluna. Responde: *"O frete de SP para MG é R$42,50"* — confundindo frete base com frete seguro. **Erro de ~110% no valor informado ao cliente.**

---

## Parte 2 — Registro de iteração (Fase 5)

### Estimativas mais sujeitas a erro

**Maior incerteza: proporção de PDFs escaneados.**

A análise assumiu implicitamente uma distribuição uniforme de tipos de documento. Se 60% dos 800 PDFs forem escaneados (vs. a premissa implícita de ~30%), o volume de OCR sobe de 2.400 páginas para 4.800 páginas, o custo de ingestão dobra e a qualidade geral do índice degrada significativamente. Esta é a premissa com maior impacto e menor dado de entrada disponível.

**Segunda maior incerteza: células com valor nas planilhas Excel.**

A premissa original de 200 células/planilha foi corrigida para 500. Contudo, planilhas de cálculo de frete enterprise podem ter 2.000–5.000 células com valor (múltiplas abas, múltiplas rotas). Se for o caso, o volume de tokens de Excel pode ser 4–10× maior que o estimado — embora ainda seja a menor fonte em volume absoluto.

---

### Premissa crítica — mudaria conclusões

> ⚠️ **Premissa crítica: documentos são em sua maioria estáticos.** A análise de custo e chunking assume que os documentos mudam com pouca frequência. Se tabelas de frete forem atualizadas semanalmente (comum em logística com variação de combustível e câmbio), a estratégia de re-ingestão incremental se torna o componente mais crítico do sistema — não o chunking. Um índice com dados stale de tabelas de frete é mais perigoso do que um índice sem dados.

---

### Riscos operacionais não mencionados na análise original

**1. Manutenção do índice e stale data `[REVISADO]`**

Nenhum mecanismo de detecção de documento desatualizado no índice foi endereçado. Necessário implementar hash de conteúdo por documento e comparação periódica com fonte (SharePoint webhook para PDFs, Confluence API para páginas). Custo de re-ingestão não é apenas embedding — inclui re-OCR para PDFs escaneados alterados.

**2. Permissões de acesso `[REVISADO]`**

O pipeline RAG ignora o controle de acesso das fontes originais. Se alguns documentos no SharePoint são restritos (ex: tabelas de frete negociadas por cliente específico), ingerí-los no índice compartilhado cria risco de vazamento de informação — atendente sem permissão pode receber via RAG dados que não poderia acessar diretamente. Necessário implementar filtros de metadata por nível de acesso na recuperação.

**3. Qualidade de OCR em escala**

Necessária validação manual de amostra estatisticamente significativa (ex: 5% dos documentos escaneados) antes da produção. Métricas: taxa de erro de caractere (CER), presença de valores numéricos corretos em tabelas. Sem essa validação, a qualidade do índice de documentos escaneados é desconhecida.

**4. Alucinação em ausência de informação**

Não foi discutido o comportamento do sistema quando a pergunta não tem resposta no índice. Atendente operacional que recebe uma resposta inventada ("frete para rota X é R$Y") acredita e repassa ao cliente. Necessário prompt engineering explícito para "não sei / informação não encontrada" quando score de recuperação estiver abaixo de threshold definido.

---

### Mudanças realizadas pela revisão crítica

| # | O que foi identificado | O que foi mudado | Por quê |
|---|---|---|---|
| 1 | Premissa de células Excel subestimada (200 → 500 células/planilha) | Corrigida premissa base e adicionado intervalo de incerteza (até 5.000 células em cenário pessimista) | Planilhas de frete enterprise têm múltiplas abas e rotas; 200 células reflete planilha simples, não o contexto real |
| 2 | Risco silencioso do `data_only=True` no openpyxl | Adicionado aviso e recomendação de validação de cobertura (contar células `None`) | Falha silenciosa em fórmulas com funções dinâmicas pode excluir dados sem aviso, comprometendo a completude do índice |
| 3 | Custo de re-ingestão ausente na análise de todas as fontes | Adicionado como consideração de trade-off nas estratégias de PDFs escaneados e Excel | Em produção, o custo recorrente de manutenção do índice pode superar o custo de ingestão inicial em 12 meses |
| 4 | Stale data sem mecanismo de detecção | Adicionado como risco operacional com proposta de solução (hash + webhook) | Índice com dados desatualizados em tabelas de frete tem custo direto: erro de cobrança, SLA quebrado |
| 5 | Permissões de acesso ignoradas | Adicionado como risco de compliance com proposta de mitigação (filtros de metadata na recuperação) | Risco de vazamento de dados contratuais entre atendentes com diferentes níveis de acesso |

---

*Análise produzida como exercício de context engineering e viabilidade de pipeline RAG enterprise.*
