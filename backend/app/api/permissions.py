"""Role-permission configuration API — admin only.

Routes:
    GET  /api/v1/permissions                 -> permission catalogue
    GET  /api/v1/roles/permissions            -> every role's permission map
    GET  /api/v1/roles/{role}/permissions     -> one role's permissions
    PUT  /api/v1/roles/{role}/permissions     -> replace one role's permissions
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.app.api.deps import get_db, require_admin
from backend.app.core.permissions import (
    PERMISSIONS,
    ROLES,
    ROLE_LABELS,
)
from backend.app.models.user import User
from backend.app.schemas.permission import (
    PermissionListOut,
    AllRolePermissionsOut,
    RolePermissionsOut,
    RolePermissionsUpdate,
    MessageOut,
)
from backend.app.services import permission_service

router = APIRouter()


def _role_out(db: Session, role: str) -> RolePermissionsOut:
    return RolePermissionsOut(
        role=role,
        role_label=ROLE_LABELS.get(role, role),
        permissions=permission_service.get_permissions_for_role(db, role),
        is_admin=(role == "admin"),
    )


@router.get("/permissions", response_model=PermissionListOut)
def list_permissions(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    """Return the full permission catalogue (admin only)."""
    groups = []
    for p in PERMISSIONS:
        if p.group not in groups:
            groups.append(p.group)
    return PermissionListOut(permissions=PERMISSIONS, groups=groups)


@router.get("/roles/permissions", response_model=AllRolePermissionsOut)
def list_all_role_permissions(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    """Return every role with its current permission set (admin only)."""
    return AllRolePermissionsOut(
        roles=[_role_out(db, role) for role in ROLES]
    )


@router.get("/roles/{role}/permissions", response_model=RolePermissionsOut)
def get_role_permissions(
    role: str,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    """Return one role's permission set (admin only)."""
    if role not in ROLES:
        raise HTTPException(status_code=404, detail=f"未知角色: {role}")
    return _role_out(db, role)


@router.put("/roles/{role}/permissions", response_model=RolePermissionsOut)
def update_role_permissions(
    role: str,
    payload: RolePermissionsUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    """Replace one role's permission set (admin only).

    The ``admin`` role cannot be modified — it always owns every permission.
    """
    try:
        perms = permission_service.replace_role_permissions(
            db, role, payload.permissions, operator=admin.username
        )
    except ValueError as exc:
        msg = str(exc)
        if msg.startswith("未知角色"):
            raise HTTPException(status_code=404, detail=msg)
        raise HTTPException(status_code=400, detail=msg)
    return RolePermissionsOut(
        role=role,
        role_label=ROLE_LABELS.get(role, role),
        permissions=perms,
        is_admin=(role == "admin"),
    )
