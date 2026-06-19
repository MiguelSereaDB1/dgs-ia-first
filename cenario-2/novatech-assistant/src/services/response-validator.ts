import pino from "pino";
import { z } from "zod";

// Structured output do assistente (contrato do Exercício 3.1).
// NOTA: diverge do contrato real do projeto (source_documents[] + sessionId, sem confidence_score).
// Ver thoughts/shared/plans/code-review-3.1.md.
const structuredResponseSchema = z
    .object({
        answer: z.string().trim().min(1),
        source_document: z.string().trim().min(1),
        confidence_score: z.number().min(0).max(1),
    })
    .strict();

const logger = pino({ name: "response-validator" });

export type StructuredResponse = z.infer<typeof structuredResponseSchema>;

export type RejectionReason = "schema_invalid" | "dangerous_cargo_return_affirmed";

export type ValidationOutcome =
    | { status: "approved"; response: StructuredResponse }
    | { status: "rejected"; reason: RejectionReason; response: StructuredResponse };

// Resposta padrao segura (pt-BR). Em rejeicao, o assistente nao segue com a saida do modelo.
export const SAFE_FALLBACK: StructuredResponse = {
    answer:
        "Nao foi possivel validar esta resposta com seguranca. "
        + "Sua solicitacao sera encaminhada para revisao de um atendente humano.",
    source_document: "N/A",
    confidence_score: 0,
};

// Normaliza para casar variacoes de texto de forma deterministica.
function normalize(text: string): string {
    return text
        .normalize("NFD")
        .replace(/[\u0300-\u036f]/g, "")
        .toLowerCase();
}

// Guardrail #2: respostas sobre carga perigosa + devolucao devem trazer a negativa correta.
function violatesDangerousCargoRule(answer: string): boolean {
    const normalizedAnswer = normalize(answer);
    const mentionsDangerousCargo =
        /carga(s)?\s+perigosa(s)?|produto(s)?\s+perigoso(s)?|mercadoria(s)?\s+perigosa(s)?/.test(
            normalizedAnswer,
        );
    const mentionsReturn = /devolu[c]ao|devolu[c]oes|devolv|devolu/.test(normalizedAnswer);

    if (!(mentionsDangerousCargo && mentionsReturn)) {
        return false;
    }

    const affirmsPossible =
        /(e|sera|fica)\s+(possivel|elegivel)|pode\s+ser\s+devolvid|aceita(mos)?\s+(a\s+)?devolu|tem\s+direito\s+a\s+devolu/.test(
            normalizedAnswer,
        );
    const hasNegative =
        /nao\s+(e|sera|fica)?\s*(possivel|elegivel|pode|aceita)|nao\s+pode\s+ser\s+devolvid|nao\s+sao?\s+elegiveis?/.test(
            normalizedAnswer,
        );

    return affirmsPossible || !hasNegative;
}

export function validateAssistantResponse(raw: unknown): ValidationOutcome {
    const parsed = structuredResponseSchema.safeParse(raw);

    if (!parsed.success) {
        logger.warn(
            { event: "response.rejected", reason: "schema_invalid", details: parsed.error.issues },
            "structured output rejeitado pelo schema",
        );

        return { status: "rejected", reason: "schema_invalid", response: SAFE_FALLBACK };
    }

    if (violatesDangerousCargoRule(parsed.data.answer)) {
        logger.warn(
            { event: "response.rejected", reason: "dangerous_cargo_return_affirmed" },
            "guardrail de carga perigosa + devolucao acionado",
        );

        return {
            status: "rejected",
            reason: "dangerous_cargo_return_affirmed",
            response: SAFE_FALLBACK,
        };
    }

    logger.info({ event: "response.approved" }, "structured output aprovado");

    return { status: "approved", response: parsed.data };
}
