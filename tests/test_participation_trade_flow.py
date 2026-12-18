
"""Regression tests for trade-flow-only directional participation."""
from decisions import analyze_decision


def _technical(**overrides):
    data = {
        "ema20": 110.0, "ema50": 105.0, "ema200": 100.0,
        "rsi": 60.0, "macd_histogram": 1.2, "vwap": 101.0, "adx": 30.0,
        "plus_di": 35.0, "minus_di": 15.0, "atr": 2.0,
        "stochastic_k": 60.0, "volume_ratio": 1.8,
        "bollinger_score": 0.55, "fibonacci_score": 0.55,
        "structure_score": 0.65, "support_resistance_score": 0.15,
        "supertrend_direction": "LONG", "bollinger_direction": "LONG",
        "fibonacci_direction": "LONG", "structure_direction": "LONG",
        "volume_direction": "LONG", "stochastic_state": "NEUTRAL",
        "trade_flow_direction": "NEUTRAL", "trade_flow_delta_pct": None,
    }
    data.update(overrides)
    return data


def _report(**overrides):
    return analyze_decision(_technical(**overrides), 112.0).to_report()


def test_candle_volume_direction_can_contribute_only_the_single_participation_family_vote():
    report = _report(volume_direction="SHORT", volume_ratio=2.4)
    assert report["family_directions"]["participation"] == "SHORT"
    assert report["required_votes"] == 4
    assert len(report["family_directions"]) <= 5
    assert report["participation_diagnostics"]["direction"] == "NEUTRAL"


def test_fresh_aggressor_flow_can_confirm_participation():
    report = _report(
        volume_direction="LONG",
        trade_flow_direction="LONG",
        trade_flow_delta_pct=0.24,
    )
    assert report["family_directions"]["participation"] == "LONG"
    assert report["participation_diagnostics"]["status"] == "CONFIRMED"
    assert report["participation_diagnostics"]["direction"] == "LONG"


def test_candle_direction_conflict_with_aggressor_flow_withholds_vote():
    report = _report(
        volume_direction="SHORT",
        trade_flow_direction="LONG",
        trade_flow_delta_pct=0.24,
    )
    assert "participation" not in report["family_directions"]
    assert report["participation_diagnostics"]["status"] == "AVAILABLE_NEUTRAL"
    assert report["participation_diagnostics"]["direction"] == "NEUTRAL"


def test_stale_or_missing_trade_flow_does_not_add_a_second_participation_vote():
    for direction, delta in (("NEUTRAL", None), ("LONG", None), ("SHORT", 0.04)):
        report = _report(
            volume_direction="SHORT",
            volume_ratio=3.0,
            trade_flow_direction=direction,
            trade_flow_delta_pct=delta,
        )
        assert report["family_directions"]["participation"] == "SHORT"
        assert report["required_votes"] == 4
        assert report["participation_diagnostics"]["direction"] == "NEUTRAL"


def test_four_of_five_family_threshold_is_not_lowered_by_participation():
    report = _report(
        volume_direction="SHORT",
        trade_flow_direction="NEUTRAL",
        trade_flow_delta_pct=None,
    )
    assert report["required_votes"] == 4
    assert report["family_directions"]["participation"] == "SHORT"
    assert len(report["family_directions"]) == 5
--- tests/test_pullback_entry.py ---
from main import _validated_countertrend_pullback


def _report(side="LONG"):
    opposite = "SHORT" if side == "LONG" else "LONG"
    frames = {tf: {"direction": side + " BIAS"} for tf in ("5m", "15m", "30m", "1h", "4h")}
    return {
        "multi_timeframe_alignment": {"timeframes": frames},
        "indicator_context_mtf": {"structure_events": []},
        "market_structure": {"event": "NONE"},
    }, {"direction": opposite, "stage": "EARLY WARNING"}


def test_long_with_1m_short_countermove_can_be_pullback_context():
    report, event = _report("LONG")
    assert _validated_countertrend_pullback(report, "LONG", event)


def test_short_with_1m_long_countermove_is_mirrored():
    report, event = _report("SHORT")
    assert _validated_countertrend_pullback(report, "SHORT", event)


def test_missing_primary_frame_fails_closed():
    report, event = _report("LONG")
    del report["multi_timeframe_alignment"]["timeframes"]["15m"]
    assert not _validated_countertrend_pullback(report, "LONG", event)


def test_opposing_senior_frame_is_context_not_primary_pullback_veto():
    report, event = _report("LONG")
    report["multi_timeframe_alignment"]["timeframes"]["4h"]["direction"] = "SHORT BIAS"
    assert _validated_countertrend_pullback(report, "LONG", event)


def test_confirmed_opposite_structure_fails_closed():
    report, event = _report("LONG")
    report["indicator_context_mtf"]["structure_events"] = [{"event": "CHOCH_BEARISH", "timeframe": "15m"}]
    assert not _validated_countertrend_pullback(report, "LONG", event)


def test_same_side_1m_is_not_countertrend_pullback():
    report, event = _report("LONG")
    event["direction"] = "LONG"
    assert not _validated_countertrend_pullback(report, "LONG", event)


from main import _pullback_entry_candidates


def test_pullback_zone_uses_confirmed_1m_swing_for_long():
    report = {"pullback_entry_context": {"status": "CANDIDATE_CORRECTIVE_PULLBACK"},
              "swing_lows_1m": [99.2, 98.8, 95.0]}
    candidates = _pullback_entry_candidates(report, is_long=True, price=100.0, atr=0.5)
    assert candidates
    assert candidates[0][1] == 99.2
    assert candidates[0][2] == "1M_PULLBACK_SWING"


def test_pullback_zone_uses_confirmed_1m_swing_for_short():
    report = {"pullback_entry_context": {"status": "CANDIDATE_CORRECTIVE_PULLBACK"},
              "swing_highs_1m": [100.8, 101.2, 105.0]}
    candidates = _pullback_entry_candidates(report, is_long=False, price=100.0, atr=0.5)
    assert candidates
    assert candidates[0][1] == 100.8
    assert candidates[0][2] == "1M_PULLBACK_SWING"


def test_no_pullback_context_means_no_1m_entry_candidate():
    report = {"swing_lows_1m": [99.2]}
    assert not _pullback_entry_candidates(report, is_long=True, price=100.0, atr=0.5)


def test_pullback_entry_does_not_invent_distant_level():
    report = {"pullback_entry_context": {"status": "CANDIDATE_CORRECTIVE_PULLBACK"},
              "swing_lows_1m": [95.0]}
    assert not _pullback_entry_candidates(report, is_long=True, price=100.0, atr=0.5)


def test_pullback_entry_reads_real_mtf_structural_levels_1m_keys():
    report = {"pullback_entry_context": {"status": "CANDIDATE_CORRECTIVE_PULLBACK"},
              "mtf_structural_levels": {"swing_lows_1m": [99.15, 98.7],
                                         "swing_highs_1m": [100.85, 101.3]}}
    long_candidates = _pullback_entry_candidates(report, is_long=True, price=100.0, atr=0.5)
    short_candidates = _pullback_entry_candidates(report, is_long=False, price=100.0, atr=0.5)
    assert long_candidates and long_candidates[0][1] == 99.15
    assert short_candidates and short_candidates[0][1] == 100.85


def test_entry_approach_telegram_includes_price_and_zone():
    from telegram import _format_operational_event
    message = _format_operational_event("SCANNER", "ENTRY_APPROACH", {
        "scenario_id": "scenario-test", "symbol": "TESTUSDT", "direction": "LONG BIAS",
        "approach_status": "APPROACHING", "current_price": 0.2350,
        "entry_zone_low": 0.2329, "entry_zone_high": 0.2332,
    })
    assert "Цена подошла к зоне входа" in message
    assert "цена 0.235" in message
    assert "зона 0.2329–0.2332" in message
    assert len(message.splitlines()) <= 3


def test_senior_bias_suffix_is_normalized_and_counts_as_support():
    report, event = _report("LONG")
    assert _validated_countertrend_pullback(report, "LONG", event)
