"""KRYPTONITE AI — public market risk assessment, version 10.0.1.

Production RISK is deliberately independent of the user's Bybit account.
It consumes public market/scenario observations only. It does not request or
accept account equity, wallet balances, private positions, execution history,
API credentials or IP allow-lists. It never sizes a position and never chooses,
recommends or changes leverage. The user chooses both trade amount and leverage.

The score is a deterministic market/setup risk heuristic, not a probability of
loss, liquidation calculator, profitability guarantee or financial advice.
"""
from __future__ import annotations

from datetime import datetime, timezone
import math
from typing import Any, Mapping, Optional

VERSION = "10.0.1"


def _read(source: Any, *keys: str) -> Any:
    if not isinstance(source, Mapping):
        return None
    for key in keys:
        if key in source:
            return source[key]
    return None


def _number(source: Any, *keys: str) -> Optional[float]:
    raw = _read(source, *keys)
    if raw is None or isinstance(raw, bool):
        return None
    try:
        value = float(raw)
    except (TypeError, ValueError, OverflowError):
        return None
    return value if math.isfinite(value) else None


def _timestamp_age(source: Mapping[str, Any], now: Optional[datetime] = None) -> Optional[float]:
    raw_age = _number(source, "data_age_seconds", "age_seconds")
    if raw_age is not None:
        # Negative ages indicate a future timestamp or malformed upstream
        # clock arithmetic; never clamp them to zero and call them fresh.
        return raw_age if raw_age >= 0 else None
    raw = _read(source, "timestamp_utc", "timestamp", "updated_at")
    if not isinstance(raw, (str, datetime)):
        return None
    try:
        if isinstance(raw, datetime):
            stamp = raw
        else:
            token = raw.strip()
            if not token:
                return None
            stamp = datetime.fromisoformat(token[:-1] + "+00:00" if token.endswith(("Z", "z")) else token)
        if stamp.tzinfo is None:
            stamp = stamp.replace(tzinfo=timezone.utc)
        current = now or datetime.now(timezone.utc)
        if current.tzinfo is None:
            current = current.replace(tzinfo=timezone.utc)
        age = (current - stamp.astimezone(timezone.utc)).total_seconds()
        # A small clock skew is not silently treated as a fresh market sample.
        # MAIN should provide exchange-validated timestamps before risk approval.
        return age if age >= 0 else None
    except (TypeError, ValueError, OverflowError):
        return None


def assess_market_risk(
    market: Mapping[str, Any],
    scenario: Optional[Mapping[str, Any]] = None,
    *,
    max_data_age_seconds: float = 180.0,
    now: Optional[datetime] = None,
) -> dict[str, Any]:
    """Return a deterministic 0–100 market/setup risk assessment.

    No account/capital/leverage inputs are accepted by this API. A critical
    score or stale market snapshot blocks the RISK gate; missing optional
    factors are disclosed as warnings and never fabricated.
    """
    if not isinstance(market, Mapping):
        return _invalid("INVALID_MARKET_DATA", "Market data must be a mapping.")
    if isinstance(max_data_age_seconds, bool) or not isinstance(max_data_age_seconds, (int, float)) or not math.isfinite(float(max_data_age_seconds)) or max_data_age_seconds <= 0:
        return _invalid("INVALID_CONFIGURATION", "max_data_age_seconds must be finite and positive.")

    price = _number(market, "price", "last_price", "lastPrice")
    atr = _number(market, "atr14", "atr")
    if price is None or price <= 0 or atr is None or atr <= 0:
        return _invalid("INSUFFICIENT_MARKET_DATA", "Positive current price and ATR are required.")

    score = 0
    factors: dict[str, Any] = {}
    warnings: list[str] = []
    errors: list[str] = []

    atr_pct = atr / price * 100.0
    factors["atr_pct"] = round(atr_pct, 6)
    if atr_pct >= 5.0:
        score += 35
    elif atr_pct >= 3.0:
        score += 27
    elif atr_pct >= 1.5:
        score += 18
    elif atr_pct >= 0.75:
        score += 10
    elif atr_pct >= 0.35:
        score += 5

    spread = _number(market, "spread_pct", "spread")
    factors["spread_pct"] = spread
    if spread is None:
        score += 8
        warnings.append("Спред недоступен: оценка риска ликвидности неполная.")
    elif spread < 0 or spread > 5:
        score += 25
        warnings.append("Некорректный или экстремально широкий спред.")
    elif spread >= 1.0:
        score += 22
    elif spread >= 0.3:
        score += 15
    elif spread >= 0.1:
        score += 9
    elif spread >= 0.03:
        score += 4

    volume_ratio = _number(market, "volume_ratio")
    factors["volume_ratio"] = volume_ratio
    if volume_ratio is None:
        score += 5
        warnings.append("Отношение объёма недоступно.")
    elif volume_ratio < 0.35:
        score += 12
    elif volume_ratio < 0.6:
        score += 7

    funding = _number(market, "funding_rate", "fundingRate")
    factors["funding_rate"] = funding
    if funding is None:
        score += 3
        warnings.append("Funding недоступен; стоимость удержания не оценена.")
    else:
        abs_funding_pct = abs(funding) * 100.0
        if abs_funding_pct >= 0.15:
            score += 15
        elif abs_funding_pct >= 0.08:
            score += 10
        elif abs_funding_pct >= 0.03:
            score += 5

    oi_change = _number(market, "open_interest_change_pct", "oi_change_pct")
    factors["open_interest_change_pct"] = oi_change
    if oi_change is not None and abs(oi_change) >= 15:
        score += 8
        warnings.append("Резкое изменение Open Interest: возможен повышенный риск squeeze/cascade.")

    long_short = _number(market, "long_short_ratio", "longShortRatio")
    factors["long_short_ratio"] = long_short
    if long_short is not None and (long_short >= 3.0 or long_short <= 1.0 / 3.0):
        score += 8
        warnings.append("Long/Short positioning сильно перекошен в одну сторону.")

    adx = _number(market, "adx")
    factors["adx"] = adx
    if adx is not None and adx < 12:
        score += 5
        warnings.append("Слабая сила тренда повышает риск ложного пробоя и бокового движения.")

    oi_liquidation_pressure = _number(market, "liquidation_pressure_score")
    factors["liquidation_pressure_score"] = oi_liquidation_pressure
    if oi_liquidation_pressure is not None:
        if oi_liquidation_pressure >= 80:
            score += 12
        elif oi_liquidation_pressure >= 60:
            score += 6

    depth_imbalance = _number(market, "depth_imbalance_pct", "orderbook_imbalance_pct")
    factors["depth_imbalance_pct"] = depth_imbalance
    if depth_imbalance is not None and abs(depth_imbalance) >= 80:
        score += 5
        warnings.append("Сильный дисбаланс стакана; возможен резкий сдвиг ликвидности.")

    age = _timestamp_age(market, now=now)
    factors["data_age_seconds"] = round(age, 3) if age is not None else None
    stale = age is not None and age > float(max_data_age_seconds)
    freshness_verified = age is not None
    if age is None:
        score += 8
        warnings.append("Возраст рыночных данных не подтверждён или timestamp находится в будущем.")
    elif stale:
        score += 30
        warnings.append("Рыночные данные устарели; перед оценкой входа требуется обновление.")
    elif age > float(max_data_age_seconds) * 0.5:
        score += 8

    direction = str(_read(scenario, "direction") or _read(market, "direction") or "").strip().upper()
    entry = _number(scenario, "entry_price") if scenario is not None else None
    stop = _number(scenario, "stop_loss") if scenario is not None else None
    if entry is not None and stop is not None and entry > 0:
        stop_pct = abs(entry - stop) / entry * 100.0
        factors["stop_distance_pct"] = round(stop_pct, 6)
        if direction not in ("LONG", "SHORT"):
            errors.append("Scenario direction must be LONG or SHORT when entry/stop are supplied.")
        elif (direction == "LONG" and stop >= entry) or (direction == "SHORT" and stop <= entry):
            errors.append("Scenario stop-loss is on the wrong side of entry for its direction.")
        if stop_pct < atr_pct * 0.35:
            score += 10
            warnings.append("Стоп слишком близок относительно ATR: обычный рыночный шум может его задеть.")
        elif stop_pct > atr_pct * 4.0:
            score += 8
            warnings.append("Стоп очень далеко относительно ATR.")
    else:
        factors["stop_distance_pct"] = None
        warnings.append("Расстояние до сценарного стопа недоступно; оценка setup-риска неполная.")

    score = min(100, max(0, int(round(score))))
    level = "LOW" if score < 20 else "MODERATE" if score < 40 else "HIGH" if score < 65 else "VERY_HIGH" if score < 85 else "CRITICAL"
    approved = score < 85 and not stale and freshness_verified and not errors
    status = ("STALE_MARKET_DATA" if stale else
              "DATA_FRESHNESS_UNVERIFIED" if not freshness_verified else
              "INVALID_SCENARIO" if errors else
              "ASSESSED" if approved else "CRITICAL_MARKET_RISK")
    return {
        "status": status,
        "approved": approved,
        "score": score,
        "level": level,
        "symbol": str(_read(market, "symbol") or "").strip().upper() or None,
        "direction": direction or None,
        "factors": factors,
        "warnings": list(dict.fromkeys(warnings)),
        "errors": errors,
        "account_access_used": False,
        "wallet_data_used": False,
        "private_api_access_used": False,
        "position_sizing_performed": False,
        "leverage_recommended": False,
        "user_controls_amount_and_leverage": True,
        "disclaimer": (
            "Оценка только рыночного и сценарного риска. KRYPTONITE не читает аккаунт, "
            "баланс или кошелёк, не рассчитывает сумму/количество и не выбирает плечо. "
            "Точная ликвидация зависит от выбранных пользователем плеча, режима маржи, "
            "маржи аккаунта, комиссий и других позиций."
        ),
    }


def _invalid(status: str, message: str) -> dict[str, Any]:
    return {
        "status": status, "approved": False, "score": None, "level": "UNKNOWN",
        "factors": {}, "warnings": [], "errors": [message],
        "account_access_used": False, "wallet_data_used": False,
        "private_api_access_used": False, "position_sizing_performed": False,
        "leverage_recommended": False, "user_controls_amount_and_leverage": True,
    }


def run_market_risk_self_tests() -> dict[str, Any]:
    """Offline regression tests for the public-market-only production RISK path."""
    now = datetime.now(timezone.utc)
    stamp = now.isoformat()
    base = {
        "symbol": "BTCUSDT", "direction": "LONG BIAS", "price": 100000.0,
        "atr14": 500.0, "spread_pct": 0.02, "volume_ratio": 1.4,
        "funding_rate": 0.0001, "long_short_ratio": 1.1, "adx": 25.0,
        "timestamp_utc": stamp,
    }
    good_scenario = {"direction": "LONG", "entry_price": 100000, "stop_loss": 99000}
    good = assess_market_risk(base, good_scenario, now=now)
    severe = assess_market_risk(
        {**base, "atr14": 6000, "spread_pct": 1.5, "volume_ratio": 0.1,
         "funding_rate": 0.002, "long_short_ratio": 4.0},
        {"direction": "LONG", "entry_price": 100000, "stop_loss": 99900}, now=now,
    )
    stale = assess_market_risk({**base, "timestamp_utc": "2020-01-01T00:00:00Z"}, now=now)
    tests = [
        ("public market data produces assessment", good["status"] == "ASSESSED"),
        ("no private account access", good["account_access_used"] is False and good["wallet_data_used"] is False and good["private_api_access_used"] is False),
        ("no position sizing", good["position_sizing_performed"] is False),
        ("no leverage recommendation", good["leverage_recommended"] is False),
        ("user retains amount and leverage control", good["user_controls_amount_and_leverage"] is True),
        ("extreme market conditions are critical", severe["status"] == "CRITICAL_MARKET_RISK" and severe["approved"] is False),
        ("stale market data blocks assessment", stale["status"] == "STALE_MARKET_DATA" and stale["approved"] is False),
        ("missing timestamp blocks approval", assess_market_risk({**base, "timestamp_utc": None}, good_scenario, now=now)["approved"] is False),
        ("future timestamp blocks approval", assess_market_risk({**base, "timestamp_utc": (now.replace(year=now.year + 1)).isoformat()}, good_scenario, now=now)["approved"] is False),
        ("wrong-side stop blocks approval", assess_market_risk(base, {"direction": "LONG", "entry_price": 100000, "stop_loss": 101000}, now=now)["status"] == "INVALID_SCENARIO"),
        ("missing price/ATR fails closed", assess_market_risk({"price": 1.0})["status"] == "INSUFFICIENT_MARKET_DATA"),
        ("invalid input fails closed", assess_market_risk(None)["status"] == "INVALID_MARKET_DATA"),
        ("account-like fields are ignored", assess_market_risk({**base, "wallet_balance": 999999, "equity": 999999}, good_scenario, now=now)["factors"] == good["factors"]),
    ]
    result = [{"name": name, "passed": bool(passed)} for name, passed in tests]
    failed = [item for item in result if not item["passed"]]
    return {"ok": not failed, "passed": len(result) - len(failed), "failed": len(failed), "tests": result}


__all__ = ["VERSION", "assess_market_risk", "run_market_risk_self_tests"]