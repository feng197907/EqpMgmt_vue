"""设备可靠性指标接口（P1-4）：MTBF / MTTR / 可用率。"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from backend.app.api.deps import get_current_user, get_db
from backend.app.models.user import User
from backend.app.schemas.reliability import (
    DeviceReliabilityOut,
    ReliabilityOverviewOut,
)
from backend.app.services import reliability_service

router = APIRouter()


@router.get("/reliability", response_model=ReliabilityOverviewOut)
def reliability_overview(
    days: int = Query(reliability_service.DEFAULT_WINDOW, ge=1, le=365),
    only_with_failures: bool = False,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """全部设备的 MTBF / MTTR / 可用率概览。"""
    return reliability_service.get_overview(
        db, days=days, only_with_failures=only_with_failures
    )


@router.get("/reliability/{device_id}", response_model=DeviceReliabilityOut)
def device_reliability(
    device_id: int,
    days: int = Query(reliability_service.DEFAULT_WINDOW, ge=1, le=365),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """单台设备可靠性指标。"""
    try:
        return reliability_service.get_device_reliability(db, device_id, days=days)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
