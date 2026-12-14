"""
KRYPTONITE AI — Adapter
======================

Stable data-contract bridge between MAIN.PY and shared models/components.
Python-only: no network access, trading execution, account access, or LLMs.

Public API:
    build_market_data(candle, symbol, timeframe)
    build_technical_analysis(analysis)
    normalize_candles(candles, timeframe, ...)
    validate_market_data(...)
    validate_candles(...)
    adapt_snapshot(candle, analysis, ...)
    get_adapter_status()

The adapter preserves the existing shared-model field names and accepts the
native report schema produced by MAIN.PY. Missing optional indicators remain
None; the adapter never fabricates indicator values.
"""
from __future__ import annotations

from datetime import datetime, timezone
from math import isfinite
from typing import Any, Optional, Mapping, Sequence

try:  # Standalone project layout (canonical release layout).
    from models import MarketData, TechnicalAnalysis, FibonacciLevels
    import data_validator as _data_validator
except ImportError:  # Package layout compatibility.
    from .models import MarketData, TechnicalAnalysis, FibonacciLevels
    from . import data_validator as _data_validator

VERSION = "1.0.2"
SUPPORTED_TIMEFRAMES = {
    "1": 60,
    "5": 300,
    "15": 900,
    "30": 1800,
    "60": 3600,
    "120": 7200,
    "240": 14400,
    "D": 86400,
}
_MINUTES_TO_BYBIT = {
    1: "1", 5: "5", 15: "15", 30: "30",
    60: "60", 120: "120", 240: "240", 1440: "D",
}


def _read(mapping: Any, *keys: str, default: Any = None) -> Any:
    """Read the first present key from a mapping without treating zero as absent."""
    if not isinstance(mapping, Mapping):
        return default
    for key in keys:
        if key in mapping:
            return mapping[key]
    return default


def _to_timestamp(value: Any) -> int:
    """Convert Unix seconds/ms, datetime, or ISO-8601 to integer Unix seconds.

    Naive datetimes/ISO strings are interpreted as UTC. Booleans, non-finite,
    negative, malformed, and out-of-range timestamps are rejected.
    """
    if isinstance(value, bool) or value is None:
        raise ValueError("Timestamp is missing or invalid")
    try:
        if isinstance(value, datetime):
            dt = value if value.tzinfo is not None else value.replace(tzinfo=timezone.utc)
            raw = dt.timestamp()
        elif isinstance(value, str):
            token = value.strip()
            if not token:
                raise ValueError("Timestamp is empty")
            try:
                raw = float(token)
            except ValueError:
                normalized = token[:-1] + "+00:00" if token.endswith(("Z", "z")) else token
                dt = datetime.fromisoformat(normalized)
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
                raw = dt.timestamp()
        else:
            raw = float(value)
    except (TypeError, ValueError, OverflowError, OSError) as exc:
        raise ValueError("Invalid timestamp") from exc

    if not isfinite(raw) or raw < 0:
        raise ValueError("Timestamp must be finite and non-negative")
    if raw > 10_000_000_000:
        raw /= 1000.0
    if raw > 253_402_300_799:
        raise ValueError("Timestamp is outside the supported datetime range")
    return int(raw)


def _finite_float(value: Any, field_name: str) -> float:
    if isinstance(value, bool) or value is None:
        raise ValueError(f"{field_name} must be a finite number")
    try:
        result = float(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(f"{field_name} must be a finite number") from exc
    if not isfinite(result):
        raise ValueError(f"{field_name} must be finite (NaN/Infinity are invalid)")
    return result


def _optional_float(value: Any, field_name: str = "optional indicator") -> Optional[float]:
    """Return None only for genuinely absent optional values; reject bad values."""
    if value is None:
        return None
    return _finite_float(value, field_name)


def _timeframe(value: Any, *, minutes: Any = None) -> str:
    """Normalize MAIN minute values and Bybit interval tokens to model timeframe."""
    candidate = minutes if minutes is not None else value
    if isinstance(candidate, bool):
        raise ValueError("Invalid timeframe")
    if isinstance(candidate, (int, float)):
        if not isfinite(float(candidate)) or int(candidate) != float(candidate):
            raise ValueError("Timeframe must be an integer minute count")
        minute_value = int(candidate)
        if minute_value in _MINUTES_TO_BYBIT:
            return _MINUTES_TO_BYBIT[minute_value]
        # A direct numeric Bybit interval such as 1/5/15/60 is already minutes.
        raise ValueError(f"Unsupported timeframe: {candidate!r}")
    if not isinstance(candidate, str) or not candidate.strip():
        raise ValueError("Timeframe is missing")
    token = candidate.strip()
    upper = token.upper()
    aliases = {
        "1M": "1", "5M": "5", "15M": "15", "30M": "30",
        "1H": "60", "4H": "240", "1D": "D", "D": "D",
        "60M": "60", "240M": "240", "1440M": "D",
    }
    if upper in aliases:
        return aliases[upper]
    if token in SUPPORTED_TIMEFRAMES:
        return token
    if token.isdigit() and int(token) in _MINUTES_TO_BYBIT:
        return _MINUTES_TO_BYBIT[int(token)]
    raise ValueError(f"Unsupported timeframe: {candidate!r}")


def _normalize_candle_row(row: Any) -> dict[str, Any]:
    """Normalize a Bybit REST row or a named candle mapping."""
    if isinstance(row, (list, tuple)):
        if len(row) < 6:
            raise ValueError("Bybit candle row must contain at least 6 fields")
        raw = {
            "timestamp": row[0], "open": row[1], "high": row[2],
            "low": row[3], "close": row[4], "volume": row[5],
            "turnover": row[6] if len(row) > 6 else None,
        }
    elif isinstance(row, Mapping):
        raw = {
            "timestamp": _read(row, "timestamp", "start", "startTime", "time", "ts"),
            "open": _read(row, "open", "open_price"),
            "high": _read(row, "high", "high_price"),
            "low": _read(row, "low", "low_price"),
            "close": _read(row, "close", "close_price"),
            "volume": _read(row, "volume", "base_volume"),
            "turnover": _read(row, "turnover", "quote_volume"),
        }
        for flag in ("confirm", "closed", "is_closed"):
            if flag in row:
                raw[flag] = row[flag]
    else:
        raise TypeError("Candle must be a mapping or a Bybit list/tuple row")

    normalized = {
        "timestamp": _to_timestamp(raw["timestamp"]),
        "open": _finite_float(raw["open"], "open"),
        "high": _finite_float(raw["high"], "high"),
        "low": _finite_float(raw["low"], "low"),
        "close": _finite_float(raw["close"], "close"),
        "volume": _finite_float(raw["volume"], "volume"),
    }
    if raw["turnover"] is not None:
        normalized["turnover"] = _finite_float(raw["turnover"], "turnover")
    for flag in ("confirm", "closed", "is_closed"):
        if flag in raw:
            normalized[flag] = raw[flag]
    if any(normalized[k] <= 0 for k in ("open", "high", "low", "close")):
        raise ValueError("OHLC prices must be positive")
    if normalized["volume"] < 0:
        raise ValueError("Volume must be non-negative")
    if "turnover" in normalized and normalized["turnover"] < 0:
        raise ValueError("Turnover must be non-negative")
    if normalized["high"] < max(normalized["open"], normalized["close"], normalized["low"]):
        raise ValueError("High price is below low/open/close")
    if normalized["low"] > min(normalized["open"], normalized["close"], normalized["high"]):
        raise ValueError("Low price is above high/open/close")
    return normalized


def build_market_data(
    candle: Any,
    symbol: str,
    timeframe: str,
) -> MarketData:
    """Convert one validated candle to the shared MarketData model."""
    if not isinstance(symbol, str) or not symbol.strip():
        raise ValueError("symbol must be a non-empty string")
    normalized = _normalize_candle_row(candle)
    tf = _timeframe(timeframe)
    source_symbol = _read(candle, "symbol", "s")
    if source_symbol is not None:
        if not isinstance(source_symbol, str) or source_symbol.strip().upper() != symbol.strip().upper():
            raise ValueError("Candle symbol does not match the requested symbol")
    source_timeframe = _read(candle, "timeframe", "interval")
    if source_timeframe is not None and _timeframe(source_timeframe) != tf:
        raise ValueError("Candle timeframe does not match the requested timeframe")
    return MarketData(
        symbol=symbol.strip().upper(),
        timeframe=tf,
        timestamp=normalized["timestamp"],
        open=normalized["open"],
        high=normalized["high"],
        low=normalized["low"],
        close=normalized["close"],
        volume=normalized["volume"],
        # The shared MarketData contract requires a numeric turnover. Zero is
        # used only when the source truly omits this optional field.
        turnover=normalized.get("turnover", 0.0),
    )


def _fibonacci_from_value(value: Any) -> Optional[FibonacciLevels]:
    if value is None:
        return None
    if isinstance(value, FibonacciLevels):
        value.validate()
        return value
    if not isinstance(value, Mapping):
        raise TypeError("fibonacci must be FibonacciLevels, a mapping, or None")

    high = _read(value, "swing_high", "high", "swingHigh")
    low = _read(value, "swing_low", "low", "swingLow")
    direction = _read(value, "direction")
    if isinstance(direction, str):
        direction = direction.strip().upper()
    retracement = _read(value, "retracement", "retracement_levels", default={})
    extension = _read(value, "extension", "extension_levels", default={})
    if not isinstance(retracement, Mapping) or not isinstance(extension, Mapping):
        raise TypeError("Fibonacci retracement and extension levels must be mappings")

    def normalize_levels(levels: Mapping, name: str) -> dict[float, float]:
        result: dict[float, float] = {}
        for ratio, price in levels.items():
            r = _finite_float(ratio, f"{name} ratio")
            p = _finite_float(price, f"{name} price")
            if r <= 0 or p <= 0:
                raise ValueError(f"{name} ratios and prices must be positive")
            result[r] = p
        return result

    return FibonacciLevels(
        swing_high=_finite_float(high, "fibonacci swing_high"),
        swing_low=_finite_float(low, "fibonacci swing_low"),
        direction=direction,
        retracement=normalize_levels(retracement, "retracement"),
        extension=normalize_levels(extension, "extension"),
    )


def build_technical_analysis(analysis: Mapping[str, Any]) -> TechnicalAnalysis:
    """Convert MAIN.PY's native analysis report to TechnicalAnalysis.

    Supports MAIN's current fields, including VWAP, ADX, Bollinger bands,
    Stochastic %K, Supertrend, support/resistance and Fibonacci. An indicator
    not computed or not supplied remains None; no proxy value is invented.
    """
    if not isinstance(analysis, Mapping):
        raise TypeError("analysis must be a mapping")
    symbol = _read(analysis, "symbol")
    if not isinstance(symbol, str) or not symbol.strip():
        raise ValueError("analysis.symbol must be a non-empty string")

    timestamp_value = _read(analysis, "timestamp_utc", "timestamp", "time")
    timestamp = _to_timestamp(timestamp_value)
    timeframe = _timeframe(
        _read(analysis, "timeframe"),
        minutes=_read(analysis, "timeframe_minutes"),
    )

    stochastic = _read(analysis, "stochastic")
    stochastic_k = _read(analysis, "stochastic_k", "stochasticK", default=stochastic)
    stochastic_d = _read(analysis, "stochastic_d", "stochasticD")

    return TechnicalAnalysis(
        symbol=symbol.strip().upper(),
        timeframe=timeframe,
        timestamp=timestamp,
        ema20=_optional_float(_read(analysis, "ema20"), "ema20"),
        ema50=_optional_float(_read(analysis, "ema50"), "ema50"),
        ema200=_optional_float(_read(analysis, "ema200"), "ema200"),
        rsi=_optional_float(_read(analysis, "rsi14", "rsi"), "rsi14"),
        macd=_optional_float(_read(analysis, "macd"), "macd"),
        macd_signal=_optional_float(_read(analysis, "macd_signal"), "macd_signal"),
        macd_histogram=_optional_float(_read(analysis, "macd_histogram"), "macd_histogram"),
        atr=_optional_float(_read(analysis, "atr14", "atr"), "atr14"),
        vwap=_optional_float(_read(analysis, "vwap"), "vwap"),
        adx=_optional_float(_read(analysis, "adx"), "adx"),
        supertrend=_optional_float(_read(analysis, "supertrend"), "supertrend"),
        stochastic_k=_optional_float(stochastic_k, "stochastic_k"),
        stochastic_d=_optional_float(stochastic_d, "stochastic_d"),
        bollinger_upper=_optional_float(_read(analysis, "bollinger_upper", "bb_upper"), "bollinger_upper"),
        bollinger_middle=_optional_float(_read(analysis, "bollinger_middle", "bb_middle"), "bollinger_middle"),
        bollinger_lower=_optional_float(_read(analysis, "bollinger_lower", "bb_lower"), "bollinger_lower"),
        fibonacci=_fibonacci_from_value(_read(analysis, "fibonacci")),
        volume_ratio=_optional_float(_read(analysis, "volume_ratio"), "volume_ratio"),
        volatility=_optional_float(_read(analysis, "volatility"), "volatility"),
        support_levels=_number_list(_read(analysis, "support_levels", default=[]), "support_levels"),
        resistance_levels=_number_list(_read(analysis, "resistance_levels", default=[]), "resistance_levels"),
        market_structure=_market_structure(_read(analysis, "market_structure", "structure", default="UNKNOWN")),
        candlestick_patterns=_string_list(_read(analysis, "candlestick_patterns", "patterns", default=[]), "candlestick_patterns"),
        divergences=_string_list(_read(analysis, "divergences", default=[]), "divergences"),
    )


def _number_list(value: Any, name: str) -> list[float]:
    if value is None:
        return []
    if not isinstance(value, (list, tuple)):
        raise TypeError(f"{name} must be a list or tuple")
    result = [_finite_float(item, f"{name}[{index}]") for index, item in enumerate(value)]
    if any(item <= 0 for item in result):
        raise ValueError(f"{name} values must be positive")
    return result


def _string_list(value: Any, name: str) -> list[str]:
    if value is None:
        return []
    if not isinstance(value, (list, tuple)):
        raise TypeError(f"{name} must be a list or tuple")
    result = []
    for index, item in enumerate(value):
        if not isinstance(item, str) or not item.strip():
            raise ValueError(f"{name}[{index}] must be a non-empty string")
        result.append(item.strip())
    return result


def _market_structure(value: Any) -> str:
    """Normalize MAIN's structured market-structure context for the shared model.

    MAIN intentionally emits a dictionary (status/trend/direction/event/score),
    while TechnicalAnalysis stores a compact descriptive string.  Preserve the
    strongest available descriptive label without stringifying the whole dict
    or inventing a directional bias.
    """
    if value is None:
        return "UNKNOWN"
    if isinstance(value, Mapping):
        # Prefer an actual structural event, then the classified trend, then
        # direction/status.  NONE/NEUTRAL are valid descriptive states.
        for key in ("event", "trend", "direction", "status"):
            candidate = value.get(key)
            if isinstance(candidate, str) and candidate.strip():
                return candidate.strip().upper()
        labels = value.get("labels")
        if isinstance(labels, (list, tuple)):
            normalized = [x.strip().upper() for x in labels
                          if isinstance(x, str) and x.strip()]
            if normalized:
                return "+".join(normalized)
        return "UNKNOWN"
    if isinstance(value, str):
        return value.strip().upper() if value.strip() else "UNKNOWN"
    raise TypeError("market_structure must be a string, mapping, or None")


def validate_market_data(
    market_data: Any,
    max_age_seconds: Optional[int] = None,
    now: Optional[float] = None,
    *,
    strict_freshness: bool = False,
):
    """Delegate candle validation to DATA_VALIDATOR; freshness is UNKNOWN unless bounded."""
    return _data_validator.validate_market_data(
        market_data,
        max_age_seconds=max_age_seconds,
        now=now,
        strict_freshness=strict_freshness,
    )


def validate_candles(
    candles: Any,
    timeframe_seconds: Optional[int] = None,
    max_age_seconds: Optional[int] = None,
    now: Optional[float] = None,
    *,
    require_closed: bool = False,
    sort_descending: bool = True,
    gap_tolerance: float = 1.5,
    strict_freshness: bool = False,
):
    """Delegate full candle-series checks to DATA_VALIDATOR."""
    return _data_validator.validate_candles(
        candles,
        timeframe_seconds=timeframe_seconds,
        max_age_seconds=max_age_seconds,
        now=now,
        require_closed=require_closed,
        sort_descending=sort_descending,
        gap_tolerance=gap_tolerance,
        strict_freshness=strict_freshness,
    )


def normalize_candles(
    candles: Sequence[Any],
    timeframe: str,
    *,
    require_closed: bool = False,
    sort_descending: bool = True,
) -> list[dict[str, Any]]:
    """Normalize Bybit rows to oldest-first dictionaries after strict validation."""
    if not isinstance(candles, (list, tuple)) or not candles:
        raise ValueError("candles must be a non-empty list or tuple")
    tf = _timeframe(timeframe)
    normalized = [_normalize_candle_row(row) for row in candles]
    result = validate_candles(
        normalized,
        timeframe_seconds=SUPPORTED_TIMEFRAMES[tf],
        require_closed=require_closed,
        sort_descending=sort_descending,
    )
    if not result.valid:
        raise ValueError("Invalid candle series: " + "; ".join(result.errors))
    timestamps = [item["timestamp"] for item in normalized]
    if len(set(timestamps)) != len(timestamps):
        raise ValueError("Duplicate candle timestamps detected")
    if len(timestamps) > 1 and timestamps[0] > timestamps[-1]:
        normalized.reverse()
    return normalized


def adapt_snapshot(
    candle: Any,
    analysis: Mapping[str, Any],
    *,
    max_age_seconds: Optional[int] = None,
    now: Optional[float] = None,
    strict_freshness: bool = False,
) -> dict[str, Any]:
    """Build both shared models and attach an explicit validation result."""
    market_data = build_market_data(
        candle,
        symbol=str(_read(analysis, "symbol", default="")),
        timeframe=_timeframe(
            _read(analysis, "timeframe"),
            minutes=_read(analysis, "timeframe_minutes"),
        ),
    )
    technical_analysis = build_technical_analysis(analysis)
    validation = validate_market_data(
        market_data,
        max_age_seconds=max_age_seconds,
        now=now,
        strict_freshness=strict_freshness,
    )

    # Cross-check the two inputs instead of silently combining unrelated data.
    consistency_errors: list[str] = []
    consistency_warnings: list[str] = []
    if technical_analysis.symbol != market_data.symbol:
        consistency_errors.append("MarketData and TechnicalAnalysis symbols differ")
    if technical_analysis.timeframe != market_data.timeframe:
        consistency_errors.append("MarketData and TechnicalAnalysis timeframes differ")
    if technical_analysis.timestamp < market_data.timestamp:
        consistency_errors.append("Technical analysis timestamp predates its source candle")
    report_price = _read(analysis, "price", "close")
    if report_price is not None:
        report_price_value = _finite_float(report_price, "analysis price")
        relative_difference = abs(report_price_value - market_data.close) / market_data.close
        if relative_difference > 0.001:
            consistency_warnings.append(
                "Analysis price differs from source candle close by more than 0.1%"
            )
    for message in consistency_errors:
        validation.add_error(message)
    for message in consistency_warnings:
        validation.add_warning(message)
    validation.finalize()

    return {
        "market_data": market_data,
        "technical_analysis": technical_analysis,
        "validation": validation,
        "consistency": {
            "valid": not consistency_errors,
            "errors": consistency_errors,
            "warnings": consistency_warnings,
        },
    }


def get_adapter_status() -> dict[str, Any]:
    """Return deterministic local capability/status information."""
    return {
        "name": "KRYPTONITE Adapter",
        "version": VERSION,
        "status": "ready",
        "models_available": all(callable(getattr(__import__(
            MarketData.__module__, fromlist=[name]), name, None
        )) for name in ("MarketData", "TechnicalAnalysis", "FibonacciLevels")),
        "data_validator_available": callable(getattr(_data_validator, "validate_market_data", None))
        and callable(getattr(_data_validator, "validate_candles", None)),
        "supported_timeframes": list(SUPPORTED_TIMEFRAMES),
        "network_access": False,
        "trade_execution": False,
        "llm_dependency": False,
    }


__all__ = [
    "VERSION", "SUPPORTED_TIMEFRAMES",
    "build_market_data", "build_technical_analysis",
    "normalize_candles", "validate_market_data", "validate_candles",
    "adapt_snapshot", "get_adapter_status",
]
