"""主动通知（P1-5）测试：汇总口径、渲染、通道调度与定时判定。"""

from datetime import date, datetime, timedelta

import pytest

from backend.app.models.maintenance import MaintenancePlan
from backend.app.services import device_service, notification_service, settings_service


def _device(db, test_user, code="NT-001", name="灭菌柜"):
    return device_service.create_device(
        db, device_code=code, device_name=name, current_user=test_user,
    )


def _plan(db, test_user, device_id, *, days_left, maintenance_type="preventive"):
    due = (date.today() + timedelta(days=days_left)).isoformat()
    plan = MaintenancePlan(
        device_id=device_id,
        maintenance_type=maintenance_type,
        interval_days=30,
        next_due_date=due,
        created_by=test_user.username,
        is_active=True,
        is_closed=False,
    )
    db.add(plan)
    db.commit()
    return plan


def _set(db, test_user, key, value):
    settings_service.update_setting(db, key, setting_value=value, current_user=test_user)


def test_channels_configured_and_masking(db, test_user):
    webhook = "https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=abcdef123456"
    _set(db, test_user, "notify_wecom_webhook", webhook)
    _set(db, test_user, "smtp_password", "s3cret-pass")
    _set(db, test_user, "notify_email_to", "qa@example.com")
    _set(db, test_user, "smtp_host", "smtp.example.com")

    config = notification_service.get_config(db)
    assert notification_service.channels_configured(config) == ["wecom", "email"]

    masked = notification_service.mask_config(config)
    assert masked["notify_wecom_webhook"].endswith("123456")
    assert masked["notify_wecom_webhook"].startswith("***")
    assert masked["smtp_password"] == "******"
    # 原配置不被脱敏逻辑改写
    assert config["smtp_password"] == "s3cret-pass"


def test_digest_buckets(db, test_user):
    device = _device(db, test_user)
    _plan(db, test_user, device.id, days_left=-3)
    _plan(db, test_user, device.id, days_left=0)
    _plan(db, test_user, device.id, days_left=5)
    _plan(db, test_user, device.id, days_left=20, maintenance_type="inspection")

    digest = notification_service.build_digest(db, days=30)

    assert [e["days_left"] for e in digest["buckets"]["overdue"]] == [-3]
    assert [e["days_left"] for e in digest["buckets"]["today"]] == [0]
    assert [e["days_left"] for e in digest["buckets"]["within7"]] == [5]
    # 维护计划只在 7 天内进入提醒，20 天的巡检计划不在其中
    assert digest["buckets"]["within30"] == []
    assert digest["due_total"] == 3
    assert digest["total"] >= 3


def test_digest_includes_overdue_work_order(db, test_user):
    device = _device(db, test_user)
    from backend.app.services import work_order_service

    order = work_order_service.create_work_order(
        db, device_id=device.id, title="逾期巡检",
        due_date=(date.today() - timedelta(days=2)).isoformat(),
        current_user=test_user,
    )
    assert order["is_overdue"] is True

    digest = notification_service.build_digest(db)
    assert [o["id"] for o in digest["overdue_work_orders"]] == [order["id"]]
    assert f"#{order['id']} {device.device_code} 逾期巡检" in notification_service.render_markdown(digest)


def test_render_markdown_structure(db, test_user):
    device = _device(db, test_user)
    _plan(db, test_user, device.id, days_left=-1)

    digest = notification_service.build_digest(db)
    text = notification_service.render_markdown(digest)

    assert text.startswith("## 设备管理系统提醒（")
    assert "**已逾期（1）**" in text
    assert "NT-001" in text
    assert "逾期 1 天" in text
    assert "预防性维护计划" in text


def test_render_markdown_empty_state(db, test_user):
    digest = notification_service.build_digest(db)
    digest["total"] = 0
    assert "今日无待处理事项。" in notification_service.render_markdown(digest)


def test_dispatch_skips_when_no_channel(db, test_user):
    _plan(db, test_user, _device(db, test_user).id, days_left=1)

    result = notification_service.dispatch(db, current_user=test_user)

    assert result["sent"] is False
    assert "未配置任何通知通道" in result["message"]
    assert result["total"] >= 1
    assert "设备管理系统提醒" in result["preview"]


def test_dispatch_sends_and_records_last_sent(db, test_user, monkeypatch):
    _set(db, test_user, "notify_wecom_webhook", "https://example.com/webhook")
    sent = {}

    def fake_send(webhook, text):
        sent["webhook"] = webhook
        sent["text"] = text
        return {"ok": True, "detail": "已发送"}

    monkeypatch.setattr(notification_service, "send_wecom", fake_send)
    _plan(db, test_user, _device(db, test_user).id, days_left=2)

    result = notification_service.dispatch(db, current_user=test_user)

    assert result["sent"] is True
    assert result["channels"][0] == {"channel": "wecom", "label": "企业微信", "ok": True, "detail": "已发送"}
    assert sent["webhook"] == "https://example.com/webhook"
    assert "NT-001" in sent["text"]
    assert notification_service.get_config(db)["notify_last_sent_at"].startswith(
        datetime.now().strftime("%Y-%m-%d")
    )


def test_dispatch_failure_reports_detail(db, test_user, monkeypatch):
    _set(db, test_user, "notify_wecom_webhook", "https://example.com/webhook")
    monkeypatch.setattr(
        notification_service, "send_wecom",
        lambda url, text: {"ok": False, "detail": "invalid webhook"},
    )

    result = notification_service.dispatch(db, current_user=test_user, force=True)

    assert result["sent"] is False
    assert "推送失败" in result["message"]
    assert result["channels"][0]["detail"] == "invalid webhook"
    assert notification_service.get_config(db)["notify_last_sent_at"] == ""


def test_should_send_now_conditions(db, test_user):
    assert notification_service.should_send_now(db) is False  # 默认关闭

    _set(db, test_user, "notify_enabled", "true")
    assert notification_service.should_send_now(db) is False  # 没有通道

    _set(db, test_user, "notify_wecom_webhook", "https://example.com/webhook")
    _set(db, test_user, "notify_daily_time", "00:00")
    now = datetime.now()
    assert notification_service.should_send_now(db, now=now) is True

    # 未到设定时间
    _set(db, test_user, "notify_daily_time", "23:59")
    early = now.replace(hour=0, minute=0)
    assert notification_service.should_send_now(db, now=early) is False

    # 当天已推送
    _set(db, test_user, "notify_daily_time", "00:00")
    _set(db, test_user, "notify_last_sent_at", now.strftime("%Y-%m-%d %H:%M:%S"))
    assert notification_service.should_send_now(db, now=now) is False


def test_preview_and_send_api(client, auth_headers, db, test_user):
    device = _device(db, test_user)
    _plan(db, test_user, device.id, days_left=-2)

    resp = client.get("/api/v1/notifications/preview", headers=auth_headers)
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] >= 1
    assert body["counts"]["overdue"] == 1
    assert "设备管理系统提醒" in body["text"]

    # 未配置通道时手动推送应明确报错
    resp = client.post("/api/v1/notifications/send", json={}, headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["sent"] is False

    # 配置里回写脱敏占位值不会覆盖原值
    _set(db, test_user, "notify_wecom_webhook", "https://example.com/hook-abcdef")
    resp = client.put(
        "/api/v1/notifications/config",
        json={"values": {"notify_wecom_webhook": "***abcdef", "notify_enabled": "true"}},
        headers=auth_headers,
    )
    assert resp.status_code == 200
    config = notification_service.get_config(db)
    assert config["notify_wecom_webhook"] == "https://example.com/hook-abcdef"
    assert config["notify_enabled"] == "true"


def test_invalid_daily_time_rejected(client, auth_headers, db):
    resp = client.put(
        "/api/v1/notifications/config",
        json={"values": {"notify_daily_time": "25:99"}},
        headers=auth_headers,
    )
    assert resp.status_code == 400
    assert "HH:MM" in resp.json()["detail"]
