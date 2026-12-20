"""Regression coverage for unified MTF scenario entry-timing lifecycle."""

from datetime import datetime, timezone
import main


def _mtf_snapshot():
    return {
        "scenario_id": "mtf-lifecycle-test",
        "symbol": "TESTUSDT",
        "timeframe": "MTF",
        "direction": "LONG BIAS",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "lifecycle_status": "WAITING_FOR_ENTRY",
        "entry_confirmation_state": "WAITING_FOR_RETEST",
        "entry_confirmation_notified": False,
        "signal_approved": True,
        "final_approved": True,
        "scenario": {
            "entry_price": 98.5,
            "entry_zone_low": 98.0,
            "entry_zone_high": 99.0,
            "stop_loss": 97.0,
            "take_profit_1": 105.0,
            "take_profit_2": 108.0,
            "take_profit_3": 110.0,
            "scenario_created": True,
        },
    }


def _closed_1m(ts, open_, high, low, close):
    return {
        "symbol": "TESTUSDT",
        "timeframe": "1m",
        "price": close,
        "last_closed_candle": {
            "timestamp": ts,
            "open": open_,
            "high": high,
            "low": low,
            "close": close,
        },
    }


def test_unified_mtf_scenario_is_not_superseded_by_1m_entry_timing():
    state = {"scenarios": {"mtf-lifecycle-test": _mtf_snapshot()}, "positions": {}, "alerted": {}}
    monkeypatch = __import__("pytest").MonkeyPatch()
    monkeypatch.setattr(main, "_load_runtime_state", lambda: state)
    monkeypatch.setattr(main, "_save_runtime_state", lambda: None)
    monkeypatch.setattr(main, "_queue_telegram_operational_event", lambda *a, **k: None)
    try:
        main._update_existing_scenarios(_closed_1m(1797752160, 100.0, 100.1, 98.7, 98.8))
        snap = state["scenarios"]["mtf-lifecycle-test"]
        assert snap["lifecycle_status"] != "SUPERSEDED_BY_MTF"
        assert snap["entry_confirmation_state"] == "RETEST_SEEN"
        assert snap["entry_retest_timestamp"] == 1797752160
    finally:
        monkeypatch.undo()


def test_unified_mtf_scenario_confirms_entry_on_later_closed_1m_reaction():
    state = {"scenarios": {"mtf-lifecycle-test": _mtf_snapshot()}, "positions": {}, "alerted": {}}
    monkeypatch = __import__("pytest").MonkeyPatch()
    monkeypatch.setattr(main, "_load_runtime_state", lambda: state)
    monkeypatch.setattr(main, "_save_runtime_state", lambda: None)
    monkeypatch.setattr(main, "_queue_telegram_operational_event", lambda *a, **k: None)
    try:
        main._update_existing_scenarios(_closed_1m(1797752160, 100.0, 100.1, 98.7, 98.8))
        main._update_existing_scenarios(_closed_1m(1797752220, 98.8, 99.2, 98.7, 99.1))
        snap = state["scenarios"]["mtf-lifecycle-test"]
        assert snap["lifecycle_status"] != "SUPERSEDED_BY_MTF"
        assert snap["entry_confirmation_state"] == "CONFIRMED"
        assert snap["entry_condition_confirmed_price"] == 99.1
        assert snap["entry_condition_confirmed_timeframe"] == "1m"
    finally:
        monkeypatch.undo()
