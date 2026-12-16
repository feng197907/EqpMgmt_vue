"""文档归档范围与删除权限回归测试。

- 审批通过一份文档时，只归档「同名文档」的旧生效版本；
  同设备、同类型但不同名称的文档互不影响。
- 上传同名文件时才把它视为同一文档的新版本并入版本历史。
- 已生效文档允许管理员删除（软删除），后端不限制状态。
"""

from backend.app.models.approval import ApprovalRequest
from backend.app.models.document import Document
from backend.app.services import approval_service, device_service, document_service


def _device(db, test_user):
    return device_service.create_device(
        db, device_code="DOC-ARCH-001", device_name="文档归档测试设备",
        current_user=test_user,
    )


def _upload(client, auth_headers, device_id, filename, content=b"v1"):
    resp = client.post(
        "/api/v1/documents/upload",
        headers=auth_headers,
        data={
            "device_id": str(device_id),
            "doc_type": "manual",
            "version": "1.0",
        },
        files={"file": (filename, content, "text/plain")},
    )
    assert resp.status_code == 200, resp.text
    return resp.json()


def _submit_and_approve(db, test_user, doc_id):
    result = document_service.submit_document(db, doc_id, current_user=test_user)
    assert result["status"] == "pending"
    req = (
        db.query(ApprovalRequest)
        .filter(ApprovalRequest.doc_id == doc_id, ApprovalRequest.status == "pending")
        .order_by(ApprovalRequest.id.desc())
        .first()
    )
    assert req is not None
    approval_service.approve_request(db, req.id, current_user=test_user)
    db.expire_all()


def test_approve_does_not_archive_different_named_document(client, auth_headers, db, test_user):
    device = _device(db, test_user)
    doc_a = _upload(client, auth_headers, device.id, "安装运行方案.txt", b"A")
    doc_b = _upload(client, auth_headers, device.id, "面试学习手册.txt", b"B")

    _submit_and_approve(db, test_user, doc_a["id"])
    _submit_and_approve(db, test_user, doc_b["id"])

    db.expire_all()
    a = db.get(Document, doc_a["id"])
    b = db.get(Document, doc_b["id"])
    assert a.status == "active"
    assert b.status == "active"


def test_approve_archives_previous_version_of_same_document_name(client, auth_headers, db, test_user):
    device = _device(db, test_user)
    v1 = _upload(client, auth_headers, device.id, "安装运行方案.txt", b"v1")
    _submit_and_approve(db, test_user, v1["id"])

    v2 = _upload(client, auth_headers, device.id, "安装运行方案.txt", b"v2")
    # 同名上传才写入版本快照，且不归档其他名称文档
    assert db.query(Document).filter(Document.doc_name == "安装运行方案.txt").count() == 2
    _submit_and_approve(db, test_user, v2["id"])

    db.expire_all()
    old = db.get(Document, v1["id"])
    new = db.get(Document, v2["id"])
    assert old.status == "archived"
    assert new.status == "active"


def test_upload_different_name_does_not_touch_other_document_lineage(client, auth_headers, db, test_user):
    device = _device(db, test_user)
    first = _upload(client, auth_headers, device.id, "文档A.txt", b"A")
    second = _upload(client, auth_headers, device.id, "文档B.txt", b"B")

    db.expire_all()
    other = db.get(Document, first["id"])
    # 不同名称上传不会把旧文档标记为归档，也不会写入其版本快照
    assert other.status == "draft"
    from backend.app.models.document import DocumentVersion
    # 自身会有一条当前版本快照；不同名称上传不会给旧文档追加历史快照
    assert db.query(DocumentVersion).filter(DocumentVersion.document_id == first["id"]).count() == 1
    assert db.get(Document, second["id"]).status == "draft"


def test_admin_can_delete_active_document(client, auth_headers, db, test_user):
    device = _device(db, test_user)
    doc = _upload(client, auth_headers, device.id, "已生效文档.txt", b"content")
    _submit_and_approve(db, test_user, doc["id"])

    resp = client.delete(f"/api/v1/documents/{doc['id']}", headers=auth_headers)
    assert resp.status_code == 200, resp.text

    db.expire_all()
    deleted = db.get(Document, doc["id"])
    assert deleted.is_deleted is True


def test_non_admin_cannot_delete_document(client, auth_headers, normal_auth_headers, db, test_user):
    """设备工程师（user 账号同角色）调用删除接口必须被拒绝。"""
    device = _device(db, test_user)
    doc = _upload(client, auth_headers, device.id, "仅管理员可删.txt", b"content")
    _submit_and_approve(db, test_user, doc["id"])

    resp = client.delete(f"/api/v1/documents/{doc['id']}", headers=normal_auth_headers)
    assert resp.status_code == 403, resp.text
    assert "管理员权限" in resp.json()["detail"]

    db.expire_all()
    assert db.get(Document, doc["id"]).is_deleted is False


def test_repair_restores_latest_misarchived_document_only(db, test_user):
    device = _device(db, test_user)

    # 同一名称两条误归档记录：只恢复最新的一条
    old = Document(
        device_id=device.id, doc_type="manual", doc_name="方案.doc",
        version="1.0", file_path="a.doc", uploaded_by="admin_test",
        status="archived",
    )
    new = Document(
        device_id=device.id, doc_type="manual", doc_name="方案.doc",
        version="1.1", file_path="b.doc", uploaded_by="admin_test",
        status="archived",
    )
    # 另一名称已有正常生效版本，不应被恢复
    unrelated_old = Document(
        device_id=device.id, doc_type="manual", doc_name="手册.doc",
        version="1.0", file_path="c.doc", uploaded_by="admin_test",
        status="archived",
    )
    unrelated_active = Document(
        device_id=device.id, doc_type="manual", doc_name="手册.doc",
        version="2.0", file_path="d.doc", uploaded_by="admin_test",
        status="active",
    )
    db.add_all([old, unrelated_old, new, unrelated_active])
    db.commit()

    restored = document_service.repair_misarchived_documents(db)
    assert restored == 1

    db.expire_all()
    assert db.get(Document, old.id).status == "archived"
    assert db.get(Document, new.id).status == "active"
    assert db.get(Document, unrelated_old.id).status == "archived"
    assert db.get(Document, unrelated_active.id).status == "active"

    # 幂等：再次执行不再变化
    assert document_service.repair_misarchived_documents(db) == 0
