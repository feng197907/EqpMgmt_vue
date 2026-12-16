"""Dashboard service — aggregated statistics and reminder centre.

Queries multiple models to build a unified stats payload.
"""

from datetime import date, timedelta
from typing import List, Dict, Any

from sqlalchemy.orm import Session

from backend.app.models.device import Device
from backend.app.models.document import Document
from backend.app.models.maintenance import MaintenancePlan
from backend.app.models.approval import ApprovalRequest
from backend.app.models.borrowing import BorrowRecord
from backend.app.models.spare_part import SparePart, SparePartAlert
from backend.app.models.password_reset import PasswordResetRequest
from backend.app.models.device_change import DeviceStatusRequest
from backend.app.schemas.dashboard import DashboardStats


def get_dashboard_stats(db: Session) -> DashboardStats:
    """Compute and return aggregated dashboard statistics."""
    total_devices = db.query(Device).filter(Device.is_deleted == False).count()
    active_devices = db.query(Device).filter(Device.is_deleted == False, Device.status == "active").count()

    # Overdue maintenance: plans that are active, not closed, and next_due_date < today
    from datetime import date
    overdue_maintenance = 0
    plans = db.query(MaintenancePlan).filter(
        MaintenancePlan.is_active == True,
        MaintenancePlan.is_closed == False,
    ).all()
    for plan in plans:
        if plan.next_due_date:
            try:
                due = date.fromisoformat(plan.next_due_date)
                if due < date.today():
                    overdue_maintenance += 1
            except (ValueError, TypeError):
                pass

    pending_approvals = db.query(ApprovalRequest).filter(ApprovalRequest.status == "pending").count()
    borrowed_documents = db.query(BorrowRecord).filter(BorrowRecord.status == "borrowed").count()

    low_stock_parts = db.query(SparePart).filter(
        SparePart.is_active == True,
        SparePart.current_stock > 0,
        SparePart.current_stock <= SparePart.safety_stock_min,
    ).count()

    unresolved_alerts = db.query(SparePartAlert).filter(SparePartAlert.is_resolved == False).count()
    pending_password_resets = db.query(PasswordResetRequest).filter(
        PasswordResetRequest.status == "pending"
    ).count()
    pending_device_changes = db.query(DeviceStatusRequest).filter(
        DeviceStatusRequest.status == "pending"
    ).count()

    return DashboardStats(
        total_devices=total_devices,
        active_devices=active_devices,
        overdue_maintenance=overdue_maintenance,
        pending_approvals=pending_approvals,
        borrowed_documents=borrowed_documents,
        low_stock_parts=low_stock_parts,
        unresolved_alerts=unresolved_alerts,
        pending_password_resets=pending_password_resets,
        pending_device_changes=pending_device_changes,
    )


# ── Reminder Centre ──────────────────────────────────────────────────────


def _severity_for_due(due: date, today: date) -> tuple:
    """Return (severity, label) for a due date."""
    days = (due - today).days
    if days < 0:
        return "danger", "已逾期"
    if days == 0:
        return "warning", "今日到期"
    if days <= 7:
        return "warning", "7日内到期"
    return "info", "需关注"


def get_reminders(db: Session, *, days: int = 30) -> Dict[str, Any]:
    """Aggregate all pending todos for the reminder centre.

    Mirrors the GitHub Flask version's ``/reminders`` page: calibration due
    (documents + calibration-type maintenance plans), maintenance due
    (overdue / today / within 7 days), pending approvals, borrowed documents,
    and unresolved spare-part alerts.
    """
    today = date.today()
    result: Dict[str, Any] = {
        "calibration": [],
        "maintenance": [],
        "approvals": [],
        "borrowed": [],
        "spare_alerts": [],
        "device_changes": [],
        "reviews": [],
        "summary": {},
    }

    # Calibration due — from documents (calibration_due_date)
    cal_docs = (
        db.query(Document, Device)
        .join(Device, Document.device_id == Device.id)
        .filter(
            Document.is_deleted == False,
            Document.calibration_due_date.isnot(None),
        )
        .all()
    )
    for doc, dev in cal_docs:
        due = doc.calibration_due_date
        if isinstance(due, str):
            try:
                due = date.fromisoformat(due)
            except ValueError:
                continue
        if (due - today).days > days:
            continue
        severity, label = _severity_for_due(due, today)
        result["calibration"].append({
            "source": "document",
            "id": doc.id,
            "device_id": dev.id,
            "device_code": dev.device_code,
            "device_name": dev.device_name,
            "title": doc.doc_name,
            "due_date": due.isoformat(),
            "days_left": (due - today).days,
            "severity": severity,
            "label": label,
        })

    # Calibration due — from maintenance plans of type calibration
    cal_plans = (
        db.query(MaintenancePlan, Device)
        .join(Device, MaintenancePlan.device_id == Device.id)
        .filter(
            MaintenancePlan.is_active == True,
            MaintenancePlan.is_closed == False,
            MaintenancePlan.maintenance_type == "calibration",
        )
        .all()
    )
    for plan, dev in cal_plans:
        try:
            due = date.fromisoformat(plan.next_due_date)
        except (ValueError, TypeError):
            continue
        if (due - today).days > days:
            continue
        severity, label = _severity_for_due(due, today)
        result["calibration"].append({
            "source": "maintenance_plan",
            "id": plan.id,
            "device_id": dev.id,
            "device_code": dev.device_code,
            "device_name": dev.device_name,
            "title": "校准计划",
            "due_date": due.isoformat(),
            "days_left": (due - today).days,
            "severity": severity,
            "label": label,
        })

    # Calibration due — from calibration profiles (P1-2)
    from backend.app.models.calibration import CalibrationProfile

    cal_profiles = (
        db.query(CalibrationProfile, Device)
        .join(Device, CalibrationProfile.device_id == Device.id)
        .filter(
            Device.is_deleted == False,
            CalibrationProfile.is_active == True,
            CalibrationProfile.next_due_date.isnot(None),
        )
        .all()
    )
    for profile, dev in cal_profiles:
        due = profile.next_due_date
        if isinstance(due, str):
            try:
                due = date.fromisoformat(due)
            except ValueError:
                continue
        if due is None or (due - today).days > days:
            continue
        severity, label = _severity_for_due(due, today)
        result["calibration"].append({
            "source": "calibration_profile",
            "id": profile.id,
            "device_id": dev.id,
            "device_code": dev.device_code,
            "device_name": dev.device_name,
            "title": "校准档案",
            "due_date": due.isoformat(),
            "days_left": (due - today).days,
            "severity": severity,
            "label": label,
        })

    # Maintenance due — all non-calibration plans within 7 days (or overdue)
    plans = (
        db.query(MaintenancePlan, Device)
        .join(Device, MaintenancePlan.device_id == Device.id)
        .filter(
            MaintenancePlan.is_active == True,
            MaintenancePlan.is_closed == False,
            MaintenancePlan.maintenance_type != "calibration",
            MaintenancePlan.maintenance_type != "corrective",
        )
        .all()
    )
    for plan, dev in plans:
        try:
            due = date.fromisoformat(plan.next_due_date)
        except (ValueError, TypeError):
            continue
        days_left = (due - today).days
        if days_left > 7:
            continue
        severity, label = _severity_for_due(due, today)
        result["maintenance"].append({
            "id": plan.id,
            "device_id": dev.id,
            "device_code": dev.device_code,
            "device_name": dev.device_name,
            "maintenance_type": plan.maintenance_type,
            "due_date": due.isoformat(),
            "days_left": days_left,
            "severity": severity,
            "label": label,
        })

    result["calibration"].sort(key=lambda x: x["due_date"])
    result["maintenance"].sort(key=lambda x: x["due_date"])

    # Pending approvals
    approvals = (
        db.query(ApprovalRequest, Document)
        .outerjoin(Document, ApprovalRequest.doc_id == Document.id)
        .filter(ApprovalRequest.status == "pending")
        .all()
    )
    for req, doc in approvals:
        result["approvals"].append({
            "id": req.id,
            "doc_name": doc.doc_name if doc else f"文档#{req.doc_id}",
            "created_by": req.created_by,
            "created_at": str(req.created_at) if req.created_at else None,
        })

    # Borrowed documents (overdue highlighted)
    borrowed = (
        db.query(BorrowRecord, Document)
        .join(Document, BorrowRecord.doc_id == Document.id)
        .filter(BorrowRecord.status == "borrowed")
        .all()
    )
    for record, doc in borrowed:
        overdue = bool(record.expected_return_date and record.expected_return_date < today)
        result["borrowed"].append({
            "id": record.id,
            "doc_name": doc.doc_name,
            "borrower": record.borrower,
            "expected_return_date": record.expected_return_date.isoformat()
            if record.expected_return_date else None,
            "severity": "danger" if overdue else "info",
        })

    # Unresolved spare-part alerts
    alerts = db.query(SparePartAlert).filter(SparePartAlert.is_resolved == False).all()
    for alert in alerts:
        result["spare_alerts"].append({
            "id": alert.id,
            "spare_part_id": alert.spare_part_id,
            "alert_type": alert.alert_type,
            "current_stock": alert.current_stock,
            "threshold": alert.threshold,
        })

    # Pending device changes — outer join so the device name can be shown and
    # requests pointing at deleted devices still surface.
    changes = (
        db.query(DeviceStatusRequest, Device)
        .outerjoin(Device, DeviceStatusRequest.device_id == Device.id)
        .filter(DeviceStatusRequest.status == "pending")
        .all()
    )
    for change, device in changes:
        result["device_changes"].append({
            "id": change.id,
            "device_id": change.device_id,
            "device_code": device.device_code if device else None,
            "device_name": device.device_name if device else None,
            "new_status": change.new_status,
            "reason": change.reason,
        })

    # Document periodic review due (P1-8)
    review_docs = (
        db.query(Document, Device)
        .join(Device, Document.device_id == Device.id)
        .filter(
            Document.is_deleted == False,
            Document.next_review_date.isnot(None),
            Document.status.in_(["active", "archived"]),
        )
        .all()
    )
    for doc, dev in review_docs:
        due = doc.next_review_date
        if isinstance(due, str):
            try:
                due = date.fromisoformat(due)
            except ValueError:
                continue
        if due is None or (due - today).days > days:
            continue
        severity, label = _severity_for_due(due, today)
        result["reviews"].append({
            "id": doc.id,
            "device_id": dev.id,
            "device_code": dev.device_code,
            "device_name": dev.device_name,
            "title": doc.doc_name,
            "version": doc.version,
            "due_date": due.isoformat(),
            "days_left": (due - today).days,
            "severity": severity,
            "label": label,
        })

    result["summary"] = {
        "calibration_count": len(result["calibration"]),
        "maintenance_count": len(result["maintenance"]),
        "approvals_count": len(result["approvals"]),
        "borrowed_count": len(result["borrowed"]),
        "spare_alerts_count": len(result["spare_alerts"]),
        "device_changes_count": len(result["device_changes"]),
        "reviews_count": len(result["reviews"]),
        "total": (
            len(result["calibration"]) + len(result["maintenance"])
            + len(result["approvals"]) + len(result["borrowed"])
            + len(result["spare_alerts"]) + len(result["device_changes"])
            + len(result["reviews"])
        ),
    }
    return result
