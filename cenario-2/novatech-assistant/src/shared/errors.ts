import type { ZodIssue } from "zod";

export class ValidationError extends Error {
    public readonly details: ZodIssue[];

    public constructor(message: string, details: ZodIssue[]) {
        super(message);
        this.name = "ValidationError";
        this.details = details;
    }
}
