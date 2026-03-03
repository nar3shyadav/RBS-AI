"""
Gateway JWT middleware tests.
Uses supertest - style approach with jest / supertest.
"""
import { Request, Response, NextFunction } from "express";
import jwt from "jsonwebtoken";

process.env.JWT_SECRET = "test-secret-that-is-long-enough-256bit";

import { requireAuth, requireRole } from "../src/middleware/auth";

const JWT_SECRET = process.env.JWT_SECRET!;

function mockRes() {
    const res = { status: jest.fn().mockReturnThis(), json: jest.fn().mockReturnThis() };
    return res as unknown as Response;
}

function mockNext(): NextFunction {
    return jest.fn();
}

describe("requireAuth middleware", () => {
    test("passes valid token and attaches user", () => {
        const token = jwt.sign(
            { userId: "u1", email: "a@b.com", role: "AGENT" },
            JWT_SECRET,
            { expiresIn: "1h" }
        );
        const req = {
            headers: { authorization: `Bearer ${token}` },
            correlationId: "test",
        } as unknown as Request;
        const res = mockRes();
        const next = mockNext();
        requireAuth(req, res, next);
        expect(next).toHaveBeenCalled();
        expect((req as Request & { user: unknown }).user).toBeDefined();
    });

    test("rejects missing authorization header", () => {
        const req = { headers: {}, correlationId: "test" } as unknown as Request;
        const res = mockRes();
        const next = mockNext();
        requireAuth(req, res, next);
        expect(res.status).toHaveBeenCalledWith(401);
        expect(next).not.toHaveBeenCalled();
    });

    test("rejects expired token", () => {
        const token = jwt.sign(
            { userId: "u1", email: "a@b.com", role: "AGENT" },
            JWT_SECRET,
            { expiresIn: "0s" }
        );
        const req = {
            headers: { authorization: `Bearer ${token}` },
            correlationId: "test",
        } as unknown as Request;
        const res = mockRes();
        const next = mockNext();
        requireAuth(req, res, next);
        expect(res.status).toHaveBeenCalledWith(401);
    });

    test("rejects invalid signature", () => {
        const token = jwt.sign({ userId: "u1", email: "a@b.com", role: "AGENT" }, "wrong-secret");
        const req = {
            headers: { authorization: `Bearer ${token}` },
            correlationId: "test",
        } as unknown as Request;
        const res = mockRes();
        const next = mockNext();
        requireAuth(req, res, next);
        expect(res.status).toHaveBeenCalledWith(401);
    });
});

describe("requireRole middleware", () => {
    test("allows matching role", () => {
        const req = {
            user: { role: "ADMIN" },
            correlationId: "test",
        } as unknown as Request;
        const res = mockRes();
        const next = mockNext();
        requireRole("ADMIN")(req, res, next);
        expect(next).toHaveBeenCalled();
    });

    test("blocks non-admin from admin route", () => {
        const req = {
            user: { role: "AGENT" },
            correlationId: "test",
        } as unknown as Request;
        const res = mockRes();
        const next = mockNext();
        requireRole("ADMIN")(req, res, next);
        expect(res.status).toHaveBeenCalledWith(403);
        expect(next).not.toHaveBeenCalled();
    });
});
