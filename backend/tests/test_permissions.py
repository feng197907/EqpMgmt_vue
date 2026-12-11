"""Tests for the progressive RBAC (role → permission) system."""

from backend.app.core.permissions import (
    DEFAULT_ROLE_PERMISSIONS,
    PERMISSION_KEYS,
    ROLES,
)
from backend.app.services import permission_service


def test_default_permissions_cover_all_roles():
    assert set(DEFAULT_ROLE_PERMISSIONS.keys()) == set(ROLES)
    for role in ROLES:
        assert set(DEFAULT_ROLE_PERMISSIONS[role]) <= set(PERMISSION_KEYS)


def test_admin_always_has_all_permissions(db):
    perms = permission_service.get_permissions_for_role(db, "admin")
    assert set(perms) == set(PERMISSION_KEYS)


def test_unseeded_role_falls_back_to_defaults(db):
    """A role with no rows returns code defaults (backward compatibility)."""
    perms = permission_service.get_permissions_for_role(db, "equipment_engineer")
    assert perms == sorted(DEFAULT_ROLE_PERMISSIONS["equipment_engineer"])


def test_replace_and_reload(db):
    permission_service.replace_role_permissions(
        db, "equipment_engineer", ["devices"], operator="tester"
    )
    perms = permission_service.get_permissions_for_role(db, "equipment_engineer")
    assert perms == ["devices"]


def test_admin_role_cannot_be_modified(db):
    import pytest

    with pytest.raises(ValueError, match="管理员"):
        permission_service.replace_role_permissions(db, "admin", ["devices"])


def test_unknown_permission_rejected(db):
    import pytest

    with pytest.raises(ValueError, match="未知权限项"):
        permission_service.replace_role_permissions(
            db, "equipment_engineer", ["not_a_real_permission"]
        )


def test_seed_is_idempotent(db):
    permission_service.seed_default_permissions(db)
    count1 = db.query(permission_service.RolePermission).count()
    permission_service.seed_default_permissions(db)
    count2 = db.query(permission_service.RolePermission).count()
    assert count1 == count2
    assert count1 > 0


# ── API-level checks ───────────────────────────────────────────────────────


def test_me_returns_permissions(client, auth_headers):
    r = client.get("/api/v1/auth/me", headers=auth_headers)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["role"] == "admin"
    assert set(body["permissions"]) == set(PERMISSION_KEYS)
    assert body["role_label"] == "管理员"


def test_permission_catalogue_admin_only(client, auth_headers, normal_auth_headers):
    r = client.get("/api/v1/permissions", headers=auth_headers)
    assert r.status_code == 200, r.text
    assert len(r.json()["permissions"]) == len(PERMISSION_KEYS)

    # Non-admin is blocked by the API dependency (middleware too).
    r2 = client.get("/api/v1/permissions", headers=normal_auth_headers)
    assert r2.status_code in (403, 404)


def test_update_role_permissions_api(client, auth_headers):
    r = client.put(
        "/api/v1/roles/equipment_engineer/permissions",
        json={"permissions": ["devices", "documents"]},
        headers=auth_headers,
    )
    assert r.status_code == 200, r.text
    assert r.json()["permissions"] == ["devices", "documents"]

    r2 = client.get("/api/v1/roles/equipment_engineer/permissions", headers=auth_headers)
    assert r2.json()["permissions"] == ["devices", "documents"]


def test_admin_permissions_immutable_via_api(client, auth_headers):
    r = client.put(
        "/api/v1/roles/admin/permissions",
        json={"permissions": ["devices"]},
        headers=auth_headers,
    )
    assert r.status_code == 400, r.text
