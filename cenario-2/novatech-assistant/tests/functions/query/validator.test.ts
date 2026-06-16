import { describe, expect, it } from "vitest";

import { ValidationError } from "../../../src/shared/errors.js";
import { validateQueryInput } from "../../../src/functions/query/validator.js";

describe("validateQueryInput", () => {
  it("returns typed input when query is present and sessionId is omitted", () => {
    const rawInput = {
      query: "Where is my order?",
    };

    const result = validateQueryInput(rawInput);

    expect(result).toEqual({
      query: "Where is my order?",
    });
  });

  it("returns typed input when query and a valid sessionId are provided", () => {
    const rawInput = {
      query: "Can I return a product?",
      sessionId: "550e8400-e29b-41d4-a716-446655440000",
    };

    const result = validateQueryInput(rawInput);

    expect(result).toEqual({
      query: "Can I return a product?",
      sessionId: "550e8400-e29b-41d4-a716-446655440000",
    });
  });

  it("throws ValidationError when query is empty", () => {
    const rawInput = {
      query: "",
    };

    expect(() => validateQueryInput(rawInput)).toThrowError(ValidationError);
  });

  it("throws ValidationError when query exceeds 2000 characters", () => {
    const rawInput = {
      query: "a".repeat(2001),
    };

    expect(() => validateQueryInput(rawInput)).toThrowError(ValidationError);
  });

  it("throws ValidationError when sessionId is not a UUID", () => {
    const rawInput = {
      query: "Track shipment",
      sessionId: "not-a-uuid",
    };

    expect(() => validateQueryInput(rawInput)).toThrowError(ValidationError);
  });

  it("throws ValidationError when an unknown field is present", () => {
    expect(() => validateQueryInput({ query: "ok", internalFlag: true }))
      .toThrowError(ValidationError);
  });
});