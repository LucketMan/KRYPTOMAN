"""Historical unit tests for the inactive legacy impulse-forecast helper.

These tests do not represent the active KRYPTOMAN signal path. The runtime
uses observed 1m counter-impulses and structural limit-entry zones instead.
"""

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
    return {
        "symbol": "TESTUSDT", "timeframe_minutes": 1,
        "core_validation_passed": True, "core_technical_contract_passed": True,
        "price": price, "atr14": 1.0,
        "support_levels": supports, "resistance_levels": resistances,
        "market_structure": {"swing_lows": swing_lows, "swing_highs": swing_highs},
        "last_closed_candle_timestamp": ts,
        "last_closed_candle": {
            "timestamp": ts, "open": open_, "high": high, "low": low, "close": close,
        },
    }, {"direction": event_direction, "stage": "DEVELOPING REVERSAL", "signature": event_direction + "|STRUCTURE|MOMENTUM"}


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
    assert state["status"] == "CANCELLED"
    assert events[-1]["reason"] == "IMPULSE_DIRECTION_CHANGED"


def test_unreached_forecast_expires_without_creating_a_trade():
    report, event, forecast = _forecast("LONG")
    state, _ = advance_impulse_forecast({}, forecast, report, event)
    for ts in range(120, 120 + 21 * 60, 60):
        next_report, _ = _report("LONG", ts=ts, price=99.6, open_=99.5, high=99.8, low=99.4, close=99.6)
        state, events = advance_impulse_forecast(state, forecast, next_report, event)
        if state.get("status") == "CANCELLED":
            break
    assert state["status"] == "CANCELLED"
    assert state["cancel_reason"] == "FORECAST_EXPIRED"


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


def test_forecast_accuracy_statistics_survive_runtime_state_reload(tmp_path):
    import copy
    import main

    original = {
        "path": main.RUNTIME_STATE_PATH,
        "state": copy.deepcopy(main.RUNTIME_STATE),
        "loaded": main.RUNTIME_STATE_LOADED,
        "load_error": main.RUNTIME_STATE_LOAD_ERROR,
        "committed": copy.deepcopy(main._RUNTIME_STATE_COMMITTED),
    }
    try:
        main.RUNTIME_STATE_PATH = tmp_path / "kryptoman_runtime_state.json"
        main.RUNTIME_STATE = {
            "schema_version": 1, "scenarios": {}, "positions": {}, "alerted": {},
            "pending_reversal_scans": {}, "decision_history": {},
            "impulse_forecast_statistics": {
                "TESTUSDT": {
                    "forecasts_prepared": 2, "targets_reached": 1,
                    "pullbacks_confirmed": 1, "target_hit_rate": 0.5,
                    "pullback_confirmation_rate_after_target": 1.0,
                }
            },
        }
        main.RUNTIME_STATE_LOADED = True
        main.RUNTIME_STATE_LOAD_ERROR = None
        main._RUNTIME_STATE_COMMITTED = copy.deepcopy(main.RUNTIME_STATE)
        main._save_runtime_state()

        main.RUNTIME_STATE = {
            "schema_version": 1, "scenarios": {}, "positions": {}, "alerted": {},
            "pending_reversal_scans": {}, "decision_history": {},
            "impulse_forecast_statistics": {},
        }
        main.RUNTIME_STATE_LOADED = False
        main.RUNTIME_STATE_LOAD_ERROR = None
        main._RUNTIME_STATE_COMMITTED = None
        loaded = main._load_runtime_state()
        assert loaded["impulse_forecast_statistics"]["TESTUSDT"]["target_hit_rate"] == 0.5
        assert loaded["impulse_forecast_statistics"]["TESTUSDT"]["pullback_confirmation_rate_after_target"] == 1.0
    finally:
        main.RUNTIME_STATE_PATH = original["path"]
        main.RUNTIME_STATE = original["state"]
        main.RUNTIME_STATE_LOADED = original["loaded"]
        main.RUNTIME_STATE_LOAD_ERROR = original["load_error"]
        main._RUNTIME_STATE_COMMITTED = original["committed"]


def test_single_strong_bounce_candle_is_not_enough_to_confirm_pullback():
    report, event, forecast = _forecast("LONG")
    state, _ = advance_impulse_forecast({}, forecast, report, event)
    touched, _ = _report("LONG", ts=120, price=98.95, open_=99.0, high=99.1, low=98.9, close=98.95)
    state, _ = advance_impulse_forecast(state, forecast, touched, event)
    bounce, _ = _report("LONG", ts=180, price=99.25, open_=98.95, high=99.3, low=98.9, close=99.25)
    state, events = advance_impulse_forecast(state, forecast, bounce, event)
    assert state["status"] == "WAITING_FOR_PULLBACK"
    assert not any(item["status"] == "PULLBACK_CONFIRMED" for item in events)


def test_main_releases_deferred_approved_signal_only_after_1m_pullback_confirmation(tmp_path, monkeypatch):
    import copy
    from concurrent.futures import Future
    import main

    report, event, forecast = _forecast("LONG")
    state, _ = advance_impulse_forecast({}, forecast, report, event)
    state.update({
        "status": "WAITING_FOR_PULLBACK",
        "zone_touched_timestamp": 120,
        "pullback_exhaustion_timestamp": 180,
        "pullback_exhaustion_high": 99.15,
        "pullback_exhaustion_low": 98.90,
        "last_candle_timestamp": 180,
        "last_candle_high": 99.15,
        "last_candle_low": 98.90,
        "last_candle_close": 99.05,
        "last_candle_open": 99.0,
    })
    pending_payload = {
        "symbol": "TESTUSDT", "direction": "LONG BIAS", "scenario_id": "forecast-test",
        "signal_approved": True, "final_approved": True, "signal_status": "CANDIDATE",
        "critic_available": True, "financial_scenario_valid": True, "final_status": "APPROVED",
        "profitability_scenario": {
            "scenario_created": True, "approved": True, "signal_approved": True,
            "scenario_status": "APPROVED", "scenario_id": "forecast-test",
            "entry_price": 99.0, "entry_zone_low": 98.8, "entry_zone_high": 99.2, "stop_loss": 97.0,
            "take_profit_1": 101.0, "take_profit_2": 102.0, "take_profit_3": 103.0,
        },
    }
    record = {
        "forecast_id": forecast["forecast_id"], "symbol": "TESTUSDT",
        "trade_direction": "LONG", "forecast": forecast, "state": state,
        "pending_signal_payload": pending_payload,
        "pending_signal_dedupe_key": "signal:forecast-test:initial",
        "scenario_id": "forecast-test", "signal_delivery_status": "WAITING_FOR_1M_PULLBACK",
    }
    original = {
        "path": main.RUNTIME_STATE_PATH, "state": copy.deepcopy(main.RUNTIME_STATE),
        "loaded": main.RUNTIME_STATE_LOADED, "load_error": main.RUNTIME_STATE_LOAD_ERROR,
        "committed": copy.deepcopy(main._RUNTIME_STATE_COMMITTED),
    }
    queued = []
    future = Future()
    future.set_result({"sent": True, "status": "QUEUED"})
    monkeypatch.setattr(main.telegram_component, "send_signal_async", lambda payload, dedupe_key=None: queued.append((payload, dedupe_key)) or future)
    monkeypatch.setattr(main, "_track_telegram_delivery", lambda *args, **kwargs: None)
    monkeypatch.setattr(main, "_queue_telegram_operational_event", lambda *args, **kwargs: True)
    try:
        main.RUNTIME_STATE_PATH = tmp_path / "kryptoman_runtime_state.json"
        main.RUNTIME_STATE = {
            "schema_version": 1, "scenarios": {}, "positions": {}, "alerted": {},
            "pending_reversal_scans": {}, "decision_history": {},
            "impulse_forecasts": {"TESTUSDT": record},
            "impulse_forecast_statistics": {},
        }
        main.RUNTIME_STATE_LOADED = True
        main.RUNTIME_STATE_LOAD_ERROR = None
        main._RUNTIME_STATE_COMMITTED = copy.deepcopy(main.RUNTIME_STATE)
        breakout, _ = _report("LONG", ts=240, price=99.25, open_=99.1, high=99.3, low=99.05, close=99.25)
        breakout["timeframe"] = "1m"
        breakout["live_price_status"] = "FRESH_TICKER"
        breakout["live_price_age_seconds"] = 1.0
        breakout["early_market_warning"] = None
        main._update_impulse_forecast_lifecycle(breakout)
        current = main.RUNTIME_STATE["impulse_forecasts"]["TESTUSDT"]
        assert current["state"]["status"] == "CONFIRMED"
        assert current["pending_signal_payload"] is not None
        assert current["signal_delivery_status"] == "READY_FOR_FINAL_MTF_REVALIDATION"
        assert main.RUNTIME_STATE["impulse_forecast_statistics"]["TESTUSDT"]["pullbacks_confirmed"] == 1
        # The 1m worker confirms entry timing but must not bypass the next
        # unified 5m MTF/structure/fresh-price final gate.
        assert queued == []
    finally:
        main.RUNTIME_STATE_PATH = original["path"]
        main.RUNTIME_STATE = original["state"]
        main.RUNTIME_STATE_LOADED = original["loaded"]
        main.RUNTIME_STATE_LOAD_ERROR = original["load_error"]
        main._RUNTIME_STATE_COMMITTED = original["committed"]


def test_final_signal_releases_only_after_next_5m_mtf_and_fresh_price_revalidation(tmp_path, monkeypatch):
    import copy
    import hashlib
    from concurrent.futures import Future
    import main

    initial_report, impulse_event, forecast = _forecast("LONG")
    confirmed_state, _ = advance_impulse_forecast({}, forecast, initial_report, impulse_event)
    touched, _ = _report("LONG", ts=120, price=98.95, open_=99.0, high=99.1, low=98.9, close=98.95)
    confirmed_state, _ = advance_impulse_forecast(confirmed_state, forecast, touched, impulse_event)
    exhaustion, _ = _report("LONG", ts=180, price=99.05, open_=99.0, high=99.15, low=98.9, close=99.05)
    confirmed_state, _ = advance_impulse_forecast(confirmed_state, forecast, exhaustion, impulse_event)
    breakout, _ = _report("LONG", ts=240, price=99.25, open_=99.1, high=99.3, low=99.05, close=99.25)
    confirmed_state, confirmation_events = advance_impulse_forecast(
        confirmed_state, forecast, breakout, impulse_event
    )
    assert confirmed_state["status"] == "CONFIRMED"
    assert confirmation_events[-1]["status"] == "PULLBACK_CONFIRMED"
    # The unit lifecycle uses synthetic candle timestamps; final Telegram
    # revalidation must receive a realistic wall-clock confirmation timestamp.
    import time
    confirmed_state["confirmed_candle_timestamp"] = int(time.time())
    forecast["confirmed_candle_timestamp"] = confirmed_state["confirmed_candle_timestamp"]
    scenario = {
        "scenario_created_at": main.utc_now(),
        "scenario_created": True, "approved": True, "signal_approved": True,
        "scenario_status": "APPROVED", "entry_price": 99.0,
        "entry_zone_low": 98.8, "entry_zone_high": 99.2,
        "stop_loss": 97.0, "take_profit_1": 101.5,
        "take_profit_2": 103.5, "take_profit_3": 105.0,
    }
    material = "|".join(str(x) for x in (
        "TESTUSDT", "5m", "LONG BIAS", scenario["entry_price"],
        scenario["stop_loss"], scenario["take_profit_2"], "NORMAL",
    ))
    scenario_id = hashlib.sha256(material.encode("utf-8")).hexdigest()[:24]
    pending_payload = {
        "symbol": "TESTUSDT", "timeframe": "5m", "timeframe_minutes": 5,
        "direction": "LONG BIAS", "scenario_id": scenario_id,
        "signal_approved": True, "final_approved": True, "signal_status": "CANDIDATE",
        "critic_available": True, "financial_scenario_valid": True, "final_status": "APPROVED",
        "profitability_scenario": copy.deepcopy(scenario),
        "impulse_forecast": copy.deepcopy(forecast),
        "entry_confirmation_state": "1M_PULLBACK_CONFIRMED",
    }
    forecast_record = {
        "forecast_id": forecast["forecast_id"], "symbol": "TESTUSDT",
        "trade_direction": "LONG", "forecast": copy.deepcopy(forecast),
        "state": copy.deepcopy(confirmed_state),
        "pending_signal_payload": pending_payload,
        "pending_signal_dedupe_key": f"scenario:{scenario_id}",
        "scenario_id": scenario_id,
        "signal_delivery_status": "READY_FOR_FINAL_MTF_REVALIDATION",
    }
    original = {
        "path": main.RUNTIME_STATE_PATH, "state": copy.deepcopy(main.RUNTIME_STATE),
        "loaded": main.RUNTIME_STATE_LOADED, "load_error": main.RUNTIME_STATE_LOAD_ERROR,
        "committed": copy.deepcopy(main._RUNTIME_STATE_COMMITTED),
    }
    queued = []
    future = Future()
    future.set_result({"sent": True, "status": "QUEUED"})
    monkeypatch.setattr(main.telegram_component, "send_signal_async",
                        lambda payload, dedupe_key=None: queued.append((payload, dedupe_key)) or future)
    monkeypatch.setattr(main, "_track_telegram_delivery", lambda *args, **kwargs: None)
    monkeypatch.setattr(main.memory_component, "save_knowledge", lambda *args, **kwargs: True)
    monkeypatch.setattr(main, "_queue_telegram_operational_event", lambda *args, **kwargs: True)
    try:
        main.RUNTIME_STATE_PATH = tmp_path / "kryptoman_runtime_state.json"
        main.RUNTIME_STATE = {
            "schema_version": 1, "scenarios": {}, "positions": {},
            "alerted": {f"scenario:{scenario_id}": {
                "status": "DEFERRED_1M_PULLBACK", "updated_at": main.utc_now(),
            }},
            "pending_reversal_scans": {}, "decision_history": {},
            "impulse_forecasts": {"TESTUSDT": forecast_record},
            "impulse_forecast_statistics": {},
        }
        main.RUNTIME_STATE_LOADED = True
        main.RUNTIME_STATE_LOAD_ERROR = None
        main._RUNTIME_STATE_COMMITTED = copy.deepcopy(main.RUNTIME_STATE)
        final_report = {
            "symbol": "TESTUSDT", "timeframe": "5m", "timeframe_minutes": 5,
            "analysis_role": "MAIN_AGGREGATED", "direction": "LONG BIAS",
            "price": 99.25, "live_price_status": "FRESH_TICKER",
            "live_price_age_seconds": 1.0,
            "signal_approved": True, "final_approved": True, "signal_status": "CANDIDATE",
            "critic_available": True, "financial_scenario_valid": True,
            "final_status": "APPROVED", "critic_errors": [],
            "profitability_scenario": copy.deepcopy(scenario),
            "impulse_forecast": copy.deepcopy(forecast),
            "multi_timeframe_alignment": {
                "status": "ALIGNED", "direction": "LONG", "current_direction": "LONG BIAS",
                "required_coverage": True, "required_timeframes": [5, 15, 30, 60, 120, 240],
                "missing_required_timeframes": [],
                "timeframes": {name: {"direction": "LONG BIAS"} for name in ("5m", "15m", "30m", "1h", "2h", "4h")},
                "family_long_votes": 4, "family_short_votes": 0, "family_required_votes": 4,
                "hard_higher_conflict": False, "higher_majority_opposition": False,
                "confirmed_senior_reversal": False, "opposite_choch_block": False,
                "strong_30m_conflict": False, "strong_senior_structure_conflict": False,
            },
            "market_structure": {"event": "BOS_BULLISH"},
            "decisions_report": {"family_votes": 4, "required_votes": 4},
            "warnings": [],
        }
        outcome = main._record_scenario(final_report)
        assert outcome == "QUEUED"
        assert len(queued) == 1
        assert queued[0][1] == f"scenario:{scenario_id}"
        assert queued[0][0]["final_approved"] is True
        assert queued[0][0]["impulse_forecast"]["status"] == "CONFIRMED"
        assert queued[0][0]["profitability_scenario"]["final_entry_timing_metrics"]
        assert main.RUNTIME_STATE["alerted"][f"scenario:{scenario_id}"]["status"] == "PENDING"
    finally:
        main.RUNTIME_STATE_PATH = original["path"]
        main.RUNTIME_STATE = original["state"]
        main.RUNTIME_STATE_LOADED = original["loaded"]
        main.RUNTIME_STATE_LOAD_ERROR = original["load_error"]
        main._RUNTIME_STATE_COMMITTED = original["committed"]


def test_main_defers_final_card_and_stores_prepared_zone_internally(tmp_path, monkeypatch):
    import copy
    from unittest.mock import Mock
    import main

    one_minute_report, impulse_event, forecast = _forecast("LONG")
    scenario = {
        "scenario_created": True, "approved": True, "signal_approved": True,
        "scenario_status": "APPROVED", "scenario_id": "forecast-defer-test",
        "entry_price": 99.0, "entry_zone_low": 98.8, "entry_zone_high": 99.2,
        "stop_loss": 97.0, "take_profit_1": 101.0, "take_profit_2": 102.0,
        "take_profit_3": 103.0, "reward_to_risk": 2.0,
    }
    report = {
        "symbol": "TESTUSDT", "timeframe": "5m", "timeframe_minutes": 5,
        "analysis_role": "MAIN_AGGREGATED",
        "direction": "LONG BIAS", "price": 100.0,
        "signal_approved": True, "final_approved": True, "signal_status": "CANDIDATE",
        "critic_available": True, "financial_scenario_valid": True,
        "final_status": "APPROVED_WITH_WARNINGS",
        "profitability_scenario": copy.deepcopy(scenario),
        "pullback_entry_context": {"status": "CANDIDATE_CORRECTIVE_PULLBACK"},
        "one_minute_forecast_source": copy.deepcopy(one_minute_report),
        "early_market_warning": copy.deepcopy(impulse_event),
        "impulse_forecast": copy.deepcopy(forecast),
        "multi_timeframe_alignment": {"timeframes": {"5m": {"direction": "LONG"}, "15m": {"direction": "LONG"}}},
        "decisions_report": {"family_votes": 4, "required_votes": 4},
        "warnings": [],
    }
    original = {
        "path": main.RUNTIME_STATE_PATH, "state": copy.deepcopy(main.RUNTIME_STATE),
        "loaded": main.RUNTIME_STATE_LOADED, "load_error": main.RUNTIME_STATE_LOAD_ERROR,
        "committed": copy.deepcopy(main._RUNTIME_STATE_COMMITTED),
    }
    events = []
    sender = Mock()
    monkeypatch.setattr(main, "_queue_telegram_operational_event", lambda domain, kind, payload, dedupe: events.append((domain, kind, payload, dedupe)) or True)
    monkeypatch.setattr(main.telegram_component, "send_signal_async", sender)
    monkeypatch.setattr(main.memory_component, "save_knowledge", lambda *args, **kwargs: True)
    try:
        main.RUNTIME_STATE_PATH = tmp_path / "kryptoman_runtime_state.json"
        main.RUNTIME_STATE = {
            "schema_version": 1, "scenarios": {}, "positions": {}, "alerted": {},
            "pending_reversal_scans": {}, "decision_history": {},
            "impulse_forecasts": {}, "impulse_forecast_statistics": {},
        }
        main.RUNTIME_STATE_LOADED = True
        main.RUNTIME_STATE_LOAD_ERROR = None
        main._RUNTIME_STATE_COMMITTED = copy.deepcopy(main.RUNTIME_STATE)
        outcome = main._record_scenario(report)
        assert outcome == "FORECAST_PENDING"
        sender.assert_not_called()
        assert events == []
        forecast_record = main.RUNTIME_STATE["impulse_forecasts"]["TESTUSDT"]
        assert forecast_record["prepared_zone_payload"]["forecast_validated"] is True
        assert forecast_record["prepared_zone_payload"]["signal_approved"] is True
        assert any(item.get("status") == "DEFERRED_1M_PULLBACK" for item in main.RUNTIME_STATE["alerted"].values())
        assert forecast_record["scenario_id"] in main.RUNTIME_STATE["scenarios"]
        assert main.RUNTIME_STATE["impulse_forecasts"]["TESTUSDT"]["pending_signal_payload"] is not None
    finally:
        main.RUNTIME_STATE_PATH = original["path"]
        main.RUNTIME_STATE = original["state"]
        main.RUNTIME_STATE_LOADED = original["loaded"]
        main.RUNTIME_STATE_LOAD_ERROR = original["load_error"]
        main._RUNTIME_STATE_COMMITTED = original["committed"]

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
