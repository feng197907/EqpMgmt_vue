"""故障维修不再作为维护计划的回归测试。

- 新建/改类型时拒绝 corrective，故障统一由维修记录登记。
- 维修完成不再改动历史 corrective 计划，也不再写自动推进审计。
- 历史 corrective 计划不进入提醒中心和超期统计。
"""

from datetime import date, timedelta

from backend.app.models.audit import AuditLog
from backend.app.models.device import Device
from backend.app.models.maintenance import MaintenancePlan
from backend.app.services import dashboard_service, kpi_service, maintenance_service


def _create_device_with_corrective_plan(db, *, next_due):
    device = Device(
        device_code="TEST-REPAIR-ADVANCE-001",
        device_name="维修推进计划测试设备",
        status="active",
        is_deleted=False,
    )
    db.add(device)
    db.flush()

    plan = MaintenancePlan(
        device_id=device.id,
        maintenance_type="corrective",
        interval_days=30,
        next_due_date=next_due,
        is_active=True,
        is_closed=False,
        created_by="admin_test",
    )
    db.add(plan)
    db.commit()
    db.refresh(plan)
    return device, plan


def test_cannot_create_corrective_plan(db, test_user):
    device = Device(
        device_code="TEST-NO-CORRECTIVE-001",
        device_name="禁止新建故障维修计划",
        status="active",
        is_deleted=False,
    )
    db.add(device)
    db.commit()

    try:
        maintenance_service.create_plan(
            db, device.id,
            maintenance_type="corrective",
            interval_days=30,
            next_due_date=date.today().isoformat(),
            current_user=test_user,
        )
    except ValueError as exc:
        assert "维修记录" in str(exc)
    else:
        raise AssertionError("不能再创建故障维修计划")


def test_repair_does_not_change_legacy_corrective_plan(client, db, auth_headers):
    old_due = date.today() - timedelta(days=3)
    device, plan = _create_device_with_corrective_plan(db, next_due=old_due.isoformat())

    resp = client.post(
        f"/api/v1/maintenance/devices/{device.id}/repair-records",
        headers=auth_headers,
        json={"content": "天平地脚倾斜不平，已调平", "result": "fixed"},
    )
    assert resp.status_code == 200, resp.text

    db.refresh(plan)
    assert plan.next_due_date == old_due.isoformat()

    log = (
        db.query(AuditLog)
        .filter(AuditLog.action == "advance_plan_by_repair")
        .first()
    )
    assert log is None


def test_legacy_corrective_plan_not_in_reminders_or_overdue(db):
    device, plan = _create_device_with_corrective_plan(
        db, next_due=(date.today() - timedelta(days=1)).isoformat()
    )

    reminders = dashboard_service.get_reminders(db)
    assert all(item["id"] != plan.id for item in reminders["maintenance"])

    overdue = kpi_service.overdue_items(db)
    assert all(
        not (item["type"] == "maintenance_plan" and item["ref_id"] == plan.id)
        for item in overdue["items"]
    )
