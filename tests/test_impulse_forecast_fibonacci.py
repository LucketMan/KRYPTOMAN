"""Focused unit tests for the causal Fibonacci input/ATR helpers."""
from fibonacci import _timestamp_ms, _validated_series, _true_ranges, _atr_at


def candle(timestamp, **overrides):
    item = {
        "timestamp": timestamp, "open": 100.0, "high": 102.0,
        "low": 99.0, "close": 101.0, "volume": 12.0, "closed": True,
    }
    item.update(overrides)
    return item


def test_timestamp_parser_accepts_seconds_milliseconds_and_iso_utc():
    assert _timestamp_ms(1_700_000_000) == 1_700_000_000_000
    assert _timestamp_ms(1_700_000_000_000) == 1_700_000_000_000
    assert _timestamp_ms("2027-01-01T00:00:00Z") is not None


def test_timestamp_parser_rejects_boolean_and_invalid_values():
    assert _timestamp_ms(True) is None
    assert _timestamp_ms(None) is None
    assert _timestamp_ms("not-a-timestamp") is None


def test_validated_series_accepts_ordered_closed_ohlcv():
    result = _validated_series([
        candle(1_700_000_000_000),
        candle(1_700_000_060_000, close=100.5),
    ])
    assert result is not None
    assert result["close"] == [101.0, 100.5]
    assert len(result["timestamp"]) == 2


def test_validated_series_rejects_unclosed_or_nonchronological_candles():
    assert _validated_series([candle(1_700_000_000_000, closed=False)]) is None
    assert _validated_series([
        candle(1_700_000_060_000), candle(1_700_000_000_000)
    ]) is None


def test_atr_seed_and_wilder_update_are_causal():
    ranges = [1.0, 2.0, 3.0, 4.0]
    assert _atr_at(ranges, 0, 2) is None
    assert _atr_at(ranges, 1, 2) == 1.5
    assert _atr_at(ranges, 2, 2) == 2.25
    assert _atr_at(ranges, 3, 2) == 3.125


def test_true_ranges_use_previous_close_and_validate_lengths():
    assert _true_ranges([10.0, 12.0], [8.0, 9.0], [9.0, 11.0]) == [2.0, 3.0]
    assert _true_ranges([10.0], [], [9.0]) == []
