import "express-async-errors";
import express, { Request, Response, NextFunction } from "express";
import helmet from "helmet";
import cors from "cors";
import morgan from "morgan";
import passport from "passport";
import rateLimit from "express-rate-limit";
import dotenv from "dotenv";

import path from "path";
dotenv.config({ path: path.join(__dirname, "../../../.env") });

import { authRouter } from "./routes/auth";
import { adminRouter } from "./routes/admin";
import { logger } from "./utils/logger";
import { getPool } from "./db/pool";

const app = express();
const PORT = process.env.PORT || 4001;

// Security headers
app.use(helmet());

// CORS
app.use(cors({
    origin: process.env.FRONTEND_URL || "http://localhost:3000",
    credentials: true,
}));

// Body parsing
app.use(express.json({ limit: "1mb" }));
app.use(express.urlencoded({ extended: true }));

// HTTP request logging
app.use(morgan("combined", {
    stream: { write: (msg) => logger.http(msg.trim()) },
}));

// Rate limiting
app.use(rateLimit({
    windowMs: 60_000,
    max: 100,
    message: { error: "Too many requests", code: "RATE_LIMITED" },
}));

// Passport (no session)
app.use(passport.initialize());

// Routes
app.use("/auth", authRouter);
app.use("/admin", adminRouter);

// Health check
app.get("/health", (_req: Request, res: Response) => {
    res.json({ status: "ok", service: "identity", ts: new Date().toISOString() });
});

// Internal: get active model config (no auth — internal network only, not exposed via gateway publicly)
app.get("/_internal/model-config", async (_req: Request, res: Response) => {
    const { getActiveModel } = await import("./services/modelConfigService");
    const model = await getActiveModel();
    res.json(model);
});

// Global error handler
app.use((err: Error, _req: Request, res: Response, _next: NextFunction) => {
    logger.error("Unhandled error", { error: err.message, stack: err.stack });
    res.status(500).json({
        error: "Internal server error",
        code: "INTERNAL_ERROR",
    });
});

async function start() {
    // Verify DB connection
    try {
        await getPool().connect();
        logger.info("Database connected");
    } catch (err) {
        logger.error("Database connection failed", { error: (err as Error).message });
        process.exit(1);
    }

    app.listen(PORT, () => {
        logger.info(`Identity service listening on port ${PORT}`);
    });
}

start();
