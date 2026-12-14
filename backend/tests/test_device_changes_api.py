"""Device status-change API tests — the approval list must expose device names."""

from datetime import datetime

from backend.app.models.device import Device


def test_list_device_changes_includes_device_name(client, db, auth_headers):
    """Approval screen shows 设备名称 instead of a bare device id."""
    device = Device(
        device_code="TMP-CHG-001",
        device_name="高效液相色谱仪",
        status="active",
        created_at=datetime.utcnow(),
    )
    db.add(device)
    db.commit()
    db.refresh(device)

    resp = client.post(
        "/api/v1/device-changes/",
        headers=auth_headers,
        json={"device_id": device.id, "new_status": "maintenance", "reason": "更换密封圈"},
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["device_name"] == "高效液相色谱仪"

    resp = client.get("/api/v1/device-changes/?status=pending", headers=auth_headers)
    assert resp.status_code == 200, resp.text
    rows = resp.json()
    assert rows, "expected at least one pending change request"
    row = rows[0]
    assert row["device_id"] == device.id
    assert row["device_code"] == "TMP-CHG-001"
    assert row["device_name"] == "高效液相色谱仪"


def test_device_change_with_missing_device_returns_null_name(client, db, auth_headers):
    """A request whose device no longer exists must not break the list."""
    from backend.app.models.device_change import DeviceStatusRequest

    db.add(DeviceStatusRequest(device_id=999999, new_status="retired", requested_by="admin", status="pending"))
    db.commit()

    resp = client.get("/api/v1/device-changes/", headers=auth_headers)
    assert resp.status_code == 200, resp.text
    rows = resp.json()
    assert rows
    assert rows[0]["device_name"] is None
