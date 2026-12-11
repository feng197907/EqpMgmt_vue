"""计量校准接口（P1-2）。"""

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from backend.app.api.deps import get_current_user, get_db
from backend.app.models.user import User
from backend.app.schemas.calibration import (
    CalibrationProfileIn,
    CalibrationProfileOut,
    CalibrationRecordIn,
    CalibrationRecordOut,
)
from backend.app.services import calibration_service

router = APIRouter()


# 注意：/devices/without-profile 必须放在 /devices/{device_id} 之前。

@router.get("/profiles", response_model=List[CalibrationProfileOut])
def list_profiles(
    q: Optional[str] = None,
    due_days: Optional[int] = Query(None, ge=0, le=3650),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """校准档案列表，可按关键词与到期天数筛选。"""
    return calibration_service.list_profiles(db, q=q, due_days=due_days)


@router.get("/devices/without-profile")
def list_without_profile(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """尚未建立校准档案的设备。"""
    return calibration_service.list_devices_without_profile(db)


@router.get("/records", response_model=List[CalibrationRecordOut])
def list_records(
    device_id: Optional[int] = None,
    limit: int = Query(200, ge=1, le=1000),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """全局校准记录（按设备筛选可选）。"""
    return calibration_service.list_records(db, device_id=device_id, limit=limit)


@router.get("/devices/{device_id}/profile", response_model=Optional[CalibrationProfileOut])
def get_profile(
    device_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """返回设备校准档案；未建档返回 null。"""
    profile = calibration_service.get_profile(db, device_id)
    if profile is None:
        return None
    from backend.app.services.calibration_service import _profile_dict
    from backend.app.services.calibration_service import _device_or_raise

    return _profile_dict(profile, _device_or_raise(db, device_id))


@router.put("/devices/{device_id}/profile", response_model=CalibrationProfileOut)
def upsert_profile(
    device_id: int,
    payload: CalibrationProfileIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """创建或更新设备校准档案。"""
    try:
        return calibration_service.upsert_profile(
            db,
            device_id,
            data=payload.model_dump(exclude_unset=True),
            current_user=current_user,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/devices/{device_id}/records", response_model=List[CalibrationRecordOut])
def list_device_records(
    device_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """某台设备的校准记录。"""
    return calibration_service.list_records(db, device_id=device_id)


@router.post("/devices/{device_id}/records", response_model=CalibrationRecordOut)
def create_record(
    device_id: int,
    payload: CalibrationRecordIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """新增校准记录，并自动回写档案的下次到期日。"""
    try:
        return calibration_service.create_record(
            db,
            device_id,
            data=payload.model_dump(exclude_unset=True),
            current_user=current_user,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
