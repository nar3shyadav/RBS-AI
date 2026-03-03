import jwt from "jsonwebtoken";
import { v4 as uuidv4 } from "uuid";
import type { JWTPayload } from "../../../../shared/types";
import { logger } from "../utils/logger";

const JWT_SECRET = process.env.JWT_SECRET!;
const JWT_EXPIRES_IN = process.env.JWT_EXPIRES_IN || "8h";

if (!JWT_SECRET) {
    throw new Error("JWT_SECRET environment variable is required");
}

export function signJWT(payload: Omit<JWTPayload, "iat" | "exp">): string {
    return jwt.sign(payload, JWT_SECRET, {
        expiresIn: JWT_EXPIRES_IN,
        jwtid: uuidv4(),
    } as jwt.SignOptions);
}

export function verifyJWT(token: string): JWTPayload {
    try {
        return jwt.verify(token, JWT_SECRET) as JWTPayload;
    } catch (err) {
        logger.warn("JWT verification failed", {
            error: (err as Error).message,
        });
        throw err;
    }
}

export function decodeJWT(token: string): JWTPayload | null {
    try {
        return jwt.decode(token) as JWTPayload;
    } catch {
        return null;
    }
}
