"""设备时间线（P2-5）：按单台设备汇总文档 / 维护 / 维修 / 校准 / 工单 / 变更 / 签名。

审计举证时最常问「这台设备这一年内发生过什么」，逐张表翻很慢，
这里把各业务表按时间轴合并成一个只读视图。

事件结构：``{type, type_label, time, title, detail, actor, ref_id, status}``
- type 用于前端筛选与图标：document / maintenance / repair / calibration /
  work_order / status_change / signature
- 时间取该业务动作的发生时间；没有发生时间的回退到创建时间
"""

from datetime import datetime
from typing import List, Optional

from sqlalchemy.orm import Session

from backend.app.models.calibration import CalibrationRecord
from backend.app.models.device import Device
from backend.app.models.device_change import DeviceStatusRequest
from backend.app.models.document import Document
from backend.app.models.esign import ElectronicSignature
from backend.app.models.maintenance import DeviceRepairRecord, MaintenanceRecord
from backend.app.models.work_order import WorkOrder

TYPE_LABELS = {
    "document": "文档",
    "maintenance": "维护",
    "repair": "维修",
    "calibration": "校准",
    "work_order": "工单",
    "status_change": "状态变更",
    "signature": "电子签名",
}

MAINT_TYPE_LABELS = {
    "calibration": "校准",
    "preventive": "预防性维护",
    "inspection": "定期检查",
    "corrective": "故障维修",
}

RESULT_LABELS = {
    "qualified": "合格",
    "pending": "待处理",
    "unqualified": "不合格",
    "fixed": "已修复",
}

DOC_STATUS_LABELS = {
    "active": "已生效",
    "draft": "草稿",
    "pending": "待审批",
    "archived": "已归档",
}

DEVICE_STATUS_LABELS = {
    "active": "运行中", "maintenance": "维护中", "inactive": "停用",
    "retired": "报废", "debug": "调试", "standby": "待机", "repair": "维修",
}


def _event(
    *, type_key: str, when: Optional[datetime], title: str, detail: str = "",
    actor: Optional[str] = None, ref_id: Optional[int] = None,
    status: Optional[str] = None,
) -> Optional[dict]:
    if not when:
        return None
    return {
        "type": type_key,
        "type_label": TYPE_LABELS.get(type_key, type_key),
        "time": when,
        "title": title,
        "detail": detail,
        "actor": actor,
        "ref_id": ref_id,
        "status": status,
    }


def get_timeline(
    db: Session,
    device_id: int,
    *,
    limit: int = 200,
    types: Optional[List[str]] = None,
) -> dict:
    """返回按时间倒序的设备事件时间线。"""
    device = db.query(Device).filter(Device.id == device_id).first()
    if not device:
        raise ValueError("设备不存在")

    events: List[dict] = []

    # 文档上传 / 复审
    for doc in db.query(Document).filter(
        Document.device_id == device_id, Document.is_deleted == False
    ).all():
        events.append(_event(
            type_key="document",
            when=doc.upload_time or doc.last_review_at,
            title=f"文档：{doc.doc_name} v{doc.version}",
            detail=f"类型 {doc.doc_type} · 状态 {DOC_STATUS_LABELS.get(doc.status, doc.status)}",
            actor=doc.uploaded_by,
            ref_id=doc.id,
            status=doc.status,
        ))
        if doc.last_review_at:
            events.append(_event(
                type_key="document",
                when=doc.last_review_at,
                title=f"文档复审：{doc.doc_name}",
                detail=f"复审周期 {doc.review_cycle_days or '-'} 天"
                       f" · 下次 {doc.next_review_date or '-'}",
                actor=doc.last_review_by,
                ref_id=doc.id,
                status="reviewed",
            ))

    # 维护记录
    for record in db.query(MaintenanceRecord).filter(
        MaintenanceRecord.device_id == device_id
    ).all():
        events.append(_event(
            type_key="maintenance",
            when=record.performed_at or record.created_at,
            title=f"{MAINT_TYPE_LABELS.get(record.maintenance_type, record.maintenance_type)}：{record.content}",
            detail=f"结果 {RESULT_LABELS.get(record.result, record.result)}"
                   + (f" · 备件 {record.parts_used}" if record.parts_used else ""),
            actor=record.performed_by,
            ref_id=record.id,
            status=record.result,
        ))

    # 维修记录（含停机时长）
    for record in db.query(DeviceRepairRecord).filter(
        DeviceRepairRecord.device_id == device_id
    ).all():
        duration = ""
        if record.downtime_start:
            end = record.downtime_end or datetime.utcnow()
            hours = max((end - record.downtime_start).total_seconds(), 0) / 3600
            duration = f" · 停机 {hours:.1f} 小时"
            if not record.downtime_end:
                duration += "（未恢复）"
        events.append(_event(
            type_key="repair",
            when=record.performed_at or record.created_at or record.downtime_start,
            title=f"维修：{record.content}",
            detail=f"结果 {RESULT_LABELS.get(record.result, record.result)}{duration}"
                   + (f" · 故障类别 {record.fault_category}" if record.fault_category else ""),
            actor=record.performed_by,
            ref_id=record.id,
            status=record.result,
        ))

    # 校准记录
    for record in db.query(CalibrationRecord).filter(
        CalibrationRecord.device_id == device_id
    ).all():
        events.append(_event(
            type_key="calibration",
            when=datetime.combine(record.calibrated_at, datetime.min.time())
            if record.calibrated_at else None,
            title=f"校准：{record.result}",
            detail=f"{record.calibration_type or '校准'}"
                   + (f" · 证书 {record.certificate_no}" if record.certificate_no else "")
                   + (f" · 有效期至 {record.valid_until}" if record.valid_until else ""),
            actor=record.calibrated_by,
            ref_id=record.id,
            status=record.result,
        ))

    # 维护工单
    for order in db.query(WorkOrder).filter(WorkOrder.device_id == device_id).all():
        events.append(_event(
            type_key="work_order",
            when=order.created_at,
            title=f"工单创建：{order.title}",
            detail=f"负责人 {order.assignee or '未指派'} · 截止 {order.due_date or '-'}",
            actor=order.created_by,
            ref_id=order.id,
            status=order.status,
        ))
        if order.started_at:
            events.append(_event(
                type_key="work_order", when=order.started_at,
                title=f"工单开始：{order.title}",
                detail=f"优先级 {order.priority}", actor=order.assignee,
                ref_id=order.id, status="in_progress",
            ))
        if order.accepted_at or order.completed_at:
            events.append(_event(
                type_key="work_order", when=order.accepted_at or order.completed_at,
                title=f"工单完成：{order.title}",
                detail=f"结果 {order.result or '-'}"
                       + (f" · 验收人 {order.accepted_by}" if order.accepted_by else ""),
                actor=order.accepted_by or order.assignee,
                ref_id=order.id, status="completed",
            ))

    # 设备状态变更
    for request in db.query(DeviceStatusRequest).filter(
        DeviceStatusRequest.device_id == device_id
    ).all():
        events.append(_event(
            type_key="status_change",
            when=request.created_at,
            title=f"状态变更申请：{DEVICE_STATUS_LABELS.get(request.current_status, request.current_status or '-')}"
                  f" → {DEVICE_STATUS_LABELS.get(request.new_status, request.new_status)}",
            detail=request.reason or "",
            actor=request.requested_by,
            ref_id=request.id,
            status=request.status,
        ))
        if request.decided_at:
            events.append(_event(
                type_key="status_change",
                when=request.decided_at,
                title=f"状态变更{('通过' if request.status == 'approved' else '驳回')}："
                      f"{DEVICE_STATUS_LABELS.get(request.new_status, request.new_status)}",
                detail=request.comment or "",
                actor=request.decided_by,
                ref_id=request.id,
                status=request.status,
            ))

    # 电子签名：按 record_type/record_id 映射回本设备的业务对象
    doc_ids = {d.id for d in db.query(Document).filter(Document.device_id == device_id).all()}
    change_ids = {r.id for r in db.query(DeviceStatusRequest).filter(
        DeviceStatusRequest.device_id == device_id
    ).all()}
    order_ids = {o.id for o in db.query(WorkOrder).filter(WorkOrder.device_id == device_id).all()}
    signatures = db.query(ElectronicSignature).filter(
        ElectronicSignature.is_deleted == False
    ).all()
    for signature in signatures:
        related = (
            (signature.record_type == "document" and signature.record_id in doc_ids)
            or (signature.record_type in ("device_change", "device_status_request")
                and signature.record_id in change_ids)
            or (signature.record_type == "work_order" and signature.record_id in order_ids)
        )
        if not related:
            continue
        events.append(_event(
            type_key="signature",
            when=signature.signed_at,
            title=f"电子签名：{signature.sign_meaning_label}",
            detail=f"对象 {signature.record_type}#{signature.record_id}"
                   + (f" · {signature.remark}" if signature.remark else ""),
            actor=signature.signed_by_display or signature.signed_by,
            ref_id=signature.id,
            status=signature.sign_meaning,
        ))

    events = [e for e in events if e]
    if types:
        wanted = {t.strip() for t in types if t.strip()}
        events = [e for e in events if e["type"] in wanted]

    events.sort(key=lambda e: e["time"], reverse=True)
    total = len(events)
    events = events[:limit]

    counts = {}
    for event in events:
        counts[event["type"]] = counts.get(event["type"], 0) + 1

    return {
        "device_id": device.id,
        "device_code": device.device_code,
        "device_name": device.device_name,
        "total": total,
        "returned": len(events),
        "counts": counts,
        "type_labels": TYPE_LABELS,
        "events": events,
    }
