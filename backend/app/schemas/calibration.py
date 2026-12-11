"""计量校准 schema（P1-2）。"""

from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class CalibrationProfileIn(BaseModel):
    range_min: Optional[str] = None
    range_max: Optional[str] = None
    unit: Optional[str] = None
    tolerance: Optional[str] = None
    uncertainty: Optional[str] = None
    standard_asset_no: Optional[str] = None
    standard_valid_until: Optional[str] = None
    cycle_days: Optional[int] = None
    last_calibrated_at: Optional[date] = None
    remark: Optional[str] = None


class CalibrationProfileOut(BaseModel):
    id: int
    device_id: int
    device_code: Optional[str] = None
    device_name: Optional[str] = None
    range_min: Optional[str] = None
    range_max: Optional[str] = None
    unit: Optional[str] = None
    tolerance: Optional[str] = None
    uncertainty: Optional[str] = None
    standard_asset_no: Optional[str] = None
    standard_valid_until: Optional[str] = None
    cycle_days: Optional[int] = None
    last_calibrated_at: Optional[date] = None
    next_due_date: Optional[date] = None
    result: Optional[str] = None
    certificate_no: Optional[str] = None
    is_active: bool = True
    remark: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class CalibrationRecordIn(BaseModel):
    calibrated_at: date
    calibration_type: Optional[str] = None
    result: str
    certificate_no: Optional[str] = None
    valid_until: Optional[date] = None
    calibrated_by: str
    standard_asset_no: Optional[str] = None
    standard_valid_until: Optional[str] = None
    error_deviation: Optional[str] = None
    remark: Optional[str] = None


class CalibrationRecordOut(BaseModel):
    id: int
    device_id: int
    device_code: Optional[str] = None
    device_name: Optional[str] = None
    calibrated_at: date
    calibration_type: Optional[str] = None
    result: str
    certificate_no: Optional[str] = None
    valid_until: Optional[date] = None
    calibrated_by: str
    standard_asset_no: Optional[str] = None
    standard_valid_until: Optional[str] = None
    error_deviation: Optional[str] = None
    remark: Optional[str] = None
    created_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)
