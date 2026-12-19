"""Regression tests for the 1m counter-impulse timing detector."""

from main import (
    _build_early_market_warning,
    _validated_countertrend_pullback,
    _is_validated_1m_counter_impulse_event,
)
from impulse_forecast import build_impulse_forecast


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


def test_detects_bearish_counter_impulse_even_when_1m_family_vote_is_long():
    event = _build_early_market_warning(_report())

    assert event is not None
    assert event["direction"] == "SHORT"
    assert event["classification"] == "COUNTER_IMPULSE_TIMING_ONLY"
    assert "COUNTER_IMPULSE_STRUCTURE_EMA20_MACD_ALIGNMENT" in event["evidence"]


def test_detects_bullish_counter_impulse_for_short_continuation_symmetrically():
    report = _report(
        symbol="BTCUSDT",
        price=101.0,
        ema20=100.0,
        macd_histogram=0.25,
        market_structure={"trend": "BULLISH", "event": "NONE"},
        decisions_report={
            "family_directions": {"trend": "SHORT", "momentum": "LONG", "volatility_location": "SHORT"},
            "score_long": 1.4,
            "score_short": 2.85,
        },
    )

    event = _build_early_market_warning(report)

    assert event is not None
    assert event["direction"] == "LONG"
    assert event["classification"] == "COUNTER_IMPULSE_TIMING_ONLY"


def test_does_not_infer_counter_impulse_without_price_and_momentum_alignment():
    report = _report(price=0.1780)

    event = _build_early_market_warning(report)

    # The 1m family votes alone are not enough without independent event evidence.
    assert event is None


def test_counter_impulse_detector_is_limited_to_one_minute():
    report = _report(timeframe_minutes=5)

    assert _build_early_market_warning(report) is None



def test_forecasts_bearish_pullback_before_a_counter_direction_candle_sequence():
    report = _report(
        symbol="MMTUSDT",
        price=0.18160,
        ema20=0.17671,
        macd_histogram=0.00047,
        atr14=0.00238,
        rsi14=68.73,
        stochastic=90.5,
        market_structure={"trend": "RANGE_OR_MIXED", "event": "BOS_BULLISH"},
        microstructure={
            "keltner": {
                "status": "READY",
                "upper": 0.18096,
                "lower": 0.17246,
                "direction": "LONG",
                "expanding": True,
            }
        },
        decisions_report={
            "family_directions": {
                "trend": "LONG",
                "momentum": "LONG",
                "volatility_location": "LONG",
            },
            "score_long": 5.64,
            "score_short": 0.0,
        },
    )

    event = _build_early_market_warning(report)

    assert event is not None
    assert event["direction"] == "SHORT"
    assert event["classification"] == "PROACTIVE_COUNTER_IMPULSE_FORECAST"
    assert event["prevailing_1m_direction"] == "LONG"
    assert event["extension_flags_passed"] == 4


def test_forecasts_bullish_pullback_before_a_counter_direction_candle_sequence():
    report = _report(
        symbol="BTCUSDT",
        price=96.0,
        ema20=100.0,
        macd_histogram=-0.2,
        atr14=2.0,
        rsi14=30.0,
        stochastic=8.0,
        market_structure={"trend": "RANGE_OR_MIXED", "event": "BOS_BEARISH"},
        microstructure={
            "keltner": {
                "status": "READY",
                "upper": 103.0,
                "lower": 96.5,
                "direction": "SHORT",
                "expanding": True,
            }
        },
        decisions_report={
            "family_directions": {
                "trend": "SHORT",
                "momentum": "SHORT",
                "volatility_location": "SHORT",
            },
            "score_long": 0.0,
            "score_short": 5.64,
        },
    )

    event = _build_early_market_warning(report)

    assert event is not None
    assert event["direction"] == "LONG"
    assert event["classification"] == "PROACTIVE_COUNTER_IMPULSE_FORECAST"
    assert event["prevailing_1m_direction"] == "SHORT"
    assert event["extension_flags_passed"] == 4


def test_does_not_forecast_pullback_from_only_one_or_two_extension_flags():
    report = _report(
        price=0.1780,
        ema20=0.17746,
        atr14=0.00238,
        rsi14=60.0,
        stochastic=75.0,
        microstructure={"keltner": {"status": "READY", "upper": 0.1800}},
    )

    event = _build_early_market_warning(report)

    assert event is None or event["classification"] != "PROACTIVE_COUNTER_IMPULSE_FORECAST"



def test_proactive_overextension_event_builds_a_real_structural_long_entry_zone():
    report = _report(
        symbol="MMTUSDT",
        price=0.18160,
        ema20=0.17671,
        macd_histogram=0.00047,
        atr14=0.00238,
        rsi14=68.73,
        stochastic=90.5,
        last_closed_candle_timestamp=1797669420000,
        last_closed_candle={
            "timestamp": 1797669420000,
            "open": 0.1814,
            "high": 0.1818,
            "low": 0.1812,
            "close": 0.1816,
        },
        market_structure={
            "trend": "RANGE_OR_MIXED",
            "event": "BOS_BULLISH",
            "swing_lows": [0.1798, 0.1799, 0.1808],
            "swing_highs": [0.1818, 0.1825],
        },
        support_levels=[0.1798, 0.1799, 0.1808],
        resistance_levels=[0.1820, 0.1825],
        core_validation_passed=True,
        core_technical_contract_passed=False,
        microstructure={
            "keltner": {
                "status": "READY",
                "upper": 0.18096,
                "lower": 0.17246,
                "direction": "LONG",
                "expanding": True,
            }
        },
        decisions_report={
            "family_directions": {
                "trend": "LONG",
                "momentum": "LONG",
                "volatility_location": "LONG",
            },
            "score_long": 5.64,
            "score_short": 0.0,
        },
    )

    event = _build_early_market_warning(report)
    forecast = build_impulse_forecast(report, "LONG", event)

    assert event is not None
    assert event["classification"] == "PROACTIVE_COUNTER_IMPULSE_FORECAST"
    assert event["direction"] == "SHORT"
    assert forecast is not None
    assert forecast["trade_direction"] == "LONG"
    assert forecast["impulse_direction"] == "SHORT"
    assert forecast["target_basis"].startswith("1M_CONFIRMED_STRUCTURE")
    assert forecast["entry_zone_high"] < report["price"]


def test_proactive_forecast_is_blocked_by_opposing_confirmed_1m_structure():
    report = _report(
        price=0.18160,
        ema20=0.17671,
        macd_histogram=0.00047,
        atr14=0.00238,
        rsi14=68.73,
        stochastic=90.5,
        market_structure={"trend": "BEARISH", "event": "NONE"},
        microstructure={
            "keltner": {
                "status": "READY",
                "upper": 0.18096,
                "lower": 0.17246,
                "direction": "LONG",
                "expanding": True,
            }
        },
        decisions_report={
            "family_directions": {
                "trend": "LONG",
                "momentum": "LONG",
                "volatility_location": "LONG",
            },
            "score_long": 5.64,
            "score_short": 0.0,
        },
    )

    event = _build_early_market_warning(report)

    assert event is None or event["classification"] != "PROACTIVE_COUNTER_IMPULSE_FORECAST"


def _approved_mtf_report(side="LONG"):
    return {
        "multi_timeframe_alignment": {
            "hard_higher_conflict": False,
            "higher_majority_opposition": False,
            "confirmed_senior_reversal": False,
            "timeframes": {
                "5m": {"direction": side},
                "15m": {"direction": side},
                "30m": {"direction": side},
            },
        },
        "market_structure": {"event": "NONE"},
    }


def test_only_explicit_three_factor_counter_impulse_can_prepare_pullback_zone():
    event = _build_early_market_warning(_report())
    assert event is not None
    assert _validated_countertrend_pullback(_approved_mtf_report("LONG"), "LONG", event) is True


def test_generic_1m_family_warning_cannot_prepare_pullback_zone():
    event = {
        "direction": "SHORT",
        "stage": "DEVELOPING REVERSAL",
        "classification": "EARLY_MARKET_CONTEXT",
        "evidence": ["DIRECTIONAL_VOLUME_SPIKE_2.0X"],
    }
    assert _validated_countertrend_pullback(_approved_mtf_report("LONG"), "LONG", event) is False


def test_proactive_forecast_requires_three_of_four_extension_facts_and_matching_base_side():
    valid = {
        "direction": "SHORT",
        "classification": "PROACTIVE_COUNTER_IMPULSE_FORECAST",
        "prevailing_1m_direction": "LONG",
        "extension_flags_passed": 3,
    }
    assert _validated_countertrend_pullback(_approved_mtf_report("LONG"), "LONG", valid) is True
    assert _validated_countertrend_pullback(
        _approved_mtf_report("LONG"), "LONG", {**valid, "extension_flags_passed": 2}
    ) is False
    assert _validated_countertrend_pullback(
        _approved_mtf_report("LONG"), "LONG", {**valid, "prevailing_1m_direction": "SHORT"}
    ) is False


def test_missing_or_conflicting_mtf_still_blocks_counter_impulse_forecast():
    event = _build_early_market_warning(_report())
    blocked = _approved_mtf_report("LONG")
    blocked["multi_timeframe_alignment"]["hard_higher_conflict"] = True
    assert _validated_countertrend_pullback(blocked, "LONG", event) is False
    assert _validated_countertrend_pullback({}, "LONG", event) is False


def test_generic_early_warning_is_not_admissible_for_forecast_lifecycle():
    generic = {
        "direction": "SHORT",
        "classification": "EARLY_MARKET_CONTEXT",
        "evidence": ["DIRECTIONAL_VOLUME_SPIKE_2.0X"],
    }
    assert _is_validated_1m_counter_impulse_event(generic, "LONG") is False


def test_active_forecast_lifecycle_accepts_only_matching_counter_impulse_classification():
    counter = {
        "direction": "SHORT",
        "classification": "COUNTER_IMPULSE_TIMING_ONLY",
        "evidence": ["COUNTER_IMPULSE_STRUCTURE_EMA20_MACD_ALIGNMENT"],
    }
    proactive = {
        "direction": "SHORT",
        "classification": "PROACTIVE_COUNTER_IMPULSE_FORECAST",
        "prevailing_1m_direction": "LONG",
        "extension_flags_passed": 3,
    }
    assert _is_validated_1m_counter_impulse_event(counter, "LONG") is True
    assert _is_validated_1m_counter_impulse_event(proactive, "LONG") is True
    assert _is_validated_1m_counter_impulse_event(proactive, "SHORT") is False


def test_original_mmt_1m_log_counter_impulse_builds_zone_without_1m_directional_vote():
    # Regression based on the supplied 1 (10) runtime log:
    # bearish LH/LL + price below EMA20 + negative MACD histogram, while the
    # 1m family-majority still leaned LONG and standalone 1m technical approval
    # was false. This must prepare timing only for an already-approved MTF LONG.
    report = _report(
        symbol="MMTUSDT",
        price=0.17680,
        ema20=0.17746,
        macd_histogram=-0.00030,
        atr14=0.00132,
        core_validation_passed=True,
        core_technical_contract_passed=False,
        last_closed_candle_timestamp=1797669420000,
        last_closed_candle={
            "timestamp": 1797669420000,
            "open": 0.1770,
            "high": 0.1772,
            "low": 0.1766,
            "close": 0.1768,
        },
        market_structure={
            "trend": "BEARISH",
            "event": "NONE",
            "labels": ["LH", "LL"],
            "swing_lows": [0.1750, 0.1763, 0.1765],
            "swing_highs": [0.1795, 0.1796, 0.1798],
        },
        support_levels=[0.1750, 0.1763, 0.1765],
        resistance_levels=[0.1795, 0.1796, 0.1798],
    )
    event = _build_early_market_warning(report)
    assert event is not None
    assert event["classification"] == "COUNTER_IMPULSE_TIMING_ONLY"
    assert event["direction"] == "SHORT"
    assert _validated_countertrend_pullback(_approved_mtf_report("LONG"), "LONG", event) is True
    forecast = build_impulse_forecast(report, "LONG", event)
    assert forecast is not None
    assert forecast["trade_direction"] == "LONG"
    assert forecast["impulse_direction"] == "SHORT"
    assert forecast["entry_zone_high"] < report["price"]


def test_same_side_bullish_1m_continuation_does_not_mask_proactive_short_pullback_forecast():
    report = _report(
        symbol="MMTUSDT",
        price=0.18380,
        ema20=0.18125,
        macd_histogram=0.00007,
        atr14=0.00212,
        rsi14=68.86277,
        stochastic=86.4,
        last_closed_candle_timestamp=1797673500000,
        last_closed_candle={
            "timestamp": 1797673500000,
            "open": 0.1837,
            "high": 0.1840,
            "low": 0.1835,
            "close": 0.1838,
        },
        market_structure={
            "trend": "BULLISH",
            "event": "BOS_BULLISH",
            "swing_lows": [0.1799, 0.1808],
            "swing_highs": [0.1846],
        },
        support_levels=[0.1799, 0.1808, 0.1846],
        resistance_levels=[],
        core_validation_passed=True,
        core_technical_contract_passed=True,
        microstructure={
            "keltner": {
                "status": "READY",
                "upper": 0.18424,
                "lower": 0.17826,
                "direction": "NEUTRAL",
                "expanding": False,
            }
        },
        decisions_report={
            "family_directions": {
                "trend": "LONG",
                "momentum": "LONG",
                "volatility_location": "LONG",
            },
            "score_long": 4.5875,
            "score_short": 0.0,
        },
    )

    event = _build_early_market_warning(report)
    forecast = build_impulse_forecast(report, "LONG", event)

    assert event is not None
    assert event["direction"] == "SHORT"
    assert event["classification"] == "PROACTIVE_COUNTER_IMPULSE_FORECAST"
    assert event["prevailing_1m_direction"] == "LONG"
    assert event["extension_flags_passed"] >= 3
    assert forecast is not None
    assert forecast["trade_direction"] == "LONG"
    assert forecast["impulse_direction"] == "SHORT"
    assert forecast["entry_zone_high"] < report["price"]
