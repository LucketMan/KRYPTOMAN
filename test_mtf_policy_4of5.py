import unittest
import main

FAMILIES = ("trend", "momentum", "volatility_location", "market_structure", "participation")

def frame(direction="LONG", votes=4, event="NONE"):
    family_map = {name: (direction if index < votes else "NEUTRAL")
                  for index, name in enumerate(FAMILIES)}
    return {"decisions_report": {"score_long": 8.0 if direction == "LONG" else 1.0,
            "score_short": 1.0 if direction == "LONG" else 8.0,
            "family_directions": family_map, "status": "PRELIMINARY_SIGNAL"},
            "market_structure": {"event": event}}

def neutral_frame():
    return {"decisions_report": {"score_long": 4.0, "score_short": 4.0,
            "family_directions": {name: "NEUTRAL" for name in FAMILIES},
            "status": "PRELIMINARY_SIGNAL"}, "market_structure": {"event": "NONE"}}

def frames(votes=4):
    return {5: frame(votes=votes), 15: frame(votes=votes), 30: frame(votes=votes),
            60: frame(votes=votes), 120: frame(votes=votes), 240: frame(votes=votes)}

class MTFPolicyFourOfFiveTests(unittest.TestCase):
    def test_four_of_five_families_and_primary_pair_pass_without_senior_support(self):
        data = frames()
        data[30] = neutral_frame()
        data[60] = neutral_frame()
        data[120] = neutral_frame()
        data[240] = neutral_frame()
        result = main._evaluate_mtf_family_consensus(data)
        self.assertEqual(result["direction"], "LONG")
        self.assertEqual(result["family_long_votes"], 4)
        self.assertTrue(result["required_coverage"])
        self.assertFalse(result["higher_support"])

    def test_four_of_five_families_pass_with_neutral_1h_and_optional_senior_frames(self):
        data = frames()
        data[30] = neutral_frame()
        data[60] = neutral_frame()
        result = main._evaluate_mtf_family_consensus(data)
        self.assertEqual(result["direction"], "LONG")
        self.assertEqual(result["family_long_votes"], 4)
        self.assertFalse(result["higher_support"])

    def test_5m_family_evidence_affects_admission_but_not_weighted_direction(self):
        data = frames()
        # 1h/15m define LONG. The 15m frame supplies three family votes;
        # 5m supplies the other two, while its raw weighted-frame score points SHORT.
        data[15]["decisions_report"]["family_directions"] = {
            "trend": "LONG", "momentum": "LONG", "volatility_location": "NEUTRAL",
            "market_structure": "LONG", "participation": "NEUTRAL",
        }
        data[5]["decisions_report"]["family_directions"] = {
            "trend": "NEUTRAL", "momentum": "NEUTRAL", "volatility_location": "LONG",
            "market_structure": "NEUTRAL", "participation": "LONG",
        }
        data[5]["decisions_report"]["score_long"] = 1.0
        data[5]["decisions_report"]["score_short"] = 8.0

        qualified = main._evaluate_mtf_family_consensus(data)
        self.assertEqual(qualified["candidate"], "LONG")
        self.assertEqual(qualified["direction"], "LONG")
        self.assertEqual(qualified["family_long_votes"], 5)
        self.assertEqual(qualified["directional_score_frames"], [15, 60])

        # Removing the 5m family evidence leaves only three of five families:
        # weighted side stays LONG, but the actionable admission is rejected.
        data[5]["decisions_report"]["family_directions"] = {
            name: "NEUTRAL" for name in FAMILIES
        }
        rejected = main._evaluate_mtf_family_consensus(data)
        self.assertEqual(rejected["candidate"], "LONG")
        self.assertEqual(rejected["family_long_votes"], 3)
        self.assertEqual(rejected["direction"], "NEUTRAL")

    def test_three_of_five_families_fail_closed(self):
        result = main._evaluate_mtf_family_consensus(frames(votes=3))
        self.assertEqual(result["family_long_votes"], 3)
        self.assertEqual(result["direction"], "NEUTRAL")

    def test_15m_scenario_direction_must_align_with_weighted_main_direction(self):
        data = frames()
        data[15] = frame(direction="SHORT", votes=5)
        result = main._evaluate_mtf_family_consensus(data)
        self.assertEqual(result["direction"], "NEUTRAL")
        self.assertEqual(result["primary_candidate"], "SHORT")
        self.assertTrue(result["execution_conflict"])

    def test_30m_neutral_or_opposite_direction_alone_does_not_veto(self):
        data = frames()
        data[30] = frame(direction="SHORT", votes=2)
        data[60] = frame(direction="LONG", votes=4)
        data[120] = neutral_frame()
        data[240] = frame(direction="LONG", votes=4)
        result = main._evaluate_mtf_family_consensus(data)
        self.assertEqual(result["direction"], "LONG")
        self.assertFalse(result["strong_30m_conflict"])

    def test_strong_opposing_30m_structure_blocks(self):
        data = frames()
        data[30] = frame(direction="SHORT", votes=5)
        data[30]["decisions_report"]["family_directions"]["market_structure"] = "SHORT"
        result = main._evaluate_mtf_family_consensus(data)
        self.assertEqual(result["direction"], "NEUTRAL")
        self.assertTrue(result["strong_30m_conflict"])

    def test_opposing_senior_families_block_candidate_without_diluting_primary_votes(self):
        data = {5: frame(), 15: frame(), 30: frame(direction="SHORT", votes=5)}
        data[60] = frame(direction="SHORT", votes=5)
        data[120] = frame(direction="SHORT", votes=5)
        data[240] = frame(direction="SHORT", votes=5)
        for tf in (30, 60, 120, 240):
            data[tf]["decisions_report"]["score_long"] = 0.25
            data[tf]["decisions_report"]["score_short"] = 16.0
        result = main._evaluate_mtf_family_consensus(data)
        self.assertEqual(result["candidate"], "SHORT")
        self.assertEqual(result["primary_candidate"], "LONG")
        self.assertEqual(result["direction"], "NEUTRAL")
        self.assertEqual(result["family_long_votes"], 4)
        self.assertTrue(result["higher_support"])
        self.assertTrue(result["execution_conflict"])
        self.assertFalse(result["higher_majority_opposition"])
        self.assertFalse(result["hard_higher_conflict"])

    def test_senior_weighted_bias_opposing_execution_pair_blocks_entry(self):
        data = frames()
        data[30] = frame(direction="SHORT", votes=5, event="CHOCH_BEARISH")
        data[60] = frame(direction="SHORT", votes=5, event="CHOCH_BEARISH")
        data[120] = frame(direction="SHORT", votes=5, event="CHOCH_BEARISH")
        data[240] = frame(direction="SHORT", votes=5, event="CHOCH_BEARISH")
        for tf in (30, 60, 120, 240):
            data[tf]["decisions_report"]["score_long"] = 0.25
            data[tf]["decisions_report"]["score_short"] = 16.0
        result = main._evaluate_mtf_family_consensus(data)
        self.assertEqual(result["candidate"], "SHORT")
        self.assertEqual(result["primary_candidate"], "LONG")
        self.assertEqual(result["direction"], "NEUTRAL")
        self.assertTrue(result["execution_conflict"])
        self.assertFalse(result["higher_majority_opposition"])
        self.assertFalse(result["hard_higher_conflict"])
        self.assertFalse(result["confirmed_senior_reversal"])
        self.assertFalse(result["opposite_choch_block"])

    def test_opposing_choch_on_both_primary_frames_blocks(self):
        data = frames()
        data[5]["market_structure"]["event"] = "CHOCH_BEARISH"
        data[15]["market_structure"]["event"] = "CHOCH_BEARISH"
        result = main._evaluate_mtf_family_consensus(data)
        self.assertEqual(result["direction"], "NEUTRAL")
        self.assertTrue(result["opposite_choch_block"])

    def test_missing_optional_4h_does_not_block_admission(self):
        data = frames()
        data.pop(240)
        data.pop(120)
        result = main._evaluate_mtf_family_consensus(data)
        self.assertEqual(result["direction"], "LONG")
        self.assertTrue(result["required_coverage"])
        self.assertEqual(result["missing_required_timeframes"], [])

if __name__ == "__main__":
    unittest.main()
