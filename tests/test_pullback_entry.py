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


def test_opposing_senior_frame_fails_closed():
    report, event = _report("LONG")
    report["multi_timeframe_alignment"]["timeframes"]["4h"]["direction"] = "SHORT BIAS"
    assert not _validated_countertrend_pullback(report, "LONG", event)


def test_confirmed_opposite_structure_fails_closed():
    report, event = _report("LONG")
    report["indicator_context_mtf"]["structure_events"] = [{"event": "CHOCH_BEARISH", "timeframe": "15m"}]
    assert not _validated_countertrend_pullback(report, "LONG", event)


def test_same_side_1m_is_not_countertrend_pullback():
    report, event = _report("LONG")
    event["direction"] = "LONG"
    assert not _validated_countertrend_pullback(report, "LONG", event)
