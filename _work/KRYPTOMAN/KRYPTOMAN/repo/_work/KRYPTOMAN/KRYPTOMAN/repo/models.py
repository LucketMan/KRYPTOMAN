"""Validated shared data models for KRYPTONITE AI (v2.1).

Corrected implementation retaining the v2.1 module/version name for
compatibility with Fibonacci 4.4.0.

Compatibility policy:
- Public class names, field names, field order, and defaults from v2.0 are kept.
- No network, filesystem, exchange, or background side effects occur on import.
- Call ``validate()`` after mutating a model instance. Dataclasses remain mutable
  to avoid breaking existing project code that updates analysis/position state.
"""

from dataclasses import dataclass, field
from math import isfinite
from typing import Any, Dict, List, Literal, Optional

Direction = Literal["LONG", "SHORT", "NEUTRAL"]


def _non_empty_string(name: str, value: Any) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("{} must be a non-empty string".format(name))


def _timestamp(name: str, value: Any) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError("{} must be a non-negative integer Unix timestamp".format(name))


def _number(name: str, value: Any, *, optional: bool = False,
            minimum: Optional[float] = None,
            maximum: Optional[float] = None) -> None:
    if value is None and optional:
        return
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError("{} must be a real number{}".format(name, " or None" if optional else ""))
    try:
        finite = isfinite(value)
    except (OverflowError, TypeError, ValueError):
        finite = False
    if not finite:
        raise ValueError("{} must be finite (NaN/Infinity are not allowed)".format(name))
    if minimum is not None and value < minimum:
        raise ValueError("{} must be >= {}".format(name, minimum))
    if maximum is not None and value > maximum:
        raise ValueError("{} must be <= {}".format(name, maximum))


def _positive(name: str, value: Any, *, optional: bool = False) -> None:
    _number(name, value, optional=optional, minimum=0.0)
    if value is not None and value <= 0:
        raise ValueError("{} must be greater than zero".format(name))


def _direction(value: Any) -> None:
    if value not in ("LONG", "SHORT", "NEUTRAL"):
        raise ValueError("direction must be LONG, SHORT, or NEUTRAL")


def _number_list(name: str, values: Any, *, minimum: Optional[float] = None,
                 strictly_positive: bool = False) -> None:
    if not isinstance(values, list):
        raise TypeError("{} must be a list".format(name))
    for index, value in enumerate(values):
        item_name = "{}[{}]".format(name, index)
        _number(item_name, value, minimum=minimum)
        if strictly_positive and value <= 0:
            raise ValueError("{} must be greater than zero".format(item_name))


def _string_list(name: str, values: Any) -> None:
    if not isinstance(values, list):
        raise TypeError("{} must be a list of strings".format(name))
    for index, item in enumerate(values):
        if not isinstance(item, str):
            raise TypeError("{}[{}] must be a string".format(name, index))
        if not item.strip():
            raise ValueError("{}[{}] must not be empty".format(name, index))


def _dict_list(name: str, values: Any) -> None:
    if not isinstance(values, list) or any(not isinstance(x, dict) for x in values):
        raise TypeError("{} must be a list of dictionaries".format(name))


def _ratio_price_map(name: str, values: Any) -> None:
    if not isinstance(values, dict):
        raise TypeError("{} must be a dict".format(name))
    for ratio, price in values.items():
        _number("{} ratio".format(name), ratio, minimum=0.0)
        _positive("{} price".format(name), price)


def _optional_numeric_fields(instance: Any, names: tuple) -> None:
    for name in names:
        _number(name, getattr(instance, name), optional=True)


def _validate_time_order(start_name: str, start: int, end_name: str,
                         end: Optional[int]) -> None:
    if end is not None and end < start:
        raise ValueError("{} must be >= {}".format(end_name, start_name))


@dataclass
class MarketData:
    symbol: str
    timeframe: str
    timestamp: int
    open: float
    high: float
    low: float
    close: float
    volume: float
    turnover: float = 0.0

    def __post_init__(self) -> None:
        self.validate()

    def validate(self) -> None:
        _non_empty_string("symbol", self.symbol)
        _non_empty_string("timeframe", self.timeframe)
        _timestamp("timestamp", self.timestamp)
        for name in ("open", "high", "low", "close"):
            _positive(name, getattr(self, name))
        _number("volume", self.volume, minimum=0.0)
        _number("turnover", self.turnover, minimum=0.0)
        if self.high < max(self.open, self.close, self.low):
            raise ValueError("high must be >= open, close, and low")
        if self.low > min(self.open, self.close, self.high):
            raise ValueError("low must be <= open, close, and high")


@dataclass
class FibonacciLevels:
    swing_high: float
    swing_low: float
    direction: Direction
    retracement: Dict[float, float] = field(default_factory=dict)
    extension: Dict[float, float] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.validate()

    def validate(self) -> None:
        _positive("swing_high", self.swing_high)
        _positive("swing_low", self.swing_low)
        if self.swing_high <= self.swing_low:
            raise ValueError("swing_high must be greater than swing_low")
        _direction(self.direction)
        _ratio_price_map("retracement", self.retracement)
        _ratio_price_map("extension", self.extension)


def _normalize_market_structure(value: Any) -> str:
    """Normalize native structure mappings and legacy labels safely."""
    if value is None:
        return "UNKNOWN"
    if isinstance(value, str):
        return value.strip().upper() if value.strip() else "UNKNOWN"
    if isinstance(value, dict):
        for key in ("event", "trend", "direction", "status"):
            candidate = value.get(key)
            if isinstance(candidate, str) and candidate.strip():
                return candidate.strip().upper()
        labels = value.get("labels")
        if isinstance(labels, (list, tuple)):
            normalized = [item.strip().upper() for item in labels
                          if isinstance(item, str) and item.strip()]
            if normalized:
                return "+".join(normalized)
        return "UNKNOWN"
    raise TypeError("market_structure must be a string, mapping, or None")


@dataclass
class TechnicalAnalysis:
    symbol: str
    timeframe: str
    timestamp: int
    ema20: Optional[float] = None
    ema50: Optional[float] = None
    ema200: Optional[float] = None
    rsi: Optional[float] = None
    macd: Optional[float] = None
    macd_signal: Optional[float] = None
    macd_histogram: Optional[float] = None
    atr: Optional[float] = None
    vwap: Optional[float] = None
    adx: Optional[float] = None
    supertrend: Optional[float] = None
    stochastic_k: Optional[float] = None
    stochastic_d: Optional[float] = None
    bollinger_upper: Optional[float] = None
    bollinger_middle: Optional[float] = None
    bollinger_lower: Optional[float] = None
    fibonacci: Optional[FibonacciLevels] = None
    volume_ratio: Optional[float] = None
    volatility: Optional[float] = None
    support_levels: List[float] = field(default_factory=list)
    resistance_levels: List[float] = field(default_factory=list)
    market_structure: str = "UNKNOWN"
    candlestick_patterns: List[str] = field(default_factory=list)
    divergences: List[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.validate()

    def validate(self) -> None:
        _non_empty_string("symbol", self.symbol)
        _non_empty_string("timeframe", self.timeframe)
        _timestamp("timestamp", self.timestamp)
        numeric = ("ema20", "ema50", "ema200", "rsi", "macd", "macd_signal",
                   "macd_histogram", "atr", "vwap", "adx", "supertrend",
                   "stochastic_k", "stochastic_d", "bollinger_upper",
                   "bollinger_middle", "bollinger_lower", "volume_ratio", "volatility")
        _optional_numeric_fields(self, numeric)
        for name in ("ema20", "ema50", "ema200", "vwap", "supertrend",
                     "bollinger_upper", "bollinger_middle"):
            _positive(name, getattr(self, name), optional=True)
        for name in ("rsi", "stochastic_k", "stochastic_d"):
            _number(name, getattr(self, name), optional=True, minimum=0.0, maximum=100.0)
        _number("adx", self.adx, optional=True, minimum=0.0, maximum=100.0)
        for name in ("atr", "volume_ratio", "volatility"):
            _number(name, getattr(self, name), optional=True, minimum=0.0)
        # Check every available pair. Partial bands can occur during warm-up.
        lower, middle, upper = (
            self.bollinger_lower, self.bollinger_middle, self.bollinger_upper
        )
        if lower is not None and middle is not None and lower > middle:
            raise ValueError("bollinger_lower must be <= bollinger_middle")
        if middle is not None and upper is not None and middle > upper:
            raise ValueError("bollinger_middle must be <= bollinger_upper")
        if lower is not None and upper is not None and lower > upper:
            raise ValueError("bollinger_lower must be <= bollinger_upper")
        _number_list("support_levels", self.support_levels, strictly_positive=True)
        _number_list("resistance_levels", self.resistance_levels, strictly_positive=True)
        _string_list("candlestick_patterns", self.candlestick_patterns)
        _string_list("divergences", self.divergences)
        # MAIN may supply a structured mapping; legacy callers may supply a
        # string. Unknown/empty structure stays explicitly non-directional.
        self.market_structure = _normalize_market_structure(self.market_structure)
        _non_empty_string("market_structure", self.market_structure)
        if self.fibonacci is not None:
            if not isinstance(self.fibonacci, FibonacciLevels):
                raise TypeError("fibonacci must be FibonacciLevels or None")
            self.fibonacci.validate()


@dataclass
class OrderBookAnalysis:
    symbol: str
    timestamp: int
    best_bid: Optional[float] = None
    best_ask: Optional[float] = None
    spread_pct: Optional[float] = None
    bid_depth: Optional[float] = None
    ask_depth: Optional[float] = None
    imbalance: Optional[float] = None
    large_orders: List[dict] = field(default_factory=list)
    liquidity_zones: List[dict] = field(default_factory=list)
    liquidity_sweep: bool = False
    absorption_detected: bool = False
    spoofing_suspected: bool = False

    def __post_init__(self) -> None:
        self.validate()

    def validate(self) -> None:
        _non_empty_string("symbol", self.symbol)
        _timestamp("timestamp", self.timestamp)
        _positive("best_bid", self.best_bid, optional=True)
        _positive("best_ask", self.best_ask, optional=True)
        _optional_numeric_fields(self, ("spread_pct", "bid_depth", "ask_depth", "imbalance"))
        for name in ("spread_pct", "bid_depth", "ask_depth"):
            _number(name, getattr(self, name), optional=True, minimum=0.0)
        if self.best_bid is not None and self.best_ask is not None and self.best_ask < self.best_bid:
            raise ValueError("best_ask must be >= best_bid")
        _dict_list("large_orders", self.large_orders)
        _dict_list("liquidity_zones", self.liquidity_zones)
        for name in ("liquidity_sweep", "absorption_detected", "spoofing_suspected"):
            if not isinstance(getattr(self, name), bool):
                raise TypeError("{} must be bool".format(name))


@dataclass
class DerivativesAnalysis:
    symbol: str
    timestamp: int
    open_interest: Optional[float] = None
    open_interest_change_pct: Optional[float] = None
    funding_rate: Optional[float] = None
    long_short_ratio: Optional[float] = None
    long_liquidations: Optional[float] = None
    short_liquidations: Optional[float] = None
    positioning: str = "UNKNOWN"

    def __post_init__(self) -> None:
        self.validate()

    def validate(self) -> None:
        _non_empty_string("symbol", self.symbol)
        _timestamp("timestamp", self.timestamp)
        _optional_numeric_fields(self, ("open_interest", "open_interest_change_pct",
                                         "funding_rate", "long_short_ratio",
                                         "long_liquidations", "short_liquidations"))
        for name in ("open_interest", "long_liquidations", "short_liquidations"):
            _number(name, getattr(self, name), optional=True, minimum=0.0)
        _number("long_short_ratio", self.long_short_ratio, optional=True, minimum=0.0)
        if self.long_short_ratio is not None and self.long_short_ratio <= 0:
            raise ValueError("long_short_ratio must be greater than zero")
        _non_empty_string("positioning", self.positioning)


@dataclass
class NewsAnalysis:
    symbol: str
    timestamp: int
    sentiment: str = "NEUTRAL"
    impact: str = "UNKNOWN"
    confirmed_facts: List[str] = field(default_factory=list)
    statements: List[str] = field(default_factory=list)
    opinions: List[str] = field(default_factory=list)
    rumors: List[str] = field(default_factory=list)
    sources: List[dict] = field(default_factory=list)
    corroboration_count: int = 0

    def __post_init__(self) -> None:
        self.validate()

    def validate(self) -> None:
        _non_empty_string("symbol", self.symbol)
        _timestamp("timestamp", self.timestamp)
        _non_empty_string("sentiment", self.sentiment)
        _non_empty_string("impact", self.impact)
        # Values emitted by the project's NEWS module, plus the model's
        # original defaults for backward compatibility.
        allowed_sentiments = {
            "positive", "negative", "mixed_or_neutral", "unknown", "NEUTRAL"
        }
        allowed_impacts = {
            "unknown", "heuristic_high_unverified",
            "heuristic_medium_unverified", "heuristic_low_or_uncertain",
            "UNKNOWN"
        }
        if self.sentiment not in allowed_sentiments:
            raise ValueError("sentiment must be one of: {}".format(
                ", ".join(sorted(allowed_sentiments))
            ))
        if self.impact not in allowed_impacts:
            raise ValueError("impact must be one of: {}".format(
                ", ".join(sorted(allowed_impacts))
            ))
        for name in ("confirmed_facts", "statements", "opinions", "rumors"):
            _string_list(name, getattr(self, name))
        _dict_list("sources", self.sources)
        if isinstance(self.corroboration_count, bool) or not isinstance(self.corroboration_count, int) or self.corroboration_count < 0:
            raise ValueError("corroboration_count must be a non-negative integer")


@dataclass
class TradeScenario:
    scenario_id: str
    symbol: str
    direction: Direction
    timeframe: str
    created_at: int
    current_price: float
    entry_min: float
    entry_max: float
    entry_confirmation: str
    entry_cancellation: str
    stop_loss: float
    take_profit_1: float
    take_profit_2: float
    take_profit_3: float
    expected_horizon: str
    quality_score: float
    expected_net_profit_pct: Optional[float] = None
    recommended_position_pct: Optional[float] = None
    allowed_risk_pct: Optional[float] = None
    fees_pct: Optional[float] = None
    slippage_pct: Optional[float] = None
    funding_pct: Optional[float] = None
    rationale: List[str] = field(default_factory=list)
    status: str = "SIGNAL_SENT"
    updated_at: Optional[int] = None

    def __post_init__(self) -> None:
        self.validate()

    def validate(self) -> None:
        for name in ("scenario_id", "symbol", "timeframe", "entry_confirmation",
                     "entry_cancellation", "expected_horizon", "status"):
            _non_empty_string(name, getattr(self, name))
        _direction(self.direction)
        _timestamp("created_at", self.created_at)
        if self.updated_at is not None:
            _timestamp("updated_at", self.updated_at)
        _validate_time_order("created_at", self.created_at, "updated_at", self.updated_at)
        for name in ("current_price", "entry_min", "entry_max", "stop_loss",
                     "take_profit_1", "take_profit_2", "take_profit_3"):
            _positive(name, getattr(self, name))
        if self.entry_min > self.entry_max:
            raise ValueError("entry_min must be <= entry_max")
        if self.direction == "LONG":
            if self.stop_loss >= self.entry_min:
                raise ValueError("LONG stop_loss must be below entry_min")
            if not (self.take_profit_1 > self.entry_max and
                    self.take_profit_2 > self.take_profit_1 and
                    self.take_profit_3 > self.take_profit_2):
                raise ValueError("LONG take profits must ascend above entry_max")
        elif self.direction == "SHORT":
            if self.stop_loss <= self.entry_max:
                raise ValueError("SHORT stop_loss must be above entry_max")
            if not (self.take_profit_1 < self.entry_min and
                    self.take_profit_2 < self.take_profit_1 and
                    self.take_profit_3 < self.take_profit_2):
                raise ValueError("SHORT take profits must descend below entry_min")
        _number("quality_score", self.quality_score)
        _optional_numeric_fields(self, ("expected_net_profit_pct", "recommended_position_pct",
                                         "allowed_risk_pct", "fees_pct", "slippage_pct", "funding_pct"))
        for name in ("recommended_position_pct", "allowed_risk_pct", "fees_pct", "slippage_pct"):
            _number(name, getattr(self, name), optional=True, minimum=0.0)
        _string_list("rationale", self.rationale)


@dataclass
class PositionState:
    symbol: str
    direction: Direction
    entry_price: float
    quantity: Optional[float]
    opened_at: int
    stop_loss: Optional[float] = None
    take_profit: Optional[float] = None
    current_price: Optional[float] = None
    unrealized_pnl_pct: Optional[float] = None
    confirmed_by_user: bool = False
    last_updated: Optional[int] = None

    def __post_init__(self) -> None:
        self.validate()

    def validate(self) -> None:
        _non_empty_string("symbol", self.symbol)
        _direction(self.direction)
        if self.direction == "NEUTRAL":
            raise ValueError("an open PositionState must have direction LONG or SHORT")
        _timestamp("opened_at", self.opened_at)
        if self.last_updated is not None:
            _timestamp("last_updated", self.last_updated)
        _validate_time_order("opened_at", self.opened_at, "last_updated", self.last_updated)
        _positive("entry_price", self.entry_price)
        # Manual position confirmation does not collect contract quantity.
        # Preserve the field for downstream compatibility, but allow None.
        _positive("quantity", self.quantity, optional=True)
        for name in ("stop_loss", "take_profit", "current_price"):
            _positive(name, getattr(self, name), optional=True)
        if self.direction == "LONG":
            # Entry-price stop is a valid break-even stop.
            if self.stop_loss is not None and self.stop_loss > self.entry_price:
                raise ValueError("LONG stop_loss must be <= entry_price")
            if self.take_profit is not None and self.take_profit <= self.entry_price:
                raise ValueError("LONG take_profit must be above entry_price")
        elif self.direction == "SHORT":
            # Entry-price stop is a valid break-even stop.
            if self.stop_loss is not None and self.stop_loss < self.entry_price:
                raise ValueError("SHORT stop_loss must be >= entry_price")
            if self.take_profit is not None and self.take_profit >= self.entry_price:
                raise ValueError("SHORT take_profit must be below entry_price")
        _number("unrealized_pnl_pct", self.unrealized_pnl_pct, optional=True)
        if not isinstance(self.confirmed_by_user, bool):
            raise TypeError("confirmed_by_user must be bool")


__all__ = [
    "Direction", "MarketData", "FibonacciLevels", "TechnicalAnalysis",
    "OrderBookAnalysis", "DerivativesAnalysis", "NewsAnalysis",
    "TradeScenario", "PositionState",
]