Você é um revisor de código sênior. Um módulo de Azure Function foi gerado
por IA (GitHub Copilot) e preciso revisá-lo criticamente ANTES do merge.

Faça uma revisão completa e independente. Não assuma que o código está correto
só porque "passou" em algo — procure ativamente violações de convenção,
problemas de segurança/privacidade e bugs potenciais, inclusive os estruturais
que não saltam à vista numa primeira leitura.

== Convenções do projeto (AGENTS.md, resumo — bloqueiam merge) ==
- TypeScript em strict mode; proibido `any`.
- Validação de input com Zod (safeParse), nunca confiar no corpo cru.
- Erros tipados (ex.: ValidationError) mapeados para status HTTP.
- Logging com pino; `console.log` é proibido.
- NUNCA logar dados pessoais (e-mail, nome).
- Imports estáticos no topo; `require` dinâmico é proibido (ESM puro).
- Funções puras / I/O isolado atrás de interface (testável sem mock pesado).

== Código gerado pelo Copilot a revisar ==
```typescript
// feedback-handler.ts — gerado pelo Copilot
import { app, HttpRequest, HttpResponseInit } from '@azure/functions';

export async function feedbackHandler(
  request: HttpRequest
): Promise<HttpResponseInit> {
  const body = await request.json() as any;

  const feedback = {
    queryId: body.queryId,
    rating: body.rating,
    comment: body.comment,
    attendantEmail: body.attendantEmail,
    timestamp: new Date().toISOString()
  };

  console.log('Feedback recebido:', JSON.stringify(feedback));

  const { CosmosClient } = require('@azure/cosmos');
  const client = new CosmosClient(process.env.COSMOS_CONNECTION_STRING);
  const database = client.database('novatech');
  const container = database.container('feedbacks');

  await container.items.create(feedback);

  return { status: 200, body: 'OK' };
}

app.http('feedback', {
  methods: ['POST'],
  handler: feedbackHandler
});
```

== O que entregar ==
1. Uma tabela de achados. Para cada um: descrição do problema, trecho/linha
   afetada, e CLASSIFICAÇÃO — exatamente uma de:
   [Violação do AGENTS.md] · [Segurança/Privacidade] · [Bug potencial].
   Quando for violação do AGENTS.md, cite qual regra.
2. Separe os achados "de superfície" (visíveis de imediato) dos achados
   "estruturais" (causa-raiz, arquitetura, testabilidade, resiliência de I/O).
3. Ordene por severidade (o que bloqueia merge primeiro).
4. Para cada achado, uma frase de como corrigir — sem reescrever o módulo
   inteiro ainda.

Seja rigoroso e específico. Se um problema for causa-raiz de outro, diga.


se precisar de informações do projeto use thoughts\shared\plans\002_harness_exercicio_3.2_feedback_review.md
