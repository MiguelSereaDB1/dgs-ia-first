// manual-test.mjs — deletar após o teste
import { validateQueryInput } from "./dist/src/functions/query/validator.js";
import { queryHandler } from "./dist/src/functions/query/handler.js";

// Cenário 1: input válido
console.log("--- válido ---");
const ok = await queryHandler({
    json: async () => ({ query: "Qual meu pedido?", sessionId: "550e8400-e29b-41d4-a716-446655440000" })
});
console.log(ok);

// Cenário 2: query vazia → 400
console.log("--- query vazia ---");
const empty = await queryHandler({
    json: async () => ({ query: "" })
});
console.log(empty);

// Cenário 3: JSON malformado → reproduz o bug do review-task1 ponto 1
console.log("--- JSON malformado (bug documentado) ---");
try {
    const broken = await queryHandler({
        json: async () => { throw new SyntaxError("Unexpected token"); }
    });
    console.log(broken);
} catch (e) {
    console.error("Uncaught (bug confirmado):", e.message);
}
