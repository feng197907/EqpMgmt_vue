"""仪表盘 KPI（P2-4）测试：校准合格率、维护按时完成率、超期数、备件成本趋势。"""

from datetime import date, datetime, timedelta

from backend.app.models.calibration import CalibrationRecord
from backend.app.models.maintenance import MaintenancePlan
from backend.app.models.spare_part import SparePart, SparePartConsumption
from backend.app.models.work_order import WorkOrder
from backend.app.services import device_service, kpi_service


def _device(db, test_user, code="KPI-001"):
    return device_service.create_device(
        db, device_code=code, device_name="KPI 设备", current_user=test_user,
    )


def test_calibration_pass_rate(db, test_user):
    device = _device(db, test_user)
    today = date.today()
    for result in ("合格", "合格", "不合格", "限用"):
        db.add(CalibrationRecord(
            device_id=device.id,
            calibrated_at=today - timedelta(days=10),
            result=result,
            calibrated_by="metrology",
        ))
    db.commit()

    data = kpi_service.calibration_pass_rate(db)

    assert data["total"] == 4
    assert data["passed"] == 2
    assert data["failed"] == 2
    assert data["rate"] == 50.0


def test_calibration_rate_none_without_records(db):
    data = kpi_service.calibration_pass_rate(db)

    assert data["total"] == 0
    assert data["rate"] is None


def test_maintenance_on_time_rate(db, test_user):
    device = _device(db, test_user)
    today = date.today()

    def order(due_offset, finished_offset, status="completed"):
        row = WorkOrder(
            device_id=device.id,
            title="按时率测试",
            status=status,
            due_date=(today + timedelta(days=due_offset)).isoformat(),
            completed_at=datetime.utcnow() - timedelta(days=finished_offset),
            created_by=test_user.username,
        )
        db.add(row)
        return row

    order(due_offset=-2, finished_offset=0)     # 截止 2 天前，今天完成 → 超期
    order(due_offset=3, finished_offset=1)      # 截止 3 天后 → 按时
    order(due_offset=1, finished_offset=1)      # 按时
    missed = order(due_offset=5, finished_offset=0, status="pending_accept")  # 未完成，不计入
    db.commit()

    data = kpi_service.maintenance_on_time_rate(db)

    assert data["total"] == 3
    assert data["with_due"] == 3
    assert data["on_time"] == 2
    assert data["rate"] == round(2 / 3 * 100, 2)
    assert missed.status == "pending_accept"


def test_overdue_counts(db, test_user):
    device = _device(db, test_user)
    today = date.today()
    db.add(MaintenancePlan(
        device_id=device.id, maintenance_type="preventive", interval_days=30,
        next_due_date=(today - timedelta(days=3)).isoformat(),
        created_by=test_user.username, is_active=True, is_closed=False,
    ))
    db.add(MaintenancePlan(
        device_id=device.id, maintenance_type="inspection", interval_days=30,
        next_due_date=(today + timedelta(days=5)).isoformat(),
        created_by=test_user.username, is_active=True, is_closed=False,
    ))
    db.add(WorkOrder(
        device_id=device.id, title="逾期工单", status="pending",
        due_date=(today - timedelta(days=1)).isoformat(), created_by=test_user.username,
    ))
    db.add(WorkOrder(
        device_id=device.id, title="已完成工单", status="completed",
        due_date=(today - timedelta(days=9)).isoformat(), created_by=test_user.username,
    ))
    db.commit()

    data = kpi_service.overdue_counts(db)

    assert data["work_orders"] == 1
    assert data["maintenance_plans"] == 1
    assert data["total"] == 2


def test_spare_cost_trend_buckets(db):
    part = SparePart(
        code="SP-KPI", name="滤芯", current_stock=10, safety_stock_min=2,
        weighted_avg_price=100,
    )
    db.add(part)
    db.commit()
    db.refresh(part)

    now = datetime.now()
    db.add(SparePartConsumption(
        spare_part_id=part.id, quantity=3, unit_price=50,
        consumed_at=now.replace(day=min(now.day, 5)),
    ))
    db.add(SparePartConsumption(
        spare_part_id=part.id, quantity=2, unit_price=25,
        consumed_at=now.replace(day=min(now.day, 5)),
    ))
    db.commit()

    trend = kpi_service.spare_cost_trend(db, months=6)

    assert len(trend) == 6
    assert trend[-1]["month"] == now.strftime("%Y-%m")
    assert trend[-1]["amount"] == 200.0     # 3*50 + 2*25
    assert trend[-1]["quantity"] == 5
    assert trend[-1]["ratio"] == 100.0
    assert trend[0]["amount"] == 0.0


def test_kpi_endpoint(client, auth_headers, db, test_user):
    device = _device(db, test_user)
    db.add(WorkOrder(
        device_id=device.id, title="待办工单", status="pending",
        due_date=(date.today() - timedelta(days=1)).isoformat(),
        created_by=test_user.username,
    ))
    db.commit()

    resp = client.get("/api/v1/dashboard/kpi", headers=auth_headers)

    assert resp.status_code == 200
    body = resp.json()
    assert body["overdue"]["total"] >= 1
    assert body["calibration"]["rate"] is None
    assert body["maintenance"]["rate"] is None
    assert body["spare_cost"]["months"] == 6
    assert len(body["spare_cost"]["trend"]) == 6
