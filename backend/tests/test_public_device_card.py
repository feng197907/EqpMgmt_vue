"""设备二维码扫码展示页的公开接口测试。

验证：免登录可访问、仅返回铭牌白名单字段、设备不存在返回 404、
软删除设备不可见。
"""

from datetime import datetime

from backend.app.api.public import PUBLIC_FIELDS
from backend.app.models.device import Device


def _make_device(db, code="DEMO-BAL-009", **overrides):
    data = dict(
        device_code=code,
        device_name="十万分之一电子天平",
        model="Mettler XPR205",
        location="质检中心",
        status="active",
        serial_no="SN123456",
        manufacturer="Mettler Toledo",
        supplier="某供应商",
        is_deleted=False,
        created_at=datetime.utcnow(),
    )
    data.update(overrides)
    device = Device(**data)
    db.add(device)
    db.commit()
    db.refresh(device)
    return device


def test_public_card_without_auth(client, db):
    """免登录即可按编码查询，且只返回白名单字段（含中文状态标签）。"""
    _make_device(db)

    resp = client.get("/api/v1/public/device-card/DEMO-BAL-009")

    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["device_code"] == "DEMO-BAL-009"
    assert data["device_name"] == "十万分之一电子天平"
    assert data["status"] == "active"
    assert data["status_label"] == "运行中"
    # 只暴露白名单字段 + status_label
    allowed = set(PUBLIC_FIELDS) | {"status_label"}
    assert set(data.keys()) <= allowed
    # 确认内部敏感字段没有泄漏
    assert "asset_no" not in data
    assert "owner" not in data


def test_public_card_not_found(client, db):
    resp = client.get("/api/v1/public/device-card/NOT-EXIST")
    assert resp.status_code == 404


def test_public_card_excludes_soft_deleted(client, db):
    """软删除设备对扫码展示不可见。"""
    _make_device(db, code="DELETED-001", is_deleted=True)
    resp = client.get("/api/v1/public/device-card/DELETED-001")
    assert resp.status_code == 404
