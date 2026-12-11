"""计量校准服务（P1-2）。

职责：
- 维护设备的校准档案（量程/允差/不确定度/标准器/周期）；
- 记录每次校准结果与证书，并回写档案的下次到期日；
- 为提醒中心提供即将到期 / 已逾期的校准清单。
"""

from datetime import date, timedelta
from typing import List, Optional

from sqlalchemy.orm import Session

from backend.app.models.calibration import CalibrationProfile, CalibrationRecord
from backend.app.models.device import Device
from backend.app.models.user import User
from backend.app.services.audit_service import log_action

VALID_RESULTS = {"合格", "限用", "不合格"}


def _device_or_raise(db: Session, device_id: int) -> Device:
    device = (
        db.query(Device)
        .filter(Device.id == device_id, Device.is_deleted == False)
        .first()
    )
    if not device:
        raise ValueError("设备不存在")
    return device


def _profile_dict(profile: CalibrationProfile, device: Device) -> dict:
    return {
        "id": profile.id,
        "device_id": profile.device_id,
        "device_code": device.device_code,
        "device_name": device.device_name,
        "range_min": profile.range_min,
        "range_max": profile.range_max,
        "unit": profile.unit,
        "tolerance": profile.tolerance,
        "uncertainty": profile.uncertainty,
        "standard_asset_no": profile.standard_asset_no,
        "standard_valid_until": profile.standard_valid_until,
        "cycle_days": profile.cycle_days,
        "last_calibrated_at": profile.last_calibrated_at,
        "next_due_date": profile.next_due_date,
        "result": profile.result,
        "certificate_no": profile.certificate_no,
        "is_active": bool(profile.is_active),
        "remark": profile.remark,
    }


def get_profile(db: Session, device_id: int) -> Optional[CalibrationProfile]:
    return (
        db.query(CalibrationProfile)
        .filter(CalibrationProfile.device_id == device_id)
        .first()
    )


def upsert_profile(
    db: Session,
    device_id: int,
    *,
    data: dict,
    current_user: Optional[User] = None,
) -> dict:
    """创建或更新校准档案。

    ``next_due_date`` 由 ``last_calibrated_at + cycle_days`` 计算，
    不直接接受前端传入，避免两个日期不一致。
    """
    device = _device_or_raise(db, device_id)
    profile = get_profile(db, device_id)
    operator = current_user.username if current_user else "system"

    if profile is None:
        profile = CalibrationProfile(device_id=device_id)
        db.add(profile)

    for field in (
        "range_min", "range_max", "unit", "tolerance", "uncertainty",
        "standard_asset_no", "standard_valid_until", "cycle_days",
        "last_calibrated_at", "remark",
    ):
        if field in data:
            setattr(profile, field, data[field])

    if profile.cycle_days is not None and profile.cycle_days < 0:
        raise ValueError("校准周期不能为负数")

    if profile.last_calibrated_at and profile.cycle_days:
        profile.next_due_date = profile.last_calibrated_at + timedelta(days=profile.cycle_days)
    else:
        profile.next_due_date = None

    profile.updated_by = operator
    db.flush()

    log_action(
        db,
        operator,
        "upsert_calibration_profile",
        "calibration_profile",
        profile.id,
        f"维护设备 {device.device_code} 的校准档案",
    )
    db.commit()
    db.refresh(profile)
    return _profile_dict(profile, device)


def list_profiles(
    db: Session,
    *,
    q: Optional[str] = None,
    due_days: Optional[int] = None,
) -> List[dict]:
    """返回校准档案列表，可按关键词与到期天数筛选。"""
    query = (
        db.query(CalibrationProfile, Device)
        .join(Device, CalibrationProfile.device_id == Device.id)
        .filter(Device.is_deleted == False)
    )
    if q:
        like = f"%{q}%"
        query = query.filter(
            (Device.device_code.ilike(like)) | (Device.device_name.ilike(like))
        )
    if due_days is not None:
        deadline = date.today() + timedelta(days=due_days)
        query = query.filter(
            CalibrationProfile.next_due_date.isnot(None),
            CalibrationProfile.next_due_date <= deadline,
        )
    rows = query.order_by(CalibrationProfile.next_due_date.asc().nullslast()).all()
    return [_profile_dict(profile, device) for profile, device in rows]


def list_devices_without_profile(db: Session) -> List[dict]:
    """返回尚未建立校准档案的设备，便于批量建档。"""
    subquery = db.query(CalibrationProfile.device_id)
    rows = (
        db.query(Device)
        .filter(Device.is_deleted == False, ~Device.id.in_(subquery))
        .order_by(Device.device_code.asc())
        .all()
    )
    return [
        {"id": d.id, "device_code": d.device_code, "device_name": d.device_name,
         "criticality": d.criticality}
        for d in rows
    ]


def create_record(
    db: Session,
    device_id: int,
    *,
    data: dict,
    current_user: Optional[User] = None,
) -> dict:
    """新增一次校准记录，并回写校准档案。"""
    device = _device_or_raise(db, device_id)

    result = (data.get("result") or "").strip()
    if result not in VALID_RESULTS:
        raise ValueError("校准结果只能是：合格、限用、不合格")

    calibrated_at = data.get("calibrated_at")
    if not calibrated_at:
        raise ValueError("校准日期不能为空")
    if calibrated_at > date.today():
        raise ValueError("校准日期不能晚于今天")

    operator = current_user.username if current_user else "system"
    record = CalibrationRecord(
        device_id=device_id,
        calibrated_at=calibrated_at,
        calibration_type=data.get("calibration_type"),
        result=result,
        certificate_no=data.get("certificate_no"),
        valid_until=data.get("valid_until"),
        calibrated_by=data.get("calibrated_by") or operator,
        standard_asset_no=data.get("standard_asset_no"),
        standard_valid_until=data.get("standard_valid_until"),
        error_deviation=data.get("error_deviation"),
        remark=data.get("remark"),
    )
    db.add(record)
    db.flush()

    # 回写档案：保证“下次到期”与最近一次校准一致
    profile = get_profile(db, device_id)
    if profile is None:
        profile = CalibrationProfile(device_id=device_id)
        db.add(profile)

    profile.last_calibrated_at = calibrated_at
    profile.result = result
    profile.certificate_no = data.get("certificate_no")
    if data.get("standard_asset_no"):
        profile.standard_asset_no = data.get("standard_asset_no")
    if data.get("standard_valid_until"):
        profile.standard_valid_until = data.get("standard_valid_until")
    if data.get("valid_until"):
        profile.next_due_date = data.get("valid_until")
    elif profile.cycle_days:
        profile.next_due_date = calibrated_at + timedelta(days=profile.cycle_days)
    profile.updated_by = operator

    log_action(
        db,
        operator,
        "create_calibration_record",
        "calibration_record",
        record.id,
        f"记录设备 {device.device_code} 校准结果：{result}"
        + (f"，证书 {data.get('certificate_no')}" if data.get("certificate_no") else ""),
    )
    db.commit()
    db.refresh(record)

    return {
        "id": record.id,
        "device_id": device_id,
        "device_code": device.device_code,
        "device_name": device.device_name,
        "calibrated_at": record.calibrated_at,
        "calibration_type": record.calibration_type,
        "result": record.result,
        "certificate_no": record.certificate_no,
        "valid_until": record.valid_until,
        "calibrated_by": record.calibrated_by,
        "standard_asset_no": record.standard_asset_no,
        "standard_valid_until": record.standard_valid_until,
        "error_deviation": record.error_deviation,
        "remark": record.remark,
        "created_at": record.created_at,
    }


def list_records(db: Session, *, device_id: Optional[int] = None, limit: int = 200) -> List[dict]:
    query = db.query(CalibrationRecord, Device).join(Device, CalibrationRecord.device_id == Device.id)
    if device_id is not None:
        query = query.filter(CalibrationRecord.device_id == device_id)
    rows = (
        query.order_by(CalibrationRecord.calibrated_at.desc(), CalibrationRecord.id.desc())
        .limit(limit)
        .all()
    )
    return [
        {
            "id": r.id,
            "device_id": r.device_id,
            "device_code": d.device_code,
            "device_name": d.device_name,
            "calibrated_at": r.calibrated_at,
            "calibration_type": r.calibration_type,
            "result": r.result,
            "certificate_no": r.certificate_no,
            "valid_until": r.valid_until,
            "calibrated_by": r.calibrated_by,
            "standard_asset_no": r.standard_asset_no,
            "standard_valid_until": r.standard_valid_until,
            "error_deviation": r.error_deviation,
            "remark": r.remark,
            "created_at": r.created_at,
        }
        for r, d in rows
    ]


def due_profiles(db: Session, *, days: int = 30) -> List[dict]:
    """即将到期或已逾期的校准档案，供提醒中心使用。"""
    return list_profiles(db, due_days=days)
