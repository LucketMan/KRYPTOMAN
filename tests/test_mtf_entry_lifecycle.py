"""Focused tests for immediate prospective MTF Entry Zone readiness."""
import main


def scenario(**overrides):
    value = {
        "entry_zone_forecast_status": "PROSPECTIVE_MTF_STRUCTURAL_PULLBACK",
        "entry_zone_waits_for_touch": False,
        "entry_zone_waits_for_minute_confirmation": False,
        "entry_price": 100.0,
        "entry_zone_low": 99.8,
        "entry_zone_high": 100.2,
    }
    value.update(overrides)
    return value


def test_prospective_zone_is_ready_before_price_touch():
    assert main._prospective_entry_zone_ready(scenario()) is True


def test_prospective_zone_rejects_missing_or_invalid_entry_geometry():
    assert main._prospective_entry_zone_ready(scenario(entry_price=None)) is False
    assert main._prospective_entry_zone_ready(scenario(entry_zone_low=None)) is False
    assert main._prospective_entry_zone_ready(scenario(entry_zone_high=99.9)) is False


def test_prospective_zone_rejects_touch_or_minute_confirmation_dependencies():
    assert main._prospective_entry_zone_ready(scenario(entry_zone_waits_for_touch=True)) is False
    assert main._prospective_entry_zone_ready(
        scenario(entry_zone_waits_for_minute_confirmation=True)
    ) is False


def test_legacy_entry_confirmation_hook_never_delays_or_confirms_signal():
    assert main.ENTRY_CONFIRMATION_TIMEFRAMES == set()
    assert main._advance_scenario_entry_confirmation({}, {}) is False


def test_non_mapping_or_wrong_forecast_state_is_not_signal_ready():
    assert main._prospective_entry_zone_ready(None) is False
    assert main._prospective_entry_zone_ready(
        scenario(entry_zone_forecast_status="WAITING_FOR_RETEST")
    ) is False
