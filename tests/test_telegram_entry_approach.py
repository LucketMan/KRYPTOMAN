"""Regression tests: Entry Zone proximity notices stay internal and never reach Telegram."""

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


def test_entry_approach_is_suppressed_even_for_approved_scenario():
    with patch.object(telegram, "send_message_async") as send:
        result = telegram.send_scanner_event(
            "ENTRY_APPROACH", _payload(), dedupe_key="entry-approach", asynchronous=True
        )
    send.assert_not_called()
    assert result["sent"] is False
    assert result["status"] == "SUPPRESSED_INTERNAL_SCANNER_LIFECYCLE"


def test_entry_approach_is_suppressed_for_malformed_payload_too():
    with patch.object(telegram, "send_message_async") as send:
        result = telegram.send_scanner_event(
            "ENTRY_APPROACH", _payload(final_approved=False, entry_zone_low=101.0),
            dedupe_key="invalid-approach", asynchronous=True
        )
    send.assert_not_called()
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
