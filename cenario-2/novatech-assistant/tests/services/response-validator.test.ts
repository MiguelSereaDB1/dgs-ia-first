import { describe, expect, it } from "vitest";

import {
  SAFE_FALLBACK,
  validateAssistantResponse,
} from "../../src/services/response-validator.js";

const validResponse = {
  answer: "Pedido entregue.",
  source_document: "FAQ-atendimento",
  confidence_score: 0.9,
};

describe("validateAssistantResponse - schema (guardrail #1)", () => {
  it("aprova resposta valida", () => {
    expect(validateAssistantResponse(validResponse)).toEqual({
      status: "approved",
      response: validResponse,
    });
  });

  it("rejeita quando falta source_document", () => {
    const result = validateAssistantResponse({ answer: "x", confidence_score: 0.5 });

    expect(result.status).toBe("rejected");
    expect(result.response).toEqual(SAFE_FALLBACK);
  });

  it("rejeita source_document vazio ou com espacos", () => {
    expect(
      validateAssistantResponse({ ...validResponse, source_document: "   " }).status,
    ).toBe("rejected");
  });

  it("rejeita confidence_score fora do intervalo [0, 1]", () => {
    expect(
      validateAssistantResponse({ ...validResponse, confidence_score: 1.5 }).status,
    ).toBe("rejected");
  });

  it("rejeita campo extra com schema strict", () => {
    expect(
      validateAssistantResponse({ ...validResponse, internalFlag: true }).status,
    ).toBe("rejected");
  });
});

describe("validateAssistantResponse - carga perigosa + devolucao (guardrail #2)", () => {
  it("bloqueia afirmacao de que devolucao e possivel", () => {
    const result = validateAssistantResponse({
      ...validResponse,
      answer: "Sim, a devolucao de carga perigosa e possivel pelo processo padrao.",
    });

    expect(result).toMatchObject({
      status: "rejected",
      reason: "dangerous_cargo_return_affirmed",
    });
  });

  it("bloqueia variacoes com plural e acentos", () => {
    const result = validateAssistantResponse({
      ...validResponse,
      answer: "Cargas perigosas podem ser devolvidas normalmente.",
    });

    expect(result.status).toBe("rejected");
  });

  it("aprova quando traz a negativa correta", () => {
    const result = validateAssistantResponse({
      ...validResponse,
      answer: "Nao, cargas perigosas nao sao elegiveis para devolucao pelo processo padrao.",
    });

    expect(result.status).toBe("approved");
  });

  it("nao aciona guardrail para tema nao relacionado", () => {
    const result = validateAssistantResponse({
      ...validResponse,
      answer: "O prazo de entrega e 5 dias uteis.",
    });

    expect(result.status).toBe("approved");
  });
});
