"""维护工单与检查项接口（P1-3）。"""

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from backend.app.api.deps import get_current_user, get_db
from backend.app.models.user import User
from backend.app.schemas.work_order import (
    ChecklistTemplateIn,
    ChecklistTemplateOut,
    WorkOrderExecuteIn,
    WorkOrderIn,
    WorkOrderOut,
)
from backend.app.services import work_order_service

router = APIRouter()


@router.get("/templates", response_model=List[ChecklistTemplateOut])
def list_templates(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """检查项模板列表。"""
    work_order_service.ensure_default_templates(db)
    return work_order_service.list_templates(db)


@router.post("/templates", response_model=ChecklistTemplateOut)
def create_template(
    payload: ChecklistTemplateIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """新建检查项模板。"""
    try:
        return work_order_service.create_template(
            db,
            name=payload.name,
            maintenance_type=payload.maintenance_type,
            items=[i.model_dump() for i in payload.items],
            current_user=current_user,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/work-orders", response_model=List[WorkOrderOut])
def list_work_orders(
    status: Optional[str] = None,
    device_id: Optional[int] = None,
    assignee: Optional[str] = None,
    include_closed: bool = True,
    overdue: bool = False,
    limit: int = Query(200, ge=1, le=1000),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """工单列表。``overdue=true`` 只返回已逾期且未关闭的工单。"""
    return work_order_service.list_work_orders(
        db, status=status, device_id=device_id, assignee=assignee,
        include_closed=include_closed, overdue_only=overdue, limit=limit,
    )


@router.get("/work-orders/stats")
def work_order_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """工单全量统计：待开始 / 进行中 / 待验收 / 已逾期等（不受列表筛选影响）。"""
    return work_order_service.get_stats(db)


@router.post("/work-orders", response_model=WorkOrderOut)
def create_work_order(
    payload: WorkOrderIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """创建维护工单（默认套用预防性维护检查表）。"""
    try:
        return work_order_service.create_work_order(
            db,
            device_id=payload.device_id,
            title=payload.title,
            template_id=payload.template_id,
            plan_id=payload.plan_id,
            assignee=payload.assignee,
            priority=payload.priority,
            due_date=payload.due_date,
            remark=payload.remark,
            current_user=current_user,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/work-orders/{order_id}", response_model=WorkOrderOut)
def get_work_order(
    order_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """工单详情（含检查项）。"""
    try:
        return work_order_service.get_work_order(db, order_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.post("/work-orders/{order_id}/start", response_model=WorkOrderOut)
def start_work_order(
    order_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        return work_order_service.start_work_order(db, order_id, current_user=current_user)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/work-orders/{order_id}/execute", response_model=WorkOrderOut)
def execute_work_order(
    order_id: int,
    payload: WorkOrderExecuteIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """录入检查项执行结果；不合格项必须写备注。"""
    try:
        return work_order_service.execute_work_order(
            db,
            order_id,
            items=[i.model_dump() for i in payload.items],
            remark=payload.remark,
            current_user=current_user,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/work-orders/{order_id}/submit", response_model=WorkOrderOut)
def submit_work_order(
    order_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        return work_order_service.submit_work_order(db, order_id, current_user=current_user)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/work-orders/{order_id}/accept", response_model=WorkOrderOut)
def accept_work_order(
    order_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        return work_order_service.accept_work_order(db, order_id, current_user=current_user)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/work-orders/{order_id}/cancel", response_model=WorkOrderOut)
def cancel_work_order(
    order_id: int,
    reason: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        return work_order_service.cancel_work_order(
            db, order_id, reason=reason, current_user=current_user
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
