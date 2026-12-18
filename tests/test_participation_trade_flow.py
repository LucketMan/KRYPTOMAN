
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
