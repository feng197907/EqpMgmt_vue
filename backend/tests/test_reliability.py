"""设备可靠性指标（MTBF / MTTR）测试（P1-4）。"""

from datetime import datetime, timedelta

from backend.app.models.maintenance import DeviceRepairRecord
from backend.app.services import device_service, reliability_service


def _device(db, test_user, code="REL-001", name="灌装机"):
    return device_service.create_device(
        db, device_code=code, device_name=name, current_user=test_user,
    )


def _repair(db, device_id, *, start, end, category=None, content="故障停机"):
    record = DeviceRepairRecord(
        device_id=device_id,
        content=content,
        result="fixed",
        performed_by="engineer",
        performed_at=start,
        downtime_start=start,
        downtime_end=end,
        fault_category=category,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def test_mttr_and_mtbf_math(db, test_user):
    device = _device(db, test_user)
    now = datetime.utcnow()
    # 两次停机：2 小时 + 4 小时，距窗口起点很近（属于窗口内）
    _repair(db, device.id, start=now - timedelta(days=10, hours=2), end=now - timedelta(days=10))
    _repair(db, device.id, start=now - timedelta(days=5, hours=4), end=now - timedelta(days=5))

    item = reliability_service.get_device_reliability(db, device.id, days=30)

    assert item["failure_count"] == 2
    assert item["downtime_hours"] == 6.0
    assert item["mttr_hours"] == 3.0
    # MTBF = (30*24 - 6) / 2 = 357 小时
    assert item["mtbf_hours"] == 357.0
    assert item["availability"] == round((720 - 6) / 720 * 100, 2)
    assert item["longest_downtime_hours"] == 4.0


def test_no_failure_device_is_fully_available(db, test_user):
    device = _device(db, test_user)

    item = reliability_service.get_device_reliability(db, device.id, days=90)

    assert item["failure_count"] == 0
    assert item["mttr_hours"] is None
    assert item["mtbf_hours"] is None
    assert item["availability"] == 100.0
    assert item["has_downtime_data"] is False


def test_records_outside_window_are_ignored(db, test_user):
    device = _device(db, test_user)
    now = datetime.utcnow()
    _repair(db, device.id, start=now - timedelta(days=100, hours=3), end=now - timedelta(days=100))
    _repair(db, device.id, start=now - timedelta(days=2, hours=1), end=now - timedelta(days=2))

    item = reliability_service.get_device_reliability(db, device.id, days=30)

    assert item["failure_count"] == 1
    assert item["downtime_hours"] == 1.0
    assert item["mtbf_hours"] == (30 * 24 - 1) / 1


def test_ongoing_downtime_uses_now(db, test_user):
    device = _device(db, test_user)
    now = datetime.utcnow()
    _repair(db, device.id, start=now - timedelta(hours=6), end=None)

    item = reliability_service.get_device_reliability(db, device.id, days=30)

    assert item["failure_count"] == 1
    # 未填恢复时间按「现在」算，约 6 小时
    assert 5.9 <= item["downtime_hours"] <= 6.1
    assert item["has_downtime_data"] is True


def test_repair_without_downtime_counts_failure_but_no_downtime(db, test_user):
    device = _device(db, test_user)
    record = DeviceRepairRecord(
        device_id=device.id, content="更换指示灯", result="fixed",
        performed_by="engineer", performed_at=datetime.utcnow(),
    )
    db.add(record)
    db.commit()

    item = reliability_service.get_device_reliability(db, device.id, days=30)

    assert item["failure_count"] == 1
    assert item["downtime_hours"] == 0.0
    assert item["mttr_hours"] is None
    assert item["mtbf_hours"] == 720.0


def test_overview_summary_and_ordering(db, test_user):
    bad = _device(db, test_user, code="REL-BAD", name="压片机")
    good = _device(db, test_user, code="REL-GOOD", name="干燥箱")
    now = datetime.utcnow()
    for days in (1, 2, 3):
        _repair(db, bad.id, start=now - timedelta(days=days, hours=2), end=now - timedelta(days=days))
    _repair(db, good.id, start=now - timedelta(days=4, hours=1), end=now - timedelta(days=4))

    data = reliability_service.get_overview(db, days=90)

    assert data["summary"]["window_days"] == 90
    assert data["summary"]["total_devices"] == 2
    assert data["summary"]["devices_with_failure"] == 2
    assert data["summary"]["failure_count"] == 4
    assert data["summary"]["downtime_hours"] == 7.0
    assert data["summary"]["mttr_hours"] == 1.75
    # 故障最多的设备排最前
    assert data["devices"][0]["device_id"] == bad.id

    only_bad = reliability_service.get_overview(db, days=90, only_with_failures=True)
    assert [i["device_code"] for i in only_bad["devices"]] == ["REL-BAD", "REL-GOOD"]


def test_top_fault_category(db, test_user):
    device = _device(db, test_user)
    now = datetime.utcnow()
    _repair(db, device.id, start=now - timedelta(days=3), end=now - timedelta(days=3), category="电气")
    _repair(db, device.id, start=now - timedelta(days=2), end=now - timedelta(days=2), category="电气")
    _repair(db, device.id, start=now - timedelta(days=1), end=now - timedelta(days=1), category="机械")

    item = reliability_service.get_device_reliability(db, device.id, days=30)

    assert item["top_fault_category"] == "电气"
    assert item["fault_categories"] == {"电气": 2, "机械": 1}


def test_invalid_window_falls_back_to_default(db, test_user):
    device = _device(db, test_user)

    overview = reliability_service.get_overview(db, days=7)

    assert overview["summary"]["window_days"] == reliability_service.DEFAULT_WINDOW
