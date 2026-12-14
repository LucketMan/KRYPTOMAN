"""KRYPTONITE AI — deterministic Fibonacci swing engine, version 4.4.0.

Consumes completed OHLC candles in chronological order. Detects confirmed,
alternating pivots and selects the latest qualifying impulse. ATR is causal;
impulse efficiency uses a close-to-close path ending exactly at the second
pivot (so it does not charge post-pivot movement). No network, trading,
execution, or LLM dependencies. Compatible with CORE_MODELS v2.1.
"""
from __future__ import annotations

from datetime import datetime, timezone
from math import isfinite
from typing import Any, Optional

from models import FibonacciLevels

VERSION = "4.4.0"
RETRACEMENT_RATIOS = (0.236, 0.382, 0.500, 0.618, 0.786)
EXTENSION_RATIOS = (1.272, 1.618, 2.000, 2.618)
ATR_PERIOD = 14
MAX_GAP_MULTIPLE = 1_000_000.0
DEFAULT_MIN_RANGE_ATR = 0.5
DEFAULT_MIN_IMPULSE_EFFICIENCY = 0.20


def _finite_number(value: Any) -> Optional[float]:
    if isinstance(value, bool) or value is None:
        return None
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return number if isfinite(number) else None


def _timestamp_ms(value: Any) -> Optional[int]:
    """Convert Unix seconds/ms, datetime, or ISO-8601 to Unix milliseconds."""
    if isinstance(value, bool) or value is None:
        return None
    try:
        if isinstance(value, datetime):
            dt = value if value.tzinfo is not None else value.replace(tzinfo=timezone.utc)
            raw = dt.timestamp() * 1000.0
        elif isinstance(value, str):
            value = value.strip()
            if not value:
                return None
            numeric = _finite_number(value)
            if numeric is not None:
                raw = numeric
            else:
                dt = datetime.fromisoformat(value[:-1] + "+00:00" if value.endswith(("Z", "z")) else value)
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
                raw = dt.timestamp() * 1000.0
        else:
            numeric = _finite_number(value)
            if numeric is None:
                return None
            raw = numeric
    except (ValueError, TypeError, OverflowError, OSError):
        return None
    if not isfinite(raw) or raw <= 0:
        return None
    if raw < 10_000_000_000:
        raw *= 1000.0
    if raw > 253_402_300_799_000:
        return None
    return int(raw)


def _validated_series(candles: list[dict]) -> Optional[dict[str, list]]:
    if not candles:
        return None
    opens: list[float] = []
    highs: list[float] = []
    lows: list[float] = []
    closes: list[float] = []
    timestamps: list[int] = []
    volumes: list[Optional[float]] = []
    previous = 0
    for candle in candles:
        if not isinstance(candle, dict):
            return None
        # A missing/invalid primary timestamp may fall back to Bybit's `start`.
        timestamp = _timestamp_ms(candle.get("timestamp"))
        if timestamp is None:
            timestamp = _timestamp_ms(candle.get("start"))
        values = [_finite_number(candle.get(k)) for k in ("open", "high", "low", "close")]
        op, high, low, close = values
        if timestamp is None or any(v is None or v <= 0 for v in values):
            return None
        if high < low or high < max(op, close) or low > min(op, close):
            return None
        if timestamp <= previous:
            return None
        volume: Optional[float] = None
        if "volume" in candle:
            volume = _finite_number(candle.get("volume"))
            if volume is None or volume < 0:
                return None
        for closed_key in ("closed", "is_closed"):
            if closed_key in candle and not isinstance(candle[closed_key], bool):
                return None
            if candle.get(closed_key) is False:
                return None
        previous = timestamp
        timestamps.append(timestamp)
        opens.append(float(op)); highs.append(float(high)); lows.append(float(low)); closes.append(float(close))
        volumes.append(volume)
    return {"open": opens, "high": highs, "low": lows, "close": closes,
            "timestamp": timestamps, "volume": volumes}


def _true_ranges(highs: list[float], lows: list[float], closes: list[float]) -> list[float]:
    if not (len(highs) == len(lows) == len(closes)):
        return []
    result: list[float] = []
    for i, (high, low) in enumerate(zip(highs, lows)):
        previous_close = closes[i - 1] if i else closes[0]
        tr = max(high - low, abs(high - previous_close), abs(low - previous_close))
        if not isfinite(tr) or tr < 0:
            return []
        result.append(tr)
    return result


def _atr_at(true_ranges: list[float], index: int, period: int) -> Optional[float]:
    """Wilder ATR at index, seeded by the first-period SMA.

    The calculation is strictly causal: it reads TR[0:index] only and returns
    None until a complete seed window exists. Replaying from the beginning
    makes the value deterministic for a given candle history.
    """
    if isinstance(index, bool) or not isinstance(index, int) or index < 0:
        return None
    if isinstance(period, bool) or not isinstance(period, int) or period < 2:
        return None
    if index >= len(true_ranges) or index < period - 1:
        return None
    values = true_ranges[:index + 1]
    if any(not isinstance(v, (int, float)) or isinstance(v, bool)
           or not isfinite(v) or v < 0 for v in values):
        return None
    try:
        atr = sum(values[:period]) / period
        if not isfinite(atr):
            return None
        for tr in values[period:index + 1]:
            atr = ((period - 1) * atr + tr) / period
            if not isfinite(atr):
                return None
    except (OverflowError, TypeError, ValueError):
        return None
    return atr if atr > 0 else None



def _atr_series(true_ranges: list[float], period: int) -> list[Optional[float]]:
    """Compute causal Wilder ATR values in one pass (O(n))."""
    if (isinstance(period, bool) or not isinstance(period, int) or period < 2
            or any(not isinstance(v, (int, float)) or isinstance(v, bool)
                   or not isfinite(v) or v < 0 for v in true_ranges)):
        return []
    result: list[Optional[float]] = [None] * len(true_ranges)
    if len(true_ranges) < period:
        return result
    try:
        atr = sum(true_ranges[:period]) / period
        if not isfinite(atr):
            return []
        result[period - 1] = atr if atr > 0 else None
        for i in range(period, len(true_ranges)):
            atr = ((period - 1) * atr + true_ranges[i]) / period
            if not isfinite(atr):
                return []
            result[i] = atr if atr > 0 else None
    except (OverflowError, TypeError, ValueError):
        return []
    return result


def _find_swing_points_from_series(series: dict[str, list], left: int, right: int) -> list[tuple[int, str, float]]:
    """Find confirmed pivots; plateau pivot is its deterministic midpoint."""
    highs, lows = series["high"], series["low"]
    raw: list[tuple[int, str, float]] = []

    def sliding_extrema(prices: list[float], window: int, want_min: bool) -> list[float]:
        """Return extrema for every full fixed-width window in O(n) time."""
        from collections import deque
        if window <= 0 or window > len(prices):
            return []
        queue = deque()
        output: list[float] = []
        for i, value in enumerate(prices):
            while queue and queue[0] <= i - window:
                queue.popleft()
            if want_min:
                while queue and prices[queue[-1]] >= value:
                    queue.pop()
            else:
                while queue and prices[queue[-1]] <= value:
                    queue.pop()
            queue.append(i)
            if i >= window - 1:
                output.append(prices[queue[0]])
        return output

    def collect(prices: list[float], kind: str, is_high: bool) -> None:
        n = len(prices)
        if not n:
            return
        left_min = sliding_extrema(prices, left, True)
        left_max = sliding_extrema(prices, left, False)
        right_min = sliding_extrema(prices, right, True)
        right_max = sliding_extrema(prices, right, False)

        i = 0
        while i < n:
            start = i
            value = prices[i]
            while i + 1 < n and prices[i + 1] == value:
                i += 1
            end = i
            i += 1
            if start < left or end + right >= n:
                continue
            # A left window starts at start-left; a right window starts at end+1.
            li = start - left
            ri = end + 1
            if is_high:
                neighbour_max = max(left_max[li], right_max[ri])
                neighbour_min = min(left_min[li], right_min[ri])
                valid = value >= neighbour_max and value > neighbour_min
            else:
                neighbour_min = min(left_min[li], right_min[ri])
                neighbour_max = max(left_max[li], right_max[ri])
                valid = value <= neighbour_min and value < neighbour_max
            if valid:
                raw.append(((start + end) // 2, kind, value))

    collect(highs, "HIGH", True)
    collect(lows, "LOW", False)
    raw.sort(key=lambda p: (p[0], p[1]))
    by_index: dict[int, list[tuple[int, str, float]]] = {}
    for point in raw:
        by_index.setdefault(point[0], []).append(point)
    filtered = [items[0] for _, items in sorted(by_index.items()) if len(items) == 1]
    alternating: list[tuple[int, str, float]] = []
    for point in filtered:
        if not alternating or alternating[-1][1] != point[1]:
            alternating.append(point)
            continue
        previous = alternating[-1]
        more_extreme = point[2] > previous[2] if point[1] == "HIGH" else point[2] < previous[2]
        if more_extreme or (point[2] == previous[2] and point[0] > previous[0]):
            alternating[-1] = point
    return alternating


def _find_swing_points(candles: list[dict], left: int, right: int) -> list[tuple[int, str, float]]:
    """Backward-compatible helper for diagnostics/tests."""
    series = _validated_series(candles)
    return [] if series is None else _find_swing_points_from_series(series, left, right)


def _pivot_pair_within_age(
    first: tuple[int, str, float], second: tuple[int, str, float],
    last_index: int, max_age_bars: Optional[int],
) -> bool:
    """Return whether BOTH confirmed pivots satisfy the age limit."""
    if max_age_bars is None:
        return True
    if (isinstance(last_index, bool) or not isinstance(last_index, int)
            or last_index < 0 or isinstance(max_age_bars, bool)
            or not isinstance(max_age_bars, int) or max_age_bars < 1):
        return False
    try:
        first_index, second_index = first[0], second[0]
    except (TypeError, IndexError):
        return False
    if (isinstance(first_index, bool) or not isinstance(first_index, int)
            or isinstance(second_index, bool) or not isinstance(second_index, int)
            or first_index < 0 or second_index < 0
            or first_index > last_index or second_index > last_index):
        return False
    return (last_index - first_index <= max_age_bars
            and last_index - second_index <= max_age_bars)


def _impulse_efficiency(
    first: tuple[int, str, float], second: tuple[int, str, float],
    true_ranges: list[float], closes: Optional[list[float]] = None,
) -> Optional[float]:
    """Measure pivot-to-pivot efficiency using only observable closes.

    The path is: first pivot -> close of its candle -> intermediate closes
    -> second pivot. This is a deterministic close-path proxy, not full
    intrabar total variation: OHLC bars do not reveal whether HIGH or LOW
    occurred first. The close of the second-pivot candle is deliberately
    excluded because it may occur after the intrabar pivot. ``true_ranges``
    remains in the private signature for compatibility; it is not used here.
    """
    try:
        start, end = first[0], second[0]
        first_kind, second_kind = first[1], second[1]
        first_price = _finite_number(first[2])
        second_price = _finite_number(second[2])
    except (TypeError, IndexError):
        return None
    if (isinstance(start, bool) or not isinstance(start, int)
            or isinstance(end, bool) or not isinstance(end, int)
            or start < 0 or end <= start):
        return None
    if first_kind not in ("HIGH", "LOW") or second_kind not in ("HIGH", "LOW") or first_kind == second_kind:
        return None
    if first_price is None or second_price is None or first_price <= 0 or second_price <= 0:
        return None
    if closes is None or end >= len(closes):
        return None
    clean_closes = [_finite_number(v) for v in closes[start:end]]
    if len(clean_closes) != end - start or any(v is None or v <= 0 for v in clean_closes):
        return None
    # Need close[start] ... close[end-1]; close[end] is post-pivot and unused.
    path = abs(clean_closes[0] - first_price)
    for i in range(1, len(clean_closes)):
        path += abs(clean_closes[i] - clean_closes[i - 1])
    path += abs(second_price - clean_closes[-1])
    displacement = abs(second_price - first_price)
    if not isfinite(path) or not isfinite(displacement) or path <= 0 or displacement <= 0:
        return None
    # Triangle inequality: the constructed path must not be shorter than net move.
    tolerance = max(1e-12, displacement * 1e-12)
    if path + tolerance < displacement:
        return None
    score = displacement / path
    return min(1.0, score) if isfinite(score) and score >= 0 else None


def calculate_fibonacci(
    candles: list[dict], left: int = 3, right: int = 3, *,
    timeframe_seconds: Optional[int] = None, max_gap_multiple: Optional[float] = None,
    min_range_atr: Optional[float] = DEFAULT_MIN_RANGE_ATR, atr_period: int = ATR_PERIOD,
    min_swing_bars: int = 2, max_pivot_age_bars: Optional[int] = None,
    max_impulse_bars: Optional[int] = None,
    min_impulse_efficiency: Optional[float] = DEFAULT_MIN_IMPULSE_EFFICIENCY,
) -> Optional[FibonacciLevels]:
    """Return levels for the latest qualifying confirmed alternating impulse.

    `max_pivot_age_bars`, when set, is applied to BOTH pivots in the pair.
    Age/duration limits default to None for backwards-compatible behaviour.
    ATR uses Wilder smoothing, seeded by the first `atr_period` true ranges,
    and is evaluated at the second pivot. Efficiency is a close-path proxy,
    not a reconstruction of intrabar tick order; it excludes the second-pivot
    candle close, which is chronologically after the pivot.
    """
    if not isinstance(candles, list) or isinstance(left, bool) or not isinstance(left, int) or left < 1:
        return None
    if isinstance(right, bool) or not isinstance(right, int) or right < 1 or len(candles) < left + right + 3:
        return None
    if max_gap_multiple is not None and timeframe_seconds is None:
        return None
    if timeframe_seconds is not None and (isinstance(timeframe_seconds, bool) or not isinstance(timeframe_seconds, int) or timeframe_seconds <= 0):
        return None
    gap_multiple = None
    if max_gap_multiple is not None:
        gap_multiple = _finite_number(max_gap_multiple)
        if (gap_multiple is None or gap_multiple < 1
                or gap_multiple > MAX_GAP_MULTIPLE):
            return None
    if min_range_atr is not None:
        min_range_atr = _finite_number(min_range_atr)
        if min_range_atr is None or min_range_atr < 0 or min_range_atr > MAX_GAP_MULTIPLE:
            return None
    if isinstance(atr_period, bool) or not isinstance(atr_period, int) or not 2 <= atr_period <= 500:
        return None
    if isinstance(min_swing_bars, bool) or not isinstance(min_swing_bars, int) or min_swing_bars < 1:
        return None
    if min_impulse_efficiency is not None:
        min_impulse_efficiency = _finite_number(min_impulse_efficiency)
        if min_impulse_efficiency is None or not 0 <= min_impulse_efficiency <= 1:
            return None
    for value in (max_pivot_age_bars, max_impulse_bars):
        if value is not None and (isinstance(value, bool) or not isinstance(value, int) or value < 1):
            return None

    series = _validated_series(candles)
    if series is None:
        return None
    highs, lows, closes, timestamps = (series[k] for k in ("high", "low", "close", "timestamp"))
    if gap_multiple is not None:
        # Convert only after bounded parameter validation; reject overflow or
        # non-finite thresholds rather than silently disabling gap detection.
        try:
            max_gap_ms = float(timeframe_seconds) * 1000.0 * gap_multiple
        except (OverflowError, TypeError, ValueError):
            return None
        if not isfinite(max_gap_ms) or max_gap_ms <= 0:
            return None
        if any(timestamps[i] - timestamps[i - 1] > max_gap_ms
               for i in range(1, len(timestamps))):
            return None

    points = _find_swing_points_from_series(series, left, right)
    if len(points) < 2:
        return None
    trs = _true_ranges(highs, lows, closes)
    if len(trs) != len(candles):
        return None
    last_index = len(candles) - 1
    atr_values = _atr_series(trs, atr_period) if min_range_atr is not None and min_range_atr > 0 else []
    if min_range_atr is not None and min_range_atr > 0 and len(atr_values) != len(trs):
        return None
    selected = None

    for j in range(len(points) - 1, 0, -1):
        first, second = points[j - 1], points[j]
        span = second[0] - first[0]
        if span < min_swing_bars:
            continue
        if max_impulse_bars is not None and span > max_impulse_bars:
            continue
        if not _pivot_pair_within_age(first, second, last_index, max_pivot_age_bars):
            continue
        if first[1] == "LOW" and second[1] == "HIGH":
            direction, swing_low, swing_high = "LONG", first[2], second[2]
        elif first[1] == "HIGH" and second[1] == "LOW":
            direction, swing_high, swing_low = "SHORT", first[2], second[2]
        else:
            continue
        price_range = swing_high - swing_low
        if not isfinite(price_range) or price_range <= 0 or not (swing_high > swing_low > 0):
            continue
        if min_range_atr is not None and min_range_atr > 0:
            pivot_atr = atr_values[second[0]]
            if pivot_atr is None:
                continue
            threshold = pivot_atr * min_range_atr
            if not isfinite(threshold):
                return None
            if price_range < threshold:
                continue
        efficiency = _impulse_efficiency(first, second, trs, closes)
        if min_impulse_efficiency is not None and (efficiency is None or efficiency < min_impulse_efficiency):
            continue
        selected = (direction, swing_high, swing_low, price_range)
        break
    if selected is None:
        return None

    direction, swing_high, swing_low, price_range = selected
    if direction == "LONG":
        retracement = {r: swing_high - price_range * r for r in RETRACEMENT_RATIOS}
        extension = {r: swing_low + price_range * r for r in EXTENSION_RATIOS}
    else:
        retracement = {r: swing_low + price_range * r for r in RETRACEMENT_RATIOS}
        extension = {r: swing_high - price_range * r for r in EXTENSION_RATIOS}
    # Keep valid levels. In a steep SHORT impulse, distant extensions can
    # mathematically fall at/below zero; those targets are unusable, but they
    # must not invalidate the swing and its otherwise valid retracements.
    if not all(isfinite(v) and v > 0 for v in retracement.values()):
        return None
    extension = {ratio: value for ratio, value in extension.items()
                 if isfinite(value) and value > 0}
    return FibonacciLevels(float(swing_high), float(swing_low), direction, retracement, extension)


__all__ = ["VERSION", "RETRACEMENT_RATIOS", "EXTENSION_RATIOS", "ATR_PERIOD",
           "DEFAULT_MIN_RANGE_ATR", "DEFAULT_MIN_IMPULSE_EFFICIENCY", "calculate_fibonacci"]