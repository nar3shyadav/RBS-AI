"""Canonical RBAC role definitions for Python services."""

from enum import Enum
from typing import List


class RBACRole(str, Enum):
    ADMIN = "ADMIN"
    MANAGER = "MANAGER"
    AGENT = "AGENT"
    PUBLIC = "PUBLIC"


ROLE_HIERARCHY = {
    RBACRole.ADMIN: 4,
    RBACRole.MANAGER: 3,
    RBACRole.AGENT: 2,
    RBACRole.PUBLIC: 1,
}

ADMIN_ROLES: List[str] = [RBACRole.ADMIN]
DEFAULT_USER_ROLE: str = RBACRole.AGENT
ALL_ROLES: List[str] = [r.value for r in RBACRole]
