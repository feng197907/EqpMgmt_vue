"""计量校准模块测试（P1-2）。"""

from datetime import date, timedelta

from backend.app.models.device import Device
from backend.app.services import calibration_service, device_service


def _device(db, test_user, code="CAL-001"):
    return device_service.create_device(db, device_code=code, current_user=test_user)


def test_upsert_profile_computes_next_due(db, test_user):
    device = _device(db, test_user)
    last = date.today() - timedelta(days=100)

    result = calibration_service.upsert_profile(
        db,
        device.id,
        data={
            "range_min": "0",
            "range_max": "100",
            "unit": "℃",
            "tolerance": "±0.5℃",
            "cycle_days": 365,
            "last_calibrated_at": last,
        },
        current_user=test_user,
    )

    assert result["next_due_date"] == last + timedelta(days=365)
    assert result["device_code"] == "CAL-001"
    assert result["unit"] == "℃"


def test_create_record_updates_profile(db, test_user):
    device = _device(db, test_user, "CAL-002")
    calibration_service.upsert_profile(
        db, device.id, data={"cycle_days": 180}, current_user=test_user,
    )

    calibrated_at = date.today() - timedelta(days=1)
    record = calibration_service.create_record(
        db,
        device.id,
        data={
            "calibrated_at": calibrated_at,
            "calibration_type": "外校",
            "result": "合格",
            "certificate_no": "CERT-2026-001",
            "calibrated_by": "某计量院",
            "error_deviation": "+0.12℃",
        },
        current_user=test_user,
    )

    assert record["result"] == "合格"
    assert record["certificate_no"] == "CERT-2026-001"

    profile = calibration_service.get_profile(db, device.id)
    assert profile.last_calibrated_at == calibrated_at
    assert profile.next_due_date == calibrated_at + timedelta(days=180)
    assert profile.result == "合格"
    assert profile.certificate_no == "CERT-2026-001"


def test_record_valid_until_overrides_cycle(db, test_user):
    device = _device(db, test_user, "CAL-003")
    calibration_service.upsert_profile(
        db, device.id, data={"cycle_days": 365}, current_user=test_user,
    )
    valid_until = date.today() + timedelta(days=30)

    calibration_service.create_record(
        db,
        device.id,
        data={
            "calibrated_at": date.today(),
            "result": "限用",
            "valid_until": valid_until,
            "calibrated_by": "内部计量室",
        },
        current_user=test_user,
    )

    assert calibration_service.get_profile(db, device.id).next_due_date == valid_until


def test_invalid_result_rejected(db, test_user):
    device = _device(db, test_user, "CAL-004")
    try:
        calibration_service.create_record(
            db,
            device.id,
            data={"calibrated_at": date.today(), "result": "通过", "calibrated_by": "张工"},
            current_user=test_user,
        )
    except ValueError as exc:
        assert "合格" in str(exc)
    else:
        raise AssertionError("非法校准结果应被拒绝")


def test_future_date_rejected(db, test_user):
    device = _device(db, test_user, "CAL-005")
    try:
        calibration_service.create_record(
            db,
            device.id,
            data={
                "calibrated_at": date.today() + timedelta(days=1),
                "result": "合格",
                "calibrated_by": "张工",
            },
            current_user=test_user,
        )
    except ValueError as exc:
        assert "不能晚于今天" in str(exc)
    else:
        raise AssertionError("未来校准日期应被拒绝")


def test_without_profile_and_due_filter(db, test_user):
    with_profile = _device(db, test_user, "CAL-006")
    _device(db, test_user, "CAL-007")
    calibration_service.upsert_profile(
        db,
        with_profile.id,
        data={"cycle_days": 10, "last_calibrated_at": date.today() - timedelta(days=5)},
        current_user=test_user,
    )

    missing = calibration_service.list_devices_without_profile(db)
    assert [d["device_code"] for d in missing] == ["CAL-007"]

    due = calibration_service.list_profiles(db, due_days=30)
    assert [d["device_code"] for d in due] == ["CAL-006"]
