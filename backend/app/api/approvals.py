"""Approval routes — list, approve, reject approval requests.

All business logic is delegated to :mod:`backend.app.services.approval_service`.
An approval decision takes effect only **after** the approver's password is
re-verified as an electronic signature (21 CFR Part 11).  The built-in ``admin``
account is explicitly exempt from this second factor; every other account is
unchanged.
"""

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from backend.app.api.deps import get_db, require_role
from backend.app.models.user import User
from backend.app.schemas.approval import ApprovalDecision
from backend.app.services import approval_service, esign_service
from backend.app.services.esign_service import SignatureVerificationError

router = APIRouter()

# Roles permitted to decide approvals (matches GitHub ROLE_PERMISSIONS).
APPROVER_ROLES = ("admin", "qa_manager", "validation_engineer", "production_supervisor")


def _verify_signature(db: Session, user: User, password: str, request: Request) -> str:
    """Re-verify approver password; return client IP for the audit trail.

    The built-in ``admin`` account skips password re-verification by design.
    A signature record is still created for the decision.
    """
    if esign_service.is_signature_password_exempt(user):
        return request.client.host if request.client else None
    try:
        esign_service.verify_signature_password(db, user.username, password)
    except SignatureVerificationError as exc:
        raise HTTPException(
            status_code=429 if exc.locked else 403,
            detail={"message": str(exc),
                    "remaining_attempts": exc.remaining_attempts,
                    "locked": exc.locked},
        )
    return request.client.host if request.client else None


@router.get("/")
def list_requests(
    db: Session = Depends(get_db),
    current_user: User = require_role(*APPROVER_ROLES),
):
    """List all pending approval requests."""
    results = approval_service.list_pending_requests(db)
    return [
        {
            "id": req.id,
            "doc_id": req.doc_id,
            "doc_name": doc_name,
            "status": req.status,
            "created_by": req.created_by,
            "created_at": str(req.created_at) if req.created_at else None,
        }
        for req, doc_name in results
    ]


@router.get("/pending")
def list_pending(
    db: Session = Depends(get_db),
    current_user: User = require_role(*APPROVER_ROLES),
):
    """Alias for the pending-approval list (used by the frontend API client)."""
    return list_requests(db, current_user)


@router.post("/{request_id}/approve")
def approve_request(
    request_id: int,
    request: Request,
    decision: ApprovalDecision = None,
    db: Session = Depends(get_db),
    current_user: User = require_role(*APPROVER_ROLES),
):
    """Approve a request with electronic-signature password verification."""
    password = decision.password if decision else ""
    ip = _verify_signature(db, current_user, password, request)

    try:
        approval_service.approve_request(db, request_id, current_user=current_user)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    esign_service.create_signature(
        db,
        record_type="approval",
        record_id=request_id,
        sign_meaning="approved",
        sign_meaning_label="审批通过",
        remark=decision.comment if decision else None,
        ip_address=ip,
        current_user=current_user,
    )
    return {"status": "approved"}


@router.post("/{request_id}/reject")
def reject_request(
    request_id: int,
    request: Request,
    decision: ApprovalDecision = None,
    db: Session = Depends(get_db),
    current_user: User = require_role(*APPROVER_ROLES),
):
    """Reject a request with electronic-signature password verification."""
    password = decision.password if decision else ""
    ip = _verify_signature(db, current_user, password, request)

    try:
        approval_service.reject_request(db, request_id, current_user=current_user)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    esign_service.create_signature(
        db,
        record_type="approval",
        record_id=request_id,
        sign_meaning="rejected",
        sign_meaning_label="审批拒绝",
        remark=decision.comment if decision else None,
        ip_address=ip,
        current_user=current_user,
    )
    return {"status": "rejected"}
