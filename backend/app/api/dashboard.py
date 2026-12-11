"""Dashboard routes — aggregated statistics for the main dashboard.

Accessible to any authenticated user.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.app.api.deps import get_db, get_current_user
from backend.app.models.user import User
from backend.app.schemas.dashboard import DashboardStats
from backend.app.services import dashboard_service

router = APIRouter()


@router.get("/stats", response_model=DashboardStats)
def get_dashboard_stats(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Return aggregated dashboard statistics."""
    return dashboard_service.get_dashboard_stats(db)


@router.get("/reminders")
def get_reminders(
    days: int = 30,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Return the aggregated reminder centre (calibration / maintenance / todos)."""
    return dashboard_service.get_reminders(db, days=days)


@router.get("/due-maintenance")
def due_maintenance(
    days: int = 7,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Return maintenance plans due within ``days`` — used by the top bell."""
    reminders = dashboard_service.get_reminders(db, days=days)
    return {
        "count": len(reminders["maintenance"]) + len(reminders["calibration"]),
        "items": reminders["calibration"] + reminders["maintenance"],
        "summary": reminders["summary"],
    }


@router.get("/kpi")
def dashboard_kpi(
    days: int = 365,
    months: int = 6,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """KPI 指标（P2-4）：校准合格率、维护按时完成率、超期数、备件成本趋势。"""
    from backend.app.services import kpi_service

    return kpi_service.get_kpi(db, days=days, months=months)


@router.get("/overdue-items")
def dashboard_overdue_items(
    limit: int = 200,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """超期事项明细（与 KPI 的 overdue 同口径），供仪表盘展开查看。"""
    from backend.app.services import kpi_service

    return kpi_service.overdue_items(db, limit=limit)
