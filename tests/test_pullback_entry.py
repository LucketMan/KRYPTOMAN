"""No minute counter-impulse or pullback timing is used by trade logic."""
from main import _validated_countertrend_pullback, _pullback_entry_candidates

def test_countertrend_pullback_helper_is_disabled_for_long_and_short():
    assert not _validated_countertrend_pullback({}, "LONG", {"direction":"SHORT"})
    assert not _validated_countertrend_pullback({}, "SHORT", {"direction":"LONG"})

def test_missing_or_conflicting_minute_data_does_not_create_entry_gate():
    assert not _validated_countertrend_pullback({}, "LONG", None)
    assert not _validated_countertrend_pullback({"one_minute_forecast_source":{}}, "SHORT", None)

def test_long_entry_candidates_use_mtf_support_and_swing():
    report={"support_levels":[99.2],"mtf_structural_levels":{"supports":[99.2],"swing_lows":[99.1]}}
    candidates=_pullback_entry_candidates(report,is_long=True,price=100,atr=.5)
    assert candidates and candidates[0][1]==99.2
    assert candidates[0][2]=="MTF_SUPPORT_RESISTANCE"

def test_short_entry_candidates_use_mtf_resistance_and_swing():
    report={"resistance_levels":[100.8],"mtf_structural_levels":{"resistances":[100.8],"swing_highs":[100.9]}}
    candidates=_pullback_entry_candidates(report,is_long=False,price=100,atr=.5)
    assert candidates and candidates[0][1]==100.8
    assert candidates[0][2]=="MTF_SUPPORT_RESISTANCE"

def test_minute_only_swing_liquidity_and_atr_are_ignored():
    report={"swing_lows_1m":[99.2],"mtf_structural_levels":{"swing_lows_1m":[99.1],"atr14_1m":.1,
        "liquidity_sweep_1m":{"status":"READY","event":"LIQUIDITY_SWEEP_LOW","direction":"LONG","swept_level":99.5}}}
    assert _pullback_entry_candidates(report,is_long=True,price=100,atr=.5)==[]

def test_distant_structural_level_does_not_invent_entry_zone():
    report={"support_levels":[95.0]}
    assert not _pullback_entry_candidates(report,is_long=True,price=100,atr=.5)
