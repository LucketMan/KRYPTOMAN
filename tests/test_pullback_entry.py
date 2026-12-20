from main import _validated_countertrend_pullback


def _report(side="LONG"):
    opposite = "SHORT" if side == "LONG" else "LONG"
    frames = {tf: {"direction": side + " BIAS"} for tf in ("5m", "15m", "30m", "1h", "4h")}
    return {
        "multi_timeframe_alignment": {"timeframes": frames},
        "indicator_context_mtf": {"structure_events": []},
        "market_structure": {"event": "NONE"},
    }, {
        "direction": opposite,
        "stage": "EARLY WARNING",
        "classification": "COUNTER_IMPULSE_TIMING_ONLY",
        "evidence": ["COUNTER_IMPULSE_STRUCTURE_EMA20_MACD_ALIGNMENT"],
    }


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


from main import _has_confirmed_pullback_entry_context


def test_final_entry_requires_confirmed_counter_impulse_zone_for_long_and_short():
    for side in ("LONG", "SHORT"):
        report = {"pullback_entry_context": {
            "status": "CANDIDATE_CORRECTIVE_PULLBACK",
            "continuation_direction": side,
            "entry_zone_state": "STRUCTURAL_LIMIT_ZONE_READY",
            "candidate_entry_zone_price": 99.0,
            "candidate_entry_zone_low": 98.8,
            "candidate_entry_zone_high": 99.2,
        }}
        assert _has_confirmed_pullback_entry_context(report, side)
        report["pullback_entry_context"]["continuation_direction"] = "SHORT" if side == "LONG" else "LONG"
        assert not _has_confirmed_pullback_entry_context(report, side)


def test_final_entry_rejects_missing_or_unconfirmed_1m_zone():
    assert not _has_confirmed_pullback_entry_context({}, "LONG")
    assert not _has_confirmed_pullback_entry_context(
        {"pullback_entry_context": {"status": "CANDIDATE_CORRECTIVE_PULLBACK",
                                    "continuation_direction": "LONG",
                                    "entry_zone_state": "WAITING_FOR_ZONE"}}, "LONG")
