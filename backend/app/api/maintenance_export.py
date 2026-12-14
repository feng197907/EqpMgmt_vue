"""Maintenance export routes — plans / history / repairs as styled XLSX."""

from typing import Optional

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session

from backend.app.api.deps import get_db, get_current_user
from backend.app.models.user import User
from backend.app.services import maintenance_service
from backend.app.utils.excel_export import export_to_excel_bytes
from backend.app.utils.field_labels import (
    MAINTENANCE_RESULT_LABELS,
    MAINTENANCE_TYPE_LABELS,
    URGENCY_LABELS,
    label,
)

router = APIRouter()


def _xlsx_response(prefix, title, headers, widths, rows) -> Response:
    content, filename = export_to_excel_bytes(prefix, title, headers, rows, widths)
    return Response(
        content=content,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/plans")
def export_plans(
    device_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Export maintenance plans (all or one device)."""
    rows_data = maintenance_service.list_all_plans(db, device_id=device_id)
    headers = ["设备编码", "设备名称", "维护类型", "周期(天)", "下次到期", "紧迫度", "状态", "创建人"]
    widths = [16, 22, 14, 12, 14, 12, 12, 14]
    rows = [
        [r.get("device_code"), r.get("device_name"),
         label(r.get("maintenance_type"), MAINTENANCE_TYPE_LABELS),
         r.get("interval_days"), r.get("next_due_date"),
         label(r.get("urgency"), URGENCY_LABELS),
         "关闭" if r.get("is_closed") else "进行中", r.get("created_by")]
        for r in rows_data
    ]
    return _xlsx_response("maintenance_plans", "维护计划", headers, widths, rows)


@router.get("/history-rows")
def history_rows(
    device_id: Optional[int] = None,
    maintenance_type: Optional[str] = None,
    year: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Return maintenance history as JSON with filters (for the UI table)."""
    records = maintenance_service.list_history(
        db, device_id=device_id, maintenance_type=maintenance_type, year=year,
    )
    return [
        {
            "id": r.id, "device_id": r.device_id,
            "maintenance_type": r.maintenance_type, "content": r.content,
            "result": r.result, "performed_by": r.performed_by,
            "performed_at": str(r.performed_at) if r.performed_at else None,
            "parts_used": r.parts_used,
        }
        for r in records
    ]


@router.get("/history")
def export_history(
    device_id: Optional[int] = None,
    maintenance_type: Optional[str] = None,
    year: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Export maintenance history with the same filters as the list view."""
    records = maintenance_service.list_history(
        db, device_id=device_id, maintenance_type=maintenance_type, year=year,
    )
    headers = ["ID", "设备ID", "类型", "内容", "结果", "执行人", "执行时间", "使用备件"]
    widths = [8, 10, 14, 40, 12, 14, 20, 24]
    rows = [
        [r.id, r.device_id, label(r.maintenance_type, MAINTENANCE_TYPE_LABELS),
         r.content, label(r.result, MAINTENANCE_RESULT_LABELS),
         r.performed_by, str(r.performed_at) if r.performed_at else "", r.parts_used]
        for r in records
    ]
    return _xlsx_response("maintenance_history", "维护历史", headers, widths, rows)


@router.get("/repairs")
def export_repairs(
    device_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Export repair records."""
    records = maintenance_service.list_all_repairs(db, device_id=device_id)
    headers = ["ID", "设备ID", "维修内容", "结果", "维修人", "维修时间", "使用备件"]
    widths = [8, 10, 40, 12, 14, 20, 24]
    rows = [
        [r.id, r.device_id, r.content,
         label(r.result, MAINTENANCE_RESULT_LABELS), r.performed_by,
         str(r.performed_at) if r.performed_at else "", r.parts_used]
        for r in records
    ]
    return _xlsx_response("repair_records", "维修记录", headers, widths, rows)


@router.get("/all-plans")
def global_plan_list(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Return all maintenance plans across devices (global maintenance list)."""
    return maintenance_service.list_all_plans(db)
