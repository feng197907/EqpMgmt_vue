"""The built-in ``admin`` account approves without a signature password.

Other accounts, including other users with the admin *role*, must still pass
the existing electronic-signature password check.
"""

from datetime import datetime

from backend.app.core.security import create_access_token, get_password_hash
from backend.app.models.device import Device
from backend.app.models.device_change import DeviceStatusRequest
from backend.app.models.esign import ElectronicSignature
from backend.app.models.user import User
from backend.app.services.esign_service import is_signature_password_exempt


def _seed_change_request(db, requested_by: str):
    device = Device(
        device_code="EXEMPT-CHG-001",
        device_name="高效液相色谱仪",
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
        reason="验证 admin 免密审批",
        requested_by=requested_by,
        status="pending",
    )
    db.add(change)
    db.commit()
    db.refresh(change)
    return change


def test_only_builtin_admin_username_is_exempt():
    assert is_signature_password_exempt(User(username="admin")) is True
    assert is_signature_password_exempt(User(username="admin_test")) is False
    assert is_signature_password_exempt(User(username="qa_manager")) is False


def test_admin_can_decide_change_without_password(client, db):
    admin = User(
        username="admin",
        password=get_password_hash("Admin@1234"),
        role="admin",
        status="active",
        must_change_password=False,
    )
    db.add(admin)
    db.commit()
    db.refresh(admin)

    change = _seed_change_request(db, "admin")
    token = create_access_token({"sub": str(admin.id), "role": admin.role})

    resp = client.post(
        f"/api/v1/device-changes/{change.id}/decide",
        headers={"Authorization": f"Bearer {token}"},
        json={"action": "approve", "comment": "", "password": ""},
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["status"] == "approved"

    signature = (
        db.query(ElectronicSignature)
        .filter_by(record_type="device_change", record_id=change.id, sign_meaning="changed")
        .first()
    )
    assert signature is not None
    assert signature.signed_by == "admin"


def test_other_admin_role_user_still_needs_password(client, db, auth_headers):
    """`admin_test` has the admin role but is not the built-in admin account."""
    change = _seed_change_request(db, "admin_test")

    resp = client.post(
        f"/api/v1/device-changes/{change.id}/decide",
        headers=auth_headers,
        json={"action": "approve", "comment": "", "password": ""},
    )
    assert resp.status_code == 403, resp.text

    db.expire_all()
    stored = db.query(DeviceStatusRequest).filter_by(id=change.id).first()
    assert stored.status == "pending"
