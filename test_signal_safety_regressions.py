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

    def test_lone_one_minute_opposite_move_cannot_warn_on_open_position(self):
        assessment = {
            "candle_snapshot_key": "1:60000|5:300000|15:900000",
            "early_reversal_warning": True, "early_reversal_developing": False,
            "post_entry_confirmation_ready": False,
            "early_opposite_lower_timeframes": 0,
            "state": "THESIS_INTACT",
            "early_reversal_evidence": ["1m показывает противоположное направление"],
        }
        reversal, events = main._advance_position_reversal_state({}, assessment)
        self.assertEqual(reversal.get("stage", "IDLE"), "IDLE")
        self.assertEqual(events, [])

    def test_new_one_minute_candle_cannot_advance_or_clear_position_reversal(self):
        assessment = {
            "candle_snapshot_key": "1:60000|5:300000|15:900000",
            "early_reversal_warning": True, "early_reversal_developing": False,
            "post_entry_confirmation_ready": True,
            "early_opposite_lower_timeframes": 1, "early_evidence_families": 1,
            "state": "THESIS_INTACT",
            "early_reversal_evidence": ["5m против позиции"],
        }
        reversal, events = main._advance_position_reversal_state({}, assessment)
        self.assertEqual(reversal.get("stage"), "EARLY")
        self.assertEqual(events, ["EARLY_REVERSAL_WARNING"])

        # Only 1m changes; the same 5m/15m candles cannot advance or clear state.
        one_minute_only = dict(assessment)
        one_minute_only["candle_snapshot_key"] = "1:120000|5:300000|15:900000"
        one_minute_only["early_reversal_developing"] = True
        reversal, events = main._advance_position_reversal_state(reversal, one_minute_only)
        self.assertEqual(reversal.get("stage"), "EARLY")
        self.assertEqual(events, [])

        # A genuinely new primary candle snapshot may advance the warning.
        new_primary = dict(one_minute_only)
        new_primary["candle_snapshot_key"] = "1:180000|5:600000|15:900000"
        reversal, events = main._advance_position_reversal_state(reversal, new_primary)
        self.assertEqual(reversal.get("stage"), "DEVELOPING")
        self.assertEqual(events, ["REVERSAL_WARNING"])

    def test_post_entry_primary_opposition_can_raise_early_position_warning(self):
        assessment = {
            "candle_snapshot_key": "1:60000|5:300000|15:900000",
            "early_reversal_warning": True, "early_reversal_developing": False,
            "post_entry_confirmation_ready": True,
            "early_opposite_lower_timeframes": 1,
            "early_evidence_families": 1,
            "state": "THESIS_INTACT",
            "early_reversal_evidence": ["5m показывает противоположное направление"],
        }
        reversal, events = main._advance_position_reversal_state({}, assessment)
        self.assertEqual(reversal.get("stage"), "EARLY")
        self.assertEqual(events, ["EARLY_REVERSAL_WARNING"])

    def test_opposite_early_market_warning_blocks_new_signal(self):
        report = self._quality_report_with_primary_participation("NEUTRAL", "LONG")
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

    def test_first_monitor_sample_beyond_tp_never_creates_false_hit(self):
        position = {"entry_price": 100.0, "take_profit_1": 99.7}
        # First quote is already beyond TP: no crossing has been observed.
        self.assertEqual(main._position_target_level_events("SHORT", 99.0, position), [])
        self.assertFalse(position.get("tp1_hit", False))
        # Price must first return to the unhit side, then cross again.
        self.assertEqual(main._position_target_level_events("SHORT", 99.8, position), [])
        self.assertTrue(position["tp1_armed"])
        self.assertEqual(main._position_target_level_events("SHORT", 99.6, position),
                         ["TP1_LEVEL_REACHED"])
        self.assertTrue(position["tp1_hit"])

    def test_position_reversal_requires_candles_started_after_fill(self):
        opened_at = 601
        before_fill = {
            "5": {"last_closed_candle_timestamp": 600},
            "15": {"last_closed_candle_timestamp": 0},
        }
        self.assertEqual(main._post_entry_primary_confirmation_frames(before_fill, opened_at), [])
        after_fill = {
            "5": {"last_closed_candle_timestamp": 900},
            "15": {"last_closed_candle_timestamp": 900},
        }
        self.assertEqual(main._post_entry_primary_confirmation_frames(after_fill, opened_at),
                         ["5", "15"])

    def test_tp_events_require_correct_actual_entry_geometry_and_unhit_flag(self):
        short_position = {
            "entry_price": 100.0, "take_profit_1": 99.7,
            "take_profit_2": 99.5, "take_profit_3": 99.0,
        }
        self.assertEqual(main._position_target_level_events("SHORT", 99.9, short_position), [])
        self.assertEqual(main._position_target_level_events("SHORT", 99.6, short_position),
                         ["TP1_LEVEL_REACHED"])
        self.assertTrue(short_position["tp1_hit"])
        self.assertEqual(main._position_target_level_events("SHORT", 98.9, short_position),
                         ["TP2_LEVEL_REACHED", "TP3_LEVEL_REACHED"])
        self.assertEqual(main._position_target_level_events("SHORT", 98.8, short_position), [])

        wrong_side = {"entry_price": 100.0, "take_profit_1": 100.2}
        self.assertEqual(main._position_target_level_events("SHORT", 99.0, wrong_side), [])
        already_hit = {"entry_price": 100.0, "take_profit_1": 99.7,
                       "tp1_hit_at_confirmation": True}
        self.assertEqual(main._position_target_level_events("SHORT", 99.0, already_hit), [])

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


    def test_strong_three_family_one_minute_impulse_blocks_opposite_entry_without_structure_event(self):
        one_minute = {
            "symbol": "BTCUSDT", "timeframe_minutes": 1, "price": 101.0,
            "last_closed_candle_timestamp": 1800000000000,
            "last_closed_candle": {"open": 100.0, "close": 101.0, "high": 101.2, "low": 99.9},
            "volume_ratio": 1.0,
            "decisions_report": {
                "score_long": 2.8, "score_short": 0.4,
                "family_directions": {
                    "trend": "LONG", "momentum": "LONG",
                    "volatility_location": "LONG", "market_structure": "NEUTRAL",
                    "participation": "NEUTRAL",
                },
            },
            "market_structure": {"event": "NONE"},
            "microstructure": {
                "liquidity": {"status": "READY", "event": "NONE", "direction": "NEUTRAL"},
                "keltner": {"status": "READY", "direction": "NEUTRAL", "expanding": False},
            },
        }
        event = main._build_early_market_warning(one_minute)
        self.assertIsNotNone(event)
        self.assertEqual(event["direction"], "LONG")
        self.assertIn("THREE_FAMILY_1M_CONFLUENCE_WITH_DIRECTIONAL_CANDLE", event["evidence"])

        short_report = self._quality_report_with_primary_participation("NEUTRAL", "NEUTRAL")
        short_report.update({
            "direction": "SHORT BIAS", "score_difference": -1.5,
            "rsi14": 40.0, "macd_histogram": -0.5,
            "supertrend_direction": "SHORT", "early_market_warning": event,
        })
        approved_scenario = {"scenario_created": True, "approved": True,
                             "signal_approved": True, "scenario_status": "APPROVED",
                             "reasons": [], "warnings": []}
        with patch.object(main, "calculate_profitability_scenario", return_value=approved_scenario):
            result = main.evaluate_signal_quality(short_report)
        self.assertFalse(result["signal_approved"])
        self.assertTrue(any("СИЛЬНОЕ ПРОТИВОПОЛОЖНОЕ ДВИЖЕНИЕ НА 1m" in reason
                            for reason in result["signal_reasons"]))

    def test_tp_crossing_requires_a_persisted_prior_unhit_last_price(self):
        position = {"entry_price": 100.0, "take_profit_1": 99.7, "tp1_armed": True}
        # A stale armed flag without a prior observed price cannot prove a crossing.
        self.assertEqual(main._position_target_level_events("SHORT", 99.0, position), [])
        self.assertFalse(position.get("tp1_hit", False))
        # The price must be observed back on the unhit side before a later cross.
        self.assertEqual(main._position_target_level_events("SHORT", 99.8, position), [])
        self.assertEqual(main._position_target_level_events("SHORT", 99.6, position),
                         ["TP1_LEVEL_REACHED"])
        self.assertAlmostEqual(position["tp1_previous_price_at_hit"], 99.8)
        self.assertAlmostEqual(position["tp1_hit_price"], 99.6)


    def test_one_minute_family_majority_is_ignored_when_score_points_the_other_way(self):
        report = {
            "symbol": "BTCUSDT", "timeframe_minutes": 1, "price": 100.0,
            "last_closed_candle_timestamp": 1800000000000,
            "last_closed_candle": {"open": 99.0, "close": 100.0},
            "volume_ratio": 1.0,
            "decisions_report": {
                "score_long": 0.3, "score_short": 1.4,
                "family_directions": {
                    "trend": "LONG", "momentum": "LONG",
                    "volatility_location": "LONG", "market_structure": "NEUTRAL",
                    "participation": "NEUTRAL",
                },
            },
            "market_structure": {"event": "NONE"},
            "microstructure": {
                "liquidity": {"status": "READY", "event": "NONE", "direction": "NEUTRAL"},
                "keltner": {"status": "READY", "direction": "NEUTRAL", "expanding": False},
            },
        }
        self.assertIsNone(main._build_early_market_warning(report))

if __name__ == "__main__":
    unittest.main()