"""P1 第一批回归：设备档案、Excel 导入、文档复审、借阅开关、停机字段。"""

from datetime import date, datetime, timedelta
from io import BytesIO

from openpyxl import Workbook

from backend.app.models.device import Device
from backend.app.models.document import Document
from backend.app.models.audit import SystemSetting
from backend.app.models.user import User
from backend.app.services import device_service, document_service, settings_service


def _xlsx(headers, rows) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.append(headers)
    for row in rows:
        ws.append(row)
    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()


def test_device_profile_fields_are_persisted(db, test_user):
    device = device_service.create_device(
        db,
        device_code="EQ-P1-001",
        device_name="液相色谱仪",
        model="1260",
        location="理化室",
        current_user=test_user,
        serial_no="SN-001",
        manufacturer="安捷伦",
        supplier="某供应商",
        asset_no="FA-001",
        department="质量部",
        production_line="制剂车间",
        criticality="a",
        commission_date="2024-01-15",
        warranty_until="2027-01-14",
        owner="张工",
        validation_status="已验证",
    )
    assert device.serial_no == "SN-001"
    assert device.criticality == "a"
    assert device.owner == "张工"

    updated = device_service.update_device(
        db, device.id, owner="李工", current_user=test_user,
    )
    assert updated.owner == "李工"
    assert updated.serial_no == "SN-001"


def test_import_devices_creates_and_upserts(db, test_user):
    device_service.create_device(
        db, device_code="EQ-001", device_name="旧名称", current_user=test_user,
    )

    content = _xlsx(
        ["设备编码", "设备名称", "出厂序列号", "关键性分级", "设备责任人"],
        [
            ["EQ-001", "新名称", "SN-001", "b", "张工"],
            ["EQ-002", "新设备", "SN-002", "A", "李工"],
        ],
    )
    result = device_service.import_devices(db, content, current_user=test_user)

    assert result["created"] == 1
    assert result["updated"] == 1
    assert result["errors"] == []

    old = db.query(Device).filter(Device.device_code == "EQ-001").one()
    assert old.device_name == "新名称"
    assert old.serial_no == "SN-001"
    assert old.criticality == "B"

    new = db.query(Device).filter(Device.device_code == "EQ-002").one()
    assert new.owner == "李工"
    assert new.criticality == "A"


def test_import_devices_skip_mode(db, test_user):
    device_service.create_device(db, device_code="EQ-001", current_user=test_user)
    content = _xlsx(["设备编码", "设备名称"], [["EQ-001", "不应覆盖"], ["EQ-003", "新增"]])

    result = device_service.import_devices(
        db, content, mode="skip", current_user=test_user
    )

    assert result["skipped"] == 1
    assert result["created"] == 1
    # 名称兜底为设备编码；skip 模式不应把它改成“不应覆盖”
    assert db.query(Device).filter(Device.device_code == "EQ-001").one().device_name == "EQ-001"


def test_import_rejects_missing_required_column(db, test_user):
    content = _xlsx(["设备名称"], [["只有名称"]])
    try:
        device_service.import_devices(db, content, current_user=test_user)
    except ValueError as exc:
        assert "设备编码" in str(exc)
    else:
        raise AssertionError("缺少设备编码列时应报错")


def test_review_document_rolls_next_review_date(db, test_user):
    doc = Document(
        device_id=1,
        doc_type="sop",
        doc_name="SOP-001.pdf",
        version="1.0",
        file_path="uploads/x.pdf",
        uploaded_by=test_user.username,
        status="active",
        review_cycle_days=365,
        next_review_date=date.today() - timedelta(days=10),
    )
    db.add(doc)
    db.commit()

    reviewed = document_service.review_document(
        db, doc.id, remark="内容无变更", current_user=test_user,
    )

    assert reviewed.last_review_by == test_user.username
    assert reviewed.last_review_at is not None
    assert reviewed.next_review_date == date.today() + timedelta(days=365)


def test_borrowing_disabled_blocks_new_borrow(client, db, auth_headers):
    settings_service.ensure_default_settings(db)
    db.query(SystemSetting).filter(
        SystemSetting.setting_key == "borrowing_enabled"
    ).update({"setting_value": "false"})
    db.commit()

    response = client.post(
        "/api/v1/borrowing/",
        json={"doc_id": 1, "borrower": "测试"},
        headers=auth_headers,
    )

    assert response.status_code == 403
    assert "借阅功能已关闭" in response.json()["detail"]


def test_repair_record_rejects_invalid_downtime(db, test_user):
    device = device_service.create_device(
        db, device_code="EQ-004", current_user=test_user,
    )
    from backend.app.services import maintenance_service

    try:
        maintenance_service.create_repair_record(
            db,
            device.id,
            content="泵故障",
            result="fixed",
            downtime_start=datetime(2026, 1, 2, 10, 0),
            downtime_end=datetime(2026, 1, 2, 9, 0),
            current_user=test_user,
        )
    except ValueError as exc:
        assert "恢复时间" in str(exc)
    else:
        raise AssertionError("恢复时间早于停机时间时应报错")
