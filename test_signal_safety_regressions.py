import unittest
import main
import telegram
from unittest.mock import patch

class SignalSafetyRegressionTests(unittest.TestCase):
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

    def test_daily_context_cannot_change_scalp_direction_or_family_votes(self):
        family_names = ("trend", "momentum", "volatility_location", "market_structure", "participation")
        frames = {}
        for tf in (1, 5, 15, 30, 60, 120, 240):
            frames[tf] = {
                "decisions_report": {
                    "score_long": 2.0, "score_short": 0.0, "status": "PRELIMINARY_SIGNAL",
                    "family_directions": {name: "LONG" for name in family_names},
                },
                "market_structure": {"event": "BOS_BULLISH"},
            }
        intraday_only = main._evaluate_mtf_family_consensus(frames)
        frames[1440] = {
            "decisions_report": {
                "score_long": 0.0, "score_short": 1000.0, "status": "PRELIMINARY_SIGNAL",
                "family_directions": {name: "SHORT" for name in family_names},
            },
            "market_structure": {"event": "CHOCH_BEARISH"},
        }
        with_daily = main._evaluate_mtf_family_consensus(frames)
        self.assertEqual(intraday_only["direction"], "LONG")
        self.assertEqual(with_daily["direction"], "LONG")
        self.assertEqual(intraday_only["family_long_votes"], with_daily["family_long_votes"])
        self.assertEqual(with_daily["daily_context_direction"], "SHORT")

    def _quality_report_with_primary_participation(self, five_minute, fifteen_minute):
        return {
            "core_technical_contract_passed": True,
            "core_validation_passed": True,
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
                "5m": {"family_directions": {"participation": five_minute}},
                "15m": {"family_directions": {"participation": fifteen_minute}},
            }},
        }

    def test_opposite_early_market_warning_blocks_new_signal(self):
        report = self._quality_report_with_primary_participation("LONG", "LONG")
        report["early_market_warning"] = {
            "direction": "SHORT", "stage": "DEVELOPING REVERSAL",
        }
        approved_scenario = {"scenario_created": True, "approved": True,
                             "signal_approved": True, "scenario_status": "APPROVED",
                             "reasons": [], "warnings": []}
        with patch.object(main, "calculate_profitability_scenario", return_value=approved_scenario):
            result = main.evaluate_signal_quality(report)
        self.assertFalse(result["signal_approved"])
        self.assertTrue(any("ПРОТИВОПОЛОЖНОЕ ДВИЖЕНИЕ НА 1m" in reason
                            for reason in result["signal_reasons"]))

    def test_primary_participation_opposing_candidate_blocks_signal(self):
        report = self._quality_report_with_primary_participation("SHORT", "NEUTRAL")
        approved_scenario = {"scenario_created": True, "approved": True,
                             "signal_approved": True, "scenario_status": "APPROVED",
                             "reasons": [], "warnings": []}
        with patch.object(main, "calculate_profitability_scenario", return_value=approved_scenario):
            result = main.evaluate_signal_quality(report)
        self.assertFalse(result["signal_approved"])
        self.assertTrue(any("Participation conflict on primary 5m/15m" in reason
                            for reason in result["signal_reasons"]))

    def test_neutral_primary_participation_only_adds_warning_after_mtf_gate(self):
        report = self._quality_report_with_primary_participation("NEUTRAL", "NEUTRAL")
        approved_scenario = {"scenario_created": True, "approved": True,
                             "signal_approved": True, "scenario_status": "APPROVED",
                             "reasons": [], "warnings": []}
        with patch.object(main, "calculate_profitability_scenario", return_value=approved_scenario):
            result = main.evaluate_signal_quality(report)
        self.assertTrue(result["signal_approved"], result["signal_reasons"])
        self.assertTrue(any("participation is not independently confirmed" in warning
                            for warning in result["signal_warnings"]))

    def test_one_aligned_primary_participation_vote_allows_signal(self):
        report = self._quality_report_with_primary_participation("NEUTRAL", "LONG")
        approved_scenario = {"scenario_created": True, "approved": True,
                             "signal_approved": True, "scenario_status": "APPROVED",
                             "reasons": [], "warnings": []}
        with patch.object(main, "calculate_profitability_scenario", return_value=approved_scenario):
            result = main.evaluate_signal_quality(report)
        self.assertTrue(result["signal_approved"], result["signal_reasons"])

    def test_telegram_shows_tp2_net_rr_as_primary_and_tp1_separately(self):
        report = {
            "signal_approved": True, "final_approved": True,
            "signal_status": "CANDIDATE", "critic_available": True,
            "financial_scenario_valid": True, "final_status": "APPROVED",
            "scenario_id": "RR-DISPLAY-REGRESSION", "symbol": "ETHUSDT",
            "direction": "LONG BIAS", "timeframe": "5m", "price": 100.0,
            "decisions_report": {"family_directions": {"trend": "LONG", "momentum": "LONG",
                "volatility_location": "LONG", "market_structure": "LONG", "participation": "NEUTRAL"},
                "score_long": 3.9, "score_short": 0.0},
            "profitability_scenario": {
                "scenario_created": True, "approved": True, "signal_approved": True,
                "scenario_status": "APPROVED", "entry_price": 100.0,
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
        self.assertIn("Net R/R (TP2): 1.572", message)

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

    def test_one_minute_market_event_is_reported_without_waiting_for_primary_timeframes(self):
        report = {
            "symbol": "EDENUSDT", "timeframe_minutes": 1, "price": 0.12,
            "last_closed_candle_timestamp": 1800000000000,
            "last_closed_candle": {"open": 0.121, "close": 0.119, "high": 0.122, "low": 0.118},
            "volume_ratio": 1.8,
            "decisions_report": {"score_long": 0.2, "score_short": 2.4,
                "family_directions": {"trend": "SHORT", "momentum": "SHORT",
                                       "volatility_location": "SHORT", "market_structure": "NEUTRAL",
                                       "participation": "NEUTRAL"}},
            "market_structure": {"event": "CHOCH_BEARISH", "direction": "SHORT"},
            "microstructure": {"liquidity": {"status": "READY", "event": "LIQUIDITY_SWEEP_HIGH", "direction": "SHORT"},
                               "keltner": {"status": "READY", "direction": "NEUTRAL", "expanding": False}},
        }
        event = main._build_early_market_warning(report)
        self.assertIsNotNone(event)
        self.assertEqual(event["direction"], "SHORT")
        self.assertEqual(event["stage"], "DEVELOPING REVERSAL")
        state, notification = main._advance_early_market_warning_state({}, event, report["last_closed_candle_timestamp"])
        self.assertIsNotNone(notification)
        same = dict(report); same["last_closed_candle_timestamp"] += 60000
        state, notification = main._advance_early_market_warning_state(state, event, same["last_closed_candle_timestamp"])
        self.assertIsNone(notification)
        state, notification = main._advance_early_market_warning_state(state, None, same["last_closed_candle_timestamp"] + 60000)
        self.assertIsNone(notification)
        state, notification = main._advance_early_market_warning_state(state, None, same["last_closed_candle_timestamp"] + 120000)
        self.assertEqual(state.get("stage"), "IDLE")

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

    def test_short_confirmation_requires_zone_retest_before_breakdown(self):
        text = main._build_entry_confirmation("SHORT BIAS", 100.0, 101.0)
        self.assertIn("сначала цена должна вернуться", text)
        self.assertIn("ниже 100", text)
        self.assertIn("без предварительного теста зоны не считается подтверждением", text)

    def test_long_confirmation_requires_zone_retest_before_breakout(self):
        text = main._build_entry_confirmation("LONG BIAS", 100.0, 101.0)
        self.assertIn("сначала цена должна вернуться", text)
        self.assertIn("выше 101", text)
        self.assertIn("без предварительного теста зоны не считается подтверждением", text)
 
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

    def test_position_monitor_delivers_early_developing_and_cancelled_reversal_events(self):
        from main import _filter_position_telegram_events
        events = ["EARLY_REVERSAL_WARNING", "REVERSAL_WARNING", "EXIT_WARNING",
                  "PNL_UPDATE", "TP1_LEVEL_REACHED", "PROFIT_GIVEBACK_WARNING"]
        self.assertEqual(
            _filter_position_telegram_events(events, "DEVELOPING"),
            ["EARLY_REVERSAL_WARNING", "REVERSAL_WARNING", "EXIT_WARNING",
             "TP1_LEVEL_REACHED", "PROFIT_GIVEBACK_WARNING"],
        )
        self.assertEqual(
            _filter_position_telegram_events(events, "CONFIRMED"),
            ["EARLY_REVERSAL_WARNING", "REVERSAL_WARNING", "EXIT_WARNING",
             "TP1_LEVEL_REACHED", "PROFIT_GIVEBACK_WARNING"],
        )

    def test_strong_one_minute_momentum_turn_is_detected_without_structure_event(self):
        report = {
            "timeframe_minutes": 1,
            "symbol": "BTCUSDT",
            "price": 101.0,
            "volume_ratio": 1.0,
            "rsi14": 62.0,
            "macd_histogram": 0.25,
            "last_closed_candle": {"open": 100.0, "close": 101.0},
            "decisions_report": {
                "family_directions": {
                    "trend": "LONG", "momentum": "LONG", "volatility_location": "LONG",
                    "market_structure": "NEUTRAL", "participation": "NEUTRAL",
                },
                "score_long": 3.5, "score_short": 1.0,
            },
            "market_structure": {"event": "NONE"},
            "microstructure": {},
        }
        event = main._build_early_market_warning(report)
        self.assertIsNotNone(event)
        self.assertEqual(event["direction"], "LONG")
        self.assertIn("THREE_FAMILY_MOMENTUM_CANDLE_CONFLUENCE", event["evidence"])

    def test_opposite_1m_warning_cancels_waiting_short_but_preserves_open_position(self):
        state = {"scenarios": {
            "SHORT-WAIT": {"symbol": "BTCUSDT", "direction": "SHORT BIAS", "lifecycle_status": "WAITING_FOR_ENTRY", "scenario": {"warnings": []}},
            "LONG-WAIT": {"symbol": "BTCUSDT", "direction": "LONG BIAS", "lifecycle_status": "ENTRY_ZONE_ACTIVE", "scenario": {"warnings": []}},
            "SHORT-OPEN": {"symbol": "BTCUSDT", "direction": "SHORT BIAS", "lifecycle_status": "ENTRY_CONFIRMED", "scenario": {"warnings": []}},
            "OTHER": {"symbol": "ETHUSDT", "direction": "SHORT BIAS", "lifecycle_status": "WAITING_FOR_ENTRY", "scenario": {"warnings": []}},
        }}}
        warning = {"direction": "LONG", "stage": "DEVELOPING REVERSAL"}
        invalidated = main._invalidate_conflicting_preentry_scenarios(state, "BTCUSDT", warning)
        self.assertEqual([x["scenario_id"] for x in invalidated], ["SHORT-WAIT"])
        self.assertEqual(state["scenarios"]["SHORT-WAIT"]["lifecycle_status"], "SCENARIO_CANCELLED")
        self.assertEqual(state["scenarios"]["LONG-WAIT"]["lifecycle_status"], "ENTRY_ZONE_ACTIVE")
        self.assertEqual(state["scenarios"]["SHORT-OPEN"]["lifecycle_status"], "ENTRY_CONFIRMED")
        self.assertEqual(state["scenarios"]["OTHER"]["lifecycle_status"], "WAITING_FOR_ENTRY")

    def test_cancelled_scenario_can_still_be_registered_for_real_position_monitoring(self):
        snapshot = {"signal_approved": True, "final_approved": True, "direction": "SHORT BIAS",
            "lifecycle_status": "SCENARIO_CANCELLED", "invalidation_reason": "Сценарий отменён из-за противоположного движения 1m.",
            "created_at": main.utc_now(), "scenario": {"scenario_created": True, "approved": True,
                "signal_approved": True, "scenario_status": "APPROVED", "entry_price": 100.0,
                "stop_loss": 101.0, "take_profit_1": 99.0}}
        preflight = main._scenario_entry_preflight_snapshot(snapshot)
        self.assertTrue(preflight["valid"])
        self.assertTrue(any("отменён" in x.lower() for x in preflight["warnings"]))

    def test_cancelled_scenario_telegram_message_says_do_not_open_old_card(self):
        message = telegram._format_operational_event("SCANNER", "SCENARIO_CANCELLED", {
            "scenario_id": "OLD-SHORT", "symbol": "BTCUSDT", "direction": "SHORT", "reason": "Opposite 1m warning"})
        self.assertIn("Сценарий отменён", message)
        self.assertIn("Не открывай новую сделку по старой карточке", message)
        self.assertIn("только для мониторинга", message)
    def test_preentry_opposite_1m_warning_rejects_short_before_final_validation(self):
        report = {"symbol": "BTCUSDT", "direction": "SHORT BIAS",
            "signal_approved": True, "signal_status": "CANDIDATE",
            "signal_reasons": [], "signal_warnings": [],
            "early_market_warning": {"direction": "LONG", "stage": "DEVELOPING REVERSAL",
                "signature": "LONG|THREE_FAMILY_MOMENTUM_CANDLE_CONFLUENCE"},
            "decisions_report": {"approved": True, "status": "PRELIMINARY_SIGNAL"},
            "profitability_scenario": {"scenario_created": True, "approved": True,
                "signal_approved": True, "scenario_status": "APPROVED", "reasons": []}}
        self.assertTrue(main.apply_preentry_early_market_veto(report))
        self.assertFalse(report["signal_approved"])
        self.assertEqual(report["signal_status"], "REJECTED")
        self.assertFalse(report["profitability_scenario"]["approved"])
        self.assertEqual(report["profitability_scenario"]["scenario_status"], "REJECTED")
        self.assertEqual(report["decisions_report"]["status"], "PRE_ENTRY_OPPOSITE_WARNING_VETO")
        self.assertTrue(report["pre_entry_reversal_veto"]["blocked"])
        self.assertTrue(any("NO TRADE" in x for x in report["signal_reasons"]))

    def test_preentry_same_direction_1m_warning_does_not_veto_candidate(self):
        report = {"direction": "LONG BIAS", "signal_approved": True,
            "signal_status": "CANDIDATE", "signal_reasons": [],
            "early_market_warning": {"direction": "LONG", "stage": "DEVELOPING REVERSAL"},
            "profitability_scenario": {"scenario_created": True, "approved": True,
                "signal_approved": True, "scenario_status": "APPROVED", "reasons": []}}
        self.assertFalse(main.apply_preentry_early_market_veto(report))
        self.assertTrue(report["signal_approved"])
        self.assertTrue(report["profitability_scenario"]["approved"])
    def test_active_opposite_early_warning_is_a_final_signal_dispatch_veto(self):
        state = {
            "decision_history": {
                "BTCUSDT": {
                    "early_market_warning_state": {
                        "stage": "DEVELOPING REVERSAL", "direction": "LONG",
                        "clear_count": 0,
                    }
                }
            }
        }
        self.assertTrue(main._active_early_market_warning_opposes(state, "BTCUSDT", "SHORT"))
        self.assertFalse(main._active_early_market_warning_opposes(state, "BTCUSDT", "LONG"))
        state["decision_history"]["BTCUSDT"]["early_market_warning_state"]["clear_count"] = 2
        self.assertFalse(main._active_early_market_warning_opposes(state, "BTCUSDT", "SHORT"))

if __name__ == "__main__":
    unittest.main()


class EarlyMarketTelegramRegressionTests(unittest.TestCase):
    def test_qualified_early_market_episode_is_queued_to_telegram(self):
        state = {"decision_history": {}, "alerted": {}}
        report = {
            "symbol": "ETHUSDT",
            "timeframe_minutes": 1,
            "last_closed_candle_timestamp": 1800000000000,
            "price": 2500.0,
        }
        event = {
            "symbol": "ETHUSDT", "direction": "LONG",
            "stage": "DEVELOPING REVERSAL",
            "signature": "LONG|CHOCH_BULLISH|DIRECTIONAL_VOLUME_SPIKE_2X",
            "families": ["trend", "momentum", "market_structure"],
            "evidence": ["CHOCH_BULLISH", "DIRECTIONAL_VOLUME_SPIKE_2X"],
            "current_price": 2500.0,
            "candle_timestamp": report["last_closed_candle_timestamp"],
        }
        with (
            patch.object(main, "_build_early_market_warning", return_value=event),
            patch.object(main, "_load_runtime_state", return_value=state),
            patch.object(main, "_save_runtime_state"),
            patch.object(main, "_append_market_audit_record", return_value=True),
            patch.object(main, "_queue_telegram_operational_event", return_value=True) as queue,
        ):
            result = main._emit_early_market_warnings([report])
        self.assertEqual(result["warnings_queued"], 1)
        self.assertFalse(result["telegram_suppressed"])
        self.assertEqual(queue.call_args.args[0:2], ("SYSTEM", "MARKET_EARLY_WARNING"))
        self.assertIn("ETHUSDT", queue.call_args.args[2]["symbol"])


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
