import { Router, Request, Response } from "express";
import { createProxyMiddleware, fixRequestBody, Options } from "http-proxy-middleware";
import { requireAuth, requireRole } from "../middleware/auth";
import { ragLimiter } from "../middleware/rateLimiter";
import { logger } from "../utils/logger";

const IDENTITY_URL = process.env.IDENTITY_SERVICE_URL || "http://identity:4001";
const INGESTION_URL = process.env.INGESTION_SERVICE_URL || "http://ingestion:4002";
const RAG_URL = process.env.RAG_SERVICE_URL || "http://rag:4003";

export const proxyRouter = Router();

function proxyOptions(target: string, pathPrefix?: string): Options {
    return {
        target,
        changeOrigin: true,
        pathRewrite: pathPrefix ? { [`^${pathPrefix}`]: "" } : undefined,
        onProxyReq: (proxyReq: any, req: Request) => {
            // 1. Set headers FIRST
            proxyReq.setHeader("X-Correlation-ID", req.correlationId || "");
            if (req.user) {
                proxyReq.setHeader("X-User-Id", req.user.userId);
                proxyReq.setHeader("X-User-Role", req.user.role || "");
                proxyReq.setHeader("X-User-Email", req.user.email);
            }

            // 2. Fix body LAST (only if it exists)
            const contentType = req.headers["content-type"];
            const isMultipart = contentType?.includes("multipart/form-data");

            if (!isMultipart && req.body && Object.keys(req.body).length > 0) {
                fixRequestBody(proxyReq, req);
            }
        },
        onError: (err: Error, _req: Request, res: Response) => {
            logger.error("Proxy error", { error: err.message });
            res.status(502).json({
                error: "Service temporarily unavailable",
                code: "BAD_GATEWAY",
            });
        },
    };
}

// ── Public auth routes (no JWT required — OAuth flow) ─────────────────────────
proxyRouter.use(
    "/auth",
    createProxyMiddleware({
        target: IDENTITY_URL,
        changeOrigin: true,
        onProxyReq: (proxyReq: any, req: Request) => {
            if (req.body && Object.keys(req.body).length > 0) {
                fixRequestBody(proxyReq, req);
            }
        },
    })
);

// ── Admin routes (identity service admin — require ADMIN role) ────────────────
proxyRouter.use(
    "/admin",
    requireAuth,
    requireRole("ADMIN"),
    createProxyMiddleware(proxyOptions(IDENTITY_URL, "/admin"))
);

// ── RAG query (require auth + RAG rate limit) ─────────────────────────────────
proxyRouter.use(
    "/rag",
    requireAuth,
    ragLimiter,
    createProxyMiddleware(proxyOptions(RAG_URL)) // No prefix = no rewrite
);

// ── Ingestion management (require ADMIN or MANAGER) ───────────────────────────
proxyRouter.use(
    "/ingest",
    requireAuth,
    requireRole("ADMIN", "MANAGER", "AGENT"),
    createProxyMiddleware(proxyOptions(INGESTION_URL, "/ingest"))
);
