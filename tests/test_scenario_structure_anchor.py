"""The 15m scenario structure must support an actionable scalp direction."""
from main import _evaluate_mtf_family_consensus


def _frame(tf, side="SHORT", structure_side="SHORT", event="NONE"):
    family = {
        "trend": side,
        "momentum": side,
        "volatility_location": side,
        "market_structure": structure_side,
        "participation": side,
    }
    return {
        "timeframe_minutes": tf,
        "market_structure": {"trend": "BULLISH" if structure_side == "LONG" else "BEARISH",
                             "direction": structure_side, "event": event},
        "decisions_report": {
            "status": "PRELIMINARY_SIGNAL",
            "score_long": 1.0 if side == "SHORT" else 4.0,
            "score_short": 4.0 if side == "SHORT" else 1.0,
            "family_directions": family,
        },
    }


def _frames(structure_side="SHORT", event="NONE"):
    return {
        5: _frame(5, "SHORT", "SHORT"),
        15: _frame(15, "SHORT", structure_side, event),
        30: _frame(30, "SHORT", "SHORT"),
        60: _frame(60, "SHORT", "SHORT"),
    }


def test_opposing_15m_structure_blocks_four_of_five_indicator_majority():
    result = _evaluate_mtf_family_consensus(_frames(structure_side="LONG", event="NONE"))
    assert result["candidate"] == "SHORT"
    assert result["family_short_votes"] == 4
    assert result["scenario_structure_conflict"] is True
    assert result["direction"] == "NEUTRAL"


def test_neutral_15m_structure_without_directional_breakout_blocks_signal():
    result = _evaluate_mtf_family_consensus(_frames(structure_side="NEUTRAL", event="NONE"))
    assert result["scenario_structure_conflict"] is True
    assert result["direction"] == "NEUTRAL"


def test_aligned_15m_structure_allows_otherwise_qualified_signal():
    result = _evaluate_mtf_family_consensus(_frames(structure_side="SHORT", event="NONE"))
    assert result["scenario_structure_aligned"] is True
    assert result["scenario_structure_conflict"] is False
    assert result["direction"] == "SHORT"


def test_directional_15m_bos_can_confirm_scenario_structure():
    result = _evaluate_mtf_family_consensus(_frames(structure_side="LONG", event="BOS_BEARISH"))
    assert result["scenario_structure_aligned"] is True
    assert result["direction"] == "SHORT"
