"""Regression policy: minute frames are excluded from all trade decisions."""
import main

def test_runtime_scans_only_six_authoritative_timeframes():
    assert main.ANALYSIS_TIMEFRAMES == ("240", "120", "60", "30", "15", "5")
    assert set(main.TIMEFRAME_MINUTES) == {"5", "15", "30", "60", "120", "240"}

def test_mtf_weights_and_required_frames_exclude_minute_frames():
    assert set(main._MTF_WEIGHTS) == {5, 15, 30, 60, 120, 240}
    assert main._MTF_REQUIRED_TIMEFRAMES == frozenset({5, 15, 30, 60, 120, 240})

def test_entry_confirmation_frame_set_has_no_minute_frames():
    assert main.ENTRY_CONFIRMATION_TIMEFRAMES == set()
    assert main.ENTRY_CONFIRMATION_CANDLE_SECONDS == {}

def test_legacy_minute_forecast_module_is_disabled():
    import impulse_forecast
    assert impulse_forecast.build_impulse_forecast({}, "LONG", None) is None
    state, events = impulse_forecast.advance_impulse_forecast({}, None, {}, None)
    assert state["status"] == "DISABLED_BY_MTF_POLICY"
    assert events == []

def test_minute_report_cannot_mutate_existing_scenario_lifecycle():
    from unittest.mock import patch
    snapshot = {"symbol": "TESTUSDT", "timeframe": "MTF", "lifecycle_status": "WAITING_FOR_ENTRY",
                "entry_confirmation_state": "WAITING_FOR_RETEST", "scenario": {"entry_zone_low": 99, "entry_zone_high": 101}}
    state = {"scenarios": {"S": snapshot}, "positions": {}, "alerted": {}}
    with patch.object(main, "_load_runtime_state", return_value=state), patch.object(main, "_save_runtime_state", return_value=None):
        main._update_existing_scenarios({"symbol": "TESTUSDT", "timeframe": "1m", "price": 100,
            "last_closed_candle": {"timestamp": 1, "open": 100, "high": 101, "low": 99, "close": 100}})
    assert snapshot["lifecycle_status"] == "WAITING_FOR_ENTRY"
    assert snapshot["entry_confirmation_state"] == "WAITING_FOR_RETEST"

def test_legacy_forecast_gate_cannot_block_final_mtf_approval_without_minute_source():
    report = {"direction": "LONG BIAS", "final_approved": True,
              "profitability_scenario": {"entry_zone_low": 99.0, "entry_zone_high": 101.0}}
    result = main._apply_active_impulse_forecast_gate(report)
    assert result["status"] == "DISABLED_BY_MTF_POLICY"
    assert report["final_approved"] is True
    assert report["entry_search_diagnostics"]["main_direction_source"] == "SIX_TIMEFRAME_MTF"
    assert report["entry_search_diagnostics"]["entry_zone_low"] == 99.0
