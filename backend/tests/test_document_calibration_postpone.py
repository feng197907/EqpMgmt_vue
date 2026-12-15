from datetime import date, timedelta

from backend.app.models.audit import AuditLog
from backend.app.models.device import Device
from backend.app.models.document import Document


def _create_document(db, *, calibration_due_date):
    device = Device(
        device_code="DEMO-CAL-POSTPONE-001",
        device_name="延期测试设备",
        status="active",
        is_deleted=False,
    )
    db.add(device)
    db.flush()

    doc = Document(
        device_id=device.id,
        doc_type="calibration",
        doc_name="延期测试校准记录",
        version="1.0",
        file_path="uploads/test/postpone.txt",
        uploaded_by="admin_test",
        status="draft",
        is_deleted=False,
        calibration_due_date=calibration_due_date,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return doc


def test_postpone_calibration_due_date_success(client, db, auth_headers):
    old_due = date.today() - timedelta(days=1)
    new_due = date.today() + timedelta(days=30)
    doc = _create_document(db, calibration_due_date=old_due)

    resp = client.patch(
        f"/api/v1/documents/{doc.id}/calibration-due-date",
        headers=auth_headers,
        json={
            "calibration_due_date": new_due.isoformat(),
            "reason": "等待外校机构排期",
        },
    )

    assert resp.status_code == 200, resp.text
    assert resp.json()["calibration_due_date"] == new_due.isoformat()

    db.refresh(doc)
    assert doc.calibration_due_date == new_due

    log = (
        db.query(AuditLog)
        .filter(
            AuditLog.action == "postpone_calibration_due",
            AuditLog.target_type == "document",
            AuditLog.target_id == doc.id,
        )
        .first()
    )
    assert log is not None
    assert log.before_value == old_due.isoformat()
    assert log.after_value == new_due.isoformat()
    assert log.reason == "等待外校机构排期"
    assert "等待外校机构排期" in (log.details or "")


def test_postpone_calibration_due_date_rejects_not_later(client, db, auth_headers):
    old_due = date.today() - timedelta(days=1)
    doc = _create_document(db, calibration_due_date=old_due)

    resp = client.patch(
        f"/api/v1/documents/{doc.id}/calibration-due-date",
        headers=auth_headers,
        json={
            "calibration_due_date": old_due.isoformat(),
            "reason": "重复提交",
        },
    )

    assert resp.status_code == 400
    assert "晚于当前到期日" in resp.json()["detail"]
    db.refresh(doc)
    assert doc.calibration_due_date == old_due


def test_postpone_calibration_due_date_rejects_empty_reason(client, db, auth_headers):
    old_due = date.today() - timedelta(days=1)
    doc = _create_document(db, calibration_due_date=old_due)

    resp = client.patch(
        f"/api/v1/documents/{doc.id}/calibration-due-date",
        headers=auth_headers,
        json={
            "calibration_due_date": (date.today() + timedelta(days=7)).isoformat(),
            "reason": "   ",
        },
    )

    assert resp.status_code == 400
    assert "延期原因" in resp.json()["detail"]
    db.refresh(doc)
    assert doc.calibration_due_date == old_due


def test_postpone_calibration_due_date_rejects_document_without_due(client, db, auth_headers):
    doc = _create_document(db, calibration_due_date=None)

    resp = client.patch(
        f"/api/v1/documents/{doc.id}/calibration-due-date",
        headers=auth_headers,
        json={
            "calibration_due_date": (date.today() + timedelta(days=7)).isoformat(),
            "reason": "首次设置",
        },
    )

    assert resp.status_code == 400
    assert "未设置校准到期日" in resp.json()["detail"]
