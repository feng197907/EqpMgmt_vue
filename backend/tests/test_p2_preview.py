"""文档在线预览（P2-2）测试。"""

from backend.app.models.document import Document
from backend.app.services import device_service


def _device(db, test_user, code="PV-001"):
    return device_service.create_device(
        db, device_code=code, device_name="预览主机", current_user=test_user,
    )


def _doc(db, device_id, path, *, name, status="active", uploader="admin_test"):
    doc = Document(
        device_id=device_id,
        doc_name=name,
        doc_type="manual",
        version="1.0",
        file_path=str(path),
        uploaded_by=uploader,
        status=status,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return doc


def test_preview_pdf_inline_and_no_download_count(client, auth_headers, db, test_user, tmp_path):
    device = _device(db, test_user)
    pdf = tmp_path / "manual.pdf"
    pdf.write_bytes(b"%PDF-1.4\n%fake pdf body")
    doc = _doc(db, device.id, pdf, name="操作手册.pdf")

    resp = client.get(f"/api/v1/documents/{doc.id}/preview", headers=auth_headers)

    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("application/pdf")
    assert resp.headers["content-disposition"].startswith("inline")
    assert resp.content.startswith(b"%PDF")
    db.refresh(doc)
    assert (doc.download_count or 0) == 0


def test_preview_image(client, auth_headers, db, test_user, tmp_path):
    device = _device(db, test_user)
    image = tmp_path / "plate.png"
    image.write_bytes(b"\x89PNG\r\n\x1a\nfake")
    doc = _doc(db, device.id, image, name="铭牌照片")

    resp = client.get(f"/api/v1/documents/{doc.id}/preview", headers=auth_headers)

    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("image/png")


def test_preview_text(client, auth_headers, db, test_user, tmp_path):
    device = _device(db, test_user)
    note = tmp_path / "note.md"
    note.write_text("# 操作规程\n第一步…", encoding="utf-8")
    doc = _doc(db, device.id, note, name="操作规程")

    resp = client.get(f"/api/v1/documents/{doc.id}/preview", headers=auth_headers)

    assert resp.status_code == 200
    assert "text/plain" in resp.headers["content-type"]


def test_preview_unsupported_format(client, auth_headers, db, test_user, tmp_path):
    device = _device(db, test_user)
    docx = tmp_path / "sop.docx"
    docx.write_bytes(b"PK\x03\x04fake")
    doc = _doc(db, device.id, docx, name="SOP.docx")

    resp = client.get(f"/api/v1/documents/{doc.id}/preview", headers=auth_headers)

    assert resp.status_code == 400
    assert "不支持在线预览" in resp.json()["detail"]


def test_preview_draft_requires_owner(client, normal_auth_headers, db, test_user, tmp_path):
    device = _device(db, test_user)
    pdf = tmp_path / "draft.pdf"
    pdf.write_bytes(b"%PDF-1.4")
    doc = _doc(db, device.id, pdf, name="草稿.pdf", status="draft", uploader="someone_else")

    resp = client.get(f"/api/v1/documents/{doc.id}/preview", headers=normal_auth_headers)

    assert resp.status_code == 403
    assert "草稿" in resp.json()["detail"]


def test_preview_missing_file(client, auth_headers, db, test_user, tmp_path):
    device = _device(db, test_user)
    doc = _doc(db, device.id, tmp_path / "gone.pdf", name="已删除.pdf")

    resp = client.get(f"/api/v1/documents/{doc.id}/preview", headers=auth_headers)

    assert resp.status_code == 404
    assert "文件不存在" in resp.json()["detail"]
