import { z } from "zod";

import { ValidationError } from "../../shared/errors.js";

const feedbackInputSchema = z
    .object({
        queryId: z.string().uuid(),
        rating: z.number().int().min(1).max(5),
        comment: z.string().trim().max(2000).optional(),
        attendantEmail: z.string().email(),
    })
    .strict();

export type FeedbackInput = z.infer<typeof feedbackInputSchema>;

export function validateFeedbackInput(raw: unknown): FeedbackInput {
    const parseResult = feedbackInputSchema.safeParse(raw);

    if (!parseResult.success) {
        throw new ValidationError("Invalid feedback input.", parseResult.error.issues);
    }

    return parseResult.data;
}
