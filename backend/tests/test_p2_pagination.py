"""列表分页（P2-1）测试：向后兼容 + 分页信封 + 关键字过滤。"""

from backend.app.models.document import Document
from backend.app.services import device_service


def _seed_devices(db, test_user, count=25):
    for i in range(count):
        device_service.create_device(
            db,
            device_code=f"PG-{i:03d}",
            device_name="分页测试设备" if i % 2 else "高效液相色谱仪",
            current_user=test_user,
        )


def test_device_list_without_page_stays_list(client, auth_headers, db, test_user):
    _seed_devices(db, test_user, 3)

    resp = client.get("/api/v1/devices", headers=auth_headers)

    assert resp.status_code == 200
    body = resp.json()
    assert isinstance(body, list)
    assert len(body) == 3


def test_device_list_pagination(client, auth_headers, db, test_user):
    _seed_devices(db, test_user, 25)

    resp = client.get(
        "/api/v1/devices", params={"page": 2, "page_size": 10}, headers=auth_headers
    )

    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] == 25
    assert body["page"] == 2
    assert body["page_size"] == 10
    assert len(body["items"]) == 10
    # 按编码排序，第 2 页应从 PG-010 开始
    assert body["items"][0]["device_code"] == "PG-010"

    last = client.get(
        "/api/v1/devices", params={"page": 3, "page_size": 10}, headers=auth_headers
    ).json()
    assert len(last["items"]) == 5


def test_device_page_beyond_range_is_empty(client, auth_headers, db, test_user):
    _seed_devices(db, test_user, 3)

    body = client.get(
        "/api/v1/devices", params={"page": 9, "page_size": 10}, headers=auth_headers
    ).json()

    assert body["items"] == []
    assert body["total"] == 3


def test_device_keyword_filter(client, auth_headers, db, test_user):
    _seed_devices(db, test_user, 6)

    body = client.get(
        "/api/v1/devices",
        params={"page": 1, "page_size": 20, "keyword": "色谱"},
        headers=auth_headers,
    ).json()

    assert body["total"] == 3
    assert all("色谱" in item["device_name"] for item in body["items"])


def test_device_inactive_filter_applies_to_total(client, auth_headers, db, test_user):
    device = device_service.create_device(
        db, device_code="PG-OFF", device_name="停用设备", current_user=test_user,
    )
    device_service.update_device(
        db, device.id, status="inactive", current_user=test_user
    )
    _seed_devices(db, test_user, 2)

    active_only = client.get(
        "/api/v1/devices", params={"page": 1, "page_size": 20}, headers=auth_headers
    ).json()
    with_inactive = client.get(
        "/api/v1/devices",
        params={"page": 1, "page_size": 20, "show_inactive": True},
        headers=auth_headers,
    ).json()

    assert active_only["total"] == 2
    assert with_inactive["total"] == 3


def test_document_pagination(client, auth_headers, db, test_user):
    device = device_service.create_device(
        db, device_code="PG-DOC-1", device_name="文档主机", current_user=test_user,
    )
    for i in range(7):
        db.add(Document(
            device_id=device.id,
            doc_name=f"分页文档-{i}.pdf",
            doc_type="manual" if i % 2 else "certificate",
            version="1.0",
            file_path=f"/tmp/pg-{i}.pdf",
            uploaded_by=test_user.username,
            status="active",
        ))
    db.commit()

    body = client.get(
        "/api/v1/documents", params={"page": 1, "page_size": 5}, headers=auth_headers
    ).json()
    assert body["total"] == 7
    assert len(body["items"]) == 5

    filtered = client.get(
        "/api/v1/documents",
        params={"page": 1, "page_size": 20, "doc_type": "manual"},
        headers=auth_headers,
    ).json()
    assert filtered["total"] == 3

    # 不传 page 仍是数组，供设备详情等内部调用
    plain = client.get("/api/v1/documents", headers=auth_headers).json()
    assert isinstance(plain, list) and len(plain) == 7
