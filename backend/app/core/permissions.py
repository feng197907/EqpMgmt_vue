"""RBAC permission definitions, role constants and permission catalogue.

This module has **no** dependency on FastAPI, ``api.deps`` or the database
layer, so it can be safely imported anywhere (including by ``api.deps`` and
the RBAC middleware) without circular imports.

The system uses a pragmatic RBAC model (方案 C):
- Roles stay as the 7 fixed enumerations below.
- Each role is mapped to a set of permission keys stored in ``role_permissions``.
- ``admin`` always owns every permission (hard-coded safety net).
- Permission keys correspond 1:1 to frontend menu / feature entries.
"""

from typing import Dict, FrozenSet, List

from pydantic import BaseModel


# ── Legacy Role Definitions (kept for backward compatibility) ──────────────

ROLES: List[str] = [
    "admin",
    "qa_manager",
    "equipment_engineer",
    "validation_engineer",
    "archivist",
    "production_supervisor",
    "metrology_engineer",
]

ROLE_LABELS: Dict[str, str] = {
    "admin": "管理员",
    "qa_manager": "质量经理",
    "equipment_engineer": "设备工程师",
    "validation_engineer": "验证工程师",
    "archivist": "档案管理员",
    "production_supervisor": "生产主管",
    "metrology_engineer": "计量工程师",
}

# Convenience sets for common role groupings
ROLE_ADMIN: FrozenSet[str] = frozenset({"admin"})
ROLE_QA: FrozenSet[str] = frozenset({"admin", "qa_manager"})
ROLE_EQUIPMENT: FrozenSet[str] = frozenset({"admin", "equipment_engineer"})
ROLE_VALIDATION: FrozenSet[str] = frozenset({"admin", "validation_engineer"})
ROLE_ARCHIVIST: FrozenSet[str] = frozenset({"admin", "archivist"})
ROLE_PRODUCTION: FrozenSet[str] = frozenset({"admin", "production_supervisor"})
ROLE_METROLOGY: FrozenSet[str] = frozenset({"admin", "metrology_engineer"})


# ── Permission Catalogue ───────────────────────────────────────────────────


class PermissionItem(BaseModel):
    """A single assignable permission (menu / feature entry)."""

    key: str
    label: str
    group: str = "业务功能"
    description: str = ""


# Ordered so the frontend can render grouped checkboxes deterministically.
PERMISSIONS: List[PermissionItem] = [
    PermissionItem(key="dashboard",         label="仪表盘",      group="业务功能"),
    PermissionItem(key="reminders",         label="提醒中心",    group="业务功能"),
    PermissionItem(key="devices",           label="设备管理",    group="业务功能"),
    PermissionItem(key="documents",         label="文档管理",    group="业务功能"),
    PermissionItem(key="doc_upload",        label="上传文档",    group="业务功能"),
    PermissionItem(key="approvals",         label="审批任务",    group="业务功能"),
    PermissionItem(key="maintenance",       label="维护管理",    group="业务功能"),
    PermissionItem(key="calibration",       label="计量校准",    group="业务功能",
                   description="校准档案、校准记录与到期提醒"),
    PermissionItem(key="spare_parts",       label="备件管理",    group="业务功能"),
    PermissionItem(key="borrowing",         label="借阅管理",    group="业务功能"),
    PermissionItem(key="esign",             label="电子签名",    group="业务功能"),
    PermissionItem(key="search",            label="全局搜索",    group="系统功能"),
    PermissionItem(key="users",             label="用户管理",    group="系统功能"),
    PermissionItem(key="audit_logs",        label="审计日志",    group="系统功能"),
    PermissionItem(key="settings",          label="系统设置",    group="系统功能"),
    PermissionItem(key="user_manual",       label="用户手册",    group="系统功能"),
    PermissionItem(key="roles",             label="角色权限配置", group="系统功能",
                   description="配置各角色可访问的菜单权限"),
]

PERMISSION_KEYS: FrozenSet[str] = frozenset(p.key for p in PERMISSIONS)
PERMISSION_LABELS: Dict[str, str] = {p.key: p.label for p in PERMISSIONS}

# Permissions admin can never lose (hard safety net beyond the role check).
ADMIN_IMMUTABLE_PERMISSIONS: FrozenSet[str] = PERMISSION_KEYS


# ── Path → Permission mapping (used by RBACMiddleware) ─────────────────────
# Longer/more specific prefixes must come first. ``None`` value means the
# path is protected only by authentication (any authenticated user allowed).

ROUTE_PERMISSION_MAP: List[tuple] = [
    # Menu-level modules — guarded by the configurable permission system.
    ("/api/v1/maintenance-export",    "maintenance"),
    ("/api/v1/maintenance",           "maintenance"),
    ("/api/v1/reliability",           "maintenance"),
    ("/api/v1/calibration",           "calibration"),
    ("/api/v1/spare-parts",           "spare_parts"),
    ("/api/v1/borrowing",             "borrowing"),
    ("/api/v1/approvals",             "approvals"),
    ("/api/v1/password/resets",       "users"),
    ("/api/v1/esign",                 "esign"),
    ("/api/v1/audit-logs",            "audit_logs"),
    ("/api/v1/settings",              "settings"),
    ("/api/v1/notifications",         "settings"),
    ("/api/v1/user-manual",           "user_manual"),
    ("/api/v1/documents",             "documents"),
    ("/api/v1/users",                 "users"),
    ("/api/v1/roles",                 "roles"),
    ("/api/v1/permissions",           "roles"),
    ("/api/v1/devices",               "devices"),
    ("/api/v1/dashboard",             "dashboard"),
    ("/api/v1/search",                "search"),
    # NOTE: /api/v1/device-changes is intentionally NOT mapped here. It has no
    # dedicated menu and stays under the legacy static role map in the
    # middleware, preserving the original 3-role restriction exactly.
]


def permission_for_path(path: str) -> str | None:
    """Return the permission key required for *path*, or ``None`` if the
    path has no module-level permission requirement.
    """
    for prefix, perm in ROUTE_PERMISSION_MAP:
        if path.startswith(prefix):
            return perm
    return None


# ── Default role → permission mapping ──────────────────────────────────────
# Mirrors the legacy static ROUTE_ROLE_MAP as closely as possible so that a
# fresh install behaves exactly like before, while every role now starts with
# the common read-only modules (dashboard/devices/documents/search).

_COMMON: FrozenSet[str] = frozenset({
    "dashboard", "reminders", "devices", "documents", "search", "user_manual",
})

DEFAULT_ROLE_PERMISSIONS: Dict[str, FrozenSet[str]] = {
    "admin": PERMISSION_KEYS,
    "qa_manager": _COMMON | frozenset({
        "doc_upload", "approvals", "maintenance", "borrowing", "esign",
    }),
    "equipment_engineer": _COMMON | frozenset({
        "doc_upload", "maintenance", "calibration", "spare_parts",
    }),
    "validation_engineer": _COMMON | frozenset({
        "doc_upload", "approvals", "maintenance", "esign",
    }),
    "archivist": _COMMON | frozenset({
        "doc_upload", "borrowing", "audit_logs",
    }),
    "production_supervisor": _COMMON | frozenset({
        "doc_upload", "approvals", "maintenance", "spare_parts",
    }),
    "metrology_engineer": _COMMON | frozenset({
        "doc_upload", "maintenance", "calibration",
    }),
}


def default_permissions_for_role(role: str) -> List[str]:
    """Return the sorted default permission keys for *role*."""
    return sorted(DEFAULT_ROLE_PERMISSIONS.get(role, _COMMON))
