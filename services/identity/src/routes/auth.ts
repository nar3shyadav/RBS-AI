import { Router, Request, Response } from "express";
import passport from "passport";
import { Strategy as GoogleStrategy, Profile } from "passport-google-oauth20";
import { query } from "../db/pool";
import { signJWT } from "../services/jwtService";
import { logger } from "../utils/logger";
import { DEFAULT_USER_ROLE } from "../../../../shared/constants/roles";
import type { RBACRole } from "../../../../shared/types";

interface DbUser {
    id: string;
    email: string;
    name: string;
    role: RBACRole;
    google_id: string;
}

export const authRouter = Router();

// Configure Google OAuth strategy
passport.use(
    new GoogleStrategy(
        {
            clientID: process.env.GOOGLE_CLIENT_ID || "",
            clientSecret: process.env.GOOGLE_CLIENT_SECRET || "",
            callbackURL: process.env.GOOGLE_REDIRECT_URI || process.env.GOOGLE_CALLBACK_URL || "http://localhost:4000/auth/google/callback",
        },
        async (_accessToken, _refreshToken, profile: Profile, done) => {
            try {
                const googleId = profile.id;
                const email = profile.emails?.[0]?.value || "";
                const name = profile.displayName || email;

                // Upsert user — preserve existing role on re-login
                const rows = await query<DbUser>(
                    `INSERT INTO users (google_id, email, name, role)
           VALUES ($1, $2, $3, $4)
           ON CONFLICT (google_id) DO UPDATE
             SET email = EXCLUDED.email,
                 name  = EXCLUDED.name,
                 updated_at = NOW()
           RETURNING id, email, name, role, google_id`,
                    [googleId, email, name, DEFAULT_USER_ROLE]
                );

                done(null, rows[0]);
            } catch (err) {
                logger.error("OAuth strategy error", { error: (err as Error).message });
                done(err as Error);
            }
        }
    )
);

// ── Emergency Demo Login (Bypasses Google if blocked) ────────────────────────
authRouter.get("/demo-login", (_req: Request, res: Response) => {
    const token = signJWT({
        userId: "ad9c4063-2876-43d6-964f-92a703dc4108",
        email: "demo-admin@example.com",
        role: "ADMIN",
    });

    const frontendUrl = process.env.FRONTEND_URL || "http://localhost:3000";
    res.redirect(`${frontendUrl}/auth/callback?token=${token}`);
});

// Initiate OAuth flow
authRouter.get(
    "/google",
    passport.authenticate("google", {
        scope: ["profile", "email"],
        session: false,
    })
);

// OAuth callback — exchange code, issue JWT, redirect to frontend
authRouter.get(
    "/google/callback",
    passport.authenticate("google", { session: false }),
    (req: Request, res: Response) => {
        const user = req.user as DbUser;
        if (!user) {
            return res.status(401).json({ error: "Authentication failed" });
        }

        const token = signJWT({
            userId: user.id,
            email: user.email,
            role: user.role,
        });

        logger.info("User authenticated", { userId: user.id, role: user.role });

        // Redirect to frontend with JWT as query param (frontend stores in memory)
        const frontendUrl = process.env.FRONTEND_URL || "http://localhost:3000";
        res.redirect(`${frontendUrl}/auth/callback?token=${token}`);
    }
);

// Get current user info (used by frontend to validate stored token)
authRouter.get("/me", (req: Request, res: Response) => {
    const auth = req.headers.authorization;
    if (!auth?.startsWith("Bearer ")) {
        return res.status(401).json({ error: "Missing token" });
    }

    const { verifyJWT } = require("../services/jwtService");
    try {
        const payload = verifyJWT(auth.slice(7));
        res.json({ userId: payload.userId, email: payload.email, role: payload.role });
    } catch {
        res.status(401).json({ error: "Invalid or expired token" });
    }
});
