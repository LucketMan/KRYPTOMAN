"""Regression policy: minute frames are excluded from all trade decisions."""
import main

def test_runtime_scans_only_six_authoritative_timeframes():
    assert main.ANALYSIS_TIMEFRAMES == ("240", "120", "60", "30", "15", "5")
    assert set(main.TIMEFRAME_MINUTES) == {"5", "15", "30", "60", "120", "240"}
    assert main.timeframe_label("1") == "1"
    assert main.timeframe_label("2") == "2"
    assert main.timeframe_label_from_minutes(1) == "1m"  # generic fallback only; not an active configured frame

def test_mtf_weights_and_required_frames_exclude_minute_frames():
    assert set(main._MTF_WEIGHTS) == {5, 15, 30, 60, 120, 240}
    assert main._MTF_REQUIRED_TIMEFRAMES == frozenset({5, 15, 30, 60})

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
    assert report["entry_search_diagnostics"]["main_direction_source"] == "FOUR_MAIN_FRAME_MTF_WITH_OPTIONAL_4H_2H_CONTEXT"
    assert report["entry_search_diagnostics"]["entry_zone_low"] == 99.0


def test_entry_confirmation_text_has_no_minute_candle_or_retest_requirement():
    long_text = main._build_entry_confirmation("LONG BIAS", 99.0, 100.0)
    short_text = main._build_entry_confirmation("SHORT BIAS", 101.0, 102.0)
    for text in (long_text, short_text):
        assert "1m" not in text.lower()
        assert "2m" not in text.lower()
        assert "ретест не требуются" in text
        assert "MTF Entry Zone" in text

def test_persisted_minute_warning_cannot_veto_trade_direction():
    state = {"decision_history": {"BTCUSDT": {"early_market_warning_state": {
        "stage": "DEVELOPING", "direction": "SHORT", "clear_count": 0}}}}
    assert main._active_early_market_warning_opposes(state, "BTCUSDT", "LONG") is False
    assert main._active_early_market_warning_opposes(state, "BTCUSDT", "SHORT") is False

def test_main_no_longer_builds_1m_to_2m_context_in_runtime_scan():
    source = (main.__file__)
    from pathlib import Path
    code = Path(source).read_text(encoding="utf-8")
    assert 'if timeframe == "1":' not in code
    assert "pullback_swing_highs_1m.extend" not in code
    assert "pullback_swing_lows_1m.extend" not in code
    assert "entry_zone_atr = max(safe_float(mtf_structural.get(\"atr14_1m\"))" not in code


def test_main_does_not_load_minute_forecast_runtime_component_or_metadata():
    import sys
    from pathlib import Path
    assert "kryptoman_impulse_forecast" not in sys.modules
    source = Path(main.__file__).read_text(encoding="utf-8")
    assert '("impulse_forecast.py",)' not in source
    assert 'scenario["final_entry_timing_metrics"]' not in source
    assert '"counter_impulse_direction"' not in source
    assert '"counter_impulse_stage"' not in source
    assert '"counter_impulse_depth_atr"' not in source


def test_entry_zone_is_explicitly_prospective_and_not_touch_or_minute_gated():
    from pathlib import Path
    source = Path(main.__file__).read_text(encoding="utf-8")
    assert '"entry_zone_forecast_status": "PROSPECTIVE_MTF_STRUCTURAL_PULLBACK"' in source
    assert '"entry_zone_waits_for_touch": False' in source
    assert '"entry_zone_waits_for_minute_confirmation": False' in source
    assert '"entry_zone_forecast_frames": ["1h", "30m", "15m", "5m"]' in source
