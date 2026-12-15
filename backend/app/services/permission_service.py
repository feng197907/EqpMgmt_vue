"""Role-permission service — the single source of truth for "what can a role do".

Design notes:
- ``admin`` is special: it always owns every permission regardless of what is
  stored in the database.  This is the hard safety net (RK-03) so an admin can
  never accidentally lock themselves out.
- For all other roles, grants are read from ``role_permissions``.
- If a role has **no rows at all**, it falls back to the code-defined defaults
  (backward compatible with databases created before this feature existed).
"""

from typing import Dict, FrozenSet, List, Set

from sqlalchemy.orm import Session

from backend.app.core.permissions import (
    ADMIN_IMMUTABLE_PERMISSIONS,
    PERMISSION_KEYS,
    ROLES,
    ROLE_LABELS,
    default_permissions_for_role,
)
from backend.app.models.role_permission import RolePermission
from backend.app.services.audit_service import log_action


# ── Read ────────────────────────────────────────────────────────────────────


def get_permissions_for_role(db: Session, role: str) -> List[str]:
    """Return the sorted permission keys granted to *role*.

    ``admin`` always receives the full catalogue.  A role with no stored rows
    receives its code-defined defaults (and is seeded on the next startup).
    """
    if role == "admin":
        return sorted(ADMIN_IMMUTABLE_PERMISSIONS)

    rows = (
        db.query(RolePermission.permission)
        .filter(RolePermission.role == role)
        .all()
    )
    if rows:
        # Only return keys still present in the catalogue (drop stale ones).
        return sorted({r[0] for r in rows} & set(PERMISSION_KEYS))

    return default_permissions_for_role(role)


def get_permissions_map(db: Session) -> Dict[str, List[str]]:
    """Return ``{role: [permission, ...]}`` for every known role."""
    return {role: get_permissions_for_role(db, role) for role in ROLES}


def role_has_permission(db: Session, role: str, permission: str) -> bool:
    """Fast check used by the auth dependencies.

    Uses :func:`get_permissions_for_role` so the code-defined defaults still
    apply on databases that have not been seeded yet, matching the RBAC
    middleware behaviour.
    """
    if role == "admin":
        return True
    if permission not in PERMISSION_KEYS:
        return False
    return permission in get_permissions_for_role(db, role)


# ── Write ───────────────────────────────────────────────────────────────────


def replace_role_permissions(
    db: Session,
    role: str,
    permissions: List[str],
    *,
    operator: str = "system",
) -> List[str]:
    """Atomically replace the permission set for *role*.

    Raises ``ValueError`` for unknown roles, unknown permission keys, or any
    attempt to modify the ``admin`` role.  Returns the new sorted permission
    list.
    """
    if role not in ROLES:
        raise ValueError(f"未知角色: {role}")
    if role == "admin":
        raise ValueError("管理员角色始终拥有全部权限，不可修改")

    clean = set(permissions or [])
    unknown = clean - set(PERMISSION_KEYS)
    if unknown:
        raise ValueError(f"未知权限项: {', '.join(sorted(unknown))}")

    before = get_permissions_for_role(db, role)

    db.query(RolePermission).filter(RolePermission.role == role).delete(
        synchronize_session=False
    )
    for perm in sorted(clean):
        db.add(RolePermission(role=role, permission=perm))

    log_action(
        db,
        operator,
        "update_role_permissions",
        "role_permission",
        None,
        f"更新角色 {ROLE_LABELS.get(role, role)} 的菜单权限",
        before_value=str(before),
        after_value=str(sorted(clean)),
    )

    db.commit()
    return sorted(clean)


def seed_default_permissions(db: Session) -> None:
    """Seed defaults for any role that has no rows yet (idempotent).

    Called on every startup.  Existing configurations are never overwritten —
    only roles with zero stored rows are populated, so an upgrade will not
    reset permissions that an administrator has already customised.
    """
    for role in ROLES:
        if role == "admin":
            continue  # admin never needs rows
        exists = (
            db.query(RolePermission.role)
            .filter(RolePermission.role == role)
            .first()
        )
        if exists:
            continue
        for perm in default_permissions_for_role(role):
            db.add(RolePermission(role=role, permission=perm))
    db.commit()
