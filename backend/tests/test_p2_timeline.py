"""设备时间线（P2-5）测试。"""

from datetime import date, datetime, timedelta

from backend.app.models.document import Document
from backend.app.models.maintenance import DeviceRepairRecord, MaintenanceRecord
from backend.app.services import device_service, device_timeline_service


def _device(db, test_user):
    return device_service.create_device(
        db, device_code="TL-001", device_name="时间线设备", current_user=test_user,
    )


def test_timeline_merges_sources_sorted_desc(client, auth_headers, db, test_user):
    device = _device(db, test_user)
    now = datetime.utcnow()

    db.add(Document(
        device_id=device.id, doc_name="操作手册.pdf", doc_type="manual", version="2.0",
        file_path="/tmp/tl.pdf", uploaded_by="qa", status="active",
        upload_time=now - timedelta(days=30),
    ))
    db.add(MaintenanceRecord(
        plan_id=1, device_id=device.id, maintenance_type="preventive",
        content="季度保养", result="qualified", performed_by="张工",
        performed_at=now - timedelta(days=10), next_due_date="2027-01-01",
    ))
    db.add(DeviceRepairRecord(
        device_id=device.id, content="更换轴承", result="fixed", performed_by="李工",
        performed_at=now - timedelta(days=5),
        downtime_start=now - timedelta(days=5, hours=6), downtime_end=now - timedelta(days=5),
        fault_category="机械",
    ))
    db.commit()

    data = device_timeline_service.get_timeline(db, device.id)

    assert data["device_code"] == "TL-001"
    types = [event["type"] for event in data["events"]]
    assert types == ["repair", "maintenance", "document"]
    # 时间倒序
    times = [event["time"] for event in data["events"]]
    assert times == sorted(times, reverse=True)
    assert "停机 6.0 小时" in data["events"][0]["detail"]
    assert data["counts"] == {"repair": 1, "maintenance": 1, "document": 1}


def test_timeline_document_review_event(db, test_user):
    device = _device(db, test_user)
    reviewed = datetime.utcnow() - timedelta(days=2)
    db.add(Document(
        device_id=device.id, doc_name="SOP.pdf", doc_type="sop", version="1.1",
        file_path="/tmp/sop.pdf", uploaded_by="qa", status="active",
        upload_time=datetime.utcnow() - timedelta(days=60),
        last_review_at=reviewed, last_review_by="admin",
        review_cycle_days=365, next_review_date=date.today() + timedelta(days=363),
    ))
    db.commit()

    data = device_timeline_service.get_timeline(db, device.id)

    titles = [event["title"] for event in data["events"]]
    assert any("文档复审" in title for title in titles)
    review_event = next(e for e in data["events"] if "复审" in e["title"])
    assert review_event["actor"] == "admin"
    assert review_event["type"] == "document"


def test_timeline_type_filter_and_limit(db, test_user):
    device = _device(db, test_user)
    for i in range(6):
        db.add(MaintenanceRecord(
            plan_id=1, device_id=device.id, maintenance_type="preventive",
            content=f"保养 {i}", result="qualified", performed_by="张工",
            performed_at=datetime.utcnow() - timedelta(days=i), next_due_date="2027-01-01",
        ))
    db.add(Document(
        device_id=device.id, doc_name="手册.pdf", doc_type="manual", version="1.0",
        file_path="/tmp/x.pdf", uploaded_by="qa", status="active",
        upload_time=datetime.utcnow() - timedelta(days=1),
    ))
    db.commit()

    only_docs = device_timeline_service.get_timeline(db, device.id, types=["document"])
    assert [e["type"] for e in only_docs["events"]] == ["document"]
    assert only_docs["total"] == 1

    limited = device_timeline_service.get_timeline(db, device.id, limit=3)
    assert limited["total"] == 7
    assert limited["returned"] == 3


def test_timeline_missing_device(db):
    try:
        device_timeline_service.get_timeline(db, 999999)
    except ValueError as exc:
        assert "设备不存在" in str(exc)
    else:
        raise AssertionError("设备不存在应报错")


def test_timeline_endpoint(client, auth_headers, db, test_user):
    device = _device(db, test_user)
    db.add(MaintenanceRecord(
        plan_id=1, device_id=device.id, maintenance_type="inspection",
        content="巡检", result="qualified", performed_by="张工",
        performed_at=datetime.utcnow(), next_due_date="2027-01-01",
    ))
    db.commit()

    resp = client.get(f"/api/v1/devices/{device.id}/timeline", headers=auth_headers)
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] == 1
    assert body["events"][0]["type_label"] == "维护"

    filtered = client.get(
        f"/api/v1/devices/{device.id}/timeline",
        params={"types": "document"},
        headers=auth_headers,
    ).json()
    assert filtered["events"] == []

    missing = client.get("/api/v1/devices/999999/timeline", headers=auth_headers)
    assert missing.status_code == 404
