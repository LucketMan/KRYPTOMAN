import main
from main import _validated_countertrend_pullback


def _report(side="LONG"):
    opposite = "SHORT" if side == "LONG" else "LONG"
    frames = {
        "5m": {"direction": side + " BIAS", "structure_event": "NONE"},
        "15m": {"direction": side + " BIAS", "structure_event": "NONE"},
        "30m": {"direction": "NEUTRAL", "structure_event": "NONE"},
        "1h": {"direction": opposite + " BIAS", "structure_event": "CHOCH_BEARISH" if side == "LONG" else "CHOCH_BULLISH"},
        "2h": {"direction": opposite + " BIAS", "structure_event": "NONE"},
        "4h": {"direction": opposite + " BIAS", "structure_event": "NONE"},
    }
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


def test_opposing_1h_is_context_and_does_not_veto_prepared_forecast():
    report, event = _report("LONG")
    report["multi_timeframe_alignment"]["timeframes"]["1h"]["direction"] = "SHORT BIAS"
    assert _validated_countertrend_pullback(report, "LONG", event)


def test_opposing_2h_and_4h_are_context_and_do_not_veto_prepared_forecast():
    report, event = _report("LONG")
    report["multi_timeframe_alignment"]["timeframes"]["2h"]["direction"] = "SHORT BIAS"
    report["multi_timeframe_alignment"]["timeframes"]["4h"]["direction"] = "SHORT BIAS"
    assert _validated_countertrend_pullback(report, "LONG", event)


def test_neutral_30m_is_allowed():
    report, event = _report("LONG")
    report["multi_timeframe_alignment"]["timeframes"]["30m"]["direction"] = "NEUTRAL"
    assert _validated_countertrend_pullback(report, "LONG", event)


def test_30m_opposite_confirmed_structure_blocks():
    report, event = _report("LONG")
    report["multi_timeframe_alignment"]["timeframes"]["30m"]["structure_event"] = "CHOCH_BEARISH"
    assert not _validated_countertrend_pullback(report, "LONG", event)


def test_30m_opposite_direction_without_structural_break_is_context_only():
    report, event = _report("LONG")
    report["multi_timeframe_alignment"]["timeframes"]["30m"]["direction"] = "SHORT BIAS"
    report["multi_timeframe_alignment"]["timeframes"]["30m"]["structure_event"] = "NONE"
    assert _validated_countertrend_pullback(report, "LONG", event)


def test_primary_15m_opposition_blocks():
    report, event = _report("LONG")
    report["multi_timeframe_alignment"]["timeframes"]["15m"]["direction"] = "SHORT BIAS"
    assert not _validated_countertrend_pullback(report, "LONG", event)


def test_same_direction_1m_event_is_not_a_countertrend_pullback():
    report, event = _report("LONG")
    event["direction"] = "LONG"
    assert not _validated_countertrend_pullback(report, "LONG", event)
