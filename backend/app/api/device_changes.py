"""Device status-change routes — create, list, approve/reject change requests.

Creation is allowed for equipment engineers and admins; approval/rejection
requires the configurable ``approvals`` permission.  The built-in ``admin``
account is exempt from signature-password re-verification; other accounts
are unchanged.
"""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from backend.app.api.deps import get_db, get_current_user, require_permission, require_role
from backend.app.models.device import Device
from backend.app.models.user import User
from backend.app.schemas.device_change import DeviceChangeCreate, DeviceChangeOut, DeviceChangeDecision
from backend.app.services import device_change_service, esign_service
from backend.app.services.esign_service import SignatureVerificationError

router = APIRouter()


def _to_out(req, device: Optional[Device] = None) -> DeviceChangeOut:
    """Serialise a change request, attaching the device code/name for display."""
    out = DeviceChangeOut.model_validate(req)
    if device is not None:
        out.device_code = device.device_code
        out.device_name = device.device_name
    return out


def _to_out_list(db: Session, items) -> list[DeviceChangeOut]:
    """Serialise a batch of change requests with one device lookup (no N+1)."""
    device_ids = {item.device_id for item in items if item.device_id}
    devices = {}
    if device_ids:
        devices = {
            d.id: d
            for d in db.query(Device).filter(Device.id.in_(device_ids)).all()
        }
    return [_to_out(item, devices.get(item.device_id)) for item in items]


def _verify_signature(db: Session, user: User, password: str, request: Request) -> str:
    """Re-verify approver password before the decision takes effect (21 CFR Part 11).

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


@router.get("/", response_model=list[DeviceChangeOut])
def list_change_requests(
    status: Optional[str] = None,
    device_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List device status-change requests."""
    items = device_change_service.list_change_requests(db, status=status, device_id=device_id)
    return _to_out_list(db, items)


@router.post("/", response_model=DeviceChangeOut)
def create_change_request(
    payload: DeviceChangeCreate,
    db: Session = Depends(get_db),
    current_user: User = require_role("admin", "equipment_engineer"),
):
    """Create a device status-change request."""
    try:
        req = device_change_service.create_change_request(
            db,
            device_id=payload.device_id,
            new_status=payload.new_status,
            reason=payload.reason,
            current_user=current_user,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    device = db.query(Device).filter(Device.id == req.device_id).first()
    return _to_out(req, device)


@router.post("/{request_id}/decide", response_model=DeviceChangeOut)
def decide_change_request(
    request_id: int,
    payload: DeviceChangeDecision,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = require_permission("approvals"),
):
    """Approve or reject a device status-change request.

    The ``action`` field determines the outcome; the approver's password is
    re-verified as an electronic signature **before** the decision takes effect.
    """
    ip = _verify_signature(db, current_user, payload.password or "", request)
    action = getattr(payload, "action", "approve") or "approve"
    try:
        if action == "approve":
            result = device_change_service.approve_change_request(
                db, request_id, comment=payload.comment, current_user=current_user,
            )
            sign_meaning = "changed"
            sign_label = "变更确认"
        else:
            result = device_change_service.reject_change_request(
                db, request_id, comment=payload.comment, current_user=current_user,
            )
            sign_meaning = "rejected"
            sign_label = "驳回变更"
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    esign_service.create_signature(
        db,
        record_type="device_change",
        record_id=request_id,
        sign_meaning=sign_meaning,
        sign_meaning_label=sign_label,
        remark=payload.comment,
        ip_address=ip,
        current_user=current_user,
    )
    device = db.query(Device).filter(Device.id == result.device_id).first()
    return _to_out(result, device)
