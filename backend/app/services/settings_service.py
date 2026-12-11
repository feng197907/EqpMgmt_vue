"""Settings service — system settings CRUD and audit.

Manages key-value system settings stored in the ``system_settings`` table.
"""

from typing import List, Optional

from sqlalchemy.orm import Session

from backend.app.models.audit import SystemSetting
from backend.app.models.user import User
from backend.app.services.audit_service import log_action


# 默认设置项：键、默认值、说明。首次访问设置页时自动补齐，
# 避免"表为空 → 前端渲染出空白表单"。
DEFAULT_SETTINGS = (
    ("approval_enabled", "true", "开启后文档提交需经审批流程才能生效"),
    ("auto_approve_document", "false", "上传文档后自动跳过审批直接生效"),
    ("borrowing_enabled", "true", "关闭后借阅申请入口不可用"),
    ("doc_auto_active", "true", "文档审批通过后自动置为生效状态"),
    # ── 主动通知（P1-5） ────────────────────────────────────────────────
    ("notify_enabled", "false", "开启后每天按设定时间推送到期提醒汇总"),
    ("notify_wecom_webhook", "", "企业微信群机器人 Webhook 地址"),
    ("notify_dingtalk_webhook", "", "钉钉群机器人 Webhook 地址（含加签的完整地址）"),
    ("notify_email_to", "", "邮件收件人，多个用英文逗号分隔"),
    ("notify_daily_time", "08:30", "每日推送时间（HH:MM，24 小时制）"),
    ("notify_last_sent_at", "", "上次推送成功时间（系统自动写入，无需手工修改）"),
    ("smtp_host", "", "SMTP 服务器地址，如 smtp.exmail.qq.com"),
    ("smtp_port", "465", "SMTP 端口，465 一般为 SSL，587 一般为 STARTTLS"),
    ("smtp_user", "", "SMTP 登录用户名"),
    ("smtp_password", "", "SMTP 登录密码或授权码（界面中脱敏显示）"),
    ("smtp_from", "", "发件人地址，留空则使用 SMTP 用户名"),
    ("smtp_ssl", "true", "是否使用 SSL 连接（465 端口一般开启）"),
)


def ensure_default_settings(db: Session) -> None:
    """补齐缺失的默认设置项（已存在的不覆盖）。"""
    existing = {s.setting_key for s in db.query(SystemSetting).all()}
    created = False
    for key, value, desc in DEFAULT_SETTINGS:
        if key in existing:
            continue
        db.add(SystemSetting(setting_key=key, setting_value=value, description=desc))
        created = True
    if created:
        db.commit()


def list_settings(db: Session) -> List[SystemSetting]:
    """Return all system settings."""
    return db.query(SystemSetting).all()


def get_setting(db: Session, setting_key: str) -> Optional[SystemSetting]:
    """Return a single setting by key, or None."""
    return db.query(SystemSetting).filter(SystemSetting.setting_key == setting_key).first()


def get_setting_value(db: Session, setting_key: str, default: Optional[str] = None) -> Optional[str]:
    """Return the value of a setting, or *default* if it does not exist."""
    setting = get_setting(db, setting_key)
    return setting.setting_value if setting else default


def update_setting(
    db: Session,
    setting_key: str,
    *,
    setting_value: str,
    current_user: User,
) -> SystemSetting:
    """Update (or create) a system setting.

    If the setting does not yet exist it is created automatically.
    """
    setting = db.query(SystemSetting).filter(SystemSetting.setting_key == setting_key).first()

    if not setting:
        setting = SystemSetting(setting_key=setting_key)
        db.add(setting)

    before = setting.setting_value
    setting.setting_value = setting_value
    setting.updated_by = current_user.username

    log_action(
        db,
        current_user.username,
        "update_setting",
        "system_setting",
        setting.id,
        f"更新设置 {setting_key}",
        before_value=str(before),
        after_value=str(setting_value),
    )
    db.commit()
    db.refresh(setting)
    return setting
