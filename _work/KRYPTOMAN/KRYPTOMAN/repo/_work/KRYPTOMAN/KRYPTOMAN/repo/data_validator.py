"""KRYPTONITE AI - Data Validator 8.1

Independent validation layer for Bybit USDT Perpetual market data.

Scope:
- OHLCV / Bybit REST and WebSocket klines
- order-book snapshots (secondary integrity check; ORDERBOOK remains authoritative)
- derivatives metrics (open interest, funding rate, long/short ratio)
- timestamp, freshness, timeframe, and combined-result integrity

No network access, exchange credentials, LLM, or trading functionality.
Version 8.1: fixes derivatives freshness when age limits are absent/invalid,\nand validates readiness_applicable before using it in finalize().\nRetains bounded order-book level processing, hostile candle/level safety,\nreadiness-aware freshness aggregation, hostile iterable-safe message
normalization, conservative UNKNOWN handling, and preserved independent reporting
for Main.py. Fixes combined reports being downgraded by non-applicable ORDERBOOK
structural freshness and prevents malformed errors/warnings iterables from crashing. ORDERBOOK remains authoritative
for book synchronization/readiness; this module reports only its own validation results.
Backward-compatible public entry points retained:
  ValidationResult, validate_market_data, validate_candles,
  validate_orderbook, validate_derivatives, combine_validation_results
"""
from __future__ import annotations

import math
import time
from decimal import Decimal, InvalidOperation
from datetime import datetime, timezone
from dataclasses import dataclass, field
from typing import Any, Optional
from collections.abc import Mapping


# Bybit linear/inverse kline intervals. Numeric intervals are minutes.
_BYBIT_INTERVAL_MINUTES = {"1", "3", "5", "15", "30", "60", "120", "240", "360", "720"}
_BYBIT_INTERVALS = _BYBIT_INTERVAL_MINUTES | {"D", "W", "M"}
# Small allowance for exchange/server clock skew; timestamps beyond this are rejected.
_MAX_FUTURE_SKEW_SECONDS = 5.0


def _finite_number(value: Any) -> Optional[float]:
    """Convert numeric input to a finite float; bool is deliberately rejected."""
    if value is None or isinstance(value, bool):
        return None
    try:
        number = float(value)
    except Exception:
        return None
    return number if math.isfinite(number) else None


def _get_value(obj: Any, *names: str) -> Any:
    """Return the first non-None alias; preserve False/0 as real values."""
    found_none = False
    for name in names:
        if isinstance(obj, Mapping):
            try:
                if name not in obj:
                    continue
                value = obj[name]
            except Exception:
                # A hostile/custom Mapping must not crash the validation pipeline.
                continue
        else:
            try:
                value = getattr(obj, name)
            except Exception:
                continue
        if value is not None:
            return value
        found_none = True
    return None


def _normalize_timestamp_decimal(value: Any) -> Optional[Decimal]:
    """Normalize Unix timestamps to exact Decimal seconds before float conversion."""
    if value is None or isinstance(value, bool):
        return None
    try:
        timestamp = value if isinstance(value, Decimal) else Decimal(str(value).strip())
    except Exception:
        return None
    if not timestamp.is_finite() or timestamp <= 0:
        return None
    if timestamp >= Decimal("100000000000000000"):
        timestamp /= Decimal("1000000000")
    elif timestamp >= Decimal("100000000000000"):
        timestamp /= Decimal("1000000")
    elif timestamp >= Decimal("100000000000"):
        timestamp /= Decimal("1000")
    if timestamp <= 0 or timestamp >= Decimal("100000000000"):
        return None
    return timestamp


def _normalize_timestamp(value: Any) -> Optional[float]:
    """Normalize Unix seconds/ms/us/ns; exact scaling occurs before float conversion."""
    exact = _normalize_timestamp_decimal(value)
    if exact is None:
        return None
    try:
        normalized = float(exact)
    except Exception:
        return None
    return normalized if math.isfinite(normalized) else None


def _safe_string_token(value: Any) -> Optional[str]:
    """Normalize a string token without trusting overridden str-subclass methods."""
    if not isinstance(value, str):
        return None
    try:
        # Calling the base descriptor bypasses hostile overrides of strip/upper/__str__.
        return str.__str__(value).strip().upper()
    except Exception:
        return None


def _bybit_interval_seconds(value: Any) -> Optional[float]:
    """Parse Bybit interval notation; numeric strings represent minutes."""
    if isinstance(value, bool) or value is None:
        return None
    if not isinstance(value, str):
        # Numeric inputs are explicitly interpreted as seconds. Bybit interval
        # tokens must be supplied as strings (e.g. "60" means 60 minutes).
        number = _finite_number(value)
        return number if number is not None and number > 0 else None
    text = _safe_string_token(value)
    if text is None:
        return None
    if text in _BYBIT_INTERVAL_MINUTES:
        return float(int(text) * 60)
    if text == "D":
        return 86_400.0
    if text == "W":
        return 604_800.0
    # Calendar month has no fixed duration. None prevents false fixed-second
    # gap calculations; candle freshness handles it with calendar arithmetic.
    if text == "M":
        return None
    return None


def _is_month_interval(value: Any) -> bool:
    return _safe_string_token(value) == "M"


def _add_calendar_month(timestamp: float) -> Optional[float]:
    try:
        dt = datetime.fromtimestamp(timestamp, tz=timezone.utc)
        year = dt.year + (dt.month // 12)
        month = (dt.month % 12) + 1
        return datetime(year, month, 1, tzinfo=timezone.utc).timestamp()
    except (OverflowError, OSError, ValueError):
        return None


def _candle_close_timestamp(open_timestamp: float, interval_seconds: Optional[float],
                            timeframe_value: Any = None) -> Optional[float]:
    if _is_month_interval(timeframe_value):
        try:
            dt = datetime.fromtimestamp(open_timestamp, tz=timezone.utc)
            year = dt.year + (dt.month // 12)
            month = (dt.month % 12) + 1
            return datetime(year, month, 1, tzinfo=timezone.utc).timestamp()
        except (OverflowError, OSError, ValueError):
            return None
    if interval_seconds is None:
        return None
    return open_timestamp + interval_seconds


def _is_month_aligned(timestamp: float, tolerance_seconds: float = 1.0) -> bool:
    """A Bybit monthly candle must open at 00:00:00 UTC on the first day."""
    try:
        dt = datetime.fromtimestamp(timestamp, tz=timezone.utc)
        boundary = datetime(dt.year, dt.month, 1, tzinfo=timezone.utc).timestamp()
        return abs(timestamp - boundary) <= tolerance_seconds
    except (OverflowError, OSError, ValueError):
        return False


def _safe_text(value: Any) -> str:
    """Convert arbitrary input to text without allowing hostile __str__ to crash."""
    try:
        return str(value)
    except Exception:
        try:
            type_name = type(value).__name__
        except Exception:
            type_name = "unknown"
        return f"<unprintable {type_name}>"


def _normalize_messages(value: Any, field_name: str) -> list[str]:
    """Normalize message input defensively, including hostile iterables."""
    if value is None:
        return []
    if isinstance(value, str):
        return [value] if value else []
    try:
        iterator = iter(value)
    except Exception:
        return [f"Invalid {field_name} container: {_safe_text(value)}"]
    messages: list[str] = []
    try:
        for item in iterator:
            messages.append(_safe_text(item))
    except Exception:
        messages.append(f"{field_name} iterable raised while being consumed.")
    return messages


def _strict_bool(value: Any, name: str, result: "ValidationResult") -> bool:
    """Validate a public boolean option without accepting truthy integers/strings."""
    if not isinstance(value, bool):
        result.add_error(f"{name} must be a bool.")
        return False
    return value


def _validate_clock(now: Optional[float], max_age_seconds: Optional[float]) -> tuple[float, Optional[float], list[str]]:
    errors: list[str] = []
    current = time.time() if now is None else _finite_number(now)
    if current is None or current <= 0:
        errors.append("Invalid reference time 'now'.")
        current = time.time()
    max_age = None if max_age_seconds is None else _finite_number(max_age_seconds)
    if max_age_seconds is not None and (max_age is None or max_age < 0):
        errors.append("max_age_seconds must be a finite non-negative number.")
        max_age = None
    return current, max_age, errors


def _timeframe_seconds(value: Any) -> Optional[float]:
    """Parse a positive duration in seconds; numeric strings equal numeric values."""
    if isinstance(value, bool) or value is None:
        return None
    number = _finite_number(value)
    return number if number is not None and number > 0 else None


@dataclass
class ValidationResult:
    """Validation outcome. Errors always make the result invalid.

    `fresh=None` and `ready_for_analysis=None` mean UNKNOWN, never implicitly
    TRUE. Main.py is responsible for combining this report with ORDERBOOK's
    authoritative analysis/readiness report.
    """
    valid: bool = True
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    checked_at: float = field(default_factory=time.time)
    fresh: Optional[bool] = field(default=None, init=False)
    ready_for_analysis: Optional[bool] = field(default=None, init=False)
    readiness_applicable: bool = field(default=True, init=False)

    def __post_init__(self) -> None:
        self.errors = _normalize_messages(self.errors, "errors")
        self.warnings = _normalize_messages(self.warnings, "warnings")
        checked = _finite_number(self.checked_at)
        self.checked_at = checked if checked is not None and checked > 0 else time.time()
        if not isinstance(self.valid, bool):
            self.errors.append("ValidationResult.valid must be a bool.")
            self.valid = False
        else:
            self.valid = self.valid and not self.errors

    def add_error(self, message: str) -> None:
        self.errors.append(_safe_text(message))
        self.valid = False

    def add_warning(self, message: str) -> None:
        self.warnings.append(_safe_text(message))

    def finalize(self) -> "ValidationResult":
        """Reconcile status in case callers appended directly to errors."""
        if not isinstance(self.valid, bool):
            self.errors.append("ValidationResult.valid must be a bool.")
            self.valid = False
        else:
            self.valid = self.valid and not self.errors

        # Validate this flag before any truth-value test. A hostile object may
        # implement __bool__ and raise, so isinstance must precede all use.
        if not isinstance(self.readiness_applicable, bool):
            self.errors.append("ValidationResult.readiness_applicable must be a bool.")
            self.readiness_applicable = False
            self.valid = False

        if self.fresh is not None and not isinstance(self.fresh, bool):
            self.errors.append("ValidationResult.fresh must be bool or None.")
            self.fresh = False
            self.valid = False
        if self.ready_for_analysis is not None and not isinstance(self.ready_for_analysis, bool):
            self.errors.append("ValidationResult.ready_for_analysis must be bool or None.")
            self.ready_for_analysis = False
            self.valid = False
        if self.ready_for_analysis is None:
            # Unknown freshness is not positive evidence. A result created by a
            # caller without an explicit readiness decision remains UNKNOWN.
            if not self.readiness_applicable or self.fresh is None:
                self.ready_for_analysis = None
            else:
                self.ready_for_analysis = bool(self.valid and self.fresh is True)
        if not self.readiness_applicable:
            self.ready_for_analysis = None
        elif self.ready_for_analysis is True and self.fresh is not True:
            # Explicit readiness cannot override unknown or unverified freshness.
            self.ready_for_analysis = None if self.fresh is None else False
            self.warnings.append(
                "Readiness downgraded: fresh data was not positively verified."
            )
        if not self.valid:
            self.ready_for_analysis = False if self.readiness_applicable else None
        return self


def validate_market_data(
    market_data: Any,
    max_age_seconds: int = 180,
    now: Optional[float] = None,
    *,
    strict_freshness: bool = True,
) -> ValidationResult:
    """Validate a single OHLCV record; stale data is rejected by default."""
    result = ValidationResult(valid=True)
    strict_freshness = _strict_bool(strict_freshness, "strict_freshness", result)
    current, max_age, clock_errors = _validate_clock(now, max_age_seconds)
    result.checked_at = current
    for error in clock_errors:
        result.add_error(error)
    if strict_freshness and max_age_seconds is None:
        result.add_error("strict_freshness=True requires an explicit max_age_seconds.")

    symbol = _get_value(market_data, "symbol")
    symbol_token = _safe_string_token(symbol)
    if symbol_token is None or not symbol_token:
        result.add_error("Missing or invalid symbol.")

    timeframe_value = _get_value(market_data, "timeframe", "interval")
    explicit_tf_raw = _get_value(market_data, "timeframe_seconds")
    explicit_tf_present = explicit_tf_raw is not None
    explicit_tf_seconds = _timeframe_seconds(explicit_tf_raw)
    token_tf_seconds = _bybit_interval_seconds(timeframe_value) if timeframe_value is not None else None
    month_interval = _is_month_interval(timeframe_value)
    timeframe_seconds = explicit_tf_seconds
    if explicit_tf_present and explicit_tf_seconds is None:
        result.add_error("timeframe_seconds is present but must be a finite positive number of seconds.")
    if month_interval and explicit_tf_present:
        result.add_error("Monthly timeframe 'M' cannot be combined with fixed timeframe_seconds.")
    elif timeframe_value is not None and not month_interval:
        if token_tf_seconds is None:
            result.add_error("Unsupported timeframe/interval.")
        elif explicit_tf_present and explicit_tf_seconds is not None:
            if not math.isclose(explicit_tf_seconds, token_tf_seconds, rel_tol=0.0, abs_tol=1e-9):
                result.add_error(
                    f"Conflicting timeframe values: {timeframe_value!r} implies "
                    f"{token_tf_seconds:g} seconds, but timeframe_seconds is {explicit_tf_seconds:g}."
                )
        else:
            timeframe_seconds = token_tf_seconds
    if timeframe_seconds is None and not month_interval:
        result.add_error("Missing or unsupported timeframe/interval.")
    if strict_freshness and timeframe_seconds is None and not month_interval:
        result.add_error("Strict candle freshness requires a valid timeframe.")

    timestamp = _normalize_timestamp(_get_value(market_data, "timestamp", "time", "ts", "start_time", "start"))
    if timestamp is None:
        result.add_error("Missing or invalid market-data timestamp.")
    else:
        if month_interval and not _is_month_aligned(timestamp):
            result.add_error("Monthly candle timestamp must be aligned to 00:00:00 UTC on the first day of its month.")
        if timestamp > current + _MAX_FUTURE_SKEW_SECONDS:
            result.add_error(f"Market-data timestamp is in the future by {timestamp-current:.1f} seconds.")
            result.fresh = False
        else:
            interval_value = _get_value(market_data, "timeframe", "interval")
            close_timestamp = _candle_close_timestamp(timestamp, timeframe_seconds, interval_value)
            freshness_timestamp = close_timestamp if close_timestamp is not None else timestamp
            age = current - freshness_timestamp
            # A not-yet-closed candle is current, not stale; its OPEN timestamp
            # itself must still not be materially in the future.
            if age < 0:
                age = 0.0
            if max_age is None:
                # Without an age threshold, the validator cannot prove that an
                # otherwise well-formed candle is fresh. Do not turn absence of
                # a limit into positive freshness evidence.
                result.fresh = None
                result.add_warning(
                    "Freshness is UNKNOWN: max_age_seconds was not configured."
                )
            elif age > max_age:
                message = f"Market data is stale: {age:.1f} seconds since expected close."
                result.add_error(message) if strict_freshness else result.add_warning(message)
                result.fresh = False
            else:
                result.fresh = True

    values = {
        "open": _finite_number(_get_value(market_data, "open", "open_price")),
        "high": _finite_number(_get_value(market_data, "high", "high_price")),
        "low": _finite_number(_get_value(market_data, "low", "low_price")),
        "close": _finite_number(_get_value(market_data, "close", "close_price", "price")),
    }
    for name, value in values.items():
        if value is None or value <= 0:
            result.add_error(f"Invalid or missing {name} price.")
    if all(value is not None for value in values.values()):
        if values["high"] < values["low"]:
            result.add_error("High price is below low price.")
        if values["high"] < max(values["open"], values["close"]):
            result.add_error("High price is below open or close price.")
        if values["low"] > min(values["open"], values["close"]):
            result.add_error("Low price is above open or close price.")

    volume_raw = _get_value(market_data, "volume", "base_volume")
    volume = _finite_number(volume_raw)
    if volume is None or volume < 0:
        result.add_error("Invalid or missing volume (must be finite and non-negative).")

    turnover_raw = _get_value(market_data, "turnover", "quote_volume")
    if turnover_raw is not None:
        turnover = _finite_number(turnover_raw)
        if turnover is None or turnover < 0:
            result.add_error("Turnover is present but invalid (must be finite and non-negative).")
    else:
        result.add_warning("Turnover is unavailable; quote-volume checks were skipped.")

    # Validity describes structural correctness; readiness additionally requires
    # a closed candle. ORDERBOOK's own synchronized/readiness flags remain authoritative for L2.
    confirm = _get_value(market_data, "confirm", "closed", "is_closed")
    if confirm is not None and not isinstance(confirm, bool):
        result.add_error("confirm/closed/is_closed must be a boolean when supplied.")
        result.ready_for_analysis = False
    elif isinstance(confirm, bool):
        close_at = _candle_close_timestamp(timestamp, timeframe_seconds, timeframe_value) if timestamp is not None else None
        if confirm and close_at is not None and current < close_at - _MAX_FUTURE_SKEW_SECONDS:
            result.add_error("Candle is marked confirmed/closed before its expected close time.")
            result.ready_for_analysis = False
        else:
            result.ready_for_analysis = bool(result.valid and result.fresh is not False and confirm)
    elif timestamp is not None:
        close_at = _candle_close_timestamp(timestamp, timeframe_seconds, timeframe_value)
        result.ready_for_analysis = bool(
            result.valid and result.fresh is not False and close_at is not None and current >= close_at
        )
    else:
        result.ready_for_analysis = False
    return result.finalize()


def _extract_candle(row: Any) -> Optional[dict[str, Any]]:
    """Normalize a candle row without allowing hostile containers to escape."""
    try:
        if isinstance(row, (list, tuple)):
            if len(row) < 6:
                return None
            raw_timestamp, raw_open, raw_high, raw_low, raw_close, raw_volume = (
                row[0], row[1], row[2], row[3], row[4], row[5]
            )
            raw_turnover = row[6] if len(row) >= 7 else None
            raw_confirm = None
        elif isinstance(row, Mapping) or row is not None:
            raw_timestamp = _get_value(row, "timestamp", "time", "ts", "start", "start_time")
            raw_open = _get_value(row, "open", "open_price")
            raw_high = _get_value(row, "high", "high_price")
            raw_low = _get_value(row, "low", "low_price")
            raw_close = _get_value(row, "close", "close_price")
            raw_volume = _get_value(row, "volume", "base_volume")
            raw_turnover = _get_value(row, "turnover", "quote_volume")
            raw_confirm = _get_value(row, "confirm", "closed", "is_closed")
        else:
            return None
    except Exception:
        return None

    try:
        return {
            "timestamp": _normalize_timestamp(raw_timestamp),
            "timestamp_exact": _normalize_timestamp_decimal(raw_timestamp),
            "open": _finite_number(raw_open),
            "high": _finite_number(raw_high),
            "low": _finite_number(raw_low),
            "close": _finite_number(raw_close),
            "volume": _finite_number(raw_volume),
            "turnover": None if raw_turnover is None else _finite_number(raw_turnover),
            "turnover_present": raw_turnover is not None,
            "confirm": raw_confirm,
        }
    except Exception:
        return None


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
) -> ValidationResult:
    """Validate candles from Bybit REST/WS or normalized dictionaries.

    Bybit REST commonly returns newest-first. A consistently descending input
    is accepted, normalized chronologically, and reported as a warning. Mixed
    ordering and duplicate timestamps remain errors. `require_closed=True`
    rejects explicitly unconfirmed WebSocket candles; unknown close state warns.
    """
    result = ValidationResult(valid=True)
    require_closed = _strict_bool(require_closed, "require_closed", result)
    sort_descending = _strict_bool(sort_descending, "sort_descending", result)
    strict_freshness = _strict_bool(strict_freshness, "strict_freshness", result)
    current, max_age, clock_errors = _validate_clock(now, max_age_seconds)
    result.checked_at = current
    for error in clock_errors:
        result.add_error(error)
    if strict_freshness and max_age_seconds is None:
        result.add_error("strict_freshness=True requires an explicit max_age_seconds.")
    if strict_freshness and timeframe_seconds is None:
        result.add_error("strict_freshness=True requires timeframe_seconds (seconds or 'M').")

    if not isinstance(candles, (list, tuple)):
        result.add_error("Candle collection is empty or invalid.")
        return result.finalize()
    try:
        candle_rows = list(candles)
    except Exception as exc:
        result.add_error(
            f"Candle collection could not be read ({type(exc).__name__})."
        )
        return result.finalize()
    if not candle_rows:
        result.add_error("Candle collection is empty or invalid.")
        return result.finalize()

    interval = None
    if timeframe_seconds is not None:
        interval = None if (_safe_string_token(timeframe_seconds) == "M") else _timeframe_seconds(timeframe_seconds)
        if interval is None and not (_safe_string_token(timeframe_seconds) == "M"):
            result.add_error("timeframe_seconds must be a finite positive interval in seconds; use 'M' for calendar months.")
    tolerance = _finite_number(gap_tolerance)
    if tolerance is None or tolerance < 1.0:
        result.add_error("gap_tolerance must be a finite number >= 1.0.")
        tolerance = 1.5

    normalized: list[dict[str, Any]] = []
    observed_symbols: set[str] = set()
    for index, row in enumerate(candle_rows):
        try:
            row_symbol = _get_value(row, "symbol", "s") if not isinstance(row, (list, tuple)) else None
        except Exception:
            row_symbol = None
        if row_symbol is not None:
            row_symbol_token = _safe_string_token(row_symbol)
            if row_symbol_token is None or not row_symbol_token:
                result.add_error(f"Candle {index}: symbol must be a non-empty string when supplied.")
            else:
                observed_symbols.add(row_symbol_token)
        candle = _extract_candle(row)
        if candle is None:
            result.add_error(f"Candle {index}: unsupported candle structure.")
            continue
        required = ("timestamp", "open", "high", "low", "close", "volume")
        missing = [name for name in required if candle[name] is None]
        if missing:
            result.add_error(f"Candle {index}: invalid fields: {', '.join(missing)}")
            continue
        if _safe_string_token(timeframe_seconds) == "M":
            if not _is_month_aligned(candle["timestamp"]):
                result.add_error(
                    f"Candle {index}: monthly timestamp must be aligned to 00:00:00 UTC on the first day of its month."
                )
                continue
        if any(candle[name] <= 0 for name in ("open", "high", "low", "close")):
            result.add_error(f"Candle {index}: OHLC prices must be positive.")
            continue
        if candle["volume"] < 0:
            result.add_error(f"Candle {index}: volume cannot be negative.")
            continue
        if candle.get("turnover_present") and (
            candle["turnover"] is None or not math.isfinite(candle["turnover"]) or candle["turnover"] < 0
        ):
            result.add_error(f"Candle {index}: turnover is present but must be finite and non-negative.")
            continue
        if candle["high"] < candle["low"]:
            result.add_error(f"Candle {index}: high is below low.")
            continue
        if candle["high"] < max(candle["open"], candle["close"]):
            result.add_error(f"Candle {index}: high is below open or close.")
            continue
        if candle["low"] > min(candle["open"], candle["close"]):
            result.add_error(f"Candle {index}: low is above open or close.")
            continue
        confirm = candle["confirm"]
        if confirm is not None and not isinstance(confirm, bool):
            # Bybit WS sends a JSON boolean; strings/numbers are ambiguous.
            result.add_error(f"Candle {index}: confirm/closed must be a boolean.")
            continue
        if require_closed and confirm is False:
            result.add_error(f"Candle {index}: candle is not confirmed/closed.")
            continue
        if confirm is None and require_closed:
            result.add_error(f"Candle {index}: confirm/closed state is missing; closure cannot be guaranteed.")
        if candle["timestamp"] > current + _MAX_FUTURE_SKEW_SECONDS:
            result.add_error(f"Candle {index}: timestamp is in the future by {candle['timestamp']-current:.1f} seconds.")
        normalized.append(candle)

    if not normalized:
        result.add_error("No valid candles remain.")
        return result.finalize()
    if len(observed_symbols) > 1:
        result.add_error("Candle collection contains multiple symbols; validate each symbol separately.")

    timestamps = [c["timestamp"] for c in normalized]
    exact_timestamps = [
        c.get("timestamp_exact") or Decimal(str(c["timestamp"]))
        for c in normalized
    ]
    if len(set(exact_timestamps)) != len(exact_timestamps):
        result.add_error("Duplicate candle timestamps detected.")

    if len(exact_timestamps) > 1:
        deltas = [exact_timestamps[i] - exact_timestamps[i - 1] for i in range(1, len(exact_timestamps))]
        positive = all(delta > 0 for delta in deltas)
        negative = all(delta < 0 for delta in deltas)
        if negative and sort_descending:
            normalized.reverse()
            timestamps.reverse()
            result.add_warning("Descending candle order detected (Bybit REST format); normalized to oldest-first.")
        elif not positive and not negative:
            result.add_error("Candles have mixed or unordered timestamps.")
        elif negative:
            result.add_error("Candles are newest-first; chronological order is required by configuration.")

        # Gap checks are performed after normalization, only for monotonic series.
        ordered_ts = [c["timestamp"] for c in normalized]
        if all(ordered_ts[i] > ordered_ts[i - 1] for i in range(1, len(ordered_ts))):
            if _safe_string_token(timeframe_seconds) == "M":
                for index in range(1, len(ordered_ts)):
                    expected = _add_calendar_month(ordered_ts[index - 1])
                    if expected is not None and ordered_ts[index] > expected + 86400:
                        result.add_warning(f"Possible missing monthly candle(s) before chronological index {index}.")
                    elif expected is not None and ordered_ts[index] < expected - 86400:
                        result.add_warning(f"Unexpected monthly candle spacing before chronological index {index}.")
            elif interval is not None:
                for index in range(1, len(ordered_ts)):
                    difference = ordered_ts[index] - ordered_ts[index - 1]
                    if difference > interval * tolerance:
                        missing_count = max(1, int(round(difference / interval)) - 1)
                        result.add_warning(f"Possible missing candle interval(s) before chronological index {index} (about {missing_count}).")
                    elif difference < interval * 0.5:
                        result.add_warning(f"Unexpectedly short candle interval before chronological index {index}.")

    latest_candle = max(
        normalized,
        key=lambda c: c.get("timestamp_exact") or Decimal(str(c["timestamp"]))
    )
    latest_timestamp = latest_candle["timestamp"]
    if interval is None and not (_safe_string_token(timeframe_seconds) == "M") and max_age is not None and not strict_freshness:
        result.add_warning("No timeframe supplied; freshness age is estimated from candle open timestamp.")
    # Resolve interval from explicit seconds first, otherwise Bybit notation.
    timeframe_value = None
    # The function's explicit timeframe_seconds argument is always seconds.
    # For calendar-month validation, callers may pass timeframe_seconds="M"
    # despite the historical annotation; otherwise use a candle-level interval.
    if _safe_string_token(timeframe_seconds) == "M":
        timeframe_value = "M"
    close_timestamp = _candle_close_timestamp(latest_timestamp, interval, timeframe_value)
    freshness_reference = close_timestamp if close_timestamp is not None else latest_timestamp
    age = current - freshness_reference
    if latest_timestamp > current + _MAX_FUTURE_SKEW_SECONDS:
        if not any("timestamp is in the future" in error for error in result.errors):
            result.add_error(f"Latest candle timestamp is in the future by {latest_timestamp-current:.1f} seconds.")
        result.fresh = False
    elif age < 0:
        # A forming candle may be current, but without an explicit age limit
        # freshness is still UNKNOWN; do not treat its open timestamp as proof.
        if latest_candle.get("confirm") is True:
            result.add_error("Latest candle is confirmed closed before its expected close time.")
            result.fresh = False
        elif max_age is None:
            result.fresh = None
            result.add_warning(
                "Freshness is UNKNOWN: max_age_seconds was not configured."
            )
        else:
            result.fresh = True
    elif max_age is None:
        # A timeframe alone identifies the expected close, but without an
        # explicit maximum age it cannot establish that old data is fresh.
        result.fresh = None
        result.add_warning(
            "Freshness is UNKNOWN: max_age_seconds was not configured."
        )
    elif age > max_age:
        message = f"Latest candle is stale: {age:.1f} seconds since expected close."
        result.add_error(message) if strict_freshness else result.add_warning(message)
        result.fresh = False
    else:
        result.fresh = True
    latest_confirm = latest_candle.get("confirm")
    if isinstance(latest_confirm, bool):
        result.ready_for_analysis = bool(result.valid and result.fresh is not False and latest_confirm)
    elif close_timestamp is not None:
        result.ready_for_analysis = bool(
            result.valid and result.fresh is not False and current >= close_timestamp
        )
    else:
        result.ready_for_analysis = False
    return result.finalize()


def _decimal_number(value: Any) -> Optional[Decimal]:
    """Parse finite decimal values without binary-float precision loss."""
    if value is None or isinstance(value, bool):
        return None
    try:
        number = value if isinstance(value, Decimal) else Decimal(str(value).strip())
    except Exception:
        return None
    return number if number.is_finite() else None


def validate_orderbook(
    orderbook: Any,
    *,
    require_sorted: bool = True,
    max_levels: Optional[int] = None,
    allow_zero_size: bool = False,
) -> ValidationResult:
    """Validate visible bid/ask levels with bounded, defensive iteration.

    Structural validation is secondary: ORDERBOOK remains authoritative for
    synchronization, sequence continuity, recovery, freshness, and readiness.
    When max_levels is set, no more than max_levels + 1 entries per side are
    consumed; the extra entry is used only to prove that the limit was exceeded.
    """
    result = ValidationResult(valid=True)
    require_sorted = _strict_bool(require_sorted, "require_sorted", result)
    allow_zero_size = _strict_bool(allow_zero_size, "allow_zero_size", result)
    result.ready_for_analysis = None
    result.readiness_applicable = False
    result.add_warning(
        "Order-book structural validation does not certify synchronization or freshness; "
        "use ORDERBOOK readiness."
    )

    if max_levels is not None and (
        isinstance(max_levels, bool) or not isinstance(max_levels, int) or max_levels <= 0
    ):
        result.add_error("max_levels must be a positive integer when supplied.")
        return result.finalize()

    from itertools import islice

    def snapshot_side(levels: Any, side: str) -> Optional[list[Any]]:
        if not isinstance(levels, (Mapping, list, tuple)):
            result.add_error(f"Order book {side} must be a Mapping, list, or tuple.")
            return None
        try:
            source = levels.items() if isinstance(levels, Mapping) else iter(levels)
            iterator = iter(source)
            # Bounded consumption: one sentinel item establishes overflow.
            snapshot = list(islice(iterator, max_levels + 1)) if max_levels is not None else list(iterator)
            if max_levels is not None and len(snapshot) > max_levels:
                result.add_error(f"{side}: level count exceeds max_levels={max_levels}.")
                snapshot = snapshot[:max_levels]
            if not snapshot:
                result.add_error(f"Order book has no valid {side}.")
                return None
            return snapshot
        except Exception as exc:
            result.add_error(f"{side}: unable to read order-book levels ({type(exc).__name__}).")
            return None

    bids_raw = _get_value(orderbook, "bids")
    asks_raw = _get_value(orderbook, "asks")
    bids = snapshot_side(bids_raw, "bids")
    asks = snapshot_side(asks_raw, "asks")
    if bids is None or asks is None:
        return result.finalize()

    def parse_side(levels: list[Any], side: str) -> list[tuple[Decimal, Decimal]]:
        parsed: list[tuple[Decimal, Decimal]] = []
        for index, level in enumerate(levels):
            try:
                if isinstance(level, (list, tuple)):
                    if len(level) < 2:
                        result.add_error(f"{side} level {index}: level must contain price and size.")
                        continue
                    raw_price, raw_size = level[0], level[1]
                elif isinstance(level, Mapping):
                    raw_price = _get_value(level, "price", "p")
                    raw_size = _get_value(level, "size", "qty", "quantity", "q")
                else:
                    result.add_error(f"{side} level {index}: unsupported level structure.")
                    continue
            except Exception as exc:
                result.add_error(
                    f"{side} level {index}: unable to read level ({type(exc).__name__})."
                )
                continue

            price, size = _decimal_number(raw_price), _decimal_number(raw_size)
            if price is None or price <= 0:
                result.add_error(f"{side} level {index}: price must be finite and positive.")
                continue
            if size is None or size < 0 or (size == 0 and not allow_zero_size):
                result.add_error(
                    f"{side} level {index}: size must be finite and "
                    f"{'non-negative' if allow_zero_size else 'positive'}."
                )
                continue
            parsed.append((price, size))

        prices = [price for price, _ in parsed]
        if len(prices) != len(set(prices)):
            result.add_error(f"{side}: duplicate price levels detected.")
        if require_sorted and len(prices) > 1:
            expected = sorted(prices, reverse=(side == "bids"))
            if prices != expected:
                result.add_error(
                    f"{side}: levels are not sorted "
                    f"{'descending' if side == 'bids' else 'ascending'} by price."
                )
        return parsed

    bid_levels = parse_side(bids, "bids")
    ask_levels = parse_side(asks, "asks")
    if not bid_levels or not ask_levels:
        result.add_error("Order book has no valid levels on one or both sides.")
        return result.finalize()

    best_bid = max(price for price, _ in bid_levels)
    best_ask = min(price for price, _ in ask_levels)
    if best_ask < best_bid:
        result.add_error("Invalid order book: ask is below bid (crossed book).")
    elif best_ask == best_bid:
        result.add_error("Invalid order book: best bid equals best ask (locked book).")
    return result.finalize()


def validate_derivatives(
    derivatives: Any,
    *,
    now: Optional[float] = None,
    max_age_seconds: Optional[float] = None,
    strict_freshness: bool = False,
) -> ValidationResult:
    """Validate derivatives metrics; strict_freshness rejects stale/missing timestamps.

    Missing optional metrics are warnings. Present-but-malformed values are
    errors. Optional timestamp freshness is checked when requested.
    """
    result = ValidationResult(valid=True)
    strict_freshness = _strict_bool(strict_freshness, "strict_freshness", result)
    open_interest_raw = _get_value(derivatives, "open_interest", "open_interest_value", "openInterest")
    funding_raw = _get_value(derivatives, "funding_rate", "fundingRate")
    ratio_raw = _get_value(derivatives, "long_short_ratio", "long_short_account_ratio", "buy_ratio")

    missing_metrics = []
    if open_interest_raw is None:
        missing_metrics.append("open_interest")
        result.add_warning("Open interest is unavailable.")
    else:
        open_interest = _finite_number(open_interest_raw)
        if open_interest is None or open_interest < 0:
            result.add_error("Open interest must be finite and non-negative.")

    if funding_raw is None:
        missing_metrics.append("funding_rate")
        result.add_warning("Funding rate is unavailable.")
    else:
        funding = _finite_number(funding_raw)
        if funding is None:
            result.add_error("Funding rate must be a finite number.")
        elif abs(funding) > 1.0:
            result.add_warning("Funding rate magnitude exceeds 1.0; verify source units and scaling.")

    if ratio_raw is None:
        missing_metrics.append("long_short_ratio")
        result.add_warning("Long/short ratio is unavailable.")
    else:
        ratio = _finite_number(ratio_raw)
        if ratio is None or ratio <= 0:
            result.add_error("Long/short ratio must be finite and positive.")

    if strict_freshness and max_age_seconds is None:
        result.add_error("strict_freshness=True requires an explicit max_age_seconds.")
    if max_age_seconds is not None or strict_freshness:
        current, max_age, clock_errors = _validate_clock(now, max_age_seconds)
        result.checked_at = current
        for error in clock_errors:
            result.add_error(error)

        # A timestamp alone cannot prove freshness: a valid, finite age limit
        # is required before age can be classified as fresh or stale.
        if max_age is None:
            result.fresh = None
        else:
            timestamp_raw = _get_value(derivatives, "timestamp", "time", "ts", "updated_at")
            timestamp = _normalize_timestamp(timestamp_raw)
            if timestamp is None:
                message = "Derivatives timestamp is unavailable; freshness could not be verified."
                result.add_error(message) if strict_freshness else result.add_warning(message)
                result.fresh = False
            else:
                age = current - timestamp
                if age < -_MAX_FUTURE_SKEW_SECONDS:
                    result.add_error("Derivatives timestamp is in the future.")
                    result.fresh = False
                elif age > max_age:
                    message = f"Derivatives data is stale: {age:.1f} seconds old."
                    result.add_error(message) if strict_freshness else result.add_warning(message)
                    result.fresh = False
                else:
                    result.fresh = True
    else:
        result.fresh = None
    # Derivatives are analysis-ready only when all required metrics are present,
    # valid, and their freshness has been positively verified.
    result.ready_for_analysis = bool(
        not missing_metrics and result.valid and result.fresh is True
    )
    return result.finalize()


def combine_validation_results(
    *results: ValidationResult,
    orderbook_ready: Optional[bool] = None,
) -> ValidationResult:
    """Combine independent validation reports for consumption by Main.py.

    This helper merges validation reports. It does not call or control ORDERBOOK.
    In the intended architecture, Main.py independently receives this module's
    report and ORDERBOOK's report, then makes the system-level decision. The
    optional orderbook_ready argument is retained only for backward compatibility;
    new Main.py integrations should not route ORDERBOOK state through this helper.
    """
    combined = ValidationResult(valid=True)
    if orderbook_ready is not None and not isinstance(orderbook_ready, bool):
        combined.add_error("orderbook_ready must be bool or None.")
        # Invalid authoritative readiness input must fail closed, not become UNKNOWN.
        orderbook_ready = False

    # Freshness is aggregated only from reports for which freshness is part of
    # that component's contract. ORDERBOOK structural validation deliberately
    # sets readiness_applicable=False: its fresh=None must not erase verified
    # market-data freshness. ORDERBOOK's authoritative readiness is supplied
    # separately through Main.py / the backward-compatible argument below.
    child_freshness: list[Optional[bool]] = []
    applicable_readiness: list[Optional[bool]] = []
    has_non_applicable = False
    for index, result in enumerate(results):
        if not isinstance(result, ValidationResult):
            combined.add_error(f"Invalid validation result at position {index}.")
            continue
        result.finalize()
        combined.checked_at = max(combined.checked_at, result.checked_at)
        combined.errors.extend(result.errors)
        combined.warnings.extend(result.warnings)
        if result.readiness_applicable:
            child_freshness.append(result.fresh)
            applicable_readiness.append(result.ready_for_analysis)
        else:
            has_non_applicable = True
        if not result.valid or result.errors:
            combined.valid = False

    # Three-state freshness: False dominates; True only if every child explicitly
    # verified freshness; otherwise UNKNOWN (None).
    if any(value is False for value in child_freshness):
        combined.fresh = False
    elif child_freshness and all(value is True for value in child_freshness):
        combined.fresh = True
    else:
        combined.fresh = None

    # A negative ORDERBOOK report is always authoritative. It must not depend on
    # the presence of validate_orderbook()'s optional structural report.
    if orderbook_ready is False:
        combined.ready_for_analysis = False
        combined.add_warning("Overall readiness is FALSE: ORDERBOOK reported not ready.")
    elif has_non_applicable and orderbook_ready is None:
        if not combined.valid or combined.errors:
            # A known validation failure is sufficient to reject analysis even
            # while ORDERBOOK's independent authoritative readiness is unknown.
            combined.readiness_applicable = True
            combined.ready_for_analysis = False
            combined.add_warning(
                "Overall readiness is FALSE: a validation report contains errors; "
                "ORDERBOOK readiness remains independently UNKNOWN."
            )
        else:
            combined.readiness_applicable = False
            combined.ready_for_analysis = None
            combined.add_warning(
                "Overall readiness is UNKNOWN: authoritative ORDERBOOK readiness was not supplied."
            )
    else:
        readiness_checks = list(applicable_readiness)
        if has_non_applicable:
            readiness_checks.append(orderbook_ready)
        # None is unknown, not truthy and not a positive readiness signal.
        if not combined.valid or any(value is False for value in readiness_checks):
            combined.ready_for_analysis = False
        elif not readiness_checks or any(value is None for value in readiness_checks):
            combined.ready_for_analysis = None
        else:
            combined.ready_for_analysis = True
    return combined.finalize()

# Explicit alias for integrations that use the Bybit terminology.
validate_klines = validate_candles


__all__ = [
    "ValidationResult",
    "validate_market_data",
    "validate_candles",
    "validate_klines",
    "validate_orderbook",
    "validate_derivatives",
    "combine_validation_results",
]