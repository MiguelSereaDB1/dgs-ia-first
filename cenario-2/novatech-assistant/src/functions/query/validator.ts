import { z } from "zod";

import { ValidationError } from "../../shared/errors.js";

const queryInputSchema = z.object({
    query: z.string().trim().min(1).max(2000),
    sessionId: z.string().uuid().optional(),
}).strict();

export type QueryInput = z.infer<typeof queryInputSchema>;

export function validateQueryInput(raw: unknown): QueryInput {
    const parseResult = queryInputSchema.safeParse(raw);

    if (!parseResult.success) {
        throw new ValidationError("Invalid query input.", parseResult.error.issues);
    }

    return parseResult.data;
}
