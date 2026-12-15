"""Independent, read-only emergency risk checks for user-confirmed positions.

This module deliberately does not place, amend, or cancel exchange orders.
It evaluates fresh public ticker samples and requires persistence for transient
price shocks so a single wick cannot generate an emergency close warning.
"""
from __future__ import annotations

import math
from typing import Any


def _finite_positive(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return number if math.isfinite(number) and number > 0 else None


def evaluate_emergency_sample(
    position: dict,
    quote: dict,
    previous: dict | None = None,
    *,
    now_monotonic: float | None = None,
) -> dict:
    """Return a deterministic emergency assessment for one fresh ticker sample.

    Triggers:
      * two consecutive samples beyond the user-defined stop;
      * two consecutive adverse impulse samples over a conservative threshold;
      * two consecutive unusually wide-spread samples;
      * persistent 90% top-of-book depth collapse versus a rolling baseline.

    Missing/invalid samples never become a market-direction signal. ATR is an
    optional volatility scale; without it the conservative absolute floor is used.
    """
    if not isinstance(position, dict) or position.get("confirmed_by_user") is not True:
        return {"status": "IGNORED_UNCONFIRMED", "triggered": False, "reasons": []}
    if position.get("status") != "OPEN" or position.get("monitoring_enabled", True) is False:
        return {"status": "IGNORED_INACTIVE", "triggered": False, "reasons": []}
    side = str(position.get("side") or "").upper()
    if side not in {"LONG", "SHORT"}:
        return {"status": "INVALID_POSITION", "triggered": False, "reasons": []}
    price = _finite_positive((quote or {}).get("price"))
    entry = _finite_positive(position.get("entry_price"))
    if price is None or entry is None:
        return {"status": "INVALID_SAMPLE", "triggered": False, "reasons": []}
    # The live Bybit adapter validates exchange timestamps. Keep this second
    # guard so a stale quote passed by another caller cannot trigger an alert.
    quote_age = quote.get("server_age_seconds") if isinstance(quote, dict) else None
    if quote_age is not None:
        try:
            quote_age = float(quote_age)
        except (TypeError, ValueError, OverflowError):
            return {"status": "INVALID_SAMPLE", "triggered": False, "reasons": []}
        if not math.isfinite(quote_age) or quote_age < -5.0 or quote_age > 15.0:
            return {"status": "STALE_SAMPLE", "triggered": False, "reasons": []}

    sign = 1.0 if side == "LONG" else -1.0
    adverse_from_entry_pct = max(0.0, -((price - entry) / entry * 100.0 * sign))
    stop = _finite_positive(position.get("stop_loss"))
    stop_breached = bool(stop is not None and ((side == "LONG" and price <= stop) or
                                                (side == "SHORT" and price >= stop)))
    prev_price = _finite_positive((previous or {}).get("price"))
    prev_stop_count = int((previous or {}).get("stop_breach_count") or 0)
    prev_impulse_count = int((previous or {}).get("adverse_impulse_count") or 0)
    prev_spread_count = int((previous or {}).get("wide_spread_count") or 0)
    prev_liquidity_count = int((previous or {}).get("liquidity_drop_count") or 0)
    prev_time = (previous or {}).get("sampled_monotonic")
    current_time = float(now_monotonic) if now_monotonic is not None else None

    stop_count = prev_stop_count + 1 if stop_breached else 0
    impulse_threshold_pct = 0.35
    atr_pct = _finite_positive(position.get("atr_pct_5m"))
    if atr_pct is not None:
        impulse_threshold_pct = max(impulse_threshold_pct, min(1.5, atr_pct * 0.8))
    impulse_pct = 0.0
    if prev_price is not None and current_time is not None and isinstance(prev_time, (int, float)):
        elapsed = current_time - float(prev_time)
        if 0 < elapsed <= 20.0:
            impulse_pct = max(0.0, -((price - prev_price) / prev_price * 100.0 * sign))
    impulse_count = prev_impulse_count + 1 if impulse_pct >= impulse_threshold_pct else 0
    # A verified, exceptionally large mark-price shock should not wait for a
    # second poll. This is intentionally much higher than the repeated-signal
    # threshold and scales with the cached 5m ATR where available.
    severe_impulse_threshold_pct = max(1.0, min(3.0, (atr_pct or 0.0) * 2.0))
    severe_impulse = impulse_pct >= severe_impulse_threshold_pct
    spread_pct = _finite_positive((quote or {}).get("spread_pct"))
    # A spread blowout is a market-quality emergency, not a directional vote.
    # Require persistence and a threshold materially above the normal scanner cap.
    wide_spread = spread_pct is not None and spread_pct >= 0.75
    spread_count = prev_spread_count + 1 if wide_spread else 0
    top_depth = _finite_positive((quote or {}).get("top_depth_usdt"))
    liquidity_baseline = _finite_positive((previous or {}).get("liquidity_baseline_depth_usdt"))
    if liquidity_baseline is None:
        liquidity_baseline = top_depth
    liquidity_drop = bool(top_depth is not None and liquidity_baseline is not None
                          and top_depth <= liquidity_baseline * 0.10)
    liquidity_count = prev_liquidity_count + 1 if liquidity_drop else 0
    if top_depth is not None and not liquidity_drop:
        # Slowly adapt the baseline to ordinary depth changes; a sharp collapse
        # does not immediately lower the reference level and hide itself.
        liquidity_baseline = max(top_depth, (liquidity_baseline or top_depth) * 0.95)

    reasons = []
    if stop_count >= 2:
        reasons.append("STOP_LEVEL_BREACHED_TWICE")
    structure_event = str(position.get("market_structure_5m_event") or "").upper()
    opposite_choch = ("CHOCH_BEARISH" if side == "LONG" else "CHOCH_BULLISH")
    volume_ratio = _finite_positive(position.get("volume_ratio_5m"))
    if structure_event == opposite_choch and impulse_pct >= impulse_threshold_pct:
        reasons.append("OPPOSITE_5M_CHOCH_WITH_ADVERSE_IMPULSE")
    if volume_ratio is not None and volume_ratio >= 3.0 and impulse_pct >= impulse_threshold_pct:
        reasons.append("VOLUME_SPIKE_WITH_ADVERSE_IMPULSE")
    if severe_impulse:
        reasons.append("SEVERE_ADVERSE_IMPULSE")
    elif impulse_count >= 2:
        reasons.append("REPEATED_ADVERSE_IMPULSE")
    if spread_count >= 2:
        reasons.append("PERSISTENT_SPREAD_BLOWOUT")
    if liquidity_count >= 2:
        reasons.append("PERSISTENT_TOP_OF_BOOK_LIQUIDITY_COLLAPSE")
    return {
        "status": "EMERGENCY" if reasons else "WATCH",
        "triggered": bool(reasons),
        "reasons": reasons,
        "price": price,
        "adverse_from_entry_pct": round(adverse_from_entry_pct, 5),
        "adverse_impulse_pct": round(impulse_pct, 5),
        "impulse_threshold_pct": round(impulse_threshold_pct, 5),
        "severe_impulse_threshold_pct": round(severe_impulse_threshold_pct, 5),
        "stop_breached": stop_breached,
        "spread_pct": spread_pct,
        "top_depth_usdt": top_depth,
        "next_state": {
            "price": price,
            "sampled_monotonic": current_time,
            "stop_breach_count": stop_count,
            "adverse_impulse_count": impulse_count,
            "wide_spread_count": spread_count,
            "liquidity_baseline_depth_usdt": liquidity_baseline,
            "liquidity_drop_count": liquidity_count,
        },
    }