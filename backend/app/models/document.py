from sqlalchemy import Column, Integer, String, DateTime, Text, Boolean, Date
from backend.app.db.session import Base


class Document(Base):
    __tablename__ = "documents"
    id = Column(Integer, primary_key=True, index=True)
    device_id = Column(Integer, nullable=False)
    doc_type = Column(String(50), nullable=False)
    doc_name = Column(String(255), nullable=False)
    version = Column(String(50), nullable=False)
    file_path = Column(String(500), nullable=False)
    uploaded_by = Column(String(255), nullable=False)
    upload_time = Column(DateTime, nullable=True)
    remarks = Column(String(1000), nullable=True)
    status = Column(String(50), nullable=False, default="draft")
    download_count = Column(Integer, default=0)
    is_deleted = Column(Boolean, default=False)
    calibration_due_date = Column(Date, nullable=True)
    current_version_id = Column(Integer, nullable=True)
    change_reason = Column(String(1000), nullable=True)


class DocumentVersion(Base):
    """Immutable version snapshot of a document (GMP version history)."""

    __tablename__ = "document_versions"

    from sqlalchemy import Index

    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, nullable=False, index=True)
    version = Column(String(50), nullable=False)
    file_path = Column(String(500), nullable=False)
    doc_name = Column(String(255), nullable=False)
    remarks = Column(String(1000), nullable=True)
    uploaded_by = Column(String(255), nullable=False)
    upload_time = Column(DateTime, nullable=True)
    change_reason = Column(String(1000), nullable=True)
    is_current = Column(Boolean, default=True)

    __table_args__ = (Index("ix_document_versions_doc", "document_id"),)
