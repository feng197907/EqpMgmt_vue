"""维护工单与检查项测试（P1-3）。"""

from datetime import date, timedelta

from backend.app.models.maintenance import MaintenancePlan
from backend.app.services import device_service, work_order_service
from backend.app.services.work_order_service import ensure_default_templates


def _device(db, test_user):
    return device_service.create_device(db, device_code="WO-001", current_user=test_user)


def test_default_templates_seeded_once(db):
    ensure_default_templates(db)
    first = work_order_service.list_templates(db)
    ensure_default_templates(db)
    second = work_order_service.list_templates(db)

    assert len(first) == 3
    assert len(second) == 3
    assert {t["maintenance_type"] for t in first} == {"preventive", "inspection", "calibration"}


def test_create_work_order_copies_checklist(db, test_user):
    device = _device(db, test_user)
    order = work_order_service.create_work_order(
        db, device_id=device.id, assignee="张工", current_user=test_user,
    )

    assert order["status"] == "pending"
    assert order["item_count"] >= 4
    assert order["done_count"] == 0
    assert all(item["result"] is None for item in order["items"])


def test_execute_requires_remark_for_fail(db, test_user):
    device = _device(db, test_user)
    order = work_order_service.create_work_order(db, device_id=device.id, current_user=test_user)
    work_order_service.start_work_order(db, order["id"], current_user=test_user)

    first = order["items"][0]
    try:
        work_order_service.execute_work_order(
            db, order["id"],
            items=[{"id": first["id"], "result": "fail", "remark": ""}],
            current_user=test_user,
        )
    except ValueError as exc:
        assert "备注" in str(exc)
    else:
        raise AssertionError("不合格项无备注应报错")


def test_full_flow_submit_and_accept(db, test_user):
    device = _device(db, test_user)
    plan = MaintenancePlan(
        device_id=device.id,
        maintenance_type="preventive",
        interval_days=30,
        next_due_date=date.today().isoformat(),
        created_by=test_user.username,
    )
    db.add(plan)
    db.commit()

    order = work_order_service.create_work_order(
        db, device_id=device.id, plan_id=plan.id, current_user=test_user,
    )
    work_order_service.start_work_order(db, order["id"], current_user=test_user)

    entries = [
        {"id": item["id"], "result": "pass"} for item in order["items"]
    ]
    work_order_service.execute_work_order(
        db, order["id"], items=entries, current_user=test_user,
    )
    submitted = work_order_service.submit_work_order(db, order["id"], current_user=test_user)

    assert submitted["status"] == "pending_accept"
    assert submitted["result"] == "合格"

    accepted = work_order_service.accept_work_order(db, order["id"], current_user=test_user)
    assert accepted["status"] == "completed"
    assert accepted["accepted_by"] == test_user.username

    db.refresh(plan)
    assert plan.next_due_date == (date.today() + timedelta(days=30)).isoformat()


def test_fail_item_makes_result_unqualified(db, test_user):
    device = _device(db, test_user)
    order = work_order_service.create_work_order(db, device_id=device.id, current_user=test_user)
    work_order_service.start_work_order(db, order["id"], current_user=test_user)

    entries = []
    for index, item in enumerate(order["items"]):
        if index == 0:
            entries.append({"id": item["id"], "result": "fail", "remark": "密封圈老化需更换"})
        else:
            entries.append({"id": item["id"], "result": "pass"})
    work_order_service.execute_work_order(db, order["id"], items=entries, current_user=test_user)

    submitted = work_order_service.submit_work_order(db, order["id"], current_user=test_user)
    assert submitted["result"] == "不合格"


def test_cannot_submit_with_unfilled_items(db, test_user):
    device = _device(db, test_user)
    order = work_order_service.create_work_order(db, device_id=device.id, current_user=test_user)
    work_order_service.start_work_order(db, order["id"], current_user=test_user)

    try:
        work_order_service.submit_work_order(db, order["id"], current_user=test_user)
    except ValueError as exc:
        assert "未填写" in str(exc)
    else:
        raise AssertionError("检查项未填完不应允许提交")


def test_overdue_flag(db, test_user):
    device = _device(db, test_user)
    order = work_order_service.create_work_order(
        db,
        device_id=device.id,
        due_date=(date.today() - timedelta(days=2)).isoformat(),
        current_user=test_user,
    )
    assert order["is_overdue"] is True
