
from impulse_forecast import build_impulse_forecast


def _report():
    return {
        "timeframe_minutes": 1,
        "core_validation_passed": True,
        "core_technical_contract_passed": True,
        "price": 100.0,
        "atr14": 1.0,
        "symbol": "TESTUSDT",
        "last_closed_candle_timestamp": 1700000000,
        "last_closed_candle": {
            "timestamp": 1700000000, "open": 100.1, "high": 100.2,
            "low": 99.6, "close": 99.8,
        },
        "market_structure": {
            "swing_lows": [98.0], "confirmed_swing_lows": [98.0],
            "swing_highs": [102.0], "confirmed_swing_highs": [102.0],
        },
        "support_levels": [98.9],
        "resistance_levels": [103.0],
        "contract_rules": {"tick_size": 0.01},
        "two_minute_context": {"valid": True, "timeframe_minutes": 2, "atr14": 1.2,
            "swing_lows": [98.0], "swing_highs": [102.0],
            "last_closed_candle_timestamp": 1700000000,
            "last_closed_candle": {"timestamp": 1700000000, "open": 100.1, "high": 100.2,
                "low": 99.6, "close": 99.8},
            "source": "AGGREGATED_FROM_VALIDATED_1M_BYBIT_CANDLES"},
    }


def test_fibonacci_only_refines_existing_structure_target_as_confluence():
    result = build_impulse_forecast(
        _report(), "LONG", {"direction": "SHORT", "signature": "counter-pulse-1"}
    )
    assert result is not None
    assert result["fibonacci_confluence_used"] is True
    assert result["fibonacci_selected_ratio"] == 0.786
    assert result["fibonacci_selected_price"] < 100.0
    assert [item["ratio"] for item in result["fibonacci_extension_context_levels"]] == [1.272, 1.618]
    assert result["fibonacci_extensions_are_context_only"] is True
    assert result["entry_zone_low"] < result["entry_zone_mid"] < result["entry_zone_high"]
    assert result["target_basis"].startswith("1M_2M_CONFIRMED_SWING_STRUCTURE")


def test_no_fibonacci_swings_keeps_structural_forecast_without_fib_vote():
    report = _report()
    report["market_structure"] = {"swing_lows": [], "swing_highs": []}
    report["two_minute_context"]["swing_lows"] = []
    report["two_minute_context"]["swing_highs"] = []
    result = build_impulse_forecast(
        report, "LONG", {"direction": "SHORT", "signature": "counter-pulse-2"}
    )
    assert result is not None
    assert result["fibonacci_confluence_used"] is False
    assert result["fibonacci_selected_ratio"] is None
    assert result["entry_zone_mid"] == 98.9


def test_fibonacci_does_not_create_forecast_without_structural_target():
    report = _report()
    report["support_levels"] = []
    report["market_structure"] = {"swing_lows": [], "swing_highs": []}
    report["two_minute_context"]["swing_lows"] = []
    report["two_minute_context"]["swing_highs"] = []
    assert build_impulse_forecast(
        report, "LONG", {"direction": "SHORT", "signature": "counter-pulse-3"}
    ) is None


def test_fibonacci_forecast_diagnostics_are_visible_in_prepared_telegram_message():
    from telegram import _format_operational_event
    message = _format_operational_event("SCANNER", "PREPARED_ENTRY_ZONE", {
        "scenario_id": "fib-test", "symbol": "TESTUSDT", "direction": "LONG",
        "impulse_direction": "SHORT", "impulse_target_low": 98.8, "impulse_target_high": 99.0,
        "entry_zone_low": 98.8, "entry_zone_high": 99.0, "invalidation_price": 97.9,
        "fibonacci_selected_ratio": 0.618, "fibonacci_selected_price": 98.9,
        "fibonacci_extension_context_levels": [{"ratio": 1.272, "price": 103.1}, {"ratio": 1.618, "price": 104.5}],
    })
    assert "Fibonacci Confluence: 0.618 · 98.9" in message
    assert "Fibonacci Extension (контекст): 1.272: 103.1 / 1.618: 104.5" in message
