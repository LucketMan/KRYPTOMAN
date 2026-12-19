"""Regression tests for the integrated 1m counter-impulse classifier."""
from impulse_forecast import build_counter_impulse_event


def report(**overrides):
    data = {
        "symbol": "MMTUSDT",
        "timeframe_minutes": 1,
        "core_validation_passed": True,
        "core_technical_contract_passed": True,
        "price": 0.1768,
        "ema20": 0.17746,
        "macd_histogram": -0.00030,
        "market_structure": {"direction": "BEARISH", "swings": ["LH", "LL"], "event": "NONE"},
        "last_closed_candle_timestamp": 1797669467,
    }
    data.update(overrides)
    return data


def test_bearish_counter_impulse_supports_existing_long_continuation():
    event = build_counter_impulse_event(report(), "LONG")
    assert event is not None
    assert event["direction"] == "SHORT"
    assert event["timing_only"] is True


def test_bullish_counter_impulse_supports_existing_short_continuation():
    event = build_counter_impulse_event(
        report(
            price=0.180,
            ema20=0.179,
            macd_histogram=0.0004,
            market_structure={"direction": "BULLISH", "swings": ["HH", "HL"], "event": "NONE"},
        ),
        "SHORT",
    )
    assert event is not None
    assert event["direction"] == "LONG"


def test_incomplete_three_part_alignment_is_rejected():
    assert build_counter_impulse_event(report(macd_histogram=0.0), "LONG") is None
    assert build_counter_impulse_event(report(price=0.178), "LONG") is None
    assert build_counter_impulse_event(
        report(market_structure={"direction": "RANGE_OR_MIXED", "swings": ["LH", "HL"]}),
        "LONG",
    ) is None


def test_validated_timing_does_not_need_standalone_1m_directional_approval():
    event = build_counter_impulse_event(report(core_technical_contract_passed=False), "LONG")
    assert event is not None
    assert event["direction"] == "SHORT"


def test_invalid_or_non_1m_reports_are_rejected():
    assert build_counter_impulse_event(report(core_validation_passed=False), "LONG") is None
    assert build_counter_impulse_event(report(timeframe_minutes=5), "LONG") is None
    assert build_counter_impulse_event(report(), "NEUTRAL") is None
