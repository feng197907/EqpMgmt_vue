"""设备可靠性指标：MTBF / MTTR / 可用率（P1-4）。

口径说明（与 GMP 设备可靠性管理惯例一致，页面需同步展示）：

- 故障次数：统计窗口内的维修记录条数（一条维修记录视为一次故障事件）
- 停机时长：维修记录登记的「停机开始 → 恢复运行」区间累加；未填恢复时间
  的在修设备按当前时间计算
- MTTR（平均修复时长）= 停机时长 ÷ 有停机记录的故障次数
- MTBF（平均无故障间隔）=（窗口时长 − 停机时长）÷ 故障次数
- 可用率 =（窗口时长 − 停机时长）÷ 窗口时长

窗口内没有维修记录时，MTBF/MTTR 无意义，返回 None 由前端显示 "—"，
可用率按 100% 计（无故障即视为全时可用）。
"""

from datetime import datetime, timedelta
from typing import Dict, List, Optional

from sqlalchemy.orm import Session

from backend.app.models.device import Device
from backend.app.models.maintenance import DeviceRepairRecord

# 允许的统计窗口（天）
ALLOWED_WINDOWS = (30, 90, 180, 365)
DEFAULT_WINDOW = 180


def _round2(value: Optional[float]) -> Optional[float]:
    return None if value is None else round(value, 2)


def _event_time(record: DeviceRepairRecord) -> datetime:
    """故障事件时间：优先停机开始，其次维修时间/创建时间。"""
    for value in (record.downtime_start, record.performed_at, record.created_at):
        if value:
            return value
    return datetime.utcnow()


def _downtime_hours(record: DeviceRepairRecord, now: datetime) -> float:
    """单次停机时长（小时）。未登记停机区间的记录按 0 计。"""
    if not record.downtime_start:
        return 0.0
    end = record.downtime_end or now
    seconds = (end - record.downtime_start).total_seconds()
    return max(seconds, 0.0) / 3600.0


def compute_reliability(
    device: Device,
    records: List[DeviceRepairRecord],
    *,
    window_days: int,
    now: Optional[datetime] = None,
) -> dict:
    """按单台设备计算可靠性指标。"""
    now = now or datetime.utcnow()
    window_hours = float(window_days * 24)
    events = [r for r in records if _event_time(r) >= now - timedelta(days=window_days)]

    downtime_total = 0.0
    downtime_events = 0
    longest = 0.0
    categories: Dict[str, int] = {}
    for record in events:
        hours = _downtime_hours(record, now)
        if record.downtime_start:
            downtime_events += 1
            downtime_total += hours
            longest = max(longest, hours)
        if record.fault_category:
            categories[record.fault_category] = categories.get(record.fault_category, 0) + 1

    uptime_hours = max(window_hours - downtime_total, 0.0)
    failure_count = len(events)
    top_category = max(categories, key=categories.get) if categories else None

    return {
        "device_id": device.id,
        "device_code": device.device_code,
        "device_name": device.device_name,
        "criticality": device.criticality,
        "location": device.location,
        "production_line": device.production_line,
        "failure_count": failure_count,
        "downtime_events": downtime_events,
        "downtime_hours": _round2(downtime_total),
        "longest_downtime_hours": _round2(longest),
        "mttr_hours": _round2(downtime_total / downtime_events) if downtime_events else None,
        "mtbf_hours": _round2(uptime_hours / failure_count) if failure_count else None,
        "availability": round(uptime_hours / window_hours * 100, 2) if window_hours else None,
        "top_fault_category": top_category,
        "fault_categories": categories,
        "has_downtime_data": downtime_events > 0,
    }


def _load_window_records(db: Session, *, since: datetime) -> List[DeviceRepairRecord]:
    rows = db.query(DeviceRepairRecord).all()
    return [r for r in rows if _event_time(r) >= since]


def get_overview(
    db: Session,
    *,
    days: int = DEFAULT_WINDOW,
    only_with_failures: bool = False,
) -> dict:
    """全局可靠性概览：先按设备分组，再算整体汇总。"""
    days = days if days in ALLOWED_WINDOWS else DEFAULT_WINDOW
    now = datetime.utcnow()
    since = now - timedelta(days=days)

    devices = db.query(Device).order_by(Device.device_code).all()
    grouped: Dict[int, List[DeviceRepairRecord]] = {}
    for record in _load_window_records(db, since=since):
        grouped.setdefault(record.device_id, []).append(record)

    items = [
        compute_reliability(device, grouped.get(device.id, []), window_days=days, now=now)
        for device in devices
    ]

    failed = [i for i in items if i["failure_count"]]
    total_failure = sum(i["failure_count"] for i in failed)
    total_downtime = round(sum(i["downtime_hours"] or 0 for i in failed), 2)
    total_downtime_events = sum(i["downtime_events"] for i in failed)
    window_hours = float(days * 24)
    # 整体按「所有设备 × 窗口时长」折算，设备越多可用率越平滑
    fleet_hours = window_hours * len(items) if items else 0.0
    summary = {
        "window_days": days,
        "generated_at": now,
        "total_devices": len(items),
        "devices_with_failure": len(failed),
        "failure_count": total_failure,
        "downtime_hours": total_downtime,
        "mttr_hours": _round2(total_downtime / total_downtime_events) if total_downtime_events else None,
        "mtbf_hours": _round2((fleet_hours - total_downtime) / total_failure) if total_failure else None,
        "availability": round((fleet_hours - total_downtime) / fleet_hours * 100, 2) if fleet_hours else None,
    }

    if only_with_failures:
        items = failed
    # 故障次数多、可用率低的排在前面，便于优先整治
    items.sort(key=lambda i: (-i["failure_count"], i["availability"] or 0))
    return {"summary": summary, "devices": items}


def get_device_reliability(
    db: Session, device_id: int, *, days: int = DEFAULT_WINDOW
) -> dict:
    """单台设备可靠性（设备详情页用）。"""
    days = days if days in ALLOWED_WINDOWS else DEFAULT_WINDOW
    device = db.query(Device).filter(Device.id == device_id).first()
    if not device:
        raise ValueError("设备不存在")
    now = datetime.utcnow()
    records = (
        db.query(DeviceRepairRecord)
        .filter(DeviceRepairRecord.device_id == device_id)
        .all()
    )
    item = compute_reliability(device, records, window_days=days, now=now)
    item["window_days"] = days
    item["generated_at"] = now
    return item
