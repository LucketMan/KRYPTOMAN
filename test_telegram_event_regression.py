import unittest
from unittest.mock import patch
import telegram

class TelegramEventRegressionTests(unittest.TestCase):
    def test_emergency_risk_warning_is_supported_and_delivered(self):
        payload = {"position_id": "POS-EMERGENCY-DELIVERY", "symbol": "BTCUSDT",
                   "direction": "LONG", "user_confirmed_open": True,
                   "event_id": "emergency-delivery-test", "current_price": 98.0,
                   "entry_price": 100.0, "stop_loss": 98.5,
                   "details": "Persistent adverse impulse; user action required."}
        with patch.object(telegram, "send_message", return_value={"sent": True}) as sender:
            result = telegram.send_position_event(
                "EMERGENCY_RISK_WARNING", payload,
                dedupe_key="emergency-delivery-test", asynchronous=False)
        self.assertTrue(result.get("sent"))
        self.assertIn("ЭКСТРЕННОЕ ПРЕДУПРЕЖДЕНИЕ РИСКА", sender.call_args.args[0])

    def test_market_early_warning_is_delivered_to_telegram(self):
        payload = {"component": "MARKET SCANNER", "symbol": "EDENUSDT", "direction": "SHORT",
                   "stage": "EARLY WARNING", "current_price": 0.119,
                   "details": "CHOCH_BEARISH; DIRECTIONAL_VOLUME_SPIKE_1.8X",
                   "event_id": "market-early-test", "occurred_at": "2026-12-13T16:00:00+00:00"}
        with patch.object(telegram, "send_message_async") as sender:
            result = telegram.send_system_event("MARKET_EARLY_WARNING", payload,
                                                dedupe_key="market-early-test", asynchronous=True)
        self.assertIs(result, sender.return_value)
        sender.assert_called_once()
        self.assertIn("РАННЕЕ ДВИЖЕНИЕ РЫНКА", sender.call_args.args[0])
        self.assertEqual(sender.call_args.kwargs.get("priority"), 78)

    def test_sl_hit_does_not_claim_exchange_execution(self):
        payload = {"position_id": "POS-SL-SEMANTICS", "symbol": "BTCUSDT",
                   "direction": "SHORT", "user_confirmed_open": True,
                   "event_id": "sl-semantics-test", "current_price": 101.0,
                   "stop_loss": 100.5}
        message = telegram._format_operational_event("POSITION MONITOR", "SL_HIT", payload)
        self.assertIn("НЕ подтверждает исполнение биржевого стоп-ордера", message)


    def test_tp_hit_message_displays_verified_previous_price_and_target(self):
        payload = {
            "position_id": "POS-TP-CROSSING-AUDIT", "symbol": "BTCUSDT",
            "direction": "SHORT", "user_confirmed_open": True,
            "event_id": "tp-crossing-audit", "current_price": 99.6,
            "entry_price": 100.0, "take_profit_1": 99.7,
            "tp_target_price": 99.7, "tp_previous_last_price": 99.8,
            "tp_crossing_verified": True, "price_basis": "LAST_PRICE",
        }
        message = telegram._format_operational_event("POSITION MONITOR", "TP1_HIT", payload)
        self.assertIn("Пересечение подтверждено", message)
        self.assertIn("99.8", message)
        self.assertIn("99.6", message)
        self.assertIn("99.7", message)

if __name__ == "__main__":
    unittest.main()