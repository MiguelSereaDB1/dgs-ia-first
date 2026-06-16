import { describe, it, expect } from "vitest";

import { queryHandler } from "../../../src/functions/query/handler.js";

describe("queryHandler", () => {
  it("returns 400 when body is not valid JSON", async () => {
    const req = { json: async () => { throw new SyntaxError("bad json"); } };
    const res = await queryHandler(req);
    expect(res.status).toBe(400);
  });

  it("returns 400 when payload fails validation", async () => {
    const req = { json: async () => ({ query: "" }) };
    const res = await queryHandler(req);
    expect(res.status).toBe(400);
  });

  it("returns 501 for a valid payload (pipeline not implemented)", async () => {
    const req = { json: async () => ({ query: "Qual o prazo de devolução?" }) };
    const res = await queryHandler(req);
    expect(res.status).toBe(501);
  });
});
