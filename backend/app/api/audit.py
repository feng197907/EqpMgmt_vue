"""Audit, settings, and search routes.

All business logic is delegated to corresponding Service modules.
This router keeps the same URL structure as before but no longer
contains inline DB operations.
"""

from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import Response
from sqlalchemy.orm import Session

from backend.app.api.deps import get_db, get_current_user
from backend.app.models.user import User
from backend.app.schemas.audit import AuditLogOut
from backend.app.schemas.settings import SettingOut, SettingUpdate
from backend.app.services import audit_service
from backend.app.services import settings_service
from backend.app.services import search_service
from backend.app.utils.field_labels import audit_action_label, audit_target_label

router = APIRouter()


# ---- Audit Logs ----

@router.get("/audit-logs", response_model=List[AuditLogOut])
def list_audit_logs(
    user: Optional[str] = None,
    action: Optional[str] = None,
    target_type: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, le=200),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Return paginated audit logs with full filter support."""
    return audit_service.query_audit_logs(
        db, user=user, action=action, target_type=target_type,
        start_date=start_date, end_date=end_date,
        page=page, page_size=page_size,
    )


@router.get("/audit-logs/target-types")
def audit_target_types(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Return distinct target types for the filter dropdown."""
    return audit_service.list_target_types(db)


@router.get("/audit-logs/export")
def export_audit_logs(
    request: Request,
    user: Optional[str] = None,
    action: Optional[str] = None,
    target_type: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Export filtered audit logs as styled XLSX (no page limit).

    The export action itself is written to the audit trail for GMP traceability.
    """
    from backend.app.utils.excel_export import export_to_excel_bytes

    rows = audit_service.query_all_audit_logs(
        db, user=user, action=action, target_type=target_type,
        start_date=start_date, end_date=end_date,
    )
    has_filters = any([user, action, target_type, start_date, end_date])

    headers = ["操作人", "时间", "操作", "目标类型", "目标ID", "详情",
               "操作前值", "操作后值", "修改原因", "IP"]
    widths = [16, 20, 22, 16, 12, 40, 30, 30, 30, 18]
    data = [
        [r.user, str(r.log_time) if r.log_time else "",
         audit_action_label(r.action), audit_target_label(r.target_type),
         r.target_id, r.details, r.before_value, r.after_value, r.reason, r.ip_address]
        for r in rows
    ]
    content, filename = export_to_excel_bytes(
        "audit_log_filtered" if has_filters else "audit_log_all",
        "审计日志", headers, data, widths,
    )

    # 导出留痕（本次导出不写入当前文件）
    ip = request.client.host if request.client else None
    audit_service.log_action(
        db, current_user.username, "export_audit_log", "audit_log", None,
        f"导出审计日志：{'筛选结果' if has_filters else '全部'}，共 {len(rows)} 条",
        ip_address=ip,
    )
    db.commit()

    return Response(
        content=content,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


# ---- System Settings ----

@router.get("/settings", response_model=List[SettingOut])
def list_settings(db: Session = Depends(get_db)):
    """Return all system settings.

    首次访问时补齐默认项，否则 system_settings 表为空会让设置页渲染成空白。
    """
    settings_service.ensure_default_settings(db)
    return settings_service.list_settings(db)


@router.put("/settings/{setting_key}", response_model=SettingOut)
def update_setting(
    setting_key: str,
    payload: SettingUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Update (or create) a system setting."""
    return settings_service.update_setting(
        db, setting_key, setting_value=payload.setting_value, current_user=current_user,
    )


# ---- Global Search ----

@router.get("/search")
def global_search(
    q: str = Query(..., min_length=1),
    type: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """Unified search across devices, documents, and borrow records."""
    return search_service.global_search(db, q=q, type=type)
