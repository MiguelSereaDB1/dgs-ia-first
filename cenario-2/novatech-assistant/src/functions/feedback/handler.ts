import pino from "pino";

import { ValidationError } from "../../shared/errors.js";
import { validateFeedbackInput, type FeedbackInput } from "./validator.js";

type FeedbackHttpRequest = {
    json(): Promise<unknown>;
};

type FeedbackHttpResponse = {
    status: number;
    jsonBody: {
        status?: string;
        id?: string;
        error?: string;
        details?: unknown;
    };
};

export interface FeedbackRepository {
    save(feedback: FeedbackInput & { timestamp: string }): Promise<{ id: string }>;
}

const logger = pino({ name: "feedback-handler" });

export async function feedbackHandler(
    request: FeedbackHttpRequest,
    repository: FeedbackRepository,
    now: () => string,
): Promise<FeedbackHttpResponse> {
    logger.info({ event: "feedback.request.received" }, "feedback request received");

    let input: FeedbackInput;

    try {
        let rawBody: unknown;

        try {
            rawBody = await request.json();
        } catch {
            throw new ValidationError("Corpo da requisição não é JSON válido", []);
        }

        input = validateFeedbackInput(rawBody);
    } catch (error: unknown) {
        if (error instanceof ValidationError) {
            logger.info(
                { event: "feedback.request.validation_failed", details: error.details },
                "feedback request validation failed",
            );

            return {
                status: 400,
                jsonBody: {
                    error: error.message,
                    details: error.details,
                },
            };
        }

        throw error;
    }

    try {
        const { id } = await repository.save({ ...input, timestamp: now() });

        logger.info({ event: "feedback.persisted", queryId: input.queryId, id }, "feedback persisted");

        return {
            status: 201,
            jsonBody: {
                status: "ok",
                id,
            },
        };
    } catch {
        logger.error({ event: "feedback.persist_failed" }, "failed to persist feedback");

        return {
            status: 500,
            jsonBody: {
                error: "Não foi possível registrar o feedback.",
            },
        };
    }
}
