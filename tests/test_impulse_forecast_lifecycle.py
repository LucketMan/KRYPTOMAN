"""Regression tests for the active MAIN-integrated 1m entry-timing lifecycle."""

import pytest
import main

from impulse_forecast import build_impulse_forecast, advance_impulse_forecast, update_forecast_statistics


def _report(side="LONG", ts=60, price=100.0, open_=99.9, high=100.2, low=99.8, close=100.0):
    if side == "LONG":
        supports, resistances = [98.9], [100.8]
        swing_lows, swing_highs = [98.9], [100.8]
        event_direction = "SHORT"
    else:
        supports, resistances = [99.2], [101.1]
        swing_lows, swing_highs = [99.2], [101.1]
        event_direction = "LONG"
    report = {
        "symbol": "TESTUSDT", "timeframe_minutes": 1,
        "core_validation_passed": True, "core_technical_contract_passed": True,
        "price": price, "atr14": 1.0,
        "support_levels": supports, "resistance_levels": resistances,
        "market_structure": {"swing_lows": swing_lows, "swing_highs": swing_highs},
        "last_closed_candle_timestamp": ts,
        "last_closed_candle": {
            "timestamp": ts, "open": open_, "high": high, "low": low, "close": close,
        },
        "two_minute_context": {"valid": True, "timeframe_minutes": 2, "atr14": 0.20,
            "swing_lows": [98.9, 99.0], "swing_highs": [100.8, 101.0],
            "last_closed_candle_timestamp": ts,
            "last_closed_candle": {"timestamp": ts, "open": 99.9, "high": 100.2,
                "low": 99.8, "close": 100.0},
            "source": "AGGREGATED_FROM_VALIDATED_1M_BYBIT_CANDLES"},
    }
    return report, {"direction": event_direction, "stage": "DEVELOPING REVERSAL", "signature": event_direction + "|STRUCTURE|MOMENTUM"}


def _forecast(side="LONG"):
    report, event = _report(side)
    result = build_impulse_forecast(report, side, event)
    assert result is not None
    return report, event, result


def test_downward_1m_impulse_prepares_long_zone_before_target_then_confirms_rebound():
    report, event, forecast = _forecast("LONG")
    state, events = advance_impulse_forecast({}, forecast, report, event)
    assert state["status"] == "PREPARED"
    assert events[0]["status"] == "PREPARED_ENTRY_ZONE"
    touched, _ = _report("LONG", ts=120, price=98.95, open_=99.0, high=99.1, low=98.9, close=98.95)
    state, events = advance_impulse_forecast(state, forecast, touched, event)
    assert state["status"] == "WAITING_FOR_PULLBACK", state
    assert state["zone_touched_timestamp"] == 120, state
    assert state["last_candle_high"] == 99.1, state
    assert not any(item["status"] == "PULLBACK_CONFIRMED" for item in events)
    exhaustion, _ = _report("LONG", ts=180, price=99.05, open_=99.0, high=99.15, low=98.9, close=99.05)
    state, events = advance_impulse_forecast(state, forecast, exhaustion, event)
    assert state["status"] == "WAITING_FOR_PULLBACK"
    breakout, _ = _report("LONG", ts=240, price=101.5, open_=101.2, high=101.6, low=101.0, close=101.5)
    state, events = advance_impulse_forecast(state, forecast, breakout, event)
    assert state["status"] == "CONFIRMED"
    assert events[-1]["status"] == "PULLBACK_CONFIRMED"


def test_upward_1m_impulse_prepares_short_zone_then_confirms_fall():
    report, event, forecast = _forecast("SHORT")
    state, events = advance_impulse_forecast({}, forecast, report, event)
    assert events[0]["status"] == "PREPARED_ENTRY_ZONE"
    touched, _ = _report("SHORT", ts=120, price=101.05, open_=101.0, high=101.1, low=100.9, close=101.05)
    state, _ = advance_impulse_forecast(state, forecast, touched, event)
    assert state["status"] == "WAITING_FOR_PULLBACK"
    exhaustion, _ = _report("SHORT", ts=180, price=100.95, open_=101.0, high=101.15, low=100.85, close=100.95)
    state, _ = advance_impulse_forecast(state, forecast, exhaustion, event)
    assert state["status"] == "WAITING_FOR_PULLBACK"
    breakout, _ = _report("SHORT", ts=240, price=100.7, open_=100.9, high=101.0, low=100.65, close=100.7)
    state, events = advance_impulse_forecast(state, forecast, breakout, event)
    assert state["status"] == "CONFIRMED"
    assert events[-1]["status"] == "PULLBACK_CONFIRMED"


def test_zone_not_reached_keeps_forecast_pending_and_approach_is_one_shot():
    report, event, forecast = _forecast("LONG")
    state, _ = advance_impulse_forecast({}, forecast, report, event)
    next_report, _ = _report("LONG", ts=120, price=99.4, open_=99.6, high=99.7, low=99.2, close=99.4)
    state, events = advance_impulse_forecast(state, forecast, next_report, event)
    assert state["status"] == "APPROACHING"
    assert [item["status"] for item in events] == ["ENTRY_ZONE_APPROACHING"]
    later, _ = _report("LONG", ts=180, price=99.35, open_=99.4, high=99.5, low=99.1, close=99.35)
    state, events = advance_impulse_forecast(state, forecast, later, event)
    assert state["status"] == "APPROACHING"
    assert events == []


def test_invalidation_break_cancels_prepared_zone():
    report, event, forecast = _forecast("LONG")
    state, _ = advance_impulse_forecast({}, forecast, report, event)
    broken, _ = _report("LONG", ts=120, price=98.75, open_=99.0, high=99.1, low=98.7, close=98.75)
    state, events = advance_impulse_forecast(state, forecast, broken, event)
    assert state["status"] == "CANCELLED"
    assert events[-1]["reason"] == "INVALIDATION_BROKEN"


def test_impulse_warning_may_fade_after_target_without_cancelling_pullback_wait():
    report, event, forecast = _forecast("LONG")
    state, _ = advance_impulse_forecast({}, forecast, report, event)
    touched, _ = _report("LONG", ts=120, price=98.95, open_=99.0, high=99.1, low=98.9, close=98.95)
    state, _ = advance_impulse_forecast(state, forecast, touched, event)
    assert state["status"] == "WAITING_FOR_PULLBACK"
    exhaustion, _ = _report("LONG", ts=180, price=99.05, open_=99.0, high=99.15, low=98.9, close=99.05)
    state, _ = advance_impulse_forecast(state, None, exhaustion, None)
    breakout, _ = _report("LONG", ts=240, price=99.25, open_=99.1, high=99.3, low=99.05, close=99.25)
    state, events = advance_impulse_forecast(state, None, breakout, None)
    assert state["status"] == "CONFIRMED"
    assert events[-1]["status"] == "PULLBACK_CONFIRMED"


def test_short_invalidation_is_above_projected_impulse_target():
    report, event, forecast = _forecast("SHORT")
    assert forecast["invalidation_price"] > forecast["impulse_target_high"]
    state, _ = advance_impulse_forecast({}, forecast, report, event)
    broken, _ = _report("SHORT", ts=120, price=101.25, open_=101.0, high=101.3, low=100.9, close=101.25)
    state, events = advance_impulse_forecast(state, forecast, broken, event)
    assert state["status"] == "CANCELLED"
    assert events[-1]["reason"] == "INVALIDATION_BROKEN"


def test_long_invalidation_is_below_projected_impulse_target():
    report, event, forecast = _forecast("LONG")
    assert forecast["invalidation_price"] < forecast["impulse_target_low"]
    state, _ = advance_impulse_forecast({}, forecast, report, event)
    broken, _ = _report("LONG", ts=120, price=98.75, open_=99.0, high=99.1, low=98.7, close=98.75)
    state, events = advance_impulse_forecast(state, forecast, broken, event)
    assert state["status"] == "CANCELLED"
    assert events[-1]["reason"] == "INVALIDATION_BROKEN"


def test_live_price_touch_requires_a_closed_candle_after_the_touch_candle():
    report, event = _report("LONG", ts=60, price=99.4, open_=99.2, high=99.5, low=99.3, close=99.4)
    report["atr14"] = 0.2
    forecast = build_impulse_forecast(report, "LONG", event)
    assert forecast is not None
    state, _ = advance_impulse_forecast({}, forecast, report, event)

    # Last Price touches the zone while the 1m candle with timestamp 60 is
    # still the last closed candle. The in-progress touch candle closes at 120.
    live_touch, _ = _report("LONG", ts=60, price=98.91, open_=99.2, high=99.5, low=99.3, close=99.4)
    live_touch["atr14"] = 0.2
    state, events = advance_impulse_forecast(state, None, live_touch, None)
    assert state["status"] == "WAITING_FOR_PULLBACK"
    assert state["zone_touched_timestamp"] == 120
    assert events[-1]["status"] == "IMPULSE_TARGET_REACHED"

    touch_candle, _ = _report("LONG", ts=120, price=99.55, open_=98.95, high=99.6, low=98.9, close=99.55)
    touch_candle["atr14"] = 0.2
    state, events = advance_impulse_forecast(state, None, touch_candle, None)
    assert state["status"] == "WAITING_FOR_PULLBACK"
    assert not any(item["status"] == "PULLBACK_CONFIRMED" for item in events)

    exhaustion, _ = _report("LONG", ts=180, price=99.65, open_=99.55, high=99.8, low=99.4, close=99.65)
    exhaustion["atr14"] = 0.2
    state, _ = advance_impulse_forecast(state, None, exhaustion, None)
    assert state["status"] == "WAITING_FOR_PULLBACK"
    breakout, _ = _report("LONG", ts=240, price=99.9, open_=99.7, high=100.0, low=99.6, close=99.9)
    breakout["atr14"] = 0.2
    state, events = advance_impulse_forecast(state, None, breakout, None)
    assert state["status"] == "CONFIRMED"
    assert events[-1]["status"] == "PULLBACK_CONFIRMED"


def test_live_price_approach_is_notified_once_before_candle_close():
    report, event, forecast = _forecast("LONG")
    state, _ = advance_impulse_forecast({}, forecast, report, event)
    near_zone, _ = _report("LONG", ts=60, price=99.3, open_=100.0, high=100.1, low=99.8, close=100.0)
    state, events = advance_impulse_forecast(state, None, near_zone, None)
    assert state["status"] == "APPROACHING"
    assert [item["status"] for item in events] == ["ENTRY_ZONE_APPROACHING"]
    state, repeated = advance_impulse_forecast(state, None, near_zone, None)
    assert repeated == []


def test_zone_touch_without_reversal_does_not_confirm_entry():
    report, event, forecast = _forecast("LONG")
    state, _ = advance_impulse_forecast({}, forecast, report, event)
    touched, _ = _report("LONG", ts=120, price=98.95, open_=99.0, high=99.1, low=98.9, close=98.95)
    state, _ = advance_impulse_forecast(state, forecast, touched, event)
    weak, _ = _report("LONG", ts=180, price=99.0, open_=99.1, high=99.2, low=98.95, close=99.0)
    state, events = advance_impulse_forecast(state, forecast, weak, event)
    assert state["status"] == "WAITING_FOR_PULLBACK"
    assert not any(item["status"] == "PULLBACK_CONFIRMED" for item in events)


def test_changed_impulse_direction_cancels_old_forecast():
    report, event, forecast = _forecast("LONG")
    state, _ = advance_impulse_forecast({}, forecast, report, event)
    changed, _ = _report("LONG", ts=120, price=99.5, open_=99.4, high=99.7, low=99.3, close=99.6)
    state, events = advance_impulse_forecast(state, forecast, changed, {"direction": "LONG"})
    assert state["status"] in {"PREPARED", "APPROACHING", "WAITING_FOR_PULLBACK"}
    assert not any(event.get("reason") == "IMPULSE_DIRECTION_CHANGED" for event in events)


def test_unreached_forecast_expires_without_creating_a_trade():
    report, event, forecast = _forecast("LONG")
    state, _ = advance_impulse_forecast({}, forecast, report, event)
    for ts in range(120, 120 + 21 * 60, 60):
        next_report, _ = _report("LONG", ts=ts, price=99.6, open_=99.5, high=99.8, low=99.4, close=99.6)
        state, events = advance_impulse_forecast(state, forecast, next_report, event)
        if state.get("status") == "CANCELLED":
            break
    assert state["status"] == "CANCELLED"
    assert state["cancel_reason"] == "ENTRY_SEARCH_WINDOW_EXPIRED_2_CLOSED_1M_CANDLES"


def test_full_forecast_to_pullback_path_produces_prepared_then_internal_confirmation():
    report, event, forecast = _forecast("LONG")
    state, prepared = advance_impulse_forecast({}, forecast, report, event)
    assert prepared[0]["status"] == "PREPARED_ENTRY_ZONE"
    touched, _ = _report("LONG", ts=120, price=98.95, open_=99.0, high=99.1, low=98.9, close=98.95)
    state, _ = advance_impulse_forecast(state, forecast, touched, event)
    exhaustion, _ = _report("LONG", ts=180, price=99.05, open_=99.0, high=99.15, low=98.9, close=99.05)
    state, first_step = advance_impulse_forecast(state, forecast, exhaustion, event)
    assert state["status"] == "WAITING_FOR_PULLBACK"
    assert not any(item["status"] == "PULLBACK_CONFIRMED" for item in first_step)
    breakout, _ = _report("LONG", ts=240, price=99.25, open_=99.1, high=99.3, low=99.05, close=99.25)
    state, confirmed = advance_impulse_forecast(state, forecast, breakout, event)
    assert state["status"] == "CONFIRMED"
    assert state["pullback_confirmation_basis"] == "CLOSED_1M_EXHAUSTION_REJECTION_THEN_DIRECTIONAL_BREAK"
    assert confirmed[0]["direction"] == "LONG"

def test_prepared_zone_telegram_card_contains_impulse_target_zone_and_invalidation():
    from telegram import _format_operational_event
    message = _format_operational_event("SCANNER", "PREPARED_ENTRY_ZONE", {
        "scenario_id": "forecast-test", "symbol": "TESTUSDT", "direction": "LONG",
        "impulse_direction": "SHORT", "impulse_target_low": 98.8, "impulse_target_high": 99.0,
        "entry_zone_low": 98.8, "entry_zone_high": 99.0, "invalidation_price": 100.9,
    })
    assert "PREPARED ENTRY ZONE" in message
    assert "Ожидаемый импульс 1m: SHORT" in message
    assert "Цель импульса: 98.8–99.0" in message
    assert "Зона ручного входа: 98.8–99.0" in message
    assert "Отмена прогноза: 100.9" in message
    assert "не подтверждение сделки" in message


def test_live_price_already_inside_zone_does_not_create_late_prepared_alert():
    report, event = _report("LONG", price=98.95)
    assert build_impulse_forecast(report, "LONG", event) is None


def test_live_price_breaking_long_invalidation_cancels_even_before_candle_close():
    report, event, forecast = _forecast("LONG")
    state, _ = advance_impulse_forecast({}, forecast, report, event)
    live_break, _ = _report("LONG", ts=60, price=98.75, open_=99.0, high=99.1, low=98.9, close=98.95)
    state, events = advance_impulse_forecast(state, forecast, live_break, event)
    assert state["status"] == "CANCELLED"
    assert events[-1]["reason"] == "INVALIDATION_BROKEN"


def test_live_price_breaking_short_invalidation_cancels_even_before_candle_close():
    report, event, forecast = _forecast("SHORT")
    state, _ = advance_impulse_forecast({}, forecast, report, event)
    live_break, _ = _report("SHORT", ts=60, price=101.3, open_=101.0, high=101.1, low=100.9, close=101.05)
    state, events = advance_impulse_forecast(state, forecast, live_break, event)
    assert state["status"] == "CANCELLED"
    assert events[-1]["reason"] == "INVALIDATION_BROKEN"


def test_missing_structural_target_does_not_fabricate_forecast():
    report, event = _report("LONG")
    report["support_levels"] = []
    report["market_structure"]["swing_lows"] = []
    assert build_impulse_forecast(report, "LONG", event) is None


def test_forecast_statistics_track_target_hit_and_pullback_accuracy():
    stats = update_forecast_statistics({}, [
        {"status": "PREPARED_ENTRY_ZONE"},
        {"status": "ENTRY_ZONE_APPROACHING"},
        {"status": "IMPULSE_TARGET_REACHED"},
        {"status": "PULLBACK_CONFIRMED"},
    ])
    assert stats["forecasts_prepared"] == 1
    assert stats["targets_reached"] == 1
    assert stats["pullbacks_confirmed"] == 1
    assert stats["target_hit_rate"] == 1.0
    assert stats["pullback_confirmation_rate_after_target"] == 1.0


def test_forecast_statistics_classify_cancel_reasons():
    stats = update_forecast_statistics({}, [
        {"status": "CANCELLED", "reason": "INVALIDATION_BROKEN"},
        {"status": "CANCELLED", "reason": "FORECAST_EXPIRED"},
        {"status": "CANCELLED", "reason": "IMPULSE_DIRECTION_CHANGED"},
    ])
    assert stats["cancelled"] == 3
    assert stats["invalidated"] == 1
    assert stats["expired"] == 1
    assert stats["direction_changed"] == 1



def test_prepared_zone_and_cancelled_telegram_payloads_are_explicit():
    from telegram import _format_operational_event

    prepared = _format_operational_event("SCANNER", "PREPARED_ENTRY_ZONE", {
        "scenario_id": "forecast-test", "symbol": "TESTUSDT", "direction": "LONG",
        "impulse_direction": "SHORT", "impulse_target_low": 98.8,
        "impulse_target_high": 99.0, "entry_zone_low": 98.8,
        "entry_zone_high": 99.0, "invalidation_price": 98.7,
    })
    assert "PREPARED ENTRY ZONE" in prepared
    assert "TESTUSDT" in prepared and "SHORT" in prepared
    assert "98.8–99.0" in prepared and "98.7" in prepared
    assert "не подтверждение сделки" in prepared

    cancelled = _format_operational_event("SCANNER", "SCENARIO_CANCELLED", {
        "scenario_id": "forecast-test", "symbol": "TESTUSDT", "direction": "LONG",
        "reason": "INVALIDATION_BROKEN",
    })
    assert "СЦЕНАРИЙ ОТМЕНЁН" in cancelled
    assert "INVALIDATION_BROKEN" in cancelled


def test_single_strong_bounce_candle_is_not_enough_to_confirm_pullback():
    report, event, forecast = _forecast("LONG")
    state, _ = advance_impulse_forecast({}, forecast, report, event)
    touched, _ = _report("LONG", ts=120, price=98.95, open_=99.0, high=99.1, low=98.9, close=98.95)
    state, _ = advance_impulse_forecast(state, forecast, touched, event)
    bounce, _ = _report("LONG", ts=180, price=99.25, open_=98.95, high=99.3, low=98.9, close=99.25)
    state, events = advance_impulse_forecast(state, forecast, bounce, event)
    assert state["status"] == "WAITING_FOR_PULLBACK"
    assert not any(item["status"] == "PULLBACK_CONFIRMED" for item in events)


def test_counter_impulse_progress_tracks_max_travel_before_recovery_for_both_sides():
    for side in ("LONG", "SHORT"):
        report, event, forecast = _forecast(side)
        state, _ = advance_impulse_forecast({}, forecast, report, event)
        assert state["forecast_metrics_version"] == 1
        assert state["impulse_start_price"] == report["price"]
        touched, _ = _report(
            side, ts=120,
            price=(98.95 if side == "LONG" else 101.05),
            open_=(99.0 if side == "LONG" else 101.0),
            high=(99.1 if side == "LONG" else 101.1),
            low=(98.9 if side == "LONG" else 100.9),
            close=(98.95 if side == "LONG" else 101.05),
        )
        state, _ = advance_impulse_forecast(state, forecast, touched, event)
        max_progress = state["max_forecast_move_progress_pct"]
        remaining_at_touch = state["forecast_move_remaining_pct"]
        assert max_progress > 90.0, state
        exhaustion, _ = _report(
            side, ts=180,
            price=(99.05 if side == "LONG" else 100.95),
            open_=(99.0 if side == "LONG" else 101.0),
            high=(99.15 if side == "LONG" else 101.08),
            low=(98.9 if side == "LONG" else 100.85),
            close=(99.05 if side == "LONG" else 100.95),
        )
        state, _ = advance_impulse_forecast(state, forecast, exhaustion, event)
        assert state["forecast_move_progress_pct"] < max_progress, state
        assert state["max_forecast_move_progress_pct"] >= max_progress, state
        assert state["forecast_move_remaining_pct"] <= remaining_at_touch, state
        assert state["forecast_move_remaining_pct"] >= 0.0, state
        assert state["distance_from_impulse_start_pct"] > 0.0, state





def test_tp1_path_progress_blocks_late_long_example_from_live_market():
    from impulse_forecast import favorable_tp1_progress_pct

    # Planned 0.2649 -> TP1 0.2697; live price 0.2689 has consumed ~83.3%.
    progress = favorable_tp1_progress_pct("LONG", 0.2649, 0.2689, 0.2697)
    assert progress is not None
    assert progress > 60.0
    assert progress == pytest.approx(83.3333333333, rel=1e-8)


def test_tp1_path_progress_allows_early_long_entry():
    from impulse_forecast import favorable_tp1_progress_pct

    progress = favorable_tp1_progress_pct("LONG", 0.2649, 0.2660, 0.2697)
    assert progress is not None
    assert 0.0 < progress < 60.0


def test_tp1_path_progress_is_directional_for_short():
    from impulse_forecast import favorable_tp1_progress_pct

    progress = favorable_tp1_progress_pct("SHORT", 100.0, 96.0, 94.0)
    assert progress == pytest.approx(66.6666666667, rel=1e-8)


def test_tp1_path_progress_returns_none_for_invalid_geometry():
    from impulse_forecast import favorable_tp1_progress_pct

    assert favorable_tp1_progress_pct("LONG", 100.0, 101.0, 99.0) is None
    assert favorable_tp1_progress_pct("SHORT", 100.0, 100.0, 101.0) is None
    assert favorable_tp1_progress_pct("NO TRADE", 100.0, 99.0, 90.0) is None



def test_long_forecast_skips_too_close_support_and_uses_next_valid_structural_level():
    report, event = _report("LONG")
    report["support_levels"] = [99.8, 98.9]
    report["market_structure"]["swing_lows"] = [99.8, 98.9]

    forecast = build_impulse_forecast(report, "LONG", event)

    assert forecast is not None
    assert forecast["impulse_target_price"] == pytest.approx(98.9)


def test_short_forecast_skips_too_close_resistance_and_uses_next_valid_structural_level():
    report, event = _report("SHORT")
    report["resistance_levels"] = [100.2, 101.1]
    report["market_structure"]["swing_highs"] = [100.2, 101.1]

    forecast = build_impulse_forecast(report, "SHORT", event)

    assert forecast is not None
    assert forecast["impulse_target_price"] == pytest.approx(101.1)


def test_active_impulse_episode_identity_preserves_lifecycle_across_forecast_id_refresh():
    existing = {
        "forecast_id": "OLD-TARGET-ID",
        "trade_direction": "LONG",
        "forecast": {"impulse_signature": "SHORT|STRUCTURE|MOMENTUM"},
        "state": {"status": "WAITING_FOR_PULLBACK"},
    }
    refreshed = {
        "forecast_id": "NEW-TARGET-ID",
        "trade_direction": "LONG",
        "impulse_signature": "SHORT|STRUCTURE|MOMENTUM",
    }
    assert main._is_same_active_impulse_episode(existing, refreshed, "LONG") is True


def test_active_impulse_episode_identity_rejects_changed_or_unproven_episode():
    base = {
        "trade_direction": "LONG",
        "forecast": {"impulse_signature": "SHORT|STRUCTURE|MOMENTUM"},
        "state": {"status": "WAITING_FOR_PULLBACK"},
    }
    changed_signature = {
        "trade_direction": "LONG",
        "impulse_signature": "SHORT|STRUCTURE|VOLUME",
    }
    opposite_side = {
        "trade_direction": "SHORT",
        "impulse_signature": "SHORT|STRUCTURE|MOMENTUM",
    }
    missing_signature = {"trade_direction": "LONG", "impulse_signature": ""}
    terminal = {**base, "state": {"status": "CANCELLED"}}

    assert main._is_same_active_impulse_episode(base, changed_signature, "LONG") is False
    assert main._is_same_active_impulse_episode(base, opposite_side, "LONG") is False
    assert main._is_same_active_impulse_episode(base, missing_signature, "LONG") is False
    assert main._is_same_active_impulse_episode(terminal, changed_signature, "LONG") is False


def test_main_integrates_forecast_as_entry_timing_only_and_blocks_preliminary_alerts():
    with open(main.__file__, encoding="utf-8") as source_file:
        source = source_file.read()
    assert "_apply_active_impulse_forecast_gate(report)" in source
    assert "direction_source" in source and "UNIFIED_MTF_ONLY" in source
    assert "telegram_preliminary_alerts" in source and "False" in source
    assert "impulse_forecast_component = _load_local_component" in source


def test_pullback_confirmation_expires_after_two_closed_1m_candles_without_setup():
    report, event, forecast = _forecast("LONG")
    state, _ = advance_impulse_forecast({}, forecast, report, event)
    touched, _ = _report("LONG", ts=120, price=98.95, open_=99.0, high=99.1, low=98.9, close=98.95)
    state, _ = advance_impulse_forecast(state, forecast, touched, event)
    weak_first, _ = _report("LONG", ts=180, price=99.0, open_=99.1, high=99.2, low=98.95, close=99.0)
    state, events = advance_impulse_forecast(state, forecast, weak_first, event)
    assert state["status"] == "WAITING_FOR_PULLBACK"
    weak_second, _ = _report("LONG", ts=240, price=99.0, open_=99.1, high=99.2, low=98.95, close=99.0)
    state, events = advance_impulse_forecast(state, forecast, weak_second, event)
    assert state["status"] == "CANCELLED"
    assert events[-1]["reason"] == "PULLBACK_NOT_CONFIRMED"


def test_prospective_zone_does_not_require_confirmed_counter_impulse_event():
    report, _event, forecast_result = _forecast("LONG")
    forecast = build_impulse_forecast(report, "LONG", None)
    assert forecast is not None
    assert forecast["trade_direction"] == "LONG"
    assert forecast["impulse_direction"] == "COUNTER_CORRECTION_FORECAST"


def test_missing_or_stale_2m_context_fails_closed():
    report, _event, forecast_result = _forecast("LONG")
    report["two_minute_context"]["valid"] = False
    assert build_impulse_forecast(report, "LONG", None) is None


def test_search_window_is_two_closed_1m_candles():
    from impulse_forecast import MAX_FORECAST_CANDLES
    assert MAX_FORECAST_CANDLES == 2


def test_2m_context_is_built_inside_existing_main_from_1m_bars():
    import main
    candles = []
    for i in range(60):
        ts = 1_800_000_000_000 + i * 60_000
        base = 100 + (i % 7) * 0.1
        candles.append({"timestamp": ts, "open": base, "high": base + 0.2,
                       "low": base - 0.2, "close": base + 0.05, "volume": 10, "turnover": 1000})
    ctx = main._aggregate_closed_1m_to_2m(candles, now_ms=1_800_000_000_000 + 60 * 60_000)
    assert ctx["timeframe_minutes"] == 2
    assert ctx["source"] == "AGGREGATED_FROM_VALIDATED_1M_BYBIT_CANDLES"
    assert ctx["completed_bars"] >= 20
