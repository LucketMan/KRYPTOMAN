import unittest

import main

FAMILIES = ("trend", "momentum", "volatility_location", "market_structure", "participation")


def frame(direction="LONG", votes=5, event="NONE"):
    family = {
        name: (direction if direction in ("LONG", "SHORT") and i < votes else "NEUTRAL")
        for i, name in enumerate(FAMILIES)
    }
    return {
        "decisions_report": {
            "score_long": 4.0 if direction == "LONG" else 0.0,
            "score_short": 4.0 if direction == "SHORT" else 0.0,
            "family_directions": family,
        },
        "market_structure": {"event": event},
    }


def frames(votes=5):
    return {
        1: frame(direction="SHORT", votes=5),
        5: frame(direction="LONG", votes=votes),
        15: frame(direction="LONG", votes=votes),
        30: frame(direction="NEUTRAL", votes=0),
        60: frame(direction="SHORT", votes=5),
        120: frame(direction="SHORT", votes=5),
        240: frame(direction="SHORT", votes=5),
    }


class MTFPolicyFourOfFiveTests(unittest.TestCase):
    def test_primary_5m_15m_and_four_of_five_families_pass_with_neutral_30m(self):
        result = main._evaluate_mtf_family_consensus(frames(votes=4))
        self.assertEqual(main.DECISION_REQUIRED_VOTES, 4)
        self.assertEqual(result["family_long_votes"], 4)
        self.assertEqual(result["direction"], "LONG")
        self.assertTrue(result["one_hour_countertrend"])

    def test_three_of_five_families_fail_closed(self):
        result = main._evaluate_mtf_family_consensus(frames(votes=3))
        self.assertEqual(result["family_long_votes"], 3)
        self.assertEqual(result["direction"], "NEUTRAL")

    def test_30m_opposite_direction_without_confirmed_structure_is_context_not_veto(self):
        data = frames()
        data[30] = frame(direction="SHORT", votes=5, event="NONE")
        result = main._evaluate_mtf_family_consensus(data)
        self.assertEqual(result["direction"], "LONG")
        self.assertFalse(result["opposite_choch_block"])

    def test_30m_opposite_confirmed_structure_blocks(self):
        data = frames()
        data[30] = frame(direction="SHORT", votes=5, event="CHOCH_BEARISH")
        result = main._evaluate_mtf_family_consensus(data)
        self.assertEqual(result["direction"], "NEUTRAL")
        self.assertTrue(result["opposite_choch_block"])
        self.assertEqual(result["thirty_opposite_structure_frames"], [30])

    def test_5m_and_15m_must_agree(self):
        data = frames()
        data[15] = frame(direction="SHORT", votes=5)
        result = main._evaluate_mtf_family_consensus(data)
        self.assertEqual(result["direction"], "NEUTRAL")
        self.assertTrue(result["execution_conflict"])

    def test_1h_opposition_and_2h_4h_opposition_do_not_veto(self):
        data = frames()
        data[60] = frame(direction="SHORT", votes=5, event="CHOCH_BEARISH")
        data[120] = frame(direction="SHORT", votes=5, event="CHOCH_BEARISH")
        data[240] = frame(direction="SHORT", votes=5, event="CHOCH_BEARISH")
        result = main._evaluate_mtf_family_consensus(data)
        self.assertEqual(result["direction"], "LONG")
        self.assertFalse(result["opposite_choch_block"])
        self.assertFalse(result["hard_higher_conflict"])
        self.assertTrue(result["one_hour_countertrend"])

    def test_missing_30m_structural_snapshot_fails_closed(self):
        data = frames()
        del data[30]
        result = main._evaluate_mtf_family_consensus(data)
        self.assertEqual(result["direction"], "NEUTRAL")
        self.assertFalse(result["required_coverage"])
        self.assertEqual(result["missing_required_timeframes"], [30])

    def test_opposing_choch_on_both_primary_frames_blocks(self):
        data = frames()
        data[5] = frame(direction="LONG", votes=5, event="CHOCH_BEARISH")
        data[15] = frame(direction="LONG", votes=5, event="CHOCH_BEARISH")
        result = main._evaluate_mtf_family_consensus(data)
        self.assertEqual(result["direction"], "NEUTRAL")
        self.assertTrue(result["opposite_choch_block"])
        self.assertEqual(result["primary_opposite_choch_frames"], [5, 15])

    def test_1m_and_1d_never_vote_or_veto(self):
        data = frames()
        data[1] = frame(direction="SHORT", votes=5, event="CHOCH_BEARISH")
        data[1440] = frame(direction="SHORT", votes=5, event="CHOCH_BEARISH")
        result = main._evaluate_mtf_family_consensus(data)
        self.assertEqual(result["direction"], "LONG")
        self.assertEqual(result["timing_frame_direction"], "SHORT")
        self.assertEqual(result["daily_context_direction"], "SHORT")


if __name__ == "__main__":
    unittest.main()
