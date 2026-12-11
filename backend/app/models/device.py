from sqlalchemy import Column, Integer, String, Boolean, DateTime
from backend.app.db.session import Base


class Device(Base):
    __tablename__ = "devices"
    id = Column(Integer, primary_key=True, index=True)
    device_code = Column(String(128), unique=True, nullable=False)
    device_name = Column(String(255), nullable=False)
    model = Column(String(128), nullable=True)
    location = Column(String(255), nullable=True)
    status = Column(String(32), nullable=False, default="active")
    is_deleted = Column(Boolean, default=False)
    created_at = Column(DateTime, nullable=True)

    # ── 设备档案（P1-1）：支撑 GMP 追溯与审计问答 ──────────────
    serial_no = Column(String(128), nullable=True)          # 出厂序列号
    manufacturer = Column(String(128), nullable=True)       # 制造商
    supplier = Column(String(128), nullable=True)           # 供应商
    asset_no = Column(String(128), nullable=True)           # 固定资产编号
    department = Column(String(100), nullable=True)         # 使用部门
    production_line = Column(String(100), nullable=True)    # 产线 / 车间
    criticality = Column(String(20), nullable=True)         # 关键性分级 A/B/C
    commission_date = Column(String(20), nullable=True)     # 投运日期 YYYY-MM-DD
    warranty_until = Column(String(20), nullable=True)      # 保修到期 YYYY-MM-DD
    owner = Column(String(100), nullable=True)              # 设备责任人
    validation_status = Column(String(30), nullable=True)   # 验证状态：未验证/IQ/OQ/PQ/已验证
