Plano — Exercício 1.3: Pipeline RAG NovaTech
Context
O exercício requer a construção de um pipeline RAG funcional para a NovaTech Logística, usando ChromaDB + sentence-transformers (all-MiniLM-L6-v2). O objetivo é validar o retrieval semântico sobre 5 documentos internos antes de investir em licenças Azure.

A pasta anexo-a-documentos-individuais/ referenciada no exercício não existe — os 5 arquivos estão na raiz do projeto. Precisamos criar essa pasta dentro de exercicio_1.3/ e copiar os arquivos para lá.

Fase 1 — Estratégia de Chunking
Análise por arquivo
POL-001-politica-devolucao.md — Misto (texto corrido + lista numerada + listas de exceções)

Estratégia: por subseção (##/###), seção 3.2 (exceções) como chunk único preservando todas as 3 categorias
Tabela implícita em 3.5 (regras de custo) → chunk único
Tamanho alvo: ~200 tokens / ~1.000 chars | Overlap: 0 (seções são contextos próprios)
Risco: exceções de 3.2 podem ser confundidas com a regra geral se forem separadas
PROC-042-frete-especial-v1.md — Misto (fórmula + tabela regional + regras)

Estratégia: por seção, tabela de multiplicadores regionais como chunk único incluindo cabeçalho
Tamanho alvo: ~150 tokens / ~750 chars | Overlap: 0
Risco: multiplicadores v1 conflitam com v2; embeddings próximos podem confundir retriever
PROC-042-v2-frete-especial-revisado.md — Mesmo padrão do v1 + disposições transitórias

Estratégia: por seção, tabela atualizada como chunk único; seção 5 (disposições) com data explícita no texto
Tamanho alvo: ~150 tokens / ~750 chars | Overlap: 0
Risco: disposições transitórias contêm data de corte (01/12/2023) que define qual versão usar
SLA-2024-tabela-sla-clientes.md — Tabular dominante (2 tabelas + lista de critérios)

Estratégia: por seção; cada tabela como chunk único COM cabeçalho de colunas; lista de critérios de incidente crítico como chunk único
Tamanho alvo: ~200 tokens / ~1.000 chars | Overlap: 0
Risco: tabela de SLA tem 6 linhas × 3 colunas — se cortada perde-se o mapeamento tier→SLA
FAQ-atendimento.md — Q&A (lista numerada, itens autocontidos)

Estratégia: por item de FAQ (pergunta + resposta = 1 chunk); nunca cruzar itens
Tamanho alvo: ~100 tokens / ~500 chars | Overlap: 0
Risco: FAQ é informal e não validado — metadata deve sinalizar isso
Tabela de decisão
Arquivo	Estrutura dominante	Estratégia	Tamanho alvo	Overlap	Risco
POL-001	Misto (texto + listas + procedimento)	Por subseção ##/###, tabela de custos como bloco único	~200 tokens / ~1000 chars	0	Exceções (3.2) devem permanecer juntas
PROC-042-v1	Fórmula + tabela + regras	Por seção, tabela regional como chunk único	~150 tokens / ~750 chars	0	Multiplicadores desatualizados vs v2
PROC-042-v2	Fórmula + tabela + regras + disposições	Por seção, tabela atualizada como chunk único	~150 tokens / ~750 chars	0	Data de corte nas disposições transitórias
SLA-2024	Tabular dominante	Por seção; tabelas completas (cabeçalho + dados) como chunks únicos	~200 tokens / ~1000 chars	0	Tabela larga perde mapeamento se cortada
FAQ	Q&A numerado	Por item (pergunta + resposta = 1 chunk)	~100 tokens / ~500 chars	0	Fonte informal — sinalizar no metadata
Fase 2 — Implementação do Pipeline
Arquivo de saída
exercicio_1.3/pipeline_rag.py (rodado de dentro de exercicio_1.3/)

Passos de setup
Criar exercicio_1.3/anexo-a-documentos-individuais/ e copiar os 5 arquivos .md da raiz
Implementar pipeline_rag.py com a estrutura exigida pelo exercício
Implementação das funções
carregar_documentos(pasta)

pathlib.Path(pasta).glob('*.md') em ordem alfabética
Retorna [{'arquivo': stem, 'conteudo': text}]
Encoding UTF-8
dividir_em_chunks(documento, tamanho, overlap)

Detecta blocos de tabela markdown (linhas com |) — mantém como bloco atômico
Detecta itens de FAQ numerados (^\d+\.) — cada item = 1 chunk
Para demais conteúdo: split por headings ##/###, preservando o título no chunk
Se uma seção exceder tamanho tokens (estimado via len/4), subdivide por parágrafo
Retorna [{'chunk_id': f'{arquivo}_{i}', 'arquivo': arquivo, 'conteudo': texto, 'posicao': i}]
gerar_embeddings(textos, modelo)

modelo.encode(textos) — retorna array numpy 384-dim
Limite real: 256 tokens; chunks devem ficar abaixo de 200 tokens (margem de segurança)
indexar_no_chromadb(chunks, embeddings, collection)

collection.add(ids=[...], embeddings=[...], documents=[...], metadatas=[...])
metadata: {'arquivo': ..., 'posicao': ...}
buscar_chunks(query, collection, modelo, top_k=3)

Embed da query + collection.query(query_embeddings=..., n_results=top_k)
Retorna lista de dicts com 'conteudo', 'arquivo', 'posicao', 'score'
Nota: ChromaDB retorna distância (menor = mais similar), não similaridade
montar_prompt(chunks, pergunta, system_prompt)

Formato exigido: SYSTEM PROMPT → DOCUMENTOS RECUPERADOS (com rank/arquivo/score) → Pergunta
Chunks ordenados por score crescente (mais relevante primeiro)
Inclui system_prompt dos guardrails do exercício 1.2
executar_pipeline(pasta_documentos, perguntas)

Cria/reutiliza ChromaDB persistente em ./chroma_db/
Idempotência: verifica collection.count() > 0 antes de reindexar
Imprime: nº chunks por arquivo, top-3 chunks com score para cada query, prompt montado
Idempotência
client = chromadb.PersistentClient(path="./chroma_db")
collection = client.get_or_create_collection("novatech", metadata={"hnsw:space": "cosine"})
if collection.count() == 0:
    # indexar
Fase 3 — Gabarito dos 5 Testes
Perguntas escolhidas com linguagem de atendente, não cópia do chunk:

ID	Pergunta	Chunk/arquivo esperado	Resposta correta esperada
T1	"Até quando o cliente pode pedir devolução depois de receber a carga?"	POL-001-A	7 dias úteis após recebimento confirmado no sistema
T2	"Posso registrar devolução de produto químico inflamável pelo portal?"	POL-001-B	Não — cargas perigosas não seguem processo padrão; acionar ramal 4500
T3	"Qual o tempo máximo para responder um chamado normal de cliente Gold?"	SLA-2024-B	Resposta em até 2h úteis, resolução em até 24h úteis
T4	"Quanto fica o multiplicador regional para frete especial acima de 500kg para o Norte?"	PROC-042v2-B	Norte: multiplicador 1.8 (versão revisada nov/2023)
T5	"O cliente recebeu a carga com avaria — como encaminhar o caso?"	FAQ-38	Registrar ocorrência em até 48h com fotos; encaminhar para sinistros@novatech.com.br
Nota: T2 usa "produto químico inflamável" (vocabulário diferente do chunk que usa "líquidos inflamáveis / classe 3") — testa semântica real. T4 usa "Norte" que é o valor mais alto (1.8) — distingue das versões.

Fase 4 — Execução e Documentação
Após implementar, rodar:

cd exercicio_1.3
python pipeline_rag.py
Copiar output real do terminal para o entregável. Não simular resultados.

Fase 5 — Problemas Esperados
Com base na análise dos documentos, os problemas mais prováveis são:

Ambiguidade PROC-042 v1 vs v2 — multiplicadores similares semanticamente; retriever pode retornar ambos
FAQ como fonte — FAQ-38 (carga danificada) não tem documento formal; pipeline pode retornar chunk com score razoável mas fonte não confiável
Estrutura de Arquivos a Criar
exercicio_1.3/
├── pipeline_rag.py               ← implementação principal
├── anexo-a-documentos-individuais/
│   ├── POL-001-politica-devolucao.md
│   ├── PROC-042-frete-especial-v1.md
│   ├── PROC-042-v2-frete-especial-revisado.md
│   ├── SLA-2024-tabela-sla-clientes.md
│   └── FAQ-atendimento.md
└── chroma_db/                    ← criado pelo pipeline na primeira execução
Verificação
pip install chromadb sentence-transformers (ou confirmar versões instaladas)
cd exercicio_1.3 && python pipeline_rag.py — deve imprimir sem erros:
Lista de arquivos carregados com nº de chunks por arquivo
Top-3 chunks com score para cada uma das 5 perguntas
Prompt completo montado para cada pergunta
Verificar idempotência: rodar 2x e confirmar que o nº de chunks não duplica
Verificar que tabelas não foram cortadas conferindo chunks de SLA-2024 e PROC-042
Nota sobre Copilot Evidence
O exercício exige blocos # --- COPILOT EVIDENCE --- com screenshots de uso do Copilot. Como a implementação será feita com Claude Code, o usuário precisará:

Preencher os prompts usados nos blocos de evidência
Adicionar screenshots do painel do Copilot (se usou Copilot em alguma função)
Ou documentar que usou Claude Code como ferramenta de IA e descrever o julgamento técnico aplicado
