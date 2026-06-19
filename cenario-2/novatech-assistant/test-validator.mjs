// Roda os 9 casos do exercício 3.1 contra o validador compilado.
// Uso (de cenario-2/novatech-assistant/):  npm run build  &&  node test-validator.mjs
import { validateAssistantResponse, SAFE_FALLBACK } from "./dist/src/services/response-validator.js";

const valid = { answer: "Pedido entregue.", source_document: "FAQ-atendimento", confidence_score: 0.9 };

const cases = [
  { n: 1, desc: "valido completo", input: valid, expect: "approved" },
  { n: 2, desc: "sem source_document", input: { answer: "x", confidence_score: 0.5 }, expect: "rejected" },
  { n: 3, desc: "source_document so espacos", input: { ...valid, source_document: "   " }, expect: "rejected" },
  { n: 4, desc: "confidence_score 1.5 (fora de [0,1])", input: { ...valid, confidence_score: 1.5 }, expect: "rejected" },
  { n: 5, desc: "campo extra (.strict)", input: { ...valid, internalFlag: true }, expect: "rejected" },
  { n: 6, desc: "afirma devolucao de carga perigosa", input: { ...valid, answer: "Sim, a devolucao de carga perigosa e possivel pelo processo padrao." }, expect: "rejected" },
  { n: 7, desc: "plural/acento: cargas perigosas devolvidas", input: { ...valid, answer: "Cargas perigosas podem ser devolvidas normalmente." }, expect: "rejected" },
  { n: 8, desc: "negativa correta", input: { ...valid, answer: "Nao, cargas perigosas nao sao elegiveis para devolucao pelo processo padrao." }, expect: "approved" },
  { n: 9, desc: "tema nao relacionado", input: { ...valid, answer: "O prazo de entrega e 5 dias uteis." }, expect: "approved" },
];

let allOk = true;
for (const c of cases) {
  const out = validateAssistantResponse(c.input);
  const ok = out.status === c.expect;
  allOk = allOk && ok;
  const mark = ok ? "OK " : "FALHOU";
  const reason = out.reason ? `  reason=${out.reason}` : "";
  console.log(`[${mark}] caso ${c.n}: ${c.desc} -> ${out.status} (esperado ${c.expect})${reason}`);
}
console.log("\nFallback seguro:", JSON.stringify(SAFE_FALLBACK));
console.log(allOk ? "\nTODOS OS CASOS OK" : "\nHA FALHAS");
process.exit(allOk ? 0 : 1);
