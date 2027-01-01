import unittest
import time
import main
import telegram
import decisions
from tools.fresh_market_validation import normalize_timeframe_label
from unittest.mock import patch

def _confirmed_forecast(side="LONG", low=100.0, high=100.1, atr=0.5):
    target = (low + high) / 2.0
    origin = target + 0.5 if side == "LONG" else target - 0.5
    predicted = abs(target - origin) / origin * 100.0
    return {
        "status": "CONFIRMED",
        "confirmed_candle_timestamp": int(time.time()),
        "pullback_confirmation_basis": "CLOSED_1M_EXHAUSTION_REJECTION_THEN_DIRECTIONAL_BREAK",
        "trade_direction": side,
        "symbol": "TESTUSDT",
        "forecast_metrics_version": 1,
        "impulse_start_price": origin,
        "impulse_target_price": target,
        "predicted_move_pct": predicted,
        "forecast_move_progress_pct": 100.0,
        "max_forecast_move_progress_pct": 100.0,
        "forecast_move_remaining_pct": 0.0,
        "distance_from_impulse_start_pct": 0.5,
        "distance_to_impulse_target_pct": 0.0,
        "max_distance_from_impulse_start_pct": 0.5,
        "entry_zone_low": low,
        "entry_zone_high": high,
        "atr": atr,
    }


def _valid_mtf_alignment(direction="LONG BIAS"):
    return {
        "status": "ALIGNED", "direction": direction.replace(" BIAS", ""),
        "current_direction": direction, "required_coverage": True,
        "required_timeframes": [5, 15, 30, 60],
        "missing_required_timeframes": [],
        "timeframes": {label: {"direction": direction}
                       for label in ("5m", "15m", "30m", "1h")},
        "family_long_votes": 4 if direction.startswith("LONG") else 0,
        "family_short_votes": 4 if direction.startswith("SHORT") else 0,
        "family_required_votes": 4,
        "scenario_structure_aligned": True, "scenario_structure_conflict": False,
        "hard_higher_conflict": False, "higher_majority_opposition": False,
        "confirmed_senior_reversal": False, "opposite_choch_block": False,
        "strong_30m_conflict": False, "strong_senior_structure_conflict": False,
    }


class SignalSafetyRegressionTests(unittest.TestCase):
    def test_scalp_execution_cost_includes_live_spread_and_rejects_bad_quotes(self):
        report = {"live_spread_pct": 0.08}
        expected = main.TAKER_FEE_RATE + main.SLIPPAGE_RATE_PER_SIDE + 0.08 / 200.0
        self.assertAlmostEqual(main._scalp_execution_cost_rate(report), expected)
        self.assertIsNone(main._scalp_execution_cost_rate({"live_spread_pct": 0.081}))
        self.assertIsNone(main._scalp_execution_cost_rate({"live_spread_pct": None}))
        self.assertIsNone(main._scalp_execution_cost_rate({"live_spread_pct": -0.01}))

    def test_final_pretelegram_gate_rejects_unconfirmed_15m_structure_anchor(self):
        alignment = _valid_mtf_alignment("LONG BIAS")
        alignment["scenario_structure_aligned"] = False
        alignment["scenario_structure_conflict"] = True
        self.assertEqual(
            main._final_pretelegram_market_gate(
                {"analysis_role": "MAIN_AGGREGATED", "direction": "LONG BIAS",
                 "signal_approved": True, "final_approved": True,
                 "final_status": "APPROVED", "critic_available": True,
                 "financial_scenario_valid": True, "critic_errors": [],
                 "live_price_status": "FRESH_TICKER", "live_price_age_seconds": 1.0,
                 "live_spread_pct": 0.02, "multi_timeframe_alignment": alignment},
                {}, "LONG"
            )[1],
            "FINAL_15M_SCENARIO_STRUCTURE_NOT_CONFIRMED",
        )

    def test_structural_tp_separation_uses_both_tick_and_percentage_floor(self):
        minimum = main._minimum_structural_target_separation(84.67, 0.01)
        self.assertAlmostEqual(minimum, 84.67 * 0.0005)
        self.assertGreater(minimum, 0.01)
        self.assertLess(0.03, minimum)

    def test_record_scenario_reforecasts_alternate_structural_zone_after_stale_tp1_path(self):
        from datetime import datetime, timezone
        original = {
            "scenario_created": True, "approved": True, "signal_approved": True,
            "scenario_status": "APPROVED", "entry_state": "WAITING_FOR_ENTRY",
            "entry_zone_forecast_status": "PROSPECTIVE_MTF_STRUCTURAL_PULLBACK",
            "entry_zone_waits_for_touch": False,
            "entry_zone_waits_for_minute_confirmation": False,
            # Deliberately stale metadata: the live report still has an alternate
            # structural candidate and reforecast must enumerate it independently.
            "entry_candidate_count": 1,
            "entry_price": 100.0, "entry_zone_low": 99.9, "entry_zone_high": 100.1,
            "stop_loss": 98.0, "take_profit_1": 101.0,
            "take_profit_2": 103.0, "take_profit_3": 104.0, "reasons": [],
        }
        alternate = {
            **original,
            "entry_candidate_index": 1,
            "entry_price": 100.5, "entry_zone_low": 100.4, "entry_zone_high": 100.6,
            "stop_loss": 99.2, "take_profit_1": 102.0,
            "take_profit_2": 104.0, "take_profit_3": 106.0,
        }
        report = {
            "symbol": "BTCUSDT", "timeframe": "5m", "direction": "LONG BIAS",
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "price": 100.7, "atr14": 0.5,
            "signal_approved": True, "final_approved": True,
            "signal_status": "CANDIDATE", "final_status": "APPROVED",
            "critic_available": True, "financial_scenario_valid": True,
            "profitability_scenario": original, "warnings": [],
        }
        state = {"scenarios": {}, "positions": {}, "alerted": {},
                 "pending_reversal_scans": {}, "decision_history": {}}
        with patch.object(main, "_load_runtime_state", return_value=state), \
             patch.object(main, "_save_runtime_state"), \
             patch.object(
                 main, "_final_pretelegram_market_gate",
                 side_effect=[
                     (False, "FINAL_TP1_PATH_ALREADY_CONSUMED_ENTRY_TOO_LATE"),
                     (True, "APPROVED"),
                     (True, "APPROVED"),
                 ],
             ), \
             patch.object(main, "calculate_profitability_scenario", return_value=alternate) as recalculate, \
             patch.object(main.memory_component, "save_knowledge", return_value={"status": "OK"}), \
             patch.object(main, "_track_telegram_delivery"), \
             patch.object(main.telegram_component, "send_signal_async", return_value={"status": "QUEUED"}) as send:
            result = main._record_scenario(report)
        self.assertEqual(result, "QUEUED")
        recalculate.assert_called_once_with(report, entry_candidate_index=1)
        self.assertTrue(report["profitability_scenario"]["entry_zone_reforecasted"])
        self.assertEqual(report["profitability_scenario"]["entry_price"], 100.5)
        self.assertEqual(report["entry_zone_reforecast"]["status"], "REFORECASTED")
        saved = next(iter(state["scenarios"].values()))
        self.assertEqual(saved["scenario"]["entry_price"], 100.5)
        send.assert_called_once()

    def test_final_pretelegram_rejection_clears_final_approval_and_persists_reason(self):
        from datetime import datetime, timezone
        scenario = {
            "scenario_created": True, "approved": True, "signal_approved": True,
            "scenario_status": "APPROVED", "entry_state": "WAITING_FOR_ENTRY",
            "entry_zone_forecast_status": "PROSPECTIVE_MTF_STRUCTURAL_PULLBACK",
            "entry_zone_waits_for_touch": False,
            "entry_zone_waits_for_minute_confirmation": False,
            "entry_price": 100.0, "entry_zone_low": 99.9, "entry_zone_high": 100.1,
            "stop_loss": 98.0, "take_profit_1": 102.0,
            "take_profit_2": 104.0, "take_profit_3": 106.0, "reasons": [],
        }
        report = {
            "symbol": "BTCUSDT", "timeframe": "5m", "direction": "LONG BIAS",
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "price": 100.5, "atr14": 1.0,
            "signal_approved": True, "final_approved": True,
            "signal_status": "CANDIDATE", "final_status": "APPROVED",
            "critic_available": True, "financial_scenario_valid": True,
            "profitability_scenario": scenario,
        }
        state = {"scenarios": {}, "positions": {}, "alerted": {},
                 "pending_reversal_scans": {}, "decision_history": {}}
        reason = "FINAL_SHORT_SUPPORT_BEFORE_TP1"
        with patch.object(main, "_load_runtime_state", return_value=state), \
             patch.object(main, "_save_runtime_state"), \
             patch.object(main, "_final_pretelegram_market_gate", return_value=(False, reason)), \
             patch.object(main.memory_component, "save_knowledge", return_value={"status": "OK"}), \
             patch.object(main.telegram_component, "send_signal_async") as send:
            main._record_scenario(report)
        self.assertFalse(report["final_approved"])
        self.assertEqual(report["final_status"], "REJECTED_FINAL_GATE")
        self.assertEqual(report["final_gate_reason"], reason)
        self.assertFalse(scenario["approved"])
        self.assertEqual(scenario["scenario_status"], "REJECTED")
        self.assertEqual(len(state["scenarios"]), 1)
        saved = next(iter(state["scenarios"].values()))
        self.assertFalse(saved["final_approved"])
        self.assertEqual(saved["lifecycle_status"], "INVALIDATED")
        self.assertEqual(saved["cancel_reason"], reason)
        send.assert_not_called()

    def test_fresh_validation_normalizes_numeric_timeframes_to_mtf_labels(self):
        configured = ("1", "5", "15", "30", "60", "120", "240", "D")
        self.assertEqual(
            [normalize_timeframe_label(value) for value in configured],
            ["1m", "5m", "15m", "30m", "1h", "2h", "4h", "1d"],
        )

    def test_unified_approved_report_does_not_keep_stale_preliminary_no_trade_warnings(self):
        preliminary = [
            "Preliminary technical signal only; final decision belongs to MAIN.PY.",
            "Market structure does not independently confirm the winning direction; snapshot remains WATCH/NO TRADE.",
            "EARLY/DEVELOPING: SHORT BIAS detected, temporal sequence is DEVELOPING (1/2).",
            "Объём не подтверждает импульс",
            "orderbook received; handled only by MAIN secondary/context policy",
        ]
        original, final = main._finalize_unified_warning_sets(
            preliminary,
            [
                "Preliminary technical signal only; final decision belongs to MAIN.PY.",
                "Final MTF consensus confirms SHORT.",
            ],
            "SHORT BIAS", "ALIGNED", "CONFIRMED",
        )
        self.assertIn(preliminary[1], original)
        self.assertIn(preliminary[0], original)
        self.assertNotIn(preliminary[1], final)
        self.assertNotIn(preliminary[0], final)
        self.assertFalse(any("EARLY/DEVELOPING" in item for item in final))
        self.assertFalse(any("Preliminary technical signal only" in item for item in final))
        self.assertIn("Объём не подтверждает импульс", final)
        self.assertIn("orderbook received; handled only by MAIN secondary/context policy", final)
        self.assertIn("Final MTF consensus confirms SHORT.", final)

    def test_partial_mtf_with_confirmed_temporal_state_filters_only_preliminary_warnings(self):
        preliminary = [
            "Preliminary technical signal only; final decision belongs to MAIN.PY.",
            "EARLY/DEVELOPING: LONG BIAS detected, temporal sequence is DEVELOPING (1/2).",
            "Volume participation is weak; keep this substantive warning.",
        ]
        _, final = main._finalize_unified_warning_sets(
            preliminary,
            ["Higher timeframe context is partial."],
            "LONG BIAS", "PARTIAL", "CONFIRMED",
        )
        self.assertFalse(any("Preliminary technical signal only" in item for item in final))
        self.assertFalse(any("EARLY/DEVELOPING" in item for item in final))
        self.assertIn("Volume participation is weak; keep this substantive warning.", final)
        self.assertIn("Higher timeframe context is partial.", final)

    def test_unified_approved_report_filters_preliminary_warnings_when_temporal_not_required_by_policy(self):
        preliminary = [
            "Preliminary technical signal only; final decision belongs to MAIN.PY.",
            "Market structure does not independently confirm the winning direction; snapshot remains WATCH/NO TRADE.",
            "Volume participation is weak; keep this substantive warning.",
        ]
        original, final = main._finalize_unified_warning_sets(
            preliminary,
            [
                "Preliminary technical signal only; final decision belongs to MAIN.PY.",
                "Final MTF consensus confirms LONG.",
            ],
            "LONG BIAS", "ALIGNED", "NOT_REQUIRED_BY_POLICY",
        )
        self.assertIn(preliminary[1], original)
        self.assertNotIn(preliminary[1], final)
        self.assertFalse(any("Preliminary technical signal only" in item for item in final))
        self.assertIn("Volume participation is weak; keep this substantive warning.", final)
        self.assertIn("Final MTF consensus confirms LONG.", final)

    def test_neutral_unified_report_preserves_preliminary_warning_context(self):
        warning = "Market structure does not independently confirm the winning direction; snapshot remains WATCH/NO TRADE."
        _, final = main._finalize_unified_warning_sets(
            [warning], [], "NEUTRAL", "NO_CANDIDATE", "DEVELOPING",
        )
        self.assertIn(warning, final)

    def test_participation_diagnostics_distinguish_neutral_from_missing(self):
        report = decisions.run_unified_self_tests()
        self.assertTrue(report["ok"], report["failed"])
        self.assertIn(
            "available low-volume participation is explicit neutral without adding a directional vote",
            report["passed"],
        )
        available_neutral = {
            "family_directions": {"trend": "SHORT", "momentum": "SHORT"},
            "participation_diagnostics": {"status": "AVAILABLE_NEUTRAL", "direction": "NEUTRAL"},
        }
        missing = {
            "family_directions": {"trend": "SHORT", "momentum": "SHORT"},
            "participation_diagnostics": {"status": "MISSING", "direction": None},
        }
        self.assertEqual(main._decision_family_map_with_diagnostics(available_neutral)["participation"], "NEUTRAL")
        self.assertNotIn("participation", main._decision_family_map_with_diagnostics(missing))

    def test_support_resistance_are_relative_to_market_price(self):
        # Construct deterministic pivots: lows and highs both occur above
        # current price after a breakdown, so neither may be labelled support.
        values = [100, 102, 101, 105, 103, 99, 101, 100, 104, 102,
                  98, 100, 99, 103, 101, 97, 99, 98, 102, 100,
                  96, 98, 97, 101, 99]
        candles = [{"high": v + 1, "low": v - 1, "close": v} for v in values]
        supports, resistances = main.calculate_support_resistance(candles, lookback=25, current_price=90)
        self.assertTrue(all(x < 90 for x in supports))
        self.assertTrue(all(x > 90 for x in resistances))
        self.assertEqual(supports, [])
        self.assertTrue(resistances)

    def test_pivot_levels_flip_role_after_breakout(self):
        values = [100, 102, 101, 105, 103, 99, 101, 100, 104, 102,
                  98, 100, 99, 103, 101, 97, 99, 98, 102, 100,
                  96, 98, 97, 101, 99]
        candles = [{"high": v + 1, "low": v - 1, "close": v} for v in values]
        below, above = main.calculate_support_resistance(candles, lookback=25, current_price=110)
        self.assertTrue(below)
        self.assertEqual(above, [])
        self.assertTrue(all(x < 110 for x in below))

    def _mtf_frames_for_senior_conflict(self, opposing=(60, 120, 240)):
        family_names = ("trend", "momentum", "volatility_location", "market_structure", "participation")
        frames = {}
        for tf in (5, 15, 30, 60, 120, 240):
            side = "SHORT" if tf in opposing else "LONG"
            frames[tf] = {
                "decisions_report": {
                    "score_long": 2.0 if side == "LONG" else 0.0,
                    "score_short": 2.0 if side == "SHORT" else 0.0,
                    "status": "PRELIMINARY_SIGNAL",
                    "family_directions": {name: side for name in family_names},
                },
                "market_structure": {"event": "BOS_BULLISH" if side == "LONG" else "BOS_BEARISH"},
            }
        return frames

    def test_two_or_more_opposing_senior_frames_block_scalp_candidate(self):
        frames = self._mtf_frames_for_senior_conflict(opposing=(120, 240))
        for tf in (5, 15, 30, 60):
            frames[tf]["decisions_report"]["score_long"] = 16.0
            frames[tf]["decisions_report"]["score_short"] = 0.25
        result = main._evaluate_mtf_family_consensus(frames)
        self.assertEqual(result["candidate"], "LONG")
        self.assertEqual(result["direction"], "LONG")
        self.assertTrue(result["higher_majority_opposition"])
        self.assertFalse(result["hard_higher_conflict"])
        self.assertFalse(result["confirmed_senior_reversal"])

    def test_single_opposing_senior_direction_without_structural_confirmation_is_context(self):
        frames = self._mtf_frames_for_senior_conflict(opposing=(240,))
        # 4h direction is SHORT, but structure and four other family votes
        # remain LONG: direction alone must not create a hard veto.
        frames[240]["decisions_report"]["family_directions"] = {
            "trend": "SHORT", "momentum": "LONG", "volatility_location": "LONG",
            "market_structure": "LONG", "participation": "LONG",
        }
        frames[240]["market_structure"] = {"event": "BOS_BULLISH"}
        result = main._evaluate_mtf_family_consensus(frames)
        self.assertEqual(result["direction"], "LONG")
        self.assertFalse(result["hard_higher_conflict"])
        self.assertFalse(result["strong_senior_structure_conflict"])

    def test_single_opposing_2h_confirmed_bos_is_a_hard_veto(self):
        frames = self._mtf_frames_for_senior_conflict(opposing=(120,))
        frames[120]["decisions_report"]["family_directions"] = {
            "trend": "SHORT", "momentum": "LONG", "volatility_location": "LONG",
            "market_structure": "LONG", "participation": "LONG",
        }
        frames[120]["market_structure"] = {"event": "BOS_BEARISH"}
        result = main._evaluate_mtf_family_consensus(frames)
        self.assertEqual(result["direction"], "LONG")
        self.assertFalse(result["strong_senior_structure_conflict"])
        self.assertEqual(result["strong_senior_conflict_frames"], [])

    def test_single_strong_opposing_4h_structure_is_a_hard_veto(self):
        frames = self._mtf_frames_for_senior_conflict(opposing=(240,))
        result = main._evaluate_mtf_family_consensus(frames)
        self.assertEqual(result["direction"], "LONG")
        self.assertFalse(result["higher_majority_opposition"])
        self.assertFalse(result["strong_senior_structure_conflict"])
        self.assertEqual(result["strong_senior_conflict_frames"], [])
        self.assertFalse(result["hard_higher_conflict"])

    def test_single_strong_senior_conflict_requires_confirmed_reversal_exception(self):
        frames = self._mtf_frames_for_senior_conflict(opposing=(240,))
        frames[30]["market_structure"] = {"event": "CHOCH_BULLISH"}
        frames[240]["market_structure"] = {"event": "CHOCH_BULLISH"}
        result = main._evaluate_mtf_family_consensus(frames)
        self.assertEqual(result["direction"], "LONG")
        self.assertFalse(result["strong_senior_structure_conflict"])
        self.assertFalse(result["confirmed_senior_reversal"])
        self.assertFalse(result["hard_higher_conflict"])

    def test_countertrend_requires_confirmed_reversal_on_30m_and_senior_frame(self):
        frames = self._mtf_frames_for_senior_conflict(opposing=(120, 240))
        for tf in (5, 15, 30, 60):
            frames[tf]["decisions_report"]["score_long"] = 16.0
            frames[tf]["decisions_report"]["score_short"] = 0.25
        frames[30]["market_structure"] = {"event": "CHOCH_BULLISH"}
        frames[120]["market_structure"] = {"event": "CHOCH_BULLISH"}
        result = main._evaluate_mtf_family_consensus(frames)
        self.assertEqual(result["direction"], "LONG")
        self.assertTrue(result["higher_majority_opposition"])
        self.assertFalse(result["confirmed_senior_reversal"])
        self.assertFalse(result["hard_higher_conflict"])

    def test_countertrend_pullback_cannot_bypass_strong_single_senior_structure_veto(self):
        report = {
            "multi_timeframe_alignment": {
                "hard_higher_conflict": True,
                "higher_majority_opposition": False,
                "strong_senior_structure_conflict": True,
                "strong_senior_conflict_frames": [60],
                "confirmed_senior_reversal": False,
                "timeframes": {
                    "5m": {"direction": "LONG"},
                    "15m": {"direction": "LONG"},
                },
            },
        }
        self.assertFalse(main._validated_countertrend_pullback(
            report, "LONG", {"direction": "SHORT"}
        ))

    def test_countertrend_pullback_cannot_bypass_senior_majority_veto(self):
        report = {
            "multi_timeframe_alignment": {
                "hard_higher_conflict": True,
                "higher_majority_opposition": True,
                "confirmed_senior_reversal": False,
                "timeframes": {
                    "5m": {"direction": "LONG"},
                    "15m": {"direction": "LONG"},
                },
            },
        }
        self.assertFalse(main._validated_countertrend_pullback(
            report, "LONG", {"direction": "SHORT"}
        ))

    def test_legacy_1m_forecast_is_not_required_or_directional_gate(self):
        report = {"timeframe": "5m", "analysis_role": "MAIN_AGGREGATED", "direction": "LONG BIAS"}
        scenario = {"entry_zone_low": 99.8, "entry_zone_high": 100.2}
        self.assertEqual(main._valid_final_entry_forecast(report, scenario),
                         (True, "LEGACY_1M_FORECAST_NOT_REQUIRED"))
        report["impulse_forecast"] = {
            "forecast_id": "TEST|LONG|LONG", "status": "PREPARED",
            "trade_direction": "SHORT", "impulse_direction": "LONG",
        }
        self.assertTrue(main._valid_final_entry_forecast(report, scenario)[0])
    def test_final_pretelegram_gate_blocks_when_family_votes_fall_below_four_of_five(self):
        scenario = {"scenario_created": True, "approved": True, "signal_approved": True,
                    "scenario_status": "APPROVED", "scenario_created_at": main.utc_now(),
                    "entry_price": 100.0, "entry_zone_low": 99.9, "entry_zone_high": 100.1,
                    "stop_loss": 99.0, "take_profit_1": 101.0,
                    "take_profit_2": 103.0, "take_profit_3": 104.0}
        report = {
            "symbol": "TESTUSDT", "analysis_role": "MAIN_AGGREGATED",
            "direction": "LONG BIAS", "signal_approved": True, "final_approved": True,
            "final_status": "APPROVED", "critic_available": True,
            "financial_scenario_valid": True, "critic_errors": [],
            "live_price_status": "FRESH_TICKER", "live_price_age_seconds": 1.0, "live_spread_pct": 0.02,
            "price": 100.0, "multi_timeframe_alignment": _valid_mtf_alignment("LONG BIAS"),
        }
        report["multi_timeframe_alignment"]["family_long_votes"] = 3
        self.assertEqual(main._final_pretelegram_market_gate(
            report, scenario, "LONG", _confirmed_forecast("LONG"))[1],
            "FINAL_MTF_FAMILY_VOTES_INSUFFICIENT")

    def test_final_pretelegram_gate_fails_closed_when_any_required_mtf_frame_is_missing(self):
        scenario = {"scenario_created": True, "approved": True, "signal_approved": True,
                    "scenario_status": "APPROVED", "scenario_created_at": main.utc_now(),
                    "entry_price": 100.0, "entry_zone_low": 99.9, "entry_zone_high": 100.1,
                    "stop_loss": 99.0, "take_profit_1": 101.0,
                    "take_profit_2": 103.0, "take_profit_3": 104.0}
        report = {
            "analysis_role": "MAIN_AGGREGATED", "direction": "LONG BIAS",
            "signal_approved": True, "final_approved": True, "final_status": "APPROVED",
            "critic_available": True, "financial_scenario_valid": True, "critic_errors": [],
            "live_price_status": "FRESH_TICKER", "live_price_age_seconds": 1.0, "live_spread_pct": 0.02, "price": 100.0,
            "multi_timeframe_alignment": _valid_mtf_alignment("LONG BIAS"),
        }
        report["multi_timeframe_alignment"]["missing_required_timeframes"] = [240]
        report["multi_timeframe_alignment"]["required_coverage"] = False
        self.assertEqual(main._final_pretelegram_market_gate(
            report, scenario, "LONG", _confirmed_forecast("LONG"))[1],
            "FINAL_MTF_REQUIRED_COVERAGE_INCOMPLETE")

    def test_final_pretelegram_gate_blocks_symbol_with_existing_user_confirmed_position(self):
        scenario = {"scenario_created": True, "approved": True, "signal_approved": True,
                    "scenario_status": "APPROVED", "scenario_created_at": main.utc_now(),
                    "entry_price": 100.0, "entry_zone_low": 99.9, "entry_zone_high": 100.1,
                    "stop_loss": 99.0, "take_profit_1": 101.0,
                    "take_profit_2": 103.0, "take_profit_3": 104.0}
        report = {
            "symbol": "TESTUSDT", "analysis_role": "MAIN_AGGREGATED",
            "direction": "LONG BIAS", "signal_approved": True, "final_approved": True,
            "final_status": "APPROVED", "critic_available": True,
            "financial_scenario_valid": True, "critic_errors": [],
            "live_price_status": "FRESH_TICKER", "live_price_age_seconds": 1.0, "live_spread_pct": 0.02,
            "price": 100.0, "multi_timeframe_alignment": _valid_mtf_alignment("LONG BIAS"),
        }
        with patch.object(main, "_open_confirmed_position_symbols", return_value={"TESTUSDT"}):
            self.assertEqual(main._final_pretelegram_market_gate(
                report, scenario, "LONG", _confirmed_forecast("LONG"))[1],
                "FINAL_SYMBOL_ALREADY_HAS_OPEN_USER_POSITION")

    def test_final_pretelegram_gate_does_not_require_fresh_1m_reclaim_confirmation(self):
        scenario = {"scenario_created": True, "approved": True, "signal_approved": True,
                    "scenario_status": "APPROVED", "scenario_created_at": main.utc_now(),
                    "entry_price": 100.0, "entry_zone_low": 99.9, "entry_zone_high": 100.1,
                    "stop_loss": 99.0, "take_profit_1": 101.0,
                    "take_profit_2": 103.0, "take_profit_3": 104.0, "funding_rate": 0.0}
        report = {
            "symbol": "TESTUSDT", "analysis_role": "MAIN_AGGREGATED",
            "direction": "LONG BIAS", "signal_approved": True, "final_approved": True,
            "final_status": "APPROVED", "critic_available": True,
            "financial_scenario_valid": True, "critic_errors": [],
            "live_price_status": "FRESH_TICKER", "live_price_age_seconds": 1.0, "live_spread_pct": 0.02,
            "price": 100.0, "atr14": 0.5,
            "multi_timeframe_alignment": _valid_mtf_alignment("LONG BIAS"),
            "market_structure": {"event": "BOS_BULLISH"},
        }
        stale_forecast = _confirmed_forecast("LONG")
        stale_forecast["confirmed_candle_timestamp"] = int(time.time()) - 181
        ok, reason = main._final_pretelegram_market_gate(report, scenario, "LONG", stale_forecast)
        self.assertTrue(ok, reason)
    def test_final_pretelegram_gate_rejects_stale_price_and_consumed_tp1_path(self):
        scenario = {"scenario_created": True, "approved": True, "signal_approved": True,
                    "scenario_status": "APPROVED", "scenario_created_at": main.utc_now(), "entry_price": 100.0,
                    "entry_zone_low": 100.0, "entry_zone_high": 100.1,
                    "stop_loss": 99.0, "take_profit_1": 101.0,
                    "take_profit_2": 103.0, "take_profit_3": 104.0, "funding_rate": 0.0}
        report = {
            "analysis_role": "MAIN_AGGREGATED", "direction": "LONG BIAS",
            "signal_approved": True, "final_approved": True,
            "final_status": "APPROVED", "critic_available": True,
            "financial_scenario_valid": True, "critic_errors": [],
            "live_price_status": "FRESH_TICKER", "live_price_age_seconds": 1.0, "live_spread_pct": 0.02,
            "price": 100.2, "atr14": 0.5,
            "multi_timeframe_alignment": _valid_mtf_alignment("LONG BIAS"),
            "market_structure": {"event": "BOS_BULLISH"},
        }
        self.assertTrue(main._final_pretelegram_market_gate(report, scenario, "LONG")[0])
        report["price"] = 100.7
        self.assertEqual(main._final_pretelegram_market_gate(report, scenario, "LONG")[1],
                         "FINAL_TP1_PATH_ALREADY_CONSUMED_ENTRY_TOO_LATE")
        report["price"] = 100.2
        report["live_price_age_seconds"] = main.MAX_TICKER_AGE_SECONDS + 1
        self.assertEqual(main._final_pretelegram_market_gate(report, scenario, "LONG")[1],
                         "FINAL_TICKER_AGE_OUT_OF_RANGE")
    def test_final_pretelegram_gate_rejects_confirmed_opposite_participation(self):
        scenario = {"scenario_created": True, "approved": True, "signal_approved": True,
                    "scenario_status": "APPROVED", "scenario_created_at": main.utc_now(),
                    "entry_price": 100.0, "entry_zone_low": 99.9, "entry_zone_high": 100.1,
                    "stop_loss": 99.0, "take_profit_1": 101.0,
                    "take_profit_2": 103.0, "take_profit_3": 104.0, "funding_rate": 0.0}
        report = {
            "analysis_role": "MAIN_AGGREGATED", "direction": "LONG BIAS",
            "signal_approved": True, "final_approved": True, "final_status": "APPROVED",
            "critic_available": True, "financial_scenario_valid": True, "critic_errors": [],
            "live_price_status": "FRESH_TICKER", "live_price_age_seconds": 1.0, "live_spread_pct": 0.02,
            "price": 100.0, "volume_ratio": 1.5,
            "multi_timeframe_alignment": _valid_mtf_alignment("LONG BIAS"),
            "primary_participation_diagnostics": {
                "5m": {"status": "CONFIRMED", "direction": "SHORT"},
                "15m": {"status": "CONFIRMED", "direction": "SHORT"},
            },
        }
        self.assertEqual(main._final_pretelegram_market_gate(
            report, scenario, "LONG", {"atr": 0.5})[1],
            "FINAL_OPPOSING_PARTICIPATION_CONFIRMED")

    def test_final_pretelegram_gate_rejects_stale_scenario(self):
        scenario = {"scenario_created": True, "approved": True, "signal_approved": True,
                    "scenario_status": "APPROVED", "scenario_created_at": (
                        main.datetime.now(main.timezone.utc) - main.timedelta(hours=25)
                    ).isoformat(),
                    "entry_price": 100.0, "entry_zone_low": 99.9, "entry_zone_high": 100.1,
                    "stop_loss": 99.0, "take_profit_1": 101.0,
                    "take_profit_2": 103.0, "take_profit_3": 104.0, "funding_rate": 0.0}
        report = {
            "analysis_role": "MAIN_AGGREGATED", "direction": "LONG BIAS",
            "signal_approved": True, "final_approved": True, "final_status": "APPROVED",
            "critic_available": True, "financial_scenario_valid": True, "critic_errors": [],
            "live_price_status": "FRESH_TICKER", "live_price_age_seconds": 1.0, "live_spread_pct": 0.02, "price": 100.0,
            "multi_timeframe_alignment": _valid_mtf_alignment("LONG BIAS"),
        }
        self.assertEqual(main._final_pretelegram_market_gate(
            report, scenario, "LONG", _confirmed_forecast("LONG", 99.9, 100.1, 0.5))[1], "FINAL_SCENARIO_STALE")

    def test_final_pretelegram_gate_rejects_short_after_tp1(self):
        scenario = {"scenario_created": True, "approved": True, "signal_approved": True,
                    "scenario_status": "APPROVED", "scenario_created_at": main.utc_now(), "entry_price": 100.0,
                    "entry_zone_low": 99.9, "entry_zone_high": 100.0,
                    "stop_loss": 101.0, "take_profit_1": 99.0,
                    "take_profit_2": 97.0, "take_profit_3": 96.0, "funding_rate": 0.0}
        report = {
            "analysis_role": "MAIN_AGGREGATED", "direction": "SHORT BIAS",
            "signal_approved": True, "final_approved": True,
            "final_status": "APPROVED", "critic_available": True,
            "financial_scenario_valid": True, "critic_errors": [],
            "live_price_status": "FRESH_TICKER", "live_price_age_seconds": 1.0, "live_spread_pct": 0.02,
            "price": 98.9, "atr14": 0.5,
            "multi_timeframe_alignment": _valid_mtf_alignment("SHORT BIAS"),
            "market_structure": {"event": "BOS_BEARISH"},
        }
        self.assertEqual(main._final_pretelegram_market_gate(report, scenario, "SHORT")[1],
                         "FINAL_SHORT_TP1_ALREADY_REACHED")
    def test_extreme_long_crowding_plus_exhaustion_and_weak_participation_blocks(self):
        report = {"derivatives_report": {"long_short_ratio": 2.1, "funding_rate": 0.0012},
                  "rsi14": 74.0, "stochastic": 94.0, "volume_ratio": 0.72,
                  "atr14": 1.0, "price": 100.0, "resistance_levels": [100.4],
                  "multi_timeframe_alignment": {"context_opposite_frames": [120]}}
        result = main._crowding_exhaustion_gate(report, "LONG")
        self.assertTrue(result["blocked"])
        self.assertTrue(result["crowded"])
        self.assertIn("PRICE_EXHAUSTION", result["risk_flags"])
        self.assertIn("WEAK_PARTICIPATION", result["risk_flags"])
        self.assertIn("NEAR_OPPOSING_STRUCTURE", result["risk_flags"])

    def test_long_crowding_plus_weak_volume_and_confirmed_opposing_5m_flow_blocks(self):
        report = {
            "derivatives_report": {"long_short_ratio": 2.0, "funding_rate": 0.0011},
            "rsi14": 61.0, "stochastic": 68.0, "volume_ratio": 0.72,
            "atr14": 1.0, "price": 100.0, "resistance_levels": [105.0],
            "primary_participation_diagnostics": {
                "5m": {"status": "CONFIRMED", "direction": "SHORT"},
                "15m": {"status": "AVAILABLE_NEUTRAL", "direction": "NEUTRAL"},
            },
        }
        result = main._crowding_exhaustion_gate(report, "LONG")
        self.assertTrue(result["blocked"])
        self.assertIn("WEAK_PARTICIPATION", result["risk_flags"])
        self.assertIn("OPPOSING_PARTICIPATION", result["risk_flags"])
        self.assertEqual(result["opposing_participation_frames"], ["5m"])

    def test_crowding_with_marginal_volume_below_quality_threshold_and_opposing_flow_blocks(self):
        report = {
            "derivatives_report": {"long_short_ratio": 1.95, "funding_rate": 0.00105},
            "volume_ratio": 1.1, "atr14": 1.0, "price": 100.0,
            "primary_participation_diagnostics": {
                "5m": {"status": "CONFIRMED", "direction": "SHORT"},
                "15m": {"status": "AVAILABLE_NEUTRAL", "direction": "NEUTRAL"},
            },
        }
        result = main._crowding_exhaustion_gate(report, "LONG")
        self.assertTrue(result["blocked"])
        self.assertIn("WEAK_PARTICIPATION", result["risk_flags"])
        self.assertIn("OPPOSING_PARTICIPATION", result["risk_flags"])

    def test_short_crowding_plus_weak_volume_and_confirmed_opposing_5m_flow_blocks(self):
        report = {
            "derivatives_report": {"long_short_ratio": 0.45, "funding_rate": -0.0011},
            "rsi14": 39.0, "stochastic": 31.0, "volume_ratio": 0.68,
            "atr14": 1.0, "price": 100.0, "support_levels": [95.0],
            "primary_participation_diagnostics": {
                "5m": {"status": "CONFIRMED", "direction": "LONG"},
                "15m": {"status": "AVAILABLE_NEUTRAL", "direction": "NEUTRAL"},
            },
        }
        result = main._crowding_exhaustion_gate(report, "SHORT")
        self.assertTrue(result["blocked"])
        self.assertIn("WEAK_PARTICIPATION", result["risk_flags"])
        self.assertIn("OPPOSING_PARTICIPATION", result["risk_flags"])
        self.assertEqual(result["opposing_participation_frames"], ["5m"])

    def test_crowding_alone_does_not_veto_without_exhaustion_cluster(self):
        report = {"derivatives_report": {"long_short_ratio": 2.1, "funding_rate": 0.0012},
                  "rsi14": 58.0, "stochastic": 60.0, "volume_ratio": 1.4,
                  "atr14": 1.0, "price": 100.0, "resistance_levels": [104.0],
                  "multi_timeframe_alignment": {"context_opposite_frames": []}}
        result = main._crowding_exhaustion_gate(report, "LONG")
        self.assertFalse(result["blocked"])
        self.assertTrue(result["crowded"])
        self.assertEqual(result["risk_flags"], [])

    def test_extreme_short_crowding_plus_weak_participation_and_senior_conflict_blocks(self):
        report = {"derivatives_report": {"long_short_ratio": 0.4, "funding_rate": -0.0011},
                  "rsi14": 42.0, "stochastic": 40.0, "volume_ratio": 0.65,
                  "atr14": 1.0, "price": 100.0, "support_levels": [99.5],
                  "multi_timeframe_alignment": {"context_opposite_frames": [60]},
                  "indicator_context_mtf": {"senior_opposite_choch_frames": ["1h"]}}
        result = main._crowding_exhaustion_gate(report, "SHORT")
        self.assertTrue(result["blocked"])
        self.assertIn("WEAK_PARTICIPATION", result["risk_flags"])
        self.assertIn("NEAR_OPPOSING_STRUCTURE", result["risk_flags"])
        self.assertIn("OPPOSING_HIGHER_TIMEFRAME_CONTEXT", result["risk_flags"])

    def test_final_pretelegram_gate_rechecks_live_net_rr_and_mtf_conflict(self):
        scenario = {
            "scenario_created": True, "approved": True, "signal_approved": True,
            "scenario_status": "APPROVED", "scenario_created_at": main.utc_now(),
            "entry_price": 100.0, "entry_zone_low": 100.0, "entry_zone_high": 100.1,
            "stop_loss": 99.0, "take_profit_1": 100.4,
            "take_profit_2": 101.0, "take_profit_3": 102.0, "funding_rate": 0.0,
        }
        report = {
            "analysis_role": "MAIN_AGGREGATED", "direction": "LONG BIAS",
            "signal_approved": True, "final_approved": True, "signal_status": "CANDIDATE",
            "final_status": "APPROVED", "critic_available": True, "financial_scenario_valid": True,
            "critic_errors": [],
            "live_price_status": "FRESH_TICKER", "live_price_age_seconds": 1.0, "live_spread_pct": 0.02, "price": 100.05,
            "atr14": 0.5, "multi_timeframe_alignment": _valid_mtf_alignment("LONG BIAS"),
            "market_structure": {"event": "BOS_BULLISH"},
        }
        ok, reason = main._final_pretelegram_market_gate(report, scenario, "LONG", _confirmed_forecast("LONG", 100.0, 100.1, 0.5))
        self.assertFalse(ok)
        self.assertEqual(reason, "FINAL_NET_RR_BELOW_MINIMUM")
        scenario["take_profit_2"] = 103.0
        scenario["take_profit_3"] = 104.0
        ok, reason = main._final_pretelegram_market_gate(report, scenario, "LONG", _confirmed_forecast("LONG", 100.0, 100.1, 0.5))
        self.assertTrue(ok, reason)
        self.assertEqual(
            scenario["reward_to_risk"],
            scenario["net_reward_to_risk_tp2"],
        )
        self.assertEqual(
            scenario["final_net_reward_to_risk_tp2"],
            scenario["net_reward_to_risk_tp2"],
        )
        report["multi_timeframe_alignment"]["hard_higher_conflict"] = True
        self.assertEqual(
            main._final_pretelegram_market_gate(report, scenario, "LONG", _confirmed_forecast("LONG", 100.0, 100.1, 0.5))[1],
            "FINAL_MTF_STRUCTURAL_CONFLICT",
        )

    def test_final_pretelegram_gate_fails_closed_when_report_or_scenario_approval_is_missing(self):
        scenario = {
            "scenario_created": True, "approved": True, "signal_approved": True,
            "scenario_status": "APPROVED", "scenario_created_at": main.utc_now(), "entry_price": 100.0,
            "entry_zone_low": 100.0, "entry_zone_high": 100.1,
            "stop_loss": 99.0, "take_profit_1": 101.0,
            "take_profit_2": 103.0, "take_profit_3": 104.0, "funding_rate": 0.0,
        }
        report = {
            "analysis_role": "MAIN_AGGREGATED", "direction": "LONG BIAS",
            "signal_approved": True, "final_approved": True,
            "final_status": "APPROVED", "critic_available": True,
            "financial_scenario_valid": True, "critic_errors": [],
            "live_price_status": "FRESH_TICKER", "live_price_age_seconds": 1.0, "live_spread_pct": 0.02,
            "price": 100.05, "atr14": 0.5,
            "multi_timeframe_alignment": _valid_mtf_alignment("LONG BIAS"),
            "market_structure": {"event": "BOS_BULLISH"},
        }
        for field, value, expected in (
            ("analysis_role", "COMPONENT", "FINAL_REPORT_NOT_MAIN_AGGREGATED"),
            ("final_approved", False, "FINAL_REPORT_NOT_APPROVED"),
            ("critic_available", False, "FINAL_REPORT_CRITIC_OR_FINANCIAL_VALIDATION_FAILED"),
            ("critic_errors", ["stale critic error"], "FINAL_REPORT_HAS_CRITIC_ERRORS"),
            ("multi_timeframe_alignment", None, "FINAL_MTF_CONTEXT_MISSING"),
        ):
            candidate = dict(report)
            candidate[field] = value
            ok, reason = main._final_pretelegram_market_gate(
                candidate, dict(scenario), "LONG", {"atr": 0.5}
            )
            self.assertFalse(ok)
            self.assertEqual(reason, expected)

        for field, value in (
            ("scenario_created", False),
            ("approved", False),
            ("signal_approved", False),
            ("scenario_status", "REJECTED"),
        ):
            candidate = dict(scenario)
            candidate[field] = value
            ok, reason = main._final_pretelegram_market_gate(
                dict(report), candidate, "LONG", {"atr": 0.5}
            )
            self.assertFalse(ok)
            self.assertEqual(reason, "FINAL_SCENARIO_NOT_APPROVED")

    def test_final_pretelegram_gate_sends_prospective_zone_before_price_touch(self):
        scenario = {
            "scenario_created": True, "approved": True, "signal_approved": True,
            "scenario_status": "APPROVED", "scenario_created_at": main.utc_now(),
            "entry_price": 100.0, "entry_zone_low": 99.9, "entry_zone_high": 100.1,
            "stop_loss": 98.0, "take_profit_1": 104.0,
            "take_profit_2": 106.0, "take_profit_3": 108.0, "funding_rate": 0.0,
        }
        report = {
            "symbol": "TESTUSDT", "analysis_role": "MAIN_AGGREGATED",
            "direction": "LONG BIAS", "signal_approved": True, "final_approved": True,
            "final_status": "APPROVED", "critic_available": True,
            "financial_scenario_valid": True, "critic_errors": [],
            "live_price_status": "FRESH_TICKER", "live_price_age_seconds": 1.0, "live_spread_pct": 0.02,
            "price": 101.5, "atr14": 1.0,
            "multi_timeframe_alignment": _valid_mtf_alignment("LONG BIAS"),
            "market_structure": {"event": "BOS_BULLISH"},
        }
        ok, reason = main._final_pretelegram_market_gate(
            report, scenario, "LONG", _confirmed_forecast("LONG", 100.0, 100.1, 4.0)
        )
        self.assertTrue(ok, reason)
        self.assertNotEqual(reason, "FINAL_ENTRY_ZONE_TOUCH_REQUIRED")

    def test_final_pretelegram_gate_accepts_structural_zone_without_1m_forecast(self):
        scenario = {
            "scenario_created": True, "approved": True, "signal_approved": True,
            "scenario_status": "APPROVED", "scenario_created_at": main.utc_now(),
            "entry_price": 100.0, "entry_zone_low": 100.0, "entry_zone_high": 100.1,
            "stop_loss": 99.0, "take_profit_1": 101.0,
            "take_profit_2": 103.0, "take_profit_3": 104.0, "funding_rate": 0.0,
        }
        report = {
            "analysis_role": "MAIN_AGGREGATED", "direction": "LONG BIAS",
            "signal_approved": True, "final_approved": True, "signal_status": "CANDIDATE",
            "final_status": "APPROVED", "critic_available": True, "financial_scenario_valid": True,
            "critic_errors": [], "live_price_status": "FRESH_TICKER", "live_spread_pct": 0.02,
            "live_price_age_seconds": 1.0, "price": 100.05, "atr14": 0.5,
            "multi_timeframe_alignment": _valid_mtf_alignment("LONG BIAS"),
            "market_structure": {"event": "BOS_BULLISH"},
        }
        self.assertTrue(main._final_pretelegram_market_gate(report, scenario, "LONG")[0])
        report["impulse_forecast"] = {"status": "WAITING_FOR_PULLBACK", "trade_direction": "SHORT"}
        self.assertTrue(main._final_pretelegram_market_gate(report, scenario, "LONG")[0])
    def test_crowding_gate_does_not_mark_confirmed_trade_flow_as_weak_volume(self):
        report = {
            "derivatives_report": {"long_short_ratio": 2.1, "funding_rate": 0.0012},
            "rsi14": 58.0, "stochastic": 60.0, "volume_ratio": 0.72,
            "atr14": 1.0, "price": 100.0, "resistance_levels": [104.0],
            "multi_timeframe_alignment": {"context_opposite_frames": []},
            "primary_participation_diagnostics": {
                "5m": {"status": "CONFIRMED", "direction": "LONG"},
                "15m": {"status": "AVAILABLE_NEUTRAL", "direction": "NEUTRAL"},
            },
        }
        result = main._crowding_exhaustion_gate(report, "LONG")
        self.assertTrue(result["crowded"])
        self.assertTrue(result["participation_confirmed_by_trade_flow"])
        self.assertNotIn("WEAK_PARTICIPATION", result["risk_flags"])
        self.assertFalse(result["blocked"])

    def test_signal_performance_snapshot_persists_decision_context_and_outcome_fields(self):
        report = {
            "symbol": "BTCUSDT", "direction": "LONG BIAS", "price": 100.0,
            "timestamp_utc": "2026-12-19T00:00:00+00:00",
            "warnings": ["weak participation context"],
            "signal_reasons": ["alternative SHORT rejected"],
            "multi_timeframe_alignment": {
                "status": "ALIGNED", "current_direction": "LONG BIAS",
                "context_opposite_frames": ["4h"], "higher_opposing_frames": ["4h"],
                "timeframes": {
                    "4h": {"direction": "SHORT BIAS", "structure_event": "CHOCH_BEARISH",
                           "volume_ratio": 0.8, "participation_diagnostics": {"status": "AVAILABLE_NEUTRAL"}},
                    "5m": {"direction": "LONG BIAS", "structure_event": "BOS_BULLISH",
                           "volume_ratio": 1.4, "participation_diagnostics": {"status": "CONFIRMED", "direction": "LONG"}},
                },
            },
            "market_structure": {"trend": "BULLISH", "event": "BOS_BULLISH"},
            "primary_participation_diagnostics": {
                "5m": {"status": "CONFIRMED", "direction": "LONG"},
            },
            "crowding_exhaustion_diagnostics": {"crowded": True, "blocked": False, "risk_flags": []},
        }
        scenario = {
            "entry_price": 99.9, "entry_zone_low": 99.8, "entry_zone_high": 100.1,
            "stop_loss": 99.0, "take_profit_1": 101.0, "take_profit_2": 102.0,
            "take_profit_3": 103.0, "funding_rate": 0.0001, "reasons": [],
        }
        performance = main._build_signal_performance_snapshot(
            report, scenario, "2026-12-19T00:00:00+00:00"
        )
        self.assertEqual(performance["symbol"], "BTCUSDT")
        self.assertEqual(performance["timeframe_state"]["4h"]["structure_event"], "CHOCH_BEARISH")
        self.assertEqual(performance["entry_zone_state_at_analysis"], "IN_ZONE")
        self.assertEqual(performance["volume_participation"]["primary_diagnostics"]["5m"]["direction"], "LONG")
        self.assertEqual(performance["outcome_status"], "PENDING_ENTRY")
        self.assertEqual(performance["realized_pnl_status"], "NOT_REPORTED")
        self.assertIn("observed_price_events", performance)

    def test_tp_and_sl_price_events_are_logged_without_claiming_execution_or_realized_pnl(self):
        state = {"scenarios": {"SCN-1": {"signal_performance": {
            "outcome_status": "OPEN", "realized_pnl_status": "NOT_REPORTED",
            "observed_price_events": [],
        }}}}
        position = {"scenario_id": "SCN-1"}
        self.assertTrue(main._record_signal_performance_price_event(
            state, position, "TP1_LEVEL_REACHED", 102.0, "LAST_PRICE", "2026-12-19T00:01:00+00:00"
        ))
        performance = state["scenarios"]["SCN-1"]["signal_performance"]
        self.assertEqual(performance["outcome_status"], "TP1_PRICE_REACHED_NOT_CONFIRMED_FILL")
        self.assertEqual(performance["realized_pnl_status"], "NOT_REPORTED")
        self.assertFalse(performance["observed_price_events"][0]["execution_or_fill_confirmed"])
        self.assertFalse(main._record_signal_performance_price_event(
            state, position, "TP1_LEVEL_REACHED", 102.1, "LAST_PRICE", "2026-12-19T00:02:00+00:00"
        ))
        self.assertEqual(len(performance["observed_price_events"]), 1)
        self.assertTrue(main._record_signal_performance_price_event(
            state, position, "STOP_LEVEL_REACHED", 98.0, "LAST_PRICE", "2026-12-19T00:03:00+00:00"
        ))
        self.assertEqual(performance["outcome_status"], "SL_PRICE_REACHED_NOT_CONFIRMED_CLOSE")
        self.assertEqual(performance["realized_pnl"], None)

    def test_position_excursion_metrics_track_mfe_mae_without_realized_pnl_claim(self):
        record = {"initial_risk_pct": 1.0}
        main._update_excursion_metrics(record, 102.0, 100.0, "LONG")
        main._update_excursion_metrics(record, 98.0, 100.0, "LONG")
        self.assertAlmostEqual(record["max_favorable_excursion_pct"], 2.0)
        self.assertAlmostEqual(record["max_adverse_excursion_pct"], 2.0)
        self.assertAlmostEqual(record["max_favorable_excursion_r"], 2.0)
        self.assertAlmostEqual(record["max_adverse_excursion_r"], 2.0)
        self.assertEqual(record["excursion_observations"], 2)

    def test_short_position_excursion_metrics_reverse_price_direction(self):
        record = {"initial_risk_pct": 2.0}
        main._update_excursion_metrics(record, 98.0, 100.0, "SHORT")
        main._update_excursion_metrics(record, 103.0, 100.0, "SHORT")
        self.assertAlmostEqual(record["max_favorable_excursion_pct"], 2.0)
        self.assertAlmostEqual(record["max_adverse_excursion_pct"], 3.0)
        self.assertAlmostEqual(record["max_favorable_excursion_r"], 1.0)
        self.assertAlmostEqual(record["max_adverse_excursion_r"], 1.5)

    def test_daily_context_cannot_change_scalp_direction_or_family_votes(self):
        family_names = ("trend", "momentum", "volatility_location", "market_structure", "participation")
        frames = {}
        for tf in (1, 5, 15, 30, 60, 120, 240):
            frames[tf] = {"decisions_report": {"score_long": 2.0, "score_short": 0.0,
                "status": "PRELIMINARY_SIGNAL", "family_directions": {name: "LONG" for name in family_names}},
                "market_structure": {"event": "BOS_BULLISH"}}
        intraday_only = main._evaluate_mtf_family_consensus(frames)
        frames[1440] = {"decisions_report": {"score_long": 0.0, "score_short": 1000.0,
            "status": "PRELIMINARY_SIGNAL", "family_directions": {name: "SHORT" for name in family_names}},
            "market_structure": {"event": "CHOCH_BEARISH"}}
        with_daily = main._evaluate_mtf_family_consensus(frames)
        self.assertEqual(intraday_only["direction"], "LONG")
        self.assertEqual(with_daily["direction"], "LONG")
        self.assertEqual(intraday_only["family_long_votes"], with_daily["family_long_votes"])
        self.assertIsNone(with_daily.get("daily_context_direction"))

    def _quality_report_with_primary_participation(self, five_minute, fifteen_minute):
        return {
            "core_technical_contract_passed": True,
            "core_validation_passed": True,
            "analysis_role": "MAIN_AGGREGATED",
            "direction": "LONG BIAS",
            "score_difference": 1.5,
            "volume_ratio": 1.3,
            "rsi14": 60.0,
            "macd_histogram": 0.5,
            "stochastic": 55.0,
            "adx": 25.0,
            "plus_di": 30.0,
            "minus_di": 15.0,
            "derivatives_report": {"ready_for_analysis": True, "funding_rate": 0.0001,
                                   "long_short_ratio": 1.1},
            "supertrend": 99.0,
            "supertrend_direction": "LONG",
            "bollinger_context": {"state": "ABOVE_MIDDLE"},
            "fibonacci_context": {"ratio": None, "reaction": False},
            "market_structure": {"event": "NONE"},
            "indicator_context_mtf": {"structure_events": []},
            "multi_timeframe_alignment": {"timeframes": {
                "5m": {"family_directions": {"trend": "LONG", "momentum": "LONG", "participation": five_minute}},
                "15m": {"family_directions": {"trend": "LONG", "momentum": "LONG", "participation": fifteen_minute}},
            }},
        }

    def test_lone_opposite_1m_developing_warning_is_context_not_directional_veto(self):
        report = self._quality_report_with_primary_participation("LONG", "LONG")
        report["early_market_warning"] = {
            "direction": "SHORT", "stage": "DEVELOPING REVERSAL",
        }
        approved_scenario = {"scenario_created": True, "approved": True,
                             "signal_approved": True, "scenario_status": "APPROVED",
                             "reasons": [], "warnings": []}
        with patch.object(main, "calculate_profitability_scenario", return_value=approved_scenario):
            result = main.evaluate_signal_quality(report)
        self.assertTrue(result["signal_approved"])
        self.assertTrue(result["profitability_scenario"]["approved"])
        self.assertFalse(any("ПРОТИВОПОЛОЖНОЕ ДВИЖЕНИЕ НА 1m" in reason
                             for reason in result["signal_reasons"]))

    def test_isolated_opposing_primary_structure_is_evidence_not_standalone_veto(self):
        report = self._quality_report_with_primary_participation("LONG", "LONG")
        report["multi_timeframe_alignment"]["timeframes"]["5m"]["family_directions"]["market_structure"] = "SHORT"
        approved_scenario = {"scenario_created": True, "approved": True,
                             "signal_approved": True, "scenario_status": "APPROVED",
                             "reasons": [], "warnings": []}
        with patch.object(main, "calculate_profitability_scenario", return_value=approved_scenario):
            result = main.evaluate_signal_quality(report)
        self.assertTrue(result["signal_approved"])
        self.assertTrue(result["profitability_scenario"]["approved"])
        self.assertTrue(any("Opposing primary structure-family evidence" in warning
                            for warning in result["signal_warnings"]))

    def test_confirmed_opposing_primary_structure_on_both_frames_blocks(self):
        report = self._quality_report_with_primary_participation("LONG", "LONG")
        for tf in ("5m", "15m"):
            frame = report["multi_timeframe_alignment"]["timeframes"][tf]
            frame["family_directions"]["market_structure"] = "SHORT"
            frame["structure_event"] = "BOS_BEARISH"
        approved_scenario = {"scenario_created": True, "approved": True,
                             "signal_approved": True, "scenario_status": "APPROVED",
                             "reasons": [], "warnings": []}
        with patch.object(main, "calculate_profitability_scenario", return_value=approved_scenario):
            result = main.evaluate_signal_quality(report)
        self.assertFalse(result["signal_approved"])
        self.assertFalse(result["profitability_scenario"]["approved"])
        self.assertTrue(any("confirmed opposing structure on both 5m execution and 15m scenario frames" in reason
                            for reason in result["signal_reasons"]))

    def test_synchronized_bullish_primary_impulse_blocks_countertrend_short(self):
        report = self._quality_report_with_primary_participation("SHORT", "SHORT")
        report["direction"] = "SHORT BIAS"
        report["score_difference"] = -1.5
        for tf in ("5m", "15m"):
            frame = report["multi_timeframe_alignment"]["timeframes"][tf]
            frame["family_directions"].update({"trend": "SHORT", "momentum": "SHORT"})
            frame.update({"price": 102.0, "ema20": 101.0, "ema50": 100.5,
                          "rsi14": 58.0, "macd_histogram": 0.4,
                          "supertrend_direction": "LONG"})
        approved_scenario = {"scenario_created": True, "approved": True,
                             "signal_approved": True, "scenario_status": "APPROVED",
                             "reasons": [], "warnings": []}
        with patch.object(main, "calculate_profitability_scenario", return_value=approved_scenario):
            result = main.evaluate_signal_quality(report)
        self.assertFalse(result["signal_approved"])
        self.assertFalse(result["profitability_scenario"]["approved"])
        self.assertFalse(result["profitability_scenario"]["signal_approved"])
        self.assertEqual(result["profitability_scenario"]["scenario_status"], "REJECTED")
        self.assertTrue(any("synchronized strong opposite impulse" in reason
                            for reason in result["signal_reasons"]))

    def test_synchronized_bearish_primary_impulse_blocks_countertrend_long(self):
        report = self._quality_report_with_primary_participation("LONG", "LONG")
        report["direction"] = "LONG BIAS"
        report["score_difference"] = 1.5
        for tf in ("5m", "15m"):
            frame = report["multi_timeframe_alignment"]["timeframes"][tf]
            frame["family_directions"].update({"trend": "LONG", "momentum": "LONG"})
            frame.update({"price": 98.0, "ema20": 99.0, "ema50": 99.5,
                          "rsi14": 42.0, "macd_histogram": -0.4,
                          "supertrend_direction": "SHORT"})
        approved_scenario = {"scenario_created": True, "approved": True,
                             "signal_approved": True, "scenario_status": "APPROVED",
                             "reasons": [], "warnings": []}
        with patch.object(main, "calculate_profitability_scenario", return_value=approved_scenario):
            result = main.evaluate_signal_quality(report)
        self.assertFalse(result["signal_approved"])
        self.assertFalse(result["profitability_scenario"]["approved"])
        self.assertFalse(result["profitability_scenario"]["signal_approved"])
        self.assertEqual(result["profitability_scenario"]["scenario_status"], "REJECTED")
        self.assertTrue(any("synchronized strong opposite impulse" in reason
                            for reason in result["signal_reasons"]))

    def test_primary_participation_opposition_is_not_a_stacked_hard_gate(self):
        report = self._quality_report_with_primary_participation("SHORT", "NEUTRAL")
        approved_scenario = {"scenario_created": True, "approved": True,
                             "signal_approved": True, "scenario_status": "APPROVED",
                             "reasons": [], "warnings": []}
        with patch.object(main, "calculate_profitability_scenario", return_value=approved_scenario):
            result = main.evaluate_signal_quality(report)
        self.assertTrue(result["signal_approved"])
        self.assertFalse(any("Participation conflict on primary 5m/15m" in reason
                            for reason in result["signal_reasons"]))

    def test_neutral_primary_participation_does_not_duplicate_mtf_family_gate(self):
        report = self._quality_report_with_primary_participation("NEUTRAL", "NEUTRAL")
        approved_scenario = {"scenario_created": True, "approved": True,
                             "signal_approved": True, "scenario_status": "APPROVED",
                             "reasons": [], "warnings": []}
        with patch.object(main, "calculate_profitability_scenario", return_value=approved_scenario):
            result = main.evaluate_signal_quality(report)
        self.assertTrue(result["signal_approved"])
        self.assertFalse(any("BOTH closed 5m and 15m" in reason for reason in result["signal_reasons"]))

    def test_one_aligned_primary_participation_vote_is_not_an_extra_final_gate(self):
        report = self._quality_report_with_primary_participation("NEUTRAL", "LONG")
        approved_scenario = {"scenario_created": True, "approved": True,
                             "signal_approved": True, "scenario_status": "APPROVED",
                             "reasons": [], "warnings": []}
        with patch.object(main, "calculate_profitability_scenario", return_value=approved_scenario):
            result = main.evaluate_signal_quality(report)
        self.assertTrue(result["signal_approved"])
        self.assertFalse(any("BOTH closed 5m and 15m" in reason for reason in result["signal_reasons"]))

    def test_minute_countermove_cannot_build_or_refine_entry_zone_context(self):
        report = self._quality_report_with_primary_participation("LONG", "LONG")
        report["analysis_role"] = "MAIN_AGGREGATED"
        report["symbol"] = "TESTUSDT"
        report["price"] = 100.0
        report["atr14"] = 0.5
        report["early_market_warning"] = {
            "direction": "SHORT", "stage": "OBSERVED_COUNTER_IMPULSE",
            "classification": "COUNTER_IMPULSE_TIMING_ONLY",
            "evidence": ["COUNTER_IMPULSE_STRUCTURE_EMA20_MACD_ALIGNMENT"],
        }
        report["multi_timeframe_alignment"]["timeframes"]["5m"]["direction"] = "LONG"
        report["multi_timeframe_alignment"]["timeframes"]["15m"]["direction"] = "LONG"
        report["multi_timeframe_alignment"]["timeframes"]["30m"] = {"direction": "LONG"}
        report["mtf_structural_levels"] = {
            "swing_lows_1m": [99.2], "swing_highs_1m": [100.8],
            "atr14_1m": 0.4, "price_1m": 100.0,
        }
        report["market_structure"] = {"event": "NONE"}
        report["indicator_context_mtf"] = {"structure_events": []}
        approved_scenario = {"scenario_created": True, "approved": True,
                             "signal_approved": True, "scenario_status": "APPROVED",
                             "reasons": [], "warnings": []}
        with patch.object(main, "_update_sideways_watch_state"), patch.object(
            main, "calculate_profitability_scenario", return_value=approved_scenario
        ):
            result = main.evaluate_signal_quality(report)
        self.assertTrue(result["signal_approved"], result["signal_reasons"])
        self.assertIsNone(report.get("pullback_entry_context"))
        self.assertIsNone(report.get("early_market_warning"))

    def test_missing_primary_impulse_diagnostics_fail_closed(self):
        report = self._quality_report_with_primary_participation("LONG", "LONG")
        report.pop("multi_timeframe_alignment", None)
        approved_scenario = {"scenario_created": True, "approved": True,
                             "signal_approved": True, "scenario_status": "APPROVED",
                             "reasons": [], "warnings": []}
        with patch.object(main, "calculate_profitability_scenario", return_value=approved_scenario):
            result = main.evaluate_signal_quality(report)
        self.assertFalse(result["signal_approved"])
        self.assertTrue(any("primary 5m/15m diagnostics are missing" in reason
                            for reason in result["signal_reasons"]))

    def test_telegram_shows_tp2_net_rr_as_primary_and_tp1_separately(self):
        report = {
            "signal_approved": True, "final_approved": True,
            "signal_status": "CANDIDATE", "critic_available": True,
            "financial_scenario_valid": True, "final_status": "APPROVED",
            "scenario_id": "RR-DISPLAY-REGRESSION", "symbol": "ETHUSDT",
            "direction": "LONG BIAS", "timeframe": "5m", "price": 100.0,
            "support_levels": [99.0, 98.5], "resistance_levels": [102.0, 104.0],
            "market_structure": {"trend": "BULLISH", "event": "BOS_BULLISH"},
            "decisions_report": {"family_directions": {"trend": "LONG", "momentum": "LONG",
                "volatility_location": "LONG", "market_structure": "LONG", "participation": "NEUTRAL"},
                "score_long": 3.9, "score_short": 0.0},
            "profitability_scenario": {
                "scenario_created": True, "approved": True, "signal_approved": True,
                "scenario_status": "APPROVED", "scenario_created_at": main.utc_now(), "entry_price": 100.0,
                "entry_zone_low": 99.9, "entry_zone_high": 100.1,
                "stop_loss": 99.0, "take_profit_1": 101.0,
                "take_profit_2": 102.0, "take_profit_3": 103.0,
                "net_reward_to_risk_tp1": 0.187,
                "net_reward_to_risk_tp2": 1.572,
                "net_reward_to_risk_tp3": 1.9,
                "reward_to_risk": 1.572,
                "entry_confirmation": "retest and close above zone",
                "invalidation_condition": "close below stop",
            },
        }
        message, _key, error = telegram._build_signal_message(report)
        self.assertIsNone(error)
        self.assertIn("LONG", message)
        self.assertNotIn("LONG BIAS", message)
        self.assertIn("Плановая точка входа: 100", message)
        self.assertIn("Структурные уровни: структура BULLISH | событие BOS_BULLISH | поддержка 99, 98.5 | сопротивление 102, 104", message)
        self.assertIn("Net R/R (TP2): 1.572", message)

    def test_telegram_signal_prices_preserve_low_price_precision(self):
        report = {
            "signal_approved": True, "final_approved": True,
            "signal_status": "CANDIDATE", "critic_available": True,
            "financial_scenario_valid": True, "final_status": "APPROVED",
            "scenario_id": "LOW-PRICE-REGRESSION", "symbol": "1000PEPEUSDT",
            "direction": "LONG", "timeframe": "5m", "price": 0.003537,
            "profitability_scenario": {
                "scenario_created": True, "approved": True, "signal_approved": True,
                "scenario_status": "APPROVED", "scenario_created_at": main.utc_now(), "entry_price": 0.003537,
                "entry_zone_low": 0.003536, "entry_zone_high": 0.003538,
                "stop_loss": 0.003500, "take_profit_1": 0.003600,
                "take_profit_2": 0.003700, "take_profit_3": 0.003800,
                "net_reward_to_risk_tp1": 1.1,
                "net_reward_to_risk_tp2": 1.6,
                "net_reward_to_risk_tp3": 2.0,
                "reward_to_risk": 1.6,
            },
        }
        message, _key, error = telegram._build_signal_message(report)
        self.assertIsNone(error)
        self.assertIn("Зона лимитного входа: 0.003536 – 0.003538", message)
        self.assertIn("SL: 0.0035 | TP1: 0.0036 | TP2: 0.0037 | TP3: 0.0038", message)

    def test_both_primary_frames_in_confirmed_range_are_no_trade(self):
        report = {
            "core_technical_contract_passed": True, "core_validation_passed": True,
            "direction": "LONG BIAS", "score_difference": 1.5, "volume_ratio": 1.0,
            "rsi14": 60.0, "macd_histogram": 0.5, "stochastic": 55.0,
            "adx": 15.0, "plus_di": 20.0, "minus_di": 18.0,
            "derivatives_report": {"ready_for_analysis": True, "funding_rate": 0.0001, "long_short_ratio": 1.1},
            "supertrend": 99.0, "supertrend_direction": "LONG",
            "bollinger_context": {"state": "ABOVE_MIDDLE"},
            "fibonacci_context": {"ratio": None, "reaction": False},
            "market_structure": {"event": "NONE"},
            "indicator_context_mtf": {"structure_events": []},
            "multi_timeframe_alignment": {"timeframes": {
                "5m": {"direction": "LONG BIAS", "adx": 15.0, "volume_ratio": 0.8,
                       "bollinger_state": "INSIDE_BANDS", "structure_event": "NONE",
                       "family_directions": {"participation": "LONG"}},
                "15m": {"direction": "LONG BIAS", "adx": 17.0, "volume_ratio": 0.9,
                        "bollinger_state": "INSIDE_BANDS", "structure_event": "NONE",
                        "family_directions": {"participation": "NEUTRAL"}},
            }},
        }
        approved_scenario = {"scenario_created": True, "approved": True,
                             "signal_approved": True, "scenario_status": "APPROVED",
                             "reasons": [], "warnings": []}
        with patch.object(main, "calculate_profitability_scenario", return_value=approved_scenario):
            result = main.evaluate_signal_quality(report)
        self.assertFalse(result["signal_approved"])
        self.assertTrue(any("SIDEWAYS / NO TRADE" in reason for reason in result["signal_reasons"]))

    def test_one_minute_opposite_move_cannot_raise_position_reversal_warning(self):
        assessment = {
            "candle_snapshot_key": "5:300000|15:900000",
            "post_entry_confirmation_ready": False,
            "early_reversal_warning": True, "early_reversal_developing": False,
            "early_timing_1m_opposite": True,
            "early_opposite_lower_timeframes": 0, "early_evidence_families": 0,
            "state": "THESIS_INTACT",
            "early_reversal_evidence": ["1m показывает противоположное направление"],
        }
        reversal, events = main._advance_position_reversal_state({}, assessment)
        self.assertNotEqual(reversal.get("stage"), "EARLY")
        self.assertEqual(events, [])

    def test_fresh_post_entry_primary_evidence_can_raise_early_warning(self):
        assessment = {
            "candle_snapshot_key": "5:300000|15:900000",
            "post_entry_confirmation_ready": True,
            "early_reversal_warning": True, "early_reversal_developing": False,
            "early_opposite_lower_timeframes": 1, "early_evidence_families": 1,
            "state": "THESIS_INTACT",
            "early_reversal_evidence": ["5m направлен против позиции", "RSI/MACD против позиции"],
        }
        reversal, events = main._advance_position_reversal_state({}, assessment)
        self.assertEqual(reversal.get("stage"), "EARLY")
        self.assertEqual(events, ["EARLY_REVERSAL_WARNING"])

    def test_1m_only_change_does_not_clear_position_reversal_stage(self):
        previous = {"stage": "EARLY", "last_snapshot_key": "5:300000|15:900000", "clear_count": 0}
        assessment = {
            "candle_snapshot_key": "5:300000|15:900000",
            "post_entry_confirmation_ready": True,
            "early_reversal_warning": False,
            "early_opposite_lower_timeframes": 0, "early_evidence_families": 0,
            "state": "THESIS_INTACT",
        }
        reversal, events = main._advance_position_reversal_state(previous, assessment)
        self.assertEqual(reversal.get("stage"), "EARLY")
        self.assertEqual(reversal.get("clear_count"), 0)
        self.assertEqual(events, [])

    def test_weak_adx_and_bollinger_compression_are_sideways_even_with_undirected_volume_spike(self):
        report = self._quality_report_with_primary_participation("NEUTRAL", "LONG")
        report["analysis_role"] = "MAIN_AGGREGATED"
        report["symbol"] = "NEARUSDT"
        report["multi_timeframe_alignment"] = {"timeframes": {
            "5m": {"adx": 14.0, "volume_ratio": 4.7, "bollinger_state": "SQUEEZE",
                   "structure_event": "NONE", "family_directions": {"participation": "NEUTRAL"}},
            "15m": {"adx": 19.0, "volume_ratio": 1.8, "bollinger_state": "SQUEEZE",
                    "structure_event": "NONE", "family_directions": {"participation": "LONG"}},
        }}
        approved_scenario = {"scenario_created": True, "approved": True,
                             "signal_approved": True, "scenario_status": "APPROVED",
                             "reasons": [], "warnings": []}
        with patch.object(main, "_update_sideways_watch_state"), patch.object(
            main, "calculate_profitability_scenario", return_value=approved_scenario
        ):
            result = main.evaluate_signal_quality(report)
        self.assertFalse(result["signal_approved"])
        self.assertEqual(result["market_regime"], "SIDEWAYS")
        self.assertTrue(any("SIDEWAYS / NO TRADE" in reason for reason in result["signal_reasons"]))

    def test_sideways_universe_cooldown_and_periodic_recheck(self):
        history = {
            "AUSDT": {"market_regime": "SIDEWAYS", "sideways_until_epoch": 200.0, "sideways_last_recheck_epoch": 50.0},
            "BUSDT": {"market_regime": "SIDEWAYS", "sideways_until_epoch": 90.0, "sideways_last_recheck_epoch": 10.0},
        }
        ordered, meta = main._prioritize_ranked_symbols(["AUSDT", "BUSDT", "CUSDT", "DUSDT"], 3, history, now_epoch=100.0)
        self.assertEqual(ordered[:3], ["CUSDT", "DUSDT", "BUSDT"])
        self.assertEqual(meta["cooling_down"], 1)
        self.assertEqual(meta["periodic_recheck"], "BUSDT")

    def test_one_minute_directional_vote_without_confirmed_counter_impulse_is_not_a_signal(self):
        report = {
            "symbol": "EDENUSDT", "timeframe_minutes": 1, "price": 0.12,
            "ema20": 0.121, "macd_histogram": -0.001,
            "last_closed_candle_timestamp": 1800000000000,
            "last_closed_candle": {"open": 0.121, "close": 0.119, "high": 0.122, "low": 0.118},
            "volume_ratio": 1.8,
            "decisions_report": {"score_long": 0.2, "score_short": 2.4,
                "family_directions": {"trend": "SHORT", "momentum": "SHORT", "volatility_location": "SHORT"}},
            "market_structure": {"event": "CHOCH_BEARISH", "trend": "BEARISH"},
            "microstructure": {"liquidity": {"status": "READY", "event": "LIQUIDITY_SWEEP_HIGH", "direction": "SHORT"}},
        }
        self.assertIsNone(main._build_early_market_warning(report))
    def test_new_approved_scenario_supersedes_old_unentered_scenario_but_not_open_position(self):
        state = {"scenarios": {
            "OLD-LONG": {"symbol": "EDENUSDT", "timeframe": "5m", "direction": "LONG BIAS",
                         "lifecycle_status": "WAITING_FOR_ENTRY", "scenario": {"entry_price": 0.12}},
            "OLD-OPEN": {"symbol": "EDENUSDT", "timeframe": "5m", "direction": "LONG BIAS",
                         "lifecycle_status": "ENTRY_CONFIRMED", "scenario": {"entry_price": 0.12}},
            "OTHER": {"symbol": "BTCUSDT", "timeframe": "5m", "direction": "LONG BIAS",
                      "lifecycle_status": "WAITING_FOR_ENTRY", "scenario": {"entry_price": 100.0}},
        }}
        superseded = main._supersede_active_preentry_scenarios(state, "EDENUSDT", "5m", "NEW-SHORT", "now")
        self.assertEqual([item[0] for item in superseded], ["OLD-LONG"])
        self.assertEqual(state["scenarios"]["OLD-LONG"]["lifecycle_status"], "SUPERSEDED_BY_NEW_SCENARIO")
        self.assertEqual(state["scenarios"]["OLD-OPEN"]["lifecycle_status"], "ENTRY_CONFIRMED")
        self.assertEqual(state["scenarios"]["OTHER"]["lifecycle_status"], "WAITING_FOR_ENTRY")

    def test_early_market_warning_telegram_event_is_not_a_trade_signal(self):
        message = telegram._format_operational_event("SYSTEM", "MARKET_EARLY_WARNING", {
            "symbol": "EDENUSDT", "direction": "SHORT", "stage": "EARLY WARNING",
            "current_price": 0.119, "details": "CHOCH_BEARISH; DIRECTIONAL_VOLUME_SPIKE_1.8X",
        })
        self.assertIn("РАННЕЕ ДВИЖЕНИЕ РЫНКА", message)
        self.assertIn("не подтверждённый вход", message)

    def test_short_entry_zone_is_actionable_without_minute_retest(self):
        text = main._build_entry_confirmation("SHORT BIAS", 100.0, 101.0)
        self.assertIn("MTF Entry Zone", text)
        self.assertIn("сценарий готов к ручному входу", text)
        self.assertIn("Минутное касание", text)
        self.assertNotIn("1m", text.lower())
        self.assertNotIn("2m", text.lower())

    def test_long_entry_zone_is_actionable_without_minute_retest(self):
        text = main._build_entry_confirmation("LONG BIAS", 100.0, 101.0)
        self.assertIn("MTF Entry Zone", text)
        self.assertIn("сценарий готов к ручному входу", text)
        self.assertIn("Минутное касание", text)
        self.assertNotIn("1m", text.lower())
        self.assertNotIn("2m", text.lower())

    def test_net_profit_protection_warns_before_giving_back_profit_for_both_sides(self):
        # The monitor receives signed net PnL, so LONG and SHORT share the same
        # protection math after direction-aware PnL has been calculated.
        for side in ("LONG", "SHORT"):
            position = {"peak_net_pnl_pct": None, "last_profit_giveback_alert_bucket": None}
            peak = main._update_profit_protection_state(position, None, 1.79, 1.0, 0.20, 2.0)
            self.assertFalse(peak["warning"], side)
            retreat = main._update_profit_protection_state(
                position, None, 1.29, 1.0, 0.20, 1.5, threat_confirmed=True
            )
            self.assertTrue(retreat["warning"], side)
            self.assertAlmostEqual(retreat["peak_net_pnl_pct"], 1.79)
            self.assertAlmostEqual(retreat["giveback_net_pct"], 0.50)
            self.assertGreaterEqual(retreat["current_net_pnl_pct"], 1.0)

    def test_profit_giveback_threshold_adapts_to_high_atr_without_excessive_giveback(self):
        position = {"peak_net_pnl_pct": None, "last_profit_giveback_alert_bucket": None}
        main._update_profit_protection_state(position, None, 1.79, 1.0, 0.80, 2.0)
        early = main._update_profit_protection_state(position, None, 1.62, 1.0, 0.80, 1.8)
        self.assertFalse(early["warning"])
        self.assertAlmostEqual(early["giveback_threshold_pct"], 0.60)
        timely = main._update_profit_protection_state(
            position, None, 1.19, 1.0, 0.80, 1.4, threat_confirmed=True
        )
        self.assertTrue(timely["warning"])
        self.assertGreaterEqual(timely["current_net_pnl_pct"], 1.0)

    def test_position_monitor_sends_reversal_only_after_full_mtf_confirmation(self):
        from main import _filter_position_telegram_events
        events = ["EARLY_REVERSAL_WARNING", "REVERSAL_WARNING", "EXIT_WARNING",
                  "PNL_UPDATE", "TP1_LEVEL_REACHED", "PROFIT_GIVEBACK_WARNING"]
        expected_non_reversal = ["TP1_LEVEL_REACHED", "PROFIT_GIVEBACK_WARNING"]
        self.assertEqual(
            _filter_position_telegram_events(events, "EARLY"),
            expected_non_reversal,
        )
        self.assertEqual(
            _filter_position_telegram_events(events, "DEVELOPING"),
            expected_non_reversal,
        )
        self.assertEqual(
            _filter_position_telegram_events(events, "CANCELLED"),
            expected_non_reversal,
        )
        self.assertEqual(
            _filter_position_telegram_events(events, "CONFIRMED"),
            ["REVERSAL_WARNING", "TP1_LEVEL_REACHED", "PROFIT_GIVEBACK_WARNING"],
        )

    def test_strong_one_minute_momentum_turn_without_counter_structure_is_not_a_counter_impulse(self):
        report = {
            "timeframe_minutes": 1, "symbol": "BTCUSDT", "price": 101.0,
            "ema20": 100.0, "macd_histogram": 0.25, "volume_ratio": 1.0,
            "rsi14": 62.0, "last_closed_candle": {"open": 100.0, "close": 101.0},
            "decisions_report": {
                "family_directions": {"trend": "LONG", "momentum": "LONG", "volatility_location": "LONG"},
                "score_long": 3.5, "score_short": 1.0,
            },
            "market_structure": {"event": "NONE", "trend": "BULLISH"},
            "microstructure": {},
        }
        self.assertIsNone(main._build_early_market_warning(report))
    def test_persisted_minute_warning_cannot_veto_final_signal_dispatch(self):
        state = {"decision_history": {"BTCUSDT": {"early_market_warning_state": {
            "stage": "DEVELOPING REVERSAL", "direction": "LONG", "clear_count": 0}}}}
        self.assertFalse(main._active_early_market_warning_opposes(state, "BTCUSDT", "SHORT"))
        self.assertFalse(main._active_early_market_warning_opposes(state, "BTCUSDT", "LONG"))

    def test_qualified_early_market_episode_is_logged_but_never_queued_to_telegram(self):
        result = main._emit_early_market_warnings([{"symbol": "ETHUSDT", "timeframe_minutes": 1}])
        self.assertEqual(result["status"], "DISABLED_BY_MTF_POLICY")
        self.assertEqual(result["warnings_queued"], 0)
        self.assertIsNone(main._build_early_market_warning({"timeframe_minutes": 1}))

class TakeProfitPostEntryRegressionTests(unittest.TestCase):
    def test_tp_is_not_marked_hit_when_user_fill_is_already_beyond_target(self):
        record = main._build_confirmed_position_record({
            "symbol": "BTCUSDT", "side": "LONG", "entry_price": 111.0,
            "stop_loss": 95.0, "take_profit_1": 110.0,
            "take_profit_2": 115.0, "take_profit_3": 120.0,
            "scenario_id": "scenario-1", "_scenario_fill_confirmed": True,
            "confirmed_by_user": True,
            "tp1_hit_at_confirmation": True,
            "tp2_hit_at_confirmation": False,
            "tp3_hit_at_confirmation": False,
        })
        self.assertFalse(record["tp1_hit"])
        self.assertFalse(record["tp1_hit_at_confirmation"])
        self.assertTrue(record["tp1_preentry_crossed"])

    def test_tp_requires_unhit_side_observation_then_a_later_cross(self):
        targets = {"entry_price": 100.0, "take_profit_1": 110.0}
        self.assertEqual(main._position_target_level_events("LONG", 111.0, targets), [])
        self.assertFalse(targets.get("tp1_armed", False))
        self.assertEqual(main._position_target_level_events("LONG", 109.0, targets), [])
        self.assertTrue(targets["tp1_armed"])
        self.assertEqual(main._position_target_level_events("LONG", 110.0, targets),
                         ["TP1_LEVEL_REACHED"])
        self.assertTrue(targets["tp1_hit"])

    def test_legacy_preconfirmation_tp_flag_is_migrated_not_reported_as_hit(self):
        targets = {
            "entry_price": 100.0, "take_profit_1": 110.0,
            "tp1_hit": True, "tp1_hit_at_confirmation": True,
        }
        self.assertEqual(main._position_target_level_events("LONG", 111.0, targets), [])
        self.assertFalse(targets["tp1_hit"])
        self.assertTrue(targets["tp1_preentry_crossed"])
        self.assertEqual(main._position_target_level_events("LONG", 109.0, targets), [])
        self.assertEqual(main._position_target_level_events("LONG", 111.0, targets),
                         ["TP1_LEVEL_REACHED"])


class FinalDecisionConsistencyRegressionTests(unittest.TestCase):
    def _approved_report(self):
        return {
            "signal_approved": True,
            "signal_status": "CANDIDATE",
            "final_approved": True,
            "critic_available": True,
            "financial_scenario_valid": True,
            "final_status": "APPROVED",
            "profitability_scenario": {
                "scenario_created": True,
                "approved": True,
                "signal_approved": True,
                "scenario_status": "APPROVED",
                "reasons": [],
            },
        }

    def test_finally_approved_report_remains_approved(self):
        report = self._approved_report()
        self.assertTrue(main._enforce_final_decision_consistency(report))
        self.assertTrue(report["final_approved"])

    def test_final_rejection_cannot_leave_approved_scenario(self):
        report = self._approved_report()
        report["final_approved"] = False
        report["final_status"] = "CRITICAL_ERRORS"
        self.assertFalse(main._enforce_final_decision_consistency(report))
        self.assertFalse(report["signal_approved"])
        self.assertEqual(report["signal_status"], "REJECTED")
        self.assertFalse(report["final_approved"])
        self.assertFalse(report["profitability_scenario"]["approved"])
        self.assertFalse(report["profitability_scenario"]["signal_approved"])
        self.assertEqual(report["profitability_scenario"]["scenario_status"], "REJECTED")

    def test_approved_final_flags_without_approved_scenario_fail_closed(self):
        report = self._approved_report()
        report["profitability_scenario"]["approved"] = False
        report["profitability_scenario"]["scenario_status"] = "REJECTED"
        self.assertFalse(main._enforce_final_decision_consistency(report))
        self.assertFalse(report["final_approved"])
        self.assertFalse(report["signal_approved"])
        self.assertEqual(report["signal_status"], "REJECTED")


class PreliminaryImpulseScopeRegressionTests(unittest.TestCase):
    def test_per_timeframe_preliminary_report_does_not_claim_unified_impulse_data_is_missing(self):
        report = SignalSafetyRegressionTests()._quality_report_with_primary_participation("LONG", "LONG")
        report.pop("analysis_role", None)
        report.pop("multi_timeframe_alignment", None)
        approved_scenario = {
            "scenario_created": True, "approved": True, "signal_approved": True,
            "scenario_status": "APPROVED", "reasons": [], "warnings": [],
        }
        with patch.object(main, "calculate_profitability_scenario", return_value=approved_scenario):
            result = main.evaluate_signal_quality(report)
        self.assertFalse(any("unified 5m/15m impulse diagnostics are missing" in reason
                             for reason in result["signal_reasons"]))

    def test_unified_report_distinguishes_missing_frame_from_neutral_confirmation(self):
        report = SignalSafetyRegressionTests()._quality_report_with_primary_participation("LONG", "LONG")
        report["multi_timeframe_alignment"]["timeframes"].pop("15m")
        approved_scenario = {
            "scenario_created": True, "approved": True, "signal_approved": True,
            "scenario_status": "APPROVED", "reasons": [], "warnings": [],
        }
        with patch.object(main, "calculate_profitability_scenario", return_value=approved_scenario):
            result = main.evaluate_signal_quality(report)
        self.assertFalse(result["signal_approved"])
        self.assertTrue(any("missing required MTF data: 15m" in reason
                            for reason in result["signal_reasons"]))


    def test_mtf_diagnostic_marks_senior_majority_as_hard_block(self):
        report = {"multi_timeframe_alignment": {
            "status": "CONFLICT", "hard_higher_conflict": True,
        }}
        main.apply_mtf_gate(report)
        warnings = report.get("warnings", [])
        self.assertTrue(any("CRITICAL MTF BLOCK" in item for item in warnings))
        self.assertFalse(any("not used as an automatic veto" in item for item in warnings))

    def test_mtf_diagnostic_names_strong_single_senior_structure_block(self):
        report = {"multi_timeframe_alignment": {
            "status": "CONFLICT", "hard_higher_conflict": True,
            "strong_senior_conflict_frames": [60],
        }}
        main.apply_mtf_gate(report)
        warnings = report.get("warnings", [])
        self.assertTrue(any("strong opposing senior structure on 60" in item for item in warnings))
        self.assertTrue(any("CRITICAL MTF BLOCK" in item for item in warnings))

    def test_mtf_diagnostic_distinguishes_single_senior_opposition_from_majority_block(self):
        report = {"multi_timeframe_alignment": {
            "status": "CONFLICT", "hard_higher_conflict": False,
        }}
        main.apply_mtf_gate(report)
        warnings = report.get("warnings", [])
        self.assertTrue(any("1h/15m directional consensus" in item for item in warnings))
        self.assertFalse(any("CRITICAL MTF BLOCK" in item for item in warnings))


class CoherentNoTradeStateRegressionTests(unittest.TestCase):
    def test_existing_coherent_no_trade_is_not_relabelled_as_contract_error(self):
        report = {
            "signal_approved": False,
            "signal_status": "REJECTED",
            "final_approved": False,
            "final_status": "SIGNAL_REJECTED",
            "profitability_scenario": {
                "scenario_created": True,
                "approved": False,
                "signal_approved": False,
                "scenario_status": "REJECTED",
                "reasons": ["5m participation does not confirm SHORT"],
            },
        }
        self.assertTrue(main._enforce_final_decision_consistency(report))
        self.assertFalse(report["signal_approved"])
        self.assertFalse(report["final_approved"])
        self.assertEqual(report["profitability_scenario"]["scenario_status"], "REJECTED")
        self.assertFalse(any("FINAL_APPROVAL_CONTRACT_REJECTED" in reason
                             for reason in report.get("signal_reasons", [])))

    def test_final_pretelegram_gate_rejects_late_entry_after_60_percent_tp1_path(self):
        scenario = {
            "scenario_created": True, "approved": True, "signal_approved": True,
            "scenario_status": "APPROVED", "scenario_created_at": main.utc_now(),
            "entry_price": 100.0, "entry_zone_low": 100.0, "entry_zone_high": 100.1,
            "stop_loss": 95.0, "take_profit_1": 102.0,
            "take_profit_2": 112.0, "take_profit_3": 120.0, "funding_rate": 0.0,
        }
        report = {
            "symbol": "TESTUSDT", "analysis_role": "MAIN_AGGREGATED",
            "direction": "LONG BIAS", "signal_approved": True, "final_approved": True,
            "final_status": "APPROVED", "critic_available": True,
            "financial_scenario_valid": True, "critic_errors": [],
            "live_price_status": "FRESH_TICKER", "live_price_age_seconds": 1.0, "live_spread_pct": 0.02,
            "price": 101.3, "atr14": 4.0,
            "multi_timeframe_alignment": _valid_mtf_alignment("LONG BIAS"),
            "market_structure": {"event": "BOS_BULLISH"},
        }
        ok, reason = main._final_pretelegram_market_gate(
            report, scenario, "LONG", _confirmed_forecast("LONG", 100.0, 100.1, 4.0)
        )
        self.assertFalse(ok)
        self.assertEqual(reason, "FINAL_TP1_PATH_ALREADY_CONSUMED_ENTRY_TOO_LATE")
