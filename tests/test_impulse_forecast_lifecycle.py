"""Focused tests for the disabled legacy impulse-forecast compatibility API."""
from impulse_forecast import (
    advance_impulse_forecast,
    build_impulse_forecast,
    favorable_tp1_progress_pct,
    update_forecast_statistics,
)


def test_legacy_forecast_builder_never_creates_a_minute_forecast():
    assert build_impulse_forecast({}, "LONG", None) is None
    assert build_impulse_forecast({}, "SHORT", {"direction": "LONG"}) is None


def test_legacy_lifecycle_is_disabled_and_emits_no_events():
    state, events = advance_impulse_forecast(
        {"status": "ACTIVE"}, {"direction": "LONG"}, {}, None
    )
    assert state["status"] == "DISABLED_BY_MTF_POLICY"
    assert state["reason"] == "1M_2M_EXCLUDED"
    assert events == []


def test_forecast_statistics_preserve_existing_mapping_without_mutation():
    previous = {"events": 4, "disabled": True}
    result = update_forecast_statistics(previous, [{"type": "IGNORED"}])
    assert result == previous
    assert result is not previous


def test_favorable_tp1_progress_is_direction_aware():
    assert favorable_tp1_progress_pct("LONG", 100, 105, 110) == 50.0
    assert favorable_tp1_progress_pct("SHORT", 100, 95, 90) == 50.0


def test_favorable_tp1_progress_rejects_invalid_geometry_and_values():
    assert favorable_tp1_progress_pct("LONG", 100, 105, 100) is None
    assert favorable_tp1_progress_pct("NEUTRAL", 100, 105, 110) is None
    assert favorable_tp1_progress_pct("SHORT", 0, 95, 90) is None
