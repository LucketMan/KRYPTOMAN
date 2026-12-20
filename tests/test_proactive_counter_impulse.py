"""Regression tests for observed 1m correction impulses and structural limit zones."""

from main import (
    _build_early_market_warning,
    _validated_countertrend_pullback,
    _is_validated_1m_counter_impulse_event,
    _pullback_entry_candidates,
    _entry_zone_confluence_sources,
    _counter_impulse_depth_atr,
)


def _report(**overrides):
    report = {
        "symbol": "MMTUSDT",
        "timeframe_minutes": 1,
        "price": 0.17680,
        "ema20": 0.17746,
        "macd_histogram": -0.00030,
        "rsi14": 50.18,
        "volume_ratio": 0.79,
        "last_closed_candle_timestamp": 1797669420000,
        "last_closed_candle": {"open": 0.1770, "close": 0.1768},
        "market_structure": {"trend": "BEARISH", "event": "NONE"},
        "decisions_report": {
            "family_directions": {
                "trend": "LONG",
                "momentum": "SHORT",
                "volatility_location": "LONG",
            },
            "score_long": 2.85,
            "score_short": 1.40,
        },
        "microstructure": {},
    }
    report.update(overrides)
    return report


def _mtf(side="LONG"):
    return {
        "multi_timeframe_alignment": {
            "hard_higher_conflict": False,
            "higher_majority_opposition": False,
            "confirmed_senior_reversal": False,
            "timeframes": {
                "5m": {"direction": side},
                "15m": {"direction": side},
                "30m": {"direction": side},
                "1h": {"direction": side},
                "2h": {"direction": side},
                "4h": {"direction": side},
            },
        },
        "indicator_context_mtf": {"structure_events": []},
        "market_structure": {"event": "NONE"},
    }


def test_detects_observed_bearish_counter_impulse_for_long_context():
    event = _build_early_market_warning(_report())
    assert event is not None
    assert event["direction"] == "SHORT"
    assert event["classification"] == "COUNTER_IMPULSE_TIMING_ONLY"
    assert _is_validated_1m_counter_impulse_event(event, "LONG")


def test_detects_observed_bullish_counter_impulse_for_short_context():
    report = _report(
        symbol="BTCUSDT",
        price=101.0,
        ema20=100.0,
        macd_histogram=0.25,
        market_structure={"trend": "BULLISH", "event": "NONE"},
        decisions_report={
            "family_directions": {
                "trend": "SHORT", "momentum": "LONG", "volatility_location": "SHORT"
            },
            "score_long": 1.4, "score_short": 2.85,
        },
    )
    event = _build_early_market_warning(report)
    assert event is not None
    assert event["direction"] == "LONG"
    assert _is_validated_1m_counter_impulse_event(event, "SHORT")


def test_1m_family_vote_without_opposing_structure_is_not_a_counter_impulse():
    report = _report(market_structure={"trend": "BULLISH", "event": "NONE"})
    assert _build_early_market_warning(report) is None


def test_overextension_alone_does_not_forecast_a_counter_impulse():
    report = _report(
        price=0.18160,
        ema20=0.17671,
        macd_histogram=0.00047,
        atr14=0.00238,
        rsi14=68.73,
        stochastic=90.5,
        market_structure={"trend": "RANGE_OR_MIXED", "event": "BOS_BULLISH"},
        microstructure={"keltner": {"status": "READY", "upper": 0.18096, "direction": "LONG", "expanding": True}},
        decisions_report={
            "family_directions": {"trend": "LONG", "momentum": "LONG", "volatility_location": "LONG"},
            "score_long": 5.64, "score_short": 0.0,
        },
    )
    assert _build_early_market_warning(report) is None


def test_counter_impulse_is_only_context_and_cannot_change_mtf_direction():
    event = _build_early_market_warning(_report())
    assert _validated_countertrend_pullback(_mtf("LONG"), "LONG", event) is True
    assert _validated_countertrend_pullback(_mtf("SHORT"), "SHORT", event) is False


def test_missing_or_conflicting_mtf_blocks_counter_impulse_context():
    event = _build_early_market_warning(_report())
    assert _validated_countertrend_pullback({}, "LONG", event) is False
    blocked = _mtf("LONG")
    blocked["multi_timeframe_alignment"]["hard_higher_conflict"] = True
    assert _validated_countertrend_pullback(blocked, "LONG", event) is False


def test_confirmed_opposite_structure_break_blocks_correction_context():
    event = _build_early_market_warning(_report())
    report = _mtf("LONG")
    report["indicator_context_mtf"]["structure_events"] = [
        {"event": "CHOCH_BEARISH", "timeframe": "15m"}
    ]
    assert _validated_countertrend_pullback(report, "LONG", event) is False


def test_long_and_short_limit_zones_use_confirmed_1m_swings_only():
    long_report = {
        "pullback_entry_context": {"status": "CANDIDATE_CORRECTIVE_PULLBACK"},
        "swing_lows_1m": [99.2, 98.8, 95.0],
    }
    short_report = {
        "pullback_entry_context": {"status": "CANDIDATE_CORRECTIVE_PULLBACK"},
        "swing_highs_1m": [100.8, 101.2, 105.0],
    }
    long_candidates = _pullback_entry_candidates(long_report, is_long=True, price=100.0, atr=0.5)
    short_candidates = _pullback_entry_candidates(short_report, is_long=False, price=100.0, atr=0.5)
    assert long_candidates and long_candidates[0][1] == 99.2
    assert short_candidates and short_candidates[0][1] == 100.8


def test_no_pullback_context_or_unreasonably_distant_swing_creates_no_zone():
    assert not _pullback_entry_candidates(
        {"swing_lows_1m": [99.2]}, is_long=True, price=100.0, atr=0.5
    )
    assert not _pullback_entry_candidates(
        {
            "pullback_entry_context": {"status": "CANDIDATE_CORRECTIVE_PULLBACK"},
            "swing_lows_1m": [95.0],
        },
        is_long=True, price=100.0, atr=0.5
    )

def test_direction_matched_1m_liquidity_sweep_can_define_a_correction_endpoint():
    long_report = {
        "mtf_structural_levels": {
            "atr14_1m": 0.2,
            "liquidity_sweep_1m": {
                "status": "READY", "event": "LIQUIDITY_SWEEP_LOW",
                "direction": "LONG", "swept_level": 99.6,
            },
        },
    }
    short_report = {
        "mtf_structural_levels": {
            "atr14_1m": 0.2,
            "liquidity_sweep_1m": {
                "status": "READY", "event": "LIQUIDITY_SWEEP_HIGH",
                "direction": "SHORT", "swept_level": 100.4,
            },
        },
    }
    long_candidates = _pullback_entry_candidates(long_report, is_long=True, price=100.0, atr=0.5)
    short_candidates = _pullback_entry_candidates(short_report, is_long=False, price=100.0, atr=0.5)
    assert any(item[2] == "1M_LIQUIDITY_SWEEP" and item[1] == 99.6 for item in long_candidates)
    assert any(item[2] == "1M_LIQUIDITY_SWEEP" and item[1] == 100.4 for item in short_candidates)


def test_entry_zone_confluence_aggregates_structure_swing_and_liquidity_sources():
    report = {
        "support_levels": [99.0],
        "mtf_structural_levels": {
            "atr14_1m": 0.2,
            "swing_lows_1m": [99.04],
            "liquidity_sweep_1m": {
                "status": "READY", "event": "LIQUIDITY_SWEEP_LOW",
                "direction": "LONG", "swept_level": 99.02,
            },
        },
    }
    sources = _entry_zone_confluence_sources(report, 99.03, is_long=True, atr=0.5)
    assert "SUPPORT_RESISTANCE" in sources
    assert "1M_PULLBACK_SWING" in sources
    assert "1M_LIQUIDITY_SWEEP" in sources


def test_counter_impulse_depth_is_measured_against_confirmed_1m_pivot_and_atr():
    report = {
        "mtf_structural_levels": {
            "swing_highs_1m": [101.0, 102.0],
            "swing_lows_1m": [98.0],
        },
    }
    long_depth = _counter_impulse_depth_atr(report, "LONG", price=100.0, atr=0.25)
    short_depth = _counter_impulse_depth_atr(report, "SHORT", price=100.0, atr=0.25)
    assert long_depth["counter_impulse_direction"] == "SHORT"
    assert long_depth["reference_swing_price"] == 101.0
    assert long_depth["depth_atr"] == 4.0
    assert short_depth["counter_impulse_direction"] == "LONG"
    assert short_depth["reference_swing_price"] == 98.0
    assert short_depth["depth_atr"] == 8.0


def test_mtf_structural_entry_candidates_do_not_require_1m_counter_impulse():
    from main import _pullback_entry_candidates

    long_report = {
        "support_levels": [99.2],
        "mtf_structural_levels": {"supports": [99.2], "swing_lows": [99.1]},
    }
    short_report = {
        "resistance_levels": [100.8],
        "mtf_structural_levels": {"resistances": [100.8], "swing_highs": [100.9]},
    }
    assert any(item[2] == "MTF_SUPPORT_RESISTANCE" for item in
               _pullback_entry_candidates(long_report, is_long=True, price=100.0, atr=0.5))
    assert any(item[2] == "MTF_SWING_STRUCTURE" for item in
               _pullback_entry_candidates(short_report, is_long=False, price=100.0, atr=0.5))
