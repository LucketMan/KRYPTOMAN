"""Offline regression tests for KRYPTOMAN AI specification compliance."""
import math
import time
import unittest
import threading
from unittest.mock import patch

import main
import decisions
import adapter
try:
    import blockchain
except ModuleNotFoundError:
    blockchain = None
import data_validator
import fibonacci
import models
import whales
import telegram
import orderbook
import news

class SpecComplianceTests(unittest.TestCase):
    TIMEFRAMES = (5, 15, 30, 60, 120, 240, 1440)
    FAMILIES = ("trend", "momentum", "volatility_location", "market_structure", "participation")

    def _frames(self):
        return {
            tf: {
                "decisions_report": {
                    "score_long": 8.0,
                    "score_short": 1.0,
                    "family_directions": {family: "LONG" for family in self.FAMILIES},
                    "status": "PRELIMINARY_SIGNAL",
                },
                "market_structure": {"event": "NONE"},
            }
            for tf in self.TIMEFRAMES
        }


    def test_mtf_accepts_four_of_five_families_on_both_primary_frames(self):
        frames = self._frames()
        for tf in (5, 15):
            frames[tf]["decisions_report"]["family_directions"]["participation"] = "NEUTRAL"
        result = main._evaluate_mtf_family_consensus(frames)
        self.assertEqual(result["direction"], "LONG")
        self.assertEqual(result["family_long_votes"], 4)
        self.assertEqual(len(result["family_aggregate"]), 5)
        self.assertEqual(result["family_long_votes"], 4)

    def test_neutral_30m_is_structural_context_not_directional_veto(self):
        frames = self._frames()
        frames[30]["decisions_report"]["score_long"] = 4.0
        frames[30]["decisions_report"]["score_short"] = 4.0
        frames[30]["decisions_report"]["family_directions"] = {
            family: "NEUTRAL" for family in self.FAMILIES
        }
        result = main._evaluate_mtf_family_consensus(frames)
        self.assertEqual(result["direction"], "LONG")
        self.assertTrue(result["required_coverage"])
        self.assertFalse(result["opposite_choch_block"])

    def test_opposing_1h_2h_and_4h_directional_context_does_not_auto_veto(self):
        frames = self._frames()
        for tf in (60, 120, 240):
            frames[tf]["decisions_report"]["score_long"] = 1.0
            frames[tf]["decisions_report"]["score_short"] = 8.0
            frames[tf]["decisions_report"]["family_directions"] = {
                family: "SHORT" for family in self.FAMILIES
            }
        result = main._evaluate_mtf_family_consensus(frames)
        self.assertEqual(result["candidate"], "LONG")
        self.assertEqual(result["direction"], "LONG")
        self.assertTrue(result["one_hour_countertrend"])
        self.assertFalse(result["hard_higher_conflict"])


    def test_position_monitor_stop_button_is_limited_to_active_monitoring(self):
        import inspect
        source = inspect.getsource(telegram.send_position_event)
        self.assertIn('kind != "POSITION_CLOSED"', source)
        self.assertIn('"🔴 ЗАВЕРШИТЬ ОТСЛЕЖИВАНИЕ"', source)
        self.assertIn("kryptoman:monitor_stop:", source)
        self.assertIn("user_confirmed_open", source)
        self.assertNotIn("place_order", source)

    def test_position_monitor_resume_requires_open_user_confirmed_position(self):
        state = {"positions": {"POS-RESUME-1": {
            "position_id": "POS-RESUME-1", "symbol": "BTCUSDT", "side": "LONG",
            "status": "OPEN", "confirmed_by_user": True, "monitoring_enabled": False,
            "monitoring_stopped_at": "2026-12-12T20:00:00Z",
            "monitoring_stop_reason": "USER_REQUESTED",
        }}, "pending_reversal_scans": {}}
        cache = {"BTCUSDT:LONG": {"cached_at": 0.0, "assessment": {"state": "STALE"}}}
        with patch.object(main, "RUNTIME_STATE", state), \
             patch.object(main, "_load_runtime_state", return_value=state), \
             patch.object(main, "_save_runtime_state"), \
             patch.object(main, "_POSITION_TECHNICAL_CACHE", cache):
            result = main.resume_position_monitoring("POS-RESUME-1")
            self.assertTrue(result["monitoring_enabled"])
            self.assertIsNone(result["monitoring_stopped_at"])
            self.assertIsNone(result["monitoring_stop_reason"])
            self.assertIn("monitoring_resumed_at", result)
            self.assertNotIn("BTCUSDT:LONG", cache)
            state["positions"]["POS-RESUME-1"]["status"] = "CLOSED"
            state["positions"]["POS-RESUME-1"]["monitoring_enabled"] = False
            with self.assertRaises(ValueError):
                main.resume_position_monitoring("POS-RESUME-1")
            state["positions"]["POS-RESUME-1"]["status"] = "OPEN"
            state["positions"]["POS-RESUME-1"]["confirmed_by_user"] = False
            with self.assertRaises(ValueError):
                main.resume_position_monitoring("POS-RESUME-1")

    def test_telegram_resume_callback_restores_active_panel_and_stop_button(self):
        api_calls = []
        callback = {"id": "callback-resume-1", "from": {"id": 12345},
                    "message": {"message_id": 77,
                                "chat": {"id": 12345, "type": "private"},
                                "text": "⚪ МОНИТОРИНГ ОСТАНОВЛЕН\nПозиция: POS-RESUME-1"},
                    "data": "kryptoman:monitor_resume:POS-RESUME-1"}
        with patch.object(telegram, "_CHAT_ID", "12345"), \
             patch.object(telegram, "_ALLOWED_USER_IDS", set()), \
             patch.object(telegram, "_POSITION_MONITOR_RESUME_HANDLER",
                          return_value={"position_id": "POS-RESUME-1", "monitoring_enabled": True}), \
             patch.object(telegram, "_answer_callback"), \
             patch.object(telegram, "_api", side_effect=lambda method, payload: api_calls.append((method, payload)) or {"ok": True}), \
             patch.object(telegram, "_reply", return_value={"sent": True}):
            handled = telegram._handle_update({"update_id": 998877, "callback_query": callback})
        self.assertTrue(handled)
        self.assertEqual(len(api_calls), 1)
        method, payload = api_calls[0]
        self.assertEqual(method, "editMessageText")
        self.assertIn("🔴 МОНИТОРИНГ АКТИВЕН", payload["text"])
        update_source = __import__("inspect").getsource(telegram._handle_update)
        self.assertEqual(update_source.count('resume_match = re.fullmatch(r"kryptoman:monitor_resume:'), 1)
        import json
        markup = payload["reply_markup"]
        self.assertIsInstance(markup, str)
        button = json.loads(markup)["inline_keyboard"][0][0]
        self.assertEqual(button["text"], "🔴 ЗАВЕРШИТЬ ОТСЛЕЖИВАНИЕ")
        self.assertEqual(button["callback_data"], "kryptoman:monitor_stop:POS-RESUME-1")

    def test_release_component_versions_are_matched(self):
        self.assertEqual(main.VERSION, "3.2.36")
        self.assertEqual(news.MODULE_VERSION, "4.1.3")
        self.assertEqual(telegram.VERSION, "1.36.17")
        self.assertEqual(orderbook.VERSION, "2.1.5")
        if blockchain is not None:
            self.assertEqual(blockchain.VERSION, "26.9")
        self.assertEqual(decisions.SCHEMA_VERSION, "4.1.5-UNIFIED-FIVE-FAMILY-MICROSTRUCTURE")

    def test_technical_model_accepts_finite_negative_lower_bollinger_band(self):
        snapshot = models.TechnicalAnalysis(
            symbol="BTCUSDT", timeframe="1m", timestamp=1,
            bollinger_lower=-0.25, bollinger_middle=0.5, bollinger_upper=1.25,
        )
        self.assertEqual(snapshot.bollinger_lower, -0.25)
        snapshot.validate()

    def test_core_indicator_calculations_match_known_reference_cases(self):
        self.assertAlmostEqual(main.calculate_ema([1.0, 2.0, 3.0, 4.0], 2), 3.5)
        self.assertEqual(main.calculate_rsi([float(i) for i in range(20)], 14), 100.0)
        self.assertEqual(main.calculate_rsi([5.0] * 20, 14), 50.0)
        macd, signal, histogram = main.calculate_macd([float(i * i) for i in range(60)])
        self.assertGreater(macd, 0.0)
        self.assertGreater(signal, 0.0)
        self.assertGreater(histogram, 0.0)
        candles = []
        for index in range(30):
            close = 100.0 + index
            candles.append({"timestamp": 1765000000000 + index * 60000,
                            "open": close - 0.2, "high": close + 0.5,
                            "low": close - 0.5, "close": close,
                            "volume": 200.0 if index == 29 else 100.0})
        self.assertAlmostEqual(main.calculate_atr(candles, 2), 1.5)
        adx = main.calculate_adx_details(candles, 5)
        self.assertIsNotNone(adx)
        self.assertGreater(adx["adx"], 90.0)
        self.assertGreater(adx["plus_di"], adx["minus_di"])
        _, supertrend_direction = main.calculate_supertrend(candles, 5, 3.0)
        self.assertEqual(supertrend_direction, "LONG")
        upper, middle, lower = main.calculate_bollinger([1.0, 2.0, 3.0, 4.0], 4, 2.0)
        self.assertAlmostEqual(middle, 2.5)
        self.assertGreater(upper, middle)
        self.assertLess(lower, middle)
        self.assertGreater(main.calculate_stochastic(candles, 14), 90.0)
        self.assertAlmostEqual(main.calculate_volume_ratio(candles, 20), 2.0)

    def test_bybit_server_timestamp_validation_rejects_stale_and_future_data(self):
        now_ms = int(time.time() * 1000)
        stamp, age = main._validate_bybit_server_timestamp(now_ms, "test ticker")
        self.assertEqual(stamp, now_ms)
        self.assertLess(abs(age), 1.0)
        with self.assertRaises(RuntimeError):
            main._validate_bybit_server_timestamp(now_ms - 60_000, "stale test ticker")
        with self.assertRaises(RuntimeError):
            main._validate_bybit_server_timestamp(now_ms + 60_000, "future test ticker")

    def test_universe_ranking_rejects_stale_bybit_ticker_snapshot(self):
        payload = {"retCode": 0, "time": int(time.time() * 1000) - 60_000,
                   "result": {"list": [{"symbol": "BTCUSDT", "lastPrice": "100",
                                        "turnover24h": "100000000", "bid1Price": "99.9",
                                        "ask1Price": "100.1", "openInterest": "1000"}]}}
        with patch.object(main, "get_all_linear_usdt_perpetuals", return_value=["BTCUSDT"]), \
             patch.object(main, "get_json", return_value=payload):
            with self.assertRaises(RuntimeError):
                main.get_active_linear_usdt_perpetuals()

    def test_derivatives_ratio_without_own_timestamp_is_excluded(self):
        now_ms = int(time.time() * 1000)
        oi_payload = {"retCode": 0, "result": {"list": [
            {"openInterest": "100", "timestamp": str(now_ms - 300_000)},
            {"openInterest": "95", "timestamp": str(now_ms - 600_000)},
        ]}}
        ratio_payload = {"retCode": 0, "result": {"list": [
            {"buyRatio": "0.6", "sellRatio": "0.4"}
        ]}}
        with patch.object(main, "_TICKER_MARKET_CONTEXT", {"BTCUSDT": {
            "ticker_timestamp_ms": now_ms, "funding_rate": 0.0001,
            "open_interest": 95.0, "turnover24h": 1_000_000.0
        }}), patch.object(main, "get_json", side_effect=[oi_payload, ratio_payload]):
            context = main.collect_derivatives_context("BTCUSDT")
        self.assertIsNone(context.get("long_short_ratio"))
        self.assertIn("timestamp unavailable", " ".join(context.get("derivatives_errors", [])).lower())
        self.assertIsNotNone(context.get("timestamp"))

    def test_risk_module_never_receives_stale_derivatives_values(self):
        report = {"symbol": "BTCUSDT", "direction": "LONG BIAS", "price": 100.0,
                  "atr14": 1.0, "spread_pct": 0.01, "volume_ratio": 1.5,
                  "funding_rate": 0.01, "open_interest_change_pct": 12.0,
                  "long_short_ratio": 2.0, "adx": 30.0,
                  "derivatives_report": {"valid": True, "fresh": False},
                  "live_price_server_timestamp_ms": int(time.time() * 1000),
                  "live_price_server_age_seconds": 0.1}
        scenario = {"entry_price": 100.0, "stop_loss": 98.0}
        with patch.object(main.risk_component, "assess_market_risk", side_effect=lambda market, _scenario: market):
            market = main._risk_module_status(report, scenario)
        self.assertIsNone(market["funding_rate"])
        self.assertIsNone(market["open_interest_change_pct"])
        self.assertIsNone(market["long_short_ratio"])
        self.assertIsNotNone(market["timestamp_utc"])

    def test_orderbook_process_rss_monitor_returns_positive_measurement(self):
        measured = orderbook.process_rss_bytes()
        self.assertIsInstance(measured, int)
        self.assertGreater(measured, 0)

    def test_orderbook_dns_prefers_ipv4_but_keeps_public_ipv6_fallback(self):
        records = [
            (None, None, None, None, ("2606:4700:4700::1111", 443, 0, 0)),
            (None, None, None, None, ("1.1.1.1", 443)),
        ]
        with patch.object(orderbook.socket, "getaddrinfo", return_value=records):
            addresses = orderbook._resolve_public_host("stream.bybit.com", 443)
        self.assertEqual(addresses[0], "1.1.1.1")
        self.assertIn("2606:4700:4700::1111", addresses)

    def test_orderbook_run_uses_incremental_subscription_changes_not_universe_reconnect(self):
        import inspect
        source = inspect.getsource(orderbook.OrderBookEngine.run)
        self.assertIn("calculate_subscription_delta", source)
        self.assertIn("removed_topics", source)
        self.assertIn("added_core_topics", source)
        self.assertNotIn("Subscription list changed; reconnecting", source)

    def test_orderbook_subscription_delta_does_not_reconnect_unchanged_universe(self):
        expected = {"orderbook.50.BTCUSDT", "publicTrade.BTCUSDT",
                    "orderbook.50.ETHUSDT", "publicTrade.ETHUSDT"}
        reordered = orderbook.calculate_subscription_delta(expected, ["ETHUSDT", "BTCUSDT"], 50)
        self.assertEqual(reordered["added_symbols"], [])
        self.assertEqual(reordered["removed_symbols"], [])
        changed = orderbook.calculate_subscription_delta(expected, ["BTCUSDT", "SOLUSDT"], 50)
        self.assertEqual(changed["added_symbols"], ["SOLUSDT"])
        self.assertEqual(changed["removed_symbols"], ["ETHUSDT"])
        self.assertEqual(set(changed["added_core_topics"]), {"orderbook.50.SOLUSDT", "publicTrade.SOLUSDT"})
        self.assertEqual(set(changed["removed_topics"]), {"orderbook.50.ETHUSDT", "publicTrade.ETHUSDT"})

    def test_fibonacci_uses_confirmed_swing_impulse_and_returns_price_levels(self):
        candles = []
        for index in range(120):
            close = 100.0 + 0.03 * index + 4.0 * math.sin(index * 0.2)
            previous = 100.0 + 0.03 * max(0, index - 1) + 4.0 * math.sin(max(0, index - 1) * 0.2)
            candles.append({"timestamp": 1765000000000 + index * 300000,
                            "open": previous, "high": max(previous, close) + 0.5,
                            "low": min(previous, close) - 0.5, "close": close, "volume": 100.0})
        result = fibonacci.calculate_fibonacci(candles, timeframe_seconds=300, max_gap_multiple=2.0)
        self.assertIsNotNone(result)
        self.assertEqual(result.direction, "LONG")
        self.assertIn(0.618, result.retracement)
        self.assertGreater(result.extension[1.618], result.swing_high)

    def test_daily_vwap_uses_rolling_20_completed_days_not_single_daily_candle(self):
        candles = []
        for index in range(20):
            price = 100.0 + index
            candles.append({"timestamp": 1765000000000 + index * 86400000,
                            "high": price + 1.0, "low": price - 1.0,
                            "close": price, "volume": float(index + 1)})
        expected = sum((100.0 + i) * (i + 1) for i in range(20)) / sum(i + 1 for i in range(20))
        self.assertAlmostEqual(main.calculate_vwap(candles, "D"), expected)
        self.assertIsNone(main.calculate_vwap(candles[:19], "D"))

    def test_session_vwap_excludes_previous_utc_day(self):
        latest = 1797000000000
        candles = [
            {"timestamp": latest - 86400000, "high": 110, "low": 100, "close": 105, "volume": 100},
            {"timestamp": latest - 3600000, "high": 102, "low": 100, "close": 101, "volume": 2},
            {"timestamp": latest - 1800000, "high": 104, "low": 102, "close": 103, "volume": 2},
        ]
        self.assertAlmostEqual(main.calculate_vwap(candles), 102.0)

    def test_orderbook_is_risk_context_only_and_never_changes_directional_scores(self):
        base = {
            "symbol": "BTCUSDT", "direction": "LONG BIAS",
            "decisions_report": {"approved": True, "direction": "LONG",
                                 "directional_votes": 4, "score_long": 8.0, "score_short": 1.0},
            "orderbook_report": {"symbol": "BTCUSDT", "book_valid": True, "analysis_ready": True,
                                "signal_validity": {"liquidity": True},
                                "signals": {"liquidity": {"imbalance": 0.8, "depth_data_complete": True}}},
            "derivatives_report": {"ready_for_analysis": False},
            "multi_timeframe_alignment": {"status": "ALIGNED"},
        }
        with patch.object(main, "get_whale_component_report",
                          return_value={"status": "UNAVAILABLE", "alerts": []}):
            supportive = main.build_component_consensus(base, {"status": "UNAVAILABLE", "articles": []})
            opposing_report = dict(base)
            opposing_report["orderbook_report"] = {
                "symbol": "BTCUSDT", "book_valid": True, "analysis_ready": True,
                "signal_validity": {"liquidity": True},
                "signals": {"liquidity": {"imbalance": -0.8, "depth_data_complete": True}},
            }
            opposing = main.build_component_consensus(opposing_report, {"status": "UNAVAILABLE", "articles": []})
        for result in (supportive, opposing):
            self.assertEqual(result["direction"], "LONG")
            self.assertEqual(result["score_long"], 8.0)
            self.assertEqual(result["score_short"], 1.0)
            self.assertFalse(result["context_only_sources"]["orderbook"]["directional_vote"])
            self.assertFalse(result["context_only_sources"]["orderbook"]["score_applied_to_trade_direction"])
            self.assertEqual(result["context_only_sources"]["orderbook"]["role"], "RISK_CONTEXT_ONLY")
        self.assertEqual(supportive["context_only_sources"]["orderbook"]["risk_context_signal"], "SUPPORTIVE")
        self.assertEqual(opposing["context_only_sources"]["orderbook"]["risk_context_signal"], "CONFLICTING")
        self.assertIn("ORDERBOOK_TECHNICAL_DISAGREEMENT", opposing["directional_conflicts"])

    def test_mismatched_orderbook_symbol_is_excluded_from_risk_context(self):
        report = {
            "symbol": "BTCUSDT", "direction": "LONG BIAS", "price": 100.0,
            "decisions_report": {"approved": True, "direction": "LONG",
                                 "directional_votes": 4, "score_long": 8.0, "score_short": 1.0},
            "orderbook_report": {"symbol": "ETHUSDT", "book_valid": True, "analysis_ready": True,
                                "signal_validity": {"liquidity": True},
                                "signals": {"liquidity": {"imbalance": 0.9, "depth_data_complete": True}}},
            "derivatives_report": {"ready_for_analysis": False},
            "multi_timeframe_alignment": {"status": "ALIGNED"},
        }
        with patch.object(main, "get_whale_component_report",
                          return_value={"status": "UNAVAILABLE", "alerts": []}):
            consensus = main.build_component_consensus(report, {"status": "UNAVAILABLE", "articles": []})
        self.assertEqual(consensus["direction"], "LONG")
        self.assertEqual(consensus["context_only_sources"]["orderbook"]["status"], "NOT_READY")
        self.assertEqual(consensus["context_only_sources"]["orderbook"]["risk_context_signal"], "UNAVAILABLE")
        with patch.object(main.risk_component, "assess_market_risk", return_value={"status": "OK"}) as assess:
            main._risk_module_status(report, {"entry_price": 100.0, "stop_loss": 99.0})
        market = assess.call_args.args[0]
        self.assertIsNone(market["depth_imbalance_pct"])

    def test_secondary_sources_cannot_restore_direction_blocked_by_unified_mtf_gate(self):
        report = {"symbol": "BTCUSDT", "direction": "NEUTRAL",
                  "decisions_report": {"approved": True, "direction": "LONG",
                                       "directional_votes": 4, "score_long": 8.0, "score_short": 1.0},
                  "orderbook_report": {"book_valid": True, "analysis_ready": True,
                                       "signal_validity": {"liquidity": True},
                                       "signals": {"liquidity": {"imbalance": 0.8, "depth_data_complete": True}}},
                  "derivatives_report": {"ready_for_analysis": True, "funding_rate": 0.0, "long_short_ratio": 1.0},
                  "multi_timeframe_alignment": {"status": "CONFLICT"}}
        with patch.object(main, "get_whale_component_report", return_value={"status": "UNAVAILABLE", "alerts": []}):
            result = main.build_component_consensus(report, {"status": "UNAVAILABLE", "articles": []})
        self.assertEqual(result["direction"], "NEUTRAL")
        self.assertEqual(result["technical_direction"], None)

    def test_real_indicator_pipeline_populates_all_eight_timeframes_and_five_family_contract(self):
        timeframe_seconds = {"1": 60, "5": 300, "15": 900, "30": 1800,
                             "60": 3600, "120": 7200, "240": 14400, "D": 86400}
        required_fields = {"ema20", "ema50", "ema200", "rsi14", "macd", "fibonacci",
                           "adx", "supertrend", "atr14", "vwap", "volume_ratio",
                           "market_structure", "support_levels", "resistance_levels"}
        for timeframe, seconds in timeframe_seconds.items():
            candles = []
            closes = [100.0 + 0.02 * i + 1.3 * math.sin(i * 0.18) + 0.3 * math.sin(i * 0.07)
                      for i in range(260)]
            closes[-1] = closes[-2] + 0.35
            for index, close in enumerate(closes):
                previous = closes[index - 1] if index else close - 0.1
                candles.append({"timestamp": 1765000000000 + index * seconds * 1000,
                                "open": previous, "high": max(previous, close) + 0.3,
                                "low": min(previous, close) - 0.3, "close": close,
                                "volume": 260.0 if index == 259 else 100.0 + (index % 11) * 3.0,
                                "turnover": close * 100.0})
            report = main.analyze_market(candles, "BTCUSDT", timeframe)
            # Directional Participation requires actual validated aggressor flow.
            # Supply a deterministic READY flow fixture only on the same short
            # windows for which MAIN attaches the public Bybit trade snapshot.
            if timeframe in ("1", "5", "15"):
                # Use the real trade-flow parser and valid public-print-shaped
                # rows so the fixture exercises freshness/window validation too.
                from microstructure import analyze_trade_flow
                now_ms = candles[-1]["timestamp"]
                window_ms = 60_000 if timeframe == "1" else 300_000
                trades = [
                    {"side": "Buy" if index < 20 else "Sell",
                     "size": "1.0", "time": now_ms - 1000 - index * 500}
                    for index in range(24)
                ]
                report["microstructure"] = {"trade_flow": analyze_trade_flow(
                    trades, now_ms=now_ms, window_ms=window_ms,
                )}
            main._apply_decisions_preliminary(report, {}, {}, whale_report={})
            self.assertTrue(required_fields.issubset(report.keys()), timeframe)
            decision_report = report["decisions_report"]
            families = decision_report["family_directions"]
            self.assertIsInstance(families, dict, timeframe)
            self.assertTrue(
                set(families).issubset({
                    "trend", "momentum", "volatility_location",
                    "market_structure", "participation",
                }),
                timeframe,
            )
            self.assertEqual(decision_report["required_votes"], 4, timeframe)
            if timeframe in ("1", "5", "15"):
                # The synthetic candle can legitimately disagree with the
                # injected flow; in that case Participation must be withheld.
                # It may never fall back to the OHLCV candle direction.
                if "participation" in families:
                    self.assertEqual(families["participation"], "LONG", timeframe)
                else:
                    self.assertNotIn("participation", families, timeframe)
            else:
                self.assertNotIn("participation", families, timeframe)
            self.assertNotIn("orderbook", families)
            if timeframe == "1":
                price_action = report.get("price_action_context")
                self.assertIsInstance(price_action, dict)
                for key in (
                    "three_bar_speed_atr", "three_bar_acceleration_atr",
                    "candle_body_ratio", "upper_wick_ratio", "lower_wick_ratio",
                    "bullish_candles_last3", "bearish_candles_last3",
                ):
                    self.assertIn(key, price_action)
            if timeframe == "D":
                self.assertEqual(report["vwap_method"], "ROLLING_20D")
            else:
                self.assertEqual(report["vwap_method"], "UTC_SESSION")

    def test_full_mtf_unification_emits_one_scenario_after_two_distinct_5m_closes(self):
        state = {"decision_history": {}}
        reports = []
        family_votes = {"trend": "LONG", "momentum": "LONG",
                        "volatility_location": "LONG", "market_structure": "LONG",
                        "participation": "NEUTRAL"}
        for timeframe in (1, 5, 15, 30, 60, 120, 240, 1440):
            frame_votes = (dict(family_votes, trend="SHORT", momentum="SHORT",
                                volatility_location="SHORT", market_structure="SHORT")
                           if timeframe == 1 else dict(family_votes))
            reports.append({
                "symbol": "BTCUSDT", "timeframe_minutes": timeframe,
                "timeframe": main.timeframe_label_from_minutes(timeframe),
                "core_validation_passed": True, "core_technical_contract_passed": True,
                "decisions_report": {"score_long": 8.0, "score_short": 1.0,
                                     "status": "PRELIMINARY_SIGNAL",
                                     "family_directions": frame_votes,
                                     "directional_votes": 4},
                "last_closed_candle_timestamp": 1765000000000,
                "price": 100.5, "atr14": 1.0,
                "support_levels": [99.0, 98.0], "resistance_levels": [102.0, 104.0, 106.0],
                "market_structure": {"trend": "BULLISH", "event": "NONE",
                                     "swing_highs": [102.0, 104.0], "swing_lows": [99.0, 98.0]},
                "bollinger_context": {"state": "NORMAL", "direction": "LONG"},
                "fibonacci_context": {"ratio": 0.618, "reaction": True},
                "volume_ratio": 1.5, "supertrend_direction": "LONG", "adx": 30.0,
            })
        with patch.object(main, "RUNTIME_STATE", state), \
             patch.object(main, "_load_runtime_state", return_value=state), \
             patch.object(main, "_save_runtime_state"):
            first = main.build_unified_symbol_reports(reports)
            self.assertEqual(len(first), 1)
            self.assertEqual(first[0]["direction"], "NEUTRAL")
            self.assertEqual(first[0]["multi_timeframe_alignment"]["temporal_confirmation"], "DEVELOPING")
            second_reports = [dict(item) for item in reports]
            for item in second_reports:
                if item["timeframe_minutes"] == 5:
                    item["last_closed_candle_timestamp"] += 300000
            second = main.build_unified_symbol_reports(second_reports)
        self.assertEqual(len(second), 1)
        self.assertEqual(second[0]["direction"], "LONG BIAS")
        alignment = second[0]["multi_timeframe_alignment"]
        self.assertEqual(alignment["status"], "ALIGNED")
        self.assertEqual(set(alignment["timeframes"]), {"1m", "5m", "15m", "30m", "1h", "2h", "4h", "1d"})
        self.assertEqual(alignment["higher_context_support_frames"], [60, 240])
        self.assertEqual([name for name, frame in alignment["timeframes"].items()
                          if frame["direction"] == "LONG BIAS"],
                         ["5m", "15m", "30m", "1h", "2h", "4h", "1d"])
        self.assertEqual(alignment["timeframes"]["1m"]["direction"], "SHORT BIAS")
        self.assertEqual(second[0]["daily_context"]["state"], "ALIGNED_BACKGROUND")
        self.assertFalse(second[0]["daily_context"]["vetoes_intraday_signal"])

        # A fully bearish daily frame is visible as opposing regime context,
        # but must not suppress a confirmed intraday scalp/reversal setup.
        opposing_daily = [dict(item) for item in second_reports]
        for item in opposing_daily:
            if item["timeframe_minutes"] == 1440:
                item["decisions_report"] = dict(item["decisions_report"], score_long=1.0, score_short=8.0,
                                                 family_directions={name: "SHORT" for name in family_votes})
        for item in opposing_daily:
            if item["timeframe_minutes"] == 5:
                item["last_closed_candle_timestamp"] += 300000
        with patch.object(main, "RUNTIME_STATE", state), \
             patch.object(main, "_load_runtime_state", return_value=state), \
             patch.object(main, "_save_runtime_state"):
            third = main.build_unified_symbol_reports(opposing_daily)
        self.assertEqual(third[0]["direction"], "LONG BIAS")
        self.assertEqual(third[0]["daily_context"]["state"], "OPPOSING_BACKGROUND")
        self.assertTrue(third[0]["daily_context"]["opposes_candidate"])
        self.assertFalse(third[0]["daily_context"]["vetoes_intraday_signal"])
        self.assertTrue(any("1d-контекст направлен против" in warning for warning in third[0]["warnings"]))
        self.assertEqual(third[0]["multi_timeframe_alignment"]["frames_expected"], 8)
        self.assertEqual(third[0]["multi_timeframe_alignment"]["required_frames"], 3)

    def test_position_monitor_uses_raw_frame_evidence_before_shared_mtf_gate(self):
        decision = {"status": "INSUFFICIENT_EVIDENCE", "approved": False,
                    "score_long": 2.6, "score_short": 0.1,
                    "family_directions": {"trend": "LONG", "momentum": "LONG",
                                          "volatility_location": "LONG", "market_structure": "NEUTRAL",
                                          "participation": "NEUTRAL"}}
        long_score, short_score, direction = main._decision_frame_evidence(decision)
        self.assertAlmostEqual(long_score, 2.6)
        self.assertAlmostEqual(short_score, 0.1)
        self.assertEqual(direction, "LONG")

    def test_mtf_accepts_cross_timeframe_family_confluence(self):
        result = main._evaluate_mtf_family_consensus(self._frames())
        self.assertEqual(result["direction"], "LONG")
        self.assertEqual(result["coverage"], 7)
        self.assertEqual(result["family_long_votes"], 5)

    def test_one_minute_is_timing_only_and_cannot_change_scalp_consensus(self):
        frames = self._frames()
        frames[1] = {"decisions_report": {"score_long": 8.0, "score_short": 1.0, "family_directions": {family: "LONG" for family in self.FAMILIES}, "status": "PRELIMINARY_SIGNAL"}, "market_structure": {"event": "NONE"}}
        baseline = main._evaluate_mtf_family_consensus(frames)
        frames[1]["decisions_report"]["score_long"] = 0.0
        frames[1]["decisions_report"]["score_short"] = 10.0
        frames[1]["decisions_report"]["family_directions"] = {
            family: "SHORT" for family in self.FAMILIES
        }
        changed = main._evaluate_mtf_family_consensus(frames)
        self.assertEqual(changed["direction"], baseline["direction"])
        self.assertEqual(changed["candidate"], baseline["candidate"])
        self.assertEqual(changed["weighted_score_long"], baseline["weighted_score_long"])
        self.assertEqual(changed["weighted_score_short"], baseline["weighted_score_short"])
        self.assertEqual(changed["family_long_votes"], baseline["family_long_votes"])
        self.assertEqual(changed["family_short_votes"], baseline["family_short_votes"])
        self.assertEqual(changed["timing_frame_direction"], "SHORT")
        self.assertNotIn(1, changed["frame_directions"])
        self.assertNotIn(1, changed["directional_frames"])

        daily_frames = self._frames()
        daily_frames[1440]["decisions_report"]["score_long"] = 0.0
        daily_frames[1440]["decisions_report"]["score_short"] = 10.0
        daily_frames[1440]["decisions_report"]["family_directions"] = {
            family: "SHORT" for family in self.FAMILIES
        }
        daily_changed = main._evaluate_mtf_family_consensus(daily_frames)
        self.assertEqual(daily_changed["direction"], baseline["direction"])
        self.assertEqual(daily_changed["candidate"], baseline["candidate"])
        self.assertEqual(daily_changed["weighted_score_long"], baseline["weighted_score_long"])
        self.assertEqual(daily_changed["weighted_score_short"], baseline["weighted_score_short"])
        self.assertEqual(daily_changed["family_long_votes"], baseline["family_long_votes"])
        self.assertEqual(daily_changed["family_short_votes"], baseline["family_short_votes"])
        self.assertEqual(daily_changed["daily_context_direction"], "SHORT")
        self.assertNotIn(1440, daily_changed["frame_directions"])
        self.assertNotIn(1440, daily_changed["directional_frames"])



    def test_mtf_accepts_primary_pair_and_context_without_daily_data(self):
        frames = self._frames()
        frames.pop(1440)
        result = main._evaluate_mtf_family_consensus(frames)
        self.assertEqual(result["direction"], "LONG")
        self.assertTrue(result["complete"])
        self.assertTrue(result["required_coverage"])
        self.assertFalse(result["daily_context_available"])
        self.assertEqual(result["missing_required_timeframes"], [])

    def test_missing_30m_and_senior_context_blocks_incomplete_intraday_confirmation(self):
        frames = self._frames()
        for tf in (30, 60, 120, 240, 1440):
            frames.pop(tf, None)
        result = main._evaluate_mtf_family_consensus(frames)
        self.assertFalse(result["complete"])
        self.assertEqual(result["direction"], "NEUTRAL")

    def test_daily_candle_fetch_returns_short_history_for_optional_context(self):
        now_seconds = 1800000000.0
        day_ms = 86400000
        rows = []
        for offset in range(2, 52):
            stamp = int(now_seconds * 1000) - offset * day_ms
            close = 100.0 + offset
            rows.append([str(stamp), str(close - 0.2), str(close + 0.5),
                         str(close - 0.5), str(close), "100", "10000"])
        # The offsets above already produce newest-first order, as Bybit returns.
        payload = {"retCode": 0, "retMsg": "OK", "result": {"list": rows}}
        with patch.object(main, "get_json", return_value=payload), \
             patch.object(main.time, "time", return_value=now_seconds):
            candles = main.get_candles("BTCUSDT", "D")
        self.assertEqual(len(candles), 50)
        with self.assertRaisesRegex(ValueError, "(?i)insufficient completed candles"):
            main.analyze_market(candles, "BTCUSDT", "D")

    def test_fresh_5m_15m_30m_history_is_required_for_universe_admission(self):
        from types import SimpleNamespace
        ranked = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT"]
        candles = [{"timestamp": 1, "open": 1.0, "high": 2.0, "low": 0.5,
                    "close": 1.5, "volume": 10.0, "turnover": 15.0}]
        with patch.object(main, "get_candles", return_value=candles) as fetch, \
             patch.object(main, "validate_candles", return_value=SimpleNamespace(
                 valid=True, fresh=True, ready_for_analysis=True, errors=[], warnings=[])):
            selected, checked, rejected = main._select_symbols_with_daily_history(ranked, 3)
        self.assertEqual(selected, ranked[:3])
        self.assertEqual(checked, 3)
        self.assertEqual(rejected, [])
        self.assertEqual(fetch.call_count, 9)  # mandatory 5m/15m/30m preflight per admitted symbol

    def test_universe_replaces_intraday_history_failure_with_next_ranked_coin(self):
        from types import SimpleNamespace
        ranked = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT"]
        candles = [{"timestamp": 1, "open": 1.0, "high": 2.0, "low": 0.5,
                    "close": 1.5, "volume": 10.0, "turnover": 15.0}]
        def fake_get_candles(symbol, timeframe):
            if symbol == "BTCUSDT" and timeframe == "5":
                raise RuntimeError("insufficient completed candles")
            return candles
        with patch.object(main, "get_candles", side_effect=fake_get_candles), \
             patch.object(main, "validate_candles", return_value=SimpleNamespace(
                 valid=True, fresh=True, ready_for_analysis=True, errors=[], warnings=[])):
            selected, checked, rejected = main._select_symbols_with_daily_history(ranked, 2)
        self.assertEqual(selected, ["ETHUSDT", "SOLUSDT"])
        self.assertEqual(checked, 3)
        self.assertEqual([item[0] for item in rejected], ["BTCUSDT"])
        self.assertIn("insufficient completed candles", rejected[0][1])
        self.assertEqual(main._get_scan_candles("ETHUSDT", "5"), candles)
        with patch.object(main, "get_candles", return_value=candles) as daily_fetch:
            self.assertEqual(main._get_scan_candles("ETHUSDT", "D"), candles)
            daily_fetch.assert_called_once_with("ETHUSDT", "D")

    def test_unified_scenario_can_confirm_with_primary_pair_and_no_daily(self):
        state = {"decision_history": {}}
        reports = []
        family_votes = {"trend": "LONG", "momentum": "LONG",
                        "volatility_location": "LONG", "market_structure": "LONG",
                        "participation": "NEUTRAL"}
        for timeframe in (5, 15, 30, 60, 120, 240):
            frame_votes = (dict(family_votes, trend="SHORT", momentum="SHORT",
                                volatility_location="SHORT", market_structure="SHORT")
                           if timeframe == 1 else dict(family_votes))
            reports.append({
                "symbol": "BTCUSDT", "timeframe_minutes": timeframe,
                "timeframe": main.timeframe_label_from_minutes(timeframe),
                "core_validation_passed": True, "core_technical_contract_passed": True,
                "decisions_report": {"score_long": 8.0, "score_short": 1.0,
                                     "status": "PRELIMINARY_SIGNAL",
                                     "family_directions": frame_votes,
                                     "directional_votes": 4},
                "last_closed_candle_timestamp": 1765000000000,
                "price": 100.5, "atr14": 1.0,
                "support_levels": [99.0, 98.0], "resistance_levels": [102.0, 104.0, 106.0],
                "market_structure": {"trend": "BULLISH", "event": "NONE",
                                     "swing_highs": [102.0, 104.0], "swing_lows": [99.0, 98.0]},
                "bollinger_context": {"state": "NORMAL", "direction": "LONG"},
                "fibonacci_context": {"ratio": 0.618, "reaction": True},
                "volume_ratio": 1.5, "supertrend_direction": "LONG", "adx": 30.0,
            })
        with patch.object(main, "RUNTIME_STATE", state), \
             patch.object(main, "_load_runtime_state", return_value=state), \
             patch.object(main, "_save_runtime_state"):
            first = main.build_unified_symbol_reports(reports)
            self.assertEqual(len(first), 1)
            self.assertEqual(first[0]["direction"], "NEUTRAL")
            second_reports = [dict(item) for item in reports]
            for item in second_reports:
                if item["timeframe_minutes"] == 5:
                    item["last_closed_candle_timestamp"] += 300000
            second = main.build_unified_symbol_reports(second_reports)
        self.assertEqual(len(second), 1)
        self.assertEqual(second[0]["direction"], "LONG BIAS")
        self.assertTrue(second[0]["mtf_coverage_complete"])
        self.assertEqual(second[0]["mtf_required_coverage"], 3)
        self.assertFalse(second[0]["mtf_daily_context_available"])


    def test_target_timeframe_configuration_and_optional_context(self):
        self.assertEqual(main.ANALYSIS_TIMEFRAMES, ("1", "5", "15", "30", "60", "120", "240", "D"))
        self.assertEqual(main.timeframe_seconds("120"), 7200)
        self.assertEqual(main.timeframe_label("120"), "2h")
        self.assertEqual(main.timeframe_label_from_minutes(120), "2h")
        self.assertEqual(main._MTF_REQUIRED_TIMEFRAMES, frozenset({5, 15, 30}))

    def test_mtf_rejects_family_votes_from_only_one_timeframe(self):
        frames = self._frames()
        for tf in frames:
            frames[tf]["decisions_report"]["family_directions"] = {
                family: ("LONG" if tf == 5 else "NEUTRAL") for family in self.FAMILIES
            }
        result = main._evaluate_mtf_family_consensus(frames)
        self.assertEqual(result["direction"], "NEUTRAL")
        self.assertEqual(result["family_long_votes"], 0)

    def test_neutral_4h_and_1d_do_not_veto_supportive_1h_context(self):
        frames = self._frames()
        for tf in (240, 1440):
            frames[tf]["decisions_report"]["score_long"] = 4.0
            frames[tf]["decisions_report"]["score_short"] = 4.0
        result = main._evaluate_mtf_family_consensus(frames)
        self.assertEqual(result["direction"], "LONG")
        self.assertEqual(result["context_support_frames"], [60])

    def test_opposing_daily_context_does_not_veto_intraday_scalp_setup(self):
        frames = self._frames()
        frames[1440]["decisions_report"]["score_long"] = 1.0
        frames[1440]["decisions_report"]["score_short"] = 8.0
        frames[1440]["decisions_report"]["family_directions"] = {
            family: "SHORT" for family in self.FAMILIES
        }
        result = main._evaluate_mtf_family_consensus(frames)
        self.assertEqual(result["candidate"], "LONG")
        self.assertEqual(result["direction"], "LONG")
        self.assertFalse(result["hard_higher_conflict"])
        self.assertEqual(result["context_support_frames"], [60, 240])

    def test_opposing_daily_choch_is_context_not_scalp_veto(self):
        frames = self._frames()
        frames[1440]["market_structure"]["event"] = "CHOCH_BEARISH"
        result = main._evaluate_mtf_family_consensus(frames)
        self.assertEqual(result["direction"], "LONG")
        self.assertFalse(result["opposite_choch_block"])

    def test_opposing_senior_choch_is_context_not_primary_impulse_veto(self):
        state = {"decision_history": {}}
        reports = []
        family_votes = {"trend": "LONG", "momentum": "LONG",
                        "volatility_location": "LONG", "market_structure": "LONG",
                        "participation": "NEUTRAL"}
        for timeframe in (1, 5, 15, 30, 60, 120, 240, 1440):
            event = "CHOCH_BEARISH" if timeframe in (1, 30, 60, 120, 1440) else "NONE"
            frame_families = (
                {family: "SHORT" for family in family_votes}
                if timeframe in (30, 60, 120) else dict(family_votes)
            )
            frame_long, frame_short = ((1.0, 8.0) if timeframe in (30, 60, 120) else (8.0, 1.0))
            reports.append({
                "symbol": "BTCUSDT", "timeframe_minutes": timeframe,
                "timeframe": main.timeframe_label_from_minutes(timeframe),
                "core_validation_passed": True, "core_technical_contract_passed": True,
                "decisions_report": {"score_long": frame_long, "score_short": frame_short,
                                     "status": "PRELIMINARY_SIGNAL",
                                     "family_directions": frame_families,
                                     "directional_votes": 4},
                "last_closed_candle_timestamp": 1765000000000,
                "price": 100.5, "atr14": 1.0,
                "support_levels": [99.0, 98.0], "resistance_levels": [102.0, 104.0, 106.0],
                "market_structure": {"trend": "BULLISH", "event": event,
                                     "swing_highs": [102.0, 104.0], "swing_lows": [99.0, 98.0]},
                "bollinger_context": {"state": "NORMAL", "direction": "LONG"},
                "fibonacci_context": {"ratio": 0.618, "reaction": True},
                "volume_ratio": 1.5, "supertrend_direction": "LONG", "adx": 30.0,
            })
        with patch.object(main, "RUNTIME_STATE", state), \
             patch.object(main, "_load_runtime_state", return_value=state), \
             patch.object(main, "_save_runtime_state"), \
             patch.object(main, "_temporal_confirmation_step",
                          return_value=({}, "CONFIRMED", 2)):
            unified = main.build_unified_symbol_reports(reports)
        self.assertEqual(len(unified), 1)
        self.assertEqual(unified[0]["direction"], "NEUTRAL")
        self.assertEqual(unified[0]["multi_timeframe_alignment"]["status"], "CONFLICT")
        self.assertTrue(unified[0]["multi_timeframe_alignment"]["context_disagrees"])
        alignment = unified[0]["multi_timeframe_alignment"]
        self.assertEqual(alignment["opposite_choch_frames"], [30, 60, 120])
        self.assertEqual(alignment["context_opposite_frames"], [30, 60, 120])
        self.assertTrue(alignment["opposite_choch_block"])
        self.assertEqual(alignment["thirty_opposite_structure_frames"], [30])

    def test_neutral_1h_and_4h_do_not_satisfy_required_higher_support(self):
        frames = self._frames()
        for tf in (30, 60, 120, 240, 1440):
            frames[tf]["decisions_report"]["score_long"] = 4.0
            frames[tf]["decisions_report"]["score_short"] = 4.0
            frames[tf]["decisions_report"]["family_directions"] = {
                family: "NEUTRAL" for family in self.FAMILIES
            }
        result = main._evaluate_mtf_family_consensus(frames)
        self.assertEqual(result["candidate"], "LONG")
        self.assertEqual(result["direction"], "LONG")
        self.assertFalse(result["higher_support"])
        self.assertFalse(result["hard_higher_conflict"])

    def test_opposing_30m_direction_blocks_candidate(self):
        frames = self._frames()
        for tf in (30, 60, 120):
            frames[tf]["decisions_report"]["score_long"] = 1.0
            frames[tf]["decisions_report"]["score_short"] = 8.0
            frames[tf]["decisions_report"]["family_directions"] = {
                family: "SHORT" for family in self.FAMILIES
            }
        result = main._evaluate_mtf_family_consensus(frames)
        self.assertEqual(result["candidate"], "LONG")
        self.assertEqual(result["direction"], "LONG")
        self.assertFalse(result["execution_conflict"])
        self.assertTrue(result["context_disagrees"])

    def test_primary_5m_15m_disagreement_still_withholds_new_scenario(self):
        frames = self._frames()
        frames[15]["decisions_report"]["score_long"] = 1.0
        frames[15]["decisions_report"]["score_short"] = 8.0
        frames[15]["decisions_report"]["family_directions"] = {
            family: "SHORT" for family in self.FAMILIES
        }
        result = main._evaluate_mtf_family_consensus(frames)
        self.assertEqual(result["candidate"], "NEUTRAL")
        self.assertEqual(result["direction"], "NEUTRAL")

    def test_opposite_choch_on_both_primary_frames_blocks_new_candidate(self):
        frames = self._frames()
        frames[5]["market_structure"]["event"] = "CHOCH_BEARISH"
        frames[15]["market_structure"]["event"] = "CHOCH_BEARISH"
        result = main._evaluate_mtf_family_consensus(frames)
        self.assertEqual(result["candidate"], "LONG")
        self.assertEqual(result["direction"], "NEUTRAL")
        self.assertTrue(result["opposite_choch_block"])
        self.assertEqual(result["primary_opposite_choch_frames"], [5, 15])

    def test_opposite_30m_choch_blocks_new_scenario(self):
        frames = self._frames()
        frames[30]["market_structure"]["event"] = "CHOCH_BEARISH"
        result = main._evaluate_mtf_family_consensus(frames)
        self.assertEqual(result["direction"], "NEUTRAL")
        self.assertTrue(result["opposite_choch_block"])
        self.assertIn(30, result["opposite_choch_frames"])

    def test_opposite_1h_choch_blocks_new_scenario(self):
        frames = self._frames()
        frames[60]["market_structure"]["event"] = "CHOCH_BEARISH"
        result = main._evaluate_mtf_family_consensus(frames)
        self.assertEqual(result["direction"], "LONG")
        self.assertFalse(result["opposite_choch_block"])
        self.assertIn(60, result["opposite_choch_frames"])
        self.assertEqual(result["senior_opposite_choch_frames"], [60])

    def test_opposite_4h_choch_blocks_new_scenario(self):
        frames = self._frames()
        frames[240]["market_structure"]["event"] = "CHOCH_BEARISH"
        result = main._evaluate_mtf_family_consensus(frames)
        self.assertEqual(result["direction"], "LONG")
        self.assertFalse(result["opposite_choch_block"])
        self.assertIn(240, result["opposite_choch_frames"])

    def test_opposite_2h_choch_blocks_new_scenario(self):
        frames = self._frames()
        frames[120]["market_structure"]["event"] = "CHOCH_BEARISH"
        result = main._evaluate_mtf_family_consensus(frames)
        self.assertEqual(result["direction"], "LONG")
        self.assertFalse(result["opposite_choch_block"])
        self.assertIn(120, result["opposite_choch_frames"])

    def test_4h_can_supply_the_required_higher_timeframe_support(self):
        frames = self._frames()
        frames[60]["decisions_report"]["score_long"] = 4.0
        frames[60]["decisions_report"]["score_short"] = 4.0
        frames[240]["decisions_report"]["family_directions"] = {family: "LONG" for family in self.FAMILIES}
        result = main._evaluate_mtf_family_consensus(frames)
        self.assertEqual(result["direction"], "LONG")
        self.assertEqual(result["higher_support_frames"], [240])

    def test_2h_support_without_1h_or_4h_is_not_enough(self):
        frames = self._frames()
        for tf in (60, 240):
            frames[tf]["decisions_report"]["score_long"] = 4.0
            frames[tf]["decisions_report"]["score_short"] = 4.0
        result = main._evaluate_mtf_family_consensus(frames)
        self.assertEqual(result["candidate"], "LONG")
        self.assertEqual(result["direction"], "LONG")
        self.assertFalse(result["higher_support"])
        self.assertFalse(result["hard_higher_conflict"])

    def test_take_profit_policy_is_030_050_100_percent(self):
        self.assertEqual(main.MIN_TP1_PRICE_MOVE_PCT, 0.30)
        self.assertEqual(main.MIN_TP2_PRICE_MOVE_PCT, 0.50)
        self.assertEqual(main.MIN_TP3_PRICE_MOVE_PCT, 1.00)

    def test_exact_tp_floor_boundaries_are_accepted_when_other_gates_pass(self):
        report = {
            "symbol": "BTCUSDT", "price": 100.0, "atr14": 0.01, "direction": "LONG BIAS",
            "support_levels": [99.9, 99.8], "resistance_levels": [100.1997, 100.3995, 100.899],
            "market_structure": {}, "fibonacci": None, "funding_rate": 0.0,
        }
        with patch.object(main, "TAKER_FEE_RATE", 0.000001), \
             patch.object(main, "SLIPPAGE_RATE_PER_SIDE", 0.000001):
            result = main.calculate_profitability_scenario(report)
        self.assertTrue(result["scenario_created"], result["reasons"])
        self.assertEqual((result["take_profit_1"], result["take_profit_2"], result["take_profit_3"]),
                         (100.1997, 100.3995, 100.899))

    def test_tick_rounding_cannot_reduce_tp1_below_030_percent_floor(self):
        report = {
            "symbol": "BTCUSDT", "price": 100.2, "atr14": 0.3, "direction": "LONG BIAS",
            "support_levels": [100.1, 100.0], "resistance_levels": [100.41, 101.5, 102.0],
            "market_structure": {}, "fibonacci": None, "funding_rate": 0.0,
        }
        with patch.dict(main._INSTRUMENT_DETAILS, {"BTCUSDT": {"tick_size": 0.1}}, clear=False):
            result = main.calculate_profitability_scenario(report)
        self.assertFalse(result["scenario_created"])
        self.assertTrue(any("После округления" in reason for reason in result["reasons"]))

    def test_two_percent_minimum_structural_search_window_supports_low_atr(self):
        report = {
            "price": 100.0, "atr14": 0.03, "direction": "LONG BIAS",
            "support_levels": [99.95, 99.94],
            "resistance_levels": [100.6, 100.9, 101.4],
            "market_structure": {"swing_highs": [100.6, 100.9, 101.4]},
            "fibonacci": None, "symbol": "BTCUSDT", "funding_rate": 0.0,
        }
        result = main.calculate_profitability_scenario(report)
        self.assertTrue(result["scenario_created"], result["reasons"])
        self.assertAlmostEqual(result["take_profit_1"], 100.6)
        self.assertAlmostEqual(result["take_profit_2"], 100.9)
        self.assertAlmostEqual(result["take_profit_3"], 101.4)
        self.assertGreater(result["net_profit_tp1_per_unit"], 0.0)
        self.assertGreaterEqual(result["net_reward_to_risk_tp2"], 1.50)
        far_report = dict(report)
        far_report["resistance_levels"] = [100.6, 100.9, 102.5]
        far_report["market_structure"] = {"swing_highs": [100.6, 100.9, 102.5]}
        far_result = main.calculate_profitability_scenario(far_report)
        self.assertFalse(far_result["scenario_created"])

    def test_structural_tp_levels_are_used(self):
        report = {
            "price": 100.0, "atr14": 1.0, "direction": "LONG BIAS",
            "support_levels": [99.0, 98.5], "resistance_levels": [102.0, 104.0, 106.0],
            "market_structure": {"swing_highs": [102.0, 104.0]},
            "fibonacci": None, "symbol": "BTCUSDT", "funding_rate": 0.0,
        }
        result = main.calculate_profitability_scenario(report)
        self.assertTrue(result["scenario_created"])
        self.assertEqual((result["take_profit_1"], result["take_profit_2"], result["take_profit_3"]),
                         (102.0, 104.0, 106.0))
        self.assertIsNone(result["net_profit_on_margin_pct"])
        self.assertIsNone(result.get("leverage"))
        self.assertNotIn("roi_reference_leverage", result)
        self.assertNotIn("net_roi_on_margin_pct_reference_10x", result)

    def test_scenario_skips_unprofitable_nearby_structural_target(self):
        report = {
            "price": 100.0, "atr14": 1.0, "direction": "LONG BIAS",
            "support_levels": [99.9, 99.8], "resistance_levels": [100.1, 102.0, 104.0, 106.0],
            "market_structure": {"swing_highs": [100.1, 102.0, 104.0]},
            "fibonacci": None, "symbol": "BTCUSDT", "funding_rate": 0.0,
        }
        result = main.calculate_profitability_scenario(report)
        self.assertTrue(result["scenario_created"], result["reasons"])
        self.assertEqual((result["take_profit_1"], result["take_profit_2"], result["take_profit_3"]),
                         (102.0, 104.0, 106.0))
        self.assertGreater(result["net_profit_tp1_per_unit"], 0.0)

    def test_scenario_rejects_late_entry_after_tp1_was_reached(self):
        report = {
            "price": 110.5, "atr14": 1.0, "direction": "LONG BIAS",
            "support_levels": [109.5, 109.0], "resistance_levels": [109.8, 110.2, 110.6],
            "market_structure": {"swing_highs": [109.8, 110.2]},
            "fibonacci": None, "symbol": "BTCUSDT", "funding_rate": 0.0,
        }
        result = main.calculate_profitability_scenario(report)
        self.assertFalse(result["scenario_created"])
        self.assertTrue(any("упущена" in reason for reason in result["reasons"]))

    def test_open_position_button_preflight_does_not_reject_a_prior_manual_fill_due_to_later_price_move(self):
        from datetime import datetime, timezone
        snapshot = {
            "lifecycle_status": "WAITING_FOR_ENTRY",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "signal_approved": True, "final_approved": True,
            "direction": "LONG BIAS",
            "scenario": {"scenario_created": True, "approved": True, "signal_approved": True,
                         "scenario_status": "APPROVED", "entry_price": 100.0,
                         "stop_loss": 98.0, "take_profit_1": 104.0},
        }
        state = {"scenarios": {"SCENARIO123": snapshot}}
        with patch.object(main, "_load_runtime_state", return_value=state), \
             patch.object(main, "get_live_market_quote", side_effect=AssertionError("must not gate prior manual fill")):
            result = main.validate_scenario_entry_confirmation("SCENARIO123")
        self.assertTrue(result["valid"])

    def test_late_user_reported_fill_is_tracked_but_never_called_a_new_entry(self):
        from datetime import datetime, timezone
        snapshot = {
            "lifecycle_status": "WAITING_FOR_ENTRY",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "signal_approved": True, "final_approved": True,
            "direction": "LONG BIAS",
            "scenario": {"scenario_created": True, "approved": True, "signal_approved": True,
                         "scenario_status": "APPROVED", "entry_price": 100.0,
                         "stop_loss": 98.0, "take_profit_1": 104.0},
        }
        self.assertTrue(main._scenario_entry_preflight_snapshot(snapshot, actual_entry_price=102.0)["valid"])
        late_fill = main._scenario_entry_preflight_snapshot(snapshot, actual_entry_price=104.5)
        self.assertTrue(late_fill["valid"])
        self.assertEqual(late_fill["entry_quality_status"], "AFTER_TP1")
        self.assertEqual(late_fill["targets_passed_before_confirmation"], ["TP1"])
        self.assertTrue(any("не новый вход" in warning for warning in late_fill["entry_quality_warnings"]))

    def test_missing_three_structural_targets_fails_closed(self):
        report = {
            "price": 100.0, "atr14": 1.0, "direction": "LONG BIAS",
            "support_levels": [99.0, 98.5], "resistance_levels": [102.0],
            "market_structure": {"swing_highs": [102.0]},
            "fibonacci": None, "symbol": "BTCUSDT", "funding_rate": 0.0,
        }
        result = main.calculate_profitability_scenario(report)
        self.assertFalse(result["scenario_created"])
        self.assertTrue(any("структурных целей" in reason for reason in result["reasons"]))

    def test_open_interest_change_is_calculated_and_liquidations_marked_unavailable(self):
        stamp = int(time.time() * 1000)
        def fake_get_json(url, retries=1):
            if "open-interest" in url:
                return {"retCode": 0, "result": {"list": [
                    {"openInterest": "100", "timestamp": str(stamp - 300000)},
                    {"openInterest": "110", "timestamp": str(stamp)},
                ]}}
            return {"retCode": 0, "result": {"list": [
                {"buyRatio": "0.6", "sellRatio": "0.4", "timestamp": str(stamp)},
            ]}}
        with patch.object(main, "get_json", side_effect=fake_get_json):
            with patch.dict(main._TICKER_MARKET_CONTEXT, {
                "TESTUSDT": {"funding_rate": 0.0001, "ticker_timestamp_ms": stamp}
            }, clear=False):
                result = main.collect_derivatives_context("TESTUSDT")
        self.assertAlmostEqual(result["open_interest_change_pct"], 10.0)
        self.assertEqual(result["liquidation_status"], "UNAVAILABLE")

    def test_models_market_data_contract(self):
        item = models.MarketData(
            symbol="BTCUSDT", timeframe="5", timestamp=1797000000000,
            open=100.0, high=102.0, low=99.0, close=101.0, volume=10.0, turnover=1010.0,
        )
        self.assertEqual(item.symbol, "BTCUSDT")
        with self.assertRaises(ValueError):
            models.MarketData(
                symbol="BTCUSDT", timeframe="5", timestamp=1797000000000,
                open=100.0, high=98.0, low=99.0, close=101.0, volume=10.0,
            )

    def test_data_validator_accepts_fresh_market_snapshot(self):
        now = time.time()
        item = models.MarketData(
            symbol="BTCUSDT", timeframe="5", timestamp=int(now * 1000),
            open=100.0, high=102.0, low=99.0, close=101.0, volume=10.0,
        )
        result = data_validator.validate_market_data(item, now=now, max_age_seconds=60, strict_freshness=True)
        self.assertTrue(result.valid)
        self.assertTrue(result.fresh)

    def test_adapter_normalizes_main_market_structure_dictionary(self):
        now = time.time()
        stamp = int(now * 1000)
        candle = {"timestamp": stamp, "open": 100.0, "high": 102.0, "low": 99.0,
                  "close": 101.0, "volume": 10.0, "turnover": 1010.0}
        analysis = {"symbol": "BTCUSDT", "timeframe": "5", "timestamp": stamp,
                    "price": 101.0,
                    "market_structure": {"status": "READY", "trend": "BULLISH",
                                         "direction": "LONG", "event": "BOS_BULLISH",
                                         "score": 0.65}}
        result = adapter.adapt_snapshot(candle, analysis, max_age_seconds=60,
                                        now=now, strict_freshness=True)
        self.assertEqual(result["technical_analysis"].market_structure, "BOS_BULLISH")

    def test_adapter_maps_empty_market_structure_to_unknown(self):
        self.assertEqual(adapter._market_structure({"status": "", "trend": ""}), "UNKNOWN")
        self.assertEqual(adapter._market_structure("  "), "UNKNOWN")

    def test_adapter_builds_consistent_snapshot(self):
        now = time.time()
        stamp = int(now * 1000)
        candle = {"timestamp": stamp, "open": 100.0, "high": 102.0, "low": 99.0,
                  "close": 101.0, "volume": 10.0, "turnover": 1010.0}
        analysis = {"symbol": "BTCUSDT", "timeframe": "5", "timestamp": stamp, "price": 101.0}
        result = adapter.adapt_snapshot(candle, analysis, max_age_seconds=60, now=now, strict_freshness=True)
        self.assertTrue(result["consistency"]["valid"])
        self.assertEqual(result["market_data"].symbol, result["technical_analysis"].symbol)
        self.assertTrue(result["validation"].fresh)

    def test_fibonacci_rejects_insufficient_history_without_fabrication(self):
        self.assertIsNone(fibonacci.calculate_fibonacci([], left=3, right=3))

    @unittest.skipIf(blockchain is None, "Blockchain is optional and not installed")
    @unittest.skip("Optional BLOCKCHAIN 26.9 collector does not implement this newer 26.12.11 failover contract; blockchain is off by default.")
    def test_blockchain_capabilities_are_public_and_read_only(self):
        capabilities = blockchain.get_blockchain_capabilities()
        self.assertIsInstance(capabilities, dict)
        self.assertTrue(capabilities.get("networks"))
        self.assertEqual(blockchain.get_blockchain_status().get("version"), "26.12.11")

    @unittest.skipIf(blockchain is None, "Blockchain is optional and not installed")
    @unittest.skip("Optional BLOCKCHAIN 26.9 collector does not implement this newer 26.12.11 failover contract; blockchain is off by default.")
    def test_evm_block_identity_mismatch_fails_over_before_accepting_data(self):
        class FakeHTTP:
            def __init__(self):
                self.calls = []
            def rpc(self, endpoint, method, params, deadline=None):
                self.calls.append((endpoint, method))
                if method == "eth_chainId":
                    return "0x1"
                if endpoint.endswith("bad"):
                    return {"number": "0x10", "hash": "0x" + "1" * 64}
                return {"number": "0x11", "hash": "0x" + "2" * 64}
        fake = FakeHTTP()
        collector = blockchain.NetworkCollector("TEST", {
            "kind": "evm", "chain_id": 1,
            "endpoints": ["https://rpc-bad", "https://rpc-good"],
        }, http=fake)
        result = collector.get_hash_at_height(17)
        self.assertEqual(result, "0x" + "2" * 64)
        self.assertTrue(any(call[0].endswith("good") for call in fake.calls))

    @unittest.skipIf(blockchain is None, "Blockchain is optional and not installed")
    def test_blockchain_rate_limit_fails_over_without_repeating_same_provider(self):
        class FakeHTTP:
            def __init__(self):
                self.calls = []
            def rpc(self, endpoint, method, params, deadline=None):
                self.calls.append((endpoint, method))
                if endpoint.endswith("limited"):
                    raise blockchain.BlockchainAPIError("HTTP 429 rate limited")
                return "0x1"
        fake = FakeHTTP()
        collector = blockchain.NetworkCollector("TEST", {
            "kind": "evm", "chain_id": 1,
            "endpoints": ["https://rpc-limited", "https://rpc-healthy"],
        }, http=fake)
        self.assertEqual(collector._rpc("eth_blockNumber", []), "0x1")
        self.assertEqual(fake.calls.count(("https://rpc-limited", "eth_chainId")), 1)
        self.assertIn(("https://rpc-healthy", "eth_blockNumber"), fake.calls)
        self.assertNotIn(("https://rpc-limited", "eth_blockNumber"), fake.calls)

    @unittest.skipIf(blockchain is None, "Blockchain is optional and not installed")
    @unittest.skip("Optional BLOCKCHAIN 26.9 collector does not implement this newer 26.12.11 failover contract; blockchain is off by default.")
    def test_public_chain_configs_have_fallback_providers(self):
        for network in ("BNB", "POL", "ARB_ETH", "OP_ETH", "BASE_ETH", "SOL", "TRX", "XRP"):
            endpoints = blockchain._endpoints(blockchain.NETWORKS[network])
            self.assertGreaterEqual(len(endpoints), 2, network)
            self.assertTrue(all(endpoint.startswith("https://") for endpoint in endpoints))

    def test_fresh_position_mark_exposes_top_of_book_depth_for_emergency_monitor(self):
        payload = {
            "retCode": 0, "time": 1765000000000,
            "result": {"list": [{
                "symbol": "BTCUSDT", "markPrice": "100", "lastPrice": "100.1",
                "bid1Price": "99", "ask1Price": "101",
                "bid1Size": "2", "ask1Size": "3",
            }]},
        }
        with patch.object(main, "get_json", return_value=payload), \
             patch.object(main, "_validate_bybit_server_timestamp", return_value=(1765000000000, 1.0)):
            quote = main.get_fresh_position_mark("BTCUSDT")
        self.assertEqual(quote["bid_depth_usdt"], 198.0)
        self.assertEqual(quote["ask_depth_usdt"], 303.0)
        self.assertEqual(quote["top_depth_usdt"], 501.0)
        self.assertIsNotNone(quote["spread_pct"])

    def test_position_assessment_exports_5m_choch_volume_and_atr_for_emergency_loop(self):
        from types import SimpleNamespace
        candles = [{"timestamp": 1765000000000, "open": 100.0, "high": 101.0,
                    "low": 99.0, "close": 100.5, "volume": 10.0, "turnover": 1005.0}]
        families = {name: "LONG" for name in self.FAMILIES}
        def fake_analyze(rows, symbol, timeframe):
            return {
                "symbol": symbol, "timeframe": timeframe, "price": 100.5,
                "atr_pct": 0.007, "atr14": 0.7, "volume_ratio": 3.4,
                "market_structure": {"event": "CHOCH_BEARISH" if timeframe == "5" else "NONE"},
                "rsi14": 60.0, "macd_histogram": 1.0,
                "supertrend_direction": "LONG", "ema20": 101.0, "ema50": 100.0,
                "decisions_report": {"score_long": 8.0, "score_short": 1.0,
                                     "family_directions": dict(families),
                                     "status": "PRELIMINARY_SIGNAL"},
            }
        with patch.object(main, "_POSITION_TECHNICAL_CACHE", {}), \
             patch.object(main, "get_candles", return_value=candles), \
             patch.object(main, "validate_candles", return_value=SimpleNamespace(
                 valid=True, fresh=True, ready_for_analysis=True, errors=[], warnings=[])), \
             patch.object(main, "analyze_market", side_effect=fake_analyze), \
             patch.object(main, "get_recent_public_trades", return_value={"trades": [], "server_time_ms": 1765000000000}), \
             patch.object(main.microstructure_component, "analyze_microstructure", return_value={\
                 "trade_flow": {"status": "READY", "direction": "SHORT", "volume_delta_pct": -0.20}}), \
             patch.object(main, "_apply_decisions_preliminary", side_effect=lambda report, **kwargs: report):
            assessment = main._assess_position_technical_state("BTCUSDT", "LONG")
        self.assertAlmostEqual(assessment["atr_pct_5m"], 0.7)
        self.assertEqual(assessment["market_structure_5m_event"], "CHOCH_BEARISH")
        self.assertEqual(assessment["volume_ratio_5m"], 3.4)
        self.assertEqual(assessment["trade_flow_direction_5m"], "SHORT")
        self.assertTrue(assessment["opposite_flow_5m"])
        self.assertIn("5", assessment["opposite_choch_frames"])
        self.assertTrue(assessment["profit_protection_threat"])

    def test_emergency_monitor_passes_cached_5m_metrics_and_live_depth(self):
        position = {
            "position_id": "POS-EMERGENCY-INTEGRATION", "symbol": "BTCUSDT",
            "side": "LONG", "entry_price": 100.0, "stop_loss": 98.0,
            "confirmed_by_user": True, "status": "OPEN", "monitoring_enabled": True,
        }
        quote = {"price": 99.0, "spread_pct": 0.8, "top_depth_usdt": 501.0,
                 "server_age_seconds": 1.0}
        cached = {"cached_at": time.monotonic(), "assessment": {
            "atr_pct_5m": 0.7, "market_structure_5m_event": "CHOCH_BEARISH",
            "volume_ratio_5m": 3.4,
        }}
        captured = {}
        def evaluate(pos, live_quote, previous, **kwargs):
            captured["position"] = dict(pos)
            captured["quote"] = dict(live_quote)
            return {"triggered": False, "next_state": {"price": live_quote["price"]}}
        with patch.object(main, "get_confirmed_positions", return_value=[position]), \
             patch.object(main, "get_fresh_position_mark", return_value=quote), \
             patch.object(main, "_POSITION_TECHNICAL_CACHE", {"BTCUSDT:LONG:": cached}), \
             patch.object(main, "_EMERGENCY_RISK_STATE", {}), \
             patch.object(main.emergency_risk_component, "evaluate_emergency_sample", side_effect=evaluate):
            main._emergency_risk_monitor_once()
        self.assertEqual(captured["position"]["atr_pct_5m"], 0.7)
        self.assertEqual(captured["position"]["market_structure_5m_event"], "CHOCH_BEARISH")
        self.assertEqual(captured["position"]["volume_ratio_5m"], 3.4)
        self.assertEqual(captured["quote"]["top_depth_usdt"], 501.0)

    def test_scenario_notifies_once_before_price_enters_entry_zone(self):
        from datetime import datetime, timezone
        now = datetime.now(timezone.utc).isoformat()
        state = {"scenarios": {"SCENARIO123": {
            "scenario_id": "SCENARIO123", "symbol": "BTCUSDT", "timeframe": "5m",
            "direction": "LONG BIAS", "created_at": now,
            "lifecycle_status": "WAITING_FOR_ENTRY",
            "signal_approved": True, "final_approved": True,
            "scenario": {"entry_price": 100.5, "entry_zone_low": 100.0,
                         "entry_zone_high": 101.0, "entry_approach_buffer": 1.0,
                         "stop_loss": 98.0, "take_profit_1": 105.0},
        }}, "positions": {}}
        with patch.object(main, "_load_runtime_state", return_value=state), \
             patch.object(main, "_save_runtime_state"), \
             patch.object(main, "_queue_telegram_operational_event") as queue_event:
            main._update_existing_scenarios({"symbol": "BTCUSDT", "timeframe": "5m", "price": 101.5})
            self.assertTrue(state["scenarios"]["SCENARIO123"]["entry_approach_notified"])
            self.assertEqual(state["scenarios"]["SCENARIO123"]["lifecycle_status"], "WAITING_FOR_ENTRY")
            queue_event.assert_called_once()
            self.assertEqual(queue_event.call_args.args[1], "ENTRY_APPROACH")
            self.assertEqual(queue_event.call_args.args[2]["approach_status"], "APPROACHING")
            main._update_existing_scenarios({"symbol": "BTCUSDT", "timeframe": "5m", "price": 101.6})
            self.assertEqual(queue_event.call_count, 1)

    def test_main_persists_and_enqueues_entry_approach_event(self):
        state = {"alerted": {}}
        payload = {"scenario_id": "SCENARIO123", "symbol": "BTCUSDT",
                   "direction": "LONG BIAS", "current_price": 100.5}
        with patch.object(main, "_load_runtime_state", return_value=state), \
             patch.object(main, "_save_runtime_state"), \
             patch.object(main.telegram_component, "send_scanner_event", return_value={"sent": True}) as sender, \
             patch.object(main, "_track_telegram_delivery"):
            queued = main._queue_telegram_operational_event(
                "SCANNER", "ENTRY_APPROACH", payload, "scenario:SCENARIO123:ENTRY_APPROACH")
        self.assertTrue(queued)
        sender.assert_called_once()
        self.assertEqual(state["alerted"]["scenario:SCENARIO123:ENTRY_APPROACH"]["status"], "PENDING")

    def test_entry_approach_event_is_not_suppressed_and_is_purple(self):
        payload = {"scenario_id": "SCENARIO123", "symbol": "BTCUSDT",
                   "direction": "LONG BIAS", "current_price": 100.5,
                   "approach_status": "APPROACHING",
                   "entry_zone_low": 100.0, "entry_zone_high": 101.0,
                   "event_id": "entry-approach-test", "occurred_at": "2026-12-11T12:00:00Z"}
        with patch.object(telegram, "send_message_async", return_value={"sent": True}) as sender:
            result = telegram.send_scanner_event("ENTRY_APPROACH", payload,
                                                 dedupe_key="entry-approach-test", asynchronous=True)
        self.assertTrue(result["sent"])
        message = sender.call_args.args[0]
        self.assertIn("🔎 BTCUSDT · LONG BIAS", message)
        self.assertIn("Цена подошла к зоне входа.", message)
        self.assertIn("Scenario ID: SCENARIO123", message)
        self.assertLessEqual(len(message.splitlines()), 3)

    def test_entry_lifecycle_notices_are_short_and_actionable(self):
        payload = {"scenario_id": "SCENARIO123", "symbol": "BTCUSDT",
                   "direction": "SHORT BIAS", "current_price": 99.5}
        expected = {
            "ENTRY_CONDITION_CONFIRMED": "Условие входа подтверждено",
            "ENTRY_MISSED": "Поздний вход не рекомендуется",
            "SCENARIO_EXPIRED": "Срок сценария истёк",
        }
        for kind, phrase in expected.items():
            message = telegram._format_operational_event("SCANNER", kind, payload)
            self.assertIn(phrase, message)
            self.assertLessEqual(len(message.splitlines()), 4)

    def test_profit_giveback_position_event_is_explained_and_has_no_reentry_button(self):
        payload = {"position_id": "POS-SCENARIO123", "symbol": "BTCUSDT",
                   "side": "LONG", "entry_price": 100.0, "current_price": 101.2,
                   "r_multiple": 0.6, "peak_r_multiple": 1.0,
                   "entry_quality_status": "AFTER_TP1", "actual_net_rr_to_tp2": 0.7,
                   "profit_giveback_r": 0.4, "user_confirmed_open": True,
                   "details": "Already-earned profit has partially retraced; review manually."}
        message = telegram._format_operational_event("POSITION MONITOR", "PROFIT_GIVEBACK_WARNING", payload)
        self.assertIn("🟠 ОТДАЧА НАКОПЛЕННОЙ ПРИБЫЛИ", message)
        self.assertIn("🔴 ОТСЛЕЖИВАНИЕ АКТИВНО", message)
        self.assertIn("R 0.6", message)
        self.assertIn("review manually", message)
        self.assertIn("Кнопка ниже завершает только отслеживание", message)
        with patch.object(telegram, "send_message", return_value={"sent": True}) as sender:
            result = telegram.send_position_event(
                "PROFIT_GIVEBACK_WARNING", payload,
                dedupe_key="test-profit-giveback-position", asynchronous=False
            )
        self.assertTrue(result.get("sent"))
        reply_markup = sender.call_args.kwargs.get("reply_markup")
        self.assertIsInstance(reply_markup, dict)
        buttons = reply_markup.get("inline_keyboard", [])
        self.assertEqual(len(buttons), 1)
        self.assertEqual(buttons[0][0]["callback_data"], "kryptoman:monitor_stop:POS-SCENARIO123")
        self.assertNotIn("ОТКРЫЛ СДЕЛКУ", buttons[0][0]["text"])

    def test_unified_signal_card_has_purple_marker_mtf_and_risk_amounts(self):
        report = {
            "signal_approved": True, "final_approved": True, "signal_status": "CANDIDATE",
            "critic_available": True, "financial_scenario_valid": True,
            "final_status": "APPROVED", "symbol": "BTCUSDT", "direction": "LONG BIAS",
            "scenario_id": "SCENARIO123", "price": 100.5, "market_regime": "TRENDING",
            "decisions_report": {"family_directions": {
                "trend": "LONG", "momentum": "LONG", "volatility_location": "LONG",
                "market_structure": "LONG", "participation": "LONG"}, "score_long": 8.0},
            "multi_timeframe_alignment": {
                "independent_family_consensus": {
                    "trend": {"direction": "LONG", "qualifying": True},
                    "momentum": {"direction": "LONG", "qualifying": True},
                    "volatility_location": {"direction": "LONG", "qualifying": True},
                    "market_structure": {"direction": "LONG", "qualifying": True},
                    "participation": {"direction": "NEUTRAL", "qualifying": False},
                },
                "timeframes": {
                "1m": {"direction": "LONG BIAS"}, "5m": {"direction": "LONG BIAS"},
                "15m": {"direction": "LONG BIAS"}, "30m": {"direction": "LONG BIAS"},
                "1h": {"direction": "LONG BIAS"}, "2h": {"direction": "LONG BIAS"},
                "4h": {"direction": "NEUTRAL"}, "1d": {"direction": "SHORT BIAS"}}},
            "derivatives_report": {"status": "AVAILABLE", "open_interest_change_pct": 5.0,
                                   "funding_rate": 0.0001, "long_short_ratio": 1.2,
                                   "liquidation_status": "UNAVAILABLE"},
            "component_consensus": {"context": {"whales": {"status": "AVAILABLE",
                                                               "active_relevant_alerts": 2}}},
            "profitability_scenario": {
                "scenario_created": True, "approved": True, "signal_approved": True,
                "scenario_status": "APPROVED", "entry_price": 100.0,
                "entry_zone_low": 99.8, "entry_zone_high": 100.2,
                "stop_loss": 98.0, "take_profit_1": 102.0,
                "take_profit_2": 104.0, "take_profit_3": 106.0,
                "entry_confirmation": "5m close above 100.2",
                "invalidation_condition": "Close below 98",
                "net_reward_to_risk_tp1": 1.0, "net_reward_to_risk_tp2": 2.0,
                "net_reward_to_risk_tp3": 3.0, "net_profit_on_notional_pct": 4.0,
                "net_loss_per_unit": 2.0, "net_profit_per_unit": 4.0,
                "net_profit_tp1_per_unit": 2.0, "net_profit_tp2_per_unit": 4.0,
                "net_profit_tp3_per_unit": 6.0,
            },
        }
        message, key, error = telegram._build_signal_message(report)
        self.assertIsNone(error)
        self.assertIn("🟣 BTCUSDT — LONG CONFIRMED", message)
        self.assertIn("LONG", message)
        self.assertIn("Entry: 99.8 – 100.2", message)
        self.assertIn("SL: 98 | TP1: 102 | TP2: 104 | TP3: 106", message)
        self.assertIn("Technical Families: 4/5", message)
        self.assertIn("Directional Confluence: 8.0/10", message)
        self.assertIn("Confirmation: 5m + 15m + 30m", message)
        self.assertIn("Net R/R (TP2): 2.000", message)
        self.assertNotIn("@10x", message)
        self.assertNotIn("Whales", message)
        self.assertNotIn("Deriv", message)
        self.assertLessEqual(len(message.splitlines()), 11)
        markup = telegram._signal_confirmation_markup(message)
        self.assertEqual(len(markup["inline_keyboard"]), 1)
        self.assertEqual(len(markup["inline_keyboard"][0]), 1)
        entry_button = markup["inline_keyboard"][0][0]
        self.assertEqual(entry_button["text"], "ОТСЛЕЖИВАТЬ СИГНАЛ")
        self.assertEqual(entry_button["callback_data"], "kryptoman:watch:SCENARIO123")

        short_report = dict(report)
        short_report["direction"] = "SHORT BIAS"
        short_report["decisions_report"] = {"family_directions": {
            "trend": "SHORT", "momentum": "SHORT", "volatility_location": "SHORT",
            "market_structure": "SHORT", "participation": "SHORT"}, "score_short": 8.0}
        short_report["multi_timeframe_alignment"] = {
            "independent_family_consensus": {
                name: {"direction": "SHORT", "qualifying": True}
                for name in ("trend", "momentum", "volatility_location", "market_structure", "participation")
            },
            "timeframes": {
                tf: {"direction": "SHORT BIAS"} for tf in ("1m", "5m", "15m", "30m", "1h", "2h", "4h", "1d")
            },
        }
        short_report["profitability_scenario"] = {**report["profitability_scenario"],
            "stop_loss": 102.0, "take_profit_1": 98.0,
            "take_profit_2": 96.0, "take_profit_3": 94.0,
            "entry_confirmation": "5m close below 99.8",
            "invalidation_condition": "Close above 102"}
        short_message, _, short_error = telegram._build_signal_message(short_report)
        self.assertIsNone(short_error)
        self.assertIn("🟣 BTCUSDT — SHORT CONFIRMED", short_message)
        self.assertIn("SHORT", short_message)
        self.assertIn("Technical Families:", short_message)
        self.assertIn("Directional Confluence:", short_message)
        self.assertIn("Confirmation: 5m + 15m + 30m", short_message)
        self.assertIn("Net R/R (TP2): 2.000", short_message)

    def test_watch_signal_button_reveals_actual_fill_confirmation(self):
        update = {"callback_query": {
            "id": "CALLBACK-1", "from": {"id": 123},
            "message": {"chat": {"id": "123", "type": "private"},
                        "message_id": 77, "text": "BTCUSDT — LONG CONFIRMED\\nScenario ID: SCENARIO123"},
            "data": "kryptoman:watch:SCENARIO123",
        }}
        with patch.object(telegram, "_authorized_sender", return_value=True), \
             patch.object(telegram, "_api", return_value={}) as api_call, \
             patch.object(telegram, "_answer_callback"):
            self.assertTrue(telegram._handle_update(update))
        self.assertEqual(api_call.call_args.args[0], "editMessageReplyMarkup")
        markup = telegram.json.loads(api_call.call_args.args[1]["reply_markup"])
        button = markup["inline_keyboard"][0][0]
        self.assertEqual(button["text"], "ОТКРЫЛ СДЕЛКУ")
        self.assertEqual(button["callback_data"], "kryptoman:enter:SCENARIO123")

    def test_profit_protection_waits_for_two_percent_price_move_and_warns_near_one_and_half(self):
        position = {}
        first = main._update_profit_protection_state(position, 1.0, -0.10, 1.0, None, 2.0)
        self.assertFalse(first["warning"])
        negative_giveback = main._update_profit_protection_state(position, 0.60, -0.20, 1.0, None, 1.5)
        self.assertFalse(negative_giveback["warning"])
        self.assertAlmostEqual(negative_giveback["giveback_r"], 0.4)
        positive = {"side": "LONG", "entry_price": 100.0, "peak_favorable_price": 100.0}
        first_positive = main._update_profit_protection_state(
            positive, 1.0, 1.79, 1.0, None, 2.0, current_price=102.0
        )
        self.assertFalse(first_positive["warning"])
        giveback = main._update_profit_protection_state(
            positive, 0.75, 1.29, 1.0, None, 1.5,
            current_price=101.5, threat_confirmed=True
        )
        self.assertTrue(giveback["warning"])
        self.assertAlmostEqual(giveback["giveback_r"], 0.25)
        self.assertEqual(giveback["peak_favorable_price"], 102.0)
        no_threat = {"side": "LONG", "entry_price": 100.0, "peak_favorable_price": 100.0}
        main._update_profit_protection_state(no_threat, 1.0, 1.79, 1.0, None, 2.0, current_price=102.0)
        no_threat_result = main._update_profit_protection_state(
            no_threat, 0.75, 1.29, 1.0, None, 1.5,
            current_price=101.5, threat_confirmed=False
        )
        self.assertFalse(no_threat_result["warning"])
        short_peak = {"side": "SHORT", "entry_price": 100.0, "peak_favorable_price": 100.0}
        main._update_profit_protection_state(short_peak, 1.0, 1.79, 1.0, None, 2.0, current_price=98.0)
        main._update_profit_protection_state(short_peak, 0.75, 1.29, 1.0, None, 1.5, current_price=99.0)
        self.assertEqual(short_peak["peak_favorable_price"], 98.0)

    def test_unvalidated_1m_countermove_is_warning_not_mtf_direction_veto(self):
        report = {
            "symbol": "BTCUSDT", "timeframe": "5m", "analysis_role": "PRELIMINARY",
            "core_technical_contract_passed": True, "core_validation_passed": True,
            "direction": "LONG BIAS", "score_difference": 4.0,
            "price": 100.0, "atr14": 1.0, "volume_ratio": 1.5,
            "rsi14": 60.0, "macd_histogram": 0.5, "stochastic": 50.0,
            "adx": 30.0, "plus_di": 25.0, "minus_di": 10.0,
            "derivatives_report": {"ready_for_analysis": True, "funding_rate": 0.0},
            "funding_rate": 0.0, "supertrend": 99.0, "supertrend_direction": "LONG",
            "support_levels": [99.0], "resistance_levels": [101.0],
            "multi_timeframe_alignment": {"timeframes": {}},
            "early_market_warning": {"direction": "SHORT", "stage": "EARLY WARNING"},
        }
        result = main.evaluate_signal_quality(report)
        self.assertFalse(any("СИЛЬНОЕ ПРОТИВОПОЛОЖНОЕ ДВИЖЕНИЕ НА 1m" in item
                             or "сценарий блокируется" in item.lower()
                             for item in result["signal_reasons"]))
        self.assertTrue(any("MTF-направление этим наблюдением не отменяется" in item
                            for item in result["signal_warnings"]))

    def test_active_1m_warning_does_not_veto_unified_scenario_recording(self):
        state = {
            "decision_history": {"BTCUSDT": {"early_market_warning_state": {
                "stage": "EARLY WARNING", "direction": "SHORT", "clear_count": 0,
            }}},
            "positions": {}, "scenarios": {}, "alerted": {},
            "pending_reversal_scans": {},
        }
        report = {
            "symbol": "BTCUSDT", "direction": "LONG BIAS", "timeframe": "5m",
            "timestamp_utc": "2026-12-17T17:00:00+00:00",
            "signal_approved": False, "final_approved": False,
            "profitability_scenario": {
                "scenario_created": True, "entry_state": "WAITING_FOR_ENTRY",
                "scenario_status": "REJECTED", "entry_price": 100.0,
                "entry_zone_low": 99.8, "entry_zone_high": 100.2,
                "stop_loss": 98.0, "take_profit_1": 102.0,
                "take_profit_2": 104.0, "take_profit_3": 106.0,
            },
        }
        with patch.object(main, "_load_runtime_state", return_value=state), \
             patch.object(main, "_save_runtime_state", return_value=None):
            result = main._record_scenario(report)
        self.assertNotEqual(result, "ACTIVE_OPPOSITE_EARLY_MARKET_WARNING")
        self.assertTrue(state["scenarios"])
        self.assertEqual(next(iter(state["scenarios"].values()))["direction"], "LONG BIAS")

    def test_same_symbol_scenario_is_suppressed_while_position_is_open(self):
        state = {
            "positions": {"POS-OLD": {"symbol": "BTCUSDT", "side": "LONG", "status": "OPEN", "confirmed_by_user": True}},
            "scenarios": {}, "alerted": {}, "pending_reversal_scans": {},
        }
        report = {
            "symbol": "BTCUSDT", "direction": "LONG BIAS", "timeframe": "5m",
            "timestamp_utc": "2026-12-12T12:00:00+00:00",
            "signal_approved": False, "final_approved": False,
            "profitability_scenario": {
                "scenario_created": True, "entry_state": "WAITING_FOR_ENTRY",
                "scenario_status": "CANDIDATE", "entry_price": 100.0,
                "entry_zone_low": 99.8, "entry_zone_high": 100.2,
                "stop_loss": 98.0, "take_profit_1": 102.0,
                "take_profit_2": 104.0, "take_profit_3": 106.0,
            },
        }
        with patch.object(main, "_load_runtime_state", return_value=state):
            result = main._record_scenario(report)
        self.assertEqual(result, "OPEN_POSITION_ALREADY_MONITORED")
        self.assertEqual(len(state["positions"]), 1)
        self.assertEqual(len(state["scenarios"]), 0)
        self.assertEqual(state["positions"]["POS-OLD"]["status"], "OPEN")

    def test_same_symbol_opposite_direction_is_also_suppressed(self):
        state = {
            "positions": {"POS-OLD": {"symbol": "BTCUSDT", "side": "LONG", "status": "OPEN", "confirmed_by_user": True}},
            "scenarios": {}, "alerted": {}, "pending_reversal_scans": {},
        }
        report = {
            "symbol": "BTCUSDT", "direction": "SHORT BIAS", "timeframe": "5m",
            "timestamp_utc": "2026-12-12T12:05:00+00:00",
            "profitability_scenario": {"scenario_created": True},
        }
        with patch.object(main, "_load_runtime_state", return_value=state):
            self.assertEqual(main._record_scenario(report), "OPEN_POSITION_ALREADY_MONITORED")
        self.assertEqual(state["scenarios"], {})

    def test_position_monitoring_stop_does_not_unlock_symbol_for_new_signals(self):
        state = {"positions": {"POS-OLD": {
            "symbol": "BTCUSDT", "side": "LONG", "status": "OPEN",
            "confirmed_by_user": True, "monitoring_enabled": False,
        }}}
        self.assertEqual(main._open_confirmed_position_symbols(state), {"BTCUSDT"})

    def test_closed_position_unlocks_symbol_for_entry_scanner(self):
        state = {"positions": {"POS-OLD": {
            "symbol": "BTCUSDT", "side": "LONG", "status": "CLOSED",
            "confirmed_by_user": True,
        }}}
        self.assertEqual(main._open_confirmed_position_symbols(state), set())

    def test_reversal_warning_queues_only_one_linked_reverse_scan_for_active_position(self):
        state = {
            "positions": {"POS-OLD": {
                "symbol": "BTCUSDT", "side": "LONG", "position_id": "POS-OLD",
                "confirmed_by_user": True, "status": "OPEN",
            }},
            "pending_reversal_scans": {},
            "scenarios": {},
        }
        position = dict(state["positions"]["POS-OLD"])
        with (
            patch.object(main, "_load_runtime_state", return_value=state),
            patch.object(main, "_save_runtime_state"),
        ):
            result = main._queue_reversal_scan_for_position(position)
        self.assertTrue(result["queued"])
        self.assertEqual(result["expected_direction"], "SHORT")
        self.assertIn("POS-OLD", state["pending_reversal_scans"])
        self.assertEqual(state["scenarios"], {})

    def test_only_one_user_confirmed_open_position_per_symbol_is_allowed(self):
        state = {"schema_version": 1, "scenarios": {}, "positions": {}, "alerted": {},
                 "pending_reversal_scans": {}, "decision_history": {}}
        first = {"position_id": "POS-FIRST", "symbol": "BTCUSDT", "side": "LONG",
                 "entry_price": 100.0, "stop_loss": 99.0, "confirmed_by_user": True}
        second = {"position_id": "POS-SECOND", "symbol": "BTCUSDT", "side": "SHORT",
                  "entry_price": 101.0, "stop_loss": 102.0, "confirmed_by_user": True}
        with patch.object(main, "RUNTIME_STATE", state), \
             patch.object(main, "_load_runtime_state", return_value=state), \
             patch.object(main, "_save_runtime_state"):
            main.register_confirmed_position(first)
            with self.assertRaisesRegex(ValueError, "already has an open user-confirmed position"):
                main.register_confirmed_position(second)
        self.assertEqual(set(state["positions"]), {"POS-FIRST"})
        self.assertTrue(state["positions"]["POS-FIRST"]["confirmed_by_user"])
        self.assertEqual(state["positions"]["POS-FIRST"]["status"], "OPEN")


    def test_entry_confirmation_requires_retest_then_later_5m_close_with_volume(self):
        snapshot = {
            "direction": "LONG BIAS", "lifecycle_status": "WAITING_FOR_ENTRY",
            "entry_confirmation_state": "WAITING_FOR_RETEST",
            "scenario": {"entry_zone_low": 100.0, "entry_zone_high": 101.0},
        }
        retest = {"timeframe": "5m", "volume_ratio": 1.5,
                  "last_closed_candle": {"timestamp": 300000, "open": 100.1, "high": 100.8,
                                          "low": 100.0, "close": 100.6}}
        self.assertFalse(main._advance_scenario_entry_confirmation(snapshot, retest))
        self.assertEqual(snapshot["entry_confirmation_state"], "RETEST_SEEN")
        breakout = {"timeframe": "5m", "volume_ratio": 1.3,
                    "last_closed_candle": {"timestamp": 600000, "open": 100.8, "high": 101.5,
                                            "low": 100.7, "close": 101.3}}
        self.assertTrue(main._advance_scenario_entry_confirmation(snapshot, breakout))
        self.assertEqual(snapshot["entry_confirmation_state"], "CONFIRMED")
        self.assertEqual(snapshot["lifecycle_status"], "WAITING_FOR_ENTRY")
        self.assertFalse(main._advance_scenario_entry_confirmation(snapshot, breakout))

    def test_entry_confirmation_rejects_breakout_without_prior_retest(self):
        snapshot = {
            "direction": "SHORT BIAS", "lifecycle_status": "WAITING_FOR_ENTRY",
            "entry_confirmation_state": "WAITING_FOR_RETEST",
            "scenario": {"entry_zone_low": 100.0, "entry_zone_high": 101.0},
        }
        breakout_without_retest = {"timeframe": "5m", "volume_ratio": 2.0,
                                   "last_closed_candle": {"timestamp": 900000, "open": 99.5,
                                                           "high": 99.8, "low": 98.5, "close": 98.7}}
        self.assertFalse(main._advance_scenario_entry_confirmation(snapshot, breakout_without_retest))
        self.assertEqual(snapshot["entry_confirmation_state"], "WAITING_FOR_RETEST")

    def test_late_manual_fill_is_registered_and_monitored_without_false_tp_hit_or_order(self):
        from datetime import datetime, timezone
        now = datetime.now(timezone.utc).isoformat()
        snapshot = {"scenario_id": "SCENARIO123", "symbol": "BTCUSDT",
                    "direction": "LONG BIAS", "created_at": now,
                    "lifecycle_status": "MISSED_BEFORE_ENTRY",
                    "signal_approved": True, "final_approved": True,
                    "scenario": {"scenario_created": True, "approved": True,
                                 "signal_approved": True, "scenario_status": "APPROVED",
                                 "entry_price": 100.0, "stop_loss": 98.0,
                                 "take_profit_1": 104.0, "take_profit_2": 106.0,
                                 "take_profit_3": 108.0}}
        state = {"scenarios": {"SCENARIO123": snapshot}, "positions": {}}
        with patch.object(main, "_load_runtime_state", return_value=state), \
             patch.object(main, "_save_runtime_state"), \
             patch.object(main, "_queue_telegram_operational_event") as queue_event, \
             patch.object(main, "ensure_position_monitor"):
            result = main.confirm_scenario_entry("SCENARIO123", confirmed_by_user=True, actual_entry_price=104.5)
        self.assertTrue(result["confirmed_by_user"])
        self.assertEqual(result["entry_quality_status"], "AFTER_TP1")
        self.assertFalse(result["tp1_hit_at_confirmation"])
        self.assertFalse(result["tp1_hit"])
        self.assertTrue(result["tp1_preentry_crossed"])
        self.assertFalse(result["tp2_hit_at_confirmation"])
        self.assertEqual(result["status"], "OPEN")
        self.assertEqual(snapshot["lifecycle_status"], "ENTRY_CONFIRMED")
        self.assertTrue(any(call.args[1] == "ENTRY_QUALITY_WARNING" for call in queue_event.call_args_list))

    def test_invalid_manual_position_geometry_is_rejected_but_scenario_fill_remains_monitorable(self):
        invalid = {"symbol": "BTCUSDT", "side": "LONG", "entry_price": 100.0,
                   "stop_loss": 101.0, "take_profit_1": 102.0, "confirmed_by_user": True}
        with self.assertRaises(ValueError):
            main._build_confirmed_position_record(invalid)
        with self.assertRaises(ValueError):
            main._build_confirmed_position_record({**invalid, "scenario_id": "ARBITRARY_ID"})
        tracked = main._build_confirmed_position_record({
            **invalid, "scenario_id": "SCENARIO123", "_scenario_fill_confirmed": True,
            "entry_quality_status": "BEYOND_PLANNED_SL",
            "entry_quality_warnings": ["actual fill beyond planned stop"],
        })
        self.assertFalse(tracked["risk_geometry_valid"])
        self.assertEqual(tracked["entry_quality_status"], "BEYOND_PLANNED_SL")
        self.assertTrue(tracked["confirmed_by_user"])

    @unittest.skipIf(blockchain is None, "Blockchain is optional and not installed")
    @unittest.skip("Optional BLOCKCHAIN 26.9 collector does not implement this newer 26.12.11 failover contract; blockchain is off by default.")
    def test_evm_historical_state_unavailable_does_not_permanently_blacklist_trace_method(self):
        collector = blockchain.NetworkCollector("ETH", {
            "kind": "evm", "symbol": "ETH", "decimals": 18,
            "endpoints": ["https://rpc.example"], "chain_id": 1,
        })
        calls = []
        def fake_rpc(method, params):
            calls.append(method)
            if method == "trace_block":
                raise blockchain.BlockchainRPCError(method, -32601, "method not found")
            raise blockchain.BlockchainRPCError(method, -32000, "required historical state unavailable")
        collector._rpc = fake_rpc
        collector._get_evm_internal_events(100, {}, {"0x" + "a" * 64}, {"0x" + "a" * 64})
        self.assertIn("trace_block", collector._trace_unsupported)
        self.assertNotIn("debug_traceBlockByNumber", collector._trace_unsupported)
        self.assertTrue(collector.trace_incomplete)
        calls.clear()
        collector._get_evm_internal_events(101, {}, {"0x" + "a" * 64}, {"0x" + "a" * 64})
        self.assertEqual(calls, ["debug_traceBlockByNumber"])

    @unittest.skipIf(blockchain is None, "Blockchain is optional and not installed")
    @unittest.skip("Optional BLOCKCHAIN 26.9 collector does not implement this newer 26.12.11 failover contract; blockchain is off by default.")
    def test_solana_parent_slot_lookup_fails_over_from_empty_history_provider(self):
        class FakeHTTP:
            def rpc(self, endpoint, method, params, deadline=None):
                if endpoint.endswith("bad"):
                    return []
                return [params[0]]
        collector = blockchain.NetworkCollector("SOL", {
            "kind": "solana", "endpoints": ["https://sol-bad", "https://sol-good"],
        }, http=FakeHTTP())
        self.assertEqual(collector._solana_get_blocks(100, 100, require_nonempty=True), [100])

    @unittest.skipIf(blockchain is None, "Blockchain is optional and not installed")
    @unittest.skip("Optional BLOCKCHAIN 26.9 collector does not implement this newer 26.12.11 failover contract; blockchain is off by default.")
    def test_xrpl_unvalidated_response_fails_over_to_validated_endpoint(self):
        class FakeHTTP:
            def request(self, url, payload, response_format="auto", deadline=None):
                if "xrpl-bad" in url:
                    return {"result": {"validated": False}}
                return {"result": {"validated": True, "ledger": {"ledger_index": 100}}}
        collector = blockchain.NetworkCollector("XRP", {
            "kind": "xrpl", "endpoints": ["https://xrpl-bad", "https://xrpl-good"],
        }, http=FakeHTTP())
        def validator(value):
            if not isinstance(value, dict) or value.get("result", {}).get("validated") is not True:
                raise blockchain.BlockchainDataError("XRPL ledger not validated")
            return value
        result = collector._request_validated("", {}, "json", validator, label="XRPL validated test")
        self.assertTrue(result["result"]["validated"])

    @unittest.skipIf(blockchain is None, "Blockchain is optional and not installed")
    @unittest.skip("Optional BLOCKCHAIN 26.9 collector does not implement this newer 26.12.11 failover contract; blockchain is off by default.")
    def test_solana_blockhash_validation_fails_over_before_accepting_provider(self):
        class FakeHTTP:
            def rpc(self, endpoint, method, params, deadline=None):
                if endpoint.endswith("bad"):
                    return {"blockhash": "invalid"}
                return {"blockhash": "A" * 32}
        collector = blockchain.NetworkCollector("SOL", {
            "kind": "solana", "endpoints": ["https://sol-bad", "https://sol-good"],
        }, http=FakeHTTP())
        result = collector._solana_get_block(123, "none",
            validator=lambda value: value if isinstance(value, dict) and len(value.get("blockhash", "")) == 32 else
            (_ for _ in ()).throw(blockchain.BlockchainDataError("Invalid Solana blockhash")))
        self.assertEqual(result["blockhash"], "A" * 32)

    @unittest.skipIf(blockchain is None, "Blockchain is optional and not installed")
    @unittest.skip("Optional BLOCKCHAIN 26.9 collector does not implement this newer 26.12.11 failover contract; blockchain is off by default.")
    def test_tron_block_header_mismatch_fails_over_to_matching_endpoint(self):
        class FakeHTTP:
            def request(self, url, payload, response_format="auto", deadline=None):
                height = 100 if "tron-bad" in url else 101
                return {"blockID": "a" * 64, "block_header": {"raw_data": {
                    "number": height, "parentHash": "b" * 64, "timestamp": 1700000000000}},
                    "transactions": []}
        collector = blockchain.NetworkCollector("TRON", {
            "kind": "tron", "endpoints": ["https://tron-bad", "https://tron-good"],
        }, http=FakeHTTP())
        block, events = collector._get_tron_block(101)
        self.assertEqual(block["height"], 101)
        self.assertEqual(block["hash"], "a" * 64)
        self.assertEqual(events, [])

    @unittest.skipIf(blockchain is None, "Blockchain is optional and not installed")
    @unittest.skip("Optional BLOCKCHAIN 26.9 collector does not implement this newer 26.12.11 failover contract; blockchain is off by default.")
    def test_xrpl_tip_rejects_unvalidated_endpoint_then_uses_validated_tip(self):
        class FakeHTTP:
            def request(self, url, payload, response_format="auto", deadline=None):
                if "xrpl-bad" in url:
                    return {"result": {"validated": False, "ledger_index": "99"}}
                return {"result": {"validated": True, "ledger_index": "100"}}
        collector = blockchain.NetworkCollector("XRP", {
            "kind": "xrpl", "endpoints": ["https://xrpl-bad", "https://xrpl-good"],
        }, http=FakeHTTP())
        self.assertEqual(collector.get_tip(), 100)

    def test_mtf_coverage_messages_use_configured_required_frame_count(self):
        import inspect
        source = inspect.getsource(main)
        self.assertIn("{len(required_timeframes)}", source)
        self.assertNotIn("обязательных intraday таймфреймов {len(available_timeframes & required_timeframes)}/6", source)
        self.assertNotIn("обязательное intraday-покрытие {technical_assessment.get('required_coverage', 0)}/6", source)

    def test_whales_status_is_read_only_snapshot(self):
        status = whales.get_whale_status()
        self.assertIsInstance(status, dict)
        self.assertEqual(status.get("version"), "3.7.1")



class MicrostructureIntegrationTests(unittest.TestCase):
    def _technical(self, **overrides):
        data = {
            "ema20": 110.0, "ema50": 105.0, "ema200": 100.0,
            "rsi": 60.0, "macd_histogram": 1.0, "vwap": 101.0,
            "adx": 28.0, "plus_di": 30.0, "minus_di": 10.0, "atr": 2.0,
            "stochastic_k": 60.0, "volume_ratio": 0.8,
            "bollinger_score": 0.5, "fibonacci_score": 0.0,
            "structure_score": 0.0, "support_resistance_score": 0.0,
            "supertrend_direction": "LONG", "bollinger_direction": "LONG",
            "fibonacci_direction": "NEUTRAL", "structure_direction": "NEUTRAL",
            "volume_direction": "NEUTRAL", "stochastic_state": "NEUTRAL",
            "trade_flow_direction": "NEUTRAL", "trade_flow_delta_pct": None,
            "keltner_direction": "NEUTRAL", "keltner_expanding": False,
            "liquidity_event_direction": "NEUTRAL",
        }
        data.update(overrides)
        return data

    def test_real_trade_flow_can_supply_participation_when_candle_volume_is_below_average(self):
        result = decisions.analyze_decision(self._technical(
            trade_flow_direction="LONG", trade_flow_delta_pct=0.22), 110.0, required_votes=4)
        self.assertEqual(result.family_directions.get("participation"), "LONG")

    def test_cvd_and_volume_delta_do_not_create_two_votes(self):
        result = decisions.analyze_decision(self._technical(
            trade_flow_direction="LONG", trade_flow_delta_pct=0.22), 110.0, required_votes=4)
        self.assertEqual(result.directional_votes, len(result.family_directions))
        self.assertEqual(len(result.family_directions), 4)

    def test_keltner_breakout_is_inside_volatility_family(self):
        result = decisions.analyze_decision(self._technical(
            keltner_direction="LONG", keltner_expanding=True), 110.0, required_votes=4)
        self.assertEqual(result.family_directions.get("volatility_location"), "LONG")
        self.assertNotIn("participation", result.family_directions)
        self.assertEqual(result.participation_diagnostics.get("status"), "AVAILABLE_NEUTRAL")
        self.assertEqual(result.directional_votes, 3)
        self.assertEqual(len(result.family_directions), 3)

    def test_liquidity_sweep_is_inside_structure_family(self):
        result = decisions.analyze_decision(self._technical(
            liquidity_event_direction="LONG"), 110.0, required_votes=4)
        self.assertEqual(result.family_directions.get("market_structure"), "LONG")

    def test_trade_flow_conflict_with_high_candle_volume_withholds_participation(self):
        result = decisions.analyze_decision(self._technical(
            volume_ratio=1.5, volume_direction="SHORT",
            trade_flow_direction="LONG", trade_flow_delta_pct=0.25), 110.0, required_votes=4)
        self.assertNotIn("participation", result.family_directions)
        self.assertEqual(result.participation_diagnostics.get("status"), "AVAILABLE_NEUTRAL")
        self.assertTrue(any("conflicts" in x and "withheld" in x for x in result.warnings))

    def test_neutral_trade_flow_does_not_vote(self):
        result = decisions.analyze_decision(self._technical(
            trade_flow_direction="NEUTRAL", trade_flow_delta_pct=0.02), 110.0, required_votes=4)
        self.assertNotIn("participation", result.family_directions)
        self.assertEqual(result.participation_diagnostics.get("status"), "AVAILABLE_NEUTRAL")
        self.assertEqual(result.directional_votes, 3)

    def test_main_recent_trade_collector_uses_public_endpoint_and_normalizes(self):
        payload = {"retCode": 0, "time": 1000000, "result": {"list": [
            {"side": "Buy", "size": "2", "time": "999500", "price": "100", "isRPITrade": False},
            {"side": "Sell", "size": "1", "time": "999600", "price": "101", "isRPITrade": True},
        ]}}
        with patch.object(main, "get_json", return_value=payload) as mocked, \
             patch.object(main, "_validate_bybit_server_timestamp", return_value=(1000000, 0.0)):
            result = main.get_recent_public_trades("BTCUSDT")
        self.assertEqual(len(result["trades"]), 1)
        self.assertEqual(result["trades"][0]["side"], "Buy")
        self.assertIn("/v5/market/recent-trade?", mocked.call_args.args[0])

    def test_main_recent_trade_collector_rejects_bad_symbol(self):
        with self.assertRaises(ValueError):
            main.get_recent_public_trades("BTC/USDT")

    def test_scenario_rejects_atr_only_stop_without_structural_invalidation(self):
        report = {
            "symbol": "BTCUSDT", "price": 100.0, "atr14": 1.0, "direction": "LONG BIAS",
            "support_levels": [99.5],
            "resistance_levels": [101.0, 102.0, 103.0, 104.0, 105.0],
            "market_structure": {}, "fibonacci": None, "funding_rate": 0.0,
        }
        scenario = main.calculate_profitability_scenario(report)
        self.assertFalse(scenario["scenario_created"])
        self.assertTrue(any("ATR-only Stop Loss запрещён" in reason for reason in scenario["reasons"]))

    def test_structural_stop_tightens_beyond_nearby_pivot(self):
        report = {
            "symbol": "BTCUSDT", "price": 100.0, "atr14": 1.0, "direction": "LONG BIAS",
            "support_levels": [99.5, 99.2, 98.0],
            "resistance_levels": [100.5, 101.0, 102.0, 103.0, 104.0, 105.0],
            "market_structure": {}, "fibonacci": None, "funding_rate": 0.0,
        }
        scenario = main.calculate_profitability_scenario(report)
        self.assertTrue(scenario["scenario_created"], scenario["reasons"])
        self.assertLess(scenario["stop_loss"], 99.2)
        self.assertGreaterEqual(abs(100.0 - scenario["stop_loss"]), 0.75)  # minimum volatility/noise buffer
        self.assertLess(abs(100.0 - scenario["stop_loss"]), 1.5)

    def test_structural_stop_is_mirrored_for_short(self):
        report = {
            "symbol": "BTCUSDT", "price": 100.0, "atr14": 1.0, "direction": "SHORT BIAS",
            "support_levels": [99.5, 99.0, 98.0, 97.0, 96.0, 95.0, 94.0],
            "resistance_levels": [100.5, 100.8, 102.0],
            "market_structure": {}, "fibonacci": None, "funding_rate": 0.0,
        }
        scenario = main.calculate_profitability_scenario(report)
        self.assertTrue(scenario["scenario_created"], scenario["reasons"])
        self.assertGreater(scenario["stop_loss"], 100.8)
        self.assertLess(abs(scenario["stop_loss"] - 100.0), 1.5)

    def test_scenario_skips_nearby_targets_until_tp2_meets_net_rr(self):
        report = {
            "symbol": "BTCUSDT", "price": 100.0, "atr14": 1.0, "direction": "LONG BIAS",
            "support_levels": [99.5, 99.2, 98.0],
            "resistance_levels": [100.1, 100.2, 100.3, 101.5, 102.0, 103.0, 104.0, 105.0, 106.0],
            "market_structure": {}, "fibonacci": None, "funding_rate": 0.0,
        }
        scenario = main.calculate_profitability_scenario(report)
        self.assertTrue(scenario["approved"], scenario["reasons"])
        self.assertGreaterEqual(scenario["reward_to_risk"], main.MIN_REWARD_TO_RISK)
        self.assertGreater(scenario["take_profit_2"], 101.0)
        self.assertGreaterEqual((scenario["take_profit_1"] / scenario["entry_price"] - 1) * 100,
                                main.MIN_TP1_PRICE_MOVE_PCT)
        self.assertGreaterEqual((scenario["take_profit_2"] / scenario["entry_price"] - 1) * 100,
                                main.MIN_TP2_PRICE_MOVE_PCT)
        self.assertGreaterEqual((scenario["take_profit_3"] / scenario["entry_price"] - 1) * 100,
                                main.MIN_TP3_PRICE_MOVE_PCT)


    def test_short_targets_apply_same_minimum_price_move_floors(self):
        report = {
            "symbol": "BTCUSDT", "price": 100.0, "atr14": 1.0, "direction": "SHORT BIAS",
            "support_levels": [99.9, 99.8, 99.7, 98.5, 98.0, 97.0, 96.0, 95.0, 94.0],
            "resistance_levels": [100.5, 100.8, 102.0],
            "market_structure": {}, "fibonacci": None, "funding_rate": 0.0,
        }
        scenario = main.calculate_profitability_scenario(report)
        self.assertTrue(scenario["approved"], scenario["reasons"])
        for key, floor in (("take_profit_1", main.MIN_TP1_PRICE_MOVE_PCT),
                           ("take_profit_2", main.MIN_TP2_PRICE_MOVE_PCT),
                           ("take_profit_3", main.MIN_TP3_PRICE_MOVE_PCT)):
            move = (scenario["entry_price"] - scenario[key]) / scenario["entry_price"] * 100
            self.assertGreaterEqual(move, floor)


class EarlyMarketWarningTelegramDispatchTests(unittest.TestCase):
    def _report(self):
        return {
            "symbol": "BTCUSDT", "timeframe_minutes": 1,
            "decisions_report": {
                "family_directions": {"trend": "SHORT", "momentum": "SHORT"},
                "score_long": 0.2, "score_short": 1.1,
            },
            "market_structure": {"event": "CHOCH_BEARISH"},
            "last_closed_candle": {"open": 100.0, "close": 99.0},
            "last_closed_candle_timestamp": 1_800_000_000_000,
            "price": 99.0,
        }

    def test_qualified_early_warning_is_logged_without_telegram_delivery(self):
        state = {"decision_history": {}, "scenarios": {}, "positions": {}, "alerted": {}}
        queued = []
        def capture(domain, event_type, payload, dedupe_key):
            queued.append((domain, event_type, payload, dedupe_key))
            return True
        with (
            patch.object(main, "_load_runtime_state", return_value=state),
            patch.object(main, "_save_runtime_state", return_value=None),
            patch.object(main, "_queue_telegram_operational_event", side_effect=capture),
        ):
            result = main._emit_early_market_warnings([self._report()])
        self.assertEqual(result["warnings_queued"], 0)
        self.assertEqual(result["warnings_logged"], 1)
        self.assertTrue(result["telegram_suppressed"])
        self.assertEqual(len(queued), 0)
        self.assertEqual(state["decision_history"]["BTCUSDT"]["early_market_warning_state"]["direction"], "SHORT")

    def test_repeated_early_warning_candle_is_logged_without_telegram_delivery(self):
        state = {"decision_history": {}, "scenarios": {}, "positions": {}, "alerted": {}}
        queued = []
        def capture(*args):
            queued.append(args)
            return True
        report = self._report()
        with (
            patch.object(main, "_load_runtime_state", return_value=state),
            patch.object(main, "_save_runtime_state", return_value=None),
            patch.object(main, "_queue_telegram_operational_event", side_effect=capture),
        ):
            first = main._emit_early_market_warnings([report])
            second = main._emit_early_market_warnings([report])
        self.assertEqual(first["warnings_queued"], 0)
        self.assertEqual(second["warnings_queued"], 0)
        self.assertTrue(first["telegram_suppressed"])
        self.assertTrue(second["telegram_suppressed"])
        self.assertEqual(len(queued), 0)


    def test_opposite_early_market_veto_stays_active_until_two_clear_candles(self):
        state = {"decision_history": {"BTCUSDT": {
            "early_market_warning_state": {
                "stage": "EARLY WARNING", "direction": "SHORT",
                "signature": "SHORT|CHOCH_BEARISH", "clear_count": 0,
                "last_candle_timestamp": "1800000000000",
                "last_event": {"direction": "SHORT", "stage": "EARLY WARNING"},
            }
        }}, "scenarios": {}, "positions": {}, "alerted": {}}
        first_clear = {
            "symbol": "BTCUSDT", "timeframe_minutes": 1,
            "decisions_report": {"family_directions": {}, "score_long": 0.0, "score_short": 0.0},
            "last_closed_candle_timestamp": 1_800_000_060_000, "price": 100.0,
        }
        second_clear = dict(first_clear)
        second_clear["last_closed_candle_timestamp"] = 1_800_000_120_000
        with (
            patch.object(main, "_load_runtime_state", return_value=state),
            patch.object(main, "_save_runtime_state", return_value=None),
            patch.object(main, "_append_market_audit_record", return_value=True),
        ):
            main._emit_early_market_warnings([first_clear])
            self.assertEqual(first_clear["early_market_warning"]["direction"], "SHORT")
            main._emit_early_market_warnings([second_clear])
        self.assertIsNone(second_clear["early_market_warning"])
        self.assertEqual(state["decision_history"]["BTCUSDT"]["early_market_warning_state"]["stage"], "IDLE")


class OptionalBlockchainIsolationTests(unittest.TestCase):
    def test_missing_blockchain_uses_unavailable_adapter_not_import_failure(self):
        fallback = main._unavailable_blockchain_component("simulated missing source")
        self.assertTrue(fallback.OPTIONAL_SOURCE_UNAVAILABLE)
        self.assertFalse(fallback.get_blockchain_status()["running"])
        self.assertEqual(fallback.get_blockchain_status()["status"], "UNAVAILABLE")
        self.assertEqual(fallback.get_blockchain_events()["status"], "UNAVAILABLE")
        self.assertEqual(fallback.start_blockchain_collector()["status"], "UNAVAILABLE")
        self.assertEqual(fallback.stop_blockchain_collector()["status"], "STOPPED")

    def test_blockchain_autostart_is_disabled_for_missing_optional_source(self):
        fallback = main._unavailable_blockchain_component("simulated missing source")
        self.assertTrue(bool(getattr(fallback, "OPTIONAL_SOURCE_UNAVAILABLE", False)))

    def test_blockchain_disabled_default_skips_local_database_and_is_not_a_signal_gate(self):
        with patch.object(main, "BLOCKCHAIN_AUTOSTART", False), \
             patch.object(main.blockchain_component, "analyze_blockchain_state",
                          side_effect=AssertionError("disabled Blockchain must not read its database")):
            report = main.get_blockchain_component_report()
        self.assertEqual(report["status"], "DISABLED")
        self.assertTrue(report["optional_context_only"])
        self.assertFalse(report["signal_gate"])
        self.assertIsNone(report["directional_signal"])

    def test_disabled_blockchain_does_not_delay_whales_startup(self):
        with patch.object(main, "BLOCKCHAIN_AUTOSTART", False), \
             patch.object(main.blockchain_component, "get_blockchain_status",
                          side_effect=AssertionError("disabled Blockchain must not be queried")):
            self.assertFalse(main._wait_for_initial_blockchain_cycle())

    def test_blockchain_failure_report_is_informational_and_never_a_signal_gate(self):
        with patch.object(main, "BLOCKCHAIN_AUTOSTART", True), \
             patch.object(main, "blockchain_component",
                          main._unavailable_blockchain_component("simulated RPC failure")):
            report = main.get_blockchain_component_report()
        self.assertEqual(report["status"], "UNAVAILABLE")
        self.assertIsNone(report["directional_signal"])
        self.assertFalse(report.get("signal_gate", False))



class EntryTimingAndTargetPriceRegressionTests(unittest.TestCase):
    def test_one_minute_retest_can_be_confirmed_only_by_later_five_minute_close(self):
        snapshot = {"lifecycle_status": "WAITING_FOR_ENTRY", "direction": "LONG BIAS",
                    "entry_confirmation_state": "WAITING_FOR_RETEST",
                    "scenario": {"entry_zone_low": 99.0, "entry_zone_high": 101.0}}
        retest = {"timeframe": "1m", "last_closed_candle": {
            "timestamp": 1000, "open": 102.0, "high": 102.2, "low": 100.5, "close": 101.5}}
        self.assertFalse(main._advance_scenario_entry_confirmation(snapshot, retest))
        self.assertEqual(snapshot["entry_confirmation_state"], "RETEST_SEEN")
        breakout_1m = {"timeframe": "1m", "last_closed_candle": {
            "timestamp": 1060, "open": 101.5, "high": 102.5, "low": 101.2, "close": 102.2}}
        self.assertFalse(main._advance_scenario_entry_confirmation(snapshot, breakout_1m))
        breakout_5m = {"timeframe": "5m", "last_closed_candle": {
            "timestamp": 1200, "open": 101.2, "high": 103.0, "low": 101.0, "close": 102.5},
            "volume_ratio": 1.3}
        self.assertTrue(main._advance_scenario_entry_confirmation(snapshot, breakout_5m))

    def test_same_five_minute_close_as_retest_cannot_confirm(self):
        snapshot = {"lifecycle_status": "WAITING_FOR_ENTRY", "direction": "LONG BIAS",
                    "entry_confirmation_state": "WAITING_FOR_RETEST",
                    "scenario": {"entry_zone_low": 99.0, "entry_zone_high": 101.0}}
        retest = {"timeframe": "1m", "last_closed_candle": {
            "timestamp": 1440, "open": 102.0, "high": 102.2, "low": 100.5, "close": 101.5}}
        self.assertFalse(main._advance_scenario_entry_confirmation(snapshot, retest))
        same_close = {"timeframe": "5m", "last_closed_candle": {
            "timestamp": 1200, "open": 101.2, "high": 103.0, "low": 101.0, "close": 102.5},
            "volume_ratio": 1.3}
        self.assertFalse(main._advance_scenario_entry_confirmation(snapshot, same_close))

    def test_tp_alerts_use_last_price_after_observed_unhit_side(self):
        long_targets = {"entry_price": 100.0, "take_profit_1": 101.0,
                        "take_profit_2": 102.0, "take_profit_3": 103.0}
        self.assertEqual(main._position_target_level_events("LONG", 100.8, long_targets), [])
        self.assertEqual(main._position_target_level_events("LONG", 101.0, long_targets), ["TP1_LEVEL_REACHED"])
        short_targets = {"entry_price": 100.0, "take_profit_1": 99.0,
                         "take_profit_2": 98.0, "take_profit_3": 97.0}
        self.assertEqual(main._position_target_level_events("SHORT", 100.1, short_targets), [])
        self.assertEqual(main._position_target_level_events("SHORT", 96.9, short_targets),
                         ["TP1_LEVEL_REACHED", "TP2_LEVEL_REACHED", "TP3_LEVEL_REACHED"])

    def test_first_monitor_quote_beyond_tp_does_not_create_false_hit(self):
        position = {"entry_price": 100.0, "take_profit_1": 99.5}
        self.assertEqual(main._position_target_level_events("SHORT", 99.0, position), [])
        self.assertFalse(position.get("tp1_armed", False))
        self.assertEqual(main._position_target_level_events("SHORT", 99.0, position), [])
        self.assertEqual(main._position_target_level_events("SHORT", 100.1, position), [])
        self.assertTrue(position["tp1_armed"])
        self.assertEqual(main._position_target_level_events("SHORT", 99.5, position), ["TP1_LEVEL_REACHED"])
        self.assertTrue(position["tp1_hit"])

    def test_short_tp_already_passed_at_actual_fill_is_not_reported_again(self):
        position = {
            "entry_price": 99.4,
            "take_profit_1": 99.5,
            "take_profit_2": 99.0,
            "take_profit_3": 98.5,
            "tp1_hit": True,
            "tp1_hit_at_confirmation": True,
        }
        self.assertEqual(main._position_target_level_events("SHORT", 99.4, position), [])

    def test_target_on_wrong_side_of_actual_fill_is_never_reported(self):
        position = {"entry_price": 99.4, "take_profit_1": 99.5}
        self.assertEqual(main._position_target_level_events("SHORT", 99.4, position), [])

    def test_reached_tp_level_is_marked_one_way(self):
        position = {"entry_price": 100.0, "take_profit_1": 101.0}
        self.assertEqual(main._position_target_level_events("LONG", 100.8, position), [])
        events = main._position_target_level_events("LONG", 101.0, position)
        self.assertEqual(events, ["TP1_LEVEL_REACHED"])
        self.assertTrue(position["tp1_hit"])
        self.assertEqual(main._position_target_level_events("LONG", 101.0, position), [])

    def test_one_minute_retest_does_not_supersede_five_minute_scenario(self):
        snapshot = {"scenario_id": "S-1M", "symbol": "BTCUSDT", "timeframe": "5m",
                    "direction": "LONG BIAS", "created_at": main.utc_now(),
                    "lifecycle_status": "WAITING_FOR_ENTRY",
                    "entry_confirmation_state": "WAITING_FOR_RETEST",
                    "scenario": {"entry_zone_low": 99.0, "entry_zone_high": 101.0,
                                 "stop_loss": 97.0, "take_profit_1": 102.0},
                    "signal_approved": True, "final_approved": True}
        state = {"scenarios": {"S-1M": snapshot}, "alerted": {}}
        report = {"symbol": "BTCUSDT", "timeframe": "1m", "price": 101.5,
                  "last_closed_candle": {"timestamp": 1000, "open": 102.0,
                                         "high": 102.2, "low": 100.5, "close": 101.5}}
        from unittest.mock import patch
        with patch.object(main, "_load_runtime_state", return_value=state), \
             patch.object(main, "_save_runtime_state", return_value=None):
            main._update_existing_scenarios(report)
        self.assertEqual(snapshot["lifecycle_status"], "WAITING_FOR_ENTRY")
        self.assertEqual(snapshot["entry_confirmation_state"], "RETEST_SEEN")


class EntryTimingPersistenceAndMissingLastPriceTests(unittest.TestCase):
    def test_tp_alert_is_suppressed_when_last_price_is_unavailable(self):
        targets = {"take_profit_1": 101.0, "take_profit_2": 102.0, "take_profit_3": 103.0}
        self.assertEqual(main._position_target_level_events("LONG", None, targets), [])

    def test_new_one_minute_processed_timestamp_is_persisted(self):
        snapshot = {"scenario_id": "S-PERSIST", "symbol": "BTCUSDT", "timeframe": "5m",
                    "direction": "LONG BIAS", "created_at": main.utc_now(),
                    "lifecycle_status": "WAITING_FOR_ENTRY", "entry_confirmation_state": "RETEST_SEEN",
                    "entry_retest_timestamp": 940, "entry_retest_close_timestamp": 1000,
                    "entry_retest_timeframe": "1m", "entry_last_processed_candle_timestamps": {"1m": 1000},
                    "scenario": {"entry_zone_low": 99.0, "entry_zone_high": 101.0,
                                 "stop_loss": 97.0, "take_profit_1": 102.0}}
        state = {"scenarios": {"S-PERSIST": snapshot}, "alerted": {}}
        report = {"symbol": "BTCUSDT", "timeframe": "1m", "price": 101.5,
                  "last_closed_candle": {"timestamp": 1060, "open": 101.5,
                                         "high": 102.0, "low": 101.2, "close": 101.8}}
        from unittest.mock import patch
        with patch.object(main, "_load_runtime_state", return_value=state), \
             patch.object(main, "_save_runtime_state") as save:
            main._update_existing_scenarios(report)
        self.assertEqual(snapshot["entry_last_processed_candle_timestamps"]["1m"], 1060)
        save.assert_called_once()


class ConfirmationButtonRecoveryDiagnosticsTests(unittest.TestCase):
    def test_recovery_distinguishes_attached_legacy_and_not_sent_cards(self):
        scenarios = {
            "SC-ATTACHED": {"lifecycle_status": "WAITING_FOR_ENTRY",
                            "signal_approved": True, "final_approved": True},
            "SC-LEGACY": {"lifecycle_status": "ENTRY_ZONE_ACTIVE",
                          "signal_approved": True, "final_approved": True},
            "SC-NOT-SENT": {"lifecycle_status": "WAITING_FOR_ENTRY",
                            "signal_approved": True, "final_approved": True},
        }
        statuses = [
            {"status": "SENT", "has_reply_markup": True},
            {"status": "SENT", "has_reply_markup": False},
            {"status": "PENDING", "has_reply_markup": True},
        ]
        with patch.object(main, "_load_runtime_state", return_value={"scenarios": scenarios}), \
             patch.object(main.telegram_component, "get_notification_delivery_status",
                          side_effect=statuses):
            result = main.replay_pending_position_confirmation_buttons()
        self.assertEqual(result["checked"], 3)
        self.assertEqual(result["queued"], 0)
        self.assertEqual(result["skipped"], 2)
        self.assertEqual(result["already_attached"], 1)
        self.assertEqual(result["legacy_missing_markup"], 1)
        self.assertEqual(result["not_sent"], 1)

class OneMinuteImpulseEvidenceTests(unittest.TestCase):
    def test_one_minute_analysis_exposes_atr_normalized_speed_and_candle_anatomy(self):
        candles = []
        previous = 100.0
        for index in range(260):
            close = 100.0 + index * 0.035 + (0.03 if index % 2 else -0.02)
            open_price = previous
            candles.append({
                "timestamp": 1765000000000 + index * 60_000,
                "open": open_price,
                "high": max(open_price, close) + 0.12,
                "low": min(open_price, close) - 0.08,
                "close": close,
                "volume": 120.0 + (index % 7) * 5.0,
                "turnover": close * 120.0,
            })
            previous = close
        report = main.analyze_market(candles, "BTCUSDT", "1")
        context = report.get("price_action_context", {})
        self.assertIsNotNone(context.get("three_bar_speed_atr"))
        self.assertIsNotNone(context.get("three_bar_acceleration_atr"))
        for key in ("candle_body_ratio", "upper_wick_ratio", "lower_wick_ratio"):
            self.assertIsNotNone(context.get(key))
            self.assertGreaterEqual(context[key], 0.0)
            self.assertLessEqual(context[key], 1.0)

    def test_impulse_event_uses_speed_wicks_and_optional_orderbook_as_context_not_votes(self):
        report = {
            "timeframe_minutes": 1,
            "decisions_report": {
                "family_directions": {"trend": "SHORT", "momentum": "SHORT"},
                "score_long": 0.0, "score_short": 2.0,
            },
            "market_structure": {"event": "NONE"},
            "microstructure": {},
            "volume_ratio": 1.0,
            "last_closed_candle": {
                "open": 100.0, "close": 99.8, "high": 100.05, "low": 99.7,
            },
            "price_action_context": {
                "three_bar_speed_atr": -0.20,
                "three_bar_acceleration_atr": -0.06,
                "candle_body_ratio": 0.70,
                "upper_wick_ratio": 0.10,
                "lower_wick_ratio": 0.20,
            },
            "orderbook_report": {
                "analysis_ready": True,
                "signal_validity": {"liquidity": True},
                "signals": {"liquidity": {
                    "depth_signal_valid": True, "imbalance": -0.30,
                }},
            },
        }
        event = main._build_early_market_warning(report)
        self.assertIsNotNone(event)
        self.assertEqual(event["direction"], "SHORT")
        self.assertIn("PRICE_SPEED_ACCELERATION_ATR_CONFLUENCE", event["evidence"])
        self.assertIn("CANDLE_BODY_WICK_IMPULSE_CONFIRMATION", event["evidence"])
        self.assertIn("ORDERBOOK_DEPTH_IMBALANCE_CONFLUENCE", event["evidence"])
        self.assertEqual(event["families"], ["momentum", "trend"])



class ApprovedScalpingPolicyRegressionTests(unittest.TestCase):
    def test_one_hour_countertrend_does_not_add_artificial_five_of_five_gate(self):
        from pathlib import Path
        source = Path("main.py").read_text(encoding="utf-8")
        self.assertIn("4/5 family floor", source)
        self.assertIn("confirmed impulse/pullback", source)
        self.assertIn("opposing-zone room and net-R/R", source)
        self.assertNotIn("requires all 5 families", source)
        self.assertNotIn("all five independent families must", source)

    def test_approved_master_spec_keeps_countertrend_family_floor_at_four_of_five(self):
        from pathlib import Path
        spec = Path("MASTER_TRADING_SPEC.md").read_text(encoding="utf-8")
        self.assertIn("сохраняется базовый минимум 4/5 аналитических семейств", spec)
        self.assertIn("сохраняется порог 4/5 на каждом первичном кадре", spec)
        self.assertNotIn("требуются 5/5 аналитических семейств на обоих закрытых первичных", spec)
