from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text, func

from backend.app.db.session import Base


class MaintenancePlan(Base):
    __tablename__ = "maintenance_plan"

    id = Column(Integer, primary_key=True, index=True)
    device_id = Column(Integer, nullable=False)
    maintenance_type = Column(String(50), nullable=False)
    interval_days = Column(Integer, nullable=False)
    next_due_date = Column(String(50), nullable=False)
    is_active = Column(Boolean, default=True)
    is_closed = Column(Boolean, default=False)
    closed_at = Column(DateTime, nullable=True)
    closed_by = Column(String(255), nullable=True)
    close_reason = Column(Text, nullable=True)
    created_by = Column(String(255), nullable=False)
    created_at = Column(DateTime, nullable=True, server_default=func.current_timestamp())
    updated_at = Column(DateTime, nullable=True, server_default=func.current_timestamp(), onupdate=func.current_timestamp())


class MaintenanceRecord(Base):
    __tablename__ = "maintenance_record"

    id = Column(Integer, primary_key=True, index=True)
    plan_id = Column(Integer, nullable=False)
    device_id = Column(Integer, nullable=False)
    maintenance_type = Column(String(50), nullable=False)
    content = Column(String(2000), nullable=False)
    result = Column(String(50), nullable=False)
    performed_by = Column(String(255), nullable=False)
    performed_at = Column(DateTime, nullable=True)
    next_due_date = Column(String(50), nullable=False)
    parts_used = Column(String(1000), nullable=True)
    created_at = Column(DateTime, nullable=True, server_default=func.current_timestamp())


class DeviceRepairRecord(Base):
    __tablename__ = "repair_record"

    id = Column(Integer, primary_key=True, index=True)
    device_id = Column(Integer, nullable=False)
    content = Column(String(2000), nullable=False)
    result = Column(String(50), nullable=False)
    performed_by = Column(String(255), nullable=False)
    performed_at = Column(DateTime, nullable=True)
    parts_used = Column(String(1000), nullable=True)
    created_at = Column(DateTime, nullable=True, server_default=func.current_timestamp())

    # ── 停机与可靠性（P1-4）：用于计算 MTBF / MTTR ──────────────
    downtime_start = Column(DateTime, nullable=True)       # 停机开始
    downtime_end = Column(DateTime, nullable=True)         # 恢复运行
    fault_category = Column(String(50), nullable=True)     # 故障类别
    production_line = Column(String(100), nullable=True)   # 影响产线
