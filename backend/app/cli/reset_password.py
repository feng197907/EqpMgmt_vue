"""管理员密码重置命令行工具 —— 唯一 admin 忘记密码时的兜底通道。

系统内置的「忘记密码」流程需要另一名管理员登录后在用户管理页处理；
如果唯一的管理员忘记了密码，就没有任何可登录的账号可以完成审批，
形成死锁。本工具绕过 Web 登录，直接在数据库层面重置密码。

宿主机（推荐，二次封装）::

    bash deploy/reset-admin-password.sh
    bash deploy/reset-admin-password.sh --username admin --password 'NewPass123'
    bash deploy/reset-admin-password.sh --list-admins

容器内::

    python -m backend.app.cli.reset_password --username admin

说明：
    - 不指定 ``--password`` 时自动生成 14 位强密码并打印到终端；
    - 重置后 ``must_change_password=True``，下次登录会被强制改密；
    - 所有操作写入审计日志（操作人记为 ``cli``）。
"""

from __future__ import annotations

import argparse
import secrets
import string
import sys
from typing import Optional

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from backend.app.core.security import get_password_hash
from backend.app.db.session import Base, SessionLocal
from backend.app.models.user import User
from backend.app.services.audit_service import log_action

_PASSWORD_LENGTH = 14


def generate_safe_password(length: int = _PASSWORD_LENGTH) -> str:
    """生成满足密码策略且可安全复制粘贴的随机密码。

    只使用字母和数字（不含 ``$``、``!``、``&`` 等 shell 敏感字符），
    仍满足「至少 8 位 + 大写 + 小写 + 数字」的策略要求。
    """
    length = max(length, 8)
    chars = [
        secrets.choice(string.ascii_uppercase),
        secrets.choice(string.ascii_lowercase),
        secrets.choice(string.digits),
    ]
    pool = string.ascii_letters + string.digits
    chars.extend(secrets.choice(pool) for _ in range(length - len(chars)))
    secrets.SystemRandom().shuffle(chars)
    return "".join(chars)


def reset_password(
    db: Session,
    username: str,
    new_password: Optional[str] = None,
    *,
    create: bool = False,
    actor: str = "cli",
) -> dict:
    """重置指定用户的密码（核心逻辑，便于测试）。

    Args:
        db: 数据库会话。
        username: 目标用户名。
        new_password: 新密码；为 ``None`` 时自动生成。
        create: 用户不存在时是否创建为管理员。
        actor: 审计日志中的操作人标识。

    Returns:
        ``{"username", "password", "generated", "created", "role"}``

    Raises:
        ValueError: 用户不存在且未指定 ``create``，或密码不符合策略。
    """
    username = (username or "").strip()
    if not username:
        raise ValueError("用户名不能为空")

    user = db.query(User).filter(User.username == username).first()
    created = False

    if not user:
        if not create:
            raise ValueError(
                f"用户 {username} 不存在。如需新建管理员请追加 --create 参数"
            )
        if not new_password:
            new_password = generate_safe_password()
        user = User(
            username=username,
            password=get_password_hash(new_password),
            role="admin",
            status="active",
            must_change_password=True,
            display_name=username,
        )
        db.add(user)
        db.flush()
        created = True
        log_action(
            db,
            actor,
            "create_admin_cli",
            "user",
            user.id,
            f"命令行创建管理员账号 {username}",
        )
        db.commit()
        return {
            "username": username,
            "password": new_password,
            "generated": True,
            "created": created,
            "role": "admin",
        }

    generated = new_password is None
    if generated:
        new_password = generate_safe_password()

    # get_password_hash 内部会做复杂度校验，不通过会抛中文 ValueError
    user.password = get_password_hash(new_password)
    user.must_change_password = True
    # 账号被误停用时一并恢复，避免重置后仍无法登录
    if user.status != "active":
        user.status = "active"

    log_action(
        db,
        actor,
        "reset_password_cli",
        "user",
        user.id,
        f"命令行重置用户 {username} 的密码",
    )
    db.commit()

    return {
        "username": user.username,
        "password": new_password,
        "generated": generated,
        "created": created,
        "role": user.role,
    }


def list_admins(db: Session) -> list[dict]:
    """列出所有管理员账号，便于确认还有哪些可用入口。"""
    admins = (
        db.query(User)
        .filter(User.role == "admin")
        .order_by(User.id.asc())
        .all()
    )
    return [
        {
            "id": u.id,
            "username": u.username,
            "status": u.status,
            "must_change_password": bool(u.must_change_password),
            "email": u.email,
            "display_name": u.display_name,
        }
        for u in admins
    ]


def _build_session(database_url: Optional[str]) -> Session:
    """创建数据库会话；``database_url`` 为空时使用应用默认配置。"""
    if not database_url:
        return SessionLocal()

    engine = create_engine(
        database_url,
        connect_args={"check_same_thread": False}
        if database_url.startswith("sqlite")
        else {},
    )
    Base.metadata.create_all(bind=engine)
    return sessionmaker(bind=engine, autocommit=False, autoflush=False)()


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="reset_password",
        description="重置用户密码（无需登录，用于唯一管理员忘记密码）",
    )
    parser.add_argument("--username", default="admin", help="目标用户名，默认 admin")
    parser.add_argument("--password", default=None, help="新密码；不填则自动生成强密码")
    parser.add_argument(
        "--create",
        action="store_true",
        help="用户不存在时创建为管理员账号",
    )
    parser.add_argument(
        "--list-admins",
        action="store_true",
        help="只列出所有管理员账号，不做修改",
    )
    parser.add_argument(
        "--database-url",
        default=None,
        help="数据库连接串（默认读取 DATABASE_URL，一般无需指定）",
    )
    args = parser.parse_args(argv)

    db = _build_session(args.database_url)
    try:
        if args.list_admins:
            admins = list_admins(db)
            if not admins:
                print("[!] 当前系统没有任何管理员账号。")
                print("    可执行：python -m backend.app.cli.reset_password --username admin --create")
                return 1
            print(f"当前共有 {len(admins)} 个管理员账号：")
            for a in admins:
                flags = []
                if a["status"] != "active":
                    flags.append(f"状态={a['status']}")
                if a["must_change_password"]:
                    flags.append("待改密")
                print(
                    f"  - {a['username']}"
                    f"（ID={a['id']}，状态={a['status']}"
                    + (f"，{('，'.join(flags))}" if flags else "")
                    + "）"
                )
            return 0

        result = reset_password(
            db,
            args.username,
            args.password,
            create=args.create,
        )
    except ValueError as exc:
        print(f"[错误] {exc}", file=sys.stderr)
        return 1
    finally:
        db.close()

    if result["created"]:
        print(f"[成功] 已创建管理员账号：{result['username']}")
    else:
        print(f"[成功] 已重置用户 {result['username']} 的密码")

    if result["generated"]:
        print("")
        print(f"    新密码：{result['password']}")
        print("")
        print("    请立即复制保存。密码只显示这一次。")
    print("    建议登录后立即在「个人中心」修改为自己的密码。")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
