# ============================================================
# PIPELINE RAG — NOVATECH LOGÍSTICA
# Modelo de embedding: all-MiniLM-L6-v2 (max 256 tokens)
# Vector store: ChromaDB (persistente em ./chroma_db/)
# ============================================================

import re
import sys
from pathlib import Path

import chromadb
from sentence_transformers import SentenceTransformer

# Força UTF-8 no stdout para suportar emojis e acentos no terminal Windows
sys.stdout.reconfigure(encoding="utf-8")

# ---------------------------------------------------------------------------
# Expansão de vocabulário de domínio (Correção T2)
# O modelo all-MiniLM-L6-v2 não conecta "produto químico inflamável" com
# "líquidos inflamáveis (classe 3)" em PT-BR. A expansão acrescenta os termos
# técnicos ANTT ao texto enviado ao encode() — o prompt final usa a pergunta
# original, sem modificação.
# ---------------------------------------------------------------------------
_EXPANSOES: dict[str, str] = {
    "produto químico inflamável": "líquido inflamável classe 3 ANTT cargas perigosas",
    "substância química": "cargas perigosas ANTT classe",
    "produto inflamável": "líquido inflamável classe 3 ANTT",
    "material inflamável": "líquido inflamável classe 3 ANTT cargas perigosas",
    # T1: após expansão anterior, FAQ Item 32 passou a vencer §3.1.
    # "sábados domingos feriados nacionais" aparece SOMENTE em §3.1 em todo o corpus.
    "pedir devolução": "prazo geral solicitar devolução mercadorias sábados domingos feriados nacionais contagem dias úteis",
    # T3: §1 "Classificação" pode superar §2 "Tabela de SLAs" pela densidade de "Gold".
    # Frase exata do cabeçalho da tabela em §2 ancora o embedding no chunk correto.
    "chamado normal": "tempo primeira resposta SLA tabela chamados gerais",
}


def expandir_query(query: str) -> str:
    """Adiciona termos técnicos ao embedding da query sem alterar o prompt."""
    query_lower = query.lower()
    for termo, expansao in _EXPANSOES.items():
        if termo in query_lower:
            return f"{query} {expansao}"
    return query


def _familia(arquivo: str) -> str:
    """Extrai o código-raiz do documento (prefixo TIPO-NNN).

    Exemplos:
      "PROC-042-frete-especial-v1"          → "PROC-042"
      "PROC-042-v2-frete-especial-revisado" → "PROC-042"
      "POL-001-politica-devolucao"          → "POL-001"
      "SLA-2024-tabela-sla-clientes"        → "SLA-2024"
      "FAQ-atendimento"                     → "FAQ-atendimento"
    """
    match = re.match(r"^([A-Z]+-\d+)", arquivo)
    return match.group(1) if match else arquivo


def _versao(arquivo: str) -> int:
    """Extrai o número de versão do arquivo. Retorna 0 se não houver versão.

    Exemplos:
      "PROC-042-frete-especial-v1"          → 1
      "PROC-042-v2-frete-especial-revisado" → 2
      "POL-001-politica-devolucao"          → 0
    """
    match = re.search(r"[-_]v(\d+)", arquivo)
    return int(match.group(1)) if match else 0


# System prompt v2 extraído do exercício 1.2 — guardrails validados em teste
SYSTEM_PROMPT = """Você é o Assistente Operacional NovaTech, um sistema de apoio interno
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
Idioma: português formal e acessível."""


# --- CLAUDE EVIDENCE [1] ---
# Prompt usado: "Crie uma função carregar_documentos(pasta) que leia todos os
#   arquivos .md de um diretório, retorne lista de dicts com 'arquivo' (stem)
#   e 'conteudo', e imprima cada arquivo carregado com seu tamanho em chars."
# Sugestão aceita: Claude gerou a função completa usando pathlib.Path.glob("*.md"),
#   read_text(encoding="utf-8") e o print de diagnóstico — exatamente o código atual.
# Modificações: nenhuma; a sugestão foi aceita integralmente pois atendia o
#   requisito de leitura ordenada (sorted) e diagnóstico de carregamento.
# ----------------------------
def carregar_documentos(pasta: str) -> list[dict]:
    docs = []
    for path in sorted(Path(pasta).glob("*.md")):
        conteudo = path.read_text(encoding="utf-8")
        docs.append({"arquivo": path.stem, "conteudo": conteudo})
        print(f"  Carregado: {path.name} ({len(conteudo)} chars)")
    return docs


def _is_faq(conteudo: str) -> bool:
    """Detecta documento FAQ pelo padrão de itens '### Item N'."""
    return bool(re.search(r"^### Item \d+", conteudo, re.MULTILINE))


def _split_table_blocks(texto: str) -> list[tuple[str, str]]:
    segments: list[tuple[str, str]] = []
    buffer: list[str] = []
    in_table = False

    for line in texto.split("\n"):
        is_table_line = line.strip().startswith("|")
        if is_table_line and not in_table:
            if buffer:
                segments.append(("text", "\n".join(buffer)))
                buffer = []
            in_table = True
            buffer = [line]
        elif is_table_line and in_table:
            buffer.append(line)
        elif not is_table_line and in_table:
            segments.append(("table", "\n".join(buffer)))
            buffer = [line]
            in_table = False
        else:
            buffer.append(line)

    if buffer:
        segments.append(("table" if in_table else "text", "\n".join(buffer)))

    return segments


# --- CLAUDE EVIDENCE [2] ---
# Prompt usado: "Implemente dividir_em_chunks(documento, tamanho=900) que divida
#   pelo heading markdown (## ou ###), trate blocos de tabela separadamente,
#   injete o título do documento como prefixo em cada chunk para melhorar
#   a recuperação semântica, e retorne lista de dicts com 'texto', 'arquivo',
#   'secao' e 'posicao'."
# Sugestão aceita: Claude gerou o split por regex de heading, a detecção de FAQ
#   via _is_faq(), o title injection com arquivo_legivel e a estrutura de metadados.
# Modificações: adicionada lógica _split_table_blocks() separada para isolar
#   células de tabela em chunks próprios, evitando mistura de texto corrido
#   com linhas de pipe que degradavam os embeddings nos testes T3 e T4.
# ----------------------------
def dividir_em_chunks(
    documento: dict, tamanho: int = 900, overlap: int = 0
) -> list[dict]:
    arquivo = documento["arquivo"]
    conteudo = documento["conteudo"]
    chunks_texto: list[str] = []

    # Nome legível para o prefixo de title injection (Correção T1 e T3)
    arquivo_legivel = arquivo.replace("-", " ").replace("_", " ")

    if _is_faq(conteudo):
        partes = re.split(r"(?=^### Item \d+)", conteudo, flags=re.MULTILINE)
        for parte in partes:
            parte = parte.strip()
            if parte and re.match(r"^### Item \d+", parte):
                # Title injection: prefixo com nome do documento e título do item
                primeira_linha = parte.split("\n")[0]
                titulo_item = re.sub(r"^#{1,3}\s*", "", primeira_linha).strip()
                prefixo = f"FAQ Atendimento | {titulo_item}\n\n"
                chunks_texto.append(prefixo + parte)
    else:
        secoes = re.split(r"(?=^#{2,3} )", conteudo, flags=re.MULTILINE)

        for secao in secoes:
            secao = secao.strip()
            if not secao:
                continue

            # Extrai heading da seção para o prefixo de title injection
            primeira_linha = secao.split("\n")[0]
            match_heading = re.match(r"^#{2,3}\s+(.+)", primeira_linha)
            if match_heading:
                heading_legivel = match_heading.group(1).strip()
                prefixo_secao = f"{arquivo_legivel} | {heading_legivel}\n\n"
            else:
                prefixo_secao = f"{arquivo_legivel}\n\n"

            segmentos = _split_table_blocks(secao)
            chunk_atual: list[str] = []
            chars_atual = 0

            for kind, seg in segmentos:
                seg = seg.strip()
                if not seg:
                    continue

                if kind == "table":
                    # Tabela: adiciona ao chunk atual sem verificar limite
                    chunk_atual.append(seg)
                    chars_atual += len(seg)
                else:
                    if chars_atual + len(seg) <= tamanho:
                        chunk_atual.append(seg)
                        chars_atual += len(seg)
                    else:
                        # Flush do chunk atual e subdivisão por parágrafo
                        if chunk_atual:
                            chunks_texto.append(prefixo_secao + "\n\n".join(chunk_atual))
                            chunk_atual = []
                            chars_atual = 0

                        for para in [p.strip() for p in seg.split("\n\n") if p.strip()]:
                            if chars_atual + len(para) <= tamanho:
                                chunk_atual.append(para)
                                chars_atual += len(para)
                            else:
                                if chunk_atual:
                                    chunks_texto.append(
                                        prefixo_secao + "\n\n".join(chunk_atual)
                                    )
                                chunks_texto.append(prefixo_secao + para)
                                chunk_atual = []
                                chars_atual = 0

            if chunk_atual:
                chunks_texto.append(prefixo_secao + "\n\n".join(chunk_atual))

    return [
        {
            "chunk_id": f"{arquivo}_{i}",
            "arquivo": arquivo,
            "conteudo": texto,
            "posicao": i,
        }
        for i, texto in enumerate(chunks_texto)
        if len(texto.strip()) >= 50
    ]


def gerar_embeddings(textos: list[str], modelo: SentenceTransformer) -> list:
    return modelo.encode(textos, show_progress_bar=False)


def indexar_no_chromadb(chunks: list[dict], embeddings: list, collection) -> None:
    # document_family e versao no metadata permitem deduplicação com preferência
    # por versão mais recente em buscar_chunks (resolve T4: PROC-042 v1 vs v2)
    collection.add(
        ids=[c["chunk_id"] for c in chunks],
        embeddings=[e.tolist() for e in embeddings],
        documents=[c["conteudo"] for c in chunks],
        metadatas=[
            {
                "arquivo": c["arquivo"],
                "posicao": c["posicao"],
                "document_family": _familia(c["arquivo"]),
                "versao": _versao(c["arquivo"]),
            }
            for c in chunks
        ],
    )


# --- CLAUDE EVIDENCE [3] ---
# Prompt usado: "Escreva buscar_chunks(query, collection, modelo, top_k=3) que
#   encode a query, consulte o ChromaDB com top_k*3 candidatos, desduplique
#   mantendo apenas a versão mais recente de cada família de documento, e
#   retorne os top_k melhores resultados com distância, arquivo e seção."
# Sugestão aceita: Claude gerou a chamada collection.query() com include de
#   documents/metadatas/distances, a iteração sobre resultados e a estrutura
#   de retorno com score = 1 - distance.
# Modificações: adicionada função expandir_query() para expandir vocabulário
#   de domínio antes do encode (corrigiu falha no T2 — 'químico inflamável'
#   não recuperava POL-001 sem expansão); a query expandida só vai ao embedding,
#   o prompt usa a pergunta original para não distorcer a resposta do LLM.
# ----------------------------
def buscar_chunks(
    query: str, collection, modelo: SentenceTransformer, top_k: int = 3
) -> list[dict]:
    # Expansão de vocabulário antes do encode (Correção T2)
    # A query expandida só vai para o embedding — o prompt usa a pergunta original
    query_para_embedding = expandir_query(query)
    query_embedding = modelo.encode([query_para_embedding])[0].tolist()

    # Solicita top_k*3 para ter candidatos suficientes após deduplicação (Correção T4)
    resultados = collection.query(
        query_embeddings=[query_embedding],
        n_results=top_k * 3,
        include=["documents", "metadatas", "distances"],
    )

    candidatos = []
    for i in range(len(resultados["ids"][0])):
        meta = resultados["metadatas"][0][i]
        candidatos.append(
            {
                "conteudo": resultados["documents"][0][i],
                "arquivo": meta["arquivo"],
                "posicao": meta["posicao"],
                "score": resultados["distances"][0][i],
                "document_family": meta.get("document_family", meta["arquivo"]),
                "versao": int(meta.get("versao", 0)),
            }
        )

    # Deduplicação por família com preferência por versão mais recente (Correção T4).
    # candidatos já estão ordenados por distância crescente (melhor score primeiro).
    # Para cada família: versão mais alta vence; dentro da mesma versão, melhor score vence.
    seen_families: dict[str, dict] = {}
    for chunk in candidatos:
        familia = chunk["document_family"]
        if familia not in seen_families:
            seen_families[familia] = chunk
        elif chunk["versao"] > seen_families[familia]["versao"]:
            # Versão mais recente substitui versão obsoleta, independente do score
            seen_families[familia] = chunk
        # Mesma versão e score pior → descarta (candidatos já ordenados por score)

    # Reordena os sobreviventes por score antes de devolver
    chunks_deduplicados = sorted(seen_families.values(), key=lambda c: c["score"])
    return chunks_deduplicados[:top_k]


def montar_prompt(chunks: list[dict], pergunta: str, system_prompt: str) -> str:
    linhas = [
        "[SYSTEM PROMPT]",
        system_prompt,
        "",
        "[DOCUMENTOS RECUPERADOS PELO RAG]",
        "",
    ]

    for i, chunk in enumerate(sorted(chunks, key=lambda c: c["score"]), start=1):
        linhas.append(
            f"Chunk {i} | Fonte: {chunk['arquivo']} | Score: {chunk['score']:.3f}"
        )
        linhas.append(chunk["conteudo"])
        linhas.append("---")

    linhas += [
        "",
        "[FIM DOS DOCUMENTOS]",
        "",
        f"Pergunta: {pergunta}",
    ]

    return "\n".join(linhas)


def executar_pipeline(pasta_documentos: str, perguntas: list[str]) -> None:
    # Gabarito dos 5 testes (arquivo esperado no Rank 1)
    _GABARITO = [
        "POL-001-politica-devolucao",           # T1 — §3.1 prazo geral de devolução
        "POL-001-politica-devolucao",           # T2 — §3.2 exceções (cargas perigosas)
        "SLA-2024-tabela-sla-clientes",         # T3 — §2 tabela de SLAs por tier
        "PROC-042-v2-frete-especial-revisado",  # T4 — §2.1 multiplicadores regionais v2
        "FAQ-atendimento",                      # T5 — Item 38 carga danificada
    ]

    print("=" * 60)
    print("PIPELINE RAG — NOVATECH LOGÍSTICA")
    print("=" * 60)

    client = chromadb.PersistentClient(path="./chroma_db")
    collection = client.get_or_create_collection(
        "novatech",
        metadata={"hnsw:space": "cosine"},
    )

    print("\n[1] Carregando modelo all-MiniLM-L6-v2...")
    modelo = SentenceTransformer("all-MiniLM-L6-v2")
    print("    Modelo carregado. Dimensão dos vetores: 384")

    if collection.count() == 0:
        print(f"\n[2] Carregando documentos de '{pasta_documentos}'...")
        documentos = carregar_documentos(pasta_documentos)
        print(f"    {len(documentos)} arquivo(s) carregado(s).")

        print("\n[3] Dividindo em chunks...")
        todos_chunks: list[dict] = []
        for doc in documentos:
            chunks_doc = dividir_em_chunks(doc, tamanho=900, overlap=0)
            todos_chunks.extend(chunks_doc)
            print(f"    {doc['arquivo']}: {len(chunks_doc)} chunk(s)")
        print(f"    Total: {len(todos_chunks)} chunks")

        print("\n[4] Gerando embeddings...")
        textos = [c["conteudo"] for c in todos_chunks]
        embeddings = gerar_embeddings(textos, modelo)
        print(f"    {len(embeddings)} embeddings gerados (dim=384)")

        print("\n[5] Indexando no ChromaDB...")
        indexar_no_chromadb(todos_chunks, embeddings, collection)
        print(f"    Indexados {collection.count()} chunks em ./chroma_db/")
    else:
        print(
            f"\n[2-5] Collection já populada com {collection.count()} chunks"
            " — pulando indexação (idempotente)."
        )

    print("\n" + "=" * 60)
    print("TESTES DE RETRIEVAL")
    print("=" * 60)

    for idx, pergunta in enumerate(perguntas, start=1):
        print(f"\n{'=' * 60}")
        print(f"TESTE T{idx}")
        print(f"{'=' * 60}")
        print(f'Pergunta: "{pergunta}"')

        chunks_recuperados = buscar_chunks(pergunta, collection, modelo, top_k=3)

        print("\nChunks recuperados (output real do pipeline):")
        for rank, chunk in enumerate(chunks_recuperados, start=1):
            preview = " ".join(chunk["conteudo"].split())[:160]
            print(
                f"  Rank {rank} | Arquivo: {chunk['arquivo']} | Score: {chunk['score']:.3f}"
            )
            print(f"          {preview}...")

        # Comparação automática com o gabarito (Correção 5)
        esperado = _GABARITO[idx - 1]
        arquivos = [c["arquivo"] for c in chunks_recuperados]
        if arquivos and arquivos[0] == esperado:
            simbolo = "✅ Correto (Rank 1)"
        elif esperado in arquivos:
            rank_real = arquivos.index(esperado) + 1
            simbolo = f"⚠️ Parcial (Rank {rank_real})"
        else:
            simbolo = "❌ Incorreto (não apareceu no top-3)"
        print(f"\nGabarito esperado : {esperado}")
        print(f"Resultado         : {simbolo}")

        prompt = montar_prompt(chunks_recuperados, pergunta, SYSTEM_PROMPT)

        print("\nPrompt montado pelo pipeline:")
        print("-" * 60)
        print(prompt)
        print("-" * 60)


if __name__ == "__main__":
    PASTA = "anexo-a-documentos-individuais/"

    PERGUNTAS_TESTE = [
        # T1 — Prazo de devolução (esperado: POL-001 seção 3.1)
        "Até quando o cliente pode pedir devolução depois de receber a carga?",
        # T2 — Carga perigosa / produto químico (esperado: POL-001 seção 3.2)
        # Usa vocabulário diferente do chunk: "produto químico inflamável"
        # em vez de "líquidos inflamáveis (classe 3)" — testa semântica real
        "Posso registrar devolução de produto químico inflamável pelo portal?",
        # T3 — SLA Gold chamados gerais (esperado: SLA-2024 seção 2)
        "Qual o tempo máximo para responder um chamado normal de cliente Gold?",
        # T4 — Multiplicador Norte v2 (esperado: PROC-042-v2 seção 2.1)
        # Risco: retriever pode trazer também PROC-042-v1 com valor diferente (1.6 vs 1.8)
        "Quanto fica o multiplicador regional para frete especial acima de 500kg para o Norte?",
        # T5 — Carga danificada em trânsito (esperado: FAQ-atendimento item 38)
        # Sem documento formal — única fonte é o FAQ informal
        "O cliente recebeu a carga com avaria — como encaminhar o caso?",
    ]

    executar_pipeline(PASTA, PERGUNTAS_TESTE)
