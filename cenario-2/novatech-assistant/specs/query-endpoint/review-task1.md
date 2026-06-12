# Revisao critica da T-001

## 1. JSON malformado nao retorna 400 estruturado

- Referencia: `src/functions/query/handler.ts:31`, `src/functions/query/handler.ts:46`
- Severidade: Alta
- Problema: quando `request.json()` falha por JSON invalido, o erro nao eh `ValidationError`; ele cai no `catch` e eh relancado em `throw error`. Isso quebra o contrato de erro de entrada em 400 com corpo estruturado.
- Evidencia no codigo: o handler so normaliza erro quando `error instanceof ValidationError` e relanca qualquer outro erro.
- Correcao sugerida: tratar erro de parse JSON como erro de entrada (400) com payload `{ error, details }`, em vez de relancar.

## 2. Schema de input nao esta estrito (aceita campos extras)

- Referencia: `src/functions/query/validator.ts:5`
- Severidade: Media
- Problema: o schema foi definido com `z.object(...)` sem `.strict()`. Pelo plano, a validacao deveria ser de parse estrito; com a configuracao atual, campos extras nao sao rejeitados explicitamente.
- Evidencia no codigo: declaracao atual do schema sem `.strict()`.
- Correcao sugerida: aplicar `.strict()` no schema (`z.object({...}).strict()`) para rejeitar payloads fora do contrato.
