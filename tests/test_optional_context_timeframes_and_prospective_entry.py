"""Regression tests for optional senior context and immediate prospective signal admission."""

import main


FAMILIES = ("trend", "momentum", "volatility_location", "market_structure", "participation")


def frame(side="LONG"):
    long_score, short_score = (8.0, 2.0) if side == "LONG" else (2.0, 8.0) if side == "SHORT" else (5.0, 5.0)
    family_directions = {name: side for name in FAMILIES}
    decision = {
        "score_long": long_score,
        "score_short": short_score,
        "family_directions": family_directions,
        "status": "OK",
    }
    return {"decisions_report": decision, "market_structure": {"event": "NONE"}}


def main_frames():
    return {5: frame(), 15: frame(), 30: frame(), 60: frame()}


def test_long_passes_with_no_4h_or_2h_data():
    result = main._evaluate_mtf_family_consensus(main_frames())
    assert result["direction"] == "LONG"
    assert result["required_coverage"] is True
    assert result["missing_required_timeframes"] == []
    assert result["context_confidence_label"] == "NEUTRAL_OR_UNAVAILABLE_4H_2H_CONTEXT"


def test_opposing_4h_and_2h_are_context_not_veto():
    reports = main_frames()
    reports[120] = frame("SHORT")
    reports[240] = frame("SHORT")
    result = main._evaluate_mtf_family_consensus(reports)
    assert result["direction"] == "LONG"
    assert result["hard_higher_conflict"] is False
    assert result["context_confidence_label"] == "OPPOSING_4H_2H_CONTEXT"


def test_neutral_4h_and_2h_do_not_block_main_scenario():
    reports = main_frames()
    reports[120] = frame("NEUTRAL")
    reports[240] = frame("NEUTRAL")
    result = main._evaluate_mtf_family_consensus(reports)
    assert result["direction"] == "LONG"


def test_entry_confirmation_compatibility_hook_never_waits_or_confirms():
    assert main.ENTRY_CONFIRMATION_TIMEFRAMES == set()
    assert main._advance_scenario_entry_confirmation({}, {}) is False



def test_per_frame_alignment_ignores_optional_4h_2h_direction_conflict():
    reports = []
    for minutes in (5, 15, 30, 60):
        reports.append({"symbol": "TESTUSDT", "timeframe_minutes": minutes, "direction": "LONG BIAS"})
    for minutes in (120, 240):
        reports.append({"symbol": "TESTUSDT", "timeframe_minutes": minutes, "direction": "SHORT BIAS"})
    main.apply_multi_timeframe_alignment(reports)
    five_minute = next(item for item in reports if item["timeframe_minutes"] == 5)
    assert five_minute["multi_timeframe_alignment"]["status"] == "EXECUTION_CONTEXT"
    assert five_minute["multi_timeframe_alignment"]["optional_context_timeframes"] == {"2h": "SHORT BIAS", "4h": "SHORT BIAS"}


def test_prospective_zone_is_signal_ready_without_touch_or_retest_state():
    scenario = {
        "entry_zone_forecast_status": "PROSPECTIVE_MTF_STRUCTURAL_PULLBACK",
        "entry_zone_waits_for_touch": False,
        "entry_zone_waits_for_minute_confirmation": False,
        "entry_price": 100.0, "entry_zone_low": 99.9, "entry_zone_high": 100.1,
    }
    assert main._prospective_entry_zone_ready(scenario) is True
    scenario["entry_zone_waits_for_touch"] = True
    assert main._prospective_entry_zone_ready(scenario) is False


def test_supportive_optional_4h_2h_adds_context_confidence_without_becoming_required():
    reports = main_frames()
    reports[120] = frame("LONG")
    reports[240] = frame("LONG")
    result = main._evaluate_mtf_family_consensus(reports)
    assert result["direction"] == "LONG"
    assert result["required_coverage"] is True
    assert result["context_confidence_label"] == "SUPPORTIVE_4H_2H_CONTEXT"

def test_five_minute_countertrend_pullback_does_not_veto_main_scenario():
    reports = main_frames()
    reports[5] = frame("SHORT")
    result = main._evaluate_mtf_family_consensus(reports)
    assert result["candidate"] == "LONG"
    assert result["direction"] == "LONG"
    assert result["scenario_frame_aligned"] is True
    assert result["directional_score_frames"] == [15, 60]


def test_five_minute_direction_alone_cannot_create_or_reverse_scenario():
    reports = main_frames()
    reports[15] = frame("NEUTRAL")
    reports[30] = frame("LONG")
    reports[60] = frame("LONG")
    reports[5] = frame("SHORT")
    result = main._evaluate_mtf_family_consensus(reports)
    assert result["candidate"] == "LONG"
    assert result["direction"] == "NEUTRAL"
    assert result["scenario_frame_aligned"] is False


def test_five_minute_frame_remains_required_for_entry_coverage():
    reports = main_frames()
    reports.pop(5)
    result = main._evaluate_mtf_family_consensus(reports)
    assert result["required_coverage"] is False
    assert result["direction"] == "NEUTRAL"
    assert 5 in result["missing_required_timeframes"]

def test_5m_countertrend_does_not_create_per_frame_mtf_conflict():
    reports = []
    for minutes, direction in ((5, "SHORT BIAS"), (15, "LONG BIAS"),
                               (30, "SHORT BIAS"), (60, "LONG BIAS"),
                               (120, "SHORT BIAS"), (240, "SHORT BIAS")):
        reports.append({"symbol": "TESTUSDT", "timeframe_minutes": minutes,
                        "direction": direction})
    main.apply_multi_timeframe_alignment(reports)
    five = next(x for x in reports if x["timeframe_minutes"] == 5)
    fifteen = next(x for x in reports if x["timeframe_minutes"] == 15)
    thirty = next(x for x in reports if x["timeframe_minutes"] == 30)
    assert five["multi_timeframe_alignment"]["status"] == "EXECUTION_CONTEXT"
    assert thirty["multi_timeframe_alignment"]["status"] == "STRUCTURAL_CONTEXT"
    assert fifteen["multi_timeframe_alignment"]["status"] == "ALIGNED"


def test_15m_direction_must_align_with_1h_trend_reference():
    reports = []
    for minutes, direction in ((5, "SHORT BIAS"), (15, "SHORT BIAS"),
                               (30, "LONG BIAS"), (60, "LONG BIAS")):
        reports.append({"symbol": "TESTUSDT", "timeframe_minutes": minutes,
                        "direction": direction})
    main.apply_multi_timeframe_alignment(reports)
    fifteen = next(x for x in reports if x["timeframe_minutes"] == 15)
    assert fifteen["multi_timeframe_alignment"]["status"] == "CONFLICT"

