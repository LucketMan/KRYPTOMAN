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


def test_legacy_1m_forecast_lifecycle_is_absent_from_main():
    source = (ROOT / "main.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    function_names = {
        node.name for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    }
    assert "_update_impulse_forecast_lifecycle" not in function_names
    assert "impulse_forecast_component" not in source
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


def test_2m_is_collected_as_entry_timing_context_not_primary_mtf_vote():
    source = (ROOT / "main.py").read_text(encoding="utf-8")
    assert '"2"' in source.split("ANALYSIS_TIMEFRAMES =", 1)[1].splitlines()[0]
    assert '"2": 2' in source.split("TIMEFRAME_MINUTES =", 1)[1].splitlines()[0]
    assert "2m is collected for short-term entry timing only" in source
    # The required senior/working MTF gate remains fixed; 2m is not a required directional frame.
    assert 'required_labels = {"5m", "15m", "30m", "1h", "2h", "4h"}' in source


def test_main_bounds_entry_search_to_120_seconds_and_requires_zone_price_before_telegram():
    source = (ROOT / "main.py").read_text(encoding="utf-8")
    record = source[source.index("def _record_scenario(report: dict)"):]
    assert "created_age > ENTRY_SEARCH_MAX_SECONDS" in record
    assert "T3_ENTRY_SEARCH_TIMEOUT_120S" in record
    assert "not entry_low <= live_price <= entry_high" in record
    assert "ENTRY_SEARCH_WAITING" in record
    assert "ZONE_REACHED_FINAL_MTF_CONFIRMED" in record
    assert "should_notify = False" in record
    assert "_final_pretelegram_market_gate" in record


def test_t3_entry_search_does_not_make_1m_or_2m_a_directional_vote():
    source = (ROOT / "main.py").read_text(encoding="utf-8")
    assert 'required_labels = {"5m", "15m", "30m", "1h", "2h", "4h"}' in source
    assert "1m/2m are timing context only" in source
    assert "T3 bounded entry search" in source


def test_t3_scenario_identity_is_stable_across_price_sl_tp_recalculation():
    source = (ROOT / "main.py").read_text(encoding="utf-8")
    record = source[source.index("def _record_scenario(report: dict)"):]
    material = record[record.index("material ="):record.index("scenario_key =")]
    assert "report_direction" in material
    assert "report.get(\"symbol\")" in material
    assert "scenario.get(\"entry_price\")" not in material
    assert "scenario.get(\"stop_loss\")" not in material
    assert "scenario.get(\"take_profit_2\")" not in material
    assert "created_at = now" in record


def test_t3_zone_touch_alone_never_confirms_or_sends_signal():
    source = (ROOT / "main.py").read_text(encoding="utf-8")
    record = source[source.index("def _record_scenario(report: dict)"):]
    assert "entry_continuation_confirmed" in record
    assert "ZONE_TOUCHED_WAITING_CONTINUATION" in record
    assert "if not continuation or fresh_confirmation_age is None or fresh_confirmation_age > 120:" in record
    assert "should_notify = False" in record
