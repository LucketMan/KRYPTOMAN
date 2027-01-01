"""Regression tests for separate informational Entry Zone proximity notices."""

from unittest.mock import patch

import telegram


def _payload(**overrides):
    data = {
        "scenario_id": "scenario-123", "symbol": "BTCUSDT",
        "direction": "LONG BIAS", "scenario_approved": True,
        "signal_approved": True, "final_approved": True,
        "approach_status": "APPROACHING", "current_price": 100.0,
        "entry_zone_low": 98.0, "entry_zone_high": 99.0,
        "occurred_at": "2027-01-01T12:00:00+00:00",
    }
    data.update(overrides)
    return data


def test_entry_approach_is_sent_as_separate_informational_notice():
    with patch.object(telegram, "send_message_async") as send:
        telegram.send_scanner_event("ENTRY_APPROACH", _payload(),
                                    dedupe_key="entry-approach", asynchronous=True)
    send.assert_called_once()
    message = send.call_args.args[0]
    assert "Цена подошла к зоне входа." in message
    assert "BTCUSDT" in message and "LONG" in message
    assert "ЭТО НЕ ПОДТВЕРЖДЁННЫЙ ВХОД" in message
    assert send.call_args.kwargs["dedupe_key"] == "entry-approach"
    assert send.call_args.kwargs["priority"] == telegram._SCANNER_EVENT_PRIORITY["ENTRY_APPROACH"]


def test_entry_approach_rejects_unapproved_or_malformed_scenario():
    invalid_payloads = (_payload(final_approved=False), _payload(scenario_approved=False),
                        _payload(direction="NEUTRAL"), _payload(symbol="BTC"),
                        _payload(entry_zone_low=101.0, entry_zone_high=99.0))
    for payload in invalid_payloads:
        with patch.object(telegram, "send_message_async") as send:
            result = telegram.send_scanner_event("ENTRY_APPROACH", payload,
                                                 dedupe_key="invalid-approach", asynchronous=True)
        send.assert_not_called()
        assert result["status"] == "INVALID_ENTRY_APPROACH_EVENT"


def test_prepared_entry_zone_is_never_sent_to_telegram():
    with patch.object(telegram, "send_message_async") as send:
        result = telegram.send_scanner_event("PREPARED_ENTRY_ZONE", _payload(),
                                             dedupe_key="prepared-zone", asynchronous=True)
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
        result = telegram.send_scanner_event("SIGNAL_NEW", {"report": report},
                                             dedupe_key="final-signal", asynchronous=True)
    send.assert_called_once()
    assert send.call_args.args[0] is report
    assert result == {"queued": True}
