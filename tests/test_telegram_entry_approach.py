"""Regression tests: scanner Telegram is final LONG/SHORT only."""

import ast
from pathlib import Path
from unittest.mock import patch

import telegram

ROOT = Path(__file__).resolve().parents[1]


def _payload(**overrides):
    data = {
        "scenario_id": "scenario-123",
        "symbol": "BTCUSDT",
        "direction": "LONG",
        "scenario_approved": True,
        "signal_approved": True,
        "final_approved": True,
        "approach_status": "APPROACHING",
        "current_price": 100.0,
        "entry_zone_low": 98.0,
        "entry_zone_high": 99.0,
        "occurred_at": "2026-12-19T12:00:00+00:00",
    }
    data.update(overrides)
    return data


def test_entry_approach_is_never_sent_to_telegram():
    with patch.object(telegram, "send_message_async") as send:
        result = telegram.send_scanner_event(
            "ENTRY_APPROACH", _payload(), dedupe_key="entry-approach", asynchronous=True
        )
    send.assert_not_called()
    assert result["sent"] is False
    assert result["status"] == "SUPPRESSED_INTERNAL_SCANNER_LIFECYCLE"


def test_prepared_entry_zone_is_never_sent_to_telegram():
    with patch.object(telegram, "send_message_async") as send:
        result = telegram.send_scanner_event(
            "PREPARED_ENTRY_ZONE", _payload(), dedupe_key="prepared-zone", asynchronous=True
        )
    send.assert_not_called()
    assert result["status"] == "SUPPRESSED_INTERNAL_SCANNER_LIFECYCLE"


def test_entry_confirmation_and_scenario_lifecycle_events_are_internal():
    for event in ("ENTRY_CONDITION_CONFIRMED", "ENTRY_MISSED", "SCENARIO_CANCELLED", "SCENARIO_EXPIRED"):
        with patch.object(telegram, "send_message_async") as send:
            result = telegram.send_scanner_event(event, _payload(), dedupe_key=event, asynchronous=True)
        send.assert_not_called()
        assert result["status"] == "SUPPRESSED_INTERNAL_SCANNER_LIFECYCLE"


def test_only_final_signal_new_reaches_signal_sender():
    report = {"symbol": "BTCUSDT", "direction": "LONG", "signal_approved": True, "final_approved": True}
    with patch.object(telegram, "send_signal_async", return_value={"queued": True}) as send:
        result = telegram.send_scanner_event(
            "SIGNAL_NEW", {"report": report}, dedupe_key="final-signal", asynchronous=True
        )
    send.assert_called_once()
    assert send.call_args.args[0] is report
    assert result == {"queued": True}


def test_active_1m_forecast_is_integrated_as_timing_gate_only():
    source = (ROOT / "main.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    function_names = {
        node.name for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    }
    assert "_apply_active_impulse_forecast_gate" in function_names
    assert "_apply_active_impulse_forecast_gate(report)" in source
    assert "UNIFIED_MTF_ONLY" in source
    assert "telegram_preliminary_alerts" in source
    assert "MANDATORY_1M_ENTRY_FORECAST_MISSING" not in source


def test_main_keeps_unknown_funding_explicitly_excluded():
    source = (ROOT / "main.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    builder = next(
        node for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name == "calculate_profitability_scenario"
    )
    builder_source = ast.get_source_segment(source, builder)
    assert "funding_available = funding_rate is not None" in builder_source
    assert '"funding_included": funding_available' in builder_source
    assert "Funding rate unavailable; funding cost is unknown and excluded from the estimate." in builder_source


def test_missing_or_unconfirmed_1m_forecast_never_revokes_final_mtf_approval():
    from main import _apply_active_impulse_forecast_gate

    report = {
        "symbol": "BTCUSDT",
        "direction": "LONG",
        "signal_approved": True,
        "final_approved": True,
        "signal_status": "CANDIDATE",
        "final_status": "APPROVED",
        "profitability_scenario": {
            "scenario_created": True,
            "approved": True,
            "signal_approved": True,
            "scenario_status": "APPROVED",
            "entry_price": 99.0,
            "entry_zone_low": 98.8,
            "entry_zone_high": 99.2,
            "stop_loss": 97.0,
            "take_profit_1": 101.0,
            "take_profit_2": 102.0,
            "take_profit_3": 103.0,
        },
    }
    before = {
        key: report[key]
        for key in ("signal_approved", "final_approved", "signal_status", "final_status")
    }
    _apply_active_impulse_forecast_gate(report)
    assert {key: report[key] for key in before} == before
    assert report["profitability_scenario"]["approved"] is True
    assert report["profitability_scenario"]["scenario_status"] == "APPROVED"
    assert report["entry_timing_confirmation"]["status"] == "NOT_REQUIRED_FOR_SIGNAL"
    assert report["impulse_forecast_gate"]["is_signal_veto"] is False


def test_impulse_forecast_helper_has_no_signal_approval_mutations():
    source = (ROOT / "main.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    helper = next(
        node for node in tree.body
        if isinstance(node, ast.FunctionDef)
        and node.name == "_apply_active_impulse_forecast_gate"
    )
    helper_source = ast.get_source_segment(source, helper)
    assert 'report["signal_approved"] = False' not in helper_source
    assert 'report["final_approved"] = False' not in helper_source
    assert 'scenario["approved"] = False' not in helper_source
    assert 'scenario["scenario_status"] = "REJECTED"' not in helper_source
