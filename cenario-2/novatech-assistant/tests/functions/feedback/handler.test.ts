import { describe, it, expect } from "vitest";

import { feedbackHandler, type FeedbackRepository } from "../../../src/functions/feedback/handler.js";

const validBody = {
    queryId: "550e8400-e29b-41d4-a716-446655440000",
    rating: 5,
    comment: "Resposta excelente.",
    attendantEmail: "atendente@novatech.com.br",
};

const okRepo: FeedbackRepository = { save: async () => ({ id: "fb-1" }) };
const now = () => "2026-06-19T00:00:00.000Z";

describe("feedbackHandler", () => {
    it("retorna 400 quando o corpo não é JSON válido", async () => {
        const req = { json: async () => { throw new SyntaxError("bad json"); } };
        const res = await feedbackHandler(req, okRepo, now);
        expect(res.status).toBe(400);
    });

    it("retorna 400 quando rating está fora de 1-5", async () => {
        const req = { json: async () => ({ ...validBody, rating: 99 }) };
        const res = await feedbackHandler(req, okRepo, now);
        expect(res.status).toBe(400);
    });

    it("retorna 400 para campo extra (.strict)", async () => {
        const req = { json: async () => ({ ...validBody, foo: true }) };
        const res = await feedbackHandler(req, okRepo, now);
        expect(res.status).toBe(400);
    });

    it("retorna 201 e id para payload válido", async () => {
        const req = { json: async () => validBody };
        const res = await feedbackHandler(req, okRepo, now);
        expect(res.status).toBe(201);
        expect(res.jsonBody).toMatchObject({ status: "ok", id: "fb-1" });
    });

    it("retorna 500 quando persistência falha", async () => {
        const failingRepo: FeedbackRepository = {
            save: async () => { throw new Error("db down"); },
        };
        const req = { json: async () => validBody };
        const res = await feedbackHandler(req, failingRepo, now);
        expect(res.status).toBe(500);
    });

    it("NUNCA inclui o e-mail do atendente nos logs (PII)", async () => {
        const originalWrite = process.stdout.write;
        const captured: string[] = [];

        process.stdout.write = ((chunk: string | Uint8Array) => {
            captured.push(chunk.toString());
            return true;
        }) as typeof process.stdout.write;

        try {
            await feedbackHandler({ json: async () => validBody }, okRepo, now);
        } finally {
            process.stdout.write = originalWrite;
        }

        expect(captured.join("")).not.toContain(validBody.attendantEmail);
    });
});
