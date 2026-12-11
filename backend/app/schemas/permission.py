"""Schemas for the role-permission configuration API."""

from typing import Dict, List, Optional

from pydantic import BaseModel

from backend.app.core.permissions import PermissionItem


class PermissionListOut(BaseModel):
    permissions: List[PermissionItem]
    groups: List[str]
    admin_always_all: bool = True


class RolePermissionsOut(BaseModel):
    role: str
    role_label: str
    permissions: List[str]
    is_admin: bool = False


class AllRolePermissionsOut(BaseModel):
    roles: List[RolePermissionsOut]


class RolePermissionsUpdate(BaseModel):
    permissions: List[str]


class MessageOut(BaseModel):
    detail: str
