"""Maintenance service — maintenance plans, records, and repair records.

All database mutations go through this module so that audit logging is
enforced consistently.
"""

from datetime import date, datetime, timedelta
from typing import Optional, List

from sqlalchemy.orm import Session

from backend.app.models.maintenance import MaintenancePlan, MaintenanceRecord, DeviceRepairRecord
from backend.app.models.device import Device
from backend.app.models.user import User
from backend.app.services.audit_service import log_action


# ── Utility helpers ────────────────────────────────────────────────────────


def calc_next_due_date(performed_at: str, interval_days: int) -> str:
    """Calculate the next due date from a performed date string and interval."""
    if isinstance(performed_at, str):
        performed_at = datetime.strptime(performed_at, "%Y-%m-%d").date()
    next_due = performed_at + timedelta(days=int(interval_days))
    return next_due.strftime("%Y-%m-%d")


def calc_urgency(due_date: Optional[str]) -> str:
    """Calculate urgency level based on how close the due date is."""
    if not due_date:
        return "info"
    if isinstance(due_date, datetime):
        due = due_date.date()
    elif isinstance(due_date, date):
        due = due_date
    else:
        due = datetime.strptime(str(due_date), "%Y-%m-%d").date()
    delta = (due - date.today()).days
    if delta <= 0:
        return "danger"
    elif delta <= 3:
        return "warning"
    elif delta <= 7:
        return "info"
    return "success"


MAINT_TYPE_LABELS = {
    "preventive": "预防性维护",
    "calibration": "校准",
    "corrective": "故障维修",
    "inspection": "定期检查",
}


def _type_label(maintenance_type: str) -> str:
    return MAINT_TYPE_LABELS.get(maintenance_type, maintenance_type)


def _active_plan_query(db: Session, device_id: int, maintenance_type: str):
    """同设备、同类型、未停用且未关闭的计划才算「占用名额」。"""
    return db.query(MaintenancePlan).filter(
        MaintenancePlan.device_id == device_id,
        MaintenancePlan.maintenance_type == maintenance_type,
        MaintenancePlan.is_active == True,
        MaintenancePlan.is_closed == False,
    )


def _duplicate_plan_error(plan: MaintenancePlan) -> ValueError:
    due = plan.next_due_date or "未设置"
    return ValueError(
        f"该设备已有「{_type_label(plan.maintenance_type)}」计划"
        f"（ID {plan.id}，下次到期 {due}），请修改该计划或先停用后再新建"
    )


def _device_or_raise(db: Session, device_id: int) -> Device:
    device = db.query(Device).filter(Device.id == device_id, Device.is_deleted == False).first()
    if not device:
        raise ValueError("设备不存在或已删除")
    return device


def _plan_to_out_dict(plan: MaintenancePlan) -> dict:
    """Convert a MaintenancePlan to a dict suitable for MaintenancePlanOut."""
    overdue_days = 0
    if plan.next_due_date:
        try:
            due = datetime.strptime(plan.next_due_date, "%Y-%m-%d").date()
            overdue_days = max((date.today() - due).days, 0)
        except (ValueError, TypeError):
            pass
    return {
        "id": plan.id,
        "device_id": plan.device_id,
        "maintenance_type": plan.maintenance_type,
        "interval_days": plan.interval_days,
        "next_due_date": plan.next_due_date,
        "is_active": bool(plan.is_active),
        "is_closed": bool(plan.is_closed),
        "closed_at": plan.closed_at,
        "closed_by": plan.closed_by,
        "close_reason": plan.close_reason,
        "created_by": plan.created_by,
        "created_at": plan.created_at,
        "updated_at": plan.updated_at,
        "urgency": calc_urgency(plan.next_due_date),
        "overdue_days": overdue_days,
    }


# ── Maintenance Plans ──────────────────────────────────────────────────────


def list_plans(
    db: Session, device_id: int, *, active_only: bool = True, include_closed: bool = False,
) -> List[dict]:
    """Return maintenance plans for a device as out-dicts."""
    _device_or_raise(db, device_id)
    q = db.query(MaintenancePlan).filter(MaintenancePlan.device_id == device_id)
    if active_only:
        q = q.filter(MaintenancePlan.is_active == True)
    if not include_closed:
        q = q.filter(MaintenancePlan.is_closed == False)
    plans = q.order_by(MaintenancePlan.next_due_date.asc()).all()
    return [_plan_to_out_dict(p) for p in plans]


def create_plan(
    db: Session,
    device_id: int,
    *,
    maintenance_type: str,
    interval_days: int,
    next_due_date: str,
    current_user: User,
) -> dict:
    """Create a maintenance plan for a device."""
    _device_or_raise(db, device_id)
    existing = _active_plan_query(db, device_id, maintenance_type).first()
    if existing:
        raise _duplicate_plan_error(existing)

    plan = MaintenancePlan(
        device_id=device_id,
        maintenance_type=maintenance_type,
        interval_days=interval_days,
        next_due_date=next_due_date,
        is_active=True,
        is_closed=False,
        created_by=current_user.username,
    )
    db.add(plan)
    db.flush()

    log_action(db, current_user.username, "create_maintenance_plan", "maintenance_plan", plan.id,
               "创建维护计划")
    db.commit()
    db.refresh(plan)
    return _plan_to_out_dict(plan)


def update_plan(
    db: Session,
    device_id: int,
    plan_id: int,
    *,
    maintenance_type: Optional[str] = None,
    interval_days: Optional[int] = None,
    next_due_date: Optional[str] = None,
    is_active: Optional[bool] = None,
    current_user: User,
) -> dict:
    """Update an existing maintenance plan."""
    _device_or_raise(db, device_id)
    plan = db.query(MaintenancePlan).filter(
        MaintenancePlan.id == plan_id, MaintenancePlan.device_id == device_id,
    ).first()
    if not plan:
        raise ValueError("维护计划不存在")

    if plan.is_closed:
        raise ValueError("该计划已关闭，不能再修改")

    before = {"interval_days": plan.interval_days, "next_due_date": plan.next_due_date}
    if maintenance_type is not None and maintenance_type != plan.maintenance_type:
        dup = _active_plan_query(db, device_id, maintenance_type).filter(
            MaintenancePlan.id != plan.id,
        ).first()
        if dup:
            raise _duplicate_plan_error(dup)
        plan.maintenance_type = maintenance_type
    if interval_days is not None:
        if interval_days < 1 or interval_days > 365:
            raise ValueError("周期需在 1–365 天之间")
        plan.interval_days = interval_days
    if next_due_date is not None:
        plan.next_due_date = next_due_date
    if is_active is not None:
        plan.is_active = bool(is_active)
    plan.updated_at = datetime.utcnow()

    after = {"interval_days": plan.interval_days, "next_due_date": plan.next_due_date}
    log_action(
        db, current_user.username, "update_maintenance_plan", "maintenance_plan", plan.id,
        "更新维护计划", before_value=str(before), after_value=str(after),
    )
    db.commit()
    db.refresh(plan)
    return _plan_to_out_dict(plan)


def delete_plan(db: Session, device_id: int, plan_id: int, *, current_user: User) -> None:
    """Soft-delete (deactivate) a maintenance plan."""
    _device_or_raise(db, device_id)
    plan = db.query(MaintenancePlan).filter(
        MaintenancePlan.id == plan_id, MaintenancePlan.device_id == device_id,
    ).first()
    if not plan:
        raise ValueError("维护计划不存在")
    if plan.is_closed:
        raise ValueError("该计划已关闭，无需重复停用")
    plan.is_active = False
    plan.updated_at = datetime.utcnow()
    log_action(db, current_user.username, "delete_maintenance_plan", "maintenance_plan", plan.id,
               "软删除维护计划")
    db.commit()


def close_plan(
    db: Session,
    device_id: int,
    plan_id: int,
    *,
    close_reason: str,
    current_user: User,
) -> None:
    """Close an overdue maintenance plan with a reason."""
    _device_or_raise(db, device_id)
    plan = db.query(MaintenancePlan).filter(
        MaintenancePlan.id == plan_id, MaintenancePlan.device_id == device_id,
    ).first()
    if not plan:
        raise ValueError("维护计划不存在")
    if plan.is_closed:
        raise ValueError("该计划已关闭，无需重复关闭")
    if not plan.is_active:
        raise ValueError("该计划已停用，无法关闭")
    if not plan.next_due_date or calc_urgency(plan.next_due_date) == "success":
        raise ValueError("只有已过了到期日的计划才能关闭")
    if not close_reason:
        raise ValueError("请填写关闭原因")

    # 关闭后该计划不再占用「同类型唯一」的名额，否则补建新计划会被一直挡住
    plan.is_closed = True
    plan.is_active = False
    plan.closed_at = datetime.utcnow()
    plan.closed_by = current_user.username
    plan.close_reason = close_reason
    plan.updated_at = datetime.utcnow()

    log_action(db, current_user.username, "close_maintenance_plan", "maintenance_plan", plan.id,
               "关闭维护计划", reason=close_reason)
    db.commit()


# ── Maintenance Records ────────────────────────────────────────────────────


def list_records(db: Session, device_id: int, plan_id: int) -> List[MaintenanceRecord]:
    """Return maintenance records for a plan."""
    _device_or_raise(db, device_id)
    return (
        db.query(MaintenanceRecord)
        .filter(MaintenanceRecord.plan_id == plan_id, MaintenanceRecord.device_id == device_id)
        .order_by(MaintenanceRecord.created_at.desc())
        .all()
    )


def create_record(
    db: Session,
    device_id: int,
    plan_id: int,
    *,
    content: str,
    result: str,
    parts_used: Optional[str] = None,
    current_user: User,
) -> MaintenanceRecord:
    """Create a maintenance record for a plan."""
    _device_or_raise(db, device_id)
    plan = db.query(MaintenancePlan).filter(
        MaintenancePlan.id == plan_id,
        MaintenancePlan.device_id == device_id,
    ).first()
    if not plan:
        raise ValueError("维护计划不存在")
    if plan.is_closed:
        raise ValueError("该计划已关闭，不能再登记维护记录")
    if not plan.is_active:
        raise ValueError("该计划已停用，请重新选择计划")
    if not content or not result:
        raise ValueError("维护内容与结果都必须填写")

    performed_at = datetime.utcnow()
    next_due = calc_next_due_date(performed_at, plan.interval_days)

    record = MaintenanceRecord(
        plan_id=plan.id,
        device_id=device_id,
        maintenance_type=plan.maintenance_type,
        content=content,
        result=result,
        performed_by=current_user.username,
        performed_at=performed_at,
        next_due_date=next_due,
        parts_used=parts_used,
    )
    db.add(record)
    if result == "qualified":
        plan.next_due_date = next_due
        plan.updated_at = datetime.utcnow()

    log_action(db, current_user.username, "create_maintenance_record", "maintenance_record",
               record.id, "提交维护记录")
    db.commit()
    db.refresh(record)
    return record


# ── Repair Records ─────────────────────────────────────────────────────────


def list_repair_records(db: Session, device_id: int) -> List[DeviceRepairRecord]:
    """Return repair records for a device."""
    _device_or_raise(db, device_id)
    return (
        db.query(DeviceRepairRecord)
        .filter(DeviceRepairRecord.device_id == device_id)
        .order_by(DeviceRepairRecord.created_at.desc())
        .all()
    )


def create_repair_record(
    db: Session,
    device_id: int,
    *,
    content: str,
    result: str,
    parts_used: Optional[str] = None,
    downtime_start=None,
    downtime_end=None,
    fault_category: Optional[str] = None,
    production_line: Optional[str] = None,
    current_user: User,
) -> DeviceRepairRecord:
    """Create a repair record for a device."""
    _device_or_raise(db, device_id)
    if not content or not result:
        raise ValueError("内容和结果不能为空")
    if downtime_start and downtime_end and downtime_end < downtime_start:
        raise ValueError("恢复时间不能早于停机开始时间")

    record = DeviceRepairRecord(
        device_id=device_id,
        content=content,
        result=result,
        performed_by=current_user.username,
        performed_at=datetime.utcnow(),
        parts_used=parts_used,
        downtime_start=downtime_start,
        downtime_end=downtime_end,
        fault_category=fault_category,
        production_line=production_line,
    )
    db.add(record)
    log_action(db, current_user.username, "create_repair_record", "repair_record", record.id,
               "提交维修记录")

    # 维修结果为「已修复」时，视同完成一次故障维修：自动推进该设备
    # 「故障维修（corrective）」活跃计划的下次到期日，使逾期提醒随之消除。
    # 同设备同类型最多只有一个活跃计划（由 _active_plan_query 约束）。
    advanced_plan = None
    if result == "fixed":
        corrective_plan = _active_plan_query(db, device_id, "corrective").first()
        if corrective_plan:
            old_due = corrective_plan.next_due_date
            next_due = calc_next_due_date(date.today(), corrective_plan.interval_days)
            corrective_plan.next_due_date = next_due
            corrective_plan.updated_at = datetime.utcnow()
            advanced_plan = corrective_plan
            log_action(
                db,
                current_user.username,
                "advance_plan_by_repair",
                "maintenance_plan",
                corrective_plan.id,
                f"维修完成（记录 {record.id}）自动更新故障维修计划下次到期日：{old_due} → {next_due}",
                before_value=old_due,
                after_value=next_due,
                reason=content,
            )

    db.commit()
    db.refresh(record)
    if advanced_plan is not None:
        db.refresh(advanced_plan)
    return record


def delete_repair_record(
    db: Session,
    device_id: int,
    record_id: int,
    *,
    current_user: User,
) -> None:
    """Hard-delete a repair record."""
    _device_or_raise(db, device_id)
    record = db.query(DeviceRepairRecord).filter(
        DeviceRepairRecord.id == record_id, DeviceRepairRecord.device_id == device_id,
    ).first()
    if not record:
        raise ValueError("维修记录不存在")
    log_action(db, current_user.username, "delete_repair_record", "repair_record", record_id,
               "删除维修记录")
    db.delete(record)
    db.commit()


# ── Global lists / history filters / export data ───────────────────────────


def list_all_plans(db: Session, *, device_id: Optional[int] = None) -> List[dict]:
    """Return maintenance plans across all devices with device info."""
    q = db.query(MaintenancePlan, Device).join(Device, MaintenancePlan.device_id == Device.id)
    if device_id:
        q = q.filter(MaintenancePlan.device_id == device_id)
    rows = q.order_by(MaintenancePlan.next_due_date).all()
    return [
        {**_plan_to_out_dict(plan),
         "device_code": device.device_code,
         "device_name": device.device_name}
        for plan, device in rows
    ]


def list_history(
    db: Session,
    *,
    device_id: Optional[int] = None,
    maintenance_type: Optional[str] = None,
    year: Optional[int] = None,
) -> List[MaintenanceRecord]:
    """Return maintenance records with type/year filters."""
    q = db.query(MaintenanceRecord)
    if device_id:
        q = q.filter(MaintenanceRecord.device_id == device_id)
    if maintenance_type:
        q = q.filter(MaintenanceRecord.maintenance_type == maintenance_type)
    if year:
        q = q.filter(MaintenanceRecord.performed_at >= f"{year}-01-01",
                     MaintenanceRecord.performed_at <= f"{year}-12-31 23:59:59")
    return q.order_by(MaintenanceRecord.performed_at.desc()).all()


def list_all_repairs(db: Session, *, device_id: Optional[int] = None) -> List[DeviceRepairRecord]:
    """Return repair records across all devices."""
    q = db.query(DeviceRepairRecord)
    if device_id:
        q = q.filter(DeviceRepairRecord.device_id == device_id)
    return q.order_by(DeviceRepairRecord.performed_at.desc()).all()
