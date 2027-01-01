"""The 15m scenario structure must support an actionable scalp direction."""
import unittest
import main


def _frame(tf, side="SHORT", structure_side="SHORT", event="NONE"):
    return {
        "timeframe_minutes": tf,
        "market_structure": {
            "trend": "BULLISH" if structure_side == "LONG" else
                     "BEARISH" if structure_side == "SHORT" else "RANGE_OR_MIXED",
            "direction": structure_side, "event": event,
        },
        "decisions_report": {
            "status": "PRELIMINARY_SIGNAL",
            "score_long": 1.0 if side == "SHORT" else 4.0,
            "score_short": 4.0 if side == "SHORT" else 1.0,
            "family_directions": {
                "trend": side, "momentum": side, "volatility_location": side,
                "market_structure": structure_side, "participation": side,
            },
        },
    }


def _frames(structure_side="SHORT", event="NONE"):
    return {
        5: _frame(5, "SHORT", "SHORT"),
        15: _frame(15, "SHORT", structure_side, event),
        30: _frame(30, "SHORT", "SHORT"),
        60: _frame(60, "SHORT", "SHORT"),
    }


class ScenarioStructureAnchorTests(unittest.TestCase):
    def test_opposing_15m_structure_blocks_four_of_five_indicator_majority(self):
        result = main._evaluate_mtf_family_consensus(_frames("LONG", "NONE"))
        self.assertEqual(result["candidate"], "SHORT")
        self.assertEqual(result["family_short_votes"], 4)
        self.assertTrue(result["scenario_structure_conflict"])
        self.assertEqual(result["direction"], "NEUTRAL")

    def test_neutral_15m_structure_without_directional_breakout_blocks_signal(self):
        result = main._evaluate_mtf_family_consensus(_frames("NEUTRAL", "NONE"))
        self.assertTrue(result["scenario_structure_conflict"])
        self.assertEqual(result["direction"], "NEUTRAL")

    def test_aligned_15m_structure_allows_otherwise_qualified_signal(self):
        result = main._evaluate_mtf_family_consensus(_frames("SHORT", "NONE"))
        self.assertTrue(result["scenario_structure_aligned"])
        self.assertFalse(result["scenario_structure_conflict"])
        self.assertEqual(result["direction"], "SHORT")

    def test_directional_15m_bos_can_confirm_scenario_structure(self):
        result = main._evaluate_mtf_family_consensus(_frames("LONG", "BOS_BEARISH"))
        self.assertTrue(result["scenario_structure_aligned"])
        self.assertEqual(result["direction"], "SHORT")


if __name__ == "__main__":
    unittest.main()
