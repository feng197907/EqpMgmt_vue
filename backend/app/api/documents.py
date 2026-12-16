"""Document management routes — upload, query, download, submit for approval.

All business logic is delegated to :mod:`backend.app.services.document_service`.
Legacy Flask imports have been removed.
"""

import os
import csv
import mimetypes
from io import StringIO
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File, Form
from fastapi.responses import FileResponse, StreamingResponse, Response
from starlette.background import BackgroundTask
from sqlalchemy.orm import Session

from backend.app.api.deps import get_db, require_admin, get_current_user, require_permission
from backend.app.models.user import User
from backend.app.schemas.document import (
    DocumentCompleteCalibration,
    DocumentCreate,
    DocumentOut,
    DocumentReviewRequest,
    DocumentVersionOut,
)
from backend.app.services import document_service
from backend.app.utils.field_labels import (
    DOCUMENT_STATUS_LABELS,
    DOC_TYPE_LABELS,
    label,
)

router = APIRouter()


@router.get("/")
def list_documents(
    q: Optional[str] = None,
    device_id: Optional[int] = None,
    uploader: Optional[str] = None,
    doc_type: Optional[str] = None,
    page: Optional[int] = Query(None, ge=1),
    page_size: int = Query(20, ge=1, le=200),
    db: Session = Depends(get_db),
):
    """Return non-deleted documents with optional filters.

    不传 ``page`` 返回数组（设备详情、批量下载等内部调用）；
    传 ``page`` 返回 ``{items, total, page, page_size}`` 供列表页分页（P2-1）。
    """
    if page is None:
        return document_service.list_documents(
            db, q=q, device_id=device_id, uploader=uploader, doc_type=doc_type
        )
    items, total = document_service.list_documents_page(
        db, q=q, device_id=device_id, uploader=uploader, doc_type=doc_type,
        page=page, page_size=page_size,
    )
    return {
        "items": [DocumentOut.model_validate(item) for item in items],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


# 用 Starlette 的 int 转换器：/export 等静态路径不会被当成 doc_id 解析。
# 否则声明在后的 GET /api/v1/documents/export 会被本路由吞掉并返回 422。
@router.get("/{doc_id:int}", response_model=DocumentOut)
def get_document(doc_id: int, db: Session = Depends(get_db)):
    """Return a single document by ID."""
    try:
        return document_service.get_document(db, doc_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.post("/upload", response_model=DocumentOut)
def upload_document(
    device_id: int = Form(...),
    doc_type: str = Form(...),
    version: str = Form(...),
    remarks: Optional[str] = Form(None),
    calibration_due_date: Optional[str] = Form(None),
    review_cycle_days: Optional[int] = Form(None),
    change_reason: Optional[str] = Form(None),
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Upload a new document file (previous version is auto-archived)."""
    file_content = file.file.read()
    try:
        return document_service.upload_document(
            db,
            device_id=device_id,
            doc_type=doc_type,
            version=version,
            file_content=file_content,
            file_name=file.filename,
            remarks=remarks,
            calibration_due_date=calibration_due_date,
            review_cycle_days=review_cycle_days,
            current_user=current_user,
            change_reason=change_reason,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/{doc_id}/review", response_model=DocumentOut)
def review_document(
    doc_id: int,
    payload: DocumentReviewRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """记录一次文档复审，并滚动下次复审日期（P1-8）。"""
    try:
        return document_service.review_document(
            db,
            doc_id,
            cycle_days=payload.cycle_days,
            remark=payload.remark,
            current_user=current_user,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.patch("/{doc_id:int}/complete-calibration", response_model=DocumentOut)
def complete_calibration(
    doc_id: int,
    payload: DocumentCompleteCalibration,
    db: Session = Depends(get_db),
    current_user: User = require_permission("doc_upload"),
):
    """登记完成校准（需上传文档权限）：按校准日期 + 周期滚动下次到期日。"""
    try:
        return document_service.complete_calibration(
            db,
            doc_id,
            calibrated_date=payload.calibrated_date,
            cycle_days=payload.cycle_days,
            remark=payload.remark,
            current_user=current_user,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/download-zip")
def download_documents_zip(
    q: Optional[str] = None,
    device_id: Optional[int] = None,
    doc_type: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """按当前筛选条件批量打包文档为 ZIP，以设备命名下载。"""
    data, filename, included, skipped = document_service.build_documents_zip(
        db, q=q, device_id=device_id, doc_type=doc_type, current_user=current_user
    )
    if included == 0:
        raise HTTPException(status_code=404, detail="筛选结果中没有可下载的文档")
    # 中文文件名需要通过 RFC 5987 编码，浏览器才能正确显示
    from urllib.parse import quote
    safe_ascii = "documents.zip"
    disposition = (
        f"attachment; filename={safe_ascii}; "
        f"filename*=UTF-8''{quote(filename)}"
    )
    return Response(
        content=data,
        media_type="application/zip",
        headers={"Content-Disposition": disposition},
    )


@router.get("/{doc_id}/download")
def download_document(doc_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Download a document file."""
    try:
        doc = document_service.download_document(db, doc_id, current_user=current_user)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))

    # Resolve the file path
    # __file__ = backend/app/api/documents.py → 上4层才是项目根（与 document_service.py 上传时保持一致）
    repo_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    path = doc.file_path
    if not os.path.isabs(path):
        path = os.path.join(repo_root, path)
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="文件不存在或已被删除")
    # 历史数据的 doc_name 可能不带扩展名，这里按磁盘文件/文件头补齐，
    # 否则浏览器会存成无后缀文件，本地打不开。
    download_name = document_service.resolve_download_filename(doc.doc_name, path)
    media_type = mimetypes.guess_type(download_name)[0] or "application/octet-stream"
    return FileResponse(path, filename=download_name, media_type=media_type)


@router.get("/{doc_id}/preview")
def preview_document(
    doc_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)
):
    """在线预览文档（P2-2）：PDF / 图片 / 纯文本内联返回。

    不累加下载次数；不支持的格式返回 400，由前端提示下载查看。
    """
    try:
        doc, path, media_type, is_temp = document_service.prepare_preview(
            db, doc_id, current_user=current_user
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    except NotImplementedError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    from urllib.parse import quote

    filename = document_service.resolve_download_filename(doc.doc_name, path)
    disposition = f"inline; filename=preview; filename*=UTF-8''{quote(filename)}"
    from backend.app.services.audit_service import log_action
    log_action(db, current_user.username, "preview_document", "document", doc.id, "在线预览文档")
    db.commit()
    # 转换生成的临时文件（docx 文本 / .doc 转 PDF）在响应发送后清理，
    # 用 background 而不是直接删除，避免 FileResponse 尚未读完文件。
    background = BackgroundTask(os.remove, path) if is_temp else None
    return FileResponse(
        path,
        media_type=media_type,
        headers={"Content-Disposition": disposition},
        background=background,
    )


@router.post("/{doc_id}/submit")
def submit_document(
    doc_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Submit a draft document for approval."""
    try:
        result = document_service.submit_document(db, doc_id, current_user=current_user)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return result


@router.delete("/{doc_id}", dependencies=[Depends(require_admin)])
def delete_document(doc_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Soft-delete a document."""
    try:
        document_service.delete_document(db, doc_id, current_user=current_user)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    return {"status": "deleted"}


@router.get("/export")
def export_documents(
    q: Optional[str] = None,
    device_id: Optional[int] = None,
    doc_type: Optional[str] = None,
    uploader: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """导出文档清单为 XLSX（P2-6：统一格式，带表头样式、冻结首行与筛选）。"""
    from backend.app.services.audit_service import log_action
    from backend.app.utils.excel_export import export_to_excel_bytes

    rows = document_service.list_documents(
        db, q=q, device_id=device_id, doc_type=doc_type, uploader=uploader,
    )
    headers = ["文档ID", "设备ID", "文档名称", "类型", "版本", "状态",
               "上传者", "上传时间", "下载次数", "复审周期(天)", "下次复审", "备注"]
    widths = [10, 10, 32, 12, 10, 12, 14, 20, 12, 14, 14, 30]
    data = [
        [d.id, d.device_id, d.doc_name, label(d.doc_type, DOC_TYPE_LABELS),
         d.version, label(d.status, DOCUMENT_STATUS_LABELS), d.uploaded_by,
         d.upload_time.strftime("%Y-%m-%d %H:%M") if d.upload_time else "",
         d.download_count or 0, d.review_cycle_days,
         d.next_review_date.isoformat() if d.next_review_date else "", d.remarks]
        for d in rows
    ]
    content, filename = export_to_excel_bytes(
        "documents", "文档清单", headers, data, widths,
    )
    log_action(db, current_user.username, "export_documents", "document", None,
               f"导出文档清单，共 {len(rows)} 条")
    db.commit()
    return Response(
        content=content,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/{doc_id}/versions", response_model=List[DocumentVersionOut])
def list_document_versions(
    doc_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Return the immutable version history of a document."""
    try:
        return document_service.list_versions(db, doc_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.get("/versions/{version_id}/download")
def download_document_version(
    version_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Download a historical version snapshot."""
    try:
        version = document_service.download_version(db, version_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    repo_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    path = version.file_path
    if not os.path.isabs(path):
        path = os.path.join(repo_root, path)
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="版本文件不存在或已被删除")

    from backend.app.services.audit_service import log_action
    log_action(db, current_user.username, "download_doc_version", "document",
               version.document_id, f"下载历史版本 v{version.version}")
    db.commit()
    download_name = document_service.resolve_download_filename(version.doc_name, path)
    media_type = mimetypes.guess_type(download_name)[0] or "application/octet-stream"
    return FileResponse(path, filename=download_name, media_type=media_type)
