"""Deterministic, read-only Bybit microstructure analytics.

Trade-flow metrics use actual public recent-trade prints. Volume profile is
explicitly an OHLCV approximation and must never be represented as trade-level
VPVR. No private endpoints, order placement, or account data are used.
"""
from __future__ import annotations

import math
from typing import Any, Optional

VERSION = "1.0.0"


def _finite(value: Any) -> Optional[float]:
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return number if math.isfinite(number) else None


def analyze_trade_flow(
    trades: Any,
    *,
    now_ms: Optional[int] = None,
    window_ms: int = 300_000,
    max_age_ms: int = 120_000,
    min_trades: int = 20,
    direction_threshold: float = 0.10,
) -> dict:
    """Compute signed volume delta and cumulative delta over a fresh trade window.

    Bybit's `side` field is the aggressor side. CVD and volume delta are two
    representations of this same evidence family, not independent votes.
    """
    result = {
        "status": "UNAVAILABLE", "source": "BYBIT_PUBLIC_RECENT_TRADES",
        "trade_count": 0, "buy_volume": None, "sell_volume": None,
        "volume_delta": None, "volume_delta_pct": None, "cvd": None,
        "direction": "NEUTRAL", "first_trade_time_ms": None,
        "last_trade_time_ms": None, "age_ms": None,
        "window_ms": window_ms, "errors": [],
    }
    if not isinstance(trades, (list, tuple)):
        result["errors"].append("trades must be a list")
        return result
    if not isinstance(now_ms, int) or isinstance(now_ms, bool) or now_ms <= 0:
        result["errors"].append("now_ms must be a positive integer")
        return result
    if (not isinstance(window_ms, int) or isinstance(window_ms, bool) or window_ms <= 0
            or not isinstance(max_age_ms, int) or isinstance(max_age_ms, bool) or max_age_ms <= 0
            or not isinstance(min_trades, int) or isinstance(min_trades, bool) or min_trades < 1
            or not 0 < direction_threshold < 1):
        result["errors"].append("invalid trade-flow configuration")
        return result
    cutoff = now_ms - window_ms
    buy = sell = 0.0
    timestamps: list[int] = []
    invalid = 0
    for row in trades:
        if not isinstance(row, dict):
            invalid += 1
            continue
        side = str(row.get("side", "")).strip().lower()
        size = _finite(row.get("size", row.get("qty")))
        stamp = _finite(row.get("time", row.get("timestamp")))
        if stamp is None or size is None or size <= 0 or side not in ("buy", "sell"):
            invalid += 1
            continue
        stamp_i = int(stamp)
        if stamp_i < cutoff or stamp_i > now_ms:
            continue
        if side == "buy":
            buy += size
        else:
            sell += size
        timestamps.append(stamp_i)
    if not timestamps:
        result["errors"].append("no valid trades in requested window")
        return result
    last_stamp = max(timestamps)
    age = now_ms - last_stamp
    total = buy + sell
    delta = buy - sell
    delta_pct = delta / total if total > 0 else 0.0
    result.update({
        "trade_count": len(timestamps), "buy_volume": buy, "sell_volume": sell,
        "volume_delta": delta, "volume_delta_pct": delta_pct,
        "cvd": delta, "first_trade_time_ms": min(timestamps),
        "last_trade_time_ms": last_stamp, "age_ms": age,
        "invalid_trade_rows": invalid,
    })
    if age > max_age_ms:
        result["status"] = "STALE"
        result["errors"].append("latest trade is stale")
        return result
    if len(timestamps) < min_trades:
        result["status"] = "INSUFFICIENT_TRADES"
        result["errors"].append(f"need {min_trades} fresh trades; got {len(timestamps)}")
        return result
    if delta_pct >= direction_threshold:
        direction = "LONG"
    elif delta_pct <= -direction_threshold:
        direction = "SHORT"
    else:
        direction = "NEUTRAL"
    result["direction"] = direction
    result["status"] = "READY"
    result["errors"] = []
    return result


def calculate_volume_profile(candles: Any, *, bins: int = 24, value_area_fraction: float = 0.70) -> dict:
    """Build a bounded OHLCV range-distribution profile (not trade-level VPVR).

    Each candle's volume is distributed uniformly across its observed low-high
    range. This avoids assigning all candle volume to one typical-price point,
    which can create misleadingly concentrated nodes. The estimate remains
    approximate and is context-only; it must never be treated as trade-level
    volume-at-price or as a standalone directional vote.
    """
    result = {"status": "UNAVAILABLE", "method": "OHLCV_RANGE_DISTRIBUTION_APPROXIMATION",
              "approximate": True, "poc": None, "vah": None, "val": None,
              "hvn": [], "lvn": [], "bins": [], "total_volume": 0.0}
    if (not isinstance(candles, (list, tuple))
            or not isinstance(bins, int) or isinstance(bins, bool) or not 4 <= bins <= 200
            or not isinstance(value_area_fraction, (int, float))
            or isinstance(value_area_fraction, bool)
            or not math.isfinite(float(value_area_fraction))
            or not 0.5 <= float(value_area_fraction) <= 0.95):
        return result

    valid = []
    for candle in candles:
        if not isinstance(candle, dict):
            return result
        high, low = _finite(candle.get("high")), _finite(candle.get("low"))
        close, volume = _finite(candle.get("close")), _finite(candle.get("volume"))
        if (high is None or low is None or close is None or volume is None
                or low <= 0 or high < low or volume < 0
                or close < low or close > high):
            return result
        valid.append((low, high, volume))
    if len(valid) < 4:
        return result

    lo = min(row[0] for row in valid)
    hi = max(row[1] for row in valid)
    if not math.isfinite(lo) or not math.isfinite(hi) or hi <= lo:
        return result
    step = (hi - lo) / bins
    volumes = [0.0] * bins

    for candle_low, candle_high, volume in valid:
        if volume <= 0:
            continue
        candle_range = candle_high - candle_low
        if candle_range <= 0:
            index = min(bins - 1, max(0, int((candle_low - lo) / step)))
            volumes[index] += volume
            continue
        first = min(bins - 1, max(0, int((candle_low - lo) / step)))
        last = min(bins - 1, max(0, int(math.ceil((candle_high - lo) / step) - 1)))
        for index in range(first, last + 1):
            bin_low = lo + index * step
            bin_high = lo + (index + 1) * step
            overlap = max(0.0, min(candle_high, bin_high) - max(candle_low, bin_low))
            if overlap > 0:
                volumes[index] += volume * (overlap / candle_range)

    total = sum(volumes)
    if not math.isfinite(total) or total <= 0:
        return result
    poc_index = max(range(bins), key=lambda i: (volumes[i], -i))
    left = right = poc_index
    accumulated = volumes[poc_index]
    target = total * float(value_area_fraction)
    while accumulated < target and (left > 0 or right < bins - 1):
        left_volume = volumes[left - 1] if left > 0 else -1.0
        right_volume = volumes[right + 1] if right < bins - 1 else -1.0
        if right_volume > left_volume:
            right += 1
            accumulated += volumes[right]
        else:
            left -= 1
            accumulated += volumes[left]

    centers = [lo + (index + 0.5) * step for index in range(bins)]
    mean_volume = total / bins
    result.update({
        "status": "READY", "poc": centers[poc_index],
        "vah": lo + (right + 1) * step, "val": lo + left * step,
        "total_volume": total,
        "bins": [{"price": centers[index], "volume": volumes[index]} for index in range(bins)],
        "hvn": [centers[index] for index, value in enumerate(volumes)
                if value >= mean_volume * 1.5],
        "lvn": [centers[index] for index, value in enumerate(volumes)
                if value <= mean_volume * 0.35],
    })
    return result


def calculate_keltner(candles: Any, *, ema_period: int = 20, atr_period: int = 20, multiplier: float = 1.5) -> dict:
    result = {"status": "UNAVAILABLE", "middle": None, "upper": None, "lower": None,
              "atr": None, "bandwidth_pct": None, "direction": "NEUTRAL", "expanding": False}
    if not isinstance(candles, (list, tuple)) or not isinstance(ema_period, int) or not isinstance(atr_period, int) or ema_period < 2 or atr_period < 2 or not _finite(multiplier) or multiplier <= 0:
        return result
    rows = []
    for c in candles:
        if not isinstance(c, dict):
            return result
        o, h, l, close = (_finite(c.get(k)) for k in ("open", "high", "low", "close"))
        if None in (o, h, l, close) or l <= 0 or h < max(o, close) or l > min(o, close):
            return result
        rows.append((o, h, l, close))
    if len(rows) < max(ema_period, atr_period) + 1:
        return result
    closes = [r[3] for r in rows]
    alpha = 2.0 / (ema_period + 1.0)
    ema = sum(closes[:ema_period]) / ema_period
    for value in closes[ema_period:]:
        ema += alpha * (value - ema)
    trs = []
    for i in range(1, len(rows)):
        _o, high, low, close = rows[i]
        prev_close = rows[i - 1][3]
        trs.append(max(high - low, abs(high - prev_close), abs(low - prev_close)))
    atr = sum(trs[-atr_period:]) / atr_period
    upper, lower = ema + multiplier * atr, ema - multiplier * atr
    price = closes[-1]
    previous_range = sum(trs[-atr_period * 2:-atr_period]) / atr_period if len(trs) >= atr_period * 2 else atr
    expanding = atr > previous_range * 1.05
    direction = "LONG" if price > upper and expanding else "SHORT" if price < lower and expanding else "NEUTRAL"
    result.update({"status": "READY", "middle": ema, "upper": upper, "lower": lower,
                   "atr": atr, "bandwidth_pct": ((upper - lower) / ema * 100.0 if ema > 0 else None),
                   "direction": direction, "expanding": expanding})
    return result


def detect_liquidity_events(candles: Any, *, lookback: int = 20, wick_ratio: float = 0.25) -> dict:
    result = {"status": "UNAVAILABLE", "event": "NONE", "direction": "NEUTRAL",
              "swept_level": None, "failed_breakout": False, "lookback": lookback}
    if not isinstance(candles, (list, tuple)) or not isinstance(lookback, int) or isinstance(lookback, bool) or lookback < 5 or not 0 < wick_ratio < 1:
        return result
    if len(candles) < lookback + 2:
        return result
    rows = []
    for c in candles:
        if not isinstance(c, dict):
            return result
        vals = [_finite(c.get(k)) for k in ("open", "high", "low", "close")]
        if any(v is None for v in vals):
            return result
        o, h, l, close = vals
        if l <= 0 or h < max(o, close) or l > min(o, close):
            return result
        rows.append((o, h, l, close))
    last = rows[-1]
    prior = rows[-lookback-1:-1]
    prior_high = max(x[1] for x in prior)
    prior_low = min(x[2] for x in prior)
    o, h, l, close = last
    candle_range = h - l
    if candle_range <= 0:
        result["status"] = "READY"
        return result
    upper_wick = h - max(o, close)
    lower_wick = min(o, close) - l
    if h > prior_high and close < prior_high and upper_wick / candle_range >= wick_ratio:
        result.update({"status": "READY", "event": "LIQUIDITY_SWEEP_HIGH", "direction": "SHORT",
                       "swept_level": prior_high, "failed_breakout": True})
    elif l < prior_low and close > prior_low and lower_wick / candle_range >= wick_ratio:
        result.update({"status": "READY", "event": "LIQUIDITY_SWEEP_LOW", "direction": "LONG",
                       "swept_level": prior_low, "failed_breakout": True})
    else:
        result["status"] = "READY"
    return result


def analyze_microstructure(
    candles: Any,
    trades: Any = None,
    *,
    now_ms: Optional[int] = None,
    trade_flow_window_ms: int = 300_000,
) -> dict:
    flow = (
        analyze_trade_flow(trades, now_ms=now_ms, window_ms=trade_flow_window_ms)
        if trades is not None
        else analyze_trade_flow(None, now_ms=now_ms, window_ms=trade_flow_window_ms)
    )
    return {
        "version": VERSION,
        "trade_flow": flow,
        "volume_profile": calculate_volume_profile(candles),
        "keltner": calculate_keltner(candles),
        "liquidity": detect_liquidity_events(candles),
        "evidence_families": {
            "trade_flow_and_candle_volume_are_one_participation_family": True,
            "liquidity_sweep_and_bos_choch_are_one_structure_family": True,
            "keltner_and_bollinger_are_one_volatility_location_family": True,
            "volume_profile_is_context_only": True,
            "cvd_and_volume_delta_are_not_independent_votes": True,
        },
    }
