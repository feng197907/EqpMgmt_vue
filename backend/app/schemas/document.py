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

    model_config = ConfigDict(from_attributes=True)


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
