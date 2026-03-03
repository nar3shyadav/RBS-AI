import { query } from "../db/pool";
import { logger } from "../utils/logger";
import type { RBACRole } from "../../../../shared/types";

export interface FolderRoleMapping {
    folderId: string;
    folderName?: string;
    roles: RBACRole[];
}

/**
 * Return the RBAC roles for a given list of Drive folder IDs.
 * The permissions are sourced from DB + env config (DB wins on conflict).
 */
export async function getRolesForFolders(
    folderIds: string[]
): Promise<RBACRole[]> {
    if (folderIds.length === 0) return ["PUBLIC"];

    try {
        const rows = await query<{ roles: string[] }>(
            `SELECT roles FROM folder_role_mappings WHERE folder_id = ANY($1)`,
            [folderIds]
        );

        const roleSet = new Set<string>();
        rows.forEach((r) => r.roles.forEach((role) => roleSet.add(role)));

        // Also check env JSON map as fallback
        const envMap = getEnvFolderRoleMap();
        folderIds.forEach((fid) => {
            const envRoles = envMap[fid];
            if (envRoles) envRoles.forEach((r) => roleSet.add(r));
        });

        return roleSet.size > 0
            ? (Array.from(roleSet) as RBACRole[])
            : ["PUBLIC"];
    } catch (err) {
        logger.error("Failed to get roles for folders", { error: (err as Error).message });
        return ["PUBLIC"];
    }
}

/**
 * Return all folder-role mappings from the database.
 */
export async function getAllFolderMappings(): Promise<FolderRoleMapping[]> {
    const rows = await query<{
        folder_id: string;
        folder_name: string;
        roles: string[];
    }>(`SELECT folder_id, folder_name, roles FROM folder_role_mappings`);
    return rows.map((r) => ({
        folderId: r.folder_id,
        folderName: r.folder_name,
        roles: r.roles as RBACRole[],
    }));
}

/**
 * Upsert a folder-role mapping (admin operation).
 */
export async function upsertFolderMapping(
    folderId: string,
    roles: RBACRole[],
    folderName?: string
): Promise<void> {
    await query(
        `INSERT INTO folder_role_mappings (folder_id, folder_name, roles, updated_at)
     VALUES ($1, $2, $3, NOW())
     ON CONFLICT (folder_id) DO UPDATE
       SET roles = EXCLUDED.roles,
           folder_name = EXCLUDED.folder_name,
           updated_at = NOW()`,
        [folderId, folderName || null, roles]
    );
}

function getEnvFolderRoleMap(): Record<string, string[]> {
    try {
        return JSON.parse(process.env.DRIVE_FOLDER_ROLE_MAP || "{}");
    } catch {
        return {};
    }
}
