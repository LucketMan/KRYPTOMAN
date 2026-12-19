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

    def test_qualified_market_early_warning_is_suppressed_at_telegram_gateway(self):
        payload = {"component": "MARKET SCANNER", "symbol": "EDENUSDT", "direction": "SHORT",
                   "stage": "DEVELOPING REVERSAL", "current_price": 0.119,
                   "details": "CHOCH_BEARISH; DIRECTIONAL_VOLUME_SPIKE_1.8X",
                   "families": "trend, momentum, market_structure",
                   "event_id": "market-early-test", "occurred_at": "2026-12-13T16:00:00+00:00"}
        with patch.object(telegram, "send_message_async") as sender:
            result = telegram.send_system_event("MARKET_EARLY_WARNING", payload,
                                                dedupe_key="market-early-test", asynchronous=True)
        sender.assert_not_called()
        self.assertFalse(result["sent"])
        self.assertEqual(result["status"], "SUPPRESSED_NON_ACTIONABLE_EARLY_OBSERVATION")

    def test_sl_hit_does_not_claim_exchange_execution(self):
        payload = {"position_id": "POS-SL-SEMANTICS", "symbol": "BTCUSDT",
                   "direction": "SHORT", "user_confirmed_open": True,
                   "event_id": "sl-semantics-test", "current_price": 101.0,
                   "stop_loss": 100.5}
        message = telegram._format_operational_event("POSITION MONITOR", "SL_HIT", payload)
        self.assertIn("НЕ подтверждает исполнение биржевого стоп-ордера", message)

if __name__ == "__main__":
    unittest.main()

class ConfirmedPositionReversalGatewayTests(unittest.TestCase):
    def test_early_developing_and_unclear_reversal_events_are_suppressed(self):
        base = {
            "position_id": "POS-reversal-test", "symbol": "BTCUSDT",
            "direction": "SHORT", "user_confirmed_open": True,
        }
        for kind in ("EARLY_REVERSAL_WARNING", "EXIT_WARNING"):
            result = telegram.send_position_event(kind, base, asynchronous=True)
            self.assertFalse(result.get("sent", False))
            self.assertEqual(result.get("status"), "SUPPRESSED_UNCONFIRMED_POSITION_REVERSAL")
        developing = dict(base, reversal_stage="DEVELOPING",
                          technical_assessment={"state": "MARKET_UNCLEAR",
                                                "post_entry_confirmation_ready": True})
        result = telegram.send_position_event("REVERSAL_WARNING", developing, asynchronous=True)
        self.assertFalse(result.get("sent", False))
        self.assertEqual(result.get("status"), "SUPPRESSED_UNCONFIRMED_POSITION_REVERSAL")

    def test_confirmed_post_entry_mtf_reversal_is_allowed_to_gateway(self):
        base = {
            "position_id": "POS-reversal-test", "symbol": "BTCUSDT",
            "direction": "SHORT", "user_confirmed_open": True,
            "reversal_stage": "CONFIRMED",
            "technical_assessment": {"state": "OPPOSITE_CONFIRMED",
                                     "post_entry_confirmation_ready": True},
            "occurred_at": "2026-12-16T16:20:00+00:00",
        }
        with patch.object(telegram, "send_message_async") as send:
            result = telegram.send_position_event("REVERSAL_WARNING", base, asynchronous=True)
        send.assert_called_once()


class EntryQualityWarningGatewayTests(unittest.TestCase):
    def test_entry_quality_warning_remains_deliverable(self):
        payload = {
            "position_id": "POS-entry-quality-test", "symbol": "BTCUSDT",
            "direction": "LONG", "user_confirmed_open": True,
            "occurred_at": "2026-12-16T16:30:00+00:00",
            "details": "Actual fill differs from planned scenario geometry.",
        }
        with patch.object(telegram, "send_message_async") as send:
            result = telegram.send_position_event("ENTRY_QUALITY_WARNING", payload, asynchronous=True)
        send.assert_called_once()

class InternalScannerLifecycleSuppressionTests(unittest.TestCase):
    def test_unvalidated_and_noisy_scanner_lifecycle_events_are_suppressed(self):
        payload = {"scenario_id": "scenario-entry-zone-test", "symbol": "BTCUSDT",
                   "direction": "LONG", "event_id": "entry-zone-test",
                   "occurred_at": "2026-12-18T20:00:00+00:00"}
        for kind in ("ENTRY_CONDITION_CONFIRMED",
                     "ENTRY_CONFIRMED", "ENTRY_MISSED", "SCENARIO_UPDATED",
                     "SCENARIO_CANCELLED", "SCENARIO_EXPIRED", "REVERSAL_WARNING",
                     "IMPORTANT_NEWS", "TECHNICAL_WARNING"):
            with patch.object(telegram, "send_message_async") as sender:
                result = telegram.send_scanner_event(kind, payload, asynchronous=True)
            sender.assert_not_called()
            self.assertFalse(result.get("sent", False), kind)
            self.assertEqual(result.get("status"), "SUPPRESSED_INTERNAL_SCANNER_LIFECYCLE")

    def test_approved_entry_approach_reminder_is_delivered_once_by_main_dedupe(self):
        payload = {
            "scenario_id": "scenario-approach-approved", "symbol": "BTCUSDT",
            "direction": "LONG", "event_id": "entry-approach-approved",
            "occurred_at": "2026-12-19T12:00:00+00:00",
            "scenario_approved": True, "final_approved": True,
            "approach_status": "APPROACHING", "current_price": 99.5,
            "entry_zone_low": 99.0, "entry_zone_high": 99.2,
        }
        with patch.object(telegram, "send_message_async", return_value={"sent": True}) as sender:
            result = telegram.send_scanner_event(
                "ENTRY_APPROACH", payload, dedupe_key="entry-approach-approved", asynchronous=True
            )
        sender.assert_called_once()
        self.assertTrue(result.get("sent", False))
        self.assertIn("Цена подошла к зоне входа.", sender.call_args.args[0])
        self.assertIn("ЭТО НЕ ПОДТВЕРЖДЁННЫЙ ВХОД", sender.call_args.args[0])

    def test_unapproved_entry_approach_reminder_is_suppressed(self):
        payload = {"scenario_approved": True, "approach_status": "APPROACHING",
                   "symbol": "BTCUSDT", "direction": "LONG"}
        with patch.object(telegram, "send_message_async") as sender:
            result = telegram.send_scanner_event("ENTRY_APPROACH", payload, asynchronous=True)
        sender.assert_not_called()
        self.assertFalse(result.get("sent", False))
        self.assertEqual(result.get("status"), "SUPPRESSED_UNAPPROVED_ENTRY_APPROACH")

    def test_prepared_entry_zone_without_validation_flags_is_suppressed(self):
        payload = {
            "scenario_id": "scenario-entry-zone-test", "symbol": "BTCUSDT",
            "direction": "LONG", "event_id": "entry-zone-prepared-test",
            "occurred_at": "2026-12-18T20:00:00+00:00",
            "forecast_id": "BTCUSDT|LONG|SHORT|98000|98100",
            "impulse_direction": "SHORT", "impulse_target_low": 98000.0,
            "impulse_target_high": 98100.0, "entry_zone_low": 98000.0,
            "entry_zone_high": 98100.0, "invalidation_price": 97900.0,
        }
        with patch.object(telegram, "send_message_async") as sender:
            result = telegram.send_scanner_event("PREPARED_ENTRY_ZONE", payload, asynchronous=True)
        sender.assert_not_called()
        self.assertFalse(result.get("sent", False))
        self.assertEqual(result.get("status"), "SUPPRESSED_INTERNAL_SCANNER_LIFECYCLE")


class PreparedImpulseZoneTelegramGateTests(unittest.TestCase):
    def _payload(self):
        return {
            "scenario_id": "scenario-prepared-zone",
            "symbol": "BTCUSDT",
            "direction": "LONG",
            "forecast_id": "BTCUSDT|LONG|SHORT|99.0|100.9",
            "forecast_validated": True,
            "signal_approved": True,
            "impulse_direction": "SHORT",
            "impulse_target_low": 98.8,
            "impulse_target_high": 99.0,
            "entry_zone_low": 98.8,
            "entry_zone_high": 99.0,
            "invalidation_price": 100.9,
            "fibonacci_selected_ratio": 0.618,
            "fibonacci_selected_price": 98.9,
        }

    def test_validated_prepared_zone_is_suppressed_internal(self):
        payload = self._payload()
        with patch.object(telegram, "send_message_async", return_value={"sent": True}) as sender:
            result = telegram.send_scanner_event(
                "PREPARED_ENTRY_ZONE", payload, dedupe_key="prepared-zone-once", asynchronous=True
            )
        sender.assert_not_called()
        self.assertFalse(result.get("sent", False))
        self.assertEqual(result.get("status"), "SUPPRESSED_INTERNAL_SCANNER_LIFECYCLE")

    def test_unvalidated_prepared_zone_is_suppressed_at_telegram_boundary(self):
        payload = self._payload()
        payload.pop("forecast_validated")
        payload.pop("signal_approved")
        with patch.object(telegram, "send_message_async") as sender:
            result = telegram.send_scanner_event("PREPARED_ENTRY_ZONE", payload, asynchronous=True)
        sender.assert_not_called()
        self.assertFalse(result.get("sent", False))
        self.assertEqual(result.get("status"), "SUPPRESSED_INTERNAL_SCANNER_LIFECYCLE")
