```markdown
# Prompt — Exercício 1.3
# Construção de Pipeline RAG com Ferramentas Open-Source

Atue como engenheiro sênior de IA com experiência prática em
pipelines RAG, embeddings e vector stores. Foco total em código
que executa — não pseudocódigo, não abstrações sem explicação.

Trabalhe em fases. Ao final de cada fase, aponte o que pode
estar fraco antes de continuar.

---

## CONTEXTO DO PROJETO

**Objetivo:** Prova de conceito funcional de pipeline RAG para
a NovaTech Logística antes de investir em licenças Azure.
**Linguagem:** Python
**Stack prescrita:**
- Vector store: ChromaDB (`pip install chromadb`)
- Embeddings: sentence-transformers, modelo `all-MiniLM-L6-v2`
  (`pip install sentence-transformers`)
- Orquestração: código manual ou LangChain (ver aviso abaixo)
- Geração: Claude via chat (manual, não via API)

**Aviso sobre LangChain:** Se usar LangChain, documente linha
a linha o que cada abstração faz internamente. Para cada método
de alto nível utilizado (ex: `.similarity_search()`), adicione
um comentário explicando a chamada equivalente sem o framework.
Usar LangChain sem entender o que está abstraído é um red flag
explícito no critério de avaliação deste exercício.

**Alternativa aceita:** FAISS em vez de ChromaDB, Ollama para
embeddings locais. Se substituir, justifique a troca no Bloco 1.

**Documentos de entrada:** Anexo A — 5 arquivos `.md` na pasta
`anexo-a-documentos-individuais/`. O pipeline deve ler esses
arquivos do disco, não trabalhar com texto hardcoded.

**Gabarito de referência:** Anexo B — mapa de cobertura com
chunks esperados por pergunta. Use para validar o retrieval.

---

## FASE 1 — Estratégia de chunking (antes de qualquer código)

Antes de implementar, defina a estratégia de chunking para
os 5 arquivos `.md` do Anexo A. Esta decisão é parte central
da avaliação — "512 tokens fixos" sem justificativa é red flag.

Para cada tipo de conteúdo presente nos arquivos do Anexo A,
responda:

1. **Qual estrutura o documento tem?**
   É texto corrido, tabela, lista numerada, misto?
   A estrutura muda a estratégia.

2. **Qual estratégia de chunking usar e por quê?**
   Considere: chunk por seção/heading (`##`), chunk por
   parágrafo, chunk por linha de tabela, chunk fixo com
   overlap, ou combinação.
   Conecte a escolha ao tipo de pergunta que o atendente fará.

3. **Qual tamanho de chunk e overlap?**
   Justifique pelo modelo de embedding escolhido
   (all-MiniLM-L6-v2 tem limite de 256 tokens por padrão —
   chunks maiores são truncados silenciosamente).
   Declare o tamanho em tokens e em caracteres aproximados.

4. **O que NÃO cortar no meio?**
   Tabelas não podem ser quebradas entre chunks — o cabeçalho
   de coluna e os valores precisam estar no mesmo chunk.
   Listas numeradas de procedimentos não devem ser separadas
   do seu contexto de título.

Produza ao final uma tabela de decisão:

| Arquivo | Estrutura dominante | Estratégia | Tamanho alvo | Overlap | Risco |
|---|---|---|---|---|---|

---

## FASE 2 — Implementação do pipeline

Implemente o pipeline completo em um único arquivo
`pipeline_rag.py`. O arquivo deve rodar com:

```bash
python pipeline_rag.py
```

e imprimir saída legível de cada etapa sem erros.

**Estrutura obrigatória do código:**

```python
# ============================================================
# PIPELINE RAG — NOVATECH LOGÍSTICA
# Modelo de embedding: all-MiniLM-L6-v2 (max 256 tokens)
# Vector store: ChromaDB (persistente em ./chroma_db/)
# ============================================================

import os
from pathlib import Path
from sentence_transformers import SentenceTransformer
import chromadb

# --- COPILOT EVIDENCE [1] ---
# Prompt usado: "[cole o prompt exato que você deu ao Copilot]"
# Sugestão aceita: [descreva o que o Copilot gerou]
# Modificações: [o que você alterou e por quê]
# ----------------------------
def carregar_documentos(pasta: str) -> list[dict]:
    """
    Lê todos os arquivos .md da pasta informada.
    Retorna lista de dicts com campos:
      - 'arquivo': nome do arquivo sem extensão
      - 'conteudo': texto completo do arquivo

    Implementação: usa pathlib.Path.glob('*.md').
    Não usa LangChain document loaders — leitura direta
    com open() para manter controle explícito do encoding.
    """
    pass


# --- COPILOT EVIDENCE [2] ---
# Prompt usado: "[cole o prompt exato que você deu ao Copilot]"
# Sugestão aceita: [descreva o que o Copilot gerou]
# Modificações: [o que você alterou e por quê]
# ----------------------------
def dividir_em_chunks(documento: dict,
                      tamanho: int,
                      overlap: int) -> list[dict]:
    """
    Divide o conteúdo de um documento em chunks.
    Retorna lista de dicts com campos:
      - 'chunk_id': identificador único (arquivo_índice)
      - 'arquivo': nome do arquivo de origem
      - 'conteudo': texto do chunk
      - 'posicao': índice do chunk no documento

    IMPORTANTE: Esta função deve respeitar a estratégia
    definida na Fase 1. Documente aqui se a estratégia
    é por heading, por parágrafo ou por tamanho fixo.

    Para tabelas: explique como evita cortar no meio.
    Para headings: explique como preserva o contexto
    do título no chunk filho.
    """
    pass


def gerar_embeddings(textos: list[str],
                     modelo: SentenceTransformer) -> list:
    """
    Recebe lista de strings, retorna lista de vetores numpy.

    Dimensão dos vetores: 384 (all-MiniLM-L6-v2).
    Limite de tokens por entrada: 256 (truncamento silencioso
    acima disso — por isso chunks devem ser menores que 200
    tokens como margem de segurança).

    Métrica de similaridade usada pelo ChromaDB por padrão:
    cosine similarity. Scores variam de -1 a 1; na prática
    documentos relevantes ficam acima de 0.3.
    """
    pass


def indexar_no_chromadb(chunks: list[dict],
                        embeddings: list,
                        collection) -> None:
    """
    Persiste chunks e embeddings no ChromaDB.

    O ChromaDB armazena por chunk:
      - embedding (vetor 384-dim)
      - document (texto do chunk — campo 'conteudo')
      - metadata (dict com 'arquivo' e 'posicao')
      - id (string única — campo 'chunk_id')

    Metadados são filtráveis em buscas — por isso 'arquivo'
    está em metadata e não só no texto.
    """
    pass


# --- COPILOT EVIDENCE [3] ---
# Prompt usado: "[cole o prompt exato que você deu ao Copilot]"
# Sugestão aceita: [descreva o que o Copilot gerou]
# Modificações: [o que você alterou e por quê]
# ----------------------------
def buscar_chunks(query: str,
                  collection,
                  modelo: SentenceTransformer,
                  top_k: int = 3) -> list[dict]:
    """
    Recebe pergunta em linguagem natural.
    Retorna top_k chunks mais similares com campos:
      - 'conteudo': texto do chunk
      - 'arquivo': arquivo de origem
      - 'posicao': índice no documento original
      - 'score': distância cosine (menor = mais similar
        no ChromaDB — atenção: ChromaDB retorna distância,
        não similaridade. Score 0.0 = idêntico, 2.0 = oposto)

    O embedding da query usa o mesmo modelo dos documentos —
    nunca misturar modelos de embedding entre indexação e busca.
    """
    pass


def montar_prompt(chunks: list[dict],
                  pergunta: str,
                  system_prompt: str) -> str:
    """
    Monta o prompt completo para envio ao LLM.
    Estrutura:
      [SYSTEM PROMPT]
      {system_prompt}

      [DOCUMENTOS RECUPERADOS]
      Chunk 1 | Fonte: {arquivo} | Score: {score:.3f}
      {conteudo}
      ---
      Chunk 2 | ...
      [FIM DOS DOCUMENTOS]

      Pergunta: {pergunta}

    Os chunks devem aparecer ordenados por score crescente
    (mais relevante primeiro no ChromaDB).
    O system_prompt inclui os guardrails definidos no 1.2.
    """
    pass


def executar_pipeline(pasta_documentos: str,
                      perguntas: list[str]) -> None:
    """
    Orquestra o pipeline completo:
    1. Carrega documentos do Anexo A
    2. Divide em chunks conforme estratégia da Fase 1
    3. Gera embeddings
    4. Indexa no ChromaDB (persiste em ./chroma_db/)
    5. Para cada pergunta: busca + monta prompt + imprime

    Imprime saída estruturada de cada etapa para verificação.
    """
    pass


if __name__ == "__main__":
    PASTA = "anexo-a-documentos-individuais/"

    PERGUNTAS_TESTE = [
        # Cole aqui as 5 perguntas do gabarito da Fase 3
    ]

    executar_pipeline(PASTA, PERGUNTAS_TESTE)
```

**Requisitos de implementação:**

- O pipeline deve ser idempotente: rodar duas vezes não
  deve duplicar chunks no ChromaDB. Implemente verificação
  se a collection já existe antes de reindexar.
- Imprima o número de chunks gerados por arquivo após
  a divisão — isso permite verificar se o chunking
  está funcionando como esperado.
- Para cada busca, imprima os top-3 chunks com score
  antes de montar o prompt — isso é evidência do retrieval.

---

## FASE 3 — Gabarito dos 5 testes

Antes de executar os testes, defina as 5 perguntas baseadas
no mapa de cobertura do Anexo B.

**Critérios para boas perguntas de teste:**
- Cada pergunta deve ter exatamente um chunk correto
  como resposta esperada (se duas perguntas apontam para
  o mesmo chunk, redesenhe uma delas)
- Use linguagem que um atendente usaria naturalmente —
  não copie o texto do chunk palavra por palavra
  (isso testaria keyword matching, não semântica)
- Inclua pelo menos uma pergunta com vocabulário
  diferente do chunk (ex: chunk diz "resolução" e
  a pergunta usa "prazo para resolver") para testar
  se o embedding captura semântica real

Produza o gabarito antes de rodar o pipeline:

| ID | Pergunta | Chunk/arquivo esperado | Resposta correta esperada |
|---|---|---|---|
| T1 | | | |
| T2 | | | |
| T3 | | | |
| T4 | | | |
| T5 | | | |

---

## FASE 4 — Execução e documentação dos testes

Execute `python pipeline_rag.py` e documente cada teste
com o output real do terminal. Não simule resultados.

Para cada teste, use este template:

```
═══════════════════════════════════════════
TESTE T[N] — [título curto]
═══════════════════════════════════════════
Pergunta: "[texto exato enviado ao pipeline]"

Chunks recuperados (output real do pipeline):
  Rank 1 | Arquivo: [nome] | Score: [X.XXX]
          [primeiras 80 palavras do chunk]

  Rank 2 | Arquivo: [nome] | Score: [X.XXX]
          [primeiras 80 palavras do chunk]

  Rank 3 | Arquivo: [nome] | Score: [X.XXX]
          [primeiras 80 palavras do chunk]

Gabarito esperado: chunk de [arquivo esperado]
Chunk esperado apareceu em: Rank [N] / Não apareceu

Resultado: ✅ Correto (rank 1) / ⚠️ Parcial (rank 2-3) /
           ❌ Incorreto (não apareceu no top-3)

Prompt montado pelo pipeline:
[cole aqui o prompt completo gerado pela função montar_prompt]

Resposta obtida no Claude (cole aqui):
[abra nova conversa no Claude, cole o prompt acima,
 copie a resposta completa]

Avaliação da resposta:
- Factualmente correta: Sim / Não / Parcialmente
- Citou fonte: Sim / Não
- Respeitou guardrail "não inventou": Sim / Não
- Respeitou guardrail "escalou quando sem resposta": S/N/NA
```

Após os 5 testes, produza a tabela consolidada:

| Teste | Pergunta | Chunk esperado | Rank recuperado | Retrieval | Resposta Claude |
|---|---|---|---|---|---|
| T1 | | | | ✅/⚠️/❌ | ✅/⚠️/❌ |
| T2 | | | | | |
| T3 | | | | | |
| T4 | | | | | |
| T5 | | | | | |
| **Score** | | | | **/5** | **/5** |

---

## FASE 5 — Identificação de problemas reais

O rubric exige ao menos 2 problemas derivados dos testes —
não teóricos, não inventados. Cada problema deve ter
evidência direta nos resultados da Fase 4.

Para cada problema, documente:

```
PROBLEMA [N]
Evidência: Teste T[X] — [o que o output mostrou]
O que aconteceu: [comportamento observado do retrieval]
Exemplo concreto:
  Pergunta: "[texto]"
  Recuperou: [arquivo/chunk] com score [X.XXX]
  Deveria ter recuperado: [arquivo/chunk esperado]
Por que aconteceu: [análise técnica da causa]
  Hipótese 1: [ex: vocabulário mismatch — chunk usa "resolução",
    pergunta usa "prazo para resolver", embedding não capturou
    a equivalência semântica neste domínio técnico]
  Hipótese 2: [se houver]
Impacto operacional: o atendente receberia [descreva a
  resposta incorreta ou incompleta que o LLM produziria]
Correção proposta: [técnica concreta]
  Ex: "Adicionar o título da seção ao texto embedado de cada
  chunk aumenta a especificidade semântica sem aumentar o
  tamanho do chunk: f'{titulo}: {conteudo}'"
  Ex: "Separar a regra geral da exceção em chunks distintos
  no arquivo POL-001 evita que uma busca por 'carga perigosa'
  retorne o chunk completo em vez do trecho relevante"
```

**Problemas válidos (o que procurar nos outputs):**
- Chunk com score baixo para pergunta que deveria ser óbvia
  (indica problema de embedding ou chunking muito grande)
- Dois chunks com scores próximos gerando ambiguidade
  (indica granularidade de chunk inadequada)
- Pergunta com sinônimo não recupera o chunk correto
  (indica limitação do modelo all-MiniLM-L6-v2 em PT-BR)
- Tabela retornada inteira quando só uma linha era relevante
  (indica necessidade de chunking mais granular)
- Score de distância baixo para chunk irrelevante
  (falso positivo — indica problema de representação)

Se todos os testes passarem sem problemas observáveis,
reformule uma pergunta com linguagem indireta ou sinônimos
e documente o comportamento resultante como caso adversarial.

---

## FASE 6 — Evidências de Copilot

Consolide todas as evidências de uso do Copilot em uma
seção dedicada do entregável.

**Para cada função gerada com auxílio do Copilot:**

```
FUNÇÃO: [nome da função]
Screenshot: [número do screenshot — ex: Screenshot Copilot-1]
Prompt dado ao Copilot: "[texto exato do prompt usado]"
O que o Copilot sugeriu: [descreva a sugestão]
O que foi aceito: [parte ou totalidade da sugestão]
O que foi modificado: [o que você alterou e por quê]
Julgamento técnico aplicado: [como você avaliou se a
  sugestão estava correta antes de aceitar]
```

**Screenshots obrigatórios:** ao menos 2 screenshots do
painel do Copilot mostrando sugestão sendo aceita.
Legenda de cada screenshot:
- "Copilot-1: geração da função [nome] — sugestão aceita
  com modificação em [linha/bloco específico]"

O objetivo desta seção é demonstrar que o Copilot foi
usado como ferramenta com julgamento técnico — não como
gerador de código aceito sem revisão.

---

## FORMATO DO ENTREGÁVEL FINAL

**BLOCO 1 — Decisões técnicas**
- Tabela de estratégia de chunking por arquivo (Fase 1)
- Justificativa da stack (se diferente da prescrita)
- Comando de instalação com versões exatas:
  `pip install chromadb==X.X sentence-transformers==X.X`

**BLOCO 2 — Código**
- Arquivo `pipeline_rag.py` completo e funcional
- Cada função implementada com docstring de implementação
- Blocos `# --- COPILOT EVIDENCE ---` nas funções assistidas
- Output real do terminal ao rodar o pipeline
  (copie do terminal — não simule)

**BLOCO 3 — Testes e análise**
- Gabarito dos 5 testes definido antes da execução (Fase 3)
- 5 templates de teste preenchidos com output real (Fase 4)
- Tabela consolidada com score de retrieval e de resposta
- 2+ problemas documentados no formato da Fase 5

**BLOCO 4 — Evidências de Copilot**
- Seção consolidada com documentação de cada função assistida
- Screenshots numerados com legendas (mínimo 2)

O entregável deve ser verificável por um avaliador que não
rodou o código. O output real do terminal e os screenshots
são as evidências primárias — sem eles, os critérios
"pipeline funcional" e "Copilot evidenciado" não podem
ser verificados.
```
