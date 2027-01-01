"""Disabled legacy minute-frame entry-timing module.
KRYPTOMAN's main decision frames are 1h, 30m, 15m and 5m; 2h/4h are optional context only. This compatibility
module never builds a 1m/2m forecast, confirms a minute pattern, or gates MTF signals.
"""
from __future__ import annotations
from typing import Any
ACTIVE_STAGES: set[str] = set()
TERMINAL_STAGES = {"DISABLED", "CANCELLED", "EXPIRED"}
MAX_FORECAST_CANDLES = 0
MAX_PULLBACK_WAIT_CANDLES = 0

def favorable_tp1_progress_pct(trade_direction: str, planned_entry: Any, live_price: Any, tp1_price: Any) -> float | None:
    side = str(trade_direction or "").upper().replace(" BIAS", "").strip()
    try: entry, live, tp1 = float(planned_entry), float(live_price), float(tp1_price)
    except (TypeError, ValueError, OverflowError): return None
    if side not in {"LONG", "SHORT"} or min(entry, live, tp1) <= 0: return None
    path = tp1-entry if side == "LONG" else entry-tp1
    progress = live-entry if side == "LONG" else entry-live
    return progress/path*100.0 if path > 0 else None

def build_impulse_forecast(report: dict, trade_direction: str, impulse_event: dict | None) -> None:
    return None

def advance_impulse_forecast(previous: dict, forecast: dict | None, report: dict, event: dict | None) -> tuple[dict, list]:
    return {"status": "DISABLED_BY_MTF_POLICY", "reason": "1M_2M_EXCLUDED"}, []

def update_forecast_statistics(previous: dict | None, events: list) -> dict:
    return dict(previous) if isinstance(previous, dict) else {"disabled": True, "events": 0}
