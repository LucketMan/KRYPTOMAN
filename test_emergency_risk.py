import unittest
from unittest.mock import patch

import main
from emergency_risk import evaluate_emergency_sample


class EmergencyRiskTests(unittest.TestCase):
    def setUp(self):
        self.position = {
            "position_id": "POS-TEST-1", "symbol": "BTCUSDT", "side": "LONG",
            "entry_price": 100.0, "stop_loss": 95.0,
            "confirmed_by_user": True, "status": "OPEN", "monitoring_enabled": True,
        }

    def test_unconfirmed_or_inactive_position_is_never_evaluated(self):
        p = {**self.position, "confirmed_by_user": False}
        self.assertEqual(evaluate_emergency_sample(p, {"price": 90})["status"], "IGNORED_UNCONFIRMED")
        p = {**self.position, "monitoring_enabled": False}
        self.assertEqual(evaluate_emergency_sample(p, {"price": 90})["status"], "IGNORED_INACTIVE")

    def test_single_stop_wick_does_not_trigger_but_second_sample_does(self):
        first = evaluate_emergency_sample(self.position, {"price": 94.9}, now_monotonic=10)
        self.assertFalse(first["triggered"])
        second = evaluate_emergency_sample(self.position, {"price": 94.8}, first["next_state"], now_monotonic=15)
        self.assertTrue(second["triggered"])
        self.assertIn("STOP_LEVEL_BREACHED_TWICE", second["reasons"])

    def test_repeated_adverse_impulse_requires_two_fresh_consecutive_samples(self):
        first = evaluate_emergency_sample(self.position, {"price": 99.5}, now_monotonic=10)
        second = evaluate_emergency_sample(self.position, {"price": 99.0}, first["next_state"], now_monotonic=15)
        self.assertFalse(second["triggered"])
        third = evaluate_emergency_sample(self.position, {"price": 98.5}, second["next_state"], now_monotonic=20)
        self.assertTrue(third["triggered"])
        self.assertIn("REPEATED_ADVERSE_IMPULSE", third["reasons"])


    def test_verified_severe_adverse_impulse_triggers_without_second_poll(self):
        first = evaluate_emergency_sample(self.position, {"price": 100.0}, now_monotonic=10)
        severe = evaluate_emergency_sample(
            self.position, {"price": 98.8}, first["next_state"], now_monotonic=15
        )
        self.assertTrue(severe["triggered"])
        self.assertIn("SEVERE_ADVERSE_IMPULSE", severe["reasons"])

    def test_stale_gap_does_not_count_as_impulse(self):
        first = evaluate_emergency_sample(self.position, {"price": 99.5}, now_monotonic=10)
        second = evaluate_emergency_sample(self.position, {"price": 98.0}, first["next_state"], now_monotonic=40)
        self.assertFalse(second["triggered"])


    def test_persistent_spread_blowout_triggers_market_quality_warning(self):
        first = evaluate_emergency_sample(self.position, {"price": 100.0, "spread_pct": 0.80}, now_monotonic=10)
        self.assertFalse(first["triggered"])
        second = evaluate_emergency_sample(self.position, {"price": 100.0, "spread_pct": 0.90}, first["next_state"], now_monotonic=15)
        self.assertTrue(second["triggered"])
        self.assertIn("PERSISTENT_SPREAD_BLOWOUT", second["reasons"])



    def test_opposite_closed_5m_choch_plus_live_adverse_impulse_triggers(self):
        position = {**self.position, "market_structure_5m_event": "CHOCH_BEARISH"}
        first = evaluate_emergency_sample(position, {"price": 100.0}, now_monotonic=10)
        second = evaluate_emergency_sample(position, {"price": 99.5}, first["next_state"], now_monotonic=15)
        self.assertTrue(second["triggered"])
        self.assertIn("OPPOSITE_5M_CHOCH_WITH_ADVERSE_IMPULSE", second["reasons"])

    def test_volume_spike_plus_live_adverse_impulse_triggers(self):
        position = {**self.position, "volume_ratio_5m": 3.5}
        first = evaluate_emergency_sample(position, {"price": 100.0}, now_monotonic=10)
        second = evaluate_emergency_sample(position, {"price": 99.5}, first["next_state"], now_monotonic=15)
        self.assertTrue(second["triggered"])
        self.assertIn("VOLUME_SPIKE_WITH_ADVERSE_IMPULSE", second["reasons"])

    def test_persistent_top_of_book_liquidity_collapse_triggers_warning(self):
        first = evaluate_emergency_sample(
            self.position, {"price": 100.0, "top_depth_usdt": 100000.0}, now_monotonic=10
        )
        drop_one = evaluate_emergency_sample(
            self.position, {"price": 100.0, "top_depth_usdt": 8000.0}, first["next_state"], now_monotonic=15
        )
        self.assertFalse(drop_one["triggered"])
        drop_two = evaluate_emergency_sample(
            self.position, {"price": 100.0, "top_depth_usdt": 7000.0}, drop_one["next_state"], now_monotonic=20
        )
        self.assertTrue(drop_two["triggered"])
        self.assertIn("PERSISTENT_TOP_OF_BOOK_LIQUIDITY_COLLAPSE", drop_two["reasons"])

    def test_stale_quote_is_ignored_even_if_price_crosses_stop(self):
        result = evaluate_emergency_sample(
            self.position, {"price": 90.0, "server_age_seconds": 30.0}, now_monotonic=10
        )
        self.assertEqual(result["status"], "STALE_SAMPLE")
        self.assertFalse(result["triggered"])

    def test_short_stop_logic_is_mirrored(self):
        short = {**self.position, "side": "SHORT", "entry_price": 100, "stop_loss": 105}
        first = evaluate_emergency_sample(short, {"price": 105.1}, now_monotonic=1)
        second = evaluate_emergency_sample(short, {"price": 105.2}, first["next_state"], now_monotonic=2)
        self.assertIn("STOP_LEVEL_BREACHED_TWICE", second["reasons"])

    def test_independent_monitor_queues_only_one_alert_per_emergency_episode(self):
        state = {}
        position = {**self.position, "position_id": "POS-EMERGENCY-1"}
        with patch.object(main, "get_confirmed_positions", return_value=[position]), \
             patch.object(main, "get_fresh_position_mark", side_effect=[{"price": 94.9}, {"price": 94.8}, {"price": 94.7}]), \
             patch.object(main, "_EMERGENCY_RISK_STATE", state), \
             patch.object(main, "_EMERGENCY_RISK_STOP") as stop, \
             patch.object(main, "_TELEGRAM_SHUTDOWN_REQUESTED") as shutdown, \
             patch.object(main, "_queue_telegram_operational_event") as queue:
            stop.is_set.return_value = False
            shutdown.is_set.return_value = False
            main._emergency_risk_monitor_once()
            main._emergency_risk_monitor_once()
            main._emergency_risk_monitor_once()
            self.assertEqual(queue.call_count, 1)
            args = queue.call_args.args
            self.assertEqual(args[0:2], ("POSITION", "EMERGENCY_RISK_WARNING"))
            self.assertTrue(args[2]["user_confirmed_open"])


    def test_confirmed_reversal_message_explicitly_recommends_manual_close(self):
        import telegram
        message = telegram._format_operational_event("POSITION MONITOR", "REVERSAL_WARNING", {
            "position_id": "POS-TEST-1", "symbol": "BTCUSDT", "direction": "LONG",
            "entry_price": 100.0, "current_price": 98.0, "stop_loss": 95.0,
            "details": "Подтверждён противоположный сценарий для LONG. Рекомендуется закрыть текущую позицию вручную и отдельно дождаться проверки обратного входа. Бот не закрывает и не переворачивает сделку автоматически.",
        })
        self.assertIn("Подтверждён противоположный сценарий", message)
        self.assertIn("закрыть текущую позицию вручную", message)
        self.assertIn("не закрывает", message)

    def test_post_entry_confirmation_requires_fully_post_fill_5m_and_15m_candles(self):
        opened_at = 1_700_000_100
        collected = {
            "1": {"last_closed_candle_timestamp": 1_700_000_080},
            "5": {"last_closed_candle_timestamp": 1_700_000_100},
            "15": {"last_closed_candle_timestamp": 1_700_000_100},
        }
        self.assertEqual(
            main._post_entry_primary_confirmation_frames(collected, opened_at),
            ["5", "15"],
        )

    def test_candles_started_before_fill_are_not_post_entry_evidence(self):
        opened_at = 1_700_000_100
        collected = {
            "5": {"last_closed_candle_timestamp": 1_700_000_000},
            "15": {"last_closed_candle_timestamp": 1_699_999_800},
        }
        self.assertEqual(
            main._post_entry_primary_confirmation_frames(collected, opened_at),
            [],
        )

    def test_old_15m_candle_and_opposite_1m_cannot_confirm_post_entry_reversal(self):
        opened_at = 1_700_000_100
        collected = {
            "1": {"last_closed_candle_timestamp": 1_700_000_080},
            "5": {"last_closed_candle_timestamp": 1_700_000_100},
            "15": {"last_closed_candle_timestamp": 1_699_999_000},
        }
        self.assertEqual(
            main._post_entry_primary_confirmation_frames(collected, opened_at),
            ["5"],
        )

    def test_reversal_scan_is_queued_only_for_confirmed_open_position(self):
        state = {
            "positions": {"POS-TEST-1": dict(self.position)},
            "pending_reversal_scans": {},
        }
        with patch.object(main, "_load_runtime_state", return_value=state), \
             patch.object(main, "_save_runtime_state") as save:
            result = main._queue_reversal_scan_for_position(self.position)
        self.assertTrue(result["queued"])
        self.assertEqual(result["expected_direction"], "SHORT")
        self.assertEqual(state["pending_reversal_scans"]["POS-TEST-1"]["expected_direction"], "SHORT")
        save.assert_called_once()

    def test_pending_post_entry_state_does_not_emit_reversal_warning(self):
        _, events = main._advance_position_reversal_state({}, {
            "candle_snapshot_key": "1:1700000080|5:1700000000|15:1699999000",
            "early_reversal_warning": False,
            "early_reversal_developing": False,
            "state": "POST_ENTRY_CONFIRMATION_PENDING",
            "early_reversal_evidence": ["waiting for post-entry candles"],
        })
        self.assertEqual(events, [])

    def test_emergency_monitor_does_not_send_for_unconfirmed_position(self):
        position = {**self.position, "confirmed_by_user": False}
        with patch.object(main, "get_confirmed_positions", return_value=[position]), \
             patch.object(main, "get_fresh_position_mark", return_value={"price": 90}), \
             patch.object(main, "_queue_telegram_operational_event") as queue:
            main._emergency_risk_monitor_once()
            queue.assert_not_called()


if __name__ == "__main__":
    unittest.main()
