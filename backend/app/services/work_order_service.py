"""维护工单服务（P1-3）。"""

from datetime import date, datetime, timedelta
from typing import List, Optional

from sqlalchemy.orm import Session

from backend.app.models.device import Device
from backend.app.models.maintenance import MaintenancePlan
from backend.app.models.user import User
from backend.app.models.work_order import (
    ChecklistItem,
    ChecklistTemplate,
    WorkOrder,
    WorkOrderItem,
)
from backend.app.services.audit_service import log_action
from backend.app.utils.field_labels import MAINTENANCE_TYPE_LABELS, label

STATUS_LABELS = {
    "pending": "待开始",
    "in_progress": "进行中",
    "pending_accept": "待验收",
    "completed": "已完成",
    "cancelled": "已取消",
}

OPEN_STATUSES = ("pending", "in_progress", "pending_accept")

# 开箱即用的检查项模板：医药工厂常见三类维护
DEFAULT_TEMPLATES = (
    (
        ("预防性维护标准检查表", "preventive"),
        [
            ("确认设备已停机并挂牌上锁", True),
            ("检查电源、接地与急停功能", True),
            ("清洁设备表面与散热通道", False),
            ("检查管路、密封件有无泄漏", True),
            ("按润滑表润滑运动部件", False),
            ("空载运行自检并记录关键参数", True),
        ],
    ),
    (
        ("日常点检表", "inspection"),
        [
            ("设备外观无异常、标识清晰", False),
            ("运行声音与振动正常", False),
            ("仪表读数在正常范围", True),
            ("无跑冒滴漏", True),
            ("现场清洁、无杂物堆放", False),
        ],
    ),
    (
        ("校准前检查表", "calibration"),
        [
            ("确认设备清洁并处于可校准状态", True),
            ("核对设备编号与校准档案一致", True),
            ("确认标准器在有效期内", True),
            ("记录环境温湿度", False),
        ],
    ),
)


def ensure_default_templates(db: Session) -> None:
    """首次启动时补齐默认检查项模板（幂等，不覆盖用户自建模板）。"""
    if db.query(ChecklistTemplate.id).first():
        return
    for (name, mtype), items in DEFAULT_TEMPLATES:
        template = ChecklistTemplate(name=name, maintenance_type=mtype, created_by="system")
        db.add(template)
        db.flush()
        for seq, (requirement, critical) in enumerate(items, start=1):
            db.add(
                ChecklistItem(
                    template_id=template.id,
                    seq=seq,
                    requirement=requirement,
                    is_critical=critical,
                )
            )
    db.commit()


def _device_or_raise(db: Session, device_id: int) -> Device:
    device = (
        db.query(Device)
        .filter(Device.id == device_id, Device.is_deleted == False)
        .first()
    )
    if not device:
        raise ValueError("设备不存在")
    return device


def _today_str() -> str:
    return date.today().isoformat()


def _is_overdue(order: WorkOrder) -> bool:
    if order.status not in OPEN_STATUSES or not order.due_date:
        return False
    return order.due_date < _today_str()


def _order_dict(db: Session, order: WorkOrder, *, with_items: bool = False) -> dict:
    device = db.query(Device).filter(Device.id == order.device_id).first()
    plan = (
        db.query(MaintenancePlan).filter(MaintenancePlan.id == order.plan_id).first()
        if order.plan_id else None
    )
    items = (
        db.query(WorkOrderItem)
        .filter(WorkOrderItem.work_order_id == order.id)
        .order_by(WorkOrderItem.seq.asc())
        .all()
    )
    return {
        "id": order.id,
        "device_id": order.device_id,
        "device_code": device.device_code if device else None,
        "device_name": device.device_name if device else None,
        "plan_id": order.plan_id,
        "plan_label": (
            f"#{plan.id} {label(plan.maintenance_type, MAINTENANCE_TYPE_LABELS)}"
            f"（{plan.next_due_date} 到期）"
            if plan else None
        ),
        "title": order.title,
        "status": order.status,
        "status_label": STATUS_LABELS.get(order.status, order.status),
        "priority": order.priority,
        "assignee": order.assignee,
        "due_date": order.due_date,
        "started_at": order.started_at,
        "completed_at": order.completed_at,
        "accepted_by": order.accepted_by,
        "accepted_at": order.accepted_at,
        "result": order.result,
        "remark": order.remark,
        "created_by": order.created_by,
        "created_at": order.created_at,
        "item_count": len(items),
        "done_count": sum(1 for i in items if i.result),
        "is_overdue": _is_overdue(order),
        "items": [
            {
                "id": i.id,
                "seq": i.seq,
                "requirement": i.requirement,
                "is_critical": bool(i.is_critical),
                "result": i.result,
                "remark": i.remark,
            }
            for i in items
        ] if with_items else [],
    }


# ── 模板 ───────────────────────────────────────────────────


def list_templates(db: Session) -> List[dict]:
    templates = db.query(ChecklistTemplate).order_by(ChecklistTemplate.id.asc()).all()
    result = []
    for t in templates:
        count = db.query(ChecklistItem).filter(ChecklistItem.template_id == t.id).count()
        result.append({
            "id": t.id,
            "name": t.name,
            "maintenance_type": t.maintenance_type,
            "is_active": bool(t.is_active),
            "item_count": count,
        })
    return result


def create_template(
    db: Session,
    *,
    name: str,
    maintenance_type: str,
    items: List[dict],
    current_user: Optional[User] = None,
) -> dict:
    name = (name or "").strip()
    if not name:
        raise ValueError("模板名称不能为空")
    if not items:
        raise ValueError("检查项不能为空")

    template = ChecklistTemplate(
        name=name,
        maintenance_type=maintenance_type or "preventive",
        created_by=current_user.username if current_user else "system",
    )
    db.add(template)
    db.flush()
    for seq, item in enumerate(items, start=1):
        requirement = (item.get("requirement") or "").strip()
        if not requirement:
            continue
        db.add(
            ChecklistItem(
                template_id=template.id,
                seq=seq,
                requirement=requirement,
                is_critical=bool(item.get("is_critical")),
            )
        )
    log_action(
        db,
        template.created_by,
        "create_checklist_template",
        "checklist_template",
        template.id,
        f"新建检查项模板 {name}",
    )
    db.commit()
    return {"id": template.id, "name": template.name, "maintenance_type": template.maintenance_type,
            "is_active": True, "item_count": len(items)}


# ── 工单 ───────────────────────────────────────────────────


def create_work_order(
    db: Session,
    *,
    device_id: int,
    title: Optional[str] = None,
    template_id: Optional[int] = None,
    plan_id: Optional[int] = None,
    assignee: Optional[str] = None,
    priority: str = "normal",
    due_date: Optional[str] = None,
    remark: Optional[str] = None,
    current_user: Optional[User] = None,
) -> dict:
    device = _device_or_raise(db, device_id)
    operator = current_user.username if current_user else "system"

    ensure_default_templates(db)

    plan = None
    if plan_id:
        plan = db.query(MaintenancePlan).filter(MaintenancePlan.id == plan_id).first()
        if not plan:
            raise ValueError("维护计划不存在")
        if plan.device_id != device_id:
            raise ValueError("维护计划不属于该设备")
        if not plan.is_active or plan.is_closed:
            raise ValueError("维护计划已停用或已关闭，不能关联新工单")
        # 关联计划后，未手工指定截止日时默认取计划的下次到期日
        if not due_date:
            due_date = plan.next_due_date

    template = None
    if template_id:
        template = db.query(ChecklistTemplate).filter(ChecklistTemplate.id == template_id).first()
    if template is None:
        # 未指定模板时，默认使用“预防性维护标准检查表”
        template = (
            db.query(ChecklistTemplate)
            .filter(ChecklistTemplate.maintenance_type == "preventive", ChecklistTemplate.is_active == True)
            .order_by(ChecklistTemplate.id.asc())
            .first()
        )

    order = WorkOrder(
        device_id=device_id,
        plan_id=plan_id,
        template_id=template.id if template else None,
        title=title or (template.name if template else f"{device.device_code} 维护工单"),
        status="pending",
        priority=priority or "normal",
        assignee=assignee,
        due_date=due_date,
        remark=remark,
        created_by=operator,
    )
    db.add(order)
    db.flush()

    if template:
        items = (
            db.query(ChecklistItem)
            .filter(ChecklistItem.template_id == template.id)
            .order_by(ChecklistItem.seq.asc())
            .all()
        )
        for item in items:
            db.add(
                WorkOrderItem(
                    work_order_id=order.id,
                    seq=item.seq,
                    requirement=item.requirement,
                    is_critical=bool(item.is_critical),
                )
            )

    log_action(
        db, operator, "create_work_order", "work_order", order.id,
        f"创建设备 {device.device_code} 的维护工单"
        + (f"，关联维护计划 #{plan.id}" if plan else ""),
    )
    db.commit()
    db.refresh(order)
    return _order_dict(db, order, with_items=True)


def list_work_orders(
    db: Session,
    *,
    status: Optional[str] = None,
    device_id: Optional[int] = None,
    assignee: Optional[str] = None,
    include_closed: bool = True,
    overdue_only: bool = False,
    limit: int = 200,
) -> List[dict]:
    query = db.query(WorkOrder)
    if overdue_only:
        query = query.filter(
            WorkOrder.status.in_(OPEN_STATUSES),
            WorkOrder.due_date.isnot(None),
            WorkOrder.due_date < _today_str(),
        )
    if status:
        query = query.filter(WorkOrder.status == status)
    if device_id:
        query = query.filter(WorkOrder.device_id == device_id)
    if assignee:
        query = query.filter(WorkOrder.assignee == assignee)
    if not include_closed:
        query = query.filter(WorkOrder.status.in_(OPEN_STATUSES))
    orders = (
        query.order_by(WorkOrder.created_at.desc(), WorkOrder.id.desc())
        .limit(limit)
        .all()
    )
    return [_order_dict(db, o) for o in orders]


def get_stats(db: Session) -> dict:
    """工单全量统计（不受列表筛选/分页影响），供页面卡片使用。"""
    today = _today_str()
    counts = {
        "pending": 0,
        "in_progress": 0,
        "pending_accept": 0,
        "completed": 0,
        "cancelled": 0,
        "overdue": 0,
        "total": 0,
    }
    rows = db.query(WorkOrder).all()
    for order in rows:
        counts["total"] += 1
        if order.status in counts:
            counts[order.status] += 1
        if _is_overdue(order):
            counts["overdue"] += 1
    counts["open"] = counts["pending"] + counts["in_progress"] + counts["pending_accept"]
    counts["as_of"] = today
    return counts


def get_work_order(db: Session, order_id: int) -> dict:
    order = db.query(WorkOrder).filter(WorkOrder.id == order_id).first()
    if not order:
        raise ValueError("工单不存在")
    return _order_dict(db, order, with_items=True)


def start_work_order(db: Session, order_id: int, *, current_user: Optional[User] = None) -> dict:
    order = db.query(WorkOrder).filter(WorkOrder.id == order_id).first()
    if not order:
        raise ValueError("工单不存在")
    if order.status != "pending":
        raise ValueError("只有待开始的工单可以开始执行")
    order.status = "in_progress"
    order.started_at = datetime.utcnow()
    log_action(
        db, current_user.username if current_user else "system",
        "start_work_order", "work_order", order.id, f"开始执行工单 {order.title}",
    )
    db.commit()
    return _order_dict(db, order, with_items=True)


def execute_work_order(
    db: Session,
    order_id: int,
    *,
    items: List[dict],
    remark: Optional[str] = None,
    current_user: Optional[User] = None,
) -> dict:
    order = db.query(WorkOrder).filter(WorkOrder.id == order_id).first()
    if not order:
        raise ValueError("工单不存在")
    if order.status != "in_progress":
        raise ValueError("只有进行中的工单可以录入执行结果")

    db_items = {
        i.id: i
        for i in db.query(WorkOrderItem)
        .filter(WorkOrderItem.work_order_id == order_id)
        .all()
    }
    for entry in items:
        item_id = entry.get("id")
        result = entry.get("result")
        if item_id not in db_items:
            raise ValueError(f"检查项 {item_id} 不属于该工单")
        if result not in {"pass", "fail", "na"}:
            raise ValueError("检查结果只能是 pass / fail / na")
        if result == "fail" and not (entry.get("remark") or "").strip():
            raise ValueError("不合格项必须填写备注说明")
        db_items[item_id].result = result
        db_items[item_id].remark = entry.get("remark")

    if remark is not None:
        order.remark = remark

    log_action(
        db, current_user.username if current_user else "system",
        "execute_work_order", "work_order", order.id, f"录入工单 {order.title} 执行结果",
    )
    db.commit()
    return _order_dict(db, order, with_items=True)


def submit_work_order(db: Session, order_id: int, *, current_user: Optional[User] = None) -> dict:
    order = db.query(WorkOrder).filter(WorkOrder.id == order_id).first()
    if not order:
        raise ValueError("工单不存在")
    if order.status != "in_progress":
        raise ValueError("只有进行中的工单可以提交验收")

    items = db.query(WorkOrderItem).filter(WorkOrderItem.work_order_id == order_id).all()
    if items and any(not i.result for i in items):
        raise ValueError("还有检查项未填写结果，不能提交验收")

    order.result = "不合格" if any(i.result == "fail" for i in items) else "合格"
    order.status = "pending_accept"
    log_action(
        db, current_user.username if current_user else "system",
        "submit_work_order", "work_order", order.id,
        f"提交工单 {order.title} 验收，结果 {order.result}",
    )
    db.commit()
    return _order_dict(db, order, with_items=True)


def accept_work_order(db: Session, order_id: int, *, current_user: Optional[User] = None) -> dict:
    order = db.query(WorkOrder).filter(WorkOrder.id == order_id).first()
    if not order:
        raise ValueError("工单不存在")
    if order.status != "pending_accept":
        raise ValueError("只有待验收的工单可以验收")

    operator = current_user.username if current_user else "system"
    order.status = "completed"
    order.accepted_by = operator
    order.accepted_at = datetime.utcnow()
    order.completed_at = datetime.utcnow()

    # 关联维护计划时，验收合格后滚动下次到期日
    if order.plan_id and order.result == "合格":
        plan = db.query(MaintenancePlan).filter(MaintenancePlan.id == order.plan_id).first()
        if plan and plan.interval_days:
            plan.next_due_date = (date.today() + timedelta(days=plan.interval_days)).isoformat()

    log_action(
        db, operator, "accept_work_order", "work_order", order.id,
        f"验收工单 {order.title}，结果 {order.result}",
    )
    db.commit()
    return _order_dict(db, order, with_items=True)


def cancel_work_order(
    db: Session,
    order_id: int,
    *,
    reason: Optional[str] = None,
    current_user: Optional[User] = None,
) -> dict:
    order = db.query(WorkOrder).filter(WorkOrder.id == order_id).first()
    if not order:
        raise ValueError("工单不存在")
    if order.status == "completed":
        raise ValueError("已完成的工单不能取消")
    order.status = "cancelled"
    if reason:
        order.remark = reason
    log_action(
        db, current_user.username if current_user else "system",
        "cancel_work_order", "work_order", order.id, f"取消工单 {order.title}：{reason or ''}",
    )
    db.commit()
    return _order_dict(db, order, with_items=True)
