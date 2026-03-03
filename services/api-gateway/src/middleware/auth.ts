import { Request, Response, NextFunction } from "express";
import jwt from "jsonwebtoken";
import type { JWTPayload } from "../../../../shared/types";
import { logger } from "../utils/logger";

declare global {
    namespace Express {
        interface Request {
            user?: JWTPayload;
        }
    }
}

const JWT_SECRET = process.env.JWT_SECRET!;

if (!JWT_SECRET) {
    throw new Error("JWT_SECRET environment variable is required");
}

/**
 * Middleware: verify JWT from Authorization: Bearer header.
 * Attaches verified payload to req.user.
 * SECURITY: Role comes ONLY from verified JWT, never from client fields.
 */
export function requireAuth(req: Request, res: Response, next: NextFunction): void {
    const auth = req.headers.authorization;
    if (!auth?.startsWith("Bearer ")) {
        res.status(401).json({
            error: "Missing or invalid authorization header",
            code: "UNAUTHORIZED",
            correlationId: req.correlationId,
        });
        return;
    }

    const token = auth.slice(7);
    try {
        const payload = jwt.verify(token, JWT_SECRET) as JWTPayload;
        req.user = payload;
        next();
    } catch (err) {
        const message =
            err instanceof jwt.TokenExpiredError
                ? "Token expired"
                : "Invalid token";
        logger.warn("Auth failed", {
            reason: message,
            correlationId: req.correlationId,
        });
        res.status(401).json({
            error: message,
            code: "UNAUTHORIZED",
            correlationId: req.correlationId,
        });
    }
}

/**
 * Middleware factory: require a specific RBAC role.
 */
export function requireRole(...roles: string[]) {
    return (req: Request, res: Response, next: NextFunction): void => {
        if (!req.user || !roles.includes(req.user.role)) {
            res.status(403).json({
                error: "Insufficient permissions",
                code: "FORBIDDEN",
                correlationId: req.correlationId,
            });
            return;
        }
        next();
    };
}
