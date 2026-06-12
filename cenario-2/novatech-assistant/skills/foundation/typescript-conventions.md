---
name: typescript-conventions
description: Siga as convenções TypeScript do projeto ao gerar este código
---

# TypeScript Conventions (Foundation)

## Quando usar

Use esta skill em qualquer geração ou revisão de código TypeScript no repositório NovaTech Assistant.
Ela cobre regras de linguagem, imports, async, logging e tipagem de erro para endpoint de query, serviços e testes.
Para regras detalhadas de tratamento de erro e estrutura de pastas, referencie as skills irmãs:
- skills/foundation/error-handling.md
- skills/foundation/project-structure.md

## Stack (confirmada no repo)

- TypeScript 5.5 com strict mode ativo.
- Módulos ESNext (sem CommonJS).
- Testes com Vitest.
- Validação com Zod.
- Build com tsc -p .
- Lint por script eslint ., mas sem arquivo de configuração ESLint versionado neste momento.

## Regras

### R1 - Tipos: nunca usar any

**Enforcement:** strict no tsconfig.json + revisão de código (e, quando configurado, @typescript-eslint/no-explicit-any).

✅ DO
```typescript
import { z } from "zod";

const QueryInput = z.object({
	tenantId: z.string().min(1),
	question: z.string().min(3),
});

export function parseQueryInput(payload: unknown) {
	return QueryInput.parse(payload);
}
```

❌ DON'T
```typescript
export function parseQueryInput(payload: any) {
	return {
		tenantId: payload.tenantId,
		question: payload.question,
	};
}
```

### R2 - Async: preferir async/await e nunca deixar promise flutuando

**Enforcement:** revisão de código (e, quando configurado, @typescript-eslint/no-floating-promises).

✅ DO
```typescript
type RetrievalService = {
	search(question: string): Promise<string[]>;
};

export async function runQuery(
	question: string,
	retrieval: RetrievalService,
): Promise<string[]> {
	const chunks = await retrieval.search(question);
	return chunks;
}
```

❌ DON'T
```typescript
export function runQuery(question: string, retrieval: { search(q: string): Promise<string[]> }) {
	retrieval.search(question).then((chunks) => {
		return chunks;
	});
}
```

### R3 - Logging: não usar console; padronizar logger do projeto

**Enforcement:** convenção de time + revisão de código.

✅ DO
```typescript
type Logger = {
	info(context: Record<string, unknown>, message: string): void;
	error(context: Record<string, unknown>, message: string): void;
};

export async function logQueryStart(logger: Logger, tenantId: string, question: string): Promise<void> {
	logger.info({ tenantId, questionLength: question.length }, "query endpoint iniciado");
}
```

❌ DON'T
```typescript
export async function logQueryStart(tenantId: string, question: string): Promise<void> {
	console.log("Query iniciada", { tenantId, question });
}
```

### R4 - Imports: ESM sempre; sem require; evitar caminho relativo profundo

**Enforcement:** tsconfig (module ESNext) + convenção de arquitetura + revisão de código.

✅ DO
```typescript
import { z } from "zod";
import type { QueryInput } from "../types/query.js";

export const QuerySchema = z.object({
	tenantId: z.string(),
	question: z.string(),
});

export function validateInput(payload: unknown): QueryInput {
	return QuerySchema.parse(payload);
}
```

❌ DON'T
```typescript
const { z } = require("zod");
import { SearchError } from "../../../shared/errors";
```

### R5 - Funcoes: se nao houver I/O nem estado externo, a funcao deve ser pura; construtor nao pode ter efeito colateral

**Enforcement:** revisão de código com criterio binario: se a funcao nao depende de rede, arquivo, banco, env var, relogio ou estado mutavel externo, ela nao pode causar efeito colateral.

**Vínculo arquitetural (ADR-0002):** Esta regra é especialmente crítica para `buildPrompt` — o budget de contexto (máximo 5 chunks/512 tokens por query) exige que a montagem do prompt seja determinística e sem I/O, garantindo resultados consistentes independentemente de estado externo. Uma `buildPrompt` com efeito colateral tornaria impossível auditar qual contexto foi enviado ao modelo.

✅ DO
```typescript
export type RankedChunk = { id: string; score: number; text: string };

export function selectTopChunks(chunks: RankedChunk[], limit: number): RankedChunk[] {
	return [...chunks].sort((a, b) => b.score - a.score).slice(0, limit);
}
```

❌ DON'T
```typescript
class QueryPipeline {
	constructor() {
		// Efeito colateral no construtor: dificulta teste e previsibilidade.
		fetch("https://novatech.example/internal/warmup");
	}
}
```

### R6 - Erros: usar erros tipados do dominio e narrowing em catch

**Enforcement:** strict do TypeScript (catch como unknown) + convenção + revisão de código.

**Vínculo arquitetural (ADR-0003):** Contradições entre chunks (ex.: PROC-042v1 vs PROC-042v2) devem ser representadas como tipos distintos — não como strings genéricas — para que o handler possa mapear cada caso para o comportamento correto na resposta ("Nota: fontes divergentes encontradas"). Erros genéricos impedem esse mapeamento semântico e fazem o handler responder 500 onde deveria responder 200 com aviso de contradição.

✅ DO
```typescript
type DomainErrorLike = { name: string; message: string; code?: string };

function isDomainErrorLike(value: unknown): value is DomainErrorLike {
	return (
		typeof value === "object" &&
		value !== null &&
		"name" in value &&
		"message" in value
	);
}

export function normalizeQueryError(error: unknown): string {
	if (isDomainErrorLike(error)) {
		return `[${error.name}] ${error.message}`;
	}
	return "Erro inesperado no processamento da query";
}
```

❌ DON'T
```typescript
export function normalizeQueryError(error: unknown): string {
	return error.message;
}

export function failFast(): never {
	throw new Error("Falha generica");
}
```

## Anti-padrões que LLMs cometem aqui

- Usar as any ou as unknown as X para silenciar erro de compilacao.
	Problema neste projeto: mascara falhas de strict mode e invalida a confiabilidade de input no query endpoint.
	Como evitar: modelar contrato com Zod e usar type guards para narrowing.
  ❌ DON'T
```typescript
type QueryPayload = { tenantId: string; question: string };

export function unsafeCast(payload: unknown): QueryPayload {
	return payload as unknown as QueryPayload;
}
```
- Deixar console.log ou console.error no codigo final.
	Problema neste projeto: logs sem estrutura prejudicam rastreio de incidentes operacionais de atendimento e logistica.
	Como evitar: receber logger por injecao de dependencia e logar contexto estruturado.
  ❌ DON'T
```typescript
export async function queryHandlerLog(question: string): Promise<void> {
	console.error("Falha na query", { question });
}
```
- Fazer Promise.all sem tipagem explicita ou esquecer await em chamada critica.
	Problema neste projeto: respostas podem sair fora de ordem ou com falha silenciosa na montagem da resposta RAG.
	Como evitar: tipar retorno das promessas e sempre await em operacoes que impactam resposta HTTP.
  ❌ DON'T
```typescript
export async function loadRagPieces(
	retrieval: { search(q: string): Promise<string[]> },
	embeddings: { embed(q: string): Promise<number[]> },
	question: string,
) {
	const [chunks, vector] = Promise.all([
		retrieval.search(question),
		embeddings.embed(question),
	]);

	return { chunks, vector };
}
```
- Importar com caminho profundo (../../../shared/...) em vez de fronteira de modulo.
	Problema neste projeto: aumenta acoplamento entre camadas e quebra refatoracoes de estrutura.
	Como evitar: importar por boundary local de modulo e manter paths curtos e previsiveis.
  ❌ DON'T
```typescript
import { SearchError } from "../../../shared/errors";
import { buildPrompt } from "../../../services/prompt-builder";
```
- Usar @ts-ignore, @ts-expect-error ou non-null assertion (!) para contornar strict.
	Problema neste projeto: cria risco de erro em runtime em cenarios de payload invalido e integracao externa.
	Como evitar: resolver a causa real com tipos corretos, validacao e checks de nulidade.
  ❌ DON'T
```typescript
// @ts-ignore
const tenantId: string = request.body.tenantId;

const firstChunkText = chunks[0]!.text;
```

## Checklist de auto-revisão

- [ ] Nao existe any explicito, nem cast de bypass (as any / as unknown as X).
- [ ] Fluxos assincronos usam async/await e nao deixam Promise sem await quando o resultado importa.
- [ ] Nenhum uso de console.log, console.error ou console.warn no codigo entregue.
- [ ] Imports usam ESM (import/export), sem require(), e sem caminho relativo profundo.
- [ ] Blocos catch tratam erro como unknown e fazem narrowing antes de acessar propriedades.
- [ ] Nao existe throw new Error com mensagem generica onde deveria existir erro tipado do dominio.
- [ ] Funcao sem I/O e sem estado externo nao produz efeito colateral, e construtor nao executa rede/arquivo/banco.

## Notas

- Conflito ajustado: package.json atual nao lista pino nem @azure/functions; por isso a regra de logging foi escrita como contrato de logger do projeto (injecao de dependencia), sem importar pino diretamente.
- Conflito ajustado: nao foi encontrado arquivo de configuracao ESLint versionado (eslint.config.* ou .eslintrc*); as referencias a regras de lint foram mantidas como enforcement esperado quando a configuracao estiver presente e, por ora, validacao por code review.
- Nenhum conflito encontrado com tsconfig.json: target ES2022, module ESNext, moduleResolution Bundler e strict true estao refletidos nesta skill.
