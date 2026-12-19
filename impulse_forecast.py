"""Deterministic 1m impulse-forecast and counter-pullback lifecycle.

This is a small state-machine helper used by MAIN; it is not a scanner or
trade-decision engine. It consumes validated 1m reports and explicit
structure/volatility levels, and never authorizes an order by itself.
"""
from __future__ import annotations

from datetime import datetime, timezone
import math
from typing import Any


ACTIVE_STAGES = {"PREPARED", "APPROACHING", "WAITING_FOR_PULLBACK"}
TERMINAL_STAGES = {"CONFIRMED", "CANCELLED", "EXPIRED"}
MAX_FORECAST_CANDLES = 20
MAX_PULLBACK_WAIT_CANDLES = 8


def _num(value: Any) -> float | None:
    if isinstance(value, bool):
        return None
    try:
        result = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return result if math.isfinite(result) else None


def _timestamp(value: Any) -> int | None:
    number = _num(value)
    if number is not None:
        return int(number / 1000) if number > 10_000_000_000 else int(number)
    if isinstance(value, str) and value.strip():
        try:
            parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
            if parsed.tzinfo is None:
                parsed = parsed.replace(tzinfo=timezone.utc)
            return int(parsed.timestamp())
        except (TypeError, ValueError, OverflowError):
            return None
    return None


def _values(source: dict, keys: tuple[str, ...]) -> list[float]:
    result: list[float] = []
    for key in keys:
        raw = source.get(key)
        if isinstance(raw, (list, tuple)):
            result.extend(value for item in raw if (value := _num(item)) is not None and value > 0)
    return result


def favorable_tp1_progress_pct(
    trade_direction: str, planned_entry: Any, live_price: Any, tp1_price: Any
) -> float | None:
    """Return directional progress from planned entry to TP1 (100% means TP1).

    Negative values mean price moved against the trade. Values above 100 mean
    TP1 was exceeded. Invalid or non-directional level geometry returns None.
    """
    side = str(trade_direction or "").upper().replace(" BIAS", "").strip()
    entry, live, tp1 = _num(planned_entry), _num(live_price), _num(tp1_price)
    if side not in {"LONG", "SHORT"} or None in (entry, live, tp1):
        return None
    if entry <= 0 or live <= 0 or tp1 <= 0:
        return None
    if side == "LONG":
        path = tp1 - entry
        progress = live - entry
    else:
        path = entry - tp1
        progress = entry - live
    if path <= 0:
        return None
    return progress / path * 100.0


def build_counter_impulse_event(report: dict, trade_direction: str) -> dict | None:
    """Classify a validated 1m counter-move for an already-approved MTF direction.

    This is timing context only. It never establishes trade direction or relaxes
    the multi-timeframe, structural, risk, target, or final-delivery gates.
    """
    if not isinstance(report, dict) or report.get("timeframe_minutes") != 1:
        return None
    if report.get("core_validation_passed") is not True:
        return None
    # A 1m counter-impulse is timing evidence, not a standalone trade signal.
    # Require validated source data and the three explicit timing conditions
    # below; the approved higher-timeframe scenario retains the full 4/5 gate.
    side = str(trade_direction or "").upper().replace(" BIAS", "").strip()
    if side not in {"LONG", "SHORT"}:
        return None
    price, ema20, macd_hist = (
        _num(report.get("price")), _num(report.get("ema20")),
        _num(report.get("macd_histogram")),
    )
    structure = report.get("market_structure")
    if price is None or ema20 is None or macd_hist is None or not isinstance(structure, dict):
        return None
    if min(price, ema20) <= 0:
        return None
    # The structure report may expose its trend label or only the confirmed
    # swing sequence. Require one explicit structural signature plus both
    # independent momentum/location checks; never infer from price alone.
    structure_text = repr(structure).upper()
    if side == "LONG":
        structure_ok = "BEARISH" in structure_text or ("LH" in structure_text and "LL" in structure_text)
        momentum_ok = price < ema20 and macd_hist < 0
        impulse_direction = "SHORT"
    else:
        structure_ok = "BULLISH" in structure_text or ("HH" in structure_text and "HL" in structure_text)
        momentum_ok = price > ema20 and macd_hist > 0
        impulse_direction = "LONG"
    if not (structure_ok and momentum_ok):
        return None
    symbol = str(report.get("symbol") or "").upper()
    if not symbol:
        return None
    return {
        "symbol": symbol,
        "direction": impulse_direction,
        "stage": "COUNTER_IMPULSE",
        "signature": f"{impulse_direction}|STRUCTURE|EMA20|MACD_HISTOGRAM",
        "families": ["market_structure", "trend_location", "momentum"],
        "evidence": [
            "BEARISH_1M_STRUCTURE" if impulse_direction == "SHORT" else "BULLISH_1M_STRUCTURE",
            "PRICE_BELOW_EMA20" if impulse_direction == "SHORT" else "PRICE_ABOVE_EMA20",
            "NEGATIVE_MACD_HISTOGRAM" if impulse_direction == "SHORT" else "POSITIVE_MACD_HISTOGRAM",
        ],
        "current_price": price,
        "candle_timestamp": report.get("last_closed_candle_timestamp"),
        "timing_only": True,
    }


def build_impulse_forecast(
    report: dict, trade_direction: str, impulse_event: dict | None
) -> dict | None:
    """Build a counter-direction entry zone from real 1m structure and ATR."""
    if not isinstance(report, dict) or report.get("timeframe_minutes") != 1:
        return None
    if report.get("core_validation_passed") is not True:
        return None
    # This forecast is entry timing only. Data validity and the explicit
    # counter-impulse event are mandatory; 1m does not need standalone
    # directional approval because MTF direction is validated by MAIN.
    trade_direction = str(trade_direction or "").upper().replace(" BIAS", "").strip()
    if (trade_direction not in {"LONG", "SHORT"} or not isinstance(impulse_event, dict)
            or impulse_event.get("timing_only") is not True):
        return None
    impulse_direction = str(impulse_event.get("direction") or "").upper()
    expected_impulse = "SHORT" if trade_direction == "LONG" else "LONG"
    if impulse_direction != expected_impulse:
        return None

    price, atr = _num(report.get("price")), _num(report.get("atr14"))
    candle = report.get("last_closed_candle")
    structure = report.get("market_structure")
    if price is None or price <= 0 or atr is None or atr <= 0:
        return None
    if not isinstance(candle, dict) or not isinstance(structure, dict):
        return None
    candle_high, candle_low = _num(candle.get("high")), _num(candle.get("low"))
    candle_open, candle_close = _num(candle.get("open")), _num(candle.get("close"))
    candle_ts = _timestamp(report.get("last_closed_candle_timestamp") or candle.get("timestamp"))
    if (candle_high is None or candle_low is None or candle_open is None
            or candle_close is None or candle_ts is None or candle_high < candle_low):
        return None

    supports = _values(report, ("support_levels",))
    resistances = _values(report, ("resistance_levels",))
    swing_lows = _values(structure, ("swing_lows", "confirmed_swing_lows"))
    swing_highs = _values(structure, ("swing_highs", "confirmed_swing_highs"))
    micro = report.get("microstructure") if isinstance(report.get("microstructure"), dict) else {}
    liquidity = micro.get("liquidity") if isinstance(micro.get("liquidity"), dict) else {}
    swept = _num(liquidity.get("swept_level"))

    if trade_direction == "LONG":
        target_levels = [x for x in supports + swing_lows + ([swept] if swept else []) if x < price]
    else:
        target_levels = [x for x in resistances + swing_highs + ([swept] if swept else []) if x > price]
    if not target_levels:
        return None

    target = max(target_levels) if trade_direction == "LONG" else min(target_levels)

    # Fibonacci is a location/confluence refinement only. It never creates a
    # target or direction on its own: a candidate must overlap the already
    # selected confirmed structural/liquidity target within a volatility band.
    fib_ratios = (0.382, 0.500, 0.618, 0.786)
    fib_extension_ratios = (1.272, 1.618)
    fib_levels: list[dict[str, float]] = []
    fib_extensions: list[dict[str, float]] = []
    fib_selected: dict[str, float] | None = None
    if swing_lows and swing_highs:
        swing_low, swing_high = swing_lows[-1], swing_highs[-1]
        swing_range = swing_high - swing_low
        if swing_low > 0 and swing_range >= 0.50 * atr and swing_range <= 12.0 * atr:
            for ratio in fib_ratios:
                level = (swing_high - swing_range * ratio if trade_direction == "LONG"
                         else swing_low + swing_range * ratio)
                if math.isfinite(level) and level > 0:
                    fib_levels.append({"ratio": ratio, "price": level})
            # Extensions are potential objective/context levels only. They
            # never create a forecast target, direction, or TP independently.
            for ratio in fib_extension_ratios:
                level = (swing_low + swing_range * ratio if trade_direction == "LONG"
                         else swing_high - swing_range * ratio)
                if math.isfinite(level) and level > 0:
                    fib_extensions.append({"ratio": ratio, "price": level})
            eligible = [item for item in fib_levels
                        if abs(item["price"] - target) <= 0.30 * atr
                        and ((trade_direction == "LONG" and item["price"] < price)
                             or (trade_direction == "SHORT" and item["price"] > price))]
            if eligible:
                fib_selected = min(eligible, key=lambda item: abs(item["price"] - target))
                # Blend nearby structural and Fibonacci references rather than
                # replacing structure with a standalone retracement line.
                target = (target + fib_selected["price"]) / 2.0

    distance = abs(price - target)
    if distance < 0.35 * atr or distance > 3.0 * atr:
        return None
    # Invalidation must sit BEYOND the projected impulse target, not on the
    # side of current price that the expected pullback will travel toward.
    if trade_direction == "LONG":
        deeper_structure = [x for x in supports + swing_lows if x < target]
        origin = max(deeper_structure) if deeper_structure else target
        invalidation = origin - 0.10 * atr
        if invalidation >= target:
            return None
    else:
        higher_structure = [x for x in resistances + swing_highs if x > target]
        origin = min(higher_structure) if higher_structure else target
        invalidation = origin + 0.10 * atr
        if invalidation <= target:
            return None
    if (trade_direction == "LONG" and invalidation >= price) or (
        trade_direction == "SHORT" and invalidation <= price
    ):
        return None

    tick_size = _num((report.get("contract_rules") or {}).get("tick_size")) if isinstance(report.get("contract_rules"), dict) else None
    half_width = max(0.075 * atr, 2.0 * tick_size if tick_size and tick_size > 0 else 0.0)
    zone_low, zone_high = target - half_width, target + half_width
    if zone_low <= 0 or zone_high <= zone_low:
        return None
    # A forecast sent after the closed candle OR live Last Price has touched
    # the zone is not "prepared" and must not arrive late.
    if trade_direction == "LONG" and (candle_low <= zone_high or price <= zone_high):
        return None
    if trade_direction == "SHORT" and (candle_high >= zone_low or price >= zone_low):
        return None

    symbol = str(report.get("symbol") or "").upper()
    if not symbol:
        return None
    # Stable identity across repeated scans; event timestamps/signatures are
    # diagnostic metadata, not a reason to resend the same entry-zone card.
    forecast_id = "|".join((
        symbol, trade_direction, impulse_direction,
        f"{target:.12g}", f"{invalidation:.12g}",
    ))
    return {
        "forecast_id": forecast_id,
        "impulse_signature": str(impulse_event.get("signature") or ""),
        "symbol": symbol,
        "status": "PREPARED",
        "trade_direction": trade_direction,
        "impulse_direction": impulse_direction,
        "current_price": price,
        "forecast_metrics_version": 1,
        "impulse_start_price": price,
        "impulse_target_price": target,
        "predicted_move_pct": round(distance / price * 100.0, 6),
        "forecast_move_progress_pct": 0.0,
        "max_forecast_move_progress_pct": 0.0,
        "forecast_move_remaining_pct": round(distance / price * 100.0, 6),
        "distance_from_impulse_start_pct": 0.0,
        "max_distance_from_impulse_start_pct": 0.0,
        "distance_to_impulse_target_pct": round(distance / price * 100.0, 6),
        "min_distance_to_impulse_target_pct": round(distance / price * 100.0, 6),
        "impulse_target_low": zone_low,
        "impulse_target_high": zone_high,
        "entry_zone_low": zone_low,
        "entry_zone_high": zone_high,
        "entry_zone_mid": target,
        "invalidation_price": invalidation,
        "atr": atr,
        "approach_buffer": 0.50 * atr,
        "target_basis": "1M_CONFIRMED_STRUCTURE_AND_LIQUIDITY_WITH_OPTIONAL_FIBONACCI_CONFLUENCE",
        "fibonacci_retracement_levels": fib_levels,
        "fibonacci_extension_context_levels": fib_extensions,
        "fibonacci_extensions_are_context_only": True,
        "fibonacci_selected_ratio": fib_selected.get("ratio") if fib_selected else None,
        "fibonacci_selected_price": fib_selected.get("price") if fib_selected else None,
        "fibonacci_confluence_used": fib_selected is not None,
        "invalidation_basis": "1M_CONFIRMED_OPPOSITE_PIVOT_PLUS_ATR_BUFFER",
        "created_candle_timestamp": candle_ts,
        "last_candle_timestamp": candle_ts,
        "age_candles": 0,
        "pullback_wait_candles": 0,
        "last_candle_high": candle_high,
        "last_candle_low": candle_low,
        "last_candle_close": candle_close,
        "last_candle_open": candle_open,
    }


def _event(state: dict, status: str, reason: str | None = None) -> dict:
    return {
        "status": status,
        "reason": reason,
        "forecast_id": state.get("forecast_id"),
        "symbol": state.get("symbol"),
        "direction": state.get("trade_direction"),
        "impulse_direction": state.get("impulse_direction"),
        "current_price": state.get("current_price"),
        "forecast_metrics_version": state.get("forecast_metrics_version"),
        "impulse_start_price": state.get("impulse_start_price"),
        "impulse_target_price": state.get("impulse_target_price"),
        "predicted_move_pct": state.get("predicted_move_pct"),
        "forecast_move_progress_pct": state.get("forecast_move_progress_pct"),
        "max_forecast_move_progress_pct": state.get("max_forecast_move_progress_pct"),
        "forecast_move_remaining_pct": state.get("forecast_move_remaining_pct"),
        "distance_from_impulse_start_pct": state.get("distance_from_impulse_start_pct"),
        "distance_to_impulse_target_pct": state.get("distance_to_impulse_target_pct"),
        "impulse_target_low": state.get("impulse_target_low"),
        "impulse_target_high": state.get("impulse_target_high"),
        "entry_zone_low": state.get("entry_zone_low"),
        "entry_zone_high": state.get("entry_zone_high"),
        "invalidation_price": state.get("invalidation_price"),
        "target_basis": state.get("target_basis"),
        "fibonacci_retracement_levels": state.get("fibonacci_retracement_levels", []),
        "fibonacci_extension_context_levels": state.get("fibonacci_extension_context_levels", []),
        "fibonacci_selected_ratio": state.get("fibonacci_selected_ratio"),
        "fibonacci_selected_price": state.get("fibonacci_selected_price"),
        "fibonacci_confluence_used": state.get("fibonacci_confluence_used", False),
    }


def _update_forecast_progress(
    state: dict,
    current_price: Any,
    extreme_price: Any = None,
) -> bool:
    """Track counter-impulse travel from its original price to the forecast zone."""
    if not isinstance(state, dict) or state.get("forecast_metrics_version") != 1:
        return False
    origin = _num(state.get("impulse_start_price"))
    target = _num(state.get("impulse_target_price"))
    current = _num(current_price)
    direction = str(state.get("trade_direction") or "").upper()
    if origin is None or target is None or current is None or origin <= 0 or target <= 0 or origin == target:
        return False
    extreme = _num(extreme_price)
    if direction == "LONG":
        denominator = origin - target
        progress = (origin - current) / denominator * 100.0
        extreme_progress = (origin - extreme) / denominator * 100.0 if extreme is not None else progress
    elif direction == "SHORT":
        denominator = target - origin
        progress = (current - origin) / denominator * 100.0
        extreme_progress = (extreme - origin) / denominator * 100.0 if extreme is not None else progress
    else:
        return False
    predicted_move_pct = _num(state.get("predicted_move_pct"))
    if predicted_move_pct is None or predicted_move_pct <= 0:
        predicted_move_pct = abs(target - origin) / origin * 100.0
    previous_max = _num(state.get("max_forecast_move_progress_pct"))
    max_progress = max(previous_max or 0.0, progress, extreme_progress)
    previous_max_distance = _num(state.get("max_distance_from_impulse_start_pct")) or 0.0
    current_distance = abs(current - origin) / origin * 100.0
    extreme_distance = abs(extreme - origin) / origin * 100.0 if extreme is not None else current_distance
    previous_min_target_distance = _num(state.get("min_distance_to_impulse_target_pct"))
    current_target_distance = abs(target - current) / current * 100.0
    extreme_target_distance = (
        abs(target - extreme) / extreme * 100.0 if extreme is not None and extreme > 0
        else current_target_distance
    )
    state["predicted_move_pct"] = round(predicted_move_pct, 6)
    state["forecast_move_progress_pct"] = round(progress, 6)
    state["max_forecast_move_progress_pct"] = round(max_progress, 6)
    state["forecast_move_remaining_pct"] = round(
        max(0.0, 100.0 - max_progress) * predicted_move_pct / 100.0, 6
    )
    state["distance_from_impulse_start_pct"] = round(current_distance, 6)
    state["max_distance_from_impulse_start_pct"] = round(
        max(previous_max_distance, current_distance, extreme_distance), 6
    )
    state["distance_to_impulse_target_pct"] = round(current_target_distance, 6)
    state["min_distance_to_impulse_target_pct"] = round(
        min(previous_min_target_distance if previous_min_target_distance is not None else current_target_distance,
            current_target_distance, extreme_target_distance), 6
    )
    return True


def advance_impulse_forecast(
    previous: dict | None,
    forecast: dict | None,
    report: dict,
    impulse_event: dict | None = None,
) -> tuple[dict, list[dict]]:
    """Advance one time only per newly closed 1m candle; return state and events."""
    state = dict(previous) if isinstance(previous, dict) else {}
    events: list[dict] = []
    candle = report.get("last_closed_candle") if isinstance(report, dict) else None
    if not isinstance(candle, dict):
        return state, events
    timestamp = _timestamp(report.get("last_closed_candle_timestamp") or candle.get("timestamp"))
    if timestamp is None:
        return state, events
    current_price = _num(report.get("price"))
    stage_before_update = state.get("status")
    if stage_before_update in ACTIVE_STAGES and state.get("forecast_metrics_version") != 1:
        if isinstance(forecast, dict) and forecast.get("forecast_metrics_version") == 1:
            state = dict(forecast)
            state.update({
                "status": "PREPARED",
                "last_candle_timestamp": timestamp,
                "current_price": current_price,
                "last_candle_high": _num(candle.get("high")),
                "last_candle_low": _num(candle.get("low")),
                "last_candle_close": _num(candle.get("close")),
                "last_candle_open": _num(candle.get("open")),
            })
            _update_forecast_progress(
                state, current_price,
                extreme_price=(_num(candle.get("low")) if state.get("trade_direction") == "LONG" else _num(candle.get("high"))),
            )
            events.append(_event(state, "PREPARED_ENTRY_ZONE", "FORECAST_PROGRESS_SCHEMA_UPGRADE"))
            return state, events
        state["status"] = "CANCELLED"
        state["cancel_reason"] = "FORECAST_PROGRESS_CONTEXT_UPGRADE_REQUIRED"
        state["current_price"] = current_price
        events.append(_event(state, "CANCELLED", "FORECAST_PROGRESS_CONTEXT_UPGRADE_REQUIRED"))
        return state, events
    if stage_before_update in ACTIVE_STAGES and current_price is not None:
        _update_forecast_progress(state, current_price)
        live_invalidation = _num(state.get("invalidation_price"))
        live_direction = state.get("trade_direction")
        live_broken = (
            live_direction == "LONG" and live_invalidation is not None
            and current_price <= live_invalidation
        ) or (
            live_direction == "SHORT" and live_invalidation is not None
            and current_price >= live_invalidation
        )
        if live_broken:
            state["current_price"] = current_price
            state["status"] = "CANCELLED"
            state["cancel_reason"] = "INVALIDATION_BROKEN"
            state["last_invalidation_price"] = current_price
            state["last_candle_timestamp"] = timestamp
            events.append(_event(state, "CANCELLED", "INVALIDATION_BROKEN"))
            return state, events
    prior_timestamp = _timestamp(state.get("last_candle_timestamp"))
    if (stage_before_update in {"PREPARED", "APPROACHING"}
            and timestamp <= prior_timestamp and current_price is not None):
        # A newly closed candle is handled by its OHLC below; this branch is
        # only for a live Last Price touch while that candle is still open.
        direction = state.get("trade_direction")
        target_low = _num(state.get("entry_zone_low"))
        target_high = _num(state.get("entry_zone_high"))
        approach_buffer = _num(state.get("approach_buffer")) or 0.0
        live_touched = (
            direction == "LONG" and target_high is not None and current_price <= target_high
        ) or (
            direction == "SHORT" and target_low is not None and current_price >= target_low
        )
        if live_touched:
            state["status"] = "WAITING_FOR_PULLBACK"
            # Live Last Price can touch the zone before the current 1m candle
            # closes. Set the touch boundary to the next candle timestamp so
            # that candle itself cannot be mistaken for the later pullback.
            state["zone_touched_timestamp"] = timestamp + 60
            state["pullback_wait_candles"] = 0
            state["current_price"] = current_price
            _update_forecast_progress(state, current_price)
            events.append(_event(state, "IMPULSE_TARGET_REACHED"))
        elif stage_before_update == "PREPARED":
            live_approaching = (
                direction == "LONG" and target_high is not None
                and current_price > target_high
                and current_price - target_high <= approach_buffer
            ) or (
                direction == "SHORT" and target_low is not None
                and current_price < target_low
                and target_low - current_price <= approach_buffer
            )
            if live_approaching:
                state["status"] = "APPROACHING"
                state["current_price"] = current_price
                _update_forecast_progress(state, current_price)
                events.append(_event(state, "ENTRY_ZONE_APPROACHING"))
    if prior_timestamp is not None and timestamp <= prior_timestamp:
        return state, events

    high, low = _num(candle.get("high")), _num(candle.get("low"))
    open_price, close = _num(candle.get("open")), _num(candle.get("close"))
    if None in (high, low, open_price, close, current_price) or high < low:
        return state, events

    stage = state.get("status")
    if stage in TERMINAL_STAGES:
        if not isinstance(impulse_event, dict):
            state["clear_count"] = int(state.get("clear_count", 0) or 0) + 1
            state["last_candle_timestamp"] = timestamp
            return ({}, events) if state["clear_count"] >= 2 else (state, events)
        if (isinstance(forecast, dict)
                and str(forecast.get("impulse_signature") or "")
                != str(state.get("impulse_signature") or "")):
            state = {}
            stage = None
        else:
            return state, events
    if stage not in ACTIVE_STAGES and stage is not None:
        state = {}
        stage = None

    if stage is None:
        if not isinstance(forecast, dict):
            return {}, events
        state = dict(forecast)
        state.update({
            "status": "PREPARED",
            "last_candle_timestamp": timestamp,
            "current_price": current_price,
            "last_candle_high": high,
            "last_candle_low": low,
            "last_candle_close": close,
            "last_candle_open": open_price,
        })
        _update_forecast_progress(
            state, current_price,
            extreme_price=(low if state.get("trade_direction") == "LONG" else high),
        )
        events.append(_event(state, "PREPARED_ENTRY_ZONE"))
        return state, events

    state["age_candles"] = int(state.get("age_candles", 0) or 0) + 1
    state["current_price"] = current_price
    direction = state.get("trade_direction")
    _update_forecast_progress(
        state, current_price,
        extreme_price=(low if direction == "LONG" else high),
    )
    invalidation = _num(state.get("invalidation_price"))
    target_low, target_high = _num(state.get("entry_zone_low")), _num(state.get("entry_zone_high"))
    previous_high, previous_low = _num(state.get("last_candle_high")), _num(state.get("last_candle_low"))

    cancel_reason = None
    if isinstance(forecast, dict):
        revised_target = _num(forecast.get("entry_zone_mid"))
        old_target = _num(state.get("entry_zone_mid"))
        revised_invalidation = _num(forecast.get("invalidation_price"))
        old_invalidation = _num(state.get("invalidation_price"))
        tolerance = max(0.15 * (_num(state.get("atr")) or 0.0), 1e-12)
        if (revised_target is not None and old_target is not None
                and abs(revised_target - old_target) > tolerance):
            cancel_reason = "FORECAST_TARGET_REVISED"
        elif (revised_invalidation is not None and old_invalidation is not None
                and abs(revised_invalidation - old_invalidation) > tolerance):
            cancel_reason = "FORECAST_INVALIDATION_REVISED"
    if (cancel_reason is None and direction == "LONG" and invalidation is not None
            and (low <= invalidation or current_price <= invalidation)):
        cancel_reason = "INVALIDATION_BROKEN"
    elif (cancel_reason is None and direction == "SHORT" and invalidation is not None
            and (high >= invalidation or current_price >= invalidation)):
        cancel_reason = "INVALIDATION_BROKEN"
    if (cancel_reason is None and isinstance(impulse_event, dict)
            and impulse_event.get("direction") in {"LONG", "SHORT"}
            and impulse_event.get("direction") != state.get("impulse_direction")):
        cancel_reason = "IMPULSE_DIRECTION_CHANGED"
    if cancel_reason is None and state["age_candles"] > MAX_FORECAST_CANDLES:
        cancel_reason = "FORECAST_EXPIRED"

    if cancel_reason:
        state["status"] = "CANCELLED"
        state["cancel_reason"] = cancel_reason
        state["last_candle_timestamp"] = timestamp
        events.append(_event(state, "CANCELLED", cancel_reason))
        return state, events

    if stage in {"PREPARED", "APPROACHING"}:
        buffer = _num(state.get("approach_buffer")) or 0.0
        approaching = (
            direction == "LONG" and target_high is not None
            and current_price > target_high and current_price - target_high <= buffer
        ) or (
            direction == "SHORT" and target_low is not None
            and current_price < target_low and target_low - current_price <= buffer
        )
        if approaching and stage == "PREPARED":
            state["status"] = "APPROACHING"
            events.append(_event(state, "ENTRY_ZONE_APPROACHING"))
        touched = (
            direction == "LONG" and target_high is not None and low <= target_high
        ) or (
            direction == "SHORT" and target_low is not None and high >= target_low
        )
        if touched:
            state["status"] = "WAITING_FOR_PULLBACK"
            state["zone_touched_timestamp"] = timestamp
            state["pullback_wait_candles"] = 0
            events.append(_event(state, "IMPULSE_TARGET_REACHED"))

    elif stage == "WAITING_FOR_PULLBACK":
        state["pullback_wait_candles"] = int(state.get("pullback_wait_candles", 0) or 0) + 1
        after_touch = timestamp > (_timestamp(state.get("zone_touched_timestamp")) or timestamp)
        confirmed = False
        # A touch is not an entry. Require a two-step closed-candle sequence:
        # (1) rejection/exhaustion at the zone, then (2) directional break of
        # that rejection candle. This reduces one-candle bounce/whipsaw entries.
        if after_touch and previous_high is not None and previous_low is not None:
            candle_range = high - low
            lower_wick = min(open_price, close) - low
            upper_wick = high - max(open_price, close)
            close_location = (close - low) / candle_range if candle_range > 0 else 0.5
            if direction == "LONG":
                exhaustion = (
                    candle_range > 0
                    and lower_wick / candle_range >= 0.20
                    and close_location >= 0.55
                    and close >= open_price
                )
                if state.get("pullback_exhaustion_timestamp") is None:
                    if exhaustion:
                        state["pullback_exhaustion_timestamp"] = timestamp
                        state["pullback_exhaustion_high"] = high
                        state["pullback_exhaustion_low"] = low
                        state["pullback_exhaustion_close"] = close
                else:
                    exhaustion_high = _num(state.get("pullback_exhaustion_high"))
                    confirmed = (
                        close > open_price and exhaustion_high is not None
                        and close > exhaustion_high
                        and (target_high is None or close > target_high)
                    )
            elif direction == "SHORT":
                exhaustion = (
                    candle_range > 0
                    and upper_wick / candle_range >= 0.20
                    and close_location <= 0.45
                    and close <= open_price
                )
                if state.get("pullback_exhaustion_timestamp") is None:
                    if exhaustion:
                        state["pullback_exhaustion_timestamp"] = timestamp
                        state["pullback_exhaustion_high"] = high
                        state["pullback_exhaustion_low"] = low
                        state["pullback_exhaustion_close"] = close
                else:
                    exhaustion_low = _num(state.get("pullback_exhaustion_low"))
                    confirmed = (
                        close < open_price and exhaustion_low is not None
                        and close < exhaustion_low
                        and (target_low is None or close < target_low)
                    )
        if confirmed:
            state["status"] = "CONFIRMED"
            state["confirmed_candle_timestamp"] = timestamp
            state["pullback_confirmation_basis"] = "CLOSED_1M_EXHAUSTION_REJECTION_THEN_DIRECTIONAL_BREAK"
            events.append(_event(state, "PULLBACK_CONFIRMED"))
        elif int(state.get("pullback_wait_candles", 0) or 0) > MAX_PULLBACK_WAIT_CANDLES:
            state["status"] = "CANCELLED"
            state["cancel_reason"] = "PULLBACK_NOT_CONFIRMED"
            events.append(_event(state, "CANCELLED", "PULLBACK_NOT_CONFIRMED"))

    state["last_candle_timestamp"] = timestamp
    state["last_candle_high"] = high
    state["last_candle_low"] = low
    state["last_candle_close"] = close
    state["last_candle_open"] = open_price
    return state, events


def update_forecast_statistics(previous: dict | None, events: list[dict]) -> dict:
    """Return durable per-symbol forecast accuracy counters from lifecycle events."""
    stats = dict(previous) if isinstance(previous, dict) else {}
    counters = (
        "forecasts_prepared", "targets_reached", "pullbacks_confirmed",
        "cancelled", "expired", "invalidated", "direction_changed",
        "target_revised", "invalidation_revised", "stale_data",
        "approach_notifications",
    )
    for key in counters:
        value = stats.get(key, 0)
        stats[key] = value if isinstance(value, int) and not isinstance(value, bool) and value >= 0 else 0
    reasons = stats.get("cancel_reasons")
    stats["cancel_reasons"] = dict(reasons) if isinstance(reasons, dict) else {}
    for item in events if isinstance(events, list) else []:
        if not isinstance(item, dict):
            continue
        status = item.get("status")
        if status == "PREPARED_ENTRY_ZONE":
            stats["forecasts_prepared"] += 1
        elif status == "ENTRY_ZONE_APPROACHING":
            stats["approach_notifications"] += 1
        elif status == "IMPULSE_TARGET_REACHED":
            stats["targets_reached"] += 1
        elif status == "PULLBACK_CONFIRMED":
            stats["pullbacks_confirmed"] += 1
        elif status == "CANCELLED":
            stats["cancelled"] += 1
            reason = str(item.get("reason") or "UNKNOWN")
            stats["cancel_reasons"][reason] = int(stats["cancel_reasons"].get(reason, 0) or 0) + 1
            if reason == "FORECAST_EXPIRED":
                stats["expired"] += 1
            elif reason == "INVALIDATION_BROKEN":
                stats["invalidated"] += 1
            elif reason == "IMPULSE_DIRECTION_CHANGED":
                stats["direction_changed"] += 1
            elif reason == "FORECAST_TARGET_REVISED":
                stats["target_revised"] += 1
            elif reason == "FORECAST_INVALIDATION_REVISED":
                stats["invalidation_revised"] += 1
            elif reason == "1M_DATA_UNAVAILABLE_OR_STALE":
                stats["stale_data"] += 1
    prepared = stats["forecasts_prepared"]
    reached = stats["targets_reached"]
    stats["target_hit_rate"] = round(reached / prepared, 6) if prepared else None
    stats["pullback_confirmation_rate_after_target"] = round(
        stats["pullbacks_confirmed"] / reached, 6
    ) if reached else None
    return stats
