"""Regression tests for the one-shot 1m Entry Zone Telegram reminder."""

import ast
from pathlib import Path
from unittest.mock import patch

import telegram


def _approved_payload(**overrides):
    payload = {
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
    payload.update(overrides)
    return payload


def test_approved_entry_approach_is_queued_once_through_gateway():
    with patch.object(telegram, "send_message_async", return_value={"sent": True}) as send:
        result = telegram.send_scanner_event(
            "ENTRY_APPROACH",
            _approved_payload(),
            dedupe_key="scenario:scenario-123:event:ENTRY_APPROACH",
            asynchronous=True,
        )

    assert send.call_count == 1
    assert result == {"sent": True}


def test_entry_approach_is_suppressed_without_full_scenario_approval():
    with patch.object(telegram, "send_message_async") as send:
        result = telegram.send_scanner_event(
            "ENTRY_APPROACH",
            _approved_payload(final_approved=False),
            dedupe_key="scenario:scenario-123:event:ENTRY_APPROACH",
            asynchronous=True,
        )

    assert send.call_count == 0
    assert result["status"] == "SUPPRESSED_UNAPPROVED_ENTRY_APPROACH"


def test_entry_approach_is_suppressed_for_invalid_zone_state():
    with patch.object(telegram, "send_message_async") as send:
        result = telegram.send_scanner_event(
            "ENTRY_APPROACH",
            _approved_payload(approach_status="PREPARED"),
            dedupe_key="scenario:scenario-123:event:ENTRY_APPROACH",
            asynchronous=True,
        )

    assert send.call_count == 0
    assert result["status"] == "SUPPRESSED_INVALID_ENTRY_APPROACH"


def test_main_1m_worker_routes_approach_and_touch_to_scenario_dedupe_key():
    main_path = Path(__file__).with_name("main.py")
    source = main_path.read_text(encoding="utf-8")
    tree = ast.parse(source)
    worker = next(
        node for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and node.name == "_update_impulse_forecast_lifecycle"
    )
    worker_source = ast.get_source_segment(source, worker)

    assert '"ENTRY_ZONE_APPROACHING", "IMPULSE_TARGET_REACHED"' in worker_source
    assert '_queue_telegram_operational_event(' in worker_source
    assert '"SCANNER", "ENTRY_APPROACH"' in worker_source
    assert 'scenario:{scenario_id}:event:ENTRY_APPROACH' in worker_source
    assert 'scenario_snapshot.get("final_approved") is True' in worker_source


def test_main_does_not_claim_unavailable_funding_was_included():
    main_source = Path(__file__).with_name("main.py").read_text(encoding="utf-8")
    tree = ast.parse(main_source)
    scenario_builder = next(
        node for node in tree.body
        if isinstance(node, ast.FunctionDef)
        and node.name == "calculate_profitability_scenario"
    )
    builder_source = ast.get_source_segment(main_source, scenario_builder)

    assert "funding_available = funding_rate is not None" in builder_source
    assert '"funding_included": funding_available' in builder_source
    assert "Funding rate unavailable; funding cost is unknown and excluded from the estimate." in builder_source


def test_main_scan_summary_distinguishes_preentry_approval_from_final_delivery():
    main_source = Path(__file__).with_name("main.py").read_text(encoding="utf-8")

    assert "Pre-entry approved:" in main_source
    assert "PRE-ENTRY TELEGRAM CANDIDATES:" in main_source
    assert "TELEGRAM DELIVERY QUEUE:" in main_source
    assert "confirmed 1m pullback and the fresh unconditional final market gate" in main_source


def test_main_entry_approach_requires_matching_scenario_and_no_open_confirmed_position():
    main_source = Path(__file__).with_name("main.py").read_text(encoding="utf-8")
    tree = ast.parse(main_source)
    worker = next(
        node for node in tree.body
        if isinstance(node, ast.FunctionDef)
        and node.name == "_update_impulse_forecast_lifecycle"
    )
    worker_source = ast.get_source_segment(main_source, worker)

    assert 'scenario_snapshot.get("symbol") or ""' in worker_source
    assert 'scenario_snapshot.get("direction") or ""' in worker_source
    assert 'position.get("confirmed_by_user") is True' in worker_source
    assert "and not open_confirmed_position" in worker_source
