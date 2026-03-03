import "express-async-errors";
import express, { Request, Response, NextFunction } from "express";
import helmet from "helmet";
import cors from "cors";
import morgan from "morgan";
import dotenv from "dotenv";

import path from "path";
dotenv.config({ path: path.join(__dirname, "../../../.env") });

import { correlationId } from "./middleware/correlationId";
import { defaultLimiter } from "./middleware/rateLimiter";
import { proxyRouter } from "./routes/proxy";
import { logger } from "./utils/logger";

const app = express();
const PORT = process.env.PORT || 4000;

// Security headers
app.use(helmet({
    contentSecurityPolicy: {
        directives: {
            defaultSrc: ["'self'"],
            scriptSrc: ["'self'"],
            styleSrc: ["'self'", "'unsafe-inline'"],
            imgSrc: ["'self'", "data:", "https:"],
        },
    },
    crossOriginResourcePolicy: { policy: "cross-origin" },
}));

// CORS — only allow frontend origin
app.use(cors({
    origin: process.env.FRONTEND_URL || "http://localhost:3000",
    allowedHeaders: ["Content-Type", "Authorization", "X-Correlation-ID"],
    credentials: true,
}));

// Correlation ID (before logging)
app.use(correlationId);

// HTTP request logging with correlation ID
app.use(
    morgan(":method :url :status :res[content-length] - :response-time ms", {
        stream: {
            write: (msg) => logger.http(msg.trim()),
        },
    })
);

// Default rate limiter
app.use(defaultLimiter);

// Body parsing (for passthrough; actual bodies handled by downstream)
app.use(express.json({ limit: "2mb" }));

// Health check (no auth)
app.get("/health", (_req: Request, res: Response) => {
    res.json({ status: "ok", service: "api-gateway", ts: new Date().toISOString() });
});

// All routed requests
app.use("/", proxyRouter);

// 404 handler
app.use((_req: Request, res: Response) => {
    res.status(404).json({
        error: "Route not found",
        code: "NOT_FOUND",
    });
});

// Global error handler
app.use((err: Error, req: Request, res: Response, _next: NextFunction) => {
    logger.error("Unhandled gateway error", {
        error: err.message,
        correlationId: req.correlationId,
    });
    res.status(500).json({
        error: "Gateway error",
        code: "INTERNAL_ERROR",
        correlationId: req.correlationId,
    });
});

app.listen(PORT, () => {
    logger.info(`API Gateway listening on port ${PORT}`);
});
