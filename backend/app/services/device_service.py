"""Device service — device CRUD, status-change request triggering, and audit.

All database mutations go through this module so that audit logging is
enforced consistently.
"""

from io import BytesIO
from typing import Optional, List

from sqlalchemy.orm import Session

from backend.app.models.device import Device
from backend.app.models.user import User
from backend.app.services.audit_service import log_action


# ── 设备档案字段（P1-1） ──────────────────────────────────────
# 这些字段只做透传与审计，不参与状态机等业务规则。
DEVICE_PROFILE_FIELDS = (
    "serial_no",
    "manufacturer",
    "supplier",
    "asset_no",
    "department",
    "production_line",
    "criticality",
    "commission_date",
    "warranty_until",
    "owner",
    "validation_status",
)

# 导入模板：中文表头 → 模型字段
IMPORT_COLUMNS = (
    ("设备编码", "device_code", True),
    ("设备名称", "device_name", False),
    ("规格型号", "model", False),
    ("安装位置", "location", False),
    ("出厂序列号", "serial_no", False),
    ("制造商", "manufacturer", False),
    ("供应商", "supplier", False),
    ("固定资产编号", "asset_no", False),
    ("使用部门", "department", False),
    ("产线车间", "production_line", False),
    ("关键性分级", "criticality", False),
    ("投运日期", "commission_date", False),
    ("保修到期", "warranty_until", False),
    ("设备责任人", "owner", False),
    ("验证状态", "validation_status", False),
)


def _clean_profile(profile: dict) -> dict:
    """只保留设备档案字段，过滤掉 API 层误传的参数。"""
    return {k: v for k, v in profile.items() if k in DEVICE_PROFILE_FIELDS}


# ── Helpers ────────────────────────────────────────────────────────────────


def _get_device_or_raise(db: Session, device_id: int) -> Device:
    """Return an active (non-deleted) device or raise ``ValueError``."""
    device = db.query(Device).filter(Device.id == device_id, Device.is_deleted == False).first()
    if not device:
        raise ValueError("设备不存在")
    return device


# ── CRUD ───────────────────────────────────────────────────────────────────


def list_devices(
    db: Session, *, show_inactive: bool = False, keyword: Optional[str] = None,
) -> List[Device]:
    """Return all non-deleted devices, optionally including inactive ones."""
    return _device_query(db, show_inactive=show_inactive, keyword=keyword).all()


def _device_query(
    db: Session, *, show_inactive: bool = False, keyword: Optional[str] = None,
):
    from sqlalchemy import or_

    q = db.query(Device).filter(Device.is_deleted == False)
    if not show_inactive:
        q = q.filter(Device.status == "active")
    if keyword:
        like = f"%{keyword.strip()}%"
        q = q.filter(or_(
            Device.device_code.ilike(like),
            Device.device_name.ilike(like),
            Device.model.ilike(like),
            Device.location.ilike(like),
        ))
    return q.order_by(Device.device_code)


def list_devices_page(
    db: Session,
    *,
    show_inactive: bool = False,
    keyword: Optional[str] = None,
    page: int = 1,
    page_size: int = 20,
) -> tuple:
    """分页返回设备（P2-1）。返回 ``(items, total)``。"""
    query = _device_query(db, show_inactive=show_inactive, keyword=keyword)
    total = query.count()
    items = query.offset((page - 1) * page_size).limit(page_size).all()
    return items, total


def get_device(db: Session, device_id: int) -> Device:
    """Return a single device by ID."""
    return _get_device_or_raise(db, device_id)


def create_device(
    db: Session,
    *,
    device_code: str,
    device_name: Optional[str] = None,
    model: Optional[str] = None,
    location: Optional[str] = None,
    current_user: Optional[User] = None,
    **profile,
) -> Device:
    """Create a new device.  Raises ``ValueError`` if the code is duplicated."""
    existing = db.query(Device).filter(Device.device_code == device_code).first()
    if existing:
        raise ValueError("设备编码已存在")

    device = Device(
        device_code=device_code,
        # devices.device_name 是 NOT NULL；接口允许只填编码，这里兜底为编码
        device_name=device_name or device_code,
        model=model,
        location=location,
        status="active",
        **_clean_profile(profile),
    )
    db.add(device)
    db.flush()

    operator = current_user.username if current_user else "system"
    log_action(db, operator, "create_device", "device", device.id, f"创建设备 {device_code}")

    db.commit()
    db.refresh(device)
    return device


def update_device(
    db: Session,
    device_id: int,
    *,
    device_code: Optional[str] = None,
    device_name: Optional[str] = None,
    model: Optional[str] = None,
    location: Optional[str] = None,
    status: Optional[str] = None,
    current_user: Optional[User] = None,
    **profile,
) -> Device:
    """Update an existing device.  Only non-None fields are modified."""
    device = _get_device_or_raise(db, device_id)

    before = {"device_code": device.device_code, "status": device.status}
    if device_code is not None:
        # device_code 有数据库唯一约束；不预检查会让 IntegrityError 冒泡成 500。
        duplicate = (
            db.query(Device)
            .filter(Device.device_code == device_code, Device.id != device_id)
            .first()
        )
        if duplicate:
            raise ValueError("设备编码已存在")
        device.device_code = device_code
    if device_name is not None:
        device.device_name = device_name
    if model is not None:
        device.model = model
    if location is not None:
        device.location = location
    if status is not None:
        device.status = status

    # 设备档案字段：传入即更新（允许空字符串用于清空）
    for key, value in _clean_profile(profile).items():
        if value is not None:
            setattr(device, key, value)

    after = {"device_code": device.device_code, "status": device.status}

    operator = current_user.username if current_user else "system"
    log_action(
        db,
        operator,
        "update_device",
        "device",
        device.id,
        f"更新设备 {device.device_code}",
        before_value=str(before),
        after_value=str(after),
    )

    db.commit()
    db.refresh(device)
    return device


def delete_device(
    db: Session,
    device_id: int,
    *,
    current_user: Optional[User] = None,
) -> None:
    """Soft-delete a device (set ``is_deleted=True`` and ``status=inactive``)."""
    device = _get_device_or_raise(db, device_id)
    device.status = "inactive"
    device.is_deleted = True

    operator = current_user.username if current_user else "system"
    log_action(db, operator, "delete_device", "device", device.id, f"删除设备 {device.device_code}")

    db.commit()


# ── Excel 批量导入（P1-6） ────────────────────────────────────


def _cell_text(value) -> str:
    """把 Excel 单元格转成去空白的字符串；日期统一为 YYYY-MM-DD。"""
    if value is None:
        return ""
    if hasattr(value, "strftime"):
        return value.strftime("%Y-%m-%d")
    return str(value).strip()


def _normalize_header(name) -> str:
    """表头归一化：去掉必填星号、空格与全角括号。"""
    return (
        _cell_text(name)
        .replace("*", "")
        .replace("＊", "")
        .replace(" ", "")
        .replace("（", "(")
        .replace("）", ")")
    )


def build_device_import_template() -> bytes:
    """生成设备导入模板（xlsx），含表头、示例行与列宽。"""
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill

    wb = Workbook()
    ws = wb.active
    ws.title = "设备台账"
    headers = [col[0] for col in IMPORT_COLUMNS]
    ws.append(headers)

    fill = PatternFill("solid", fgColor="1F4E79")
    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = fill
        cell.alignment = Alignment(horizontal="center", vertical="center")

    ws.append([
        "EQ-001", "高效液相色谱仪", "1260", "理化室", "SN123456",
        "安捷伦", "某某供应商", "FA-2024-001", "质量部", "制剂车间",
        "A", "2024-01-15", "2027-01-14", "张工", "已验证",
    ])

    widths = [16, 20, 16, 16, 18, 16, 16, 18, 14, 14, 12, 14, 14, 14, 14]
    for idx, width in enumerate(widths, start=1):
        ws.column_dimensions[ws.cell(row=1, column=idx).column_letter].width = width
    ws.freeze_panes = "A2"

    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()


def import_devices(
    db: Session,
    content: bytes,
    *,
    mode: str = "upsert",
    current_user: Optional[User] = None,
) -> dict:
    """从 xlsx 批量导入设备。

    Args:
        content: xlsx 文件字节。
        mode: ``upsert`` 更新已存在编码；``skip`` 跳过已存在编码。

    Returns:
        ``{"created", "updated", "skipped", "errors": [{"row", "message"}]}``
    """
    from openpyxl import load_workbook

    if not content:
        raise ValueError("上传文件为空")

    try:
        workbook = load_workbook(BytesIO(content), data_only=True, read_only=True)
    except Exception as exc:
        raise ValueError("无法解析 Excel 文件，请使用系统提供的 .xlsx 模板") from exc

    sheet = workbook.active
    rows = list(sheet.iter_rows(values_only=True))
    if not rows:
        raise ValueError("Excel 内容为空")

    header = [_normalize_header(c) for c in rows[0]]
    field_by_header = {
        _normalize_header(cn): field for cn, field, _ in IMPORT_COLUMNS
    }
    col_index = {
        field_by_header[name]: idx
        for idx, name in enumerate(header)
        if name in field_by_header
    }
    if "device_code" not in col_index:
        raise ValueError("模板缺少「设备编码」列，请下载最新模板")

    created = updated = skipped = 0
    errors = []
    operator = current_user.username if current_user else "system"

    for excel_row, row in enumerate(rows[1:], start=2):
        if row is None or all(_cell_text(v) == "" for v in row):
            continue

        def value_of(field: str) -> str:
            idx = col_index.get(field)
            if idx is None or idx >= len(row):
                return ""
            return _cell_text(row[idx])

        code = value_of("device_code")
        if not code:
            errors.append({"row": excel_row, "message": "设备编码为空"})
            continue
        if len(code) > 128:
            errors.append({"row": excel_row, "message": "设备编码超过 128 字符"})
            continue

        data = {
            field: value_of(field)
            for _, field, _ in IMPORT_COLUMNS
            if field != "device_code"
        }
        # 空单元格不覆盖已有值，避免“补一列把已有资料清空”
        data = {k: v for k, v in data.items() if v != ""}
        if "criticality" in data:
            data["criticality"] = data["criticality"].upper()

        existing = db.query(Device).filter(Device.device_code == code).first()
        if existing:
            if mode == "skip":
                skipped += 1
                continue
            for key, value in data.items():
                if key in DEVICE_PROFILE_FIELDS or key in ("device_name", "model", "location"):
                    setattr(existing, key, value)
            updated += 1
            continue

        device = Device(
            device_code=code,
            device_name=data.get("device_name") or code,
            model=data.get("model"),
            location=data.get("location"),
            status="active",
            **{k: v for k, v in data.items() if k in DEVICE_PROFILE_FIELDS},
        )
        db.add(device)
        created += 1

    log_action(
        db,
        operator,
        "import_devices",
        "device",
        None,
        f"批量导入设备：新增 {created}，更新 {updated}，跳过 {skipped}，失败 {len(errors)}",
    )
    db.commit()

    return {
        "created": created,
        "updated": updated,
        "skipped": skipped,
        "errors": errors[:200],
        "total_errors": len(errors),
    }
