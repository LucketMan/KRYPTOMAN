import main

FAMILIES=("trend","momentum","volatility_location","market_structure","participation")

def frame(direction="LONG", votes=4, event="NONE"):
    family={name: (direction if i < votes else "NEUTRAL") for i,name in enumerate(FAMILIES)}
    return {"decisions_report":{"score_long":4.0 if direction=="LONG" else 0.0,
            "score_short":4.0 if direction=="SHORT" else 0.0,
            "family_directions":family},
            "market_structure":{"event":event}}

def frames(votes=4):
    return {5:frame(votes=votes),15:frame(votes=votes),30:frame(votes=votes),
            60:frame(votes=votes),240:frame(votes=votes)}

def test_four_of_five_families_and_two_frames_with_1h_support_pass():
    result=main._evaluate_mtf_family_consensus(frames())
    assert main.DECISION_REQUIRED_VOTES == 4
    assert result["family_long_votes"] == 4
    assert result["direction"] == "LONG"

def test_three_of_five_families_fail_closed():
    result=main._evaluate_mtf_family_consensus(frames(votes=3))
    assert result["family_long_votes"] == 3
    assert result["direction"] == "NEUTRAL"

def test_daily_context_cannot_veto_intraday_candidate():
    data=frames()
    data[1440]=frame(direction="SHORT",votes=5)
    result=main._evaluate_mtf_family_consensus(data)
    assert result["direction"] == "LONG"
    assert result["daily_context_direction"] == "SHORT"

def test_30m_directional_conflict_blocks_candidate():
    data=frames()
    data[30]=frame(direction="SHORT",votes=5)
    result=main._evaluate_mtf_family_consensus(data)
    assert result["direction"] == "NEUTRAL"
    assert result["execution_conflict"]

def test_requires_support_from_1h_or_4h():
    data={5:frame(),15:frame(),30:frame()}
    result=main._evaluate_mtf_family_consensus(data)
    assert result["direction"] == "NEUTRAL"
    assert result["hard_higher_conflict"]
    data[240]=frame()
    result=main._evaluate_mtf_family_consensus(data)
    assert result["direction"] == "LONG"

def test_opposing_higher_timeframe_choch_blocks_candidate():
    data=frames()
    data[240]=frame(event="CHOCH_BEARISH")
    result=main._evaluate_mtf_family_consensus(data)
    assert result["direction"] == "NEUTRAL"
    assert result["opposite_choch_block"]

def test_opposing_1h_choch_blocks_candidate():
    data=frames()
    data[60]=frame(event="CHOCH_BEARISH")
    result=main._evaluate_mtf_family_consensus(data)
    assert result["direction"] == "NEUTRAL"
    assert result["opposite_choch_block"]
    assert result["opposite_choch_frames"] == [60]

def test_opposing_5m_and_15m_choch_pair_blocks_candidate():
    data=frames()
    data[5]=frame(event="CHOCH_BEARISH")
    data[15]=frame(event="CHOCH_BEARISH")
    result=main._evaluate_mtf_family_consensus(data)
    assert result["direction"] == "NEUTRAL"
    assert result["opposite_choch_block"]
    assert result["primary_opposite_choch_frames"] == [5, 15]

def test_2h_alone_does_not_satisfy_1h_or_4h_support():
    data={5:frame(),15:frame(),30:frame(),120:frame()}
    result=main._evaluate_mtf_family_consensus(data)
    assert result["candidate"] == "LONG"
    assert result["direction"] == "NEUTRAL"
    assert result["higher_support"] is False
    assert result["hard_higher_conflict"] is True
