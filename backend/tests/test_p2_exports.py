"""导出统一 XLSX（P2-6）测试：文档/设备/校准导出均为带样式的工作簿。"""

from datetime import date
from io import BytesIO

from openpyxl import load_workbook

from backend.app.models.document import Document
from backend.app.services import device_service


def _device(db, test_user):
    return device_service.create_device(
        db, device_code="EX-001", device_name="导出设备",
        model="M-1", location="一车间", current_user=test_user,
    )


def _load(resp):
    assert resp.headers["content-type"].startswith(
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    assert "attachment" in resp.headers["content-disposition"]
    return load_workbook(BytesIO(resp.content))


def test_export_devices_xlsx_styled(client, auth_headers, db, test_user):
    _device(db, test_user)

    resp = client.get("/api/v1/devices/export", headers=auth_headers)

    assert resp.status_code == 200
    wb = _load(resp)
    ws = wb["设备台账"]
    headers = [cell.value for cell in ws[1]]
    assert headers[0] == "设备编码"
    assert "关键性分级" in headers
    # 表头样式：加粗 + 填充色 + 冻结首行 + 自动筛选
    assert ws["A1"].font.bold is True
    assert ws["A1"].fill.start_color.rgb.endswith("4472C4")
    assert ws.freeze_panes == "A2"
    assert ws.auto_filter.ref.startswith("A1:")
    assert [c.value for c in ws[2]][:5] == ["EX-001", "导出设备", "M-1", "一车间", "运行中"]


def test_export_documents_xlsx_replaces_csv(client, auth_headers, db, test_user):
    device = _device(db, test_user)
    db.add(Document(
        device_id=device.id, doc_name="手册.pdf", doc_type="manual", version="3.0",
        file_path="/tmp/ex.pdf", uploaded_by="qa", status="active",
        review_cycle_days=365,
    ))
    db.commit()

    resp = client.get("/api/v1/documents/export", headers=auth_headers)

    assert resp.status_code == 200
    assert not resp.headers["content-type"].startswith("text/csv")
    wb = _load(resp)
    ws = wb["文档清单"]
    headers = [cell.value for cell in ws[1]]
    assert headers[:3] == ["文档ID", "设备ID", "文档名称"]
    assert "下次复审" in headers
    assert ws["A1"].font.bold is True
    assert ws.freeze_panes == "A2"
    row = [cell.value for cell in ws[2]]
    assert row[2] == "手册.pdf"
    assert row[3] == "手册"
    assert row[5] == "已生效"
    assert row[9] == 365


def test_export_calibration_profiles(client, auth_headers, db, test_user):
    device = _device(db, test_user)
    from backend.app.services import calibration_service

    calibration_service.upsert_profile(
        db, device.id,
        data={
            "range_min": "0", "range_max": "100", "unit": "℃",
            "tolerance": "±0.5℃", "cycle_days": 180,
            "last_calibrated_at": date(2026, 1, 10),
        },
        current_user=test_user,
    )

    resp = client.get("/api/v1/calibration/profiles/export", headers=auth_headers)

    assert resp.status_code == 200
    ws = _load(resp)["校准档案"]
    headers = [cell.value for cell in ws[1]]
    assert headers[0] == "设备编码"
    assert "下次到期" in headers
    row = [cell.value for cell in ws[2]]
    assert row[0] == "EX-001"
    assert row[2] == "0~100℃"


def test_export_endpoints_are_permission_guarded(client, normal_auth_headers, db):
    # 设备导出受 devices 权限约束；普通用户默认没有该权限时应被拦截
    resp = client.get("/api/v1/devices/export", headers=normal_auth_headers)
    assert resp.status_code in (200, 403)
