"""超期事项明细与工单逾期筛选测试（修复「首页 4 个、点进去全 0」）。"""

from datetime import date, timedelta

from backend.app.models.calibration import CalibrationProfile
from backend.app.models.maintenance import MaintenancePlan
from backend.app.models.work_order import WorkOrder
from backend.app.services import device_service, kpi_service, work_order_service


def _device(db, test_user, code="OV-001"):
    return device_service.create_device(
        db, device_code=code, device_name="超期设备", current_user=test_user,
    )


def _seed(db, test_user):
    """1 个逾期工单 + 1 个逾期维护计划 + 1 个逾期校准档案，另加未逾期项。"""
    device = _device(db, test_user)
    today = date.today()

    db.add(WorkOrder(
        device_id=device.id, title="逾期工单", status="pending",
        due_date=(today - timedelta(days=5)).isoformat(), created_by=test_user.username,
    ))
    db.add(WorkOrder(
        device_id=device.id, title="未逾期工单", status="pending",
        due_date=(today + timedelta(days=5)).isoformat(), created_by=test_user.username,
    ))
    db.add(WorkOrder(
        device_id=device.id, title="已完成的旧工单", status="completed",
        due_date=(today - timedelta(days=30)).isoformat(), created_by=test_user.username,
    ))

    db.add(MaintenancePlan(
        device_id=device.id, maintenance_type="preventive", interval_days=30,
        next_due_date=(today - timedelta(days=9)).isoformat(),
        created_by=test_user.username, is_active=True, is_closed=False,
    ))
    db.add(MaintenancePlan(
        device_id=device.id, maintenance_type="inspection", interval_days=30,
        next_due_date=(today + timedelta(days=2)).isoformat(),
        created_by=test_user.username, is_active=True, is_closed=False,
    ))

    db.add(CalibrationProfile(
        device_id=device.id, cycle_days=365, is_active=True,
        last_calibrated_at=today - timedelta(days=380),
        next_due_date=today - timedelta(days=15),
    ))
    db.commit()
    return device


def test_overdue_items_matches_counts(db, test_user):
    _seed(db, test_user)

    counts = kpi_service.overdue_counts(db)
    detail = kpi_service.overdue_items(db)

    assert detail["total"] == counts["total"] == 3
    assert detail["counts"] == {
        "work_orders": 1, "maintenance_plans": 1, "calibrations": 1,
    }
    assert len(detail["items"]) == 3


def test_overdue_items_fields_and_order(db, test_user):
    device = _seed(db, test_user)

    items = kpi_service.overdue_items(db)["items"]

    # 按逾期天数倒序：校准 15 天 > 维护 9 天 > 工单 5 天
    assert [i["type"] for i in items] == ["calibration", "maintenance_plan", "work_order"]
    assert [i["overdue_days"] for i in items] == [15, 9, 5]
    first = items[0]
    assert first["device_id"] == device.id
    assert first["device_code"] == device.device_code
    assert first["device_name"] == device.device_name
    assert first["type_label"] == "校准"
    assert first["due_date"] == (date.today() - timedelta(days=15)).isoformat()


def test_overdue_items_excludes_closed_and_future(db, test_user):
    _seed(db, test_user)

    items = kpi_service.overdue_items(db)["items"]

    titles = {i["title"] for i in items}
    assert "已完成的旧工单" not in titles
    assert "未逾期工单" not in titles
    assert all(i["due_date"] < date.today().isoformat() for i in items)


def test_overdue_items_limit_keeps_total(db, test_user):
    device = _seed(db, test_user)

    data = kpi_service.overdue_items(db, limit=1)

    assert data["total"] == 3
    assert data["returned"] == 1
    assert len(data["items"]) == 1
    assert data["items"][0]["device_id"] == device.id


def test_work_order_stats_full(db, test_user):
    _seed(db, test_user)

    stats = work_order_service.get_stats(db)

    assert stats["total"] == 3
    assert stats["pending"] == 2
    assert stats["completed"] == 1
    assert stats["overdue"] == 1
    assert stats["open"] == 2
    assert stats["as_of"] == date.today().isoformat()


def test_work_order_list_overdue_only(db, test_user):
    _seed(db, test_user)

    rows = work_order_service.list_work_orders(db, overdue_only=True)
    all_rows = work_order_service.list_work_orders(db)

    assert [r["title"] for r in rows] == ["逾期工单"]
    assert len(all_rows) == 3


def test_overdue_items_api(db, client, auth_headers, test_user):
    _seed(db, test_user)

    resp = client.get("/api/v1/dashboard/overdue-items", headers=auth_headers)

    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] == 3
    assert body["counts"]["work_orders"] == 1
    assert len(body["items"]) == 3


def test_work_order_stats_api(db, client, auth_headers, test_user):
    _seed(db, test_user)

    resp = client.get("/api/v1/maintenance/work-orders/stats", headers=auth_headers)

    assert resp.status_code == 200
    assert resp.json()["overdue"] == 1


def test_work_order_overdue_filter_api(db, client, auth_headers, test_user):
    _seed(db, test_user)

    resp = client.get(
        "/api/v1/maintenance/work-orders", params={"overdue": "true"}, headers=auth_headers,
    )

    assert resp.status_code == 200
    rows = resp.json()
    assert len(rows) == 1
    assert rows[0]["title"] == "逾期工单"
    assert rows[0]["is_overdue"] is True
