"""Electronic-signature service — signature recording, verification, and locking.

Implements 21 CFR Part 11 compliance features:
- Each signature is immutable after creation (no delete endpoint).
- The ``(record_type, record_id, sign_meaning)`` tuple acts as a locking
  table to prevent duplicate signatures with the same meaning.
- Password re-verification with 3-strike / 5-minute lockout.
"""

from datetime import datetime, timedelta
from typing import Optional, List, Tuple

from sqlalchemy.orm import Session

from backend.app.models.esign import ElectronicSignature, ESignLockout
from backend.app.models.user import User
from backend.app.services.audit_service import log_action
from backend.app.services.auth_service import verify_password


class SignatureVerificationError(Exception):
    """Raised when signature password verification fails or account is locked."""

    def __init__(self, message: str, remaining_attempts: int = 0, locked: bool = False):
        super().__init__(message)
        self.remaining_attempts = remaining_attempts
        self.locked = locked


# 仅内置 admin 账号在审批时免二次密码；其他账号仍按 21 CFR Part 11 校验。
SIGNATURE_PASSWORD_EXEMPT_USERNAMES = frozenset({"admin"})


def is_signature_password_exempt(user: User) -> bool:
    """Return True when this account may approve without re-entering a password."""
    return (getattr(user, "username", "") or "") in SIGNATURE_PASSWORD_EXEMPT_USERNAMES


def get_lockout_status(db: Session, username: str) -> dict:
    """Return lockout status for a username.

    Automatically clears an expired lockout so the user can retry.
    """
    row = db.query(ESignLockout).filter(ESignLockout.username == username).first()
    if not row:
        return {"locked": False, "remaining_attempts": ESignLockout.MAX_SIGN_ATTEMPTS}
    if row.locked_until and row.locked_until <= datetime.utcnow():
        row.failed_attempts = 0
        row.locked_until = None
        db.commit()
        return {"locked": False, "remaining_attempts": ESignLockout.MAX_SIGN_ATTEMPTS}
    if row.locked_until and row.locked_until > datetime.utcnow():
        return {"locked": True, "remaining_attempts": 0,
                "locked_until": row.locked_until.isoformat()}
    return {"locked": False,
            "remaining_attempts": max(0, ESignLockout.MAX_SIGN_ATTEMPTS - row.failed_attempts)}


def verify_signature_password(db: Session, username: str, password: str) -> None:
    """Verify the signer's password with 3-strike lockout.

    Raises :class:`SignatureVerificationError` on wrong password / lockout.
    On success resets the failure counter.  Caller must pass the *plain*
    password supplied by the client; it is never logged or stored.
    """
    status = get_lockout_status(db, username)
    if status["locked"]:
        raise SignatureVerificationError(
            f"签名账户已锁定，请 {ESignLockout.LOCKOUT_MINUTES} 分钟后重试或联系管理员解锁",
            locked=True,
        )

    user = db.query(User).filter(User.username == username).first()
    if not user or not password or not verify_password(password, user.password):
        row = db.query(ESignLockout).filter(ESignLockout.username == username).first()
        if not row:
            row = ESignLockout(username=username, failed_attempts=0)
            db.add(row)
        row.failed_attempts = (row.failed_attempts or 0) + 1
        remaining = max(0, ESignLockout.MAX_SIGN_ATTEMPTS - row.failed_attempts)
        if row.failed_attempts >= ESignLockout.MAX_SIGN_ATTEMPTS:
            row.locked_until = datetime.utcnow() + timedelta(minutes=ESignLockout.LOCKOUT_MINUTES)
            db.commit()
            raise SignatureVerificationError(
                f"密码连续错误 {ESignLockout.MAX_SIGN_ATTEMPTS} 次，账户锁定 {ESignLockout.LOCKOUT_MINUTES} 分钟",
                locked=True,
            )
        db.commit()
        raise SignatureVerificationError("密码错误，无法签名", remaining_attempts=remaining)

    # Success — clear any prior failures
    row = db.query(ESignLockout).filter(ESignLockout.username == username).first()
    if row and (row.failed_attempts or row.locked_until):
        row.failed_attempts = 0
        row.locked_until = None
        db.commit()


def unlock_signature_account(
    db: Session, username: str, *, admin_password: str, admin_user: User,
) -> None:
    """Unlock a locked signature account after verifying the *admin's* password."""
    if not verify_password(admin_password or "", admin_user.password):
        raise ValueError("管理员密码验证失败，无法解锁")
    row = db.query(ESignLockout).filter(ESignLockout.username == username).first()
    if not row:
        raise ValueError("该账户没有签名锁定记录")
    row.failed_attempts = 0
    row.locked_until = None
    log_action(
        db, admin_user.username, "unlock_esign", "esign_lockout", row.id,
        f"管理员解锁签名账户 {username}",
    )
    db.commit()


def create_signature(
    db: Session,
    *,
    record_type: str,
    record_id: int,
    sign_meaning: str,
    sign_meaning_label: str,
    remark: Optional[str] = None,
    ip_address: Optional[str] = None,
    current_user: User,
) -> ElectronicSignature:
    """Create an electronic signature.

    Raises ``ValueError`` if a non-deleted signature with the same
    ``(record_type, record_id, sign_meaning)`` already exists (lock check).
    """
    # Locking check: prevent duplicate active signatures
    existing = db.query(ElectronicSignature).filter(
        ElectronicSignature.record_type == record_type,
        ElectronicSignature.record_id == record_id,
        ElectronicSignature.sign_meaning == sign_meaning,
        ElectronicSignature.is_deleted == False,
    ).first()
    if existing:
        raise ValueError(
            f"该记录已存在含义为「{sign_meaning}」的签名（"
            f"{record_type}/{record_id}"
        )

    display_name = getattr(current_user, "display_name", None) or current_user.username
    signature = ElectronicSignature(
        record_type=record_type,
        record_id=record_id,
        signed_by=current_user.username,
        signed_by_display=display_name,
        sign_meaning=sign_meaning,
        sign_meaning_label=sign_meaning_label,
        ip_address=ip_address,
        remark=remark,
    )
    db.add(signature)
    db.flush()

    log_action(
        db,
        current_user.username,
        "create_signature",
        "electronic_signature",
        signature.id,
        f"签名 {sign_meaning_label} ({sign_meaning}) on {record_type}/{record_id}",
        ip_address=ip_address,
    )
    db.commit()
    db.refresh(signature)
    return signature


def list_signatures(
    db: Session,
    *,
    record_type: Optional[str] = None,
    record_id: Optional[int] = None,
    sign_meaning: Optional[str] = None,
) -> List[ElectronicSignature]:
    """Return electronic signatures, optionally filtered by record / meaning."""
    q = db.query(ElectronicSignature).filter(ElectronicSignature.is_deleted == False)
    if record_type:
        q = q.filter(ElectronicSignature.record_type == record_type)
    if record_id is not None:
        q = q.filter(ElectronicSignature.record_id == record_id)
    if sign_meaning:
        q = q.filter(ElectronicSignature.sign_meaning == sign_meaning)
    return q.order_by(ElectronicSignature.signed_at.desc()).all()


def verify_signature(db: Session, signature_id: int) -> ElectronicSignature:
    """Verify an electronic signature exists and is not deleted.

    Raises ``ValueError`` if the signature is not found or has been deleted.
    """
    sig = db.query(ElectronicSignature).filter(ElectronicSignature.id == signature_id).first()
    if not sig:
        raise ValueError("签名不存在")
    if sig.is_deleted:
        raise ValueError("签名已被删除")
    return sig


def soft_delete_signature(
    db: Session,
    signature_id: int,
    *,
    current_user: User,
) -> None:
    """Soft-delete an electronic signature (compliance: never hard-delete)."""
    sig = db.query(ElectronicSignature).filter(ElectronicSignature.id == signature_id).first()
    if not sig:
        raise ValueError("签名不存在")
    sig.is_deleted = True
    log_action(
        db,
        current_user.username,
        "delete_signature",
        "electronic_signature",
        signature_id,
        f"删除签名 on {sig.record_type}/{sig.record_id}",
    )
    db.commit()
