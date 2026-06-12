import pino from "pino";

import { ValidationError } from "../../shared/errors.js";
import { validateQueryInput } from "./validator.js";

type QueryHttpRequest = {
  json(): Promise<unknown>;
};

type QueryHttpResponse = {
  status: number;
  jsonBody: {
    error: string;
    details?: unknown;
  };
};

const logger = pino({ name: "query-handler" });

export async function queryHandler(request: QueryHttpRequest): Promise<QueryHttpResponse> {
  logger.info({ event: "query.request.received" }, "query request received");

  try {
    const rawBody = await request.json();
    validateQueryInput(rawBody);
  } catch (error: unknown) {
    if (error instanceof ValidationError) {
      logger.info(
        { event: "query.request.validation_failed", details: error.details },
        "query request validation failed",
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

  return {
    status: 501,
    jsonBody: {
      error: "Not implemented",
    },
  };
}
