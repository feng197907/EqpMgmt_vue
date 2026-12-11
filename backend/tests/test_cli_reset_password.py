"""命令行密码重置工具测试（唯一管理员忘记密码的兜底通道）。"""

from backend.app.cli.reset_password import (
    generate_safe_password,
    list_admins,
    reset_password,
)
from backend.app.models.user import User
from backend.app.services.auth_service import verify_password


def test_reset_existing_user_and_force_change(db):
    user = User(
        username="admin",
        password="old-hash",
        role="admin",
        status="active",
        must_change_password=False,
    )
    db.add(user)
    db.commit()

    result = reset_password(db, "admin", "NewPass123")

    refreshed = db.query(User).filter(User.username == "admin").one()
    assert result["generated"] is False
    assert result["created"] is False
    assert verify_password("NewPass123", refreshed.password)
    assert verify_password("old-hash", refreshed.password) is False
    assert refreshed.must_change_password is True


def test_reset_generates_policy_compliant_password(db):
    db.add(User(username="admin", password="old-hash", role="admin", status="active"))
    db.commit()

    result = reset_password(db, "admin")

    pwd = result["password"]
    refreshed = db.query(User).filter(User.username == "admin").one()
    assert result["generated"] is True
    assert len(pwd) >= 8
    assert any(c.isupper() for c in pwd)
    assert any(c.islower() for c in pwd)
    assert any(c.isdigit() for c in pwd)
    assert verify_password(pwd, refreshed.password)


def test_reset_missing_user_raises_unless_create(db):
    try:
        reset_password(db, "ghost")
    except ValueError as exc:
        assert "不存在" in str(exc)
    else:
        raise AssertionError("用户不存在时应抛出 ValueError")


def test_create_admin_when_missing(db):
    result = reset_password(db, "ops", create=True)

    created = db.query(User).filter(User.username == "ops").one()
    assert result["created"] is True
    assert created.role == "admin"
    assert created.status == "active"
    assert created.must_change_password is True
    assert verify_password(result["password"], created.password)


def test_reset_reactivates_disabled_account(db):
    db.add(
        User(
            username="admin",
            password="old-hash",
            role="admin",
            status="disabled",
            must_change_password=False,
        )
    )
    db.commit()

    reset_password(db, "admin", "NewPass123")

    refreshed = db.query(User).filter(User.username == "admin").one()
    assert refreshed.status == "active"


def test_list_admins_returns_only_admin_role(db):
    db.add_all([
        User(username="admin", password="x", role="admin", status="active"),
        User(username="worker", password="x", role="equipment_engineer", status="active"),
    ])
    db.commit()

    admins = list_admins(db)

    assert [a["username"] for a in admins] == ["admin"]


def test_generated_password_is_shell_safe():
    pwd = generate_safe_password()
    assert pwd.isalnum()
    assert len(pwd) == 14


def test_weak_password_is_rejected(db):
    db.add(User(username="admin", password="old-hash", role="admin", status="active"))
    db.commit()

    try:
        reset_password(db, "admin", "abc")
    except ValueError as exc:
        assert "密码" in str(exc)
    else:
        raise AssertionError("弱密码应被拒绝")
