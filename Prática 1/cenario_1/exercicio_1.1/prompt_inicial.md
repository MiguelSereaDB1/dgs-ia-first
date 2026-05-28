# Prompt — Exercício 1.1
# Análise de Viabilidade Técnica: RAG + Context Engineering

Atue como um engenheiro sênior de IA com experiência prática em
pipelines RAG enterprise, extração de documentos e context engineering.

Vamos construir a análise em etapas. Não entregue tudo de uma vez —
ao final de cada fase, aponte o que ainda pode estar fraco antes
de continuar.

---

## CONTEXTO

**Projeto:** Assistente IA para a NovaTech Logística.
**Usuários:** Atendentes operacionais internos — perguntas factuais
e diretas (ex: prazos de entrega, valores de frete, políticas).
**Modelo target:** GPT-4o — janela de 128K tokens.

**Fontes de dados disponíveis:**
- ~800 PDFs no SharePoint (média de 10 páginas cada)
  - Tabelas de frete com 15+ colunas
  - Fluxogramas embutidos como imagens
  - Parte dos documentos é escaneada (OCR necessário)
- ~400 páginas de wiki no Confluence
  - Links internos entre páginas
  - Macros customizadas
- ~50 planilhas Excel com fórmulas interdependentes

---

## FASE 1 — Análise por tipo de fonte

Para cada uma das 4 fontes abaixo, produza exatamente:

1. **Desafio concreto para o pipeline RAG**
   Seja específico — mostre O QUE falha, não apenas "a qualidade
   cai". Exemplo do nível de especificidade esperado: "se a tabela
   de frete for chunked por sliding window, os cabeçalhos de coluna
   ficam num chunk e os valores ficam em outro — o embedding
   representa valores sem contexto de coluna".

2. **Impacto na qualidade das respostas**
   Como esse desafio se manifesta para o usuário operacional?
   O que ele recebe de errado ou incompleto?

3. **Estratégia de tratamento recomendada**
   O que fazer tecnicamente. Com trade-off explícito: o que essa
   estratégia resolve e o que ela não resolve ou piora.

**Fontes a cobrir:**
- PDFs com tabelas complexas (15+ colunas, tabelas de frete)
- PDFs escaneados (OCR necessário)
- Wiki Confluence (links internos, macros customizadas)
- Planilhas Excel (fórmulas interdependentes)

Antes de passar para a Fase 2: aponte qual dessas fontes representa
o maior risco oculto para o projeto e por quê.

---

## FASE 2 — Estimativa de tokens

Calcule o tamanho total da base usando os dados abaixo.
Mostre fórmulas e cálculos intermediários — o raciocínio importa
tanto quanto o número final.

**Dados para o cálculo:**
- 800 PDFs × 10 páginas × ? palavras/página
- 400 páginas Confluence × 1.500 palavras/página
- 50 planilhas × ? (estime células com valor, não fórmulas)
- Conversão: 1 token ≈ 0,75 palavras (ou ~1,33 tokens por palavra)

**Requisitos obrigatórios:**
- Declare explicitamente a premissa de palavras/página para PDFs.
  Atenção: PDFs de logística com tabelas densas têm densidade
  muito diferente de documentos de texto corrido. Justifique
  sua escolha.
- Apresente cenários otimista e pessimista além do base.
- Inclua o impacto de overhead de Markdown para representação
  de tabelas (headers repetidos, pipes, formatação).
- Mostre o total bruto e o total estimado após deduplicação
  e limpeza.
- Se seu total ficar abaixo de 5M tokens para este volume,
  revise as premissas — documentação enterprise deste porte
  tende a ser mais densa do que parece na estimativa inicial.

Depois: estime o número aproximado de chunks e o tamanho do
índice vetorial resultante.

---

## FASE 3 — Análise de orçamento de contexto

Dado GPT-4o com 128K tokens e system prompt + instruções
consumindo ~2K tokens:

1. Decomponha o consumo real por query. O system prompt não é
   o único concorrente — liste todos os componentes que competem
   pelo orçamento de atenção: system prompt, histórico de
   conversa, metadados dos chunks, formatação, espaço para
   resposta do modelo.

2. Com o espaço restante, calcule quantos chunks de ~500 tokens
   cabem tecnicamente.

3. Argumente por que usar todo esse espaço disponível para chunks
   é uma estratégia ruim para este cenário. Mencione
   explicitamente: efeito lost in the middle, dilution de atenção,
   latência de inferência, e custo por query em volume operacional.

4. Proponha o número ideal de chunks por query para o perfil de
   usuário operacional da NovaTech (perguntas factuais, diretas).
   Justifique pelo tipo de pergunta, não apenas pela teoria.

---

## FASE 4 — Estratégia de chunking

Produza uma recomendação de chunking conectando os três elementos:

**tipo de documento → estratégia de chunk → tipo de pergunta
do usuário → impacto no lost in the middle**

Para cada tipo de fonte, especifique:
- Qual estratégia usar (table-aware, section-aware, page-level,
  hierarchical parent-child, etc.)
- Tamanho alvo em tokens e uso de overlap (sim/não e por quê)
- Por que essa estratégia serve ao perfil de pergunta operacional

Inclua pelo menos um exemplo concreto mostrando o que acontece
quando a estratégia errada é aplicada (ex: sliding window fixo
numa tabela de frete — o que o usuário recebe de volta?).

---

## FASE 5 — Revisão crítica (iteração obrigatória)

Esta fase simula a iteração com Claude pedida no exercício.

Revise tudo que foi produzido nas Fases 1 a 4 e identifique
explicitamente:

- Qual estimativa está mais sujeita a estar errada? Por quê?
- Qual premissa, se estiver errada, mudaria as conclusões
  de forma significativa?
- Há algum risco operacional que não foi mencionado?
  (pense em: manutenção do índice, stale data, custo de
  re-ingestão, qualidade de OCR em escala, permissões de acesso)
- Há algum ponto onde a análise foi superficial quando deveria
  ter sido mais específica?

Depois: incorpore as melhorias identificadas. Marque cada
correção com [REVISADO] para que a evolução seja rastreável.

---

## FORMATO DO ENTREGÁVEL

Organize a resposta final em duas partes claramente separadas:

**PARTE 1 — Análise técnica final**
Fases 1 a 4 com todas as revisões da Fase 5 já incorporadas.
Cada seção com título claro, cálculos visíveis, premissas
declaradas.

**PARTE 2 — Registro de iteração**
O que a revisão crítica identificou, o que foi mudado e por quê.
Deve ser legível por um avaliador externo que não acompanhou
a conversa — cada mudança com sua justificativa explícita.

O entregável completo deve demonstrar que context window é um
recurso limitado a ser gerenciado ativamente, não um buffer
a ser preenchido.
