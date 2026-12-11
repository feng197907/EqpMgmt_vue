"""主动通知配置与推送接口（P1-5）。"""

from typing import Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.app.api.deps import get_current_user, get_db, require_admin
from backend.app.models.user import User
from backend.app.services import notification_service
from backend.app.services import settings_service

router = APIRouter()


class NotificationConfigIn(BaseModel):
    values: Dict[str, str] = Field(default_factory=dict)


class NotificationSendIn(BaseModel):
    channels: Optional[List[str]] = None
    # 无待办时也强制发送（用于验证通道连通性）
    force: bool = False


@router.get("/notifications/config")
def read_config(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """读取通知配置（Webhook / 密码脱敏）。"""
    config = notification_service.get_config(db)
    return {
        "config": notification_service.mask_config(config),
        "channels": notification_service.channels_configured(config),
        "enabled": (config.get("notify_enabled") or "false").lower() == "true",
        "daily_time": config.get("notify_daily_time") or "08:30",
        "last_sent_at": config.get("notify_last_sent_at") or "",
        "channel_labels": notification_service.CHANNEL_LABELS,
    }


@router.put("/notifications/config")
def update_config(
    payload: NotificationConfigIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """保存通知配置。提交脱敏占位值（***/******）表示保持原值不变。"""
    changed = []
    for key, value in (payload.values or {}).items():
        if key not in notification_service.CONFIG_KEYS:
            continue
        if key == "notify_last_sent_at":
            continue  # 只允许系统写入
        text = "" if value is None else str(value).strip()
        if text.startswith("***") or text == "******":
            continue  # 前端未修改的脱敏值
        if key in ("notify_enabled", "smtp_ssl"):
            text = "true" if text.lower() in ("true", "1", "yes") else "false"
        if key == "notify_daily_time":
            try:
                hour_text, minute_text = text.split(":")
                if not (0 <= int(hour_text) <= 23 and 0 <= int(minute_text) <= 59):
                    raise ValueError
                text = f"{int(hour_text):02d}:{int(minute_text):02d}"
            except (ValueError, AttributeError):
                raise HTTPException(status_code=400, detail="推送时间格式应为 HH:MM")
        if key == "smtp_port":
            try:
                text = str(int(text or "465"))
            except ValueError:
                raise HTTPException(status_code=400, detail="SMTP 端口必须是数字")
        settings_service.update_setting(
            db, key, setting_value=text, current_user=current_user,
        )
        changed.append(key)

    config = notification_service.get_config(db)
    return {
        "updated": changed,
        "config": notification_service.mask_config(config),
        "channels": notification_service.channels_configured(config),
    }


@router.get("/notifications/preview")
def preview_digest(
    days: int = 30,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """预览即将推送的内容（不实际发送）。"""
    digest = notification_service.build_digest(db, days=days)
    config = notification_service.get_config(db)
    return {
        "generated_at": digest["generated_at"],
        "total": digest["total"],
        "due_total": digest["due_total"],
        "counts": {
            "overdue": len(digest["buckets"]["overdue"]),
            "today": len(digest["buckets"]["today"]),
            "within7": len(digest["buckets"]["within7"]),
            "within30": len(digest["buckets"]["within30"]),
            "approvals": len(digest["approvals"]),
            "work_orders": len(digest["overdue_work_orders"]),
            "borrowed": len(digest["borrowed_overdue"]),
            "spare_alerts": len(digest["spare_alerts"]),
        },
        "channels": notification_service.channels_configured(config),
        "text": notification_service.render_markdown(digest),
    }


@router.post("/notifications/send")
def send_digest(
    payload: NotificationSendIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """立即推送提醒汇总。"""
    return notification_service.dispatch(
        db,
        channels=payload.channels,
        current_user=current_user,
        force=payload.force,
    )
