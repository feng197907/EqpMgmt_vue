"""维护工单与检查项（P1-3）。

设计目标：把“计划 → 一段自由文本记录”升级为可举证的执行闭环：
- 检查项模板：按维护类型定义标准步骤与判定；
- 工单：有状态、有指派、有截止日；
- 执行结果：逐项 pass/fail/na + 备注，任一项 fail 时工单结果为不合格。
"""

from sqlalchemy import Boolean, Column, DateTime, Integer, String, func

from backend.app.db.session import Base


class ChecklistTemplate(Base):
    __tablename__ = "checklist_templates"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(128), nullable=False)
    maintenance_type = Column(String(50), nullable=False)  # preventive / calibration / inspection
    is_active = Column(Boolean, default=True)
    created_by = Column(String(128), nullable=True)
    created_at = Column(DateTime, nullable=True, server_default=func.current_timestamp())


class ChecklistItem(Base):
    __tablename__ = "checklist_items"

    id = Column(Integer, primary_key=True, index=True)
    template_id = Column(Integer, nullable=False, index=True)
    seq = Column(Integer, nullable=False, default=1)
    requirement = Column(String(500), nullable=False)
    is_critical = Column(Boolean, default=False)           # 关键项：fail 即工单不合格
    judgment_type = Column(String(20), default="pass_fail")  # pass_fail / yes_no


class WorkOrder(Base):
    __tablename__ = "work_orders"

    id = Column(Integer, primary_key=True, index=True)
    device_id = Column(Integer, nullable=False, index=True)
    plan_id = Column(Integer, nullable=True)
    template_id = Column(Integer, nullable=True)

    title = Column(String(200), nullable=False)
    status = Column(String(32), nullable=False, default="pending")
    # pending / in_progress / pending_accept / completed / cancelled
    priority = Column(String(16), default="normal")        # low / normal / high
    assignee = Column(String(128), nullable=True)
    due_date = Column(String(20), nullable=True)           # YYYY-MM-DD

    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    accepted_by = Column(String(128), nullable=True)
    accepted_at = Column(DateTime, nullable=True)

    result = Column(String(20), nullable=True)             # 合格 / 不合格
    remark = Column(String(1000), nullable=True)
    created_by = Column(String(128), nullable=True)
    created_at = Column(DateTime, nullable=True, server_default=func.current_timestamp())
    updated_at = Column(
        DateTime, nullable=True,
        server_default=func.current_timestamp(),
        onupdate=func.current_timestamp(),
    )


class WorkOrderItem(Base):
    __tablename__ = "work_order_items"

    id = Column(Integer, primary_key=True, index=True)
    work_order_id = Column(Integer, nullable=False, index=True)
    seq = Column(Integer, nullable=False, default=1)
    requirement = Column(String(500), nullable=False)
    is_critical = Column(Boolean, default=False)
    result = Column(String(16), nullable=True)             # pass / fail / na
    remark = Column(String(500), nullable=True)
