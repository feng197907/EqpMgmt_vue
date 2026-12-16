"""Document service — document upload/query, submit for approval, and audit.

All database mutations go through this module so that audit logging is
enforced consistently.
"""

import io
import os
import re
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from datetime import date, datetime, timedelta
from typing import Optional, List

from sqlalchemy.orm import Session

from backend.app.models.document import Document, DocumentVersion
from backend.app.models.approval import ApprovalRequest, ApprovalStep
from backend.app.models.user import User
from backend.app.services.audit_service import log_action
from backend.app.utils.field_labels import DOC_TYPE_LABELS, label


# ── Helpers ────────────────────────────────────────────────────────────────

_APPROVAL_STEPS = [{"role": "admin"}]

# 合法扩展名：字母开头、总长 1~5（".pdf" / ".docx" / ".xlsx"）。
# 用它过滤 "报告 1.0" 这类把版本号误判成扩展名的情况。
_EXT_RE = re.compile(r"\.[A-Za-z][A-Za-z0-9]{0,4}$")


def _repo_root() -> str:
    """项目根目录（backend/app/services/xxx.py 往上 4 层）。"""
    return os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))


def _has_extension(name: str) -> bool:
    return bool(_EXT_RE.search(name or ""))


def _ext_from_path(path: str) -> str:
    ext = os.path.splitext(path or "")[1]
    return ext if ext and _EXT_RE.fullmatch(ext) else ""


def _sniff_extension_bytes(data: bytes) -> str:
    """按文件头字节判断真实类型。"""
    head = data[:512]
    if head.startswith(b"%PDF"):
        return ".pdf"
    if head.startswith(b"PK\x03\x04"):
        # OOXML 本质是 zip，再看内部目录区分 docx/xlsx/pptx
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as zf:
                members = zf.namelist()
            if any(m.startswith("word/") for m in members):
                return ".docx"
            if any(m.startswith("xl/") for m in members):
                return ".xlsx"
            if any(m.startswith("ppt/") for m in members):
                return ".pptx"
        except Exception:
            pass
        return ".zip"
    if head.startswith(b"\xd0\xcf\x11\xe0"):
        return ".doc"     # 旧版 Office（OLE）
    if head.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if head.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if head.startswith((b"GIF87a", b"GIF89a")):
        return ".gif"
    if head.startswith(b"BM"):
        return ".bmp"
    if head.startswith(b"Rar!\x1a\x07"):
        return ".rar"
    if head.startswith(b"7z\xbc\xaf\x27\x1c"):
        return ".7z"
    if head.startswith(b"\xef\xbb\xbf"):
        return ".txt"     # 带 BOM 的文本
    return ""


def _sniff_extension(path: str) -> str:
    """按磁盘文件内容判断真实类型，用于历史数据文件名缺后缀的场景。"""
    try:
        with open(path, "rb") as fh:
            data = fh.read()
    except OSError:
        return ""
    return _sniff_extension_bytes(data)


def resolve_download_filename(name: Optional[str], file_path: Optional[str] = None) -> str:
    """返回带扩展名的下载文件名，避免浏览器存成无后缀打不开的文件。

    历史数据里的 ``doc_name`` 可能不含扩展名（如「HPLC 年度校准报告」），
    依次尝试：原文件名 → 磁盘路径上的扩展名 → 文件头嗅探。
    """
    base = (name or os.path.basename(file_path or "")).strip() or "document"
    base = base.replace("/", "_").replace("\\", "_")
    if _has_extension(base):
        return base

    abs_path = file_path or ""
    if abs_path and not os.path.isabs(abs_path):
        abs_path = os.path.join(_repo_root(), abs_path)
    ext = _ext_from_path(file_path or "") or _sniff_extension(abs_path)
    return f"{base}{ext}" if ext else base


def _get_system_setting(db: Session, key: str, default: Optional[str] = None) -> Optional[str]:
    """Read a system setting value from the database."""
    from backend.app.models.audit import SystemSetting
    setting = db.query(SystemSetting).filter(SystemSetting.setting_key == key).first()
    return setting.setting_value if setting else default


# ── CRUD ───────────────────────────────────────────────────────────────────


def _document_query(
    db: Session,
    *,
    q: Optional[str] = None,
    device_id: Optional[int] = None,
    uploader: Optional[str] = None,
    doc_type: Optional[str] = None,
):
    qset = db.query(Document).filter(Document.is_deleted == False)
    if q:
        qset = qset.filter(Document.doc_name.ilike(f"%{q}%"))
    if device_id:
        qset = qset.filter(Document.device_id == device_id)
    if doc_type:
        qset = qset.filter(Document.doc_type == doc_type)
    if uploader:
        qset = qset.filter(Document.uploaded_by.ilike(f"%{uploader}%"))
    return qset.order_by(Document.upload_time.desc())


def list_documents(
    db: Session,
    *,
    q: Optional[str] = None,
    device_id: Optional[int] = None,
    uploader: Optional[str] = None,
    doc_type: Optional[str] = None,
) -> List[Document]:
    """Return non-deleted documents, optionally filtered."""
    return _document_query(
        db, q=q, device_id=device_id, uploader=uploader, doc_type=doc_type,
    ).all()


def list_documents_page(
    db: Session,
    *,
    q: Optional[str] = None,
    device_id: Optional[int] = None,
    uploader: Optional[str] = None,
    doc_type: Optional[str] = None,
    page: int = 1,
    page_size: int = 20,
) -> tuple:
    """分页返回文档（P2-1）。返回 ``(items, total)``。"""
    query = _document_query(
        db, q=q, device_id=device_id, uploader=uploader, doc_type=doc_type,
    )
    total = query.count()
    items = query.offset((page - 1) * page_size).limit(page_size).all()
    return items, total


# 批量下载时 zip 内的分类目录名（与前端 docCategories.js 保持一致）
DOC_TYPE_DIRS = DOC_TYPE_LABELS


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
            name = resolve_download_filename(doc.doc_name or os.path.basename(path), path)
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
        raise ValueError("文档不存在")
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
    review_cycle_days: Optional[int] = None,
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
    # 上传的文件名若没有扩展名（部分系统导出、手输文件名常见），
    # 按文件内容补齐，避免后续下载变成无后缀文件。
    if not _has_extension(safe_name):
        safe_name = f"{safe_name}{_sniff_extension_bytes(file_content)}"
    stored_name = f"{doc_type}_{version}_{safe_name}"
    file_path = os.path.join(uploads_dir, stored_name)
    with open(file_path, "wb") as fh:
        fh.write(file_content)

    relative_path = os.path.relpath(file_path, repo_root)
    operator = current_user.username if current_user else "system"

    # Archive the previous version of the same document (same doc_name).
    # 只有同名文件才视为同一文档的新版本；同设备同类型的其他文档互不影响。
    previous = (
        db.query(Document)
        .filter(
            Document.device_id == device_id,
            Document.doc_type == doc_type,
            Document.doc_name == safe_name,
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

    # 复审周期为空表示该文档不纳入定期复审
    next_review_date = None
    if review_cycle_days and review_cycle_days > 0:
        next_review_date = date.today() + timedelta(days=review_cycle_days)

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
        review_cycle_days=review_cycle_days,
        next_review_date=next_review_date,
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


def review_document(
    db: Session,
    doc_id: int,
    *,
    cycle_days: Optional[int] = None,
    remark: Optional[str] = None,
    current_user: Optional[User] = None,
) -> Document:
    """记录一次文档复审，并按复审周期滚动下次复审日期（P1-8）。"""
    doc = get_document(db, doc_id)

    if cycle_days is not None:
        if cycle_days < 0:
            raise ValueError("复审周期不能为负数")
        doc.review_cycle_days = cycle_days or None

    doc.last_review_at = datetime.utcnow()
    doc.last_review_by = current_user.username if current_user else "system"
    if doc.review_cycle_days and doc.review_cycle_days > 0:
        doc.next_review_date = date.today() + timedelta(days=doc.review_cycle_days)
    else:
        doc.next_review_date = None

    log_action(
        db,
        doc.last_review_by,
        "review_document",
        "document",
        doc.id,
        f"复审文档 {doc.doc_name} v{doc.version}"
        + (f"：{remark}" if remark else "")
        + (f"，周期 {doc.review_cycle_days} 天" if doc.review_cycle_days else "，不纳入复审"),
    )
    db.commit()
    db.refresh(doc)
    return doc


def complete_calibration(
    db: Session,
    doc_id: int,
    *,
    calibrated_date: date,
    cycle_days: int,
    remark: Optional[str] = None,
    current_user: User,
) -> Document:
    """登记一次完成校准，并按 校准日期 + 周期 滚动下次校准到期日。

    GMP 语义：完成校准是一个「已执行」事件——以实际校准日期为起点，按
    给定周期算出下一次应校准日期。这样提醒中心里该条提醒会自然恢复为
    正常（未到期）状态，而不是单纯把到期日往后推。
    """
    doc = get_document(db, doc_id)

    if cycle_days <= 0:
        raise ValueError("校准周期必须大于 0 天")

    today = date.today()
    if calibrated_date > today:
        raise ValueError("校准日期不能晚于今天")

    old_due = doc.calibration_due_date
    before = old_due.isoformat() if old_due else None
    next_due = calibrated_date + timedelta(days=cycle_days)
    after = next_due.isoformat()
    doc.calibration_due_date = next_due

    clean_remark = (remark or "").strip()
    details = (
        f"完成校准：校准日期 {calibrated_date.isoformat()}，"
        f"周期 {cycle_days} 天，下次到期日 {after}"
        + (f"；{clean_remark}" if clean_remark else "")
    )
    log_action(
        db,
        current_user.username,
        "complete_calibration",
        "document",
        doc.id,
        details,
        before_value=before,
        after_value=after,
        reason=clean_remark or None,
    )
    db.commit()
    db.refresh(doc)
    return doc


def list_documents_due_review(db: Session, *, days: int = 30) -> List[Document]:
    """返回即将到期或已逾期的待复审文档（默认未来 30 天）。"""
    deadline = date.today() + timedelta(days=days)
    return (
        db.query(Document)
        .filter(
            Document.is_deleted == False,
            Document.next_review_date.isnot(None),
            Document.next_review_date <= deadline,
            Document.status.in_(["active", "archived"]),
        )
        .order_by(Document.next_review_date.asc())
        .all()
    )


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


def extract_docx_text(path: str) -> str:
    """用标准库从 .docx 提取正文纯文本（段落 + 表格），零第三方依赖。

    只解析 OOXML 的 word/document.xml，忽略样式、图片等；目的是让浏览器
    能快速预览文字内容，完整排版仍需下载后用 Word 打开。
    """
    ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    try:
        with zipfile.ZipFile(path) as archive:
            xml_bytes = archive.read("word/document.xml")
    except (zipfile.BadZipFile, KeyError, OSError) as exc:
        raise ValueError("无法解析 Word 文档内容") from exc

    root = ET.fromstring(xml_bytes)
    lines: List[str] = []

    def text_of(node) -> str:
        return "".join(part.text or "" for part in node.iter(f"{ns}t")).strip()

    def walk(node) -> None:
        for child in node:
            if child.tag == f"{ns}p":
                value = text_of(child)
                if value:
                    lines.append(value)
            elif child.tag == f"{ns}tbl":
                for row in child.findall(f"{ns}tr"):
                    cells = [text_of(cell) for cell in row.findall(f"{ns}tc")]
                    if any(cells):
                        lines.append(" | ".join(cells))
            elif child.tag in {f"{ns}sdt", f"{ns}body"}:
                walk(child)

    body = root.find(f"{ns}body")
    if body is not None:
        walk(body)
    return "\n".join(lines) if lines else "（文档正文为空，或仅包含图片）"


def _doc_to_pdf(path: str) -> Optional[str]:
    """用 LibreOffice headless 把老式 .doc 转成临时 PDF，返回 PDF 路径。

    未安装 LibreOffice 或转换失败时返回 ``None``，由调用方给出明确提示。
    """
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    if not soffice:
        return None
    temp_dir = tempfile.mkdtemp(prefix="dms_preview_")
    try:
        result = subprocess.run(
            [
                soffice, "--headless", "--norestore", "--convert-to", "pdf",
                "--outdir", temp_dir, path,
            ],
            capture_output=True,
            timeout=90,
            check=False,
        )
        if result.returncode != 0:
            shutil.rmtree(temp_dir, ignore_errors=True)
            return None
        pdfs = [f for f in os.listdir(temp_dir) if f.lower().endswith(".pdf")]
        if not pdfs:
            shutil.rmtree(temp_dir, ignore_errors=True)
            return None
        # 拷到独立临时文件后删除转换目录，接口层只需 os.remove 一个路径
        with open(os.path.join(temp_dir, pdfs[0]), "rb") as src:
            data = src.read()
        fd, out_path = tempfile.mkstemp(prefix="dms_preview_", suffix=".pdf")
        with os.fdopen(fd, "wb") as dst:
            dst.write(data)
        shutil.rmtree(temp_dir, ignore_errors=True)
        return out_path
    except (OSError, subprocess.SubprocessError):
        shutil.rmtree(temp_dir, ignore_errors=True)
        return None


# 可在浏览器内直接预览的扩展名 → MIME 类型（P2-2）
PREVIEWABLE_TYPES = {
    ".pdf": "application/pdf",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".gif": "image/gif",
    ".webp": "image/webp",
    ".bmp": "image/bmp",
    ".svg": "image/svg+xml",
    ".txt": "text/plain; charset=utf-8",
    ".log": "text/plain; charset=utf-8",
    ".csv": "text/plain; charset=utf-8",
    ".md": "text/plain; charset=utf-8",
}


def prepare_preview(
    db: Session, doc_id: int, *, current_user: Optional[User] = None
) -> tuple:
    """校验预览权限并返回 ``(doc, absolute_path, media_type, is_temp)``。

    与下载权限一致（draft 仅上传者/管理员可见），但不累加下载次数。
    ``is_temp=True`` 表示 path 是转换生成的临时文件，接口层发送完需清理。
    不支持的格式抛 ``NotImplementedError``，由接口层转成 400。

    Word 支持：
    - .docx：用标准库提取正文，写成 utf-8 文本文件内联预览（零依赖）。
    - .doc：尝试用 LibreOffice headless 转 PDF；未安装则明确提示下载。
    """
    doc = get_document(db, doc_id)
    if doc.status not in {"active", "archived", "draft"}:
        raise PermissionError("当前文档状态不允许预览")
    if doc.status == "draft":
        is_owner = current_user and (doc.uploaded_by == current_user.username)
        is_admin = current_user and getattr(current_user, "role", None) in {"admin", "superadmin"}
        if not (is_owner or is_admin):
            raise PermissionError("草稿文档仅上传者或管理员可预览")

    repo_root = os.path.dirname(
        os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    )
    path = doc.file_path
    if not os.path.isabs(path):
        path = os.path.join(repo_root, path)
    if not os.path.exists(path):
        raise ValueError("文件不存在或已被删除")

    filename = resolve_download_filename(doc.doc_name, path)
    ext = os.path.splitext(filename)[1].lower()
    media_type = PREVIEWABLE_TYPES.get(ext)
    if media_type:
        return doc, path, media_type, False

    # .docx → 正文纯文本（临时 utf-8 文件）
    if ext == ".docx":
        try:
            text = extract_docx_text(path)
        except ValueError as exc:
            raise NotImplementedError(str(exc))
        fd, temp_path = tempfile.mkstemp(prefix="dms_preview_", suffix=".txt")
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(text)
        return doc, temp_path, "text/plain; charset=utf-8", True

    # .doc（老式二进制）→ LibreOffice 转 PDF
    if ext == ".doc":
        pdf = _doc_to_pdf(path)
        if pdf:
            return doc, pdf, "application/pdf", True
        raise NotImplementedError(
            "旧版 .doc 需要服务器安装 LibreOffice 才能在线预览，请下载后查看"
        )

    raise NotImplementedError("该格式暂不支持在线预览，请下载后查看")


def submit_document(db: Session, doc_id: int, *, current_user: User) -> dict:
    """Submit a draft document for approval.

    Returns a dict ``{"status": ..., "request_id": ...}``.
    """
    doc = get_document(db, doc_id)
    if doc.status != "draft":
        raise ValueError("当前文档状态不允许提交审批")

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
        raise ValueError("文档不存在")
    doc.is_deleted = True

    operator = current_user.username if current_user else "system"
    log_action(db, operator, "delete_document", "document", doc.id,
               f"删除 {doc.doc_name} v{doc.version}")
    db.commit()


def repair_misarchived_documents(db: Session) -> int:
    """恢复被旧审批逻辑误归档的文档（幂等）。

    旧逻辑审批通过时按 ``(device_id, doc_type)`` 归档所有其他生效文档，
    会把同设备同类型但不同名称的文档一并归档。这里按
    ``(device_id, doc_type, doc_name)`` 分组：若该名称下已没有任何
    active/pending/draft 文档，则把最新的归档文档恢复为 active。
    """
    archived = (
        db.query(Document)
        .filter(Document.is_deleted == False, Document.status == "archived")
        .order_by(Document.upload_time.desc(), Document.id.desc())
        .all()
    )
    restored = 0
    seen = set()
    for doc in archived:
        key = (doc.device_id, doc.doc_type, doc.doc_name)
        if key in seen:
            continue
        seen.add(key)
        has_live = (
            db.query(Document.id)
            .filter(
                Document.device_id == doc.device_id,
                Document.doc_type == doc.doc_type,
                Document.doc_name == doc.doc_name,
                Document.is_deleted == False,
                Document.status.in_(["active", "pending", "draft"]),
            )
            .first()
        )
        if has_live:
            continue
        doc.status = "active"
        log_action(db, "system", "repair_archived_document", "document", doc.id,
                   f"恢复误归档文档 {doc.doc_name} v{doc.version}")
        restored += 1
    if restored:
        db.commit()
    return restored


# ── Version history ───────────────────────────────────────────────────────


def list_versions(db: Session, doc_id: int) -> List[DocumentVersion]:
    """Return all archived versions of a document lineage, newest first.

    Looks up the document itself plus any documents that superseded it by
    walking the ``current_version_id`` chain.  The simple case (most common)
    returns snapshots attached to the given document id.
    """
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise ValueError("文档不存在")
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
        raise ValueError("版本不存在")
    return version


def download_version(db: Session, version_id: int) -> DocumentVersion:
    """Return a version snapshot for download (audit-logged by the API layer)."""
    return get_version(db, version_id)
