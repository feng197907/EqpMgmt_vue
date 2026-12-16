"""维修记录提交后自动推进故障维修计划的回归测试。

- 结果为 fixed（已修复）时，推进该设备 corrective 活跃计划的下次到期日并写审计日志。
- 结果为 pending（待处理）时，不推进计划。
"""

from datetime import date, timedelta

from backend.app.models.audit import AuditLog
from backend.app.models.device import Device
from backend.app.models.maintenance import MaintenancePlan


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


def test_fixed_repair_advances_corrective_plan(client, db, auth_headers):
    old_due = date.today() - timedelta(days=3)  # 已逾期
    device, plan = _create_device_with_corrective_plan(db, next_due=old_due.isoformat())
    expected_due = (date.today() + timedelta(days=30)).isoformat()

    resp = client.post(
        f"/api/v1/maintenance/devices/{device.id}/repair-records",
        headers=auth_headers,
        json={"content": "天平地脚倾斜不平，已调平", "result": "fixed"},
    )
    assert resp.status_code == 200, resp.text

    db.refresh(plan)
    assert plan.next_due_date == expected_due
    assert plan.next_due_date != old_due.isoformat()

    log = (
        db.query(AuditLog)
        .filter(
            AuditLog.action == "advance_plan_by_repair",
            AuditLog.target_type == "maintenance_plan",
            AuditLog.target_id == plan.id,
        )
        .first()
    )
    assert log is not None
    assert log.before_value == old_due.isoformat()
    assert log.after_value == expected_due


def test_pending_repair_does_not_advance_plan(client, db, auth_headers):
    old_due = date.today() - timedelta(days=1)
    device, plan = _create_device_with_corrective_plan(db, next_due=old_due.isoformat())

    resp = client.post(
        f"/api/v1/maintenance/devices/{device.id}/repair-records",
        headers=auth_headers,
        json={"content": "待采购配件", "result": "pending"},
    )
    assert resp.status_code == 200, resp.text

    db.refresh(plan)
    # 待处理不改变到期日，逾期状态保留
    assert plan.next_due_date == old_due.isoformat()

    log = (
        db.query(AuditLog)
        .filter(AuditLog.action == "advance_plan_by_repair")
        .first()
    )
    assert log is None
