"""Device management routes — CRUD for devices.

All business logic is delegated to :mod:`backend.app.services.device_service`.
"""

from typing import List, Optional
from urllib.parse import quote

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from fastapi.responses import Response
from sqlalchemy.orm import Session

from backend.app.api.deps import get_db, require_admin, get_current_user
from backend.app.models.user import User
from backend.app.schemas.device import DeviceCreate, DeviceOut, DeviceUpdate
from backend.app.services import device_service

router = APIRouter()


@router.get("/")
def list_devices(
    show_inactive: bool = False,
    keyword: Optional[str] = None,
    page: Optional[int] = Query(None, ge=1),
    page_size: int = Query(20, ge=1, le=200),
    db: Session = Depends(get_db),
):
    """设备列表。

    不传 ``page`` 时保持原行为返回数组（下拉框、工单等内部调用依赖）；
    传 ``page`` 时返回 ``{items, total, page, page_size}``，供列表页分页（P2-1）。
    """
    if page is None:
        return device_service.list_devices(
            db, show_inactive=show_inactive, keyword=keyword,
        )
    items, total = device_service.list_devices_page(
        db,
        show_inactive=show_inactive,
        keyword=keyword,
        page=page,
        page_size=page_size,
    )
    return {
        "items": [DeviceOut.model_validate(item) for item in items],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.get("/export")
def export_devices(
    show_inactive: bool = True,
    keyword: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """导出设备台账为 XLSX（P2-6：统一格式，带表头样式、冻结首行与筛选）。"""
    from backend.app.services.audit_service import log_action
    from backend.app.utils.excel_export import export_to_excel_bytes

    devices = device_service.list_devices(
        db, show_inactive=show_inactive, keyword=keyword,
    )
    headers = [
        "设备编码", "设备名称", "型号/规格", "存放位置", "状态", "出厂序列号",
        "制造商", "供应商", "固定资产编号", "使用部门", "产线/车间", "关键性分级",
        "投运日期", "保修到期", "设备责任人", "验证状态",
    ]
    widths = [16, 24, 18, 18, 12, 18, 20, 20, 18, 16, 16, 12, 14, 14, 14, 14]
    status_labels = {
        "active": "运行中", "maintenance": "维护中", "inactive": "停用", "retired": "报废",
        "debug": "调试", "standby": "待机", "repair": "维修",
    }
    data = [
        [d.device_code, d.device_name, d.model, d.location,
         status_labels.get(d.status, d.status), d.serial_no, d.manufacturer,
         d.supplier, d.asset_no, d.department, d.production_line, d.criticality,
         d.commission_date, d.warranty_until, d.owner, d.validation_status]
        for d in devices
    ]
    content, filename = export_to_excel_bytes(
        "devices", "设备台账", headers, data, widths,
    )
    log_action(db, current_user.username, "export_devices", "device", None,
               f"导出设备台账，共 {len(devices)} 台")
    db.commit()
    return Response(
        content=content,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


# ── Excel 批量导入（P1-6） ────────────────────────────────────
# 注意：这两个路由必须放在 /{device_id} 之前，否则会被路径参数吞掉。

@router.get("/import-template")
def download_import_template():
    """下载设备导入模板（xlsx）。"""
    content = device_service.build_device_import_template()
    filename = "设备台账导入模板.xlsx"
    return Response(
        content=content,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": (
                f"attachment; filename=device-import-template.xlsx; "
                f"filename*=UTF-8''{quote(filename)}"
            )
        },
    )


@router.post("/import", dependencies=[Depends(require_admin)])
def import_devices(
    file: UploadFile = File(...),
    mode: str = Query("upsert", pattern="^(upsert|skip)$"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """批量导入设备。mode=upsert 更新同编码设备，skip 跳过。"""
    content = file.file.read()
    try:
        return device_service.import_devices(
            db, content, mode=mode, current_user=current_user
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/{device_id}/timeline")
def device_timeline(
    device_id: int,
    limit: int = Query(200, ge=1, le=500),
    types: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """设备时间线（P2-5）：汇总文档 / 维护 / 维修 / 校准 / 工单 / 变更 / 签名。

    ``types`` 为逗号分隔的事件类型，用于前端筛选。
    """
    from backend.app.services import device_timeline_service

    type_filter = [t for t in (types or "").split(",") if t] or None
    try:
        return device_timeline_service.get_timeline(
            db, device_id, limit=limit, types=type_filter
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.get("/{device_id}", response_model=DeviceOut)
def get_device(device_id: int, db: Session = Depends(get_db)):
    """Return a single device by ID."""
    try:
        return device_service.get_device(db, device_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.post("/", response_model=DeviceOut, dependencies=[Depends(require_admin)])
def create_device(payload: DeviceCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Create a new device."""
    data = payload.model_dump(exclude_unset=True)
    code = data.pop("device_code")
    try:
        return device_service.create_device(
            db,
            device_code=code,
            device_name=data.pop("device_name", None),
            model=data.pop("model", None),
            location=data.pop("location", None),
            current_user=current_user,
            **data,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.put("/{device_id}", response_model=DeviceOut, dependencies=[Depends(require_admin)])
def update_device(
    device_id: int,
    payload: DeviceUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Update an existing device.  If status is being changed a
    device-change request is automatically created.
    """
    try:
        device = device_service.get_device(db, device_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    # If status is being changed, create a change request
    new_status = payload.status
    if new_status is not None and new_status != device.status:
        from backend.app.services import device_change_service
        try:
            device_change_service.create_change_request(
                db,
                device_id=device_id,
                new_status=new_status,
                reason=f"Status change via device update API",
                current_user=current_user,
            )
        except ValueError:
            pass  # Non-critical — still proceed with the update

    try:
        data = payload.model_dump(exclude_unset=True)
        return device_service.update_device(
            db,
            device_id,
            device_code=data.pop("device_code", None),
            device_name=data.pop("device_name", None),
            model=data.pop("model", None),
            location=data.pop("location", None),
            status=data.pop("status", None),
            current_user=current_user,
            **data,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.delete("/{device_id}", dependencies=[Depends(require_admin)])
def delete_device(device_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Soft-delete a device."""
    try:
        device_service.delete_device(db, device_id, current_user=current_user)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    return {"status": "deleted"}
