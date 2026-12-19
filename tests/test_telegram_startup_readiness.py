"""Startup readiness regressions: never run the scanner without Telegram I/O."""
import pytest

import main
from main import _validate_telegram_startup_readiness


def test_startup_requires_both_telegram_delivery_and_command_listener():
    _validate_telegram_startup_readiness(
        {"started": True, "reason": "ok"},
        {"started": True, "reason": "ok"},
    )


@pytest.mark.parametrize(
    "delivery,commands,missing",
    [
        ({"started": False, "reason": "sqlite unavailable"}, {"started": True}, "delivery worker"),
        ({"started": True}, {"started": False, "reason": "getUpdates conflict"}, "command listener"),
        (None, {"started": True}, "delivery worker"),
        ({"started": True}, None, "command listener"),
    ],
)
def test_startup_fails_closed_when_either_telegram_service_is_unavailable(delivery, commands, missing):
    with pytest.raises(RuntimeError, match="market scanner was NOT started") as error:
        _validate_telegram_startup_readiness(delivery, commands)
    assert missing in str(error.value)


def test_startup_receipt_is_not_submitted_when_readiness_fails(monkeypatch):
    calls = []
    monkeypatch.setattr(main.telegram_component, "send_system_event", lambda *a, **k: calls.append((a, k)))
    with pytest.raises(RuntimeError, match="market scanner was NOT started"):
        main._submit_telegram_startup_receipt(
            {"started": True}, {"started": False, "reason": "listener unavailable"}
        )
    assert calls == []


def test_startup_receipt_is_submitted_only_after_both_services_are_ready(monkeypatch):
    calls = []
    monkeypatch.setattr(main.telegram_component, "send_system_event", lambda *a, **k: calls.append((a, k)) or {"queued": True})
    monkeypatch.setattr(main, "_track_telegram_delivery", lambda *a, **k: None)
    monkeypatch.setattr(main, "utc_now", lambda: "2026-12-19T00:00:00+00:00")
    main._submit_telegram_startup_receipt(
        {"started": True}, {"started": True}
    )
    assert len(calls) == 1
    assert calls[0][0][0] == "RECOVERY_NOTICE"
    assert calls[0][1]["asynchronous"] is True
