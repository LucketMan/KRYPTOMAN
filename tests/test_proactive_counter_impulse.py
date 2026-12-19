"""Regression tests for the 1m counter-impulse timing detector."""

from main import _build_early_market_warning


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
            "family_directions": {"trend": "SHORT", "momentum": "LONG"},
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

    # Existing family-based warning may still be emitted, but it must not be
    # mislabeled as a structural counter-impulse.
    assert event is not None
    assert event["classification"] == "EARLY_MARKET_CONTEXT"
    assert event["direction"] == "LONG"


def test_counter_impulse_detector_is_limited_to_one_minute():
    report = _report(timeframe_minutes=5)

    assert _build_early_market_warning(report) is None
