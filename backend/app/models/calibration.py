"""计量校准（P1-2）：校准档案与校准记录。

医药工厂的校准需要可举证的要素：量程、允差、不确定度、标准器及其有效期、
校准结果判定、证书编号、下次到期日。因此档案（每台设备一条）与
记录（每次校准一条）分开存放。
"""

from sqlalchemy import Boolean, Column, Date, DateTime, Integer, String, func

from backend.app.db.session import Base


class CalibrationProfile(Base):
    """设备校准档案：描述“这台设备按什么要求校准、多久一次”。"""

    __tablename__ = "calibration_profiles"

    id = Column(Integer, primary_key=True, index=True)
    device_id = Column(Integer, nullable=False, unique=True, index=True)

    range_min = Column(String(50), nullable=True)          # 量程下限
    range_max = Column(String(50), nullable=True)          # 量程上限
    unit = Column(String(32), nullable=True)               # 单位
    tolerance = Column(String(64), nullable=True)          # 允许误差 / 允差
    uncertainty = Column(String(64), nullable=True)        # 测量不确定度
    standard_asset_no = Column(String(128), nullable=True)  # 标准器编号
    standard_valid_until = Column(String(20), nullable=True)  # 标准器有效期

    cycle_days = Column(Integer, nullable=True)            # 校准周期（天）
    last_calibrated_at = Column(Date, nullable=True)       # 上次校准日期
    next_due_date = Column(Date, nullable=True)            # 下次到期
    result = Column(String(20), nullable=True)             # 最近结果：合格/限用/不合格
    certificate_no = Column(String(128), nullable=True)    # 最近证书编号

    is_active = Column(Boolean, default=True)
    remark = Column(String(500), nullable=True)
    updated_by = Column(String(128), nullable=True)
    updated_at = Column(
        DateTime, nullable=True,
        server_default=func.current_timestamp(),
        onupdate=func.current_timestamp(),
    )


class CalibrationRecord(Base):
    """一次校准的原始记录，作为审计与证书追溯依据。"""

    __tablename__ = "calibration_records"

    id = Column(Integer, primary_key=True, index=True)
    device_id = Column(Integer, nullable=False, index=True)

    calibrated_at = Column(Date, nullable=False)          # 校准日期
    calibration_type = Column(String(20), nullable=True)  # 内校 / 外校
    result = Column(String(20), nullable=False)           # 合格 / 限用 / 不合格
    certificate_no = Column(String(128), nullable=True)   # 证书编号
    certificate_path = Column(String(500), nullable=True)  # 证书附件（可选）
    valid_until = Column(Date, nullable=True)             # 本次有效期至

    calibrated_by = Column(String(128), nullable=False)   # 校准执行人 / 机构
    standard_asset_no = Column(String(128), nullable=True)
    standard_valid_until = Column(String(20), nullable=True)
    error_deviation = Column(String(64), nullable=True)   # 最大偏差
    remark = Column(String(500), nullable=True)
    created_at = Column(DateTime, nullable=True, server_default=func.current_timestamp())
