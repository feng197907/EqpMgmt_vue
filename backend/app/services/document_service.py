"""Document service — document upload/query, submit for approval, and audit.

All database mutations go through this module so that audit logging is
enforced consistently.
"""

import os
from datetime import datetime
from typing import Optional, List

from sqlalchemy.orm import Session

from backend.app.models.document import Document, DocumentVersion
from backend.app.models.approval import ApprovalRequest, ApprovalStep
from backend.app.models.user import User
from backend.app.services.audit_service import log_action


# ── Helpers ────────────────────────────────────────────────────────────────

_APPROVAL_STEPS = [{"role": "admin"}]


def _get_system_setting(db: Session, key: str, default: Optional[str] = None) -> Optional[str]:
    """Read a system setting value from the database."""
    from backend.app.models.audit import SystemSetting
    setting = db.query(SystemSetting).filter(SystemSetting.setting_key == key).first()
    return setting.setting_value if setting else default


# ── CRUD ───────────────────────────────────────────────────────────────────


def list_documents(
    db: Session,
    *,
    q: Optional[str] = None,
    device_id: Optional[int] = None,
    uploader: Optional[str] = None,
    doc_type: Optional[str] = None,
) -> List[Document]:
    """Return non-deleted documents, optionally filtered."""
    qset = db.query(Document).filter(Document.is_deleted == False)
    if q:
        qset = qset.filter(Document.doc_name.ilike(f"%{q}%"))
    if device_id:
        qset = qset.filter(Document.device_id == device_id)
    if doc_type:
        qset = qset.filter(Document.doc_type == doc_type)
    if uploader:
        qset = qset.filter(Document.uploaded_by.ilike(f"%{uploader}%"))
    return qset.order_by(Document.upload_time.desc()).all()


# 批量下载时 zip 内的分类目录名（与前端 docCategories.js 保持一致）
DOC_TYPE_DIRS = {
    "manual": "手册", "calibration": "校准记录", "certificate": "证书",
    "drawing": "图纸", "urs": "URS", "sop": "SOP规程",
    "iq": "IQ验证", "oq": "OQ验证", "pq": "PQ验证",
    "history": "设备履历表", "maintenance": "维护记录", "repair": "维修记录",
    "book": "手册", "other": "其他",
}


def build_documents_zip(
    db: Session,
    *,
    q: Optional[str] = None,
    device_id: Optional[int] = None,
    doc_type: Optional[str] = None,
    current_user: Optional[User] = None,
):
    """按当前筛选条件把文档打包成 ZIP。

    Returns (bytes, filename, included, skipped). Draft 文档沿用单份下载的
    权限规则（仅上传者本人或管理员可下载），无权限的会被跳过而不是报错，
    避免一个文档导致整批下载失败。
    """
    import io
    import zipfile

    from backend.app.models.device import Device

    rows = list_documents(db, q=q, device_id=device_id, doc_type=doc_type)

    def can_download(doc: Document) -> bool:
        if doc.status != "draft":
            return True
        is_owner = current_user and doc.uploaded_by == current_user.username
        is_admin = current_user and getattr(current_user, "role", None) in {"admin", "superadmin"}
        return bool(is_owner or is_admin)

    repo_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    buf = io.BytesIO()
    included = 0
    skipped = 0
    used_names = set()

    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for doc in rows:
            if not can_download(doc):
                skipped += 1
                continue
            path = doc.file_path
            if not os.path.isabs(path):
                path = os.path.join(repo_root, path)
            if not os.path.exists(path):
                skipped += 1
                continue
            folder = DOC_TYPE_DIRS.get(doc.doc_type, doc.doc_type or "其他")
            name = doc.doc_name or os.path.basename(path)
            arc = f"{folder}/{name}"
            if arc in used_names:
                stem, ext = os.path.splitext(name)
                arc = f"{folder}/{stem}_v{doc.version}_{doc.id}{ext}"
            used_names.add(arc)
            zf.write(path, arc)
            included += 1
    buf.seek(0)

    # 压缩包以设备命名；未指定设备时用"全部文档"
    base = "全部文档"
    if device_id:
        dev = db.query(Device).filter(Device.id == device_id).first()
        if dev:
            base = (dev.device_name or dev.device_code or f"device_{device_id}")
    safe = base.replace("/", "_").replace("\\", "_").replace("..", ".").strip() or "文档"
    filename = f"{safe}_文档集_{datetime.now().strftime('%Y%m%d')}.zip"

    operator = current_user.username if current_user else "system"
    log_action(db, operator, "download_documents_zip", "document", device_id or 0,
               f"批量下载 {included} 份文档（跳过 {skipped}）：{filename}")
    db.commit()
    return buf.getvalue(), filename, included, skipped


def get_document(db: Session, doc_id: int) -> Document:
    """Return a single document by ID."""
    doc = db.query(Document).filter(Document.id == doc_id, Document.is_deleted == False).first()
    if not doc:
        raise ValueError("Document not found")
    return doc


def upload_document(
    db: Session,
    *,
    device_id: int,
    doc_type: str,
    version: str,
    file_content: bytes,
    file_name: str,
    remarks: Optional[str] = None,
    calibration_due_date=None,
    current_user: Optional[User] = None,
    change_reason: Optional[str] = None,
) -> Document:
    """Upload a new document.  The caller is responsible for reading the
    uploaded file and passing its content as ``file_content``.

    When a non-deleted document with the same ``(device_id, doc_type)``
    exists, its previous file is archived into ``document_versions`` so the
    full version history remains traceable (GMP requirement).
    """
    repo_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    uploads_dir = os.path.join(repo_root, "uploads", f"device_{device_id}")
    os.makedirs(uploads_dir, exist_ok=True)

    safe_name = file_name.replace("..", ".").replace("/", "_").replace("\\", "_")
    stored_name = f"{doc_type}_{version}_{safe_name}"
    file_path = os.path.join(uploads_dir, stored_name)
    with open(file_path, "wb") as fh:
        fh.write(file_content)

    relative_path = os.path.relpath(file_path, repo_root)
    operator = current_user.username if current_user else "system"

    # Archive the previous version before creating the new one (version history)
    previous = (
        db.query(Document)
        .filter(
            Document.device_id == device_id,
            Document.doc_type == doc_type,
            Document.is_deleted == False,
        )
        .order_by(Document.upload_time.desc())
        .first()
    )
    if previous:
        snapshot = DocumentVersion(
            document_id=previous.id,
            version=previous.version,
            file_path=previous.file_path,
            doc_name=previous.doc_name,
            remarks=previous.remarks,
            uploaded_by=previous.uploaded_by,
            upload_time=previous.upload_time,
            is_current=False,
        )
        db.add(snapshot)
        db.flush()
        previous.current_version_id = snapshot.id
        log_action(
            db, operator, "archive_doc_version", "document", previous.id,
            f"归档旧版本 {previous.doc_name} v{previous.version}",
        )

    doc = Document(
        device_id=device_id,
        doc_type=doc_type,
        doc_name=safe_name,
        version=version,
        file_path=relative_path,
        uploaded_by=operator,
        upload_time=datetime.utcnow(),
        remarks=remarks,
        status="draft",
        calibration_due_date=calibration_due_date,
        change_reason=change_reason,
    )
    db.add(doc)
    db.flush()

    # Record the newly uploaded version as the current snapshot
    current_snapshot = DocumentVersion(
        document_id=doc.id,
        version=version,
        file_path=relative_path,
        doc_name=safe_name,
        remarks=remarks,
        uploaded_by=operator,
        upload_time=doc.upload_time,
        change_reason=change_reason,
        is_current=True,
    )
    db.add(current_snapshot)
    db.flush()
    doc.current_version_id = current_snapshot.id

    log_action(db, operator, "upload_document", "document", doc.id,
               f"上传 {doc.doc_name} v{doc.version}")

    db.commit()
    db.refresh(doc)
    return doc


def download_document(db: Session, doc_id: int, *, current_user: Optional[User] = None) -> Document:
    """Increment download count and return the document for download."""
    doc = get_document(db, doc_id)
    # draft 文档仅上传者本人或管理员可下载；active/archived 所有人可下载
    if doc.status not in {"active", "archived", "draft"}:
        raise PermissionError("Document status does not allow download")
    if doc.status == "draft":
        is_owner = current_user and (doc.uploaded_by == current_user.username)
        is_admin = current_user and getattr(current_user, "role", None) in {"admin", "superadmin"}
        if not (is_owner or is_admin):
            raise PermissionError("Draft document can only be downloaded by the uploader or admin")

    doc.download_count = (doc.download_count or 0) + 1
    operator = current_user.username if current_user else "system"
    log_action(db, operator, "download_document", "document", doc.id,
               f"下载 {doc.doc_name} v{doc.version}")
    db.commit()
    return doc


def submit_document(db: Session, doc_id: int, *, current_user: User) -> dict:
    """Submit a draft document for approval.

    Returns a dict ``{"status": ..., "request_id": ...}``.
    """
    doc = get_document(db, doc_id)
    if doc.status != "draft":
        raise ValueError("Document status does not allow submit")

    approval_enabled = _get_system_setting(db, "approval_enabled", "true")
    if approval_enabled != "true":
        doc.status = "active"
        log_action(db, current_user.username, "submit_document", "document", doc.id,
                   "提交（审批禁用，直接生效）")
        db.commit()
        return {"status": "active"}

    # Create approval request and steps
    request = ApprovalRequest(
        doc_id=doc.id,
        status="pending",
        created_by=current_user.username,
        current_step=1,
    )
    db.add(request)
    db.flush()

    for idx, step_config in enumerate(_APPROVAL_STEPS, start=1):
        step = ApprovalStep(
            request_id=request.id,
            step_order=idx,
            approver_role=step_config.get("role"),
            status="pending",
        )
        db.add(step)

    doc.status = "pending"
    log_action(db, current_user.username, "submit_document", "document", doc.id, "提交审批")
    db.commit()
    return {"status": "pending", "request_id": request.id}


def delete_document(db: Session, doc_id: int, *, current_user: Optional[User] = None) -> None:
    """Soft-delete a document."""
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise ValueError("Document not found")
    doc.is_deleted = True

    operator = current_user.username if current_user else "system"
    log_action(db, operator, "delete_document", "document", doc.id,
               f"删除 {doc.doc_name} v{doc.version}")
    db.commit()


# ── Version history ───────────────────────────────────────────────────────


def list_versions(db: Session, doc_id: int) -> List[DocumentVersion]:
    """Return all archived versions of a document lineage, newest first.

    Looks up the document itself plus any documents that superseded it by
    walking the ``current_version_id`` chain.  The simple case (most common)
    returns snapshots attached to the given document id.
    """
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise ValueError("Document not found")
    # Collect all snapshots for this document and its archived predecessors
    doc_ids = {doc_id}
    versions = db.query(DocumentVersion).filter(
        DocumentVersion.document_id.in_(doc_ids)
    ).all()
    return sorted(versions, key=lambda v: v.upload_time or datetime.min, reverse=True)


def get_version(db: Session, version_id: int) -> DocumentVersion:
    """Return a single version snapshot by id."""
    version = db.query(DocumentVersion).filter(DocumentVersion.id == version_id).first()
    if not version:
        raise ValueError("Version not found")
    return version


def download_version(db: Session, version_id: int) -> DocumentVersion:
    """Return a version snapshot for download (audit-logged by the API layer)."""
    return get_version(db, version_id)
