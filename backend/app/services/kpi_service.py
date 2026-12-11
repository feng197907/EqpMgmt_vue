"""仪表盘 KPI（P2-4）：校准合格率、维护按时完成率、超期数、备件成本趋势。

口径：
- 校准合格率 = 窗口内校准记录结果「合格」占比（限用/不合格都算不合格），
  无记录时返回 None，前端显示 "—"
- 维护按时完成率 = 已完成工单中，验收（或完成）日期不晚于截止日期的占比；
  工单没填截止日期的不计入分母
- 超期数 = 逾期工单 + 到期维护计划（含校准计划） + 校准档案逾期，去重按条数累加
- 备件成本趋势 = 近 N 个月每月消耗金额（数量 × 单价），缺失月份补 0
"""

from datetime import date, datetime, timedelta
from typing import Optional

from sqlalchemy.orm import Session

from backend.app.models.calibration import CalibrationProfile, CalibrationRecord
from backend.app.models.maintenance import MaintenancePlan
from backend.app.models.spare_part import SparePartConsumption
from backend.app.models.work_order import WorkOrder

DEFAULT_MONTHS = 6


def _rate(numerator: int, denominator: int) -> Optional[float]:
    if not denominator:
        return None
    return round(numerator / denominator * 100, 2)


def _month_labels(months: int, today: Optional[date] = None) -> list:
    """返回 [(YYYY-MM, label)]，按时间升序。"""
    today = today or date.today()
    labels = []
    year, month = today.year, today.month
    for _ in range(months):
        labels.append((f"{year:04d}-{month:02d}", f"{month}月"))
        month -= 1
        if month == 0:
            month = 12
            year -= 1
    return list(reversed(labels))


def calibration_pass_rate(db: Session, *, days: int = 365) -> dict:
    """校准合格率（默认近 12 个月）。"""
    since = date.today() - timedelta(days=days)
    records = (
        db.query(CalibrationRecord)
        .filter(CalibrationRecord.calibrated_at >= since)
        .all()
    )
    passed = sum(1 for r in records if r.result == "合格")
    failed = sum(1 for r in records if r.result in ("不合格", "限用"))
    return {
        "total": len(records),
        "passed": passed,
        "failed": failed,
        "rate": _rate(passed, len(records)),
        "window_days": days,
    }


def maintenance_on_time_rate(db: Session, *, days: int = 365) -> dict:
    """维护按时完成率（以已验收/已完成工单为口径）。"""
    since = datetime.utcnow() - timedelta(days=days)
    orders = (
        db.query(WorkOrder)
        .filter(
            WorkOrder.status == "completed",
            WorkOrder.completed_at.isnot(None),
            WorkOrder.completed_at >= since,
        )
        .all()
    )
    with_due = [o for o in orders if (o.due_date or "").strip()]
    on_time = 0
    for order in with_due:
        try:
            due = date.fromisoformat(order.due_date.strip()[:10])
        except ValueError:
            continue
        finished = (order.accepted_at or order.completed_at).date()
        if finished <= due:
            on_time += 1
    return {
        "total": len(orders),
        "with_due": len(with_due),
        "on_time": on_time,
        "rate": _rate(on_time, len(with_due)),
        "window_days": days,
    }


def overdue_counts(db: Session) -> dict:
    """超期统计：工单 / 维护计划 / 校准档案。"""
    today = date.today()
    today_text = today.isoformat()

    overdue_orders = (
        db.query(WorkOrder)
        .filter(
            WorkOrder.status.in_(["pending", "in_progress", "pending_accept"]),
            WorkOrder.due_date.isnot(None),
            WorkOrder.due_date < today_text,
        )
        .count()
    )
    plans = (
        db.query(MaintenancePlan)
        .filter(
            MaintenancePlan.is_active == True,
            MaintenancePlan.is_closed == False,
            MaintenancePlan.next_due_date.isnot(None),
        )
        .all()
    )
    overdue_plans = sum(1 for p in plans if (p.next_due_date or "")[:10] < today_text)
    profiles = (
        db.query(CalibrationProfile)
        .filter(
            CalibrationProfile.is_active == True,
            CalibrationProfile.next_due_date.isnot(None),
        )
        .all()
    )
    overdue_calibrations = sum(
        1 for p in profiles
        if isinstance(p.next_due_date, date)
        and p.next_due_date < today
    )
    return {
        "work_orders": overdue_orders,
        "maintenance_plans": overdue_plans,
        "calibrations": overdue_calibrations,
        "total": overdue_orders + overdue_plans + overdue_calibrations,
    }


def spare_cost_trend(db: Session, *, months: int = DEFAULT_MONTHS) -> list:
    """近 N 个月备件消耗金额趋势。"""
    months = max(1, min(months, 24))
    labels = _month_labels(months)
    start_key = labels[0][0]
    # 避免窗口外的历史数据参与统计：按标签首月的 1 号过滤
    start_year, start_month = (int(part) for part in start_key.split("-"))
    start = datetime(start_year, start_month, 1)

    rows = (
        db.query(SparePartConsumption)
        .filter(SparePartConsumption.consumed_at >= start)
        .all()
    )
    buckets = {key: {"amount": 0.0, "quantity": 0} for key, _ in labels}
    for row in rows:
        if not row.consumed_at:
            continue
        key = row.consumed_at.strftime("%Y-%m")
        if key not in buckets:
            continue
        quantity = row.quantity or 0
        price = float(row.unit_price or 0)
        buckets[key]["amount"] += quantity * price
        buckets[key]["quantity"] += quantity

    trend = [
        {
            "month": key,
            "label": label,
            "amount": round(buckets[key]["amount"], 2),
            "quantity": buckets[key]["quantity"],
        }
        for key, label in labels
    ]
    peak = max((item["amount"] for item in trend), default=0)
    for item in trend:
        item["ratio"] = round(item["amount"] / peak * 100, 1) if peak else 0
    return trend


def get_kpi(db: Session, *, days: int = 365, months: int = DEFAULT_MONTHS) -> dict:
    """仪表盘 KPI 汇总。"""
    calibration = calibration_pass_rate(db, days=days)
    maintenance = maintenance_on_time_rate(db, days=days)
    overdue = overdue_counts(db)
    trend = spare_cost_trend(db, months=months)
    return {
        "generated_at": datetime.now(),
        "calibration": calibration,
        "maintenance": maintenance,
        "overdue": overdue,
        "spare_cost": {
            "months": months,
            "trend": trend,
            "total": round(sum(item["amount"] for item in trend), 2),
            "peak": max((item["amount"] for item in trend), default=0),
        },
    }
