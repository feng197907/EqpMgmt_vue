"""设备可靠性指标 schema（P1-4）。"""

from datetime import datetime
from typing import Dict, List, Optional

from pydantic import BaseModel


class ReliabilityItemOut(BaseModel):
    device_id: int
    device_code: Optional[str] = None
    device_name: Optional[str] = None
    criticality: Optional[str] = None
    location: Optional[str] = None
    production_line: Optional[str] = None
    failure_count: int = 0
    downtime_events: int = 0
    downtime_hours: Optional[float] = None
    longest_downtime_hours: Optional[float] = None
    mttr_hours: Optional[float] = None
    mtbf_hours: Optional[float] = None
    availability: Optional[float] = None
    top_fault_category: Optional[str] = None
    fault_categories: Dict[str, int] = {}
    has_downtime_data: bool = False


class ReliabilitySummaryOut(BaseModel):
    window_days: int
    generated_at: datetime
    total_devices: int
    devices_with_failure: int
    failure_count: int
    downtime_hours: float
    mttr_hours: Optional[float] = None
    mtbf_hours: Optional[float] = None
    availability: Optional[float] = None


class ReliabilityOverviewOut(BaseModel):
    summary: ReliabilitySummaryOut
    devices: List[ReliabilityItemOut]


class DeviceReliabilityOut(ReliabilityItemOut):
    window_days: int
    generated_at: datetime
