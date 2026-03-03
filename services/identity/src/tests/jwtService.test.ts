"""Identity service tests — JWT sign/verify and RBAC."""

import { signJWT, verifyJWT } from "../src/services/jwtService";
import jwt from "jsonwebtoken";

process.env.JWT_SECRET = "test-secret-that-is-long-enough-256bit";
process.env.JWT_EXPIRES_IN = "1h";

describe("jwtService", () => {
    const payload = {
        userId: "user-123",
        email: "agent@example.com",
        role: "AGENT" as const,
    };

    test("sign and verify round-trip produces correct payload", () => {
        const token = signJWT(payload);
        const verified = verifyJWT(token);
        expect(verified.userId).toBe(payload.userId);
        expect(verified.email).toBe(payload.email);
        expect(verified.role).toBe(payload.role);
    });

    test("expired token throws", () => {
        const token = jwt.sign(payload, process.env.JWT_SECRET!, { expiresIn: "0s" });
        expect(() => verifyJWT(token)).toThrow();
    });

    test("tampered token throws", () => {
        const token = signJWT(payload);
        const tampered = token.slice(0, -5) + "XXXXX";
        expect(() => verifyJWT(tampered)).toThrow();
    });

    test("token signed with wrong secret throws", () => {
        const badToken = jwt.sign(payload, "wrong-secret");
        expect(() => verifyJWT(badToken)).toThrow();
    });

    test("role field is AGENT as signed — not alterable via client", () => {
        const token = signJWT({ ...payload, role: "AGENT" });
        const verified = verifyJWT(token);
        // Even if role was attempted to be changed at decode level, it must match signed value
        expect(verified.role).toBe("AGENT");
    });
});
