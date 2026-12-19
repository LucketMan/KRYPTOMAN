"""Startup readiness regressions: never run the scanner without Telegram I/O."""
import pytest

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
