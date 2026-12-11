"""主动通知服务（P1-5）。

支持三个通道：企业微信群机器人、钉钉群机器人、SMTP 邮件。
推送内容复用提醒中心的口径（到期维护/校准/复审、待审批、逾期工单、借阅超期、
备件预警），按「已逾期 / 今日到期 / 7 日内 / 30 日内」分桶。

设计要点：
- 无额外依赖：Webhook 用 urllib，邮件用标准库 smtplib。
- 所有配置存在 system_settings，敏感值（Webhook、SMTP 密码）在接口层脱敏。
- ``dispatch`` 既用于每日定时任务，也用于页面上的「立即推送」。
- 定时任务在 lifespan 中以 asyncio 任务运行，每分钟检查一次是否到了推送时间，
  同一天成功后写 ``notify_last_sent_at``，避免重复打扰。
"""

import asyncio
import json
import logging
import smtplib
import urllib.error
import urllib.request
from datetime import date, datetime
from email.header import Header
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from backend.app.models.user import User
from backend.app.services import dashboard_service, settings_service, work_order_service
from backend.app.services.audit_service import log_action

logger = logging.getLogger(__name__)

CHANNEL_LABELS = {
    "wecom": "企业微信",
    "dingtalk": "钉钉",
    "email": "邮件",
}

# 配置项键名（与 settings_service.DEFAULT_SETTINGS 保持一致）
CONFIG_KEYS = (
    "notify_enabled",
    "notify_wecom_webhook",
    "notify_dingtalk_webhook",
    "notify_email_to",
    "notify_daily_time",
    "notify_last_sent_at",
    "smtp_host",
    "smtp_port",
    "smtp_user",
    "smtp_password",
    "smtp_from",
    "smtp_ssl",
)

# 消息体长度上限（企业微信/钉钉 markdown 限制 4096 字节，留出余量）
MAX_TEXT_LENGTH = 3500
MAX_ITEMS_PER_SECTION = 8


# ── 配置读写 ───────────────────────────────────────────────────────────────


def get_config(db: Session) -> Dict[str, str]:
    settings_service.ensure_default_settings(db)
    return {key: (settings_service.get_setting_value(db, key, "") or "") for key in CONFIG_KEYS}


def channels_configured(config: Dict[str, str]) -> List[str]:
    """返回已配置的通道列表。"""
    channels = []
    if (config.get("notify_wecom_webhook") or "").strip():
        channels.append("wecom")
    if (config.get("notify_dingtalk_webhook") or "").strip():
        channels.append("dingtalk")
    if (config.get("notify_email_to") or "").strip() and (config.get("smtp_host") or "").strip():
        channels.append("email")
    return channels


def mask_config(config: Dict[str, str]) -> Dict[str, str]:
    """脱敏：Webhook 只保留尾部，密码全遮。"""
    masked = dict(config)
    for key in ("notify_wecom_webhook", "notify_dingtalk_webhook"):
        value = masked.get(key) or ""
        masked[key] = f"***{value[-6:]}" if value else ""
    if masked.get("smtp_password"):
        masked["smtp_password"] = "******"
    return masked


# ── 汇总 ───────────────────────────────────────────────────────────────────


def _bucket_of(days_left: int) -> str:
    if days_left < 0:
        return "overdue"
    if days_left == 0:
        return "today"
    if days_left <= 7:
        return "within7"
    return "within30"


def build_digest(db: Session, *, days: int = 30) -> Dict[str, Any]:
    """汇总一次推送所需的全部待办。"""
    reminders = dashboard_service.get_reminders(db, days=days)
    buckets: Dict[str, List[dict]] = {"overdue": [], "today": [], "within7": [], "within30": []}

    entries = []
    type_labels = {
        "preventive": "预防性维护计划",
        "inspection": "定期检查计划",
        "corrective": "故障维修计划",
    }
    for item in reminders.get("maintenance", []):
        entries.append({
            **item,
            "category": "维护计划",
            "title": type_labels.get(item.get("maintenance_type"), "维护计划"),
        })
    for item in reminders.get("calibration", []):
        entries.append({**item, "category": "校准到期", "title": item.get("title") or "校准到期"})
    for item in reminders.get("reviews", []):
        entries.append({
            **item,
            "category": "文档复审",
            "title": item.get("title") or "文档复审",
        })

    for entry in entries:
        buckets[_bucket_of(int(entry.get("days_left") or 0))].append(entry)

    overdue_orders = [
        order for order in work_order_service.list_work_orders(db, include_closed=False)
        if order.get("is_overdue")
    ]

    approvals = reminders.get("approvals", [])
    borrowed = [b for b in reminders.get("borrowed", []) if b.get("severity") == "danger"]
    spare_alerts = reminders.get("spare_alerts", [])

    for name, items in buckets.items():
        items.sort(key=lambda i: (i.get("days_left", 0), i.get("device_code") or ""))

    return {
        "generated_at": datetime.now(),
        "window_days": days,
        "buckets": buckets,
        "due_total": sum(len(items) for items in buckets.values()),
        "approvals": approvals,
        "overdue_work_orders": overdue_orders,
        "borrowed_overdue": borrowed,
        "spare_alerts": spare_alerts,
        "total": (
            sum(len(items) for items in buckets.values())
            + len(approvals) + len(overdue_orders) + len(borrowed) + len(spare_alerts)
        ),
    }


# ── 渲染 ───────────────────────────────────────────────────────────────────


def _fmt_due(entry: dict) -> str:
    days_left = int(entry.get("days_left") or 0)
    if days_left < 0:
        return f"{entry.get('due_date')}（逾期 {abs(days_left)} 天）"
    if days_left == 0:
        return f"{entry.get('due_date')}（今日到期）"
    return f"{entry.get('due_date')}（剩 {days_left} 天）"


def render_markdown(digest: Dict[str, Any]) -> str:
    """企业微信 / 钉钉 markdown 文本。"""
    lines = [f"## 设备管理系统提醒（{digest['generated_at']:%Y-%m-%d}）"]
    if not digest["total"]:
        lines.append("今日无待处理事项。")
        return "\n".join(lines)

    lines.append(f"共 **{digest['total']}** 项待处理")
    sections = (
        ("overdue", "已逾期"),
        ("today", "今日到期"),
        ("within7", "7 日内到期"),
        ("within30", "30 日内到期"),
    )
    for key, label in sections:
        items = digest["buckets"][key]
        if not items:
            continue
        lines.append(f"\n**{label}（{len(items)}）**")
        for entry in items[:MAX_ITEMS_PER_SECTION]:
            title = entry.get("title") or entry.get("category")
            device = entry.get("device_code") or "-"
            lines.append(f"- [{entry.get('category')}] {device} {title} · {_fmt_due(entry)}")
        if len(items) > MAX_ITEMS_PER_SECTION:
            lines.append(f"- …另有 {len(items) - MAX_ITEMS_PER_SECTION} 项，请登录系统查看")

    if digest["approvals"]:
        lines.append(f"\n**待审批（{len(digest['approvals'])}）**")
        for item in digest["approvals"][:MAX_ITEMS_PER_SECTION]:
            lines.append(f"- {item.get('doc_name') or '审批任务'} · "
                         f"提交人 {item.get('created_by') or '-'}")
        if len(digest["approvals"]) > MAX_ITEMS_PER_SECTION:
            lines.append(f"- …另有 {len(digest['approvals']) - MAX_ITEMS_PER_SECTION} 项")

    if digest["overdue_work_orders"]:
        lines.append(f"\n**逾期工单（{len(digest['overdue_work_orders'])}）**")
        for order in digest["overdue_work_orders"][:MAX_ITEMS_PER_SECTION]:
            lines.append(
                f"- #{order['id']} {order.get('device_code') or '-'} {order.get('title')} · "
                f"截止 {order.get('due_date') or '-'}"
            )

    if digest["borrowed_overdue"]:
        lines.append(f"\n**借阅超期（{len(digest['borrowed_overdue'])}）**")
        for item in digest["borrowed_overdue"][:MAX_ITEMS_PER_SECTION]:
            lines.append(
                f"- {item.get('doc_name') or '文档'} · 借阅人 {item.get('borrower') or '-'}"
                f" · 应还 {item.get('expected_return_date') or '-'}"
            )

    if digest["spare_alerts"]:
        lines.append(f"\n**备件预警（{len(digest['spare_alerts'])}）**")
        for item in digest["spare_alerts"][:MAX_ITEMS_PER_SECTION]:
            lines.append(
                f"- 备件#{item.get('spare_part_id')} {item.get('alert_type') or ''}"
                f" · 当前库存 {item.get('current_stock', '-')}（阈值 {item.get('threshold', '-')}）"
            )

    text = "\n".join(lines)
    if len(text) > MAX_TEXT_LENGTH:
        text = text[:MAX_TEXT_LENGTH] + "\n…（内容过长已截断，请登录系统查看完整清单）"
    return text


def render_html(digest: Dict[str, Any]) -> str:
    """邮件 HTML 正文（与 markdown 内容一致，简单表格排版）。"""
    rows = []
    for key, label in (("overdue", "已逾期"), ("today", "今日到期"),
                       ("within7", "7 日内到期"), ("within30", "30 日内到期")):
        for entry in digest["buckets"][key]:
            rows.append(
                "<tr>"
                f"<td>{label}</td>"
                f"<td>{entry.get('category', '')}</td>"
                f"<td>{entry.get('device_code') or '-'}</td>"
                f"<td>{entry.get('title') or ''}</td>"
                f"<td>{_fmt_due(entry)}</td>"
                "</tr>"
            )

    body_rows = "".join(rows) or "<tr><td colspan='5'>今日无到期事项</td></tr>"
    return f"""<html><body style="font-family:-apple-system,Segoe UI,Helvetica,Arial,sans-serif;">
<h2>设备管理系统提醒（{digest['generated_at']:%Y-%m-%d}）</h2>
<p>共 <strong>{digest['total']}</strong> 项待处理：
到期事项 {digest['due_total']} 项、待审批 {len(digest['approvals'])} 项、
逾期工单 {len(digest['overdue_work_orders'])} 项、借阅超期 {len(digest['borrowed_overdue'])} 项、
备件预警 {len(digest['spare_alerts'])} 项。</p>
<table border="1" cellspacing="0" cellpadding="6" style="border-collapse:collapse;font-size:13px;">
<thead><tr><th>状态</th><th>类别</th><th>设备</th><th>事项</th><th>到期</th></tr></thead>
<tbody>{body_rows}</tbody></table>
<p style="color:#888;font-size:12px;">本邮件由设备管理系统自动发送，请勿直接回复。</p>
</body></html>"""


# ── 通道发送 ───────────────────────────────────────────────────────────────


def _post_json(url: str, payload: dict, timeout: int = 10) -> dict:
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        url, data=data, method="POST",
        headers={"Content-Type": "application/json; charset=utf-8"},
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read().decode("utf-8", "ignore")
    except urllib.error.HTTPError as exc:
        return {"ok": False, "detail": f"HTTP {exc.code}"}
    except Exception as exc:  # noqa: BLE001 - 网络异常统一收口
        return {"ok": False, "detail": f"{type(exc).__name__}: {exc}"}

    try:
        parsed = json.loads(raw) if raw else {}
    except ValueError:
        return {"ok": True, "detail": raw[:200]}

    errcode = parsed.get("errcode", parsed.get("code", 0))
    if errcode not in (0, None):
        return {"ok": False, "detail": f"{parsed.get('errmsg') or parsed.get('message') or parsed}"}
    return {"ok": True, "detail": "已发送"}


def send_wecom(webhook: str, text: str) -> dict:
    return _post_json(webhook, {"msgtype": "markdown", "markdown": {"content": text}})


def send_dingtalk(webhook: str, text: str) -> dict:
    return _post_json(webhook, {
        "msgtype": "markdown",
        "markdown": {"title": "设备管理系统提醒", "text": text},
    })


def send_email(config: Dict[str, str], subject: str, text: str, html: str) -> dict:
    host = (config.get("smtp_host") or "").strip()
    if not host:
        return {"ok": False, "detail": "未配置 SMTP 服务器"}
    recipients = [
        addr.strip() for addr in (config.get("notify_email_to") or "").split(",") if addr.strip()
    ]
    if not recipients:
        return {"ok": False, "detail": "未配置收件人"}

    try:
        port = int((config.get("smtp_port") or "465").strip() or 465)
    except ValueError:
        port = 465
    user = (config.get("smtp_user") or "").strip()
    password = config.get("smtp_password") or ""
    sender = (config.get("smtp_from") or user or "").strip()
    use_ssl = (config.get("smtp_ssl") or "true").lower() != "false"

    message = MIMEMultipart("alternative")
    message["Subject"] = Header(subject, "utf-8")
    message["From"] = sender
    message["To"] = ", ".join(recipients)
    message.attach(MIMEText(text, "plain", "utf-8"))
    message.attach(MIMEText(html, "html", "utf-8"))

    try:
        if use_ssl:
            server = smtplib.SMTP_SSL(host, port, timeout=15)
        else:
            server = smtplib.SMTP(host, port, timeout=15)
            server.ehlo()
            try:
                server.starttls()
                server.ehlo()
            except smtplib.SMTPException:
                pass
        if user:
            server.login(user, password)
        server.sendmail(sender, recipients, message.as_string())
        server.quit()
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "detail": f"{type(exc).__name__}: {exc}"}
    return {"ok": True, "detail": f"已发送至 {len(recipients)} 个收件人"}


# ── 统一调度 ───────────────────────────────────────────────────────────────


def dispatch(
    db: Session,
    *,
    channels: Optional[List[str]] = None,
    current_user: Optional[User] = None,
    force: bool = False,
) -> Dict[str, Any]:
    """推送一次提醒汇总。

    ``force=False`` 时若总数为 0 则跳过（避免「无待办」也打扰）；
    手动推送传 ``force=True`` 便于验证通道连通性。
    """
    config = get_config(db)
    configured = channels_configured(config)
    targets = [c for c in (channels or configured) if c in configured]

    digest = build_digest(db)
    text = render_markdown(digest)
    results: List[dict] = []

    if not targets:
        return {
            "sent": False,
            "total": digest["total"],
            "generated_at": digest["generated_at"],
            "message": "未配置任何通知通道",
            "channels": [],
            "preview": text,
        }
    if not digest["total"] and not force:
        return {
            "sent": False,
            "total": 0,
            "generated_at": digest["generated_at"],
            "message": "今日无待处理事项，已跳过推送",
            "channels": [],
            "preview": text,
        }

    for channel in targets:
        label = CHANNEL_LABELS.get(channel, channel)
        if channel == "wecom":
            outcome = send_wecom(config["notify_wecom_webhook"], text)
        elif channel == "dingtalk":
            outcome = send_dingtalk(config["notify_dingtalk_webhook"], text)
        else:
            outcome = send_email(
                config,
                f"设备管理系统提醒 {digest['generated_at']:%Y-%m-%d}（{digest['total']} 项）",
                text,
                render_html(digest),
            )
        results.append({"channel": channel, "label": label, **outcome})
        logger.info("通知通道 %s 推送结果: %s", channel, outcome.get("ok"))

    success = any(r["ok"] for r in results)
    if success:
        settings_service.update_setting(
            db, "notify_last_sent_at",
            setting_value=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            current_user=current_user or _system_user(db),
        )
    log_action(
        db,
        (current_user.username if current_user else "system"),
        "send_notification", "system_setting", None,
        f"推送提醒汇总（{digest['total']} 项）",
        after_value="; ".join(f"{r['channel']}={'ok' if r['ok'] else r['detail']}" for r in results),
    )
    db.commit()

    return {
        "sent": success,
        "total": digest["total"],
        "generated_at": digest["generated_at"],
        "message": "推送完成" if success else "推送失败，请检查通道配置",
        "channels": results,
        "preview": text,
    }


def _system_user(db: Session) -> Optional[User]:
    """定时任务没有登录用户，借用任意管理员作为审计主体。"""
    return (
        db.query(User)
        .filter(User.role == "admin")
        .order_by(User.id)
        .first()
    )


# ── 每日定时任务 ───────────────────────────────────────────────────────────


def _parse_daily_time(value: str) -> tuple:
    try:
        hour_text, minute_text = (value or "08:30").split(":")
        hour, minute = int(hour_text), int(minute_text)
        if 0 <= hour <= 23 and 0 <= minute <= 59:
            return hour, minute
    except (ValueError, AttributeError):
        pass
    return 8, 30


def should_send_now(db: Session, *, now: Optional[datetime] = None) -> bool:
    """判断此刻是否需要推送（已开启 + 到点 + 当天未发过）。"""
    config = get_config(db)
    if (config.get("notify_enabled") or "false").lower() != "true":
        return False
    if not channels_configured(config):
        return False
    now = now or datetime.now()
    hour, minute = _parse_daily_time(config.get("notify_daily_time") or "08:30")
    if (now.hour, now.minute) < (hour, minute):
        return False
    last = config.get("notify_last_sent_at") or ""
    try:
        last_date = date.fromisoformat(last[:10])
    except (ValueError, TypeError):
        last_date = None
    return last_date != now.date()


async def scheduler_loop(interval_seconds: int = 60) -> None:
    """后台循环：每分钟检查一次是否到了推送时间。"""
    # 延迟首个检查，避免与启动初始化争抢数据库
    await asyncio.sleep(20)
    while True:
        try:
            from backend.app.db.session import SessionLocal

            with SessionLocal() as db:
                if should_send_now(db):
                    result = dispatch(db)
                    logger.info("每日提醒推送：%s", result.get("message"))
        except asyncio.CancelledError:
            raise
        except Exception:  # noqa: BLE001 - 定时任务不能因异常退出
            logger.exception("每日提醒推送失败")
        await asyncio.sleep(interval_seconds)
