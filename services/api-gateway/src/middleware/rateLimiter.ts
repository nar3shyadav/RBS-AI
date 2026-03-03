import rateLimit from "express-rate-limit";
import type { Request, Response } from "express";

const windowMs = parseInt(process.env.RATE_LIMIT_WINDOW_MS || "60000");
const maxDefault = parseInt(process.env.RATE_LIMIT_MAX_REQUESTS || "60");
const maxRag = parseInt(process.env.RAG_RATE_LIMIT_MAX || "10");

function rateLimitMessage(req: Request) {
    return {
        error: "Rate limit exceeded. Please try again later.",
        code: "RATE_LIMITED",
        correlationId: (req as Request & { correlationId: string }).correlationId,
    };
}

export const defaultLimiter = rateLimit({
    windowMs,
    max: maxDefault,
    standardHeaders: true,
    legacyHeaders: false,
    message: rateLimitMessage,
});

/** Stricter limit for RAG queries (expensive LLM calls) */
export const ragLimiter = rateLimit({
    windowMs,
    max: maxRag,
    standardHeaders: true,
    legacyHeaders: false,
    message: rateLimitMessage,
});
