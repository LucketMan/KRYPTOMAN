"""Policy regression: minute frames are excluded from all trade decisions."""
import main

def test_runtime_scans_only_six_authoritative_timeframes():
    assert main.ANALYSIS_TIMEFRAMES == ("240", "120", "60", "30", "15", "5")
    assert set(main.TIMEFRAME_MINUTES) == {"5", "15", "30", "60", "120", "240"}

def test_mtf_weights_and_required_frames_exclude_minute_frames():
    assert set(main._MTF_WEIGHTS) == {5, 15, 30, 60, 120, 240}
    assert main._MTF_REQUIRED_TIMEFRAMES == frozenset({5, 15, 30, 60, 120, 240})

def test_entry_confirmation_frame_set_has_no_minute_frames():
    assert main.ENTRY_CONFIRMATION_TIMEFRAMES == {"5m", "15m", "30m", "1h", "2h", "4h"}
    assert "1m" not in main.ENTRY_CONFIRMATION_CANDLE_SECONDS
    assert "2m" not in main.ENTRY_CONFIRMATION_CANDLE_SECONDS

def test_minute_aggregation_and_warning_helpers_are_disabled():
    assert main._aggregate_closed_1m_to_2m([], 0)["valid"] is False
    assert main._build_early_market_warning({"timeframe_minutes": 1}) is None
    state, event = main._advance_early_market_warning_state({}, {}, 123)
    assert state["stage"] == "DISABLED_BY_MTF_POLICY" and event is None
    assert main._emit_early_market_warnings([{"timeframe_minutes": 1}])["warnings_queued"] == 0

def test_legacy_minute_forecast_module_is_disabled():
    import impulse_forecast
    assert impulse_forecast.build_impulse_forecast({}, "LONG", None) is None
    state, events = impulse_forecast.advance_impulse_forecast({}, None, {}, None)
    assert state["status"] == "DISABLED_BY_MTF_POLICY"
    assert events == []
