"""设备公开信息接口 —— 供二维码扫码后的免登录展示页使用。

只暴露贴在设备铭牌上的非敏感字段，任何扫码的人都能查看；
不含资产编号、负责人、审计、文档等内部信息。所有查询均过滤软删除设备。
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.app.api.deps import get_db
from backend.app.models.device import Device
from backend.app.utils.field_labels import DEVICE_STATUS_LABELS, label

router = APIRouter()

# 允许公开的字段白名单（铭牌信息），新增字段需显式加入
PUBLIC_FIELDS = (
    "device_code",
    "device_name",
    "model",
    "location",
    "status",
    "serial_no",
    "manufacturer",
    "supplier",
    "commission_date",
    "warranty_until",
)


@router.get("/device-card/{device_code}")
def get_public_device_card(device_code: str, db: Session = Depends(get_db)):
    """按设备编码查询公开台账信息，免登录。设备不存在或已删除时返回 404。"""
    device = (
        db.query(Device)
        .filter(Device.device_code == device_code, Device.is_deleted == False)  # noqa: E712
        .first()
    )
    if not device:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="设备不存在或已删除",
        )

    data = {field: getattr(device, field, None) for field in PUBLIC_FIELDS}
    # 状态同时给出中文标签，方便展示页直接使用
    data["status_label"] = label(device.status, DEVICE_STATUS_LABELS) if device.status else ""
    return data
