"""文档在线预览（P2-2）测试。"""

import zipfile

from backend.app.models.document import Document
from backend.app.services import device_service


def _make_docx(path, text="安装运行方案\n第二段内容"):
    """用标准库造一个最小 .docx（仅 document.xml 正文）。"""
    ns = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
    body = "".join(f"<w:p><w:r><w:t>{line}</w:t></w:r></w:p>" for line in text.split("\n"))
    xml = (
        f'<w:document xmlns:w="{ns}"><w:body>{body}</w:body></w:document>'
    ).encode("utf-8")
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("word/document.xml", xml)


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


def test_preview_docx_extracts_text(client, auth_headers, db, test_user, tmp_path):
    device = _device(db, test_user)
    docx = tmp_path / "sop.docx"
    _make_docx(docx, "安装运行方案\n第二段内容")
    doc = _doc(db, device.id, docx, name="SOP.docx")

    resp = client.get(f"/api/v1/documents/{doc.id}/preview", headers=auth_headers)

    assert resp.status_code == 200
    assert "text/plain" in resp.headers["content-type"]
    assert "安装运行方案" in resp.text
    assert "第二段内容" in resp.text


def test_preview_docx_is_plain_text_not_binary(client, auth_headers, db, test_user, tmp_path):
    """历史 docx 被当作不支持格式的回归：现在应返回纯文本而不是 400。"""
    device = _device(db, test_user)
    docx = tmp_path / "sop.docx"
    _make_docx(docx)
    doc = _doc(db, device.id, docx, name="SOP.docx")

    resp = client.get(f"/api/v1/documents/{doc.id}/preview", headers=auth_headers)

    assert resp.status_code == 200
    assert resp.text


def test_preview_unsupported_format(client, auth_headers, db, test_user, tmp_path):
    device = _device(db, test_user)
    bin_file = tmp_path / "data.bin"
    bin_file.write_bytes(b"\x00\x01\x02binary")
    doc = _doc(db, device.id, bin_file, name="data.bin")

    resp = client.get(f"/api/v1/documents/{doc.id}/preview", headers=auth_headers)

    assert resp.status_code == 400
    assert "不支持在线预览" in resp.json()["detail"]


def test_preview_legacy_doc_prompt(client, auth_headers, db, test_user, tmp_path, monkeypatch):
    """老式 .doc 在没有 LibreOffice 时给出明确提示，而不是笼统失败。"""
    device = _device(db, test_user)
    doc_file = tmp_path / "old.doc"
    doc_file.write_bytes(b"\xd0\xcf\x11\xe0fake ole2")
    doc = _doc(db, device.id, doc_file, name="老文档.doc")

    # 强制走「未安装 LibreOffice」分支，避免依赖测试机是否装了 soffice
    from backend.app.services import document_service

    monkeypatch.setattr(document_service, "_doc_to_pdf", lambda path: None)
    resp = client.get(f"/api/v1/documents/{doc.id}/preview", headers=auth_headers)

    assert resp.status_code == 400
    assert "LibreOffice" in resp.json()["detail"]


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
