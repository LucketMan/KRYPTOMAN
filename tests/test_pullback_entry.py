import main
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


def test_confirmed_forecast_target_precedes_generic_1m_pivot_candidates():
    report = {
        "pullback_entry_context": {"status": "CANDIDATE_CORRECTIVE_PULLBACK"},
        "swing_lows_1m": [99.2, 98.8],
        "impulse_forecast_state": {
            "status": "CONFIRMED", "trade_direction": "LONG",
            "entry_zone_mid": 99.35, "entry_zone_low": 99.30, "entry_zone_high": 99.40,
        },
    }
    candidates = _pullback_entry_candidates(report, is_long=True, price=100.0, atr=0.5)
    assert candidates[0][1] == 99.35
    assert candidates[0][2] == "1M_IMPULSE_FORECAST_TARGET"


def test_forecast_target_is_not_used_for_opposite_trade_direction():
    report = {
        "pullback_entry_context": {"status": "CANDIDATE_CORRECTIVE_PULLBACK"},
        "swing_lows_1m": [99.2],
        "impulse_forecast_state": {
            "status": "CONFIRMED", "trade_direction": "SHORT",
            "entry_zone_mid": 100.8, "entry_zone_low": 100.7, "entry_zone_high": 100.9,
        },
    }
    candidates = _pullback_entry_candidates(report, is_long=True, price=100.0, atr=0.5)
    assert all(item[2] != "1M_IMPULSE_FORECAST_TARGET" for item in candidates)


def test_confirmed_forecast_target_precedes_generic_swing_candidates():
    report = {
        "pullback_entry_context": {
            "status": "CANDIDATE_CORRECTIVE_PULLBACK",
            "forecast_id": "TESTUSDT|LONG|99.0|98.8|60",
            "forecast_target_price": 99.0,
            "forecast_zone_low": 98.95,
            "forecast_zone_high": 99.05,
        },
        "impulse_forecast_state": {
            "status": "CONFIRMED",
            "trade_direction": "LONG",
            "entry_zone_mid": 99.0,
            "entry_zone_low": 98.95,
            "entry_zone_high": 99.05,
            "forecast_id": "TESTUSDT|LONG|99.0|98.8|60",
        },
        "mtf_structural_levels": {"swing_lows_1m": [99.2, 98.8]},
    }
    candidates = _pullback_entry_candidates(report, is_long=True, price=100.0, atr=0.5)
    assert candidates[0][1] == 99.0
    assert candidates[0][2] == "1M_IMPULSE_FORECAST_TARGET"


def test_final_signal_quality_preserves_forecast_identity_for_restart_deduplication():
    import inspect
    source = inspect.getsource(main.evaluate_signal_quality)
    forecast_branch = source.index("if forecast_confirmed:")
    generic_branch = source.index("elif final_side and early_event")
    assert forecast_branch < generic_branch
    assert '"forecast_id": forecast_state.get("forecast_id")' in source



def test_1m_impulse_warning_uses_speed_acceleration_candle_shape_and_sequence():
    report = {
        "timeframe_minutes": 1,
        "symbol": "TESTUSDT",
        "price": 99.5,
        "rsi14": 40.0,
        "macd_histogram": -0.12,
        "volume_ratio": 1.6,
        "last_closed_candle_timestamp": 120000,
        "last_closed_candle": {
            "open": 100.0, "high": 100.1, "low": 99.4, "close": 99.5,
        },
        "market_structure": {"event": "BOS_BEARISH"},
        "microstructure": {"liquidity": {}, "keltner": {}},
        "price_action_context": {
            "three_bar_speed_atr": -0.42,
            "three_bar_acceleration_atr": -0.08,
            "candle_body_ratio": 0.62,
            "upper_wick_ratio": 0.08,
            "lower_wick_ratio": 0.12,
            "bullish_candles_last3": 0,
            "bearish_candles_last3": 3,
        },
        "decisions_report": {
            "family_directions": {
                "trend": "SHORT", "momentum": "SHORT", "market_structure": "SHORT",
            },
            "score_long": 0.2,
            "score_short": 2.0,
        },
    }
    event = main._build_early_market_warning(report)
    assert event is not None
    assert event["direction"] == "SHORT"
    assert "PRICE_SPEED_ACCELERATION_ATR_CONFLUENCE" in event["evidence"]
    assert "CANDLE_BODY_WICK_IMPULSE_CONFIRMATION" in event["evidence"]
    assert "DIRECTIONAL_THREE_CANDLE_SEQUENCE" in event["evidence"]




def test_unvalidated_1m_countermove_does_not_veto_senior_mtf_direction():
    import inspect
    quality_source = inspect.getsource(main.evaluate_signal_quality)
    branch_start = quality_source.index("elif final_side and early_event")
    branch_end = quality_source.index("# Strong-impulse quality gate", branch_start)
    unvalidated_branch = quality_source[branch_start:branch_end]
    assert "warnings.append" in unvalidated_branch
    assert "reasons.append" not in unvalidated_branch
    assert not hasattr(main, "_active_early_market_warning_opposes")
    record_source = inspect.getsource(main._record_scenario)
    assert "_active_early_market_warning_opposes" not in record_source

