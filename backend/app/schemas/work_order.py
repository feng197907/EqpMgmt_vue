"""维护工单 schema（P1-3）。"""

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict


class ChecklistItemIn(BaseModel):
    requirement: str
    is_critical: bool = False


class ChecklistTemplateIn(BaseModel):
    name: str
    maintenance_type: str = "preventive"
    items: List[ChecklistItemIn] = []
    is_active: bool = True


class ChecklistTemplateOut(BaseModel):
    id: int
    name: str
    maintenance_type: str
    is_active: bool
    item_count: int = 0

    model_config = ConfigDict(from_attributes=True)


class WorkOrderIn(BaseModel):
    device_id: int
    title: Optional[str] = None
    template_id: Optional[int] = None
    plan_id: Optional[int] = None
    assignee: Optional[str] = None
    priority: str = "normal"
    due_date: Optional[str] = None
    remark: Optional[str] = None


class WorkOrderItemOut(BaseModel):
    id: int
    seq: int
    requirement: str
    is_critical: bool
    result: Optional[str] = None
    remark: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class WorkOrderOut(BaseModel):
    id: int
    device_id: int
    device_code: Optional[str] = None
    device_name: Optional[str] = None
    plan_id: Optional[int] = None
    plan_label: Optional[str] = None
    title: str
    status: str
    priority: str
    assignee: Optional[str] = None
    due_date: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    accepted_by: Optional[str] = None
    accepted_at: Optional[datetime] = None
    result: Optional[str] = None
    remark: Optional[str] = None
    created_by: Optional[str] = None
    created_at: Optional[datetime] = None
    item_count: int = 0
    done_count: int = 0
    is_overdue: bool = False
    items: List[WorkOrderItemOut] = []

    model_config = ConfigDict(from_attributes=True)


class WorkOrderExecuteItem(BaseModel):
    id: int
    result: str          # pass / fail / na
    remark: Optional[str] = None


class WorkOrderExecuteIn(BaseModel):
    items: List[WorkOrderExecuteItem]
    remark: Optional[str] = None
