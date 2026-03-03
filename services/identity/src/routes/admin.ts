import { Router, Request, Response } from "express";
import { z } from "zod";
import { verifyJWT } from "../services/jwtService";
import { getActiveModel, setActiveModel } from "../services/modelConfigService";
import { upsertFolderMapping, getAllFolderMappings } from "../services/rbacService";
import { query } from "../db/pool";
import { logger } from "../utils/logger";
import type { RBACRole } from "../../../../shared/types";

export const adminRouter = Router();

// Middleware: require admin JWT
function requireAdmin(req: Request, res: Response, next: () => void) {
    const auth = req.headers.authorization;
    if (!auth?.startsWith("Bearer ")) {
        return res.status(401).json({ error: "Missing authorization header", code: "UNAUTHORIZED" });
    }
    try {
        const payload = verifyJWT(auth.slice(7));
        if (payload.role !== "ADMIN") {
            return res.status(403).json({ error: "Admin role required", code: "FORBIDDEN" });
        }
        (req as Request & { user: typeof payload }).user = payload;
        next();
    } catch {
        res.status(401).json({ error: "Invalid or expired token", code: "UNAUTHORIZED" });
    }
}

adminRouter.use(requireAdmin);

// GET /admin/model — get active model config
adminRouter.get("/model", async (_req: Request, res: Response) => {
    const model = await getActiveModel();
    res.json(model);
});

// POST /admin/model — switch active LLM provider (FR4.0)
const ModelSwitchSchema = z.object({
    provider: z.enum(["openai", "gemini"]),
    modelName: z.string().min(1).max(100),
});

adminRouter.post("/model", async (req: Request, res: Response) => {
    const parsed = ModelSwitchSchema.safeParse(req.body);
    if (!parsed.success) {
        return res.status(400).json({
            error: "Invalid request body",
            details: parsed.error.flatten(),
            code: "VALIDATION_ERROR",
        });
    }
    const { provider, modelName } = parsed.data;
    const user = (req as Request & { user: { email: string } }).user;
    const updated = await setActiveModel(provider, modelName, user.email);
    logger.info("Admin switched model", { provider, modelName, by: user.email });
    res.json(updated);
});

// GET /admin/model/config — used by RAG service to fetch current config
adminRouter.get("/model/config", async (_req: Request, res: Response) => {
    const model = await getActiveModel();
    res.json(model);
});

// GET /admin/users — list all users
adminRouter.get("/users", async (_req: Request, res: Response) => {
    const users = await query<{
        id: string; email: string; name: string; role: string; created_at: Date;
    }>(`SELECT id, email, name, role, created_at FROM users ORDER BY created_at DESC`);
    res.json(users);
});

// PATCH /admin/users/:id/role — update user role
const RoleUpdateSchema = z.object({
    role: z.enum(["ADMIN", "MANAGER", "AGENT", "PUBLIC"]),
});

adminRouter.patch("/users/:id/role", async (req: Request, res: Response) => {
    const parsed = RoleUpdateSchema.safeParse(req.body);
    if (!parsed.success) {
        return res.status(400).json({ error: "Invalid role", code: "VALIDATION_ERROR" });
    }
    const { role } = parsed.data;
    const rows = await query<{ id: string; role: string }>(
        `UPDATE users SET role = $1, updated_at = NOW() WHERE id = $2 RETURNING id, role`,
        [role, req.params.id]
    );
    if (rows.length === 0) {
        return res.status(404).json({ error: "User not found", code: "NOT_FOUND" });
    }
    res.json(rows[0]);
});

// GET /admin/folder-mappings — list folder → role mappings
adminRouter.get("/folder-mappings", async (_req: Request, res: Response) => {
    const mappings = await getAllFolderMappings();
    res.json(mappings);
});

// PUT /admin/folder-mappings — upsert a folder → role mapping
const FolderMappingSchema = z.object({
    folderId: z.string().min(1),
    folderName: z.string().optional(),
    roles: z.array(z.enum(["ADMIN", "MANAGER", "AGENT", "PUBLIC"])).min(1),
});

adminRouter.put("/folder-mappings", async (req: Request, res: Response) => {
    const parsed = FolderMappingSchema.safeParse(req.body);
    if (!parsed.success) {
        return res.status(400).json({ error: "Invalid mapping", code: "VALIDATION_ERROR" });
    }
    const { folderId, folderName, roles } = parsed.data;
    await upsertFolderMapping(folderId, roles as RBACRole[], folderName);
    res.json({ folderId, roles, folderName });
});
