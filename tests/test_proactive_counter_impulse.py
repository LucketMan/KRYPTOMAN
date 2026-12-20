"""Regression coverage for proactive six-frame MTF entry-zone logic; minute inputs are inert."""
from main import (
    _build_early_market_warning, _validated_countertrend_pullback,
    _pullback_entry_candidates, _entry_zone_confluence_sources,
    _counter_impulse_depth_atr,
)

def test_minute_early_warning_is_disabled():
    assert _build_early_market_warning({"timeframe_minutes": 1}) is None
    assert _build_early_market_warning({"timeframe_minutes": 2}) is None

def test_minute_countertrend_event_cannot_create_pullback_context():
    event = {"direction": "SHORT", "classification": "COUNTER_IMPULSE_TIMING_ONLY",
             "evidence": ["COUNTER_IMPULSE_STRUCTURE_EMA20_MACD_ALIGNMENT"]}
    assert _validated_countertrend_pullback({}, "LONG", event) is False
    assert _validated_countertrend_pullback({}, "SHORT", event) is False

def test_minute_counter_impulse_depth_is_disabled():
    report = {"mtf_structural_levels": {"swing_highs_1m": [101], "swing_lows_1m": [98]}}
    assert _counter_impulse_depth_atr(report, "LONG", 100, 0.25) is None
    assert _counter_impulse_depth_atr(report, "SHORT", 100, 0.25) is None

def test_long_and_short_entry_candidates_ignore_minute_swing_and_liquidity_data():
    long_report = {"swing_lows_1m": [99.2], "mtf_structural_levels": {
        "swing_lows_1m": [99.1], "atr14_1m": 0.2,
        "liquidity_sweep_1m": {"status":"READY","event":"LIQUIDITY_SWEEP_LOW","direction":"LONG","swept_level":99.6}}}
    short_report = {"swing_highs_1m": [100.8], "mtf_structural_levels": {
        "swing_highs_1m": [100.9], "atr14_1m": 0.2,
        "liquidity_sweep_1m": {"status":"READY","event":"LIQUIDITY_SWEEP_HIGH","direction":"SHORT","swept_level":100.4}}}
    assert _pullback_entry_candidates(long_report, is_long=True, price=100, atr=.5) == []
    assert _pullback_entry_candidates(short_report, is_long=False, price=100, atr=.5) == []

def test_mtf_support_resistance_and_confirmed_swings_create_entry_candidates_without_minute_data():
    long_report = {"support_levels":[99.2],"mtf_structural_levels":{"supports":[99.2],"swing_lows":[99.1]}}
    short_report = {"resistance_levels":[100.8],"mtf_structural_levels":{"resistances":[100.8],"swing_highs":[100.9]}}
    assert any(x[2]=="MTF_SUPPORT_RESISTANCE" for x in _pullback_entry_candidates(long_report,is_long=True,price=100,atr=.5))
    assert any(x[2]=="MTF_SWING_STRUCTURE" for x in _pullback_entry_candidates(short_report,is_long=False,price=100,atr=.5))

def test_entry_confluence_ignores_minute_swing_and_sweep_sources():
    report = {"mtf_structural_levels":{"swing_lows_1m":[99.03],"atr14_1m":.2,
        "liquidity_sweep_1m":{"status":"READY","event":"LIQUIDITY_SWEEP_LOW","direction":"LONG","swept_level":99.02}}}
    assert _entry_zone_confluence_sources(report,99.03,is_long=True,atr=.5) == []

def test_structural_confluence_reports_support_and_mtf_swing():
    report={"support_levels":[99.0],"mtf_structural_levels":{"supports":[99.0],"swing_lows":[99.02]}}
    sources=_entry_zone_confluence_sources(report,99.01,is_long=True,atr=.5)
    assert "SUPPORT_RESISTANCE" in sources
    assert "MTF_SWING_STRUCTURE" in sources
    assert "1M_PULLBACK_SWING" not in sources
    assert "1M_LIQUIDITY_SWEEP" not in sources

def test_minute_only_data_never_makes_zone_candidate():
    assert not _pullback_entry_candidates({"swing_lows_1m":[99.2]},is_long=True,price=100,atr=.5)
    assert not _pullback_entry_candidates({"swing_highs_1m":[100.8]},is_long=False,price=100,atr=.5)
