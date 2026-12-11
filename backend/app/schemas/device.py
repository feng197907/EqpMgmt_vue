from pydantic import BaseModel, ConfigDict
from typing import Optional


class DeviceBase(BaseModel):
    device_code: str
    device_name: Optional[str] = None
    model: Optional[str] = None
    location: Optional[str] = None

    # ── 设备档案（P1-1） ────────────────────────────────────────
    serial_no: Optional[str] = None
    manufacturer: Optional[str] = None
    supplier: Optional[str] = None
    asset_no: Optional[str] = None
    department: Optional[str] = None
    production_line: Optional[str] = None
    criticality: Optional[str] = None
    commission_date: Optional[str] = None
    warranty_until: Optional[str] = None
    owner: Optional[str] = None
    validation_status: Optional[str] = None


class DeviceCreate(DeviceBase):
    pass


class DeviceUpdate(BaseModel):
    device_code: Optional[str] = None
    device_name: Optional[str] = None
    model: Optional[str] = None
    location: Optional[str] = None
    status: Optional[str] = None

    serial_no: Optional[str] = None
    manufacturer: Optional[str] = None
    supplier: Optional[str] = None
    asset_no: Optional[str] = None
    department: Optional[str] = None
    production_line: Optional[str] = None
    criticality: Optional[str] = None
    commission_date: Optional[str] = None
    warranty_until: Optional[str] = None
    owner: Optional[str] = None
    validation_status: Optional[str] = None


class DeviceOut(DeviceBase):
    id: int
    status: Optional[str] = None
    is_deleted: Optional[bool] = False

    model_config = ConfigDict(from_attributes=True)
