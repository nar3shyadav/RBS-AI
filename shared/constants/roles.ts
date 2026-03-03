// Canonical RBAC role definitions for R.B.S.AI
export const RBAC_ROLES = {
    ADMIN: "ADMIN",
    MANAGER: "MANAGER",
    AGENT: "AGENT",
    PUBLIC: "PUBLIC",
} as const;

export type RBACRole = (typeof RBAC_ROLES)[keyof typeof RBAC_ROLES];

export const ROLE_HIERARCHY: Record<string, number> = {
    ADMIN: 4,
    MANAGER: 3,
    AGENT: 2,
    PUBLIC: 1,
};

// Roles that can access admin endpoints
export const ADMIN_ROLES: RBACRole[] = [RBAC_ROLES.ADMIN];

// Default role for new OAuth users
export const DEFAULT_USER_ROLE: RBACRole = RBAC_ROLES.AGENT;
