"""Approval access follows the configurable ``approvals`` permission.

A device engineer (``equipment_engineer``) that was granted the approval
permission in 角色权限配置 must be able to open 审批任务 and decide device
status changes.  The permission must still be enforced: without the grant the
API returns 403.
"""

from datetime import datetime

from backend.app.core.security import create_access_token, get_password_hash
from backend.app.middleware.rbac import RBACMiddleware
from backend.app.models.device import Device
from backend.app.models.device_change import DeviceStatusRequest
from backend.app.models.role_permission import RolePermission
from backend.app.models.user import User


def _create_user(db, *, username: str, role: str, password: str) -> User:
    user = User(
        username=username,
        password=get_password_hash(password),
        role=role,
        status="active",
        must_change_password=False,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def _headers(user: User) -> dict:
    token = create_access_token({"sub": str(user.id), "role": user.role})
    return {"Authorization": f"Bearer {token}"}


def _seed_change(db, requested_by: str) -> DeviceStatusRequest:
    device = Device(
        device_code="PERM-CHG-001",
        device_name="纯化水系统",
        status="active",
        created_at=datetime.utcnow(),
    )
    db.add(device)
    db.commit()
    db.refresh(device)

    change = DeviceStatusRequest(
        device_id=device.id,
        current_status="active",
        new_status="maintenance",
        reason="授权测试",
        requested_by=requested_by,
        status="pending",
    )
    db.add(change)
    db.commit()
    db.refresh(change)
    return change


def test_equipment_engineer_with_approval_permission_can_open_approvals(
    client, db, monkeypatch
):
    user = _create_user(db, username="engineer_approver", role="equipment_engineer",
                        password="Engineer@1234")
    db.add(RolePermission(role="equipment_engineer", permission="approvals"))
    db.commit()

    # The middleware reads its own DB session; let it see the granted permission.
    monkeypatch.setattr(
        RBACMiddleware,
        "_resolve_permissions",
        staticmethod(lambda role: {"approvals"}),
    )

    resp = client.get("/api/v1/approvals/", headers=_headers(user))
    assert resp.status_code == 200, resp.text
    assert resp.json() == []


def test_equipment_engineer_without_approval_permission_is_denied_by_api(
    client, db, monkeypatch
):
    user = _create_user(db, username="engineer_no_approval", role="equipment_engineer",
                        password="Engineer@1234")

    # Bypass the middleware restriction to prove the endpoint itself checks it.
    monkeypatch.setattr(
        RBACMiddleware,
        "_resolve_permissions",
        staticmethod(lambda role: {"approvals"}),
    )

    resp = client.get("/api/v1/approvals/", headers=_headers(user))
    assert resp.status_code == 403, resp.text


def test_equipment_engineer_with_approval_permission_can_decide_change(client, db):
    user = _create_user(db, username="engineer_decider", role="equipment_engineer",
                        password="Engineer@1234")
    db.add(RolePermission(role="equipment_engineer", permission="approvals"))
    db.commit()
    change = _seed_change(db, user.username)

    resp = client.post(
        f"/api/v1/device-changes/{change.id}/decide",
        headers=_headers(user),
        json={"action": "approve", "comment": "授权通过", "password": "Engineer@1234"},
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["status"] == "approved"
