import { query } from "../db/pool";
import { logger } from "../utils/logger";

export interface ActiveModel {
    provider: "openai" | "gemini";
    modelName: string;
    updatedAt: string;
    updatedBy: string;
}

/** In-memory cache — updated on every switch; survives within the process lifetime. */
let cachedModel: ActiveModel | null = null;

export async function getActiveModel(): Promise<ActiveModel> {
    if (cachedModel) return cachedModel;
    const rows = await query<{
        provider: string;
        model_name: string;
        updated_at: Date;
        updated_by: string;
    }>(`SELECT provider, model_name, updated_at, updated_by
      FROM active_model_config ORDER BY id DESC LIMIT 1`);

    if (rows.length === 0) {
        return {
            provider: "openai",
            modelName: process.env.OPENAI_CHAT_MODEL || "gpt-4o-mini",
            updatedAt: new Date().toISOString(),
            updatedBy: "system",
        };
    }

    const row = rows[0];
    cachedModel = {
        provider: row.provider as ActiveModel["provider"],
        modelName: row.model_name,
        updatedAt: row.updated_at.toISOString(),
        updatedBy: row.updated_by,
    };
    return cachedModel;
}

export async function setActiveModel(
    provider: "openai" | "gemini",
    modelName: string,
    updatedBy: string
): Promise<ActiveModel> {
    await query(
        `INSERT INTO active_model_config (provider, model_name, updated_at, updated_by)
     VALUES ($1, $2, NOW(), $3)`,
        [provider, modelName, updatedBy]
    );

    // Invalidate cache immediately so all subsequent calls get new value
    cachedModel = {
        provider,
        modelName,
        updatedAt: new Date().toISOString(),
        updatedBy,
    };

    logger.info("Active model switched", { provider, modelName, updatedBy });
    return cachedModel;
}
