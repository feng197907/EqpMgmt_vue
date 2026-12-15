from pydantic import BaseModel, ConfigDict
from typing import Optional
from datetime import datetime, date


class DocumentBase(BaseModel):
    device_id: int
    doc_type: str
    doc_name: str
    version: str
    remarks: Optional[str] = None
    calibration_due_date: Optional[date] = None
    # 定期复审（P1-8）：为空表示不纳入复审
    review_cycle_days: Optional[int] = None
    next_review_date: Optional[date] = None


class DocumentCreate(DocumentBase):
    pass


class DocumentOut(DocumentBase):
    id: int
    file_path: str
    uploaded_by: str
    upload_time: Optional[datetime] = None
    status: str
    download_count: int
    is_deleted: bool
    review_cycle_days: Optional[int] = None
    next_review_date: Optional[date] = None
    last_review_at: Optional[datetime] = None
    last_review_by: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class DocumentReviewRequest(BaseModel):
    """记录一次文档复审；``cycle_days`` 为空表示沿用现有周期。"""
    cycle_days: Optional[int] = None
    remark: Optional[str] = None


class DocumentCompleteCalibration(BaseModel):
    """登记一次完成校准：按本次校准日期 + 周期自动算出下次到期日。"""
    calibrated_date: date
    cycle_days: int
    remark: Optional[str] = None


class DocumentVersionOut(BaseModel):
    """An immutable version snapshot of a document."""
    id: int
    document_id: int
    version: str
    doc_name: str
    file_path: str
    remarks: Optional[str] = None
    uploaded_by: str
    upload_time: Optional[datetime] = None
    change_reason: Optional[str] = None
    is_current: bool = True

    model_config = ConfigDict(from_attributes=True)
