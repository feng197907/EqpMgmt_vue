from datetime import date, timedelta

from backend.app.models.audit import AuditLog
from backend.app.models.device import Device
from backend.app.models.document import Document


def _create_document(db, *, calibration_due_date):
    device = Device(
        device_code="DEMO-CAL-COMPLETE-001",
        device_name="完成校准测试设备",
        status="active",
        is_deleted=False,
    )
    db.add(device)
    db.flush()

    doc = Document(
        device_id=device.id,
        doc_type="calibration",
        doc_name="完成校准测试记录",
        version="1.0",
        file_path="uploads/test/complete.txt",
        uploaded_by="admin_test",
        status="draft",
        is_deleted=False,
        calibration_due_date=calibration_due_date,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return doc


def test_complete_calibration_success(client, db, auth_headers):
    old_due = date.today() - timedelta(days=1)
    calibrated_date = date.today()
    cycle_days = 365
    next_due = calibrated_date + timedelta(days=cycle_days)
    doc = _create_document(db, calibration_due_date=old_due)

    resp = client.patch(
        f"/api/v1/documents/{doc.id}/complete-calibration",
        headers=auth_headers,
        json={
            "calibrated_date": calibrated_date.isoformat(),
            "cycle_days": cycle_days,
            "remark": "本院计量室完成，证书 NO.12345",
        },
    )

    assert resp.status_code == 200, resp.text
    assert resp.json()["calibration_due_date"] == next_due.isoformat()

    db.refresh(doc)
    assert doc.calibration_due_date == next_due

    log = (
        db.query(AuditLog)
        .filter(
            AuditLog.action == "complete_calibration",
            AuditLog.target_type == "document",
            AuditLog.target_id == doc.id,
        )
        .first()
    )
    assert log is not None
    assert log.before_value == old_due.isoformat()
    assert log.after_value == next_due.isoformat()
    assert calibrated_date.isoformat() in (log.details or "")
    assert "证书 NO.12345" in (log.details or "")
    assert log.reason == "本院计量室完成，证书 NO.12345"


def test_complete_calibration_allows_past_date_and_empty_remark(client, db, auth_headers):
    old_due = date.today() - timedelta(days=10)
    calibrated_date = date.today() - timedelta(days=3)
    cycle_days = 180
    next_due = calibrated_date + timedelta(days=cycle_days)
    doc = _create_document(db, calibration_due_date=old_due)

    resp = client.patch(
        f"/api/v1/documents/{doc.id}/complete-calibration",
        headers=auth_headers,
        json={
            "calibrated_date": calibrated_date.isoformat(),
            "cycle_days": cycle_days,
            "remark": "   ",
        },
    )

    assert resp.status_code == 200, resp.text
    db.refresh(doc)
    assert doc.calibration_due_date == next_due


def test_complete_calibration_rejects_future_date(client, db, auth_headers):
    old_due = date.today() - timedelta(days=1)
    doc = _create_document(db, calibration_due_date=old_due)

    resp = client.patch(
        f"/api/v1/documents/{doc.id}/complete-calibration",
        headers=auth_headers,
        json={
            "calibrated_date": (date.today() + timedelta(days=1)).isoformat(),
            "cycle_days": 365,
        },
    )

    assert resp.status_code == 400
    assert "不能晚于今天" in resp.json()["detail"]
    db.refresh(doc)
    assert doc.calibration_due_date == old_due


def test_complete_calibration_rejects_non_positive_cycle(client, db, auth_headers):
    old_due = date.today() - timedelta(days=1)
    doc = _create_document(db, calibration_due_date=old_due)

    for bad_cycle in (0, -30):
        resp = client.patch(
            f"/api/v1/documents/{doc.id}/complete-calibration",
            headers=auth_headers,
            json={
                "calibrated_date": date.today().isoformat(),
                "cycle_days": bad_cycle,
            },
        )
        assert resp.status_code == 400
        assert "周期" in resp.json()["detail"]
        db.refresh(doc)
        assert doc.calibration_due_date == old_due


def test_complete_calibration_without_prior_due(client, db, auth_headers):
    doc = _create_document(db, calibration_due_date=None)

    resp = client.patch(
        f"/api/v1/documents/{doc.id}/complete-calibration",
        headers=auth_headers,
        json={
            "calibrated_date": date.today().isoformat(),
            "cycle_days": 90,
        },
    )

    assert resp.status_code == 200, resp.text
    db.refresh(doc)
    assert doc.calibration_due_date == date.today() + timedelta(days=90)
