"""Electronic-signature routes — query, create with password re-verification.

Implements 21 CFR Part 11 compliance:
- Creating a signature requires the signer's password re-verified with
  3-strike / 5-minute lockout (anti-fraud).
- Signatures are immutable: there is deliberately **no delete endpoint**.
"""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy.orm import Session

from backend.app.api.deps import get_db, get_current_user, require_role
from backend.app.models.user import User
from backend.app.schemas.esign import ESignCreate, ESignatureOut
from backend.app.services import esign_service
from backend.app.services.esign_service import SignatureVerificationError

router = APIRouter()


class ESignCreateWithPassword(ESignCreate):
    """Creation schema incl. the signer's password for identity verification."""
    password: str = ""


class UnlockRequest(BaseModel):
    username: str
    admin_password: str = ""


@router.get("/", response_model=list[ESignatureOut])
def list_signatures(
    record_type: Optional[str] = None,
    record_id: Optional[int] = None,
    sign_meaning: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Query electronic signatures, optionally filtered by record / meaning."""
    return esign_service.list_signatures(
        db, record_type=record_type, record_id=record_id, sign_meaning=sign_meaning
    )


@router.get("/lockout-status")
def lockout_status(
    username: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Return lockout status — defaults to the current user."""
    target = username or current_user.username
    return esign_service.get_lockout_status(db, target)


@router.post("/unlock")
def unlock_account(
    payload: UnlockRequest,
    db: Session = Depends(get_db),
    current_user: User = require_role("admin"),
):
    """Unlock a signature account (admin only, re-verifies admin password)."""
    try:
        esign_service.unlock_signature_account(
            db, payload.username,
            admin_password=payload.admin_password,
            admin_user=current_user,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return {"status": "unlocked", "username": payload.username}


@router.post("/", response_model=ESignatureOut)
def create_signature(
    payload: ESignCreateWithPassword,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = require_role("admin", "qa_manager", "validation_engineer"),
):
    """Create an electronic signature after re-verifying the signer's password.

    Wrong passwords are counted; 3 consecutive failures lock the account for
    5 minutes.  The password is never logged or persisted.
    """
    ip_address = request.client.host if request.client else None
    try:
        esign_service.verify_signature_password(db, current_user.username, payload.password)
    except SignatureVerificationError as exc:
        raise HTTPException(
            status_code=429 if exc.locked else 403,
            detail={"message": str(exc),
                    "remaining_attempts": exc.remaining_attempts,
                    "locked": exc.locked},
        )

    try:
        return esign_service.create_signature(
            db,
            record_type=payload.record_type,
            record_id=payload.record_id,
            sign_meaning=payload.sign_meaning,
            sign_meaning_label=payload.sign_meaning_label,
            remark=payload.remark,
            ip_address=ip_address,
            current_user=current_user,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
