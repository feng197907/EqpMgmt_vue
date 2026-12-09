"""Audit service — centralised audit logging.

Provides :func:`log_action` that all other services call to record
audit entries.  Also exposes query helpers for the audit-log API.
"""

from typing import Optional, List

from sqlalchemy.orm import Session

from backend.app.models.audit import AuditLog
from backend.app.models.user import User


def log_action(
    db: Session,
    user: str,
    action: str,
    target_type: str,
    target_id: Optional[int] = None,
    details: Optional[str] = None,
    *,
    before_value: Optional[str] = None,
    after_value: Optional[str] = None,
    reason: Optional[str] = None,
    ip_address: Optional[str] = None,
) -> AuditLog:
    """Persist a single audit-log entry and return it.

    This is the **single source of truth** for audit logging across the
    entire Service layer.  Callers are responsible for committing the
    transaction (i.e. ``db.commit()``) as part of their own unit of work.
    """
    entry = AuditLog(
        user=user,
        action=action,
        target_type=target_type,
        target_id=target_id,
        details=details,
        before_value=before_value,
        after_value=after_value,
        reason=reason,
        ip_address=ip_address,
    )
    db.add(entry)
    return entry


def _apply_filters(q, *, user, action, target_type, start_date, end_date):
    """Apply all supported audit-log filters to a query."""
    if user:
        q = q.filter(AuditLog.user.ilike(f"%{user}%"))
    if action:
        q = q.filter(AuditLog.action.ilike(f"%{action}%"))
    if target_type:
        q = q.filter(AuditLog.target_type == target_type)
    if start_date:
        q = q.filter(AuditLog.log_time >= f"{start_date} 00:00:00")
    if end_date:
        q = q.filter(AuditLog.log_time <= f"{end_date} 23:59:59")
    return q


def query_audit_logs(
    db: Session,
    *,
    user: Optional[str] = None,
    action: Optional[str] = None,
    target_type: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    page: int = 1,
    page_size: int = 50,
) -> List[AuditLog]:
    """Return paginated audit logs, newest first, with full filters."""
    q = _apply_filters(
        db.query(AuditLog), user=user, action=action,
        target_type=target_type, start_date=start_date, end_date=end_date,
    )
    return (
        q.order_by(AuditLog.log_time.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )


def query_all_audit_logs(
    db: Session,
    *,
    user: Optional[str] = None,
    action: Optional[str] = None,
    target_type: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
) -> List[AuditLog]:
    """Return all matching audit logs (for export, no page limit)."""
    q = _apply_filters(
        db.query(AuditLog), user=user, action=action,
        target_type=target_type, start_date=start_date, end_date=end_date,
    )
    return q.order_by(AuditLog.log_time.desc()).all()


def list_target_types(db: Session) -> List[str]:
    """Return distinct target types present in the audit log."""
    rows = (
        db.query(AuditLog.target_type)
        .filter(AuditLog.target_type.isnot(None), AuditLog.target_type != "")
        .distinct()
        .order_by(AuditLog.target_type)
        .all()
    )
    return [row[0] for row in rows]
