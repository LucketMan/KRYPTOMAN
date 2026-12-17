import unittest
import microstructure as m
import inspect
import main

NOW = 1_800_000_000_000

def trades(side="Buy", count=25, start=NOW-30_000):
    return [{"side": side, "size": "1.0", "time": str(start+i*500)} for i in range(count)]

def candles(count=80, base=100.0):
    rows=[]
    for i in range(count):
        close=base+i*0.1
        rows.append({"open":close-0.05,"high":close+0.2,"low":close-0.2,"close":close,"volume":100+i})
    return rows

class TradeFlowTests(unittest.TestCase):
    def test_buy_flow_long(self):
        r=m.analyze_trade_flow(trades(),now_ms=NOW)
        self.assertEqual(r["status"],"READY"); self.assertEqual(r["direction"],"LONG")
    def test_sell_flow_short(self):
        r=m.analyze_trade_flow(trades("Sell"),now_ms=NOW)
        self.assertEqual(r["direction"],"SHORT")
    def test_balanced_flow_neutral(self):
        rows=trades("Buy",20)+trades("Sell",20)
        r=m.analyze_trade_flow(rows,now_ms=NOW)
        self.assertEqual(r["direction"],"NEUTRAL")
    def test_missing_trades_unavailable(self):
        self.assertEqual(m.analyze_trade_flow(None,now_ms=NOW)["status"],"UNAVAILABLE")
    def test_bad_clock_unavailable(self):
        self.assertEqual(m.analyze_trade_flow(trades(),now_ms=None)["status"],"UNAVAILABLE")
    def test_stale_flow(self):
        r=m.analyze_trade_flow(trades(start=NOW-600_000),now_ms=NOW,window_ms=1_000_000)
        self.assertEqual(r["status"],"STALE")
    def test_insufficient_trades(self):
        r=m.analyze_trade_flow(trades(count=3),now_ms=NOW)
        self.assertEqual(r["status"],"INSUFFICIENT_TRADES")
    def test_invalid_trade_rows_counted(self):
        r=m.analyze_trade_flow([{},None],now_ms=NOW)
        self.assertEqual(r["trade_count"],0)
    def test_bad_side_ignored(self):
        r=m.analyze_trade_flow([{"side":"Other","size":"2","time":str(NOW)}],now_ms=NOW)
        self.assertEqual(r["status"],"UNAVAILABLE")
    def test_negative_size_ignored(self):
        r=m.analyze_trade_flow([{"side":"Buy","size":"-1","time":str(NOW)}],now_ms=NOW)
        self.assertEqual(r["status"],"UNAVAILABLE")
    def test_delta_and_cvd_same_measure(self):
        r=m.analyze_trade_flow(trades(),now_ms=NOW)
        self.assertEqual(r["cvd"],r["volume_delta"])
    def test_family_not_duplicated(self):
        e=m.analyze_microstructure(candles(),trades(),now_ms=NOW)["evidence_families"]
        self.assertTrue(e["cvd_and_volume_delta_are_not_independent_votes"])

class VolumeProfileTests(unittest.TestCase):
    def test_profile_ready(self):
        self.assertEqual(m.calculate_volume_profile(candles())["status"],"READY")
    def test_profile_is_marked_approximate(self):
        r=m.calculate_volume_profile(candles()); self.assertTrue(r["approximate"])
    def test_profile_has_value_area(self):
        r=m.calculate_volume_profile(candles())
        self.assertLessEqual(r["val"],r["poc"]); self.assertGreaterEqual(r["vah"],r["poc"])
    def test_profile_bins_count(self):
        self.assertEqual(len(m.calculate_volume_profile(candles(),bins=16)["bins"]),16)
    def test_flat_prices_unavailable(self):
        rows=[{"high":10,"low":10,"close":10,"volume":1} for _ in range(10)]
        self.assertEqual(m.calculate_volume_profile(rows)["status"],"UNAVAILABLE")
    def test_empty_profile_unavailable(self):
        self.assertEqual(m.calculate_volume_profile([])["status"],"UNAVAILABLE")
    def test_invalid_bin_count_unavailable(self):
        self.assertEqual(m.calculate_volume_profile(candles(),bins=2)["status"],"UNAVAILABLE")
    def test_zero_volume_unavailable(self):
        rows=[dict(x,volume=0) for x in candles()]
        self.assertEqual(m.calculate_volume_profile(rows)["status"],"UNAVAILABLE")

    def test_profile_distributes_volume_across_candle_ranges(self):
        rows = candles(12)
        result = m.calculate_volume_profile(rows, bins=12)
        self.assertEqual(result["status"], "READY")
        self.assertAlmostEqual(result["total_volume"], sum(row["volume"] for row in rows), places=8)
        self.assertEqual(result["method"], "OHLCV_RANGE_DISTRIBUTION_APPROXIMATION")

    def test_profile_levels_stay_inside_observed_price_range(self):
        rows = candles(12)
        result = m.calculate_volume_profile(rows, bins=12)
        observed_low = min(row["low"] for row in rows)
        observed_high = max(row["high"] for row in rows)
        self.assertGreaterEqual(result["val"], observed_low)
        self.assertLessEqual(result["vah"], observed_high)
        self.assertGreaterEqual(result["poc"], result["val"])
        self.assertLessEqual(result["poc"], result["vah"])

    def test_profile_rejects_close_outside_candle_range(self):
        rows = candles(10)
        rows[-1]["close"] = rows[-1]["high"] + 10
        self.assertEqual(m.calculate_volume_profile(rows)["status"], "UNAVAILABLE")

class KeltnerTests(unittest.TestCase):
    def test_keltner_ready(self):
        self.assertEqual(m.calculate_keltner(candles())["status"],"READY")
    def test_band_order(self):
        r=m.calculate_keltner(candles())
        self.assertLess(r["lower"],r["middle"]); self.assertLess(r["middle"],r["upper"])
    def test_empty_unavailable(self):
        self.assertEqual(m.calculate_keltner([])["status"],"UNAVAILABLE")
    def test_bad_candle_unavailable(self):
        self.assertEqual(m.calculate_keltner([{}]*50)["status"],"UNAVAILABLE")
    def test_invalid_period_unavailable(self):
        self.assertEqual(m.calculate_keltner(candles(),ema_period=1)["status"],"UNAVAILABLE")
    def test_positive_bandwidth(self):
        self.assertGreater(m.calculate_keltner(candles())["bandwidth_pct"],0)

class LiquidityTests(unittest.TestCase):
    def test_liquidity_no_event_ready(self):
        self.assertEqual(m.detect_liquidity_events(candles())["status"],"READY")
    def test_short_history_unavailable(self):
        self.assertEqual(m.detect_liquidity_events(candles(10))["status"],"UNAVAILABLE")
    def test_high_sweep_short(self):
        rows=candles(25)
        prior_high=max(x["high"] for x in rows[-21:-1])
        last=rows[-1]["close"]
        rows[-1]={"open":prior_high-0.1,"high":prior_high+1,"low":prior_high-0.4,"close":prior_high-0.2,"volume":500}
        r=m.detect_liquidity_events(rows,lookback=20)
        self.assertEqual(r["direction"],"SHORT")
    def test_low_sweep_long(self):
        rows=candles(25)
        prior_low=min(x["low"] for x in rows[-21:-1])
        rows[-1]={"open":prior_low+0.1,"high":prior_low+0.2,"low":prior_low-1,"close":prior_low+0.2,"volume":500}
        r=m.detect_liquidity_events(rows,lookback=20)
        self.assertEqual(r["direction"],"LONG")
    def test_invalid_lookback_unavailable(self):
        self.assertEqual(m.detect_liquidity_events(candles(),lookback=2)["status"],"UNAVAILABLE")

class IntegrationContractTests(unittest.TestCase):
    def test_trade_flow_is_attached_to_one_five_and_fifteen_minute_frames(self):
        source = inspect.getsource(main._run_market_scan_impl)
        self.assertIn('trade_flow_snapshot.get("trades", []) if timeframe in ("1", "5", "15") else []', source)
        self.assertIn('trade_flow_window_ms=60_000 if timeframe == "1" else 300_000', source)


if __name__ == "__main__":
    unittest.main()