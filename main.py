"""
KRYPTOMAN AI
MAIN.PY — Market Analysis Core
Version 3.2.36

Deterministic Python-only analysis of Bybit USDT linear perpetuals.
Public market data only. Uses the supplied modules in this project directory.
The canonical ADAPTER/MODELS contract is loaded locally and validated on every market snapshot. DECISIONS five-family MTF aggregation (no final candle-count wait) and Telegram v1.36.17 are integrated for approved scalping signals, user-confirmed positions, durable queue recovery, and allow-listed commands.
No LLM, Ollama, or AI APIs. Public Bybit market data only; no private account access and no order execution. All trade levels are estimates for manual review.
"""
from __future__ import annotations

import asyncio
import copy
import uuid
import importlib.util
from dataclasses import dataclass
from types import SimpleNamespace
import json
import math
import re
import threading
from concurrent.futures import Future, ThreadPoolExecutor
import os
import hashlib
import sys
from pathlib import Path
from decimal import Decimal, ROUND_DOWN, ROUND_UP, ROUND_HALF_UP
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone, timedelta
from typing import Any, Optional


def _load_local_env_file() -> None:
    """Load simple KEY=VALUE entries from the project .env without overriding process secrets."""
    env_path = Path(__file__).resolve().with_name(".env")
    try:
        lines = env_path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return
    for raw in lines:
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].lstrip()
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if not key or not key.replace("_", "A").isalnum() or key in os.environ:
            continue
        if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
            value = value[1:-1]
        os.environ[key] = value


_load_local_env_file()


def _load_local_component(alias: str, filenames: tuple[str, ...]):
    """Load the component from this release directory, not a foreign sys.modules entry.

    Names such as ``models``, ``memory`` and ``news`` are generic Python module
    names. Reusing an unrelated module already imported by the host environment
    can silently mix incompatible model/component contracts at runtime.
    """
    root = Path(__file__).resolve().parent
    existing = sys.modules.get(alias)
    if existing is not None:
        existing_file = getattr(existing, "__file__", None)
        try:
            existing_path = Path(existing_file).resolve() if existing_file else None
            if existing_path is not None and existing_path.parent == root.resolve():
                return existing
        except (OSError, RuntimeError, TypeError):
            pass
        # Replace a foreign/stale module with the canonical project component.
        sys.modules.pop(alias, None)
    for filename in filenames:
        candidate = root / filename
        if not candidate.is_file():
            continue
        spec = importlib.util.spec_from_file_location(alias, candidate)
        if spec is None or spec.loader is None:
            continue
        module = importlib.util.module_from_spec(spec)
        sys.modules[alias] = module
        try:
            spec.loader.exec_module(module)
        except Exception:
            sys.modules.pop(alias, None)
            raise
        return module
    raise ModuleNotFoundError(
        f"MAIN requires supplied component {alias}; searched: {', '.join(filenames)} in {root}"
    )


# Load shared models and local components by their stable, version-free filenames.
# Dependency order matters: NEWS imports MEMORY, and WHALES consumes BLOCKCHAIN.
models_component = _load_local_component("models", ("models.py",))
if not callable(getattr(models_component, "FibonacciLevels", None)):
    raise ImportError("models.py does not expose FibonacciLevels required by fibonacci.py")

memory_component = _load_local_component("memory", ("memory.py",))


def _unavailable_blockchain_component(reason: str):
    """Optional on-chain context adapter: failures must never gate market signals."""
    def _status():
        return {"running": False, "status": "UNAVAILABLE", "error": reason,
                "network_health": {}, "last_cycle": None}

    def _empty(*args, **kwargs):
        return {"status": "UNAVAILABLE", "events": [], "networks": {},
                "error": reason, "directional_signal": None}

    return SimpleNamespace(
        NETWORKS={}, MAX_CYCLE_SECONDS_PER_NETWORK=0.0, POLL_INTERVAL_SECONDS=30.0,
        get_blockchain_status=_status, get_blockchain_network_health=lambda: {},
        analyze_blockchain_state=_empty, start_blockchain_collector=_empty,
        stop_blockchain_collector=lambda timeout=10.0: {"status": "STOPPED"},
        get_blockchain_events=_empty, get_blockchain_capabilities=_empty,
        get_blockchain_history_metadata=_empty, get_historical_blockchain_flow=_empty,
        OPTIONAL_SOURCE_UNAVAILABLE=True,
    )


try:
    blockchain_component = _load_local_component("blockchain", ("blockchain.py",))
    _BLOCKCHAIN_LOAD_ERROR = None
except Exception as _blockchain_import_exc:
    _BLOCKCHAIN_LOAD_ERROR = f"{type(_blockchain_import_exc).__name__}: {_blockchain_import_exc}"
    blockchain_component = _unavailable_blockchain_component(_BLOCKCHAIN_LOAD_ERROR)
news_component = _load_local_component("news", ("news.py",))
risk_component = _load_local_component("risk", ("risk.py",))
emergency_risk_component = _load_local_component("emergency_risk", ("emergency_risk.py",))
whales_component = _load_local_component("whales", ("whales.py",))
validator_component = _load_local_component("data_validator", ("data_validator.py",))
adapter_component = _load_local_component("adapter", ("adapter.py",))
decisions_component = _load_local_component("decisions", ("decisions.py",))
orderbook_component = _load_local_component("orderbook", ("orderbook.py",))
microstructure_component = _load_local_component("microstructure", ("microstructure.py",))
impulse_forecast_component = _load_local_component("impulse_forecast", ("impulse_forecast.py",))
_IMPULSE_FORECAST_REQUIRED_API = (
    "build_impulse_forecast", "advance_impulse_forecast", "update_forecast_statistics",
    "favorable_tp1_progress_pct",
)
_impulse_forecast_missing_api = [name for name in _IMPULSE_FORECAST_REQUIRED_API if not callable(getattr(impulse_forecast_component, name, None))]
if _impulse_forecast_missing_api:
    raise ImportError("MAIN requires impulse_forecast.py APIs: " + ", ".join(_impulse_forecast_missing_api))
_BLOCKCHAIN_REQUIRED_API = (
    "get_blockchain_status",
    "get_blockchain_network_health",
    "analyze_blockchain_state",
    "start_blockchain_collector",
    "stop_blockchain_collector",
    # Public raw-event and capability APIs are part of the shared contract
    # used by downstream WHALES integration as well as MAIN diagnostics.
    "get_blockchain_events",
    "get_blockchain_capabilities",
    "get_blockchain_history_metadata",
    "get_historical_blockchain_flow",
)
_blockchain_missing_api = [
    name for name in _BLOCKCHAIN_REQUIRED_API
    if not callable(getattr(blockchain_component, name, None))
]
if _blockchain_missing_api:
    _BLOCKCHAIN_LOAD_ERROR = "Missing optional Blockchain API: " + ", ".join(_blockchain_missing_api)
    blockchain_component = _unavailable_blockchain_component(_BLOCKCHAIN_LOAD_ERROR)
telegram_component = _load_local_component("kryptoman_telegram", ("telegram.py",))
_TELEGRAM_REQUIRED_API = (
    "send_signal", "send_signal_async", "send_scanner_event", "send_position_event",
    "send_system_event", "get_status", "verify_identity", "start_delivery_worker", "retry_failed_notification",
    "start_command_listener", "shutdown", "register_position_confirmation_handler",
    "register_position_close_handler", "register_position_monitor_stop_handler",
    "register_position_monitor_resume_handler",
)
_telegram_missing_api = [name for name in _TELEGRAM_REQUIRED_API
                         if not callable(getattr(telegram_component, name, None))]
if _telegram_missing_api:
    raise ImportError("Telegram component is missing required v1.34.9 integration API: "
                      + ", ".join(_telegram_missing_api))
_telegram_version_match = re.fullmatch(
    r"(\d+)\.(\d+)\.(\d+)", str(getattr(telegram_component, "VERSION", ""))
)
if not _telegram_version_match or tuple(map(int, _telegram_version_match.groups())) < (1, 34, 9):
    raise ImportError("MAIN requires KRYPTOMAN TELEGRAM v1.34.9 or newer")

run_news_intelligence = news_component.run_news_intelligence
get_last_run_report = news_component.get_last_run_report
validate_candles = validator_component.validate_candles
validate_market_data = validator_component.validate_market_data
_ADAPTER_REQUIRED_API = ("build_market_data", "build_technical_analysis", "adapt_snapshot", "get_adapter_status")
_adapter_missing_api = [name for name in _ADAPTER_REQUIRED_API if not callable(getattr(adapter_component, name, None))]
if _adapter_missing_api:
    raise ImportError("ADAPTER component is missing required integration API: " + ", ".join(_adapter_missing_api))
_adapter_startup_status = adapter_component.get_adapter_status()
if not isinstance(_adapter_startup_status, dict) or _adapter_startup_status.get("status") != "ready":
    raise ImportError("ADAPTER component did not report ready status")
validate_derivatives = validator_component.validate_derivatives
analyze_decision = decisions_component.analyze_decision
OrderBookEngine = orderbook_component.OrderBookEngine
OrderBookConfig = orderbook_component.OrderBookConfig

# fibonacci.py uses the shared, version-free models.py contract.
fibonacci_component = _load_local_component("kryptoman_fibonacci", ("fibonacci.py",))
calculate_fibonacci = fibonacci_component.calculate_fibonacci

# Fail fast on an incomplete component release instead of waiting for the first
# market cycle to discover a missing method deep inside a worker.
_COMPONENT_REQUIRED_API = {
    "models": (models_component, ("MarketData", "TechnicalAnalysis", "FibonacciLevels")),
    "memory": (memory_component, ("memory_health", "save_knowledge", "save_market_observation")),
    "news": (news_component, ("run_news_intelligence", "get_last_run_report")),
    "risk": (risk_component, ("assess_market_risk", "run_market_risk_self_tests")),
    "whales": (whales_component, ("close_whale_tracker", "get_whale_alerts", "get_whale_status", "run_whale_tracking_scan")),
    "data_validator": (validator_component, ("ValidationResult", "validate_candles", "validate_derivatives", "validate_market_data")),
    "decisions": (decisions_component, ("analyze_decision",)),
    "orderbook": (orderbook_component, ("OrderBookConfig", "OrderBookEngine")),
    "fibonacci": (fibonacci_component, ("calculate_fibonacci",)),
    "microstructure": (microstructure_component, ("analyze_microstructure", "analyze_trade_flow", "calculate_volume_profile", "calculate_keltner", "detect_liquidity_events")),
}
for _component_name, (_component_module, _required_names) in _COMPONENT_REQUIRED_API.items():
    _missing = [name for name in _required_names if not hasattr(_component_module, name)]
    if _missing:
        raise ImportError(
            f"MAIN requires { _component_name } component API: " + ", ".join(_missing)
        )


def _build_native_market_data(candle: dict, symbol: str, timeframe: str) -> dict:
    """Build the validator's documented OHLCV input directly from Bybit candles."""
    if not isinstance(candle, dict):
        raise TypeError("latest candle must be a dict")
    return {
        "symbol": symbol,
        "timeframe": timeframe,
        "timestamp": candle.get("timestamp"),
        "open": candle.get("open"),
        "high": candle.get("high"),
        "low": candle.get("low"),
        "close": candle.get("close"),
        "volume": candle.get("volume"),
        "turnover": candle.get("turnover"),
        # get_candles() returns completed candles only.
        "confirm": True,
    }


def _build_native_technical_snapshot(report: dict) -> SimpleNamespace:
    """Expose MAIN's own indicator results in the DECISIONS technical contract."""
    return SimpleNamespace(
        symbol=report.get("symbol"), timeframe=report.get("timeframe"),
        price=report.get("price"), ema20=report.get("ema20"),
        ema50=report.get("ema50"), ema200=report.get("ema200"),
        rsi14=report.get("rsi14"), macd=report.get("macd"),
        macd_signal=report.get("macd_signal"),
        macd_histogram=report.get("macd_histogram"), atr14=report.get("atr14"),
    )

# ------------------------------ CONFIG ------------------------------
APP_NAME = "KRYPTOMAN AI"
VERSION = "3.2.36"
CATEGORY = "linear"
BYBIT_BASE_URL = "https://api.bybit.com"
MAX_SYMBOLS_PER_SCAN = 10
SCAN_CANDLE_WORKERS = 7
MIN_24H_TURNOVER_USDT = 10_000_000.0
# A wide spread is a warning/filter, not a substitute for liquidity.
MAX_TICKER_AGE_SECONDS = 15.0
MAX_TICKER_FUTURE_SKEW_SECONDS = 5.0
MAX_SPREAD_PCT = 0.35
ANALYSIS_TIMEFRAMES = ("1", "5", "15", "30", "60", "120", "240", "D")
TIMEFRAME_MINUTES = {"1": 1, "5": 5, "15": 15, "30": 30, "60": 60, "120": 120, "240": 240, "D": 1440}
CANDLE_LIMIT = 1000
MIN_CANDLES_REQUIRED = 200
# Minimum completed candles required before indicator/EMA analysis on a timeframe.
REFRESH_SECONDS = 60
MIN_SCAN_PAUSE_SECONDS = 5
HTTP_TIMEOUT_SECONDS = 20
HTTP_RETRIES = 3
HTTP_RETRY_DELAY_SECONDS = 1.5
MAX_RESPONSE_BYTES = 15_000_000
HTTP_MIN_INTERVAL_SECONDS = 0.12
INSTRUMENT_CACHE_TTL_SECONDS = 3600
# Capital and leverage are selected by the user outside KRYPTOMAN. MAIN/RISK
# never read account equity or derive trade amount, contract quantity or leverage.
MIN_REWARD_TO_RISK = 1.5
# Minimum underlying-price travel required before a structural target can be published.
# These are hard floors, not synthetic targets: missing structure means NO TRADE.
MIN_TP1_PRICE_MOVE_PCT = 0.30
MIN_TP2_PRICE_MOVE_PCT = 0.50
MIN_TP3_PRICE_MOVE_PCT = 1.00
MIN_DIRECTIONAL_SCORE_MARGIN = 0.75
TAKER_FEE_RATE = 0.00055
SLIPPAGE_RATE_PER_SIDE = 0.0005
STOP_LOSS_ATR_MULTIPLIER = 1.5
TP1_R_MULTIPLIER = 1.5
TP2_R_MULTIPLIER = 2.5
TP3_R_MULTIPLIER = 4.0
ENTRY_ZONE_ATR_WIDTH = 0.15
ENTRY_APPROACH_ATR_BUFFER_MULTIPLIER = 0.5
FUNDING_RATE: Optional[float] = None  # Decimal rate; not assumed available.
FUNDING_SETTLEMENTS_ASSUMED = 1
ADX_TREND_THRESHOLD = 25.0
ADX_MODERATE_THRESHOLD = 20.0
ADX_PERIOD = 14
SUPERTREND_PERIOD = 10
SUPERTREND_MULTIPLIER = 3.0
LIVE_TRADING_ENABLED = False
DEMO_TRADING_ENABLED = False
SYMBOLS: list[str] = []
_LAST_HTTP_REQUEST_TIME = 0.0
_HTTP_RATE_LIMIT_LOCK = threading.Lock()
_INSTRUMENT_CACHE: list[str] = []
_INSTRUMENT_CACHE_TIME = 0.0
_TICKER_MARKET_CONTEXT: dict[str, dict[str, Any]] = {}
# Candle snapshots validated during ranked-universe admission are reused by the
# scanner, avoiding a second Bybit request for the same six intraday frames.
_UNIVERSE_CANDLE_PREFLIGHT_CACHE: dict[tuple[str, str], list[dict]] = {}
_UNIVERSE_CANDLE_PREFLIGHT_LOCK = threading.Lock()
_INSTRUMENT_DETAILS: dict[str, dict[str, Any]] = {}

# -------------------------- COMPONENT INTEGRATION --------------------------
_ORDERBOOK_ENGINE: Optional[OrderBookEngine] = None
_ORDERBOOK_THREAD: Optional[threading.Thread] = None
_ORDERBOOK_LOCK = threading.RLock()
_ORDERBOOK_ERROR: Optional[str] = None
_ORDERBOOK_LAST_START_MONO = 0.0
_ORDERBOOK_RESTART_FAILURES = 0
_ORDERBOOK_RESTART_BACKOFF_BASE_SECONDS = 15.0
_ORDERBOOK_RESTART_BACKOFF_MAX_SECONDS = 300.0
_BLOCKCHAIN_START_ATTEMPTED = False
_BLOCKCHAIN_START_REPORT: dict[str, Any] = {}
_BLOCKCHAIN_START_LOCK = threading.RLock()
_BLOCKCHAIN_LAST_ATTEMPT_MONO = 0.0
_BLOCKCHAIN_RESTART_FAILURES = 0
_TELEGRAM_STARTUP_STATUS: dict[str, Any] = {"delivery_worker": None, "command_listener": None}
# On-chain context is disabled by default. It can be explicitly opted into
# with KRYPTOMAN_BLOCKCHAIN_ENABLED=1; it never gates market signals.
BLOCKCHAIN_AUTOSTART = (
    not bool(getattr(blockchain_component, "OPTIONAL_SOURCE_UNAVAILABLE", False))
    and os.getenv("KRYPTOMAN_BLOCKCHAIN_ENABLED", "0").strip().lower() in {"1", "true", "yes", "on"}
)
DECISION_MIN_CONFIDENCE = 0.65
DECISION_REQUIRED_VOTES = 4  # Four of five independent evidence families across the primary 5m/15m pair; no candle-count wait.

# Durable local runtime state. This file is created only by MAIN and never
# overwrites any supplied module/archive/database.
RUNTIME_STATE_PATH = Path(__file__).resolve().with_name("kryptoman_runtime_state.json")
RUNTIME_STATE_LOCK = threading.RLock()
RUNTIME_STATE: dict[str, Any] = {"schema_version": 1, "scenarios": {}, "positions": {}, "alerted": {}, "pending_reversal_scans": {}, "decision_history": {}, "impulse_forecasts": {}, "impulse_forecast_statistics": {}}
_RUNTIME_STATE_COMMITTED: Optional[dict[str, Any]] = None
RUNTIME_STATE_LOADED = False
RUNTIME_STATE_LOAD_ERROR: Optional[str] = None
MEMORY_SAVE_INTERVAL_SECONDS = 300
# Supabase sync is deliberately isolated from the market-scan thread. Local
# SQLite remains authoritative and the durable queue survives process restarts.
MEMORY_SYNC_INTERVAL_SECONDS = 300
MEMORY_SYNC_BATCH_LIMIT = 10
NEWS_REFRESH_SECONDS = 300
NEWS_RETRY_SECONDS = 60
NEWS_BACKGROUND_THREAD_NAME = "KRYPTOMAN-news-refresh"
SCENARIO_MAX_AGE_HOURS = 24
_MEMORY_LAST_SAVED: dict[str, float] = {}
_MEMORY_SYNC_THREAD: Optional[threading.Thread] = None
_MEMORY_SYNC_STOP = threading.Event()
_MEMORY_SYNC_LOCK = threading.Lock()
_MEMORY_SYNC_LAST_REPORT: dict[str, Any] = {"status": "NOT_STARTED"}
_NEWS_LOCK = threading.RLock()
_NEWS_LAST_REPORT: Optional[dict[str, Any]] = None
_NEWS_LAST_RUN_MONO = 0.0
_NEWS_REFRESH_IN_PROGRESS = False
_POSITION_MONITOR_INTERVAL_SECONDS = 15
_POSITION_TECHNICAL_REFRESH_SECONDS = 60
# Start profit-protection evaluation after about +2% underlying-price movement.
# The alert is advisory only; no automatic stop movement or position closure.
PROFIT_PROTECTION_ACTIVATION_PRICE_MOVE_PCT = 2.0
PROFIT_PROTECTION_GIVEBACK_MIN_PCT = 0.35
PROFIT_PROTECTION_GIVEBACK_MAX_PCT = 0.75
PROFIT_PROTECTION_PEAK_BUCKET_R = 0.25
PROFIT_MILESTONE_STEP_R = 0.50
_POSITION_TECHNICAL_CACHE: dict[str, dict[str, Any]] = {}
_POSITION_TECHNICAL_CACHE_LOCK = threading.RLock()
ALERT_RETRY_INTERVAL_SECONDS = 300
_POSITION_MONITOR_THREAD: Optional[threading.Thread] = None
_POSITION_MONITOR_STOP = threading.Event()
_POSITION_MONITOR_START_LOCK = threading.Lock()
_POSITION_MONITOR_ALERT_SUBMIT_LOCK = threading.RLock()
_EMERGENCY_RISK_INTERVAL_SECONDS = 5
_EMERGENCY_RISK_THREAD: Optional[threading.Thread] = None
_EMERGENCY_RISK_STOP = threading.Event()
_EMERGENCY_RISK_START_LOCK = threading.Lock()
_EMERGENCY_RISK_STATE: dict[str, dict[str, Any]] = {}
_EMERGENCY_RISK_STATE_LOCK = threading.RLock()
_TELEGRAM_SHUTDOWN_REQUESTED = threading.Event()
_WHALE_SCAN_INTERVAL_SECONDS = 900
_WHALE_THREAD: Optional[threading.Thread] = None
_WHALE_STOP = threading.Event()
_WHALE_START_LOCK = threading.Lock()
_WHALE_LOCK = threading.RLock()
_WHALE_LAST_REPORT: dict[str, Any] = {"status": "NOT_STARTED", "alerts": []}
_WHALE_LAST_SCAN_MONO = 0.0
_MARKET_SCAN_LOCK = threading.RLock()
_MARKET_SCAN_ACTIVE = False
_MARKET_SCAN_LAST_START: Optional[str] = None
_MARKET_SCAN_LAST_FINISH: Optional[str] = None
_MARKET_SCAN_LAST_ERROR: Optional[str] = None



def _load_runtime_state() -> dict[str, Any]:
    global RUNTIME_STATE_LOADED, RUNTIME_STATE, RUNTIME_STATE_LOAD_ERROR, _RUNTIME_STATE_COMMITTED
    with RUNTIME_STATE_LOCK:
        if RUNTIME_STATE_LOADED:
            return RUNTIME_STATE
        try:
            if RUNTIME_STATE_PATH.exists():
                raw = json.loads(RUNTIME_STATE_PATH.read_text(encoding="utf-8"))
                if (isinstance(raw, dict) and raw.get("schema_version") == 1
                        and all(isinstance(raw.get(key), dict) for key in ("scenarios", "positions", "alerted"))):
                    pending_reversals = raw.get("pending_reversal_scans", {})
                    if not isinstance(pending_reversals, dict):
                        pending_reversals = {}
                    decision_history = raw.get("decision_history", {})
                    if not isinstance(decision_history, dict):
                        decision_history = {}
                    impulse_forecasts = raw.get("impulse_forecasts", {})
                    if not isinstance(impulse_forecasts, dict):
                        impulse_forecasts = {}
                    impulse_forecast_statistics = raw.get("impulse_forecast_statistics", {})
                    if not isinstance(impulse_forecast_statistics, dict):
                        impulse_forecast_statistics = {}
                    RUNTIME_STATE = {"schema_version": 1, "scenarios": raw["scenarios"],
                                     "positions": raw["positions"], "alerted": raw["alerted"],
                                     "pending_reversal_scans": pending_reversals,
                                     "decision_history": decision_history,
                                     "impulse_forecasts": impulse_forecasts,
                                     "impulse_forecast_statistics": impulse_forecast_statistics}
                else:
                    RUNTIME_STATE_LOAD_ERROR = "Unsupported or malformed runtime-state schema"
                    print("RUNTIME STATE WARNING: unsupported schema; existing state file is read-only")
        except Exception as exc:
            RUNTIME_STATE_LOAD_ERROR = f"{type(exc).__name__}: {exc}"
            print(f"RUNTIME STATE WARNING: {RUNTIME_STATE_LOAD_ERROR}; existing state file is read-only")
        _RUNTIME_STATE_COMMITTED = copy.deepcopy(RUNTIME_STATE)
        RUNTIME_STATE_LOADED = True
        return RUNTIME_STATE


def _save_runtime_state() -> None:
    """Atomically persist state; on failure roll memory back to last committed snapshot."""
    global RUNTIME_STATE, _RUNTIME_STATE_COMMITTED
    _load_runtime_state()
    if RUNTIME_STATE_LOAD_ERROR is not None:
        raise RuntimeError("Runtime state is read-only because the existing file could not be safely loaded: " + RUNTIME_STATE_LOAD_ERROR)
    with RUNTIME_STATE_LOCK:
        temp_path = RUNTIME_STATE_PATH.with_suffix(RUNTIME_STATE_PATH.suffix + ".tmp")
        try:
            payload = json.dumps(RUNTIME_STATE, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
            with open(temp_path, "w", encoding="utf-8") as handle:
                handle.write(payload)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temp_path, RUNTIME_STATE_PATH)
            _RUNTIME_STATE_COMMITTED = copy.deepcopy(RUNTIME_STATE)
        except Exception:
            try:
                if temp_path.exists():
                    temp_path.unlink()
            except OSError:
                pass
            if _RUNTIME_STATE_COMMITTED is not None:
                RUNTIME_STATE = copy.deepcopy(_RUNTIME_STATE_COMMITTED)
            raise


def _update_excursion_metrics(record: dict, current_price: Any, entry_price: Any,
                              side: str, prefix: str = "") -> dict:
    """Persist price-based MFE/MAE without treating unrealized values as realized PnL."""
    if not isinstance(record, dict):
        return record
    price, entry = safe_float(current_price), safe_float(entry_price)
    direction = str(side or "").upper()
    if price is None or entry is None or price <= 0 or entry <= 0 or direction not in ("LONG", "SHORT"):
        return record
    signed_move_pct = ((price - entry) / entry * 100.0) * (1.0 if direction == "LONG" else -1.0)
    mfe_key, mae_key = f"{prefix}max_favorable_excursion_pct", f"{prefix}max_adverse_excursion_pct"
    mfe_price_key, mae_price_key = f"{prefix}max_favorable_excursion_price", f"{prefix}max_adverse_excursion_price"
    prior_mfe = max(0.0, safe_float(record.get(mfe_key), 0.0) or 0.0)
    prior_mae = max(0.0, safe_float(record.get(mae_key), 0.0) or 0.0)
    favorable, adverse = max(0.0, signed_move_pct), max(0.0, -signed_move_pct)
    if favorable >= prior_mfe:
        record[mfe_key], record[mfe_price_key] = round(favorable, 8), price
    else:
        record[mfe_key] = prior_mfe
    if adverse >= prior_mae:
        record[mae_key], record[mae_price_key] = round(adverse, 8), price
    else:
        record[mae_key] = prior_mae
    risk_pct = safe_float(record.get("initial_risk_pct"))
    if risk_pct is not None and risk_pct > 0:
        record[f"{prefix}max_favorable_excursion_r"] = round(record[mfe_key] / risk_pct, 8)
        record[f"{prefix}max_adverse_excursion_r"] = round(record[mae_key] / risk_pct, 8)
    record[f"{prefix}excursion_last_price"] = price
    record[f"{prefix}excursion_last_observed_at"] = utc_now()
    record[f"{prefix}excursion_observations"] = int(max(0.0, safe_float(record.get(f"{prefix}excursion_observations"), 0.0) or 0.0)) + 1
    return record


def _build_signal_performance_snapshot(report: dict, scenario: dict, created_at: Optional[str] = None) -> dict:
    """Capture the full decision context for every approved scenario, including losses."""
    report = report if isinstance(report, dict) else {}
    scenario = scenario if isinstance(scenario, dict) else {}
    alignment = report.get("multi_timeframe_alignment") if isinstance(report.get("multi_timeframe_alignment"), dict) else {}
    raw_frames = alignment.get("timeframes") if isinstance(alignment.get("timeframes"), dict) else {}
    timeframe_state = {}
    for timeframe, frame in raw_frames.items():
        if not isinstance(frame, dict):
            continue
        participation = frame.get("participation_diagnostics")
        timeframe_state[str(timeframe)] = {
            "direction": frame.get("direction"),
            "score_direction": frame.get("score_direction"),
            "structure_trend": frame.get("structure_trend"),
            "structure_event": frame.get("structure_event"),
            "volume_ratio": safe_float(frame.get("volume_ratio")),
            "participation": copy.deepcopy(participation) if isinstance(participation, dict) else None,
            "last_closed_candle_timestamp": frame.get("last_closed_candle_timestamp"),
        }
    price = safe_float(report.get("price"))
    low = safe_float(scenario.get("entry_zone_low"))
    high = safe_float(scenario.get("entry_zone_high"))
    direction = str(report.get("direction") or "").upper().replace(" BIAS", "")
    if price is None or low is None or high is None or high < low:
        zone_state, zone_distance_pct = "UNAVAILABLE", None
    elif low <= price <= high:
        zone_state, zone_distance_pct = "IN_ZONE", 0.0
    elif price < low:
        zone_state = "BELOW_ZONE"
        zone_distance_pct = (low - price) / price * 100.0 if price > 0 else None
    else:
        zone_state = "ABOVE_ZONE"
        zone_distance_pct = (price - high) / price * 100.0 if price > 0 else None
    warnings = report.get("warnings") if isinstance(report.get("warnings"), list) else []
    reasons = scenario.get("reasons") if isinstance(scenario.get("reasons"), list) else []
    rejected = report.get("rejected_alternative_reasons")
    if not isinstance(rejected, list):
        rejected = report.get("signal_reasons") if isinstance(report.get("signal_reasons"), list) else []
    participation = report.get("primary_participation_diagnostics")
    crowding = report.get("crowding_exhaustion_diagnostics")
    fee_slippage_pct = (TAKER_FEE_RATE * 2.0 + SLIPPAGE_RATE_PER_SIDE * 2.0) * 100.0
    planned_entry = safe_float(scenario.get("entry_price"))
    planned_stop = safe_float(scenario.get("stop_loss"))
    return {
        "symbol": str(report.get("symbol") or "").upper(),
        "direction": direction,
        "analysis_at": report.get("timestamp_utc") or created_at or utc_now(),
        "telegram_send_attempt_at": None,
        "telegram_enqueued_at": None,
        "telegram_sent_at": None,
        "telegram_delivery_status": "NOT_ATTEMPTED",
        "price_at_analysis": price,
        "price_at_telegram_enqueue": None,
        "entry_zone_low": low,
        "entry_zone_high": high,
        "entry_zone_state_at_analysis": zone_state,
        "entry_zone_distance_pct_at_analysis": zone_distance_pct,
        "planned_entry_price": planned_entry,
        "actual_entry_price": None,
        "actual_entry_confirmed_at": None,
        "actual_entry_source": None,
        "actual_entry_quality_status": None,
        "actual_entry_quality_warnings": [],
        "actual_net_rr_to_tp2": None,
        "stop_loss": planned_stop,
        "take_profit_1": safe_float(scenario.get("take_profit_1")),
        "take_profit_2": safe_float(scenario.get("take_profit_2")),
        "take_profit_3": safe_float(scenario.get("take_profit_3")),
        "timeframe_state": timeframe_state,
        "market_structure": copy.deepcopy(report.get("market_structure")) if isinstance(report.get("market_structure"), dict) else {},
        "mtf_alignment": {
            "status": alignment.get("status"),
            "current_direction": alignment.get("current_direction"),
            "context_opposite_frames": list(alignment.get("context_opposite_frames") or []),
            "higher_opposing_frames": list(alignment.get("higher_opposing_frames") or []),
            "hard_higher_conflict": alignment.get("hard_higher_conflict"),
            "confirmed_senior_reversal": alignment.get("confirmed_senior_reversal"),
            "opposite_choch_block": alignment.get("opposite_choch_block"),
        },
        "volume_participation": {
            "volume_ratio": safe_float(report.get("volume_ratio")),
            "primary_diagnostics": copy.deepcopy(participation) if isinstance(participation, dict) else {},
        },
        "crowding_exhaustion": copy.deepcopy(crowding) if isinstance(crowding, dict) else {},
        "entry_timing_metrics": copy.deepcopy(scenario.get("final_entry_timing_metrics")) if isinstance(scenario.get("final_entry_timing_metrics"), dict) else {},
        "rsi14": safe_float(report.get("rsi14")),
        "stochastic": safe_float(report.get("stochastic")),
        "warnings": [str(item)[:500] for item in warnings[:80]],
        "approval_reasons": [str(item)[:500] for item in reasons[:40]],
        "rejected_alternative_reasons": [str(item)[:500] for item in rejected[:40]],
        "initial_risk_pct": (
            abs(planned_entry - planned_stop) / planned_entry * 100.0
            if planned_entry is not None and planned_entry > 0 and planned_stop is not None else None
        ),
        "max_favorable_excursion_pct": 0.0,
        "max_adverse_excursion_pct": 0.0,
        "max_favorable_excursion_r": 0.0,
        "max_adverse_excursion_r": 0.0,
        "excursion_observations": 0,
        "post_entry_max_favorable_excursion_pct": 0.0,
        "post_entry_max_adverse_excursion_pct": 0.0,
        "post_entry_max_favorable_excursion_r": 0.0,
        "post_entry_max_adverse_excursion_r": 0.0,
        "observed_price_events": [],
        "outcome_status": "PENDING_ENTRY",
        "outcome_recorded_at": None,
        "time_to_outcome_seconds": None,
        "exit_price": None,
        "realized_pnl": None,
        "realized_pnl_status": "NOT_REPORTED",
        "fees_paid": None,
        "slippage_paid": None,
        "estimated_round_trip_fee_slippage_pct": round(fee_slippage_pct, 8),
        "funding_rate": safe_float(scenario.get("funding_rate")),
    }


def _record_signal_performance_price_event(
    state: dict,
    position: dict,
    event: str,
    price: Any,
    price_basis: str = "LAST_PRICE",
    observed_at: Optional[str] = None,
) -> bool:
    """Record a price-level observation without claiming an order fill or realized outcome."""
    if not isinstance(state, dict) or not isinstance(position, dict):
        return False
    event = str(event or "").upper()
    allowed = {
        "STOP_LEVEL_REACHED", "TP1_LEVEL_REACHED",
        "TP2_LEVEL_REACHED", "TP3_LEVEL_REACHED",
    }
    value = safe_float(price)
    scenario_id = str(position.get("scenario_id") or "")
    if event not in allowed or value is None or value <= 0 or not scenario_id:
        return False
    snapshot = state.get("scenarios", {}).get(scenario_id)
    if not isinstance(snapshot, dict):
        return False
    performance = snapshot.setdefault("signal_performance", {})
    if not isinstance(performance, dict):
        return False
    events = performance.setdefault("observed_price_events", [])
    if not isinstance(events, list):
        events = []
        performance["observed_price_events"] = events
    if any(isinstance(item, dict) and item.get("event") == event for item in events):
        return False
    occurred_at = observed_at or utc_now()
    events.append({
        "event": event,
        "price": value,
        "price_basis": str(price_basis or "LAST_PRICE").upper(),
        "observed_at": occurred_at,
        "execution_or_fill_confirmed": False,
    })
    if len(events) > 50:
        del events[:-50]
    performance.setdefault("realized_pnl", None)
    performance.setdefault("fees_paid", None)
    performance.setdefault("slippage_paid", None)
    performance["last_observed_outcome_event"] = event
    performance["last_observed_outcome_event_at"] = occurred_at
    if event == "STOP_LEVEL_REACHED":
        performance["outcome_status"] = "SL_PRICE_REACHED_NOT_CONFIRMED_CLOSE"
    else:
        performance["outcome_status"] = f"{event.replace('_LEVEL_REACHED', '')}_PRICE_REACHED_NOT_CONFIRMED_FILL"
    performance["realized_pnl_status"] = performance.get("realized_pnl_status") or "NOT_REPORTED"
    return True


def _build_confirmed_position_record(position: dict) -> dict:
    """Normalize a user-confirmed position; actual entry price is the only user input."""
    if not isinstance(position, dict):
        raise TypeError("position must be a dict")
    if position.get("confirmed_by_user") is not True:
        raise ValueError("confirmed_by_user=True is mandatory; MAIN never assumes a position was opened")
    symbol = str(position.get("symbol", "")).upper().strip()
    side = str(position.get("side", "")).upper().strip()
    if not re.fullmatch(r"[A-Z0-9]{2,26}USDT", symbol) or side not in ("LONG", "SHORT"):
        raise ValueError("symbol must be a USDT perpetual and side must be LONG or SHORT")
    entry = safe_float(position.get("entry_price"))
    if entry is None or entry <= 0:
        raise ValueError("entry_price must be a finite positive number")
    # A user-confirmed real fill must always be trackable, even if the user
    # reports it after a planned SL/TP level has already been crossed. Such a
    # fill is explicitly marked as outside the original scenario geometry; it
    # is never presented as a fresh entry recommendation. Non-scenario manual
    # registrations still require strict geometry.
    scenario_linked = bool(position.get("scenario_id")) and position.get("_scenario_fill_confirmed") is True
    level_warnings = list(position.get("entry_quality_warnings") or [])
    stop = safe_float(position.get("stop_loss")) if position.get("stop_loss") is not None else None
    if stop is not None and ((side == "LONG" and stop >= entry) or (side == "SHORT" and stop <= entry)):
        if scenario_linked:
            level_warnings.append("Planned stop is on/beyond the actual user-reported entry; original scenario geometry is invalid at this fill")
        else:
            raise ValueError("stop_loss is on the wrong side of entry_price")
    targets = []
    for key in ("take_profit_1", "take_profit_2", "take_profit_3"):
        parsed = safe_float(position.get(key)) if position.get(key) is not None else None
        if position.get(key) is not None and (parsed is None or parsed <= 0):
            raise ValueError(f"{key} must be a finite positive number when supplied")
        if parsed is not None:
            if (side == "LONG" and parsed <= entry) or (side == "SHORT" and parsed >= entry):
                if scenario_linked:
                    level_warnings.append(f"{key} was already crossed or is behind the actual user-reported entry")
                else:
                    raise ValueError(f"{key} is on the wrong side of entry_price")
            targets.append(parsed)
    if side == "LONG" and any(a >= b for a, b in zip(targets, targets[1:])):
        raise ValueError("LONG take-profit levels must be strictly ascending")
    if side == "SHORT" and any(a <= b for a, b in zip(targets, targets[1:])):
        raise ValueError("SHORT take-profit levels must be strictly descending")
    now = utc_now()
    identity = str(position.get("position_id") or hashlib.sha256(
        f"{symbol}|{side}|{entry}|{now}|{uuid.uuid4().hex}".encode()).hexdigest()[:20])
    return {"symbol": symbol, "side": side, "position_id": identity,
            "entry_price": entry, "quantity": None, "stop_loss": stop,
            "take_profit_1": safe_float(position.get("take_profit_1")),
            "take_profit_2": safe_float(position.get("take_profit_2")),
            "take_profit_3": safe_float(position.get("take_profit_3")),
            "notes": str(position.get("notes", ""))[:1000],
            "scenario_id": str(position.get("scenario_id")) if position.get("scenario_id") else None,
            "status": "OPEN", "opened_at": str(position.get("opened_at") or now),
            "updated_at": now, "current_mark_price": None, "last_alert": None,
            "confirmed_by_user": True, "monitoring_enabled": True,
            "monitoring_stopped_at": None, "level_warnings": unique_messages(level_warnings),
            "entry_quality_status": str(position.get("entry_quality_status") or ("OUTSIDE_SCENARIO_GEOMETRY" if level_warnings else "VALID")),
            "risk_geometry_valid": not bool(level_warnings),
            "scenario_lifecycle_at_confirmation": position.get("scenario_lifecycle_at_confirmation"),
            "scenario_preflight_warnings": unique_messages(position.get("scenario_preflight_warnings") or []),
            "planned_entry_price": safe_float(position.get("planned_entry_price")),
            "actual_net_rr_to_tp2": safe_float(position.get("actual_net_rr_to_tp2")),
            # A target crossed before the actual user-reported fill is NOT a
            # successful TP for this position. It is recorded only as a
            # pre-entry observation; every TP starts unhit and must be crossed
            # again by a fresh post-entry LAST_PRICE quote.
            "tp1_hit": False, "tp2_hit": False, "tp3_hit": False,
            "tp1_hit_at_confirmation": False,
            "tp2_hit_at_confirmation": False,
            "tp3_hit_at_confirmation": False,
            "tp1_preentry_crossed": bool(position.get("tp1_preentry_crossed") or position.get("tp1_hit_at_confirmation")),
            "tp2_preentry_crossed": bool(position.get("tp2_preentry_crossed") or position.get("tp2_hit_at_confirmation")),
            "tp3_preentry_crossed": bool(position.get("tp3_preentry_crossed") or position.get("tp3_hit_at_confirmation")),
            "initial_stop_loss": stop, "initial_risk_pct": (abs(entry - stop) / entry * 100.0) if stop is not None else None,
            "peak_r_multiple": None, "peak_net_pnl_pct": None,
            "peak_favorable_price": entry, "peak_price_move_pct": 0.0,
             "max_favorable_excursion_pct": 0.0, "max_adverse_excursion_pct": 0.0,
             "max_favorable_excursion_r": 0.0, "max_adverse_excursion_r": 0.0,
             "max_favorable_excursion_price": entry, "max_adverse_excursion_price": entry,
             "excursion_observations": 0,
            "last_profit_milestone_bucket": 0, "last_profit_giveback_alert_bucket": None}


def register_confirmed_position(position: dict) -> dict:
    """Persist a position only after explicit user confirmation; never submits an order."""
    record = _build_confirmed_position_record(position)
    state = _load_runtime_state()
    with RUNTIME_STATE_LOCK:
        if record["position_id"] in state["positions"]:
            raise ValueError(f"position_id already exists and cannot be overwritten: {record['position_id']}")
        existing_symbol_position = _find_open_confirmed_position(record["symbol"], state)
        if existing_symbol_position:
            raise ValueError(
                f"{record['symbol']} already has an open user-confirmed position "
                f"({existing_symbol_position.get('position_id')}); only one active position per symbol is allowed"
            )
        state["positions"][record["position_id"]] = record
        _save_runtime_state()
    print(f"POSITION MONITOR: registered user-confirmed {record['side']} {record['symbol']} ({record['position_id']})")
    return dict(record)


def close_confirmed_position(
    position_id: str,
    reason: str = "USER_CONFIRMED_CLOSED",
    *,
    exit_price: Optional[float] = None,
    realized_pnl: Optional[float] = None,
    fees_paid: Optional[float] = None,
    slippage_paid: Optional[float] = None,
) -> dict:
    """Record a user-confirmed manual close and any explicitly reported outcome data."""
    exit_value = safe_float(exit_price) if exit_price is not None else None
    realized_value = safe_float(realized_pnl) if realized_pnl is not None else None
    fees_value = safe_float(fees_paid) if fees_paid is not None else None
    slippage_value = safe_float(slippage_paid) if slippage_paid is not None else None
    if exit_price is not None and (exit_value is None or exit_value <= 0):
        raise ValueError("exit_price must be a finite positive number")
    if realized_pnl is not None and realized_value is None:
        raise ValueError("realized_pnl must be finite")
    if fees_paid is not None and (fees_value is None or fees_value < 0):
        raise ValueError("fees_paid must be finite and non-negative")
    if slippage_paid is not None and (slippage_value is None or slippage_value < 0):
        raise ValueError("slippage_paid must be finite and non-negative")
    state = _load_runtime_state()
    with RUNTIME_STATE_LOCK:
        record = state["positions"].get(str(position_id))
        if not isinstance(record, dict):
            raise KeyError(f"Unknown position_id: {position_id}")
        if record.get("confirmed_by_user") is not True:
            raise ValueError("Only a position explicitly confirmed by the user can be closed in runtime state")
        if record.get("status") == "CLOSED":
            # Idempotent replay: Telegram may retry an inbound /close update if
            # its durable acknowledgement was interrupted after the state commit.
            if record.get("close_reason") == str(reason)[:300]:
                return dict(record)
            raise ValueError("Position is already CLOSED with a different recorded reason")
        if record.get("status") != "OPEN":
            raise ValueError(f"Position is not OPEN (current status: {record.get('status')})")
        record["status"] = "CLOSED"
        state.setdefault("pending_reversal_scans", {}).pop(str(position_id), None)
        closed_at = utc_now()
        record["closed_at"] = closed_at
        record["close_reason"] = str(reason)[:300]
        record["last_observed_unrealized_pnl_pct_at_close"] = safe_float(record.get("unrealized_pnl_pct"))
        record["user_reported_exit_price"] = exit_value
        record["realized_pnl"] = realized_value
        record["fees_paid"] = fees_value
        record["slippage_paid"] = slippage_value
        record["realized_pnl_status"] = (
            "USER_REPORTED" if realized_value is not None
            else "EXIT_PRICE_REPORTED_PNL_UNKNOWN" if exit_value is not None
            else "UNKNOWN_MANUAL_CLOSE_PRICE_NOT_REPORTED"
        )
        record["updated_at"] = closed_at
        duration_seconds = None
        try:
            opened = datetime.fromisoformat(str(record.get("opened_at")).replace("Z", "+00:00"))
            closed = datetime.fromisoformat(closed_at.replace("Z", "+00:00"))
            if opened.tzinfo is None:
                opened = opened.replace(tzinfo=timezone.utc)
            if closed.tzinfo is None:
                closed = closed.replace(tzinfo=timezone.utc)
            duration_seconds = max(0.0, (closed - opened).total_seconds())
        except (TypeError, ValueError, OverflowError):
            duration_seconds = None
        linked_scenario = state["scenarios"].get(record.get("scenario_id")) if record.get("scenario_id") else None
        if isinstance(linked_scenario, dict):
            linked_scenario["lifecycle_status"] = "POSITION_CLOSED"
            linked_scenario["updated_at"] = closed_at
            performance = linked_scenario.setdefault("signal_performance", {})
            if isinstance(performance, dict):
                performance.update({
                    "outcome_status": "MANUAL_CLOSE",
                    "outcome_recorded_at": closed_at,
                    "time_to_outcome_seconds": duration_seconds,
                    "close_reason": str(reason)[:300],
                    "exit_price": exit_value,
                    "realized_pnl": realized_value,
                    "realized_pnl_status": record["realized_pnl_status"],
                    "fees_paid": fees_value,
                    "slippage_paid": slippage_value,
                    "last_observed_unrealized_pnl_pct_at_close": record.get("last_observed_unrealized_pnl_pct_at_close"),
                })
                for metric in (
                    "max_favorable_excursion_pct", "max_adverse_excursion_pct",
                    "max_favorable_excursion_r", "max_adverse_excursion_r",
                ):
                    performance[f"post_entry_{metric}"] = record.get(metric)
        _save_runtime_state()
        result = dict(record)
    event_key = f"position:{position_id}:event:POSITION_CLOSED"
    _queue_telegram_operational_event("POSITION", "POSITION_CLOSED", {
        "position_id": str(position_id), "symbol": result.get("symbol"),
        "direction": result.get("side"), "user_confirmed_open": True,
        "event_id": event_key, "occurred_at": utc_now(),
        "current_price": result.get("current_mark_price"),
        "entry_price": result.get("entry_price"),
        "exit_price": result.get("user_reported_exit_price"),
        "realized_pnl": result.get("realized_pnl"),
        "fees_paid": result.get("fees_paid"),
        "slippage_paid": result.get("slippage_paid"),
        "realized_pnl_status": result.get("realized_pnl_status"),
        "stop_loss": result.get("stop_loss"),
        "take_profit_1": result.get("take_profit_1"),
        "take_profit_2": result.get("take_profit_2"),
        "take_profit_3": result.get("take_profit_3"),
        "quantity": result.get("quantity"), "status": "CLOSED",
        "reason": result.get("close_reason"),
        "details": "Position closure was confirmed by the user; no exchange order was placed.",
    }, event_key)
    return result


def stop_position_monitoring(position_id: str, reason: str = "USER_REQUESTED_MONITORING_STOP") -> dict:
    """Stop analytical monitoring only; do not mark the exchange position closed."""
    identity = str(position_id or "").strip()
    state = _load_runtime_state()
    # Use the same submission lock as the monitor so that, once this function
    # returns, no later alert for this position can be queued.
    with _POSITION_MONITOR_ALERT_SUBMIT_LOCK:
        with RUNTIME_STATE_LOCK:
            record = state["positions"].get(identity)
            if not isinstance(record, dict):
                raise KeyError(f"Unknown position_id: {identity}")
            if record.get("confirmed_by_user") is not True:
                raise ValueError("Only a user-confirmed position can have monitoring stopped")
            if record.get("status") != "OPEN":
                raise ValueError(f"Position is not OPEN (current status: {record.get('status')})")
            if record.get("monitoring_enabled") is False:
                return dict(record)
            record["monitoring_enabled"] = False
            record["monitoring_stopped_at"] = utc_now()
            record["monitoring_stop_reason"] = str(reason)[:300]
            record["updated_at"] = utc_now()
            state.setdefault("pending_reversal_scans", {}).pop(identity, None)
            _save_runtime_state()
            return dict(record)


def resume_position_monitoring(position_id: str, reason: str = "USER_REQUESTED_MONITORING_RESUME") -> dict:
    """Resume analytical monitoring for an open, user-confirmed position only."""
    identity = str(position_id or "").strip()
    state = _load_runtime_state()
    with _POSITION_MONITOR_ALERT_SUBMIT_LOCK:
        with RUNTIME_STATE_LOCK:
            record = state["positions"].get(identity)
            if not isinstance(record, dict):
                raise KeyError(f"Unknown position_id: {identity}")
            if record.get("confirmed_by_user") is not True:
                raise ValueError("Only a user-confirmed position can have monitoring resumed")
            if record.get("status") != "OPEN":
                raise ValueError(f"Position is not OPEN (current status: {record.get('status')})")
            if record.get("monitoring_enabled", True) is not False:
                return dict(record)
            cache_key = f"{record.get('symbol')}:{record.get('side')}"
            # Clear stale assessment before re-enabling the record so the next
            # monitor cycle must obtain a fresh public-market snapshot.
            with _POSITION_TECHNICAL_CACHE_LOCK:
                _POSITION_TECHNICAL_CACHE.pop(cache_key, None)
            record["monitoring_enabled"] = True
            record["monitoring_resumed_at"] = utc_now()
            record["monitoring_resume_reason"] = str(reason)[:300]
            record["monitoring_stopped_at"] = None
            record["monitoring_stop_reason"] = None
            record["updated_at"] = utc_now()
            _save_runtime_state()
            return dict(record)


def get_confirmed_positions(include_closed: bool = False) -> list[dict]:
    state = _load_runtime_state()
    with RUNTIME_STATE_LOCK:
        records = [dict(item) for item in state["positions"].values() if isinstance(item, dict)]
    if include_closed:
        return records
    return [item for item in records if item.get("status") == "OPEN"
            and item.get("confirmed_by_user") is True
            and item.get("monitoring_enabled", True) is not False]


def _open_confirmed_position_symbols(state: Optional[dict] = None) -> set[str]:
    """Symbols with a user-confirmed OPEN position; monitoring toggle does not unlock scanning."""
    snapshot = state if isinstance(state, dict) else _load_runtime_state()
    positions = snapshot.get("positions", {}) if isinstance(snapshot, dict) else {}
    if not isinstance(positions, dict):
        return set()
    return {
        str(item.get("symbol") or "").strip().upper()
        for item in positions.values()
        if isinstance(item, dict)
        and item.get("status") == "OPEN"
        and item.get("confirmed_by_user") is True
        and re.fullmatch(r"[A-Z0-9]{2,26}USDT", str(item.get("symbol") or "").strip().upper())
    }


def _find_open_confirmed_position(symbol: str, state: Optional[dict] = None) -> Optional[dict]:
    """Return an existing open user-confirmed position for this symbol, if any."""
    wanted = str(symbol or "").strip().upper()
    snapshot = state if isinstance(state, dict) else _load_runtime_state()
    positions = snapshot.get("positions", {}) if isinstance(snapshot, dict) else {}
    if not isinstance(positions, dict):
        return None
    for item in positions.values():
        if (isinstance(item, dict)
                and str(item.get("symbol") or "").strip().upper() == wanted
                and item.get("status") == "OPEN"
                and item.get("confirmed_by_user") is True):
            return dict(item)
    return None


def _post_entry_primary_confirmation_frames(collected: dict, opened_at: Any) -> list[str]:
    """Return only 5m/15m candles that began after the actual fill.

    A candle that began before the fill can contain mostly pre-entry evidence,
    even if it closes after the position was opened. It cannot confirm a
    reversal of this position.
    """
    opened_epoch = _candle_timestamp_seconds(opened_at)
    if opened_epoch is None or not isinstance(collected, dict):
        return []
    ready = []
    for timeframe in ("5", "15"):
        frame = collected.get(timeframe)
        if not isinstance(frame, dict):
            continue
        candle_epoch = _candle_timestamp_seconds(frame.get("last_closed_candle_timestamp"))
        if candle_epoch is not None and candle_epoch >= opened_epoch:
            ready.append(timeframe)
    return ready


def _queue_reversal_scan_for_position(position: dict) -> dict:
    """Queue one opposite-direction scan, tied to a confirmed open position."""
    if not isinstance(position, dict) or position.get("confirmed_by_user") is not True:
        return {"queued": False, "reason": "POSITION_NOT_USER_CONFIRMED"}
    if position.get("status") != "OPEN" or position.get("monitoring_enabled", True) is False:
        return {"queued": False, "reason": "POSITION_NOT_ACTIVE"}
    position_id = str(position.get("position_id") or "").strip()
    symbol = str(position.get("symbol") or "").strip().upper()
    side = str(position.get("side") or "").strip().upper()
    if not position_id or not symbol or side not in ("LONG", "SHORT"):
        return {"queued": False, "reason": "INVALID_POSITION_IDENTITY"}
    expected = "SHORT" if side == "LONG" else "LONG"
    state = _load_runtime_state()
    with RUNTIME_STATE_LOCK:
        live = state.get("positions", {}).get(position_id)
        if (not isinstance(live, dict) or live.get("status") != "OPEN"
                or live.get("confirmed_by_user") is not True):
            return {"queued": False, "reason": "POSITION_NO_LONGER_OPEN"}
        if live.get("reversal_scenario_id"):
            return {"queued": False, "reason": "REVERSAL_SCENARIO_ALREADY_ISSUED"}
        pending = state.setdefault("pending_reversal_scans", {})
        existing = pending.get(position_id)
        if isinstance(existing, dict) and existing.get("expected_direction") == expected:
            return {"queued": True, "reason": "ALREADY_PENDING",
                    "symbol": symbol, "position_id": position_id,
                    "expected_direction": expected}
        pending[position_id] = {
            "position_id": position_id, "symbol": symbol,
            "expected_direction": expected, "created_at": utc_now(),
            "reason": "CONFIRMED_OPPOSITE_POSITION_THESIS",
        }
        _save_runtime_state()
    return {"queued": True, "reason": "CONFIRMED_OPPOSITE_THESIS",
            "symbol": symbol, "position_id": position_id,
            "expected_direction": expected}


def _decision_family_map_with_diagnostics(decision: dict) -> dict:
    """Return directional family votes plus explicit neutral available participation."""
    if not isinstance(decision, dict):
        return {}
    raw_families = decision.get("family_directions")
    family_map = dict(raw_families) if isinstance(raw_families, dict) else {}
    participation = decision.get("participation_diagnostics")
    if (
        "participation" not in family_map
        and isinstance(participation, dict)
        and participation.get("status") == "AVAILABLE_NEUTRAL"
        and participation.get("direction") == "NEUTRAL"
    ):
        family_map["participation"] = "NEUTRAL"
    return family_map


def _evaluate_mtf_family_consensus(frame_reports: dict) -> dict[str, Any]:
    """Strict 4h -> 2h -> 1h -> 30m -> 15m -> 5m admission hierarchy.

    All six decision frames must be present and valid. 5m/15m establish the
    working scalp direction and five-family vote; 30m supplies local structure
    and reversal control; 1h/2h/4h are mandatory regime/risk gates. Strong
    opposing 30m/senior structure or an opposing senior majority blocks unless
    the documented confirmed structural-reversal exception is met. 1m is
    handled only by the separate pullback-entry lifecycle and never votes on
    global direction; 1d is background only. No candle-close timer is implied.
    """
    weights = {1: 0.0, 5: 1.50, 15: 1.35, 30: 0.65, 60: 0.35, 120: 0.20, 240: 0.15, 1440: 0.0}
    family_keys = ("trend", "momentum", "volatility_location", "market_structure", "participation")
    usable = {}
    for raw_tf, item in (frame_reports or {}).items():
        try:
            tf = int(raw_tf)
        except (TypeError, ValueError):
            tf = 1440 if str(raw_tf).upper() in {"D", "1D", "1440"} else None
        if tf not in weights or not isinstance(item, dict):
            continue
        decision = item.get("decisions_report") if isinstance(item.get("decisions_report"), dict) else {}
        long_score, short_score = safe_float(decision.get("score_long")), safe_float(decision.get("score_short"))
        family_map = decision.get("family_directions") if isinstance(decision.get("family_directions"), dict) else {}
        if long_score is None or short_score is None or not family_map:
            continue
        if decision.get("status") in {"INVALID_INPUT", "INVALID_CONFIGURATION", "STALE_DATA", "INSUFFICIENT_DATA", "INVALID_REPORT_STATE"}:
            continue
        usable[tf] = {"item": item, "decision": decision, "long": long_score, "short": short_score,
                      "direction": ("LONG" if long_score-short_score >= MIN_DIRECTIONAL_SCORE_MARGIN
                      else "SHORT" if short_score-long_score >= MIN_DIRECTIONAL_SCORE_MARGIN else "NEUTRAL")}
    required_mtf_frames = set(_MTF_REQUIRED_TIMEFRAMES)
    required_coverage = required_mtf_frames.issubset(usable)
    # Technical-family vote count is derived only from the primary scalp pair.
    # Senior/context frames cannot silently dilute the 5m+15m setup.
    family_tfs = {tf: usable[tf] for tf in (5, 15) if tf in usable}
    primary_tfs = {tf: usable[tf] for tf in (5, 15) if tf in usable}
    total_weight = sum(weights[tf] for tf in primary_tfs)
    long_score = sum(row["long"] * weights[tf] for tf, row in primary_tfs.items()) / total_weight if total_weight else 0.0
    short_score = sum(row["short"] * weights[tf] for tf, row in primary_tfs.items()) / total_weight if total_weight else 0.0
    total = long_score + short_score
    dominance = max(long_score, short_score) / total if total > 0 else 0.0
    family_aggregate = {}
    for family in family_keys:
        long_rows = [tf for tf, row in family_tfs.items() if row["decision"].get("family_directions", {}).get(family) == "LONG"]
        short_rows = [tf for tf, row in family_tfs.items() if row["decision"].get("family_directions", {}).get(family) == "SHORT"]
        long_weight = sum(weights[tf] for tf in long_rows)
        short_weight = sum(weights[tf] for tf in short_rows)
        winner = "LONG" if long_weight > short_weight else "SHORT" if short_weight > long_weight else "NEUTRAL"
        winning_rows = long_rows if winner == "LONG" else short_rows if winner == "SHORT" else []
        # A family contributes one vote when it has directional evidence on
        # either primary frame; do not require every family to duplicate a
        # same-side vote on both 5m and 15m. Overall frame direction still
        # requires 5m and 15m agreement.
        qualifying = len(winning_rows) >= 1
        family_aggregate[family] = {"direction": winner if qualifying else "NEUTRAL", "raw_direction": winner,
            "long_weight": round(long_weight, 4), "short_weight": round(short_weight, 4),
            "frames_with_evidence": len(long_rows) + len(short_rows), "winning_frames": sorted(winning_rows),
            "qualifying": qualifying}
    family_long_votes = sum(v["direction"] == "LONG" for v in family_aggregate.values())
    family_short_votes = sum(v["direction"] == "SHORT" for v in family_aggregate.values())
    weighted_side = ("LONG" if long_score-short_score >= MIN_DIRECTIONAL_SCORE_MARGIN and dominance >= DECISION_MIN_CONFIDENCE
                     else "SHORT" if short_score-long_score >= MIN_DIRECTIONAL_SCORE_MARGIN and dominance >= DECISION_MIN_CONFIDENCE
                     else "NEUTRAL")
    primary = {tf: usable[tf]["direction"] for tf in (5, 15) if tf in usable}
    primary_aligned = len(primary) == 2 and primary[5] in ("LONG", "SHORT") and primary[5] == primary[15]
    candidate = primary[5] if primary_aligned and weighted_side == primary[5] and (
        (primary[5] == "LONG" and family_long_votes >= DECISION_REQUIRED_VOTES) or
        (primary[5] == "SHORT" and family_short_votes >= DECISION_REQUIRED_VOTES)) else "NEUTRAL"
    opposite_side = "SHORT" if candidate == "LONG" else "LONG"
    primary_directions = {tf: usable.get(tf, {}).get("direction") for tf in (5, 15, 30)}
    execution_conflict = not primary_aligned or (candidate != "NEUTRAL" and weighted_side != candidate)
    # 30m can be neutral/opposite without veto. It blocks only when its opposing
    # structure family and at least four independent families show a clear break.
    frame30 = usable.get(30, {})
    map30 = frame30.get("decision", {}).get("family_directions", {}) if frame30 else {}
    frame30_structure = frame30.get("item", {}).get("market_structure") if frame30 else {}
    frame30_event = str((frame30_structure or {}).get("event") or "").upper()
    opposing_structure_events = (
        {"BOS_BEARISH", "MSS_BEARISH", "CHOCH_BEARISH"}
        if candidate == "LONG" else {"BOS_BULLISH", "MSS_BULLISH", "CHOCH_BULLISH"}
    )
    strong_30m_conflict = candidate != "NEUTRAL" and (
        # A confirmed opposing BOS/MSS/CHoCH is structural evidence by itself;
        # indicator alignment cannot neutralize a broken 30m structure.
        frame30_event in opposing_structure_events
        or (
            frame30.get("direction") == opposite_side
            and map30.get("market_structure") == opposite_side
            and sum(map30.get(name) == opposite_side for name in family_keys) >= 4
        )
    )
    opposite_choch_event = "CHOCH_BEARISH" if candidate == "LONG" else "CHOCH_BULLISH"
    primary_opposite_choch_frames = [tf for tf in (5, 15) if tf in usable and
        (usable[tf]["item"].get("market_structure") or {}).get("event") == opposite_choch_event]
    higher_opposite_choch_frames = [tf for tf in (30, 60, 120, 240) if tf in usable and
        (usable[tf]["item"].get("market_structure") or {}).get("event") == opposite_choch_event]
    opposite_choch_frames = sorted(primary_opposite_choch_frames + higher_opposite_choch_frames)
    # A 30m CHoCH alone is context; only the full strong-structure test above vetoes.
    opposite_choch_block = candidate != "NEUTRAL" and len(primary_opposite_choch_frames) == 2
    higher = {tf: usable[tf]["direction"] for tf in (60, 120, 240) if tf in usable}
    higher_counts = {side: sum(value == side for value in higher.values()) for side in ("LONG", "SHORT")}
    higher_side = "LONG" if higher_counts["LONG"] >= 2 else "SHORT" if higher_counts["SHORT"] >= 2 else "NEUTRAL"
    senior_support_frames = [tf for tf in (60, 120, 240) if tf in usable and usable[tf]["direction"] == candidate]
    higher_opposing_frames = [tf for tf in (60, 120, 240) if tf in usable and candidate != "NEUTRAL" and usable[tf]["direction"] == opposite_side]
    # Senior support is optional. A single directional disagreement alone
    # remains context, but a strong opposing senior structure is a hard veto:
    # opposing frame direction + opposing STRUCTURE family + >=4/5 opposing
    # technical families. Two or more opposing available senior frames are
    # also a hard veto. 1m never votes in this decision.
    higher_support = candidate != "NEUTRAL" and bool(senior_support_frames)
    higher_majority_opposition = candidate != "NEUTRAL" and len(higher_opposing_frames) >= 2
    strong_senior_conflict_frames = []
    for tf in (60, 120, 240):
        row = usable.get(tf)
        if not row or candidate == "NEUTRAL":
            continue
        senior_families = row.get("decision", {}).get("family_directions", {})
        opposing_family_count = sum(senior_families.get(name) == opposite_side for name in family_keys)
        senior_structure = row.get("item", {}).get("market_structure")
        senior_event = str((senior_structure or {}).get("event") or "").upper() if isinstance(senior_structure, dict) else ""
        opposing_events = (
            {"BOS_BEARISH", "MSS_BEARISH", "CHOCH_BEARISH"}
            if candidate == "LONG" else {"BOS_BULLISH", "MSS_BULLISH", "CHOCH_BULLISH"}
        )
        # A confirmed opposing structure break on 4h/2h/1h is itself a
        # material conflict; do not require four extra indicator-family votes
        # to acknowledge a BOS/MSS/CHoCH already confirmed by structure.
        if (senior_event in opposing_events
                or (row.get("direction") == opposite_side
                    and senior_families.get("market_structure") == opposite_side
                    and opposing_family_count >= 4)):
            strong_senior_conflict_frames.append(tf)
    strong_senior_structure_conflict = bool(strong_senior_conflict_frames)
    candidate_choch_event = "CHOCH_BULLISH" if candidate == "LONG" else "CHOCH_BEARISH"
    primary_structure_aligned = all(
        usable.get(tf, {}).get("item", {}).get("decisions_report", {}).get("family_directions", {}).get("market_structure") == candidate
        for tf in (5, 15)
    )
    reversal_30m = (
        30 in usable
        and (usable[30]["item"].get("market_structure") or {}).get("event") == candidate_choch_event
    )
    senior_reversal = any(
        tf in usable and (usable[tf]["item"].get("market_structure") or {}).get("event") == candidate_choch_event
        for tf in (60, 120, 240)
    )
    confirmed_senior_reversal = bool(primary_structure_aligned and reversal_30m and senior_reversal)
    hard_higher_conflict = bool(
        (higher_majority_opposition or strong_senior_structure_conflict)
        and not confirmed_senior_reversal
    )
    context_opposite_frames = [tf for tf, row in usable.items() if tf in (30, 60, 120, 240) and row["direction"] == opposite_side]
    context_disagrees = candidate != "NEUTRAL" and bool(context_opposite_frames or opposite_choch_frames)
    context_conflict = execution_conflict or strong_30m_conflict or opposite_choch_block or hard_higher_conflict
    if (not required_coverage or not primary_aligned or candidate == "NEUTRAL"
            or strong_30m_conflict or opposite_choch_block or hard_higher_conflict):
        direction = "NEUTRAL"
    else:
        direction = candidate
    frame_directions = {tf: row["direction"] for tf, row in family_tfs.items()}
    return {"direction": direction, "candidate": candidate, "coverage": len(usable),
        "required_coverage": required_coverage, "required_timeframes": sorted(required_mtf_frames),
        "missing_required_timeframes": sorted(required_mtf_frames - set(usable)),
        "daily_context_available": 1440 in usable, "timing_frame_direction": usable.get(1, {}).get("direction"),
        "daily_context_direction": usable.get(1440, {}).get("direction"), "directional_frames": sorted(family_tfs),
        "complete": required_coverage, "family_aggregate": family_aggregate,
        "family_long_votes": family_long_votes, "family_short_votes": family_short_votes,
        "weighted_score_long": round(long_score, 6), "weighted_score_short": round(short_score, 6),
        "dominance": round(dominance, 8), "higher_context": higher, "higher_context_side": higher_side,
        "higher_context_counts": higher_counts, "senior_coverage": bool(higher), "senior_support_frames": senior_support_frames,
        "higher_support_frames": senior_support_frames, "context_support_frames": senior_support_frames,
        "higher_majority_opposition": higher_majority_opposition, "higher_opposing_frames": higher_opposing_frames,
        "strong_senior_conflict_frames": strong_senior_conflict_frames,
        "strong_senior_structure_conflict": strong_senior_structure_conflict,
        "hard_higher_conflict": hard_higher_conflict, "confirmed_senior_reversal": confirmed_senior_reversal,
        "higher_support": higher_support,
        "primary_directions": primary_directions, "execution_conflict": execution_conflict,
        "opposite_choch_frames": opposite_choch_frames, "primary_opposite_choch_frames": primary_opposite_choch_frames,
        "higher_opposite_choch_frames": higher_opposite_choch_frames, "opposite_choch_block": opposite_choch_block,
        "strong_30m_conflict": strong_30m_conflict, "context_opposite_frames": context_opposite_frames,
        "context_disagrees": context_disagrees, "context_conflict": context_conflict,
        "family_directions": {name: data["direction"] for name, data in family_aggregate.items()},
        "frame_directions": frame_directions, "status": "ALIGNED" if direction != "NEUTRAL" else "CONFLICT"}

def _decision_frame_evidence(decision: dict) -> tuple[float, float, str]:
    """Return raw per-frame DECISIONS evidence for the shared MTF evaluator.

    The unified five-family approval threshold is intentionally NOT applied
    here: it is applied once after cross-timeframe family aggregation.
    1m is timing-only; 30m/1h/2h/4h are directional/structure inputs; 1d is context-only.
    """
    if not isinstance(decision, dict):
        return 0.0, 0.0, "NEUTRAL"
    invalid_states = {"INVALID_INPUT", "INVALID_CONFIGURATION", "STALE_DATA",
                      "INSUFFICIENT_DATA", "INVALID_REPORT_STATE"}
    if decision.get("status") in invalid_states:
        return 0.0, 0.0, "NEUTRAL"
    family_directions = decision.get("family_directions")
    if not isinstance(family_directions, dict) or not family_directions:
        return 0.0, 0.0, "NEUTRAL"
    long_score = safe_float(decision.get("score_long"), 0.0) or 0.0
    short_score = safe_float(decision.get("score_short"), 0.0) or 0.0
    difference = long_score - short_score
    direction = ("LONG" if difference >= MIN_DIRECTIONAL_SCORE_MARGIN else
                 "SHORT" if difference <= -MIN_DIRECTIONAL_SCORE_MARGIN else "NEUTRAL")
    return long_score, short_score, direction


def _assess_position_technical_state(symbol: str, side: str, opened_at: Any = None) -> dict[str, Any]:
    """Refresh the confirmed position thesis from every configured timeframe.

    This is a read-only public-market assessment. It does not submit orders,
    reverse positions, or infer user-selected size/leverage.
    """
    now_mono = time.monotonic()
    cache_key = f"{symbol}:{side}:{str(opened_at or '').strip()}"
    with _POSITION_TECHNICAL_CACHE_LOCK:
        cached = _POSITION_TECHNICAL_CACHE.get(cache_key)
        if isinstance(cached, dict) and now_mono - cached.get("cached_at", 0.0) < _POSITION_TECHNICAL_REFRESH_SECONDS:
            return copy.deepcopy(cached.get("assessment", {}))

    collected: dict[str, dict] = {}
    failures: dict[str, str] = {}
    try:
        trade_flow_snapshot = get_recent_public_trades(symbol)
    except Exception as flow_exc:
        trade_flow_snapshot = {"symbol": symbol, "trades": [], "server_time_ms": int(time.time() * 1000),
                               "error": f"{type(flow_exc).__name__}: {flow_exc}"}
    with ThreadPoolExecutor(max_workers=min(SCAN_CANDLE_WORKERS, len(ANALYSIS_TIMEFRAMES)),
                            thread_name_prefix=f"KRYPTOMAN-POSITION-{symbol}") as pool:
        futures = {tf: pool.submit(get_candles, symbol, tf) for tf in ANALYSIS_TIMEFRAMES}
        for tf in ANALYSIS_TIMEFRAMES:
            try:
                candles = futures[tf].result()
                interval = timeframe_seconds(tf)
                validation = validate_candles(candles, timeframe_seconds=interval,
                                              max_age_seconds=interval * 2.5)
                if (getattr(validation, "valid", False) is not True
                        or getattr(validation, "fresh", None) is not True
                        or getattr(validation, "ready_for_analysis", None) is not True):
                    raise RuntimeError("stale/invalid candle data")
                if tf == "D" and len(candles) < MIN_CANDLES_REQUIRED:
                    print(f"DAILY CONTEXT UNAVAILABLE | {symbol} | completed_candles={len(candles)} | required_for_EMA200={MIN_CANDLES_REQUIRED} | intraday_monitor_continues")
                    continue
                technical = analyze_market(candles, symbol, tf)
                technical["microstructure"] = microstructure_component.analyze_microstructure(
                    candles, trade_flow_snapshot.get("trades", []) if tf == "5" else [],
                    now_ms=trade_flow_snapshot.get("server_time_ms"),
                )
                technical["microstructure"]["trade_flow"]["collector_error"] = trade_flow_snapshot.get("error")
                technical["last_closed_candle_timestamp"] = candles[-1].get("timestamp") if candles else None
                # Position monitoring must use the same five-family DECISIONS
                # engine as the scanner. Do not revive the legacy raw +
                # supplemental score path (EMA/RSI/MACD/VWAP plus duplicate
                # indicator points) for open-position direction assessment.
                technical = _apply_decisions_preliminary(
                    technical, orderbook_report={}, blockchain_report={}, whale_report={}
                )
                decision = technical.get("decisions_report") if isinstance(technical.get("decisions_report"), dict) else {}
                # Scanner and position monitor must feed the SAME per-frame
                # scores/family map into the shared MTF evaluator. Do not apply
                # an isolated 4/5 gate here; that gate belongs after cross-TF
                # family aggregation in _evaluate_mtf_family_consensus().
                directional_long, directional_short, frame_direction = _decision_frame_evidence(decision)
                technical["direction"] = ("LONG BIAS" if frame_direction == "LONG" else
                                           "SHORT BIAS" if frame_direction == "SHORT" else "NEUTRAL")
                technical["position_monitor_decision_source"] = "DECISIONS_4.1.4_SHARED_MTF_FAMILY_EVALUATOR"
                collected[tf] = technical
            except Exception as exc:
                failures[timeframe_label(tf)] = f"{type(exc).__name__}: {exc}"[:180]

    shared_mtf = _evaluate_mtf_family_consensus(collected)
    post_entry_primary_frames = _post_entry_primary_confirmation_frames(collected, opened_at)
    post_entry_primary_ready = len(post_entry_primary_frames) == 2
    expected_side = side
    aligned = sum(1 for value in shared_mtf.get("frame_directions", {}).values() if value == expected_side)
    opposite = sum(1 for value in shared_mtf.get("frame_directions", {}).values() if value == ("SHORT" if side == "LONG" else "LONG"))
    neutral = sum(1 for value in shared_mtf.get("frame_directions", {}).values() if value == "NEUTRAL")
    higher_opposite = sum(1 for tf, value in shared_mtf.get("higher_context", {}).items()
                          if tf in (60, 120, 240, 1440)
                          and value == ("SHORT" if side == "LONG" else "LONG"))
    frame_rows = [(TIMEFRAME_MINUTES[tf], report.get("direction"), report) for tf, report in collected.items()]
    coverage = len(frame_rows)
    # Early reversal evidence is calculated only for a user-confirmed OPEN
    # position. 5m/15m are the primary pair; 1m may raise an EARLY warning only,
    # but cannot confirm or advance a reversal to DEVELOPING/CONFIRMED by itself.
    lower = {tf: item for tf, item in collected.items() if tf in ("1", "5", "15")}
    primary_lower = {tf: item for tf, item in lower.items() if tf in ("5", "15")}
    opposite_bias = "SHORT BIAS" if side == "LONG" else "LONG BIAS"
    opposite_lower = sum(1 for item in primary_lower.values() if item.get("direction") == opposite_bias)
    timing_opposite = bool(lower.get("1") and lower["1"].get("direction") == opposite_bias)
    momentum_opposite = any(
        ((safe_float(item.get("rsi14")) is not None and
          ((side == "LONG" and safe_float(item.get("rsi14")) <= 45.0) or
           (side == "SHORT" and safe_float(item.get("rsi14")) >= 55.0))) or
         (safe_float(item.get("macd_histogram")) is not None and
          ((side == "LONG" and safe_float(item.get("macd_histogram")) < 0) or
           (side == "SHORT" and safe_float(item.get("macd_histogram")) > 0))))
        for item in primary_lower.values()
    )
    supertrend_opposite = any(
        item.get("supertrend_direction") == ("SHORT" if side == "LONG" else "LONG")
        for item in primary_lower.values()
    )
    ema_opposite = any(
        (safe_float(item.get("ema20")) is not None and safe_float(item.get("ema50")) is not None and
         ((side == "LONG" and safe_float(item.get("ema20")) < safe_float(item.get("ema50"))) or
          (side == "SHORT" and safe_float(item.get("ema20")) > safe_float(item.get("ema50")))))
        for item in primary_lower.values()
    )
    five_minute = collected.get("5") if isinstance(collected.get("5"), dict) else {}
    five_minute_micro = five_minute.get("microstructure") if isinstance(five_minute.get("microstructure"), dict) else {}
    trade_flow = five_minute_micro.get("trade_flow") if isinstance(five_minute_micro.get("trade_flow"), dict) else {}
    flow_delta = safe_float(trade_flow.get("volume_delta_pct")) if trade_flow.get("status") == "READY" else None
    flow_direction = str(trade_flow.get("direction") or "NEUTRAL").upper() if trade_flow.get("status") == "READY" else "UNAVAILABLE"
    flow_opposite = (flow_direction == ("SHORT" if side == "LONG" else "LONG")
                     and flow_delta is not None and abs(flow_delta) >= 0.10)
    opposite_choch_event = "CHOCH_BEARISH" if side == "LONG" else "CHOCH_BULLISH"
    opposite_choch_frames = [
        tf for tf in ("5", "15", "30", "60", "120", "240")
        if isinstance(collected.get(tf), dict)
        and str((collected[tf].get("market_structure") or {}).get("event") or "").upper() == opposite_choch_event
    ]
    structure_opposite = bool(opposite_choch_frames)
    evidence_families = sum((momentum_opposite, supertrend_opposite, ema_opposite,
                             flow_opposite, structure_opposite))
    primary_coverage = len(primary_lower)
    # Never warn immediately from pre-entry candles or a lone 1m/flow/CHoCH event.
    # Both primary frames must contain candles that closed after the user's actual fill.
    early_warning = (
        post_entry_primary_ready
        and opposite_lower >= 1
        and evidence_families >= 1
    )
    developing_warning = (
        post_entry_primary_ready
        and (
            (opposite_lower == 2 and evidence_families >= 2)
            or (opposite_lower >= 1 and flow_opposite and structure_opposite)
        )
    )
    candle_snapshot = {tf: (collected.get(tf, {}).get("last_closed_candle_timestamp")) for tf in ("1", "5", "15")}
    # Position reversal stages advance on primary 5m/15m closes only.
    # A fresh 1m candle cannot clear or advance the position thesis by itself.
    snapshot_key = "|".join(f"{tf}:{candle_snapshot.get(tf) or 'NA'}" for tf in ("5", "15"))
    early_evidence = []
    if not post_entry_primary_ready:
        early_evidence.append("ожидание закрытия новых 5m и 15m свечей после фактического входа; старые признаки не считаются разворотом позиции")
    if shared_mtf.get("opposite_choch_block"):
        early_evidence.append("противоположный CHoCH блокирует новый сценарий на обязательном intraday/старшем таймфрейме")
    if shared_mtf.get("opposite_choch_frames"):
        frames_text = ", ".join(timeframe_label_from_minutes(tf) for tf in shared_mtf["opposite_choch_frames"])
        early_evidence.append(f"противоположный CHoCH блокирует новый сценарий на {frames_text}; требуется ручная оценка позиции")
    if opposite_lower: early_evidence.append(f"противоположное направление на 5m/15m: {opposite_lower}")
    if timing_opposite: early_evidence.append("1m показывает противоположное направление: раннее предупреждение, не подтверждённый разворот и не команда закрыть позицию")
    if momentum_opposite: early_evidence.append("RSI/MACD направлены против позиции")
    if supertrend_opposite: early_evidence.append("Supertrend против позиции")
    if ema_opposite: early_evidence.append("EMA20/EMA50 против позиции")
    if flow_opposite:
        early_evidence.append(f"агрессивный поток сделок направлен против позиции (volume delta {flow_delta * 100.0:+.1f}%)")
    if structure_opposite:
        structure_frames_text = ", ".join(timeframe_label(tf) for tf in opposite_choch_frames)
        early_evidence.append(f"обнаружен противоположный CHoCH на {structure_frames_text}")
    if not post_entry_primary_ready:
        state = "POST_ENTRY_CONFIRMATION_PENDING"
    elif not shared_mtf.get("complete"):
        state = "DATA_UNAVAILABLE"
    elif shared_mtf.get("direction") == ("SHORT" if side == "LONG" else "LONG"):
        state = "OPPOSITE_CONFIRMED"
    elif shared_mtf.get("direction") == side:
        state = "THESIS_INTACT"
    else:
        state = "MARKET_UNCLEAR"
    atr5m_ratio = safe_float(five_minute.get("atr_pct"))
    atr5m_pct = atr5m_ratio * 100.0 if atr5m_ratio is not None and atr5m_ratio > 0 else None
    five_minute_structure = five_minute.get("market_structure") if isinstance(five_minute.get("market_structure"), dict) else {}
    market_structure_5m_event = str(five_minute_structure.get("event") or "NONE").upper()
    volume_ratio_5m = safe_float(five_minute.get("volume_ratio"))
    assessment = {
        "state": state, "coverage": coverage,
        "atr_pct_5m": atr5m_pct,
        "market_structure_5m_event": market_structure_5m_event,
        "volume_ratio_5m": volume_ratio_5m,
        "trade_flow_status_5m": trade_flow.get("status", "UNAVAILABLE"),
        "trade_flow_direction_5m": flow_direction,
        "trade_flow_delta_pct_5m": flow_delta,
        "opposite_flow_5m": flow_opposite,
        "opposite_choch_frames": opposite_choch_frames,
        "profit_protection_threat": bool(early_warning or developing_warning or structure_opposite or flow_opposite),
        "required_coverage": sum(1 for tf in collected if tf in {"5", "15"}),
        "expected_timeframes": len(_MTF_REQUIRED_TIMEFRAMES),
        "configured_timeframes": len(ANALYSIS_TIMEFRAMES),
        "daily_context_available": "D" in collected,
        "early_reversal_warning": bool(early_warning),
        "early_reversal_developing": bool(developing_warning),
        "post_entry_primary_frames": list(post_entry_primary_frames),
        "post_entry_confirmation_ready": post_entry_primary_ready,
        "early_reversal_evidence": early_evidence,
        "early_opposite_lower_timeframes": opposite_lower,
        "early_primary_coverage": primary_coverage,
        "early_timing_1m_opposite": timing_opposite,
        "early_evidence_families": evidence_families,
        "candle_snapshot_key": snapshot_key,
        "aligned_timeframes": aligned, "opposite_timeframes": opposite,
        "neutral_timeframes": neutral, "higher_timeframe_opposition": higher_opposite,
        "shared_mtf_consensus": shared_mtf,
        "frames": {timeframe_label_from_minutes(minutes): direction
                   for minutes, direction, _ in frame_rows},
        "failures": failures, "updated_at": utc_now(),
        "interpretation": {
            "THESIS_INTACT": "Исходная техническая гипотеза сохраняется.",
            "POST_ENTRY_CONFIRMATION_PENDING": "После фактического входа ещё не закрылись новые основные 5m/15m свечи; разворот пока не подтверждается и старые свечи не учитываются.",
            "OPPOSITE_CONFIRMED": "Подтверждён противоположный технический сценарий на нескольких таймфреймах.",
            "MARKET_UNCLEAR": "Рынок противоречивый: подтверждения исходной гипотезы ослабли.",
            "DATA_UNAVAILABLE": "Недостаточно свежих таймфреймов для надёжной оценки позиции.",
        }[state],
    }
    with _POSITION_TECHNICAL_CACHE_LOCK:
        _POSITION_TECHNICAL_CACHE[cache_key] = {"cached_at": time.monotonic(), "assessment": copy.deepcopy(assessment)}
    return assessment


def _advance_position_reversal_state(previous: dict, assessment: dict) -> tuple[dict, list[str]]:
    """Advance position reversal only on a fresh post-entry 5m/15m candle pair."""
    reversal = dict(previous) if isinstance(previous, dict) else {}
    snapshot_key = str(assessment.get("candle_snapshot_key") or "")
    previous_snapshot = str(reversal.get("last_snapshot_key") or "")
    new_snapshot = bool(snapshot_key and snapshot_key != previous_snapshot)
    post_entry_ready = assessment.get("post_entry_confirmation_ready") is True
    opposite_primary = int(assessment.get("early_opposite_lower_timeframes", 0) or 0)
    evidence_families = int(assessment.get("early_evidence_families", 0) or 0)
    # A market-wide 1m observation is not a position reversal. Position warnings
    # require post-fill primary candles and independently corroborating evidence.
    warning_now = (
        new_snapshot and post_entry_ready
        and assessment.get("early_reversal_warning") is True
        and opposite_primary >= 1 and evidence_families >= 1
    )
    confirmed_now = (
        new_snapshot and post_entry_ready
        and assessment.get("state") == "OPPOSITE_CONFIRMED"
    )
    prior_stage = str(reversal.get("stage") or "IDLE")
    next_stage = prior_stage
    if confirmed_now:
        next_stage = "CONFIRMED"
    elif warning_now:
        next_stage = "DEVELOPING" if assessment.get("early_reversal_developing") is True else "EARLY"
    elif prior_stage in ("EARLY", "DEVELOPING") and new_snapshot:
        clears = int(reversal.get("clear_count", 0) or 0) + 1
        reversal["clear_count"] = clears
        next_stage = "CANCELLED" if clears >= 2 else prior_stage
    if warning_now or confirmed_now:
        reversal["clear_count"] = 0
    if new_snapshot:
        reversal["last_snapshot_key"] = snapshot_key
    events = []
    if next_stage != prior_stage:
        reversal["stage"] = next_stage
        reversal["updated_at"] = utc_now()
        if next_stage in ("EARLY", "DEVELOPING", "CONFIRMED"):
            reversal["last_evidence"] = list(assessment.get("early_reversal_evidence") or [])
        if next_stage == "EARLY":
            events.append("EARLY_REVERSAL_WARNING")
        elif next_stage in ("DEVELOPING", "CONFIRMED"):
            events.append("REVERSAL_WARNING")
        elif next_stage == "CANCELLED":
            events.append("EXIT_WARNING")
    return reversal, events


def _update_profit_protection_state(position: dict, current_r: Optional[float],
                                      current_net_pct: Optional[float] = None,
                                      initial_risk_pct: Optional[float] = None,
                                      atr_pct_5m: Optional[float] = None,
                                      current_price_move_pct: Optional[float] = None,
                                      current_price: Optional[float] = None,
                                      threat_confirmed: bool = False) -> dict:
    """Track peak favorable price, peak R and net-price PnL.

    A giveback alert requires a favorable move of about +2%, positive current
    net PnL, a material retracement and an independently detected technical
    threat. It is advisory only; no stop modification or order execution.
    """
    if not isinstance(position, dict):
        return {"warning": False, "peak_r": None, "current_r": current_r, "giveback_r": None}
    prior_peak = safe_float(position.get("peak_r_multiple"))
    peak = prior_peak
    giveback = None
    if current_r is not None and valid_number(current_r):
        peak = max(prior_peak if prior_peak is not None else current_r, current_r)
        position["peak_r_multiple"] = peak
        position["peak_r_updated_at"] = utc_now() if prior_peak is None or peak > prior_peak else position.get("peak_r_updated_at")
        giveback = peak - current_r

    entry_price = safe_float(position.get("entry_price"))
    current_price_value = safe_float(current_price)
    prior_favorable_price = safe_float(position.get("peak_favorable_price"))
    favorable_price = prior_favorable_price
    if current_price_value is not None and current_price_value > 0:
        side = str(position.get("side") or "").upper()
        baseline = prior_favorable_price if prior_favorable_price is not None else entry_price
        if baseline is None:
            baseline = current_price_value
        if side == "LONG":
            favorable_price = max(baseline, current_price_value)
        elif side == "SHORT":
            favorable_price = min(baseline, current_price_value)
        else:
            favorable_price = current_price_value
        position["peak_favorable_price"] = favorable_price

    prior_net_peak = safe_float(position.get("peak_net_pnl_pct"))
    net_peak = prior_net_peak
    net_giveback = None
    price_move = (current_price_move_pct if current_price_move_pct is not None
                  else current_net_pct)
    prior_price_peak = safe_float(position.get("peak_price_move_pct"))
    price_peak = prior_price_peak
    if price_move is not None and valid_number(price_move):
        price_peak = max(prior_price_peak if prior_price_peak is not None else price_move, price_move)
        position["peak_price_move_pct"] = price_peak
        if prior_price_peak is None or price_peak > prior_price_peak:
            position["peak_price_move_updated_at"] = utc_now()

    activation_pct = PROFIT_PROTECTION_ACTIVATION_PRICE_MOVE_PCT
    giveback_threshold_pct = None
    percent_eligible = False
    if current_net_pct is not None and valid_number(current_net_pct):
        net_peak = max(prior_net_peak if prior_net_peak is not None else current_net_pct, current_net_pct)
        position["peak_net_pnl_pct"] = net_peak
        if prior_net_peak is None or net_peak > prior_net_peak:
            position["peak_net_pnl_updated_at"] = utc_now()
        net_giveback = net_peak - current_net_pct
        atr_giveback = (atr_pct_5m * 0.75
                        if atr_pct_5m is not None and valid_number(atr_pct_5m) and atr_pct_5m > 0
                        else 0.0)
        # At a +2% underlying move, a 25% peak-net giveback (bounded 0.35–0.75%)
        # aims to warn while roughly 1–1.5% of the move may still remain.
        giveback_threshold_pct = max(
            PROFIT_PROTECTION_GIVEBACK_MIN_PCT,
            min(PROFIT_PROTECTION_GIVEBACK_MAX_PCT, max(max(net_peak, 0.0) * 0.25, atr_giveback))
        )
        percent_eligible = (price_peak is not None
                            and price_peak >= activation_pct
                            and net_peak > 0.0
                            and net_giveback >= giveback_threshold_pct
                            and threat_confirmed is True)

    bucket = int(price_peak / 0.25) if price_peak is not None and price_peak > 0 else (
        int(peak / PROFIT_PROTECTION_PEAK_BUCKET_R) if peak is not None and peak > 0 else 0)
    already_alerted = position.get("last_profit_giveback_alert_bucket") == bucket
    # Require a currently positive net result and a real giveback after the +2% move.
    net_profit_protection_eligible = (current_net_pct is not None and valid_number(current_net_pct)
                                      and current_net_pct > 0.0 and percent_eligible)
    warning = bool(net_profit_protection_eligible and threat_confirmed is True and not already_alerted)
    if warning:
        position["last_profit_giveback_alert_bucket"] = bucket
    return {"warning": warning, "peak_r": peak, "current_r": current_r,
            "giveback_r": giveback, "peak_net_pnl_pct": net_peak,
            "peak_price_move_pct": price_peak,
            "peak_favorable_price": favorable_price,
            "current_price": current_price_value,
            "current_price_move_pct": price_move,
            "threat_confirmed": threat_confirmed is True,
            "current_net_pnl_pct": current_net_pct, "giveback_net_pct": net_giveback,
            "activation_threshold_pct": activation_pct,
            "giveback_threshold_pct": giveback_threshold_pct,
            "atr_pct_5m": atr_pct_5m,
            "percent_triggered": percent_eligible,
            "peak_bucket": bucket}



def _update_profit_milestone_state(position: dict, current_r: Optional[float]) -> dict:
    """Emit one manual partial-profit review at each new +0.5R milestone."""
    if not isinstance(position, dict) or current_r is None or not valid_number(current_r) or current_r <= 0:
        return {"warning": False, "milestone_r": None, "milestone_bucket": 0}
    bucket = int(current_r / PROFIT_MILESTONE_STEP_R)
    previous = int(position.get("last_profit_milestone_bucket", 0) or 0)
    warning = bucket >= 1 and bucket > previous
    if warning:
        position["last_profit_milestone_bucket"] = bucket
    return {"warning": warning, "milestone_r": round(bucket * PROFIT_MILESTONE_STEP_R, 4),
            "milestone_bucket": bucket}


def _position_alert_dedupe_key(position_id: str, event: str, assessment: dict,
                               reversal: dict, profit_protection: dict,
                               profit_milestone: dict, pnl_bucket: int) -> str:
    """Keep distinct reversal stages and profit milestones independently deliverable."""
    if event in ("EARLY_REVERSAL_WARNING", "REVERSAL_WARNING", "EXIT_WARNING"):
        stage = str(reversal.get("stage") or event)
        stage_stamp = str(reversal.get("updated_at") or assessment.get("candle_snapshot_key") or "unknown")
        token = hashlib.sha256(stage_stamp.encode("utf-8")).hexdigest()[:12]
        return f"position:{position_id}:REVERSAL:{stage}:{token}"
    if event == "PROFIT_GIVEBACK_WARNING":
        return f"position:{position_id}:PROFIT_GIVEBACK:{int(profit_protection.get('peak_bucket') or 0)}"
    if event == "PROFIT_MILESTONE":
        return f"position:{position_id}:PROFIT_MILESTONE:{int(profit_milestone.get('milestone_bucket') or 0)}"
    if event == "PNL_UPDATE":
        return f"position:{position_id}:PNL_UPDATE:{pnl_bucket}"
    return f"position:{position_id}:{event}"

def _filter_position_telegram_events(events: list[str], reversal_stage: str) -> list[str]:
    """Only a full, confirmed opposite MTF thesis may generate a reversal alert."""
    stage = str(reversal_stage or "").upper()
    # Early/developing evidence, unclear markets and cancelled warnings are
    # internal state only. They must never tell the user to exit a live trade.
    suppressed = {
        "PNL_UPDATE", "PROFIT_MILESTONE",
        "EARLY_REVERSAL_WARNING", "EXIT_WARNING",
    }
    if stage != "CONFIRMED":
        suppressed.add("REVERSAL_WARNING")
    return [event for event in events if event not in suppressed]


def _position_target_level_events(direction: str, last_trade_price: Optional[float],
                              targets: dict[str, Any]) -> list[str]:
    """Emit TP only after a fresh quote observed its unhit side, then a later cross.

    The actual fill must be on the unhit side of the target. The first monitor
    quote must also observe that side before the target is armed. This fails
    closed when the first quote is stale, mismatched, or already beyond a
    malformed target, rather than announcing a TP immediately on registration.
    """
    side = str(direction or "").upper()
    entry = safe_float(targets.get("entry_price"))
    if (side not in ("LONG", "SHORT") or entry is None or entry <= 0
            or not valid_number(last_trade_price) or last_trade_price <= 0):
        return []
    events = []
    for index in (1, 2, 3):
        label = f"TP{index}"
        hit_key = f"tp{index}_hit"
        armed_key = f"tp{index}_armed"
        target = safe_float(targets.get(f"take_profit_{index}"))
        if targets.get(f"{hit_key}_at_confirmation") is True:
            # Legacy records incorrectly treated a target crossed before the
            # user's actual fill as an already-earned TP. Migrate that state
            # back to an unhit target and require a fresh post-entry crossing.
            targets[hit_key] = False
            targets[f"{label.lower()}_preentry_crossed"] = True
            targets[f"{hit_key}_at_confirmation"] = False
            targets[armed_key] = False
        if targets.get(hit_key) is True:
            continue
        if target is None or target <= 0:
            continue
        # Fail closed for targets on the wrong side of the user-reported fill.
        if (side == "LONG" and target <= entry) or (side == "SHORT" and target >= entry):
            continue
        reached = last_trade_price >= target if side == "LONG" else last_trade_price <= target
        if targets.get(armed_key) is not True:
            observed_unhit_side = last_trade_price < target if side == "LONG" else last_trade_price > target
            if observed_unhit_side:
                targets[armed_key] = True
            # A first quote already beyond the target is not proof that the
            # monitor observed a post-registration crossing.
            continue
        if reached:
            events.append(f"{label}_LEVEL_REACHED")
            targets[hit_key] = True
            targets[armed_key] = False
    return events


def _position_monitor_once() -> None:
    state = _load_runtime_state()
    positions = get_confirmed_positions()
    if not positions:
        return
    changed = False
    pending_notifications: list[tuple[str, str, dict]] = []
    quote_cache: dict[str, dict] = {}
    for position in positions:
        # Finish the current in-flight request and its alert handling, but do
        # not begin another position request after shutdown has been requested.
        if _POSITION_MONITOR_STOP.is_set():
            break
        symbol = position.get("symbol")
        try:
            symbol_key = str(symbol or "").upper()
            quote = quote_cache.get(symbol_key)
            if quote is None:
                quote = get_fresh_position_mark(symbol_key)
                quote_cache[symbol_key] = quote
            mark = safe_float(quote.get("mark_price"))
            if mark is None or mark <= 0:
                mark = safe_float(quote.get("price"))
            last_trade = safe_float(quote.get("last_price"))
            if last_trade is not None and last_trade <= 0:
                last_trade = None
            if mark is None or mark <= 0:
                raise RuntimeError("Bybit returned an invalid fresh mark price")
            identity = position["position_id"]
            direction = position.get("side")
            # Never perform network I/O while holding the runtime-state lock;
            # the scanner and confirmation handler must remain independent.
            try:
                technical_assessment = _assess_position_technical_state(
                    symbol, direction, position.get("opened_at")
                )
            except Exception as technical_exc:
                technical_assessment = {"state": "DATA_UNAVAILABLE", "coverage": 0,
                                        "interpretation": f"Техническая переоценка недоступна: {type(technical_exc).__name__}: {technical_exc}"}
            with RUNTIME_STATE_LOCK:
                live = state["positions"].get(identity)
                if (not isinstance(live, dict) or live.get("status") != "OPEN"
                        or live.get("monitoring_enabled", True) is False):
                    continue
                live["current_mark_price"] = mark
                live["current_last_price"] = last_trade
                if last_trade is not None:
                    live["last_price_updated_at"] = utc_now()
                live["mark_price_updated_at"] = utc_now()
                live["updated_at"] = utc_now()
                direction = live["side"]
                entry = safe_float(live.get("entry_price"))
                quantity = safe_float(live.get("quantity"))
                stop_for_risk = safe_float(live.get("initial_stop_loss"))
                if stop_for_risk is None:
                    # Backfill legacy positions once; thereafter the R basis is
                    # immutable even if a user changes the working stop.
                    stop_for_risk = safe_float(live.get("stop_loss"))
                    live["initial_stop_loss"] = stop_for_risk
                    live["initial_risk_pct"] = (abs(entry - stop_for_risk) / entry * 100.0) if entry and stop_for_risk else None
                if entry is not None and entry > 0:
                    sign = 1.0 if direction == "LONG" else -1.0
                    # Percentage PnL and R-multiple do not require account size,
                    # quantity, wallet balance or leverage. Absolute USDT PnL is
                    # shown only if the user explicitly supplied quantity.
                    gross_pnl_pct = ((mark - entry) / entry) * 100.0 * sign
                    estimated_round_trip_cost_pct = (TAKER_FEE_RATE * 2.0 + SLIPPAGE_RATE_PER_SIDE * 2.0) * 100.0
                    live["unrealized_pnl_pct_gross"] = gross_pnl_pct
                    live["unrealized_pnl_pct"] = gross_pnl_pct - estimated_round_trip_cost_pct
                    live["pnl_cost_estimate_pct"] = estimated_round_trip_cost_pct
                    live["pnl_estimate_excludes_funding"] = True
                    initial_risk_per_unit = abs(entry - stop_for_risk) if stop_for_risk is not None else None
                    live["r_multiple"] = ((mark - entry) * sign / initial_risk_per_unit) if initial_risk_per_unit and initial_risk_per_unit > 0 else None
                    _update_excursion_metrics(live, mark, entry, direction)
                    linked_scenario = state.get("scenarios", {}).get(str(live.get("scenario_id") or ""))
                    if isinstance(linked_scenario, dict):
                        performance = linked_scenario.setdefault("signal_performance", {})
                        if isinstance(performance, dict):
                            for metric in (
                                "max_favorable_excursion_pct", "max_adverse_excursion_pct",
                                "max_favorable_excursion_r", "max_adverse_excursion_r",
                                "max_favorable_excursion_price", "max_adverse_excursion_price",
                                "excursion_observations",
                            ):
                                performance[f"post_entry_{metric}"] = live.get(metric)
                            performance["post_entry_last_price"] = mark
                            performance["post_entry_last_observed_at"] = utc_now()
                            performance["outcome_status"] = "OPEN"
                    profit_protection = _update_profit_protection_state(
                        live, live.get("r_multiple"), live.get("unrealized_pnl_pct"),
                        live.get("initial_risk_pct"), technical_assessment.get("atr_pct_5m"),
                        live.get("unrealized_pnl_pct_gross"),
                        current_price=mark,
                        threat_confirmed=technical_assessment.get("profit_protection_threat") is True,
                    )
                    live["profit_protection"] = profit_protection
                    profit_milestone = _update_profit_milestone_state(live, live.get("r_multiple"))
                    live["profit_milestone"] = profit_milestone
                else:
                    profit_protection = {"warning": False, "peak_r": None, "current_r": None,
                                         "giveback_r": None, "peak_bucket": 0}
                    profit_milestone = {"warning": False, "milestone_r": None, "milestone_bucket": 0}
                    if quantity is not None and quantity > 0:
                        live["unrealized_pnl_gross_usdt"] = (mark - entry) * quantity * sign
                    else:
                        live["unrealized_pnl_gross_usdt"] = None
                previous_thesis_state = live.get("thesis_state")
                live["technical_assessment"] = technical_assessment
                live["thesis_state"] = technical_assessment.get("state", "DATA_UNAVAILABLE")
                live["thesis_updated_at"] = technical_assessment.get("updated_at", utc_now())
                events = []
                # Per-position state advances only on a distinct completed-candle snapshot.
                reversal, reversal_events = _advance_position_reversal_state(
                    live.get("early_reversal_state", {}), technical_assessment
                )
                next_stage = str(reversal.get("stage") or "IDLE")
                events.extend(reversal_events)
                live["early_reversal_state"] = reversal
                pnl_bucket = int(time.time() // 300)
                # PnL is recalculated every cycle for internal state, but routine
                # five-minute updates are not Telegram events. Only actionable changes notify.
                if entry is not None and live.get("last_pnl_update_bucket") != pnl_bucket:
                    live["last_pnl_update_bucket"] = pnl_bucket
                if isinstance(live.get("profit_protection"), dict) and live["profit_protection"].get("warning") is True:
                    events.append("PROFIT_GIVEBACK_WARNING")
                if isinstance(live.get("profit_milestone"), dict) and live["profit_milestone"].get("warning") is True:
                    events.append("PROFIT_MILESTONE")
                # A position reversal alert is emitted only by the staged
                # state machine on a fresh 5m/15m snapshot. A state flip caused
                # by incomplete/ambiguous data is never an exit notification.
                if (not reversal_events and technical_assessment.get("state") == "DATA_UNAVAILABLE"
                        and previous_thesis_state != "DATA_UNAVAILABLE"):
                    events.append("THESIS_DATA_UNAVAILABLE")
                events = _filter_position_telegram_events(events, next_stage)
                if technical_assessment.get("state") == "OPPOSITE_CONFIRMED":
                    try:
                        reversal_request = _queue_reversal_scan_for_position(live)
                    except Exception as reversal_exc:
                        reversal_request = {"queued": False,
                                            "reason": f"{type(reversal_exc).__name__}: {reversal_exc}"[:240]}
                    live["reversal_scan_request"] = reversal_request
                stop = safe_float(live.get("stop_loss"))
                if stop is not None and last_trade is not None and (
                    (direction == "LONG" and last_trade <= stop)
                    or (direction == "SHORT" and last_trade >= stop)
                ):
                    events.append("STOP_LEVEL_REACHED")
                else:
                    # TP alerts use last price, skip targets already passed at fill,
                    # and persist a one-way hit flag for every newly reached level.
                    events.extend(_position_target_level_events(direction, last_trade, live))
                for event in events:
                    if event in (
                        "STOP_LEVEL_REACHED", "TP1_LEVEL_REACHED",
                        "TP2_LEVEL_REACHED", "TP3_LEVEL_REACHED",
                    ):
                        _record_signal_performance_price_event(
                            state, live, event, last_trade, "LAST_PRICE"
                        )
                    alert_key = _position_alert_dedupe_key(
                        identity, event, technical_assessment, reversal,
                        live.get("profit_protection") or {}, live.get("profit_milestone") or {}, pnl_bucket
                    )
                    alert_state = state["alerted"].get(alert_key)
                    alert_status = alert_state.get("status") if isinstance(alert_state, dict) else alert_state
                    retry_allowed = True
                    if alert_status == "PENDING" and isinstance(alert_state, dict):
                        try:
                            last_attempt = datetime.fromisoformat(str(alert_state.get("updated_at")).replace("Z", "+00:00"))
                            if last_attempt.tzinfo is None:
                                last_attempt = last_attempt.replace(tzinfo=timezone.utc)
                            retry_allowed = (datetime.now(timezone.utc) - last_attempt).total_seconds() >= ALERT_RETRY_INTERVAL_SECONDS
                        except Exception:
                            retry_allowed = True
                    if alert_status not in ("SENT", "CONSOLE_ONLY", "UNKNOWN", "FAILED") and retry_allowed:
                        live["last_alert"] = {"event": event, "mark_price": mark, "timestamp": utc_now()}
                        event_type = {
                            "STOP_LEVEL_REACHED": "SL_HIT",
                            "TP1_LEVEL_REACHED": "TP1_HIT",
                            "TP2_LEVEL_REACHED": "TP2_HIT",
                            "TP3_LEVEL_REACHED": "TP3_HIT",
                            "THESIS_OPPOSITE_CONFIRMED": "REVERSAL_WARNING",
                            "EARLY_REVERSAL_WARNING": "EARLY_REVERSAL_WARNING",
                            "REVERSAL_WARNING": "REVERSAL_WARNING",
                            "THESIS_MARKET_UNCLEAR": "EXIT_WARNING",
                            "EXIT_WARNING": "EXIT_WARNING",
                            "THESIS_DATA_UNAVAILABLE": "MONITORING_UNAVAILABLE",
                            "PNL_UPDATE": "POSITION_UPDATE",
                            "PROFIT_GIVEBACK_WARNING": "PROFIT_GIVEBACK_WARNING",
                            "PROFIT_MILESTONE": "PROFIT_MILESTONE",
                        }.get(event, "POSITION_UPDATE")
                        telegram_payload = {
                            "position_id": identity,
                            "symbol": symbol,
                            "direction": direction,
                            "user_confirmed_open": live.get("confirmed_by_user") is True,
                            "event_id": alert_key,
                            "occurred_at": utc_now(),
                            "current_price": (last_trade if event in ("STOP_LEVEL_REACHED", "TP1_LEVEL_REACHED", "TP2_LEVEL_REACHED", "TP3_LEVEL_REACHED") else mark),
                            "price_basis": ("LAST_PRICE" if event in ("STOP_LEVEL_REACHED", "TP1_LEVEL_REACHED", "TP2_LEVEL_REACHED", "TP3_LEVEL_REACHED") else "MARK_PRICE"),
                            "mark_price": mark,
                            "last_price": last_trade,
                            "entry_price": entry,
                            "stop_loss": stop,
                            "take_profit_1": safe_float(live.get("take_profit_1")),
                            "take_profit_2": safe_float(live.get("take_profit_2")),
                            "take_profit_3": safe_float(live.get("take_profit_3")),
                            "status": live.get("status", "OPEN"),
                            "unrealized_pnl_pct_gross": live.get("unrealized_pnl_pct_gross"),
                            "unrealized_pnl_pct": live.get("unrealized_pnl_pct"),
                            "pnl_cost_estimate_pct": live.get("pnl_cost_estimate_pct"),
                            "pnl_estimate_excludes_funding": live.get("pnl_estimate_excludes_funding", True),
                            "pnl_percent": live.get("unrealized_pnl_pct"),
                            "r_multiple": live.get("r_multiple"),
                            "peak_r_multiple": live.get("peak_r_multiple"),
                            "peak_favorable_price": live.get("peak_favorable_price"),
                            "peak_price_move_pct": (live.get("profit_protection") or {}).get("peak_price_move_pct") if isinstance(live.get("profit_protection"), dict) else None,
                            "profit_giveback_r": (live.get("profit_protection") or {}).get("giveback_r") if isinstance(live.get("profit_protection"), dict) else None,
                            "peak_net_pnl_pct": (live.get("profit_protection") or {}).get("peak_net_pnl_pct") if isinstance(live.get("profit_protection"), dict) else None,
                            "giveback_net_pct": (live.get("profit_protection") or {}).get("giveback_net_pct") if isinstance(live.get("profit_protection"), dict) else None,
                            "profit_activation_threshold_pct": (live.get("profit_protection") or {}).get("activation_threshold_pct") if isinstance(live.get("profit_protection"), dict) else None,
                            "profit_giveback_threshold_pct": (live.get("profit_protection") or {}).get("giveback_threshold_pct") if isinstance(live.get("profit_protection"), dict) else None,
                            "position_atr_pct_5m": technical_assessment.get("atr_pct_5m"),
                            "profit_milestone_r": (live.get("profit_milestone") or {}).get("milestone_r") if isinstance(live.get("profit_milestone"), dict) else None,
                            "technical_assessment": technical_assessment,
                            "reversal_stage": next_stage,
                            "title": (f"РАННИЕ ПРИЗНАКИ РАЗВОРОТА — {next_stage}" if event == "EARLY_REVERSAL_WARNING" else
                                      f"ДОСТИГНУТ УРОВЕНЬ ПРИБЫЛИ {profit_milestone.get('milestone_r')}R" if event == "PROFIT_MILESTONE" else
                                      f"РАЗВОРОТ РАЗВИВАЕТСЯ — {next_stage}" if event == "REVERSAL_WARNING" and next_stage == "DEVELOPING" else
                                      f"ПРИЗНАКИ РАЗВОРОТА ОСЛАБЛИ — {next_stage}" if event == "EXIT_WARNING" and next_stage == "CANCELLED" else event.replace("_", " ")),
                            "details": (
                                f"Первые признаки движения против подтверждённой позиции: {', '.join(technical_assessment.get('early_reversal_evidence') or [])}. Стадия: {next_stage}. Проверка ведётся только по этой подтверждённой позиции. Разворот не считается подтверждённым до отдельного подтверждения по нескольким таймфреймам. Бот не закрывает сделку."
                                if event == "EARLY_REVERSAL_WARNING" else
                                f"Признаки разворота усиливаются/подтверждены. Стадия: {next_stage}. Доказательства: {', '.join(technical_assessment.get('early_reversal_evidence') or [])}. Срочно оцени позицию вручную; бот не закрывает и не переворачивает сделку."
                                if event == "REVERSAL_WARNING" else
                                f"Ранее появившиеся признаки разворота ослабли на двух новых завершённых свечных снимках. Стадия: CANCELLED. Мониторинг позиции продолжается."
                                if event == "EXIT_WARNING" and next_stage == "CANCELLED" else
                                f"Подтверждён противоположный технический сценарий: противоположных TF {technical_assessment.get('opposite_timeframes', 0)}, поддерживающих исходную позицию {technical_assessment.get('aligned_timeframes', 0)}, обязательное intraday-покрытие {technical_assessment.get('required_coverage', 0)}/{technical_assessment.get('expected_timeframes', len(_MTF_REQUIRED_TIMEFRAMES))} (1d — необязательный контекст). Рассмотри ручное закрытие. Сканер отдельно проверит новый противоположный вход; автоматического разворота нет."
                                if event == "THESIS_OPPOSITE_CONFIRMED" else
                                f"Рынок противоречивый/неустойчивый: исходное направление подтверждают {technical_assessment.get('aligned_timeframes', 0)} TF, противоположное — {technical_assessment.get('opposite_timeframes', 0)}, обязательное intraday-покрытие {technical_assessment.get('required_coverage', 0)}/{technical_assessment.get('expected_timeframes', len(_MTF_REQUIRED_TIMEFRAMES))} (1d — необязательный контекст). Срочно оцени ручное закрытие; новый вход по этому уведомлению не предлагается. Автоматических действий нет."
                                if event == "THESIS_MARKET_UNCLEAR" else
                                f"Мониторинг временно не может надёжно оценить позицию: доступно {technical_assessment.get('required_coverage', 0)}/{technical_assessment.get('expected_timeframes', len(_MTF_REQUIRED_TIMEFRAMES))} обязательных intraday-таймфреймов (1d — необязательный контекст). Это предупреждение о потере данных, а не торговый сигнал и не автоматическая рекомендация закрыть позицию. Проверь доступность публичных данных Bybit; сопровождение возобновится после восстановления свежих данных."
                                if event == "THESIS_DATA_UNAVAILABLE" else
                                f"PnL рассчитан по фактической цене входа и свежей mark price. Net estimate вычитает ориентировочные round-trip fee/slippage; funding исключён. Абсолютный PnL в USDT недоступен без вручную заданного количества. R-multiple: {live.get('r_multiple', 'N/A')}."
                                if event == "PNL_UPDATE" else
                                f"Достигнут уровень {profit_milestone.get('milestone_r', 'N/A')}R от начального риска. Рассмотри частичную фиксацию и защиту остатка вручную; бот не двигает SL и не закрывает позицию."
                                if event == "PROFIT_MILESTONE" else
                                f"ЗАЩИТА ПРИБЫЛИ: net-пик {((live.get('profit_protection') or {}).get('peak_net_pnl_pct', 'N/A'))}%, текущий net PnL {live.get('unrealized_pnl_pct', 'N/A')}%, откат от пика {((live.get('profit_protection') or {}).get('giveback_net_pct', 'N/A'))}%. Порог активации {((live.get('profit_protection') or {}).get('activation_threshold_pct', 'N/A'))}%, допустимый откат {((live.get('profit_protection') or {}).get('giveback_threshold_pct', 'N/A'))}% (5m ATR {((live.get('profit_protection') or {}).get('atr_pct_5m', 'N/A'))}%). Рассмотри частичную фиксацию или закрытие сейчас, пока часть движения сохранена. R-откат: {((live.get('profit_protection') or {}).get('giveback_r', 'N/A'))}R. Бот не закрывает позицию."
                                if event == "PROFIT_GIVEBACK_WARNING" else
                                "USER ACTION REQUIRED — no order was placed."
                            ),
                        }
                        pending_notifications.append((alert_key, event_type, telegram_payload))
                changed = True
        except Exception as exc:
            print(f"POSITION MONITOR WARNING {symbol}: {type(exc).__name__}: {exc}")
            # Ticker/network failures are also visible to the user. This is a
            # monitoring/data warning, never a fabricated market-close signal.
            try:
                position_id = str(position.get("position_id") or "")
                unavailable_key = f"position:{position_id}:monitoring-unavailable:{int(time.time() // 900)}"
                if position_id and position.get("confirmed_by_user") is True:
                    with _POSITION_MONITOR_ALERT_SUBMIT_LOCK:
                        with RUNTIME_STATE_LOCK:
                            latest_position = state["positions"].get(position_id)
                            monitor_still_active = (isinstance(latest_position, dict)
                                and latest_position.get("status") == "OPEN"
                                and latest_position.get("monitoring_enabled", True) is not False)
                        if monitor_still_active and not _TELEGRAM_SHUTDOWN_REQUESTED.is_set():
                            _queue_telegram_operational_event("POSITION", "MONITORING_UNAVAILABLE", {
                                "position_id": position_id, "symbol": symbol,
                                "direction": position.get("side"), "user_confirmed_open": True,
                                "event_id": unavailable_key, "occurred_at": utc_now(),
                                "status": "OPEN — MONITORING DATA UNAVAILABLE",
                                "details": (f"Не удалось обновить публичную цену/данные Bybit: {type(exc).__name__}: {str(exc)[:220]}. "
                                            "Это предупреждение о недоступности мониторинга, а не торговая рекомендация закрыть позицию. "
                                            "Проверь данные и доступность Bybit; автоматических действий нет."),
                            }, unavailable_key)
            except Exception as alert_exc:
                print(f"POSITION MONITOR DATA-LOSS ALERT WARNING: {type(alert_exc).__name__}: {alert_exc}")
    if changed:
        _save_runtime_state()
    # Network calls are deliberately outside RUNTIME_STATE_LOCK. Persist the
    # complete payload before enqueue so warnings survive restarts.
    for alert_key, event_type, telegram_payload in pending_notifications:
        try:
            queued = _queue_telegram_operational_event(
                "POSITION", event_type, telegram_payload, alert_key,
                retry_interval=ALERT_RETRY_INTERVAL_SECONDS,
            )
            if queued:
                print(
                    f"KRYPTOMAN AI POSITION ALERT | {event_type} | "
                    f"{telegram_payload.get('symbol')} {telegram_payload.get('direction')} | "
                    f"Mark: {telegram_payload.get('current_price')} | "
                    f"Position: {telegram_payload.get('position_id')}"
                )
            else:
                print(f"POSITION ALERT DEDUPLICATED OR RETRY-DEFERRED: {alert_key}")
        except Exception as exc:
            print(f"POSITION ALERT DELIVERY WARNING: {type(exc).__name__}: {exc}")


def _position_monitor_runner() -> None:
    while not _POSITION_MONITOR_STOP.is_set():
        try:
            _position_monitor_once()
        except Exception as exc:
            print(f"POSITION MONITOR ERROR: {type(exc).__name__}: {exc}")
        _POSITION_MONITOR_STOP.wait(_POSITION_MONITOR_INTERVAL_SECONDS)


def ensure_position_monitor() -> None:
    global _POSITION_MONITOR_THREAD
    with _POSITION_MONITOR_START_LOCK:
        if _POSITION_MONITOR_THREAD is None or not _POSITION_MONITOR_THREAD.is_alive():
            _POSITION_MONITOR_STOP.clear()
            _POSITION_MONITOR_THREAD = threading.Thread(
                target=_position_monitor_runner,
                name="KRYPTOMAN-POSITION-MONITOR",
                # A stuck public HTTP request must never keep the whole process alive.
                # The stop event prevents new position requests; any alert not queued
                # before process exit is re-evaluated from persisted open positions
                # after restart.
                daemon=True,
            )
            _POSITION_MONITOR_THREAD.start()


def _emergency_risk_monitor_once() -> None:
    """Independent fast read-only risk loop for explicitly confirmed positions."""
    positions = get_confirmed_positions()
    active_ids = {str(p.get("position_id")) for p in positions if p.get("position_id")}
    with _EMERGENCY_RISK_STATE_LOCK:
        for stale_id in list(_EMERGENCY_RISK_STATE):
            if stale_id not in active_ids:
                _EMERGENCY_RISK_STATE.pop(stale_id, None)
    quote_cache: dict[str, dict] = {}
    for position in positions:
        if _EMERGENCY_RISK_STOP.is_set() or _TELEGRAM_SHUTDOWN_REQUESTED.is_set():
            break
        position_id = str(position.get("position_id") or "")
        symbol = str(position.get("symbol") or "").upper()
        if not position_id or not symbol:
            continue
        try:
            quote = quote_cache.get(symbol)
            if quote is None:
                quote = get_fresh_position_mark(symbol)
                quote_cache[symbol] = quote
            with _EMERGENCY_RISK_STATE_LOCK:
                previous = copy.deepcopy(_EMERGENCY_RISK_STATE.get(position_id, {}))
            emergency_position = dict(position)
            cache_key = f"{symbol}:{position.get('side')}:{str(position.get('opened_at') or '').strip()}"
            with _POSITION_TECHNICAL_CACHE_LOCK:
                technical_cache = _POSITION_TECHNICAL_CACHE.get(cache_key)
                technical_assessment = (technical_cache.get("assessment")
                                        if isinstance(technical_cache, dict) else None)
            if isinstance(technical_assessment, dict):
                emergency_position["atr_pct_5m"] = technical_assessment.get("atr_pct_5m")
                emergency_position["market_structure_5m_event"] = technical_assessment.get("market_structure_5m_event")
                emergency_position["volume_ratio_5m"] = technical_assessment.get("volume_ratio_5m")
            assessment = emergency_risk_component.evaluate_emergency_sample(
                emergency_position, quote, previous.get("sample"), now_monotonic=time.monotonic()
            )
            if assessment.get("next_state"):
                with _EMERGENCY_RISK_STATE_LOCK:
                    current = _EMERGENCY_RISK_STATE.setdefault(position_id, {})
                    current["sample"] = assessment["next_state"]
            if not assessment.get("triggered"):
                with _EMERGENCY_RISK_STATE_LOCK:
                    _EMERGENCY_RISK_STATE.setdefault(position_id, {}).pop("alert_key", None)
                continue
            reason_key = "+".join(sorted(assessment.get("reasons") or []))
            alert_key = f"position:{position_id}:emergency:{reason_key}"
            with _EMERGENCY_RISK_STATE_LOCK:
                current = _EMERGENCY_RISK_STATE.setdefault(position_id, {})
                if current.get("alert_key") == alert_key:
                    continue
                current["alert_key"] = alert_key
            payload = {
                "position_id": position_id, "symbol": symbol,
                "direction": position.get("side"), "user_confirmed_open": True,
                "event_id": alert_key, "occurred_at": utc_now(),
                "current_price": assessment.get("price"),
                "entry_price": position.get("entry_price"),
                "stop_loss": position.get("stop_loss"),
                "take_profit_1": position.get("take_profit_1"),
                "take_profit_2": position.get("take_profit_2"),
                "take_profit_3": position.get("take_profit_3"),
                "status": "EMERGENCY RISK — USER ACTION REQUIRED",
                "title": "ЭКСТРЕННЫЙ РИСК ПО ПОДТВЕРЖДЁННОЙ ПОЗИЦИИ",
                "details": ("Повторно подтверждён опасный ценовой импульс/пробой пользовательского SL: "
                            + ", ".join(assessment.get("reasons") or [])
                            + f". Неблагоприятное движение от входа: {assessment.get('adverse_from_entry_pct')}%. "
                            + f"Текущий спред: {assessment.get('spread_pct')}%. "
                            "Срочно проверь позицию, ликвидность и биржевой SL вручную. Бот не закрывает и не изменяет ордера."),
            }
            with _POSITION_MONITOR_ALERT_SUBMIT_LOCK:
                if not _TELEGRAM_SHUTDOWN_REQUESTED.is_set():
                    _queue_telegram_operational_event("POSITION", "EMERGENCY_RISK_WARNING", payload, alert_key)
        except Exception as exc:
            print(f"EMERGENCY RISK MONITOR WARNING {symbol}: {type(exc).__name__}: {exc}")


def _emergency_risk_monitor_runner() -> None:
    while not _EMERGENCY_RISK_STOP.is_set():
        try:
            _emergency_risk_monitor_once()
        except Exception as exc:
            print(f"EMERGENCY RISK MONITOR ERROR: {type(exc).__name__}: {exc}")
        _EMERGENCY_RISK_STOP.wait(_EMERGENCY_RISK_INTERVAL_SECONDS)


def ensure_emergency_risk_monitor() -> None:
    global _EMERGENCY_RISK_THREAD
    with _EMERGENCY_RISK_START_LOCK:
        if _EMERGENCY_RISK_THREAD is None or not _EMERGENCY_RISK_THREAD.is_alive():
            _EMERGENCY_RISK_STOP.clear()
            _EMERGENCY_RISK_THREAD = threading.Thread(
                target=_emergency_risk_monitor_runner,
                name="KRYPTOMAN-EMERGENCY-RISK-MONITOR", daemon=True,
            )
            _EMERGENCY_RISK_THREAD.start()


def _publish_active_position_monitor_panels() -> dict:
    """Publish a stop-control panel for every currently monitored confirmed position."""
    positions = get_confirmed_positions()
    submitted = 0
    for position in positions:
        if _TELEGRAM_SHUTDOWN_REQUESTED.is_set():
            break
        position_id = str(position.get("position_id") or "").strip()
        if not position_id:
            continue
        payload = {
            "position_id": position_id,
            "symbol": position.get("symbol"),
            "direction": position.get("side"),
            "user_confirmed_open": position.get("confirmed_by_user") is True,
            "event_id": f"monitor-panel:{position_id}:{uuid.uuid4().hex}",
            "occurred_at": utc_now(),
            "status": "OPEN — MONITORING ACTIVE",
            "entry_price": position.get("entry_price"),
            "stop_loss": position.get("stop_loss"),
            "take_profit_1": position.get("take_profit_1"),
            "take_profit_2": position.get("take_profit_2"),
            "take_profit_3": position.get("take_profit_3"),
            "details": "Наблюдение активно. Кнопка ниже останавливает только мониторинг этой позиции; сделка на бирже остаётся открытой.",
        }
        try:
            with _POSITION_MONITOR_ALERT_SUBMIT_LOCK:
                with RUNTIME_STATE_LOCK:
                    latest = RUNTIME_STATE.get("positions", {}).get(position_id)
                    if (not isinstance(latest, dict) or latest.get("status") != "OPEN"
                            or latest.get("monitoring_enabled", True) is False):
                        continue
                if _TELEGRAM_SHUTDOWN_REQUESTED.is_set():
                    break
                future = telegram_component.send_position_event(
                    "MONITORING_ACTIVE", payload,
                    dedupe_key=payload["event_id"], asynchronous=True,
                )
            _track_telegram_delivery(payload["event_id"], future, f"position monitor panel {position_id}")
            submitted += 1
        except Exception as exc:
            print(f"POSITION MONITOR PANEL WARNING {position_id}: {type(exc).__name__}: {exc}")
    return {"positions": len(positions), "submitted": submitted}


def _wait_for_initial_blockchain_cycle() -> bool:
    """Avoid the startup race where WHALES scans before BLOCKCHAIN's first cycle.

    When Blockchain is disabled (the default), WHALES proceeds immediately.
    """
    if not BLOCKCHAIN_AUTOSTART:
        return False
    try:
        status = blockchain_component.get_blockchain_status()
        if not isinstance(status, dict) or status.get("running") is not True:
            return False
        # Capture the last completed cycle before waiting. A previous run may
        # have left last_cycle populated; that stale record must not satisfy
        # this startup barrier before the newly started collector has cycled.
        initial_cycle = status.get("last_cycle")
        initial_finished_at = (
            initial_cycle.get("finished_at")
            if isinstance(initial_cycle, dict) else None
        )
        network_count = max(1, len(getattr(blockchain_component, "NETWORKS", {}) or {}))
        per_network_budget = safe_float(
            getattr(blockchain_component, "MAX_CYCLE_SECONDS_PER_NETWORK", 45.0)
        ) or 45.0
        timeout = min(600.0, max(30.0, network_count * per_network_budget + 30.0))
        deadline = time.monotonic() + timeout
        while not _WHALE_STOP.is_set() and time.monotonic() < deadline:
            current = blockchain_component.get_blockchain_status()
            if not isinstance(current, dict):
                return False
            last_cycle = current.get("last_cycle")
            finished_at = (
                last_cycle.get("finished_at")
                if isinstance(last_cycle, dict) else None
            )
            if finished_at and finished_at != initial_finished_at:
                return True
            if current.get("running") is not True:
                return False
            _WHALE_STOP.wait(1.0)
    except Exception as exc:
        print(f"WHALES startup synchronization warning: {type(exc).__name__}: {exc}")
        return False
    return False


def _whale_scan_runner() -> None:
    global _WHALE_LAST_REPORT, _WHALE_LAST_SCAN_MONO
    if not _WHALE_STOP.is_set():
        synchronized = _wait_for_initial_blockchain_cycle()
        if _WHALE_STOP.is_set():
            return
        if not synchronized:
            if BLOCKCHAIN_AUTOSTART:
                print("WHALES startup synchronization: proceeding without a completed initial BLOCKCHAIN cycle")
            else:
                print("WHALES: BLOCKCHAIN is disabled; on-chain context is unavailable and MARKET SCANNER continues independently")
    while not _WHALE_STOP.is_set():
        started = time.monotonic()
        try:
            result = whales_component.run_whale_tracking_scan()
            if not isinstance(result, dict):
                raise TypeError("WHALES returned a non-dict report")
            alerts = whales_component.get_whale_alerts(limit=100)
            with _WHALE_LOCK:
                # WHALES v3.7.1 reports scan health as data_status (not status).
                # Preserve that state so an unavailable/partial source is never
                # mislabeled as a successful COMPLETED scan in MAIN.
                scan_status = str(result.get("data_status", result.get("status", "COMPLETED"))).upper()
                _WHALE_LAST_REPORT = {"status": scan_status,
                                      "data_status": scan_status,
                                      "alerts": alerts if isinstance(alerts, list) else [],
                                      "summary": {k: result.get(k) for k in ("data_status", "events_seen", "events_inserted", "errors", "limitations")},
                                      "completed_at": utc_now()}
                _WHALE_LAST_SCAN_MONO = time.monotonic()
            print(f"WHALES: scan status={_WHALE_LAST_REPORT['status']} | alerts={len(_WHALE_LAST_REPORT['alerts'])}")
        except Exception as exc:
            with _WHALE_LOCK:
                _WHALE_LAST_REPORT = {"status": "UNAVAILABLE", "alerts": [], "error": f"{type(exc).__name__}: {exc}", "completed_at": utc_now()}
            print(f"WHALES WARNING: {type(exc).__name__}: {exc}")
        remaining = max(60, _WHALE_SCAN_INTERVAL_SECONDS - (time.monotonic() - started))
        _WHALE_STOP.wait(remaining)


def ensure_whale_scanner() -> None:
    global _WHALE_THREAD
    with _WHALE_START_LOCK:
        if _WHALE_THREAD is None or not _WHALE_THREAD.is_alive():
            _WHALE_STOP.clear()
            _WHALE_THREAD = threading.Thread(target=_whale_scan_runner, name="KRYPTOMAN-WHALE-SCANNER", daemon=True)
            _WHALE_THREAD.start()


def get_whale_component_report() -> dict:
    with _WHALE_LOCK:
        snapshot = json.loads(json.dumps(_WHALE_LAST_REPORT, ensure_ascii=False, default=str))
    age = _timestamp_age_seconds(snapshot.get("completed_at"))
    snapshot["age_seconds"] = round(age, 1) if age is not None else None
    snapshot["fresh"] = (
        age is not None and age <= (_WHALE_SCAN_INTERVAL_SECONDS * 2)
        and snapshot.get("status") not in {"UNAVAILABLE", "NOT_STARTED"}
    )
    return snapshot


def _telegram_delivery_state(result: Any) -> str:
    """Map Telegram's durable delivery result into MAIN's retry ledger."""
    if not isinstance(result, dict):
        return "PENDING"
    if result.get("sent") is True or result.get("status") in ("SENT", "ALREADY_SENT"):
        return "SENT"
    status = str(result.get("status") or "").upper()
    if status in ("DELIVERY_UNKNOWN", "UNKNOWN", "STATE_COMMIT_FAILED",
                  "QUEUE_STATE_COMMIT_FAILED"):
        return "UNKNOWN"
    if status == "SUPPRESSED_INTERNAL_SCANNER_LIFECYCLE":
        return "CONSOLE_ONLY"
    if status in ("FAILED", "KEY_CONFLICT", "INVALID_SCENARIO", "INVALID_REPORT",
                  "NOT_APPROVED", "UNSUPPORTED_EVENT", "INVALID_EVENT",
                  "POSITION_NOT_CONFIRMED"):
        return "FAILED"
    return "PENDING"


def _track_telegram_delivery(alert_key: str, delivery: Any, context: str) -> None:
    """Persist asynchronous Telegram completion without blocking a MAIN worker."""
    def _persist_result(result: Any, error: Optional[BaseException] = None) -> None:
        if error is not None:
            final_state = "PENDING"
            detail = f"{type(error).__name__}: {error}"
        else:
            final_state = _telegram_delivery_state(result)
            detail = (result.get("error") or result.get("reason") or result.get("status")) if isinstance(result, dict) else None
        try:
            state = _load_runtime_state()
            with RUNTIME_STATE_LOCK:
                delivery_at = utc_now()
                previous = state["alerted"].get(alert_key)
                metadata = ({key: copy.deepcopy(value) for key, value in previous.items()
                             if key not in ("status", "updated_at")}
                            if isinstance(previous, dict) else {})
                state["alerted"][alert_key] = {
                    **metadata, "status": final_state, "updated_at": delivery_at
                }
                if str(alert_key).startswith("scenario:"):
                    scenario_id = str(alert_key).split(":", 1)[1]
                    scenario_snapshot = state.get("scenarios", {}).get(scenario_id)
                    if isinstance(scenario_snapshot, dict):
                        performance = scenario_snapshot.setdefault("signal_performance", {})
                        if isinstance(performance, dict):
                            performance["telegram_delivery_status"] = final_state
                            performance["telegram_delivery_updated_at"] = delivery_at
                            if final_state == "SENT":
                                performance["telegram_sent_at"] = delivery_at
                            elif detail:
                                performance["telegram_delivery_detail"] = str(detail)[:300]
                _save_runtime_state()
            if final_state != "SENT":
                print(f"TELEGRAM {context} delivery {final_state}: {detail or 'delivery pending'}")
        except Exception as exc:
            print(f"TELEGRAM {context} delivery-state warning: {type(exc).__name__}: {exc}")

    if isinstance(delivery, dict):
        _persist_result(delivery)
        return
    if not isinstance(delivery, Future):
        raise TypeError("Telegram asynchronous API returned neither Future nor result dict")

    def _complete(done: Future) -> None:
        try:
            _persist_result(done.result())
        except Exception as exc:
            _persist_result(None, exc)

    delivery.add_done_callback(_complete)


def _queue_telegram_operational_event(
    domain: str,
    event_type: str,
    payload: dict,
    dedupe_key: str,
    *,
    retry_interval: int = ALERT_RETRY_INTERVAL_SECONDS,
) -> bool:
    """Persist event intent before enqueue; recover pending events after restart."""
    if domain not in ("SCANNER", "POSITION", "SYSTEM"):
        raise ValueError("Unsupported Telegram operational-event domain")
    if not isinstance(payload, dict) or not dedupe_key:
        raise ValueError("Operational event payload and dedupe key are required")
    state = _load_runtime_state()
    with RUNTIME_STATE_LOCK:
        prior = state["alerted"].get(dedupe_key)
        prior_status = prior.get("status") if isinstance(prior, dict) else prior
        retry_allowed = True
        if prior_status == "PENDING" and isinstance(prior, dict):
            try:
                last_attempt = datetime.fromisoformat(str(prior.get("updated_at")).replace("Z", "+00:00"))
                if last_attempt.tzinfo is None:
                    last_attempt = last_attempt.replace(tzinfo=timezone.utc)
                retry_allowed = (datetime.now(timezone.utc) - last_attempt).total_seconds() >= retry_interval
            except Exception:
                retry_allowed = True
        if prior_status in ("SENT", "CONSOLE_ONLY", "UNKNOWN", "FAILED") or not retry_allowed:
            return False
        state["alerted"][dedupe_key] = {
            "status": "PENDING", "updated_at": utc_now(),
            "domain": domain, "event_type": event_type,
            "payload": copy.deepcopy(payload),
        }
        try:
            _save_runtime_state()
        except Exception as exc:
            print(f"TELEGRAM event intent persistence warning: {type(exc).__name__}: {exc}")
            return False

    try:
        # The same fence protects all event producers against Telegram shutdown.
        with _POSITION_MONITOR_ALERT_SUBMIT_LOCK:
            if _TELEGRAM_SHUTDOWN_REQUESTED.is_set():
                return False
            if domain == "SCANNER":
                delivery = telegram_component.send_scanner_event(event_type, payload, dedupe_key=dedupe_key, asynchronous=True)
            elif domain == "POSITION":
                delivery = telegram_component.send_position_event(event_type, payload, dedupe_key=dedupe_key, asynchronous=True)
            else:
                delivery = telegram_component.send_system_event(event_type, payload, dedupe_key=dedupe_key, asynchronous=True)
        _track_telegram_delivery(dedupe_key, delivery, f"{domain.lower()} {event_type}")
        return True
    except Exception as exc:
        print(f"TELEGRAM {domain} event enqueue warning: {type(exc).__name__}: {exc}")
        try:
            with RUNTIME_STATE_LOCK:
                previous = state["alerted"].get(dedupe_key)
                metadata = ({key: copy.deepcopy(value) for key, value in previous.items()
                             if key not in ("status", "updated_at")}
                            if isinstance(previous, dict) else {
                                "domain": domain, "event_type": event_type,
                                "payload": copy.deepcopy(payload),
                            })
                state["alerted"][dedupe_key] = {
                    **metadata, "status": "PENDING", "updated_at": utc_now()
                }
                _save_runtime_state()
        except Exception as persist_exc:
            print(f"TELEGRAM event-state warning: {type(persist_exc).__name__}: {persist_exc}")
        return False


def replay_pending_operational_events() -> dict:
    """Recover scanner/position events from the durable MAIN state after restart."""
    state = _load_runtime_state()
    with RUNTIME_STATE_LOCK:
        snapshot = copy.deepcopy(state)
    replayed = 0
    skipped = 0

    # First replay exact payloads persisted before a prior process attempted
    # enqueue. Telegram's own durable dedupe ledger prevents duplicate delivery.
    for key, item in snapshot.get("alerted", {}).items():
        if not isinstance(item, dict) or item.get("status") != "PENDING":
            continue
        domain, event_type, payload = item.get("domain"), item.get("event_type"), item.get("payload")
        if domain in ("SCANNER", "POSITION", "SYSTEM") and isinstance(event_type, str) and isinstance(payload, dict):
            if _queue_telegram_operational_event(domain, event_type, payload, str(key), retry_interval=0):
                replayed += 1
            else:
                skipped += 1

    # Reconstruct lifecycle events if the process stopped after the state
    # transition was committed but before the event intent reached the ledger.
    scenario_event_map = {
        "ENTRY_ZONE_ACTIVE": "ENTRY_APPROACH",
        "MISSED_BEFORE_ENTRY": "ENTRY_MISSED",
        "INVALIDATED": "SCENARIO_CANCELLED",
        "EXPIRED": "SCENARIO_EXPIRED",
        "ENTRY_CONFIRMED": "ENTRY_CONFIRMED",
        "CANCELLED": "SCENARIO_CANCELLED",
    }
    for scenario_id, item in snapshot.get("scenarios", {}).items():
        if not isinstance(item, dict) or item.get("signal_approved") is not True or item.get("final_approved") is not True:
            continue
        event_type = scenario_event_map.get(item.get("lifecycle_status"))
        if not event_type and item.get("entry_confirmation_state") == "CONFIRMED":
            event_type = "ENTRY_CONDITION_CONFIRMED"
        if not event_type:
            continue
        key = f"scenario:{scenario_id}:event:{event_type}"
        if key in snapshot.get("alerted", {}):
            continue
        scenario = item.get("scenario") if isinstance(item.get("scenario"), dict) else {}
        payload = {
            "scenario_id": str(scenario_id), "symbol": item.get("symbol"),
            "direction": item.get("direction"), "event_id": key,
            "occurred_at": item.get("updated_at") or utc_now(),
            "current_price": item.get("last_price"),
            "entry_price": scenario.get("entry_price"),
            "entry_zone_low": scenario.get("entry_zone_low"),
            "entry_zone_high": scenario.get("entry_zone_high"),
            "entry_confirmation": scenario.get("entry_confirmation"),
            "entry_confirmation_state": item.get("entry_confirmation_state"),
            "entry_condition_confirmed_price": item.get("entry_condition_confirmed_price"),
            "invalidation_condition": scenario.get("invalidation_condition"),
            "stop_loss": scenario.get("stop_loss"),
            "take_profit_1": scenario.get("take_profit_1"),
            "take_profit_2": scenario.get("take_profit_2"),
            "take_profit_3": scenario.get("take_profit_3"),
            "status": item.get("lifecycle_status"),
            "title": event_type.replace("_", " "),
            "details": "Recovered after restart; this is analysis only and no order was executed.",
        }
        if _queue_telegram_operational_event("SCANNER", event_type, payload, key, retry_interval=0):
            replayed += 1
        else:
            skipped += 1

    # Reconstruct opened/closed events from confirmed-position state.
    for position_id, item in snapshot.get("positions", {}).items():
        if not isinstance(item, dict) or item.get("confirmed_by_user") is not True:
            continue
        status = item.get("status")
        if status not in ("OPEN", "CLOSED"):
            continue
        event_type = "POSITION_OPENED" if status == "OPEN" else "POSITION_CLOSED"
        key = f"position:{position_id}:event:{event_type}"
        if key in snapshot.get("alerted", {}):
            continue
        payload = {
            "position_id": str(position_id), "symbol": item.get("symbol"),
            "direction": item.get("side"), "user_confirmed_open": True,
            "event_id": key, "occurred_at": item.get("updated_at") or utc_now(),
            "current_price": item.get("current_mark_price"),
            "entry_price": item.get("entry_price"), "stop_loss": item.get("stop_loss"),
            "take_profit_1": item.get("take_profit_1"),
            "take_profit_2": item.get("take_profit_2"),
            "take_profit_3": item.get("take_profit_3"),
            "quantity": item.get("quantity"), "leverage": item.get("leverage"),
            "status": status, "reason": item.get("close_reason"),
            "details": "Recovered after restart; no exchange order was placed by the agent.",
        }
        if _queue_telegram_operational_event("POSITION", event_type, payload, key, retry_interval=0):
            replayed += 1
        else:
            skipped += 1
    return {"replayed": replayed, "skipped": skipped}


def _select_pending_reversal(pending_map: dict, symbol: str, direction: str) -> tuple[Optional[dict], str]:
    """Resolve one reversal request without ever choosing an arbitrary position."""
    normalized_symbol = str(symbol or "").strip().upper()
    normalized_direction = str(direction or "").strip().upper().replace(" BIAS", "")
    candidates = [copy.deepcopy(item) for item in pending_map.values()
                  if isinstance(item, dict)
                  and str(item.get("symbol", "")).strip().upper() == normalized_symbol]
    matching = [item for item in candidates
                if str(item.get("expected_direction", "")).strip().upper().replace(" BIAS", "") == normalized_direction]
    if len(matching) > 1:
        return None, "REVERSAL_ASSOCIATION_AMBIGUOUS"
    if not matching:
        return None, "REVERSAL_DIRECTION_NOT_CONFIRMED" if candidates else "NO_PENDING_REVERSAL"
    return matching[0], "MATCHED"



SCENARIO_FUTURE_TIMESTAMP_TOLERANCE_SECONDS = 5.0

def _scenario_age_seconds(created_at: Any, now: Optional[datetime] = None) -> float:
    """Return a validated scenario age; reject malformed or implausibly future timestamps.

    Naive legacy timestamps are interpreted as UTC for backwards compatibility.
    A small future skew is tolerated as zero age; larger skew is invalid and must
    never keep a scenario alive.
    """
    if now is None:
        now = datetime.now(timezone.utc)
    if not isinstance(now, datetime):
        raise TypeError("now must be a datetime")
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    else:
        now = now.astimezone(timezone.utc)
    raw = str(created_at or "").strip()
    if not raw:
        raise ValueError("missing scenario creation timestamp")
    created = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    if created.tzinfo is None:
        created = created.replace(tzinfo=timezone.utc)
    else:
        created = created.astimezone(timezone.utc)
    age = (now - created).total_seconds()
    if age < -SCENARIO_FUTURE_TIMESTAMP_TOLERANCE_SECONDS:
        raise ValueError("scenario creation timestamp is in the future")
    return max(0.0, age)


def _expire_stale_scenarios() -> dict:
    """Expire pre-entry scenarios by wall clock, even when a symbol leaves the scan universe."""
    state = _load_runtime_state()
    now = datetime.now(timezone.utc)
    transitions = []
    changed = False
    with RUNTIME_STATE_LOCK:
        for scenario_id, snapshot in state.get("scenarios", {}).items():
            if not isinstance(snapshot, dict):
                continue
            if snapshot.get("lifecycle_status") not in ("WAITING_FOR_ENTRY", "ENTRY_ZONE_ACTIVE"):
                continue
            created = snapshot.get("created_at")
            invalid_timestamp = False
            try:
                age_seconds = _scenario_age_seconds(created, now)
            except (TypeError, ValueError, OverflowError):
                # Missing, malformed, or implausibly future timestamps are not fresh.
                age_seconds = float("inf")
                invalid_timestamp = True
            if age_seconds <= SCENARIO_MAX_AGE_HOURS * 3600:
                continue
            snapshot["lifecycle_status"] = "EXPIRED"
            snapshot["cancel_reason"] = (
                "INVALID_CREATION_TIMESTAMP" if invalid_timestamp else "TIME_LIMIT_EXCEEDED"
            )
            snapshot["updated_at"] = utc_now()
            changed = True
            if snapshot.get("signal_approved") is True and snapshot.get("final_approved") is True:
                transitions.append((str(scenario_id), copy.deepcopy(snapshot)))
        if changed:
            _save_runtime_state()
    queued = 0
    for scenario_id, snapshot in transitions:
        scenario = snapshot.get("scenario") if isinstance(snapshot.get("scenario"), dict) else {}
        key = f"scenario:{scenario_id}:event:SCENARIO_EXPIRED"
        payload = {
            "scenario_id": scenario_id, "symbol": snapshot.get("symbol"),
            "direction": snapshot.get("direction"), "event_id": key,
            "occurred_at": utc_now(), "current_price": snapshot.get("last_price"),
            "entry_price": scenario.get("entry_price"),
            "entry_zone_low": scenario.get("entry_zone_low"),
            "entry_zone_high": scenario.get("entry_zone_high"),
            "stop_loss": scenario.get("stop_loss"),
            "take_profit_1": scenario.get("take_profit_1"),
            "take_profit_2": scenario.get("take_profit_2"),
            "take_profit_3": scenario.get("take_profit_3"),
            "status": "EXPIRED", "reason": "Scenario exceeded its maximum lifetime; no position was opened automatically.",
        }
        if _queue_telegram_operational_event("SCANNER", "SCENARIO_EXPIRED", payload, key):
            queued += 1
    return {"expired": len(transitions), "notifications_queued": queued}


def _supersede_active_preentry_scenarios(state: dict, symbol: str, timeframe: str,
                                          new_scenario_id: str, now: str) -> list[tuple[str, dict]]:
    """Retire stale unentered scenarios when a new approved structure replaces them."""
    superseded = []
    scenarios = state.get("scenarios") if isinstance(state, dict) else None
    if not isinstance(scenarios, dict):
        return superseded
    for old_id, old_snapshot in scenarios.items():
        if (old_id == new_scenario_id or not isinstance(old_snapshot, dict)
                or str(old_snapshot.get("symbol") or "").upper() != str(symbol).upper()
                or old_snapshot.get("timeframe") != timeframe
                or old_snapshot.get("lifecycle_status") not in ("WAITING_FOR_ENTRY", "ENTRY_ZONE_ACTIVE")):
            continue
        old_snapshot["lifecycle_status"] = "SUPERSEDED_BY_NEW_SCENARIO"
        old_snapshot["cancel_reason"] = "A newer approved unified scenario replaced its market direction/levels"
        old_snapshot["superseded_by_scenario_id"] = new_scenario_id
        old_snapshot["updated_at"] = now
        superseded.append((str(old_id), copy.deepcopy(old_snapshot)))
    return superseded


def _active_early_market_warning_opposes(state: dict, symbol: str, direction: str) -> bool:
    """Fail closed when a persisted 1m opposite-side warning is still active."""
    if not isinstance(state, dict):
        return False
    history_map = state.get("decision_history")
    history = history_map.get(str(symbol or "").upper()) if isinstance(history_map, dict) else None
    warning = history.get("early_market_warning_state") if isinstance(history, dict) else None
    if not isinstance(warning, dict):
        return False
    stage = str(warning.get("stage") or "IDLE").upper()
    try:
        clear_count = int(warning.get("clear_count", 0) or 0)
    except (TypeError, ValueError, OverflowError):
        clear_count = 0
    warning_direction = str(warning.get("direction") or "").upper()
    return (
        stage not in ("IDLE", "CANCELLED")
        and clear_count < 2
        and warning_direction in ("LONG", "SHORT")
        and warning_direction != str(direction or "").upper()
    )


def _valid_final_entry_forecast(report: dict, scenario: dict) -> tuple[bool, str]:
    """Fail closed unless a fresh structural 1m counter-impulse forecast exists.

    The forecast is preparation state only. The existing lifecycle must still
    observe zone approach/touch, exhaustion/rejection and a later directional
    break before Telegram can release the final card.
    """
    if not isinstance(report, dict) or not isinstance(scenario, dict):
        return False, "MISSING_REPORT_OR_SCENARIO"
    forecast = report.get("impulse_forecast")
    if not isinstance(forecast, dict):
        return False, "MISSING_1M_IMPULSE_FORECAST"
    direction = str(report.get("direction") or "").upper().replace(" BIAS", "")
    if direction not in ("LONG", "SHORT") or str(forecast.get("trade_direction") or "").upper() != direction:
        return False, "FORECAST_DIRECTION_MISMATCH"
    expected_impulse = "SHORT" if direction == "LONG" else "LONG"
    if str(forecast.get("impulse_direction") or "").upper() != expected_impulse:
        return False, "FORECAST_IS_NOT_COUNTER_DIRECTIONAL"
    forecast_status = str(forecast.get("status") or "").upper()
    if forecast_status not in ("PREPARED", "CONFIRMED"):
        return False, "FORECAST_NOT_PREPARED_OR_CONFIRMED"
    if (forecast_status == "CONFIRMED"
            and forecast.get("pullback_confirmation_basis") !=
            "CLOSED_1M_EXHAUSTION_REJECTION_THEN_DIRECTIONAL_BREAK"):
        return False, "FORECAST_CONFIRMATION_BASIS_INVALID"
    low = safe_float(forecast.get("entry_zone_low"))
    high = safe_float(forecast.get("entry_zone_high"))
    midpoint = safe_float(forecast.get("entry_zone_mid"))
    invalidation = safe_float(forecast.get("invalidation_price"))
    if (None in (low, high, midpoint, invalidation) or low <= 0 or high <= low
            or not low <= midpoint <= high or invalidation <= 0):
        return False, "INVALID_FORECAST_LEVELS"
    if direction == "LONG" and not invalidation < low:
        return False, "LONG_FORECAST_INVALIDATION_GEOMETRY"
    if direction == "SHORT" and not invalidation > high:
        return False, "SHORT_FORECAST_INVALIDATION_GEOMETRY"
    if report.get("timeframe") != "5m":
        return False, "FORECAST_NOT_ATTACHED_TO_5M_SCENARIO"
    if not str(forecast.get("forecast_id") or "").strip():
        return False, "FORECAST_ID_MISSING"
    return True, "VALIDATED_1M_COUNTER_IMPULSE_FORECAST"


def _final_pretelegram_market_gate(report: dict, scenario: dict, direction: str,
                                  forecast: Optional[dict] = None) -> tuple[bool, str]:
    """Revalidate fresh MTF, structure, entry location and live net R/R before Telegram."""
    if not isinstance(report, dict) or not isinstance(scenario, dict):
        return False, "MISSING_FINAL_MARKET_CONTEXT"
    if report.get("live_price_status") != "FRESH_TICKER":
        return False, "FINAL_TICKER_NOT_FRESH"
    age = safe_float(report.get("live_price_age_seconds"))
    if age is None or age < 0 or age > MAX_TICKER_AGE_SECONDS:
        return False, "FINAL_TICKER_AGE_OUT_OF_RANGE"
    side = str(direction or "").upper().replace(" BIAS", "")
    if side not in ("LONG", "SHORT"):
        return False, "FINAL_DIRECTION_INVALID"
    if report.get("analysis_role") != "MAIN_AGGREGATED":
        return False, "FINAL_REPORT_NOT_MAIN_AGGREGATED"
    if report.get("signal_approved") is not True or report.get("final_approved") is not True:
        return False, "FINAL_REPORT_NOT_APPROVED"
    if (report.get("final_status") not in ("APPROVED", "APPROVED_WITH_WARNINGS")
            or report.get("critic_available") is not True
            or report.get("financial_scenario_valid") is not True):
        return False, "FINAL_REPORT_CRITIC_OR_FINANCIAL_VALIDATION_FAILED"
    critic_errors = report.get("critic_errors")
    if not isinstance(critic_errors, list) or critic_errors:
        return False, "FINAL_REPORT_HAS_CRITIC_ERRORS"
    alignment = report.get("multi_timeframe_alignment")
    if not isinstance(alignment, dict):
        return False, "FINAL_MTF_CONTEXT_MISSING"
    required_mtf_frames = {5, 15, 30, 60, 120, 240}
    try:
        reported_required_frames = {int(value) for value in alignment.get("required_timeframes", [])}
        missing_required_frames = {int(value) for value in alignment.get("missing_required_timeframes", [])}
    except (TypeError, ValueError, OverflowError):
        return False, "FINAL_MTF_REQUIRED_COVERAGE_INVALID"
    frame_map = alignment.get("timeframes")
    required_labels = {"5m", "15m", "30m", "1h", "2h", "4h"}
    if (alignment.get("required_coverage") is not True
            or reported_required_frames != required_mtf_frames
            or missing_required_frames
            or not isinstance(frame_map, dict)
            or not required_labels.issubset(frame_map)
            or any(not isinstance(frame_map.get(label), dict) for label in required_labels)):
        return False, "FINAL_MTF_REQUIRED_COVERAGE_INCOMPLETE"
    symbol = str(report.get("symbol") or "").strip().upper()
    if symbol and symbol in _open_confirmed_position_symbols():
        return False, "FINAL_SYMBOL_ALREADY_HAS_OPEN_USER_POSITION"
    aligned_side = str(alignment.get("current_direction") or "").upper().replace(" BIAS", "")
    if aligned_side != side:
        return False, "FINAL_MTF_DIRECTION_CHANGED"
    try:
        family_votes = int(alignment.get("family_long_votes" if side == "LONG" else "family_short_votes"))
        required_family_votes = int(alignment.get("family_required_votes"))
    except (TypeError, ValueError, OverflowError):
        return False, "FINAL_MTF_FAMILY_VOTE_DATA_MISSING"
    if required_family_votes != DECISION_REQUIRED_VOTES or family_votes < required_family_votes:
        return False, "FINAL_MTF_FAMILY_VOTES_INSUFFICIENT"
    if (alignment.get("hard_higher_conflict") is True
            or alignment.get("strong_senior_structure_conflict") is True
            or (alignment.get("higher_majority_opposition") is True
                and alignment.get("confirmed_senior_reversal") is not True)
            or alignment.get("opposite_choch_block") is True
            or alignment.get("strong_30m_conflict") is True):
        return False, "FINAL_MTF_STRUCTURAL_CONFLICT"
    live_structure = report.get("market_structure") if isinstance(report.get("market_structure"), dict) else {}
    live_event = str(live_structure.get("event") or "").upper()
    opposing_live_events = (
        {"BOS_BEARISH", "MSS_BEARISH", "CHOCH_BEARISH"}
        if side == "LONG" else {"BOS_BULLISH", "MSS_BULLISH", "CHOCH_BULLISH"}
    )
    if live_event in opposing_live_events:
        return False, "FINAL_OPPOSING_MARKET_STRUCTURE_EVENT"
    if (scenario.get("scenario_created") is not True
            or scenario.get("approved") is not True
            or scenario.get("signal_approved") is not True
            or scenario.get("scenario_status") != "APPROVED"):
        return False, "FINAL_SCENARIO_NOT_APPROVED"
    scenario_reasons = scenario.get("reasons")
    if isinstance(scenario_reasons, list) and scenario_reasons:
        return False, "FINAL_SCENARIO_HAS_REJECTION_REASONS"
    created_at = scenario.get("scenario_created_at") or scenario.get("created_at")
    if not created_at:
        return False, "FINAL_SCENARIO_TIMESTAMP_MISSING"
    try:
        created_dt = datetime.fromisoformat(str(created_at).replace("Z", "+00:00"))
        if created_dt.tzinfo is None:
            created_dt = created_dt.replace(tzinfo=timezone.utc)
        scenario_age = (datetime.now(timezone.utc) - created_dt.astimezone(timezone.utc)).total_seconds()
        if scenario_age < -MAX_TICKER_FUTURE_SKEW_SECONDS or scenario_age > SCENARIO_MAX_AGE_HOURS * 3600:
            return False, "FINAL_SCENARIO_STALE"
    except (TypeError, ValueError, OverflowError):
        return False, "FINAL_SCENARIO_TIMESTAMP_INVALID"
    crowding_gate = _crowding_exhaustion_gate(report, side)
    if crowding_gate.get("blocked") is True:
        return False, "FINAL_CROWDING_EXHAUSTION_BLOCK"
    primary_participation = report.get("primary_participation_diagnostics")
    if isinstance(primary_participation, dict):
        opposite_confirmed = []
        for timeframe in ("5m", "15m"):
            item = primary_participation.get(timeframe)
            if not isinstance(item, dict):
                continue
            status = str(item.get("status") or "").upper()
            participation_direction = str(item.get("direction") or "").upper().replace(" BIAS", "")
            if (status == "CONFIRMED"
                    and participation_direction in ("LONG", "SHORT")
                    and participation_direction != side):
                opposite_confirmed.append(timeframe)
        if len(opposite_confirmed) == 2:
            return False, "FINAL_OPPOSING_PARTICIPATION_CONFIRMED"
    price = safe_float(report.get("price"))
    forecast_data = forecast if isinstance(forecast, dict) else {}
    if not forecast_data:
        return False, "FINAL_FORECAST_MISSING"
    if forecast_data.get("status") != "CONFIRMED":
        return False, "FINAL_PULLBACK_NOT_CONFIRMED"
    # Persisted terminal forecasts are not advanced by the lifecycle after
    # confirmation. Reject stale 1m confirmation even if a fresh 5m scan and
    # ticker still happen to pass the remaining gates.
    confirmation_ts = safe_float(forecast_data.get("confirmed_candle_timestamp"))
    if confirmation_ts is None or confirmation_ts <= 0:
        return False, "FINAL_PULLBACK_CONFIRMATION_TIMESTAMP_MISSING"
    if confirmation_ts > 10_000_000_000:
        confirmation_ts /= 1000.0
    confirmation_age = time.time() - confirmation_ts
    if confirmation_age < -MAX_TICKER_FUTURE_SKEW_SECONDS:
        return False, "FINAL_PULLBACK_CONFIRMATION_TIMESTAMP_FUTURE"
    if confirmation_age > 180.0:
        return False, "FINAL_PULLBACK_CONFIRMATION_STALE"
    if forecast_data.get("pullback_confirmation_basis") != "CLOSED_1M_EXHAUSTION_REJECTION_THEN_DIRECTIONAL_BREAK":
        return False, "FINAL_PULLBACK_CONFIRMATION_BASIS_INVALID"
    forecast_direction = str(forecast_data.get("trade_direction") or "").upper().replace(" BIAS", "")
    if forecast_direction != side:
        return False, "FINAL_FORECAST_DIRECTION_MISMATCH"
    report_symbol = str(report.get("symbol") or "").upper()
    forecast_symbol = str(forecast_data.get("symbol") or "").upper()
    if report_symbol and forecast_symbol and report_symbol != forecast_symbol:
        return False, "FINAL_FORECAST_SYMBOL_MISMATCH"
    if forecast_data.get("forecast_metrics_version") != 1:
        return False, "FINAL_FORECAST_PROGRESS_CONTEXT_MISSING"
    impulse_origin = safe_float(forecast_data.get("impulse_start_price"))
    impulse_target = safe_float(forecast_data.get("impulse_target_price"))
    predicted_counter_move_pct = safe_float(forecast_data.get("predicted_move_pct"))
    current_counter_progress_pct = safe_float(forecast_data.get("forecast_move_progress_pct"))
    max_counter_progress_pct = safe_float(forecast_data.get("max_forecast_move_progress_pct"))
    remaining_counter_move_pct = safe_float(forecast_data.get("forecast_move_remaining_pct"))
    if (None in (impulse_origin, impulse_target, predicted_counter_move_pct,
                 current_counter_progress_pct, max_counter_progress_pct, remaining_counter_move_pct)
            or impulse_origin <= 0 or impulse_target <= 0 or predicted_counter_move_pct <= 0
            or remaining_counter_move_pct < 0):
        return False, "FINAL_FORECAST_PROGRESS_METRICS_INVALID"
    low = safe_float(scenario.get("entry_zone_low"))
    if low is None:
        low = safe_float(forecast_data.get("entry_zone_low"))
    high = safe_float(scenario.get("entry_zone_high"))
    if high is None:
        high = safe_float(forecast_data.get("entry_zone_high"))
    stop = safe_float(scenario.get("stop_loss"))
    tp1 = safe_float(scenario.get("take_profit_1"))
    tp2 = safe_float(scenario.get("take_profit_2"))
    tp3 = safe_float(scenario.get("take_profit_3"))
    atr = safe_float(forecast_data.get("atr"))
    if atr is None:
        atr = safe_float(report.get("atr14"))
    if None in (price, low, high, stop, tp1, tp2, tp3, atr) or price <= 0 or low <= 0 or high <= low or atr <= 0:
        return False, "FINAL_PRICE_OR_LEVELS_INVALID"

    forecast_low = safe_float(forecast_data.get("entry_zone_low"))
    forecast_high = safe_float(forecast_data.get("entry_zone_high"))
    if (forecast_low is None or forecast_high is None
            or forecast_high < low - 0.15 * atr or forecast_low > high + 0.15 * atr):
        return False, "FINAL_FORECAST_ENTRY_ZONE_MISMATCH"
    if side == "LONG":
        if not stop < low <= high < tp1 < tp2 < tp3:
            return False, "FINAL_LONG_LEVEL_GEOMETRY_INVALID"
        if price <= stop:
            return False, "FINAL_LONG_INVALIDATED_AT_STOP"
        if price >= tp1:
            return False, "FINAL_LONG_TP1_ALREADY_REACHED"
        if price < low - 0.15 * atr:
            return False, "FINAL_LONG_PRICE_FELL_BELOW_ENTRY_ZONE"
        if price > high + max(0.35 * atr, price * 0.001):
            return False, "FINAL_LONG_ENTRY_TOO_LATE_OUTSIDE_ZONE"
        structure = report.get("market_structure") if isinstance(report.get("market_structure"), dict) else {}
        event = str(structure.get("event") or "").upper()
        opposing_levels = report.get("resistance_levels")
        nearest_opposing = min(
            (level for value in (opposing_levels if isinstance(opposing_levels, (list, tuple)) else [])
             if (level := safe_float(value)) is not None and level > price),
            default=None,
        )
        if nearest_opposing is not None and nearest_opposing < tp1 and not any(
            token in event for token in ("BOS_BULLISH", "MSS_BULLISH")
        ):
            return False, "FINAL_LONG_RESISTANCE_BEFORE_TP1"
    else:
        if not stop > high >= low > tp1 > tp2 > tp3:
            return False, "FINAL_SHORT_LEVEL_GEOMETRY_INVALID"
        if price >= stop:
            return False, "FINAL_SHORT_INVALIDATED_AT_STOP"
        if price <= tp1:
            return False, "FINAL_SHORT_TP1_ALREADY_REACHED"
        if price > high + 0.15 * atr:
            return False, "FINAL_SHORT_PRICE_ROSE_ABOVE_ENTRY_ZONE"
        if price < low - max(0.35 * atr, price * 0.001):
            return False, "FINAL_SHORT_ENTRY_TOO_LATE_OUTSIDE_ZONE"
        structure = report.get("market_structure") if isinstance(report.get("market_structure"), dict) else {}
        event = str(structure.get("event") or "").upper()
        opposing_levels = report.get("support_levels")
        nearest_opposing = max(
            (level for value in (opposing_levels if isinstance(opposing_levels, (list, tuple)) else [])
             if (level := safe_float(value)) is not None and level < price),
            default=None,
        )
        if nearest_opposing is not None and nearest_opposing > tp1 and not any(
            token in event for token in ("BOS_BEARISH", "MSS_BEARISH")
        ):
            return False, "FINAL_SHORT_SUPPORT_BEFORE_TP1"

    # Prevent a technically valid but economically late signal: the live price
    # must not have consumed 60% or more of the planned entry-to-TP1 path.
    # This is direction-aware and independent of the ATR zone-edge allowance.
    planned_entry = safe_float(scenario.get("entry_price"))
    tp1_path_progress_pct = impulse_forecast_component.favorable_tp1_progress_pct(
        side, planned_entry, price, tp1
    )
    if tp1_path_progress_pct is None:
        return False, "FINAL_PLANNED_ENTRY_TO_TP1_PATH_INVALID"
    if tp1_path_progress_pct >= 60.0:
        return False, "FINAL_TP1_PATH_ALREADY_CONSUMED_ENTRY_TOO_LATE"

    # Recalculate remaining potential from the live price, not the earlier
    # planned entry. This catches a zone-edge fill whose TP2 net R/R has decayed.
    cost_rate = TAKER_FEE_RATE + SLIPPAGE_RATE_PER_SIDE
    funding_rate = safe_float(scenario.get("funding_rate"))
    if funding_rate is None:
        funding_rate = 0.0
    funding_intervals = safe_float(scenario.get("funding_settlements_assumed"))
    if funding_intervals is None or funding_intervals <= 0:
        funding_intervals = float(FUNDING_SETTLEMENTS_ASSUMED)
    funding_cost = price * funding_rate * funding_intervals * (1.0 if side == "LONG" else -1.0)
    risk_unit = abs(price - stop) + price * cost_rate + stop * cost_rate + max(funding_cost, 0.0)
    net_reward_tp2 = abs(tp2 - price) - price * cost_rate - tp2 * cost_rate - funding_cost
    net_rr_tp2 = net_reward_tp2 / risk_unit if risk_unit > 0 else None
    scenario["final_net_reward_to_risk_tp2"] = round(net_rr_tp2, 8) if net_rr_tp2 is not None else None
    if net_reward_tp2 <= 0 or net_rr_tp2 is None or net_rr_tp2 < MIN_REWARD_TO_RISK:
        return False, "FINAL_NET_RR_BELOW_MINIMUM"
    remaining_target_pcts = {
        "TP1": abs(tp1 - price) / price * 100.0,
        "TP2": abs(tp2 - price) / price * 100.0,
        "TP3": abs(tp3 - price) / price * 100.0,
    }
    for target, floor, label in (
        (tp1, MIN_TP1_PRICE_MOVE_PCT, "TP1"),
        (tp2, MIN_TP2_PRICE_MOVE_PCT, "TP2"),
        (tp3, MIN_TP3_PRICE_MOVE_PCT, "TP3"),
    ):
        remaining_pct = abs(target - price) / price * 100.0
        if remaining_pct < floor:
            return False, f"FINAL_{label}_REMAINING_POTENTIAL_TOO_SMALL"
    risk_flags = [str(item) for item in (crowding_gate.get("risk_flags") or [])]
    scenario["final_entry_timing_metrics"] = {
        "impulse_start_price": impulse_origin,
        "impulse_target_price": impulse_target,
        "predicted_counter_impulse_move_pct": predicted_counter_move_pct,
        "counter_impulse_move_progress_pct": current_counter_progress_pct,
        "max_counter_impulse_move_progress_pct": max_counter_progress_pct,
        "counter_impulse_move_remaining_pct": remaining_counter_move_pct,
        "distance_from_impulse_start_pct": abs(price - impulse_origin) / impulse_origin * 100.0,
        "max_distance_from_impulse_start_pct": safe_float(forecast_data.get("max_distance_from_impulse_start_pct")),
        "distance_to_impulse_target_pct": safe_float(forecast_data.get("distance_to_impulse_target_pct")),
        "planned_entry_to_tp1_path_progress_pct": tp1_path_progress_pct,
        "remaining_trade_potential_tp1_pct": remaining_target_pcts["TP1"],
        "remaining_trade_potential_tp2_pct": remaining_target_pcts["TP2"],
        "remaining_trade_potential_tp3_pct": remaining_target_pcts["TP3"],
        "live_net_rr_tp2": net_rr_tp2,
        "nearest_opposing_level": crowding_gate.get("nearest_opposing_level"),
        "nearest_opposing_distance_atr": crowding_gate.get("distance_atr"),
        "atr": atr,
        "rsi14": safe_float(report.get("rsi14")),
        "stochastic": safe_float(report.get("stochastic")),
        "volume_ratio": safe_float(report.get("volume_ratio")),
        "correction_risk_flags": risk_flags,
        "correction_risk_score": len(risk_flags),
        "correction_risk_score_type": "HEURISTIC_FLAG_COUNT_NOT_CALIBRATED_PROBABILITY",
    }
    return True, "FINAL_PRETELEGRAM_MARKET_CHECK_PASSED"



def _is_same_active_impulse_episode(existing_record: Any, new_forecast: Any, trade_direction: str) -> bool:
    """Keep lifecycle progress only while the same validated 1m counter-impulse episode remains active."""
    if not isinstance(existing_record, dict) or not isinstance(new_forecast, dict):
        return False
    previous_state = existing_record.get("state")
    previous_forecast = existing_record.get("forecast")
    if not isinstance(previous_state, dict) or not isinstance(previous_forecast, dict):
        return False
    if str(previous_state.get("status") or "").upper() not in (
        "PREPARED", "APPROACHING", "WAITING_FOR_PULLBACK", "CONFIRMED"
    ):
        return False
    side = str(trade_direction or "").upper().replace(" BIAS", "").strip()
    previous_side = str(existing_record.get("trade_direction") or "").upper().replace(" BIAS", "").strip()
    new_side = str(new_forecast.get("trade_direction") or side).upper().replace(" BIAS", "").strip()
    previous_signature = str(previous_forecast.get("impulse_signature") or "").strip()
    new_signature = str(new_forecast.get("impulse_signature") or "").strip()
    # Missing signatures cannot prove episode identity; fail closed and start a
    # fresh lifecycle rather than accidentally carrying an unrelated pullback.
    return bool(
        side in ("LONG", "SHORT")
        and previous_side == side
        and new_side == side
        and previous_signature
        and previous_signature == new_signature
    )

def _record_scenario(report: dict) -> str:
    scenario = report.get("profitability_scenario")
    if not isinstance(scenario, dict) or scenario.get("scenario_created") is not True:
        print(
            "TELEGRAM SIGNAL NOT QUEUED | "
            f"{report.get('symbol', 'UNKNOWN')} | {report.get('timeframe', 'UNKNOWN')} | "
            f"reason=SCENARIO_NOT_CREATED | signal_approved={report.get('signal_approved')} | "
            f"final_approved={report.get('final_approved')} | final_status={report.get('final_status')}"
        )
        return "SCENARIO_NOT_CREATED"
    state = _load_runtime_state()
    symbol = str(report.get("symbol") or "").upper()
    report_direction = str(report.get("direction") or "").strip().upper().replace(" BIAS", "")
    open_position = _find_open_confirmed_position(symbol, state)
    with RUNTIME_STATE_LOCK:
        pending_map_snapshot = copy.deepcopy(state.get("pending_reversal_scans", {}))
    pending_reversal, reversal_match_status = _select_pending_reversal(
        pending_map_snapshot, symbol, report_direction)
    if open_position and (
        not pending_reversal
        or str(pending_reversal.get("position_id") or "") != str(open_position.get("position_id") or "")
    ):
        print(
            f"TELEGRAM SIGNAL SUPPRESSED | {symbol} | "
            f"reason=OPEN_POSITION_ALREADY_MONITORED_WITHOUT_MATCHED_REVERSAL | "
            f"position_id={open_position.get('position_id')}"
        )
        return "OPEN_POSITION_ALREADY_MONITORED"
    if reversal_match_status == "REVERSAL_ASSOCIATION_AMBIGUOUS":
        print(f"REVERSAL SCAN DEFERRED: {symbol} has multiple pending positions requiring {report_direction}; association is ambiguous")
        return reversal_match_status
    if reversal_match_status == "REVERSAL_DIRECTION_NOT_CONFIRMED":
        print(f"REVERSAL SCAN: {symbol} direction {report_direction} does not match pending reversal direction; no opposite signal issued")
        return reversal_match_status
    reversal_position_id = str(pending_reversal.get("position_id")) if pending_reversal else None
    # Last fail-safe before Telegram delivery: do not send a normal entry if
    # the latest persisted 1m warning still points strongly the other way.
    # Position-linked reversal scans are handled separately and remain eligible.
    pullback_context = report.get("pullback_entry_context") if isinstance(report.get("pullback_entry_context"), dict) else {}
    validated_pullback = pullback_context.get("status") == "CANDIDATE_CORRECTIVE_PULLBACK"
    if not reversal_position_id and not validated_pullback and _active_early_market_warning_opposes(
        state, symbol, report_direction
    ):
        with RUNTIME_STATE_LOCK:
            warning_state = copy.deepcopy(
                (state.get("decision_history", {}).get(symbol, {}) or {}).get("early_market_warning_state", {})
            )
        print(
            f"TELEGRAM SIGNAL SUPPRESSED | {symbol} | "
            f"reason=ACTIVE_OPPOSITE_1M_EARLY_WARNING | "
            f"candidate={report_direction} | warning={warning_state.get('direction')} "
            f"stage={warning_state.get('stage')} clear_count={warning_state.get('clear_count')}"
        )
        return "ACTIVE_OPPOSITE_EARLY_MARKET_WARNING"
    # A matched reversal scenario is explicitly tied to the still-open source
    # position. Ordinary entry scenarios remain blocked for every open symbol.
    if reversal_position_id:
        with RUNTIME_STATE_LOCK:
            source_position = state.get("positions", {}).get(reversal_position_id)
            if (not isinstance(source_position, dict) or source_position.get("status") != "OPEN"
                    or source_position.get("confirmed_by_user") is not True):
                state.setdefault("pending_reversal_scans", {}).pop(reversal_position_id, None)
                _save_runtime_state()
                return "REVERSAL_SOURCE_POSITION_NOT_OPEN"
            if source_position.get("reversal_scenario_id"):
                state.setdefault("pending_reversal_scans", {}).pop(reversal_position_id, None)
                _save_runtime_state()
                return "REVERSAL_SCENARIO_ALREADY_ISSUED"
    if pending_reversal and report.get("direction") != pending_reversal.get("expected_direction"):
        print(f"REVERSAL SCAN: {symbol} direction {report.get('direction')} does not confirm required {pending_reversal.get('expected_direction')}; no opposite signal issued")
        return "REVERSAL_DIRECTION_NOT_CONFIRMED"
    # The lifecycle state is authoritative for the final 1m confirmation.
    # The forecast definition may remain PREPARED while the persisted state has
    # advanced through zone touch and the later exhaustion/recovery candle.
    stored_forecasts = state.get("impulse_forecasts") if isinstance(state.get("impulse_forecasts"), dict) else {}
    stored_record = stored_forecasts.get(symbol)
    stored_forecast = stored_record.get("forecast") if isinstance(stored_record, dict) else None
    stored_state = stored_record.get("state") if isinstance(stored_record, dict) else None
    if (isinstance(stored_state, dict)
            and str(stored_state.get("trade_direction") or "").upper() == report_direction
            and str(stored_state.get("status") or "").upper() == "CONFIRMED"
            and stored_state.get("pullback_confirmation_basis") ==
            "CLOSED_1M_EXHAUSTION_REJECTION_THEN_DIRECTIONAL_BREAK"):
        report["impulse_forecast"] = copy.deepcopy(stored_state)
        report["entry_confirmation_state"] = "1M_PULLBACK_CONFIRMED"
        report["entry_confirmation_timestamp"] = stored_state.get("confirmed_candle_timestamp")
        report["entry_confirmation_price"] = stored_state.get("current_price")
    elif not isinstance(report.get("impulse_forecast"), dict):
        if (isinstance(stored_forecast, dict) and isinstance(stored_state, dict)
                and str(stored_forecast.get("trade_direction") or "").upper() == report_direction
                and str(stored_state.get("status") or "").upper() in
                ("PREPARED", "APPROACHING", "WAITING_FOR_PULLBACK")):
            report["impulse_forecast"] = copy.deepcopy(stored_forecast)
        else:
            print(f"TELEGRAM SIGNAL SUPPRESSED | {symbol} | reason=MANDATORY_1M_ENTRY_FORECAST_MISSING")
            return "ENTRY_FORECAST_REQUIRED"
    forecast_ok, forecast_reason = _valid_final_entry_forecast(report, scenario)
    if not forecast_ok:
        print(f"TELEGRAM SIGNAL SUPPRESSED | {symbol} | reason={forecast_reason}")
        return "ENTRY_FORECAST_INVALID"
    material = "|".join(str(x) for x in (report.get("symbol"), report.get("timeframe"), report.get("direction"),
        scenario.get("entry_price"), scenario.get("stop_loss"), scenario.get("take_profit_2"),
        f"REVERSAL:{reversal_position_id}" if reversal_position_id else "NORMAL"))
    scenario_key = hashlib.sha256(material.encode("utf-8")).hexdigest()[:24]
    now = utc_now()
    with RUNTIME_STATE_LOCK:
        active_match = next(((sid, item) for sid, item in state["scenarios"].items()
                             if isinstance(item, dict) and item.get("scenario_key", sid) == scenario_key
                             and item.get("lifecycle_status") in ("WAITING_FOR_ENTRY", "ENTRY_ZONE_ACTIVE")), None)
        if active_match is not None:
            scenario_id, existing = active_match
            created_at = existing.get("created_at") or report.get("timestamp_utc") or now
            lifecycle_status = existing.get("lifecycle_status", "WAITING_FOR_ENTRY")
        else:
            scenario_id = scenario_key if scenario_key not in state["scenarios"] else hashlib.sha256(
                f"{scenario_key}|{now}|{uuid.uuid4().hex}".encode("utf-8")).hexdigest()[:24]
            existing = None
            created_at = report.get("timestamp_utc") or now
            lifecycle_status = scenario.get("entry_state") if scenario.get("entry_state") in ("WAITING_FOR_ENTRY", "ENTRY_ZONE_ACTIVE") else "WAITING_FOR_ENTRY"
        scenario["scenario_created_at"] = created_at
        try:
            created_dt = datetime.fromisoformat(str(created_at).replace("Z", "+00:00"))
            if created_dt.tzinfo is None:
                created_dt = created_dt.replace(tzinfo=timezone.utc)
            else:
                created_dt = created_dt.astimezone(timezone.utc)
            report["scenario_expires_at"] = (created_dt + timedelta(hours=SCENARIO_MAX_AGE_HOURS)).isoformat()
        except (TypeError, ValueError, OverflowError):
            report["scenario_expires_at"] = None
        snapshot = {"scenario_id": scenario_id, "scenario_key": scenario_key,
                    "symbol": report.get("symbol"), "timeframe": report.get("timeframe"),
                    "direction": report.get("direction"), "created_at": created_at,
                    "status": scenario.get("scenario_status"), "entry_state": scenario.get("entry_state"),
                    "lifecycle_status": lifecycle_status, "scenario": copy.deepcopy(scenario),
                    "entry_confirmation_state": "WAITING_FOR_RETEST",
                    "entry_retest_timestamp": None,
                    "entry_last_processed_candle_timestamp": None,
                    "entry_confirmation_notified": False,
                    "signal_approved": report.get("signal_approved"),
                    "final_approved": report.get("final_approved"), "updated_at": now,
                     "signal_performance": {
                         **_build_signal_performance_snapshot(report, scenario, created_at),
                         "preentry_lifecycle_status": lifecycle_status,
                     }}
        if reversal_position_id:
            snapshot["reversal_of_position_id"] = reversal_position_id
            snapshot["scenario"]["reversal_of_position_id"] = reversal_position_id
            report["reversal_of_position_id"] = reversal_position_id
        superseded_scenarios = (
            _supersede_active_preentry_scenarios(state, symbol, report.get("timeframe"), scenario_id, now)
            if existing is None and report.get("signal_approved") is True and report.get("final_approved") is True
            else []
        )
        if isinstance(existing, dict):
            for field in ("position_id", "cancel_reason", "last_price",
                          "entry_approach_notified", "entry_approach_status",
                          "entry_approach_price", "entry_approach_notified_at",
                          "entry_confirmation_state", "entry_retest_timestamp",
                          "entry_retest_close_timestamp", "entry_retest_timeframe",
                          "entry_last_processed_candle_timestamp", "entry_last_processed_candle_timestamps",
                          "entry_confirmation_notified", "entry_condition_confirmed_at",
                          "entry_condition_confirmed_price", "entry_retest_candle_close", "signal_performance"):
                if field in existing:
                    snapshot[field] = existing[field]
        state["scenarios"][scenario_id] = snapshot
        alert_key = f"scenario:{scenario_id}"
        prior_alert = state["alerted"].get(alert_key)
        prior_status = prior_alert.get("status") if isinstance(prior_alert, dict) else prior_alert
        retry_allowed = True
        if prior_status == "PENDING" and isinstance(prior_alert, dict):
            try:
                last_attempt = datetime.fromisoformat(str(prior_alert.get("updated_at")).replace("Z", "+00:00"))
                if last_attempt.tzinfo is None:
                    last_attempt = last_attempt.replace(tzinfo=timezone.utc)
                retry_allowed = (datetime.now(timezone.utc) - last_attempt).total_seconds() >= ALERT_RETRY_INTERVAL_SECONDS
            except Exception:
                retry_allowed = True
        telegram_eligible = (
            report.get("signal_approved") is True
            and report.get("final_approved") is True
            and report.get("signal_status") == "CANDIDATE"
            and report.get("critic_available") is True
            and report.get("financial_scenario_valid") is True
            and report.get("final_status") in ("APPROVED", "APPROVED_WITH_WARNINGS")
            and scenario.get("scenario_created") is True
            and scenario.get("approved") is True
            and scenario.get("signal_approved") is True
            and scenario.get("scenario_status") == "APPROVED"
        )
        gate_values = {
            "signal_approved": report.get("signal_approved") is True,
            "final_approved": report.get("final_approved") is True,
            "signal_status_candidate": report.get("signal_status") == "CANDIDATE",
            "critic_available": report.get("critic_available") is True,
            "financial_scenario_valid": report.get("financial_scenario_valid") is True,
            "final_status_approved": report.get("final_status") in ("APPROVED", "APPROVED_WITH_WARNINGS"),
            "scenario_created": scenario.get("scenario_created") is True,
            "scenario_approved": scenario.get("approved") is True,
            "scenario_signal_approved": scenario.get("signal_approved") is True,
            "scenario_status_approved": scenario.get("scenario_status") == "APPROVED",
        }
        failed_gates = [name for name, passed in gate_values.items() if not passed]
        failed_retry_ready = True
        if telegram_eligible and prior_status == "FAILED":
            # A definite failure is safe to retry; an ambiguous UNKNOWN is not.
            # Re-arm Telegram's own durable queue row before resubmitting the same
            # idempotency key, otherwise its terminal FAILED row would reject it.
            try:
                retry_info = telegram_component.retry_failed_notification(alert_key)
                retry_status = str(retry_info.get("status") or "UNKNOWN")
                failed_retry_ready = (
                    retry_info.get("updated") is True
                    or retry_status == "NOT_FOUND"
                    or (retry_status == "NOT_FAILED" and retry_info.get("current_status") in ("QUEUED", "PROCESSING", "SENT"))
                )
                if not failed_retry_ready:
                    print(f"TELEGRAM FAILED-DELIVERY RETRY BLOCKED | {report.get('symbol')} | {report.get('timeframe')} | status={retry_status} | current={retry_info.get('current_status')}")
            except Exception as retry_exc:
                failed_retry_ready = False
                print(f"TELEGRAM FAILED-DELIVERY RETRY ERROR | {report.get('symbol')} | {report.get('timeframe')} | {type(retry_exc).__name__}: {retry_exc}")
        should_notify = (
            telegram_eligible
            and prior_status not in ("SENT", "CONSOLE_ONLY", "UNKNOWN", "FORECAST_CANCELLED")
            and retry_allowed
            and failed_retry_ready
        )
        forecast_pending = False
        prepared_payload = None
        impulse_forecast = report.get("impulse_forecast")
        forecast_source = report.get("one_minute_forecast_source")
        impulse_event = report.get("early_market_warning")
        if (telegram_eligible and isinstance(impulse_forecast, dict) and not reversal_position_id
                and prior_status not in ("SENT", "CONSOLE_ONLY", "UNKNOWN", "FORECAST_CANCELLED")):
            try:
                initial_forecast_state, initial_forecast_events = impulse_forecast_component.advance_impulse_forecast(
                    {}, impulse_forecast, forecast_source if isinstance(forecast_source, dict) else {},
                    impulse_event if isinstance(impulse_event, dict) else None,
                )
            except Exception as forecast_exc:
                initial_forecast_state, initial_forecast_events = {}, []
                report.setdefault("warnings", []).append(
                    f"1m forecast lifecycle initialization failed: {type(forecast_exc).__name__}"
                )
            if initial_forecast_state.get("status") == "PREPARED":
                forecast_id = str(impulse_forecast.get("forecast_id") or "")
                forecast_records = state.setdefault("impulse_forecasts", {})
                existing_forecast_record = forecast_records.get(symbol)
                existing_forecast_status = (
                    existing_forecast_record.get("state", {}).get("status")
                    if isinstance(existing_forecast_record, dict)
                    and isinstance(existing_forecast_record.get("state"), dict) else None
                )
                same_forecast = (
                    isinstance(existing_forecast_record, dict)
                    and str(existing_forecast_record.get("forecast_id") or "") == forecast_id
                )
                same_impulse_episode = _is_same_active_impulse_episode(
                    existing_forecast_record, impulse_forecast, report_direction
                )
                if same_forecast and same_impulse_episode and existing_forecast_status == "CONFIRMED":
                    # 1m confirms timing only. The next unified 5m scan must
                    # revalidate current MTF/structure, scenario identity and
                    # fresh price before the final Telegram card can be queued.
                    forecast_pending = False
                    forecast_record = existing_forecast_record
                    pending_payload = forecast_record.get("pending_signal_payload")
                    pending_scenario_id = (
                        str(pending_payload.get("scenario_id") or "")
                        if isinstance(pending_payload, dict) else ""
                    )
                    same_scenario = (
                        str(forecast_record.get("scenario_id") or "") == str(scenario_id)
                        and pending_scenario_id == str(scenario_id)
                    )
                    if not same_scenario:
                        should_notify = False
                        forecast_record["pending_signal_payload"] = None
                        forecast_record["signal_delivery_status"] = "CANCELLED_SUPERSEDED_SCENARIO"
                        state.setdefault("alerted", {})[alert_key] = {
                            "status": "FORECAST_CANCELLED", "updated_at": now,
                            "reason": "SCENARIO_SUPERSEDED_BEFORE_FINAL_MTF_REVALIDATION",
                        }
                    else:
                        confirmed_forecast_state = (
                            forecast_record.get("state")
                            if isinstance(forecast_record.get("state"), dict) else None
                        )
                        market_ok, market_reason = _final_pretelegram_market_gate(
                            report, scenario, report_direction, confirmed_forecast_state
                        )
                        if not market_ok:
                            should_notify = False
                            forecast_record["pending_signal_payload"] = None
                            forecast_record["signal_delivery_status"] = "SUPPRESSED_FINAL_MARKET_GATE"
                            forecast_record["final_market_gate_reason"] = market_reason
                            state.setdefault("alerted", {})[alert_key] = {
                                "status": "FORECAST_CANCELLED", "updated_at": now,
                                "reason": market_reason,
                            }
                        else:
                            # Carry the exact confirmed lifecycle snapshot into
                            # the unconditional last gate below. Reusing the
                            # earlier PREPARED report object here would fail the
                            # final pullback-confirmation check.
                            impulse_forecast = copy.deepcopy(confirmed_forecast_state)
                            report["impulse_forecast"] = copy.deepcopy(confirmed_forecast_state)
                            forecast_record["signal_delivery_status"] = "FINAL_MTF_REVALIDATED"
                            forecast_record["final_mtf_revalidated_at"] = now
                            forecast_record["pending_signal_payload"]["impulse_forecast"] = copy.deepcopy(
                                confirmed_forecast_state
                            )
                            forecast_record["pending_signal_payload"]["profitability_scenario"] = copy.deepcopy(
                                scenario
                            )
                            forecast_record["pending_signal_payload"]["multi_timeframe_alignment"] = copy.deepcopy(
                                report.get("multi_timeframe_alignment")
                            )
                            forecast_record["pending_signal_payload"]["decisions_report"] = copy.deepcopy(
                                report.get("decisions_report")
                            )
                elif same_impulse_episode and existing_forecast_status in ("PREPARED", "APPROACHING", "WAITING_FOR_PULLBACK"):
                    forecast_pending = True
                    forecast_record = existing_forecast_record
                    pending_scenario = copy.deepcopy(scenario)
                    pending_scenario["scenario_id"] = scenario_id
                    forecast_record["pending_signal_payload"] = {
                        "symbol": report.get("symbol"), "timeframe": report.get("timeframe"),
                        "timeframe_minutes": report.get("timeframe_minutes"), "direction": report.get("direction"),
                        "scenario_id": scenario_id, "signal_approved": report.get("signal_approved"),
                        "final_approved": report.get("final_approved"), "signal_status": report.get("signal_status"),
                        "critic_available": report.get("critic_available"),
                        "financial_scenario_valid": report.get("financial_scenario_valid"),
                        "final_status": report.get("final_status"),
                        "profitability_scenario": pending_scenario,
                        "impulse_forecast": copy.deepcopy(impulse_forecast),
                        "entry_confirmation_state": "WAITING_FOR_1M_PULLBACK",
                        "multi_timeframe_alignment": copy.deepcopy(report.get("multi_timeframe_alignment")),
                        "decisions_report": copy.deepcopy(report.get("decisions_report")),
                    }
                    forecast_record["pending_signal_dedupe_key"] = alert_key
                    forecast_record["scenario_id"] = scenario_id
                else:
                    forecast_pending = True
                    pending_scenario = copy.deepcopy(scenario)
                    pending_scenario["scenario_id"] = scenario_id
                    pending_signal_payload = {
                        "symbol": report.get("symbol"), "timeframe": report.get("timeframe"),
                        "timeframe_minutes": report.get("timeframe_minutes"), "direction": report.get("direction"),
                        "scenario_id": scenario_id, "signal_approved": report.get("signal_approved"),
                        "final_approved": report.get("final_approved"), "signal_status": report.get("signal_status"),
                        "critic_available": report.get("critic_available"),
                        "financial_scenario_valid": report.get("financial_scenario_valid"),
                        "final_status": report.get("final_status"),
                        "profitability_scenario": pending_scenario,
                        "impulse_forecast": copy.deepcopy(impulse_forecast),
                        "entry_confirmation_state": "WAITING_FOR_1M_PULLBACK",
                        "multi_timeframe_alignment": copy.deepcopy(report.get("multi_timeframe_alignment")),
                        "decisions_report": copy.deepcopy(report.get("decisions_report")),
                    }
                    forecast_record = {
                        "forecast_id": forecast_id, "symbol": symbol,
                        "trade_direction": report_direction, "forecast": copy.deepcopy(impulse_forecast),
                        "state": copy.deepcopy(initial_forecast_state),
                        "pending_signal_payload": pending_signal_payload,
                        "pending_signal_dedupe_key": alert_key, "scenario_id": scenario_id,
                        "signal_delivery_status": "WAITING_FOR_1M_PULLBACK", "created_at": now,
                        "prepared_event_sent": False,
                    }
                    forecast_records[symbol] = forecast_record
                    stats_map = state.setdefault("impulse_forecast_statistics", {})
                    prior_stats = stats_map.get(symbol) if isinstance(stats_map.get(symbol), dict) else {}
                    stats_map[symbol] = impulse_forecast_component.update_forecast_statistics(
                        prior_stats, initial_forecast_events
                    )
                    prepared_payload = {
                        "scenario_id": scenario_id, "symbol": symbol, "direction": report_direction,
                        "forecast_id": impulse_forecast.get("forecast_id"),
                        "forecast_validated": True, "signal_approved": True,
                        "impulse_direction": impulse_forecast.get("impulse_direction"),
                        "impulse_target_low": impulse_forecast.get("impulse_target_low"),
                        "impulse_target_high": impulse_forecast.get("impulse_target_high"),
                        "entry_zone_low": impulse_forecast.get("entry_zone_low"),
                        "entry_zone_high": impulse_forecast.get("entry_zone_high"),
                        "invalidation_price": impulse_forecast.get("invalidation_price"),
                        "fibonacci_selected_ratio": impulse_forecast.get("fibonacci_selected_ratio"),
                        "fibonacci_selected_price": impulse_forecast.get("fibonacci_selected_price"),
                        "fibonacci_extension_context_levels": impulse_forecast.get("fibonacci_extension_context_levels"),
                        "reason": "Предварительная структурная зона по 1m; это не подтверждённый торговый сигнал.",
                    }
                if forecast_pending:
                    should_notify = False
                    state.setdefault("alerted", {})[alert_key] = {
                        "status": "DEFERRED_1M_PULLBACK", "updated_at": now
                    }
        if should_notify:
            # One mandatory, unconditional last market gate for every path
            # (including scenarios without a 1m forecast). The forecast path
            # above is rechecked here too, immediately before queue intent.
            market_ok, market_reason = _final_pretelegram_market_gate(
                report, scenario, report_direction, impulse_forecast if isinstance(impulse_forecast, dict) else None
            )
            if not market_ok:
                should_notify = False
                state.setdefault("alerted", {})[alert_key] = {
                    "status": "FORECAST_CANCELLED", "updated_at": now, "reason": market_reason,
                }
                print(f"TELEGRAM SIGNAL SUPPRESSED | {symbol} | reason={market_reason}")
            elif not reversal_position_id and _find_open_confirmed_position(symbol, state):
                should_notify = False
                print(f"TELEGRAM SIGNAL SUPPRESSED | {symbol} | reason=OPEN_POSITION_APPEARED_BEFORE_DELIVERY")
            elif reversal_position_id:
                current_position = state.get("positions", {}).get(reversal_position_id)
                if (not isinstance(current_position, dict) or current_position.get("status") != "OPEN"
                        or current_position.get("confirmed_by_user") is not True):
                    should_notify = False
                    print(f"TELEGRAM SIGNAL SUPPRESSED | {symbol} | reason=REVERSAL_SOURCE_POSITION_NO_LONGER_OPEN")
        if not telegram_eligible:
            print(f"TELEGRAM SIGNAL NOT QUEUED | {report.get('symbol')} | {report.get('timeframe')} | failed_gates={','.join(failed_gates)}")
        elif not should_notify:
            print(f"TELEGRAM SIGNAL NOT QUEUED | {report.get('symbol')} | {report.get('timeframe')} | reason=DEDUPLICATED_OR_RETRY_WAIT | prior_status={prior_status}")
        if should_notify:
            # Persist intent before network delivery to reduce duplicate alerts after a crash.
            state["alerted"][alert_key] = {"status": "PENDING", "updated_at": now}
        if len(state["scenarios"]) > 2000:
            ordered = sorted(state["scenarios"].items(), key=lambda item: str(item[1].get("updated_at", "")))
            protected = {scenario_id} | {str(p.get("scenario_id")) for p in state["positions"].values() if isinstance(p, dict)}
            for old_id, _ in ordered:
                if len(state["scenarios"]) <= 2000:
                    break
                if old_id not in protected:
                    state["scenarios"].pop(old_id, None)
        if len(state["alerted"]) > 10000:
            def alert_time(item):
                value = item[1]
                return str(value.get("updated_at", "")) if isinstance(value, dict) else ""
            old_alerts = sorted(state["alerted"].items(), key=alert_time)
            for old_key, _ in old_alerts[:len(state["alerted"]) - 10000]:
                state["alerted"].pop(old_key, None)
        persistence_ok = True
        try:
            _save_runtime_state()
        except Exception as exc:
            persistence_ok = False
            report.setdefault("warnings", []).append(f"Scenario persistence unavailable: {type(exc).__name__}: {exc}")
            should_notify = False
            print(f"TELEGRAM SIGNAL NOT QUEUED | {report.get('symbol')} | {report.get('timeframe')} | reason=RUNTIME_STATE_PERSISTENCE_FAILED | error={type(exc).__name__}: {exc}")
    report["scenario_id"] = scenario_id
    if persistence_ok:
        for old_id, old_snapshot in superseded_scenarios:
            # The replacement scenario card communicates the new direction.
            # A separate cancellation card only duplicates noise in Telegram.
            print(f"SCENARIO SUPERSEDED | {symbol} | old={old_id} | new={scenario_id} | old_direction={old_snapshot.get('direction')}")
    if persistence_ok and existing is None and report.get("signal_approved") is True:
        try:
            decision_confidence = safe_float(report.get("decisions_report", {}).get("confidence")) if isinstance(report.get("decisions_report"), dict) else None
            memory_component.save_knowledge(
                category="market_scenario", title=f"{report.get('symbol')} {report.get('timeframe')} {report.get('direction')} scenario",
                content=json.dumps(snapshot, ensure_ascii=False, default=str),
                source_name="KRYPTOMAN AI MAIN", confidence=decision_confidence,
                metadata={"scenario_id": scenario_id, "symbol": report.get("symbol"),
                          "timeframe": report.get("timeframe"), "event_type": "scenario_candidate"},
            )
        except Exception as exc:
            report.setdefault("warnings", []).append(f"MEMORY scenario save warning: {type(exc).__name__}: {exc}")
    if persistence_ok and forecast_pending:
        if prepared_payload:
            forecast_record["prepared_zone_payload"] = copy.deepcopy(prepared_payload)
            with RUNTIME_STATE_LOCK:
                RUNTIME_STATE.setdefault("impulse_forecasts", {})[symbol] = forecast_record
                _save_runtime_state()
            print(
                f"INTERNAL PREPARED 1M ENTRY ZONE STORED | Telegram notice suppressed; "
                f"{symbol} | {report_direction} | forecast={impulse_forecast.get('forecast_id')} | "
                f"zone={prepared_payload.get('entry_zone_low')}–{prepared_payload.get('entry_zone_high')}"
            )
        print(f"TELEGRAM FINAL SIGNAL DEFERRED | {symbol} | reason=WAITING_FOR_CONFIRMED_1M_PULLBACK")
        return "FORECAST_PENDING"
    if should_notify:
        print(
            f"KRYPTOMAN AI — approved signal | {report.get('symbol')} | "
            f"{report.get('timeframe')} | {report.get('direction')} | scenario={scenario_id}"
        )
        try:
            signal_report = dict(report)
            signal_scenario = dict(scenario)
            signal_report["scenario_id"] = scenario_id
            signal_scenario["scenario_id"] = scenario_id
            signal_report["profitability_scenario"] = signal_scenario
            if reversal_position_id:
                with RUNTIME_STATE_LOCK:
                    prior_position = state.get("positions", {}).get(reversal_position_id)
                    prior_side = str(prior_position.get("side") or "").upper() if isinstance(prior_position, dict) else ""
                if prior_side in ("LONG", "SHORT"):
                    signal_report["reversal_from_direction"] = prior_side
                    signal_report["reversal_from_position_id"] = reversal_position_id
            with RUNTIME_STATE_LOCK:
                scenario_snapshot = state.get("scenarios", {}).get(str(scenario_id))
                if isinstance(scenario_snapshot, dict):
                    performance = scenario_snapshot.setdefault("signal_performance", {})
                    if isinstance(performance, dict):
                        performance["telegram_send_attempt_at"] = utc_now()
                        performance["telegram_enqueued_at"] = performance["telegram_send_attempt_at"]
                        performance["price_at_telegram_enqueue"] = safe_float(report.get("price"))
                        performance["entry_zone_at_telegram_enqueue"] = {
                            "low": safe_float(scenario.get("entry_zone_low")),
                            "high": safe_float(scenario.get("entry_zone_high")),
                        }
                        _save_runtime_state()
            telegram_future = telegram_component.send_signal_async(
                signal_report, dedupe_key=alert_key
            )
            _track_telegram_delivery(alert_key, telegram_future, "approved signal")
            immediate_result = None
            if isinstance(telegram_future, Future) and telegram_future.done():
                try:
                    immediate_result = telegram_future.result()
                except Exception as future_exc:
                    immediate_result = {"sent": False, "status": "FUTURE_ERROR",
                                        "reason": f"{type(future_exc).__name__}: {future_exc}"}
            elif isinstance(telegram_future, dict):
                immediate_result = telegram_future
            if (isinstance(immediate_result, dict)
                    and immediate_result.get("sent") is not True
                    and str(immediate_result.get("status", "")).upper() not in ("QUEUED", "PROCESSING", "PENDING")):
                immediate_status = str(immediate_result.get("status") or "UNKNOWN")
                immediate_reason = str(immediate_result.get("reason") or immediate_result.get("error") or "queue refused the notification")[:300]
                print(f"TELEGRAM SIGNAL NOT QUEUED | {report.get('symbol')} | {report.get('timeframe')} | status={immediate_status} | reason={immediate_reason}")
                report.setdefault("notifications", []).append({
                    "channel": "telegram", "status": immediate_status,
                    "dedupe_key": alert_key, "reason": immediate_reason,
                })
                return "QUEUE_REJECTED"
            print(f"TELEGRAM SIGNAL QUEUED | {report.get('symbol')} | {report.get('timeframe')} | key={alert_key}")
            report.setdefault("notifications", []).append({
                "channel": "telegram", "status": "QUEUED",
                "dedupe_key": alert_key,
            })
            if reversal_position_id:
                with RUNTIME_STATE_LOCK:
                    pending_map = state.setdefault("pending_reversal_scans", {})
                    pending_map.pop(reversal_position_id, None)
                    source_position = state.get("positions", {}).get(reversal_position_id)
                    if isinstance(source_position, dict):
                        source_position["reversal_scenario_id"] = scenario_id
                        source_position["reversal_scenario_sent_at"] = utc_now()
                    _save_runtime_state()
            return "QUEUED"
        except Exception as exc:
            report.setdefault("warnings", []).append(
                f"Telegram signal delivery warning: {type(exc).__name__}: {exc}"
            )
            try:
                with RUNTIME_STATE_LOCK:
                    state["alerted"][alert_key] = {"status": "PENDING", "updated_at": utc_now()}
                    _save_runtime_state()
            except Exception as persist_exc:
                report.setdefault("warnings", []).append(
                    f"Telegram alert state persistence warning: {type(persist_exc).__name__}: {persist_exc}"
                )
            return "ENQUEUE_ERROR"
    return "NOT_QUEUED"


def _advance_scenario_entry_confirmation(snapshot: dict, report: dict) -> bool:
    """Confirm entry timing on 1m after a zone retest; never wait for 2 new 5m closes.

    This is only an entry-condition notification. It never confirms a user
    position or submits an exchange order. Higher-timeframe direction and
    structural/risk gates must already have approved the scenario.
    """
    timeframe = report.get("timeframe")
    if timeframe != "1m" or not isinstance(snapshot, dict):
        return False
    candle = report.get("last_closed_candle")
    if not isinstance(candle, dict):
        return False
    try:
        candle_ts = int(candle.get("timestamp"))
    except (TypeError, ValueError, OverflowError):
        return False
    if candle_ts <= 0:
        return False
    processed = snapshot.get("entry_last_processed_candle_timestamps")
    if not isinstance(processed, dict):
        processed = {}
    prior_ts = processed.get("1m")
    try:
        if prior_ts is not None and candle_ts <= int(prior_ts):
            return False
    except (TypeError, ValueError, OverflowError):
        return False
    if snapshot.get("entry_confirmation_state") == "CONFIRMED":
        return False
    processed["1m"] = candle_ts
    snapshot["entry_last_processed_candle_timestamps"] = processed
    if snapshot.get("lifecycle_status") not in ("WAITING_FOR_ENTRY", "ENTRY_ZONE_ACTIVE"):
        return False
    scenario = snapshot.get("scenario")
    if not isinstance(scenario, dict):
        return False
    low_zone = safe_float(scenario.get("entry_zone_low"))
    high_zone = safe_float(scenario.get("entry_zone_high"))
    open_price = safe_float(candle.get("open"))
    high_price = safe_float(candle.get("high"))
    low_price = safe_float(candle.get("low"))
    close_price = safe_float(candle.get("close"))
    if (None in (low_zone, high_zone, open_price, high_price, low_price, close_price)
            or low_zone <= 0 or high_zone <= low_zone
            or low_price <= 0 or high_price < low_price
            or not (low_price <= min(open_price, close_price) <= max(open_price, close_price) <= high_price)):
        return False
    direction = str(snapshot.get("direction") or "").upper()
    touched_zone = low_price <= high_zone and high_price >= low_zone
    state = str(snapshot.get("entry_confirmation_state") or "WAITING_FOR_RETEST")
    if state == "WAITING_FOR_RETEST" and touched_zone:
        snapshot["entry_confirmation_state"] = "RETEST_SEEN"
        snapshot["entry_retest_timestamp"] = candle_ts
        snapshot["entry_retest_close_timestamp"] = candle_ts + 60
        snapshot["entry_retest_candle_close"] = close_price
        snapshot["entry_retest_timeframe"] = "1m"
        return False
    if state != "RETEST_SEEN":
        return False
    try:
        retest_close_ts = int(snapshot.get("entry_retest_close_timestamp"))
    except (TypeError, ValueError, OverflowError):
        try:
            retest_close_ts = int(snapshot.get("entry_retest_timestamp")) + 60
        except (TypeError, ValueError, OverflowError):
            return False
    # A distinct, later closed 1m candle is the entry-timing confirmation.
    # No 5m candle-close dependency or volume-ratio threshold is imposed here.
    candle_close_ts = candle_ts + 60
    if candle_close_ts <= retest_close_ts:
        return False
    if direction == "LONG BIAS":
        confirmed = close_price > high_zone and close_price > open_price
    elif direction == "SHORT BIAS":
        confirmed = close_price < low_zone and close_price < open_price
    else:
        confirmed = False
    if not confirmed:
        return False
    snapshot["entry_confirmation_state"] = "CONFIRMED"
    snapshot["entry_condition_confirmed_at"] = utc_now()
    snapshot["entry_condition_confirmed_price"] = close_price
    snapshot["entry_condition_confirmed_timeframe"] = "1m"
    return True


def _update_impulse_forecast_lifecycle(report: dict) -> None:
    """Advance the integrated 1m entry-zone forecast only on validated 1m reports."""
    if (not isinstance(report, dict) or report.get("timeframe") != "1m"
            or report.get("timeframe_minutes") != 1
            or report.get("core_validation_passed") is not True):
        return
    symbol = str(report.get("symbol") or "").upper()
    if not symbol:
        return
    state = _load_runtime_state()
    signal_payload = None
    signal_dedupe_key = None
    events: list[dict] = []
    forecast_record: dict = {}
    with RUNTIME_STATE_LOCK:
        records = state.setdefault("impulse_forecasts", {})
        record = records.get(symbol)
        if not isinstance(record, dict):
            return
        previous_state = record.get("state")
        if not isinstance(previous_state, dict) or previous_state.get("status") not in ("PREPARED", "APPROACHING", "WAITING_FOR_PULLBACK"):
            return
        forecast = record.get("forecast") if isinstance(record.get("forecast"), dict) else None
        raw_impulse_event = report.get("early_market_warning") if isinstance(report.get("early_market_warning"), dict) else None
        # Generic family warnings are diagnostic context only. They must not
        # rebuild or cancel an active forecast as if they were a new 1m impulse.
        impulse_event = (
            raw_impulse_event
            if _is_validated_1m_counter_impulse_event(
                raw_impulse_event, str(record.get("trade_direction") or "")
            )
            else None
        )
        revised_forecast = None
        if impulse_event is not None:
            try:
                revised_forecast = impulse_forecast_component.build_impulse_forecast(
                    report, str(record.get("trade_direction") or ""), impulse_event
                )
            except Exception as exc:
                print(f"1M IMPULSE FORECAST REBUILD WARNING | {symbol} | {type(exc).__name__}: {exc}")
        try:
            updated_state, events = impulse_forecast_component.advance_impulse_forecast(
                previous_state, revised_forecast if isinstance(revised_forecast, dict) else forecast,
                report, impulse_event
            )
        except Exception as exc:
            print(f"1M IMPULSE FORECAST LIFECYCLE ERROR | {symbol} | {type(exc).__name__}: {exc}")
            return
        record["state"] = updated_state
        record["status"] = updated_state.get("status")
        record["last_updated_at"] = utc_now()
        records[symbol] = record
        stats_map = state.setdefault("impulse_forecast_statistics", {})
        prior_stats = stats_map.get(symbol) if isinstance(stats_map.get(symbol), dict) else {}
        stats_map[symbol] = impulse_forecast_component.update_forecast_statistics(prior_stats, events)
        if any(item.get("status") == "PULLBACK_CONFIRMED" for item in events if isinstance(item, dict)):
            pending_payload = record.get("pending_signal_payload")
            if isinstance(pending_payload, dict):
                pending_payload = copy.deepcopy(pending_payload)
                pending_payload["entry_confirmation_state"] = "1M_PULLBACK_CONFIRMED"
                pending_payload["entry_confirmation_timestamp"] = report.get("last_closed_candle_timestamp")
                pending_payload["entry_confirmation_price"] = safe_float(report.get("price"))
                record["pending_signal_payload"] = pending_payload
                record["signal_delivery_status"] = "READY_FOR_FINAL_MTF_REVALIDATION"
            else:
                record["signal_delivery_status"] = "SUPPRESSED_MISSING_PENDING_SIGNAL"
        elif any(item.get("status") == "CANCELLED" for item in events if isinstance(item, dict)):
            record["pending_signal_payload"] = None
            record["signal_delivery_status"] = "CANCELLED_BY_FORECAST"
            signal_dedupe_key = str(record.get("pending_signal_dedupe_key") or "")
            if signal_dedupe_key:
                state.setdefault("alerted", {})[signal_dedupe_key] = {
                    "status": "FORECAST_CANCELLED", "updated_at": utc_now()
                }
        forecast_record = copy.deepcopy(record)
        try:
            _save_runtime_state()
        except Exception as exc:
            print(f"1M IMPULSE FORECAST STATE PERSISTENCE ERROR | {symbol} | {type(exc).__name__}: {exc}")
            return
    for event in events:
        if not isinstance(event, dict):
            continue
        status = str(event.get("status") or "")
        if status in ("ENTRY_ZONE_APPROACHING", "IMPULSE_TARGET_REACHED", "PULLBACK_CONFIRMED", "CANCELLED"):
            print(
                f"INTERNAL 1M IMPULSE FORECAST EVENT | {symbol} | {status} | "
                f"forecast={event.get('forecast_id')} | reason={event.get('reason') or status}"
            )
        # The only 1m lifecycle event allowed into Telegram is one deduplicated
        # approach/touch reminder for a still-active, fully approved scenario.
        # It is explicitly NOT a confirmed entry; final LONG/SHORT remains
        # blocked until the 1m pullback and the next live 5m MTF gate pass.
        if status in ("ENTRY_ZONE_APPROACHING", "IMPULSE_TARGET_REACHED"):
            scenario_id = str(forecast_record.get("scenario_id") or "")
            with RUNTIME_STATE_LOCK:
                scenario_snapshot = state.get("scenarios", {}).get(scenario_id)
                open_confirmed_position = any(
                    isinstance(position, dict)
                    and str(position.get("symbol") or "").upper() == symbol
                    and position.get("status") == "OPEN"
                    and position.get("confirmed_by_user") is True
                    for position in state.get("positions", {}).values()
                )
                scenario_is_approved = (
                    isinstance(scenario_snapshot, dict)
                    and str(scenario_snapshot.get("symbol") or "").upper() == symbol
                    and str(scenario_snapshot.get("direction") or "").upper().replace(" BIAS", "")
                        == str(forecast_record.get("trade_direction") or "").upper().replace(" BIAS", "")
                    and scenario_snapshot.get("signal_approved") is True
                    and scenario_snapshot.get("final_approved") is True
                    and scenario_snapshot.get("lifecycle_status") in ("WAITING_FOR_ENTRY", "ENTRY_ZONE_ACTIVE")
                    and isinstance(scenario_snapshot.get("scenario"), dict)
                    and scenario_snapshot["scenario"].get("approved") is True
                    and not open_confirmed_position
                )
            if scenario_is_approved and scenario_id:
                approach_payload = {
                    **event,
                    "scenario_id": scenario_id,
                    "scenario_approved": True,
                    "signal_approved": True,
                    "final_approved": True,
                    "approach_status": (
                        "APPROACHING" if status == "ENTRY_ZONE_APPROACHING" else "IN_ZONE"
                    ),
                    "occurred_at": utc_now(),
                    "title": "1m forecast Entry Zone approach",
                    "details": "Цена приближается к рассчитанной 1m зоне или вошла в неё. Это предварительное уведомление, НЕ подтверждённый вход. Дождитесь отдельного подтверждения LONG/SHORT.",
                }
                # Share the scenario-level dedupe key with the regular scenario
                # monitor so two different zone calculations cannot spam the owner.
                approach_key = f"scenario:{scenario_id}:event:ENTRY_APPROACH"
                if _queue_telegram_operational_event(
                    "SCANNER", "ENTRY_APPROACH", approach_payload, approach_key
                ):
                    print(
                        f"TELEGRAM 1M ENTRY-ZONE REMINDER QUEUED | {symbol} | "
                        f"{approach_payload['approach_status']} | scenario={scenario_id}"
                    )
    # Final LONG/SHORT is still released only by a later unified 5m scan after
    # fresh MTF, structural, risk, price and confirmed-pullback revalidation.


def _update_existing_scenarios(report: dict) -> None:
    """Advance pre-entry states and notify meaningful transitions durably."""
    symbol, timeframe = report.get("symbol"), report.get("timeframe")
    price = safe_float(report.get("price"))
    if not isinstance(symbol, str) or not isinstance(timeframe, str) or price is None:
        return
    state = _load_runtime_state()
    changed = False
    transitions: list[tuple[str, str, dict]] = []
    now = datetime.now(timezone.utc)
    with RUNTIME_STATE_LOCK:
        for snapshot in state["scenarios"].values():
            if not isinstance(snapshot, dict) or snapshot.get("symbol") != symbol:
                continue
            previous_state = snapshot.get("lifecycle_status", "WAITING_FOR_ENTRY")
            scenario_timeframe = snapshot.get("timeframe")
            one_minute_timing_retest = scenario_timeframe == "5m" and timeframe == "1m"
            if (scenario_timeframe != timeframe and not one_minute_timing_retest
                    and previous_state in ("WAITING_FOR_ENTRY", "ENTRY_ZONE_ACTIVE")):
                # Retire legacy per-timeframe alerts when the unified MTF
                # scanner resumes. Confirmed positions are never superseded.
                snapshot["lifecycle_status"] = "SUPERSEDED_BY_MTF"
                snapshot["cancel_reason"] = "Replaced by the unified multi-timeframe scenario"
                snapshot["updated_at"] = utc_now()
                changed = True
                continue
            if scenario_timeframe != timeframe and not one_minute_timing_retest:
                continue
            if previous_state not in ("WAITING_FOR_ENTRY", "ENTRY_ZONE_ACTIVE"):
                continue
            entry_state_before = snapshot.get("entry_confirmation_state")
            entry_retest_before = snapshot.get("entry_retest_timestamp")
            entry_processed_before = snapshot.get("entry_last_processed_candle_timestamp")
            entry_processed_by_timeframe_before = copy.deepcopy(snapshot.get("entry_last_processed_candle_timestamps") or {})
            entry_confirmed = _advance_scenario_entry_confirmation(snapshot, report)
            if (snapshot.get("entry_confirmation_state") != entry_state_before
                    or snapshot.get("entry_retest_timestamp") != entry_retest_before
                    or snapshot.get("entry_last_processed_candle_timestamp") != entry_processed_before
                    or snapshot.get("entry_last_processed_candle_timestamps") != entry_processed_by_timeframe_before):
                changed = True
            if entry_confirmed and snapshot.get("entry_confirmation_notified") is not True:
                snapshot["entry_confirmation_notified"] = True
                transitions.append((str(snapshot.get("scenario_id")), "ENTRY_CONDITION_CONFIRMED", copy.deepcopy(snapshot)))
                changed = True
            scenario = snapshot.get("scenario")
            if not isinstance(scenario, dict):
                continue
            planned_entry = safe_float(scenario.get("entry_price"))
            performance = snapshot.setdefault("signal_performance", {})
            if not isinstance(performance, dict):
                performance = {}
                snapshot["signal_performance"] = performance
            performance.setdefault("planned_entry_price", planned_entry)
            if performance.get("initial_risk_pct") is None:
                planned_stop = safe_float(scenario.get("stop_loss"))
                if planned_entry is not None and planned_entry > 0 and planned_stop is not None:
                    performance["initial_risk_pct"] = abs(planned_entry - planned_stop) / planned_entry * 100.0
            _update_excursion_metrics(performance, price, planned_entry, str(snapshot.get("direction") or "").upper().replace(" BIAS", ""))
            created = snapshot.get("created_at")
            invalid_creation_timestamp = False
            try:
                age_seconds = _scenario_age_seconds(created, now)
                if age_seconds > SCENARIO_MAX_AGE_HOURS * 3600:
                    next_state = "EXPIRED"
                else:
                    direction = snapshot.get("direction")
                    low = safe_float(scenario.get("entry_zone_low"))
                    high = safe_float(scenario.get("entry_zone_high"))
                    stop = safe_float(scenario.get("stop_loss"))
                    target = safe_float(scenario.get("take_profit_1"))
                    if direction == "LONG BIAS":
                        if stop is not None and price <= stop:
                            next_state = "INVALIDATED"
                        elif target is not None and price >= target:
                            next_state = "MISSED_BEFORE_ENTRY"
                        elif low is not None and high is not None and low <= price <= high:
                            next_state = "ENTRY_ZONE_ACTIVE"
                        else:
                            next_state = "WAITING_FOR_ENTRY"
                    elif direction == "SHORT BIAS":
                        if stop is not None and price >= stop:
                            next_state = "INVALIDATED"
                        elif target is not None and price <= target:
                            next_state = "MISSED_BEFORE_ENTRY"
                        elif low is not None and high is not None and low <= price <= high:
                            next_state = "ENTRY_ZONE_ACTIVE"
                        else:
                            next_state = "WAITING_FOR_ENTRY"
                    else:
                        next_state = "INVALIDATED"
            except (TypeError, ValueError, OverflowError):
                next_state = "EXPIRED"
                invalid_creation_timestamp = True
            performance["preentry_lifecycle_status"] = next_state
            performance["last_observed_price"] = price
            performance["last_observed_at"] = utc_now()
            approach_status = None
            if next_state == "ENTRY_ZONE_ACTIVE":
                approach_status = "IN_ZONE"
            elif next_state == "WAITING_FOR_ENTRY":
                low = safe_float(scenario.get("entry_zone_low"))
                high = safe_float(scenario.get("entry_zone_high"))
                buffer = safe_float(scenario.get("entry_approach_buffer"))
                if buffer is None or buffer <= 0:
                    buffer = max((high - low) if low is not None and high is not None else 0.0, price * 0.0002)
                direction = snapshot.get("direction")
                if direction == "LONG BIAS" and high is not None and high < price <= high + buffer:
                    approach_status = "APPROACHING"
                elif direction == "SHORT BIAS" and low is not None and low - buffer <= price < low:
                    approach_status = "APPROACHING"
            if (approach_status is not None and snapshot.get("entry_approach_notified") is not True
                    and snapshot.get("signal_approved") is True and snapshot.get("final_approved") is True):
                snapshot["entry_approach_notified"] = True
                snapshot["entry_approach_status"] = approach_status
                snapshot["entry_approach_price"] = price
                snapshot["entry_approach_notified_at"] = utc_now()
                transitions.append((str(snapshot.get("scenario_id")), "ENTRY_APPROACH", copy.deepcopy(snapshot)))
                changed = True
            if previous_state != next_state or snapshot.get("last_price") != price:
                snapshot["lifecycle_status"] = next_state
                if next_state == "EXPIRED":
                    snapshot["cancel_reason"] = (
                        "INVALID_CREATION_TIMESTAMP" if invalid_creation_timestamp
                        else "TIME_LIMIT_EXCEEDED"
                    )
                snapshot["last_price"] = price
                snapshot["updated_at"] = utc_now()
                changed = True
            if previous_state != next_state:
                # Only approved scenarios generate operational Telegram alerts.
                # Unapproved candidates remain visible in local state but do not
                # masquerade as actionable trade setups.
                if snapshot.get("signal_approved") is True and snapshot.get("final_approved") is True:
                    event_type = {
                        "MISSED_BEFORE_ENTRY": "ENTRY_MISSED",
                        "INVALIDATED": "SCENARIO_CANCELLED",
                        "EXPIRED": "SCENARIO_EXPIRED",
                    }.get(next_state)
                    if event_type:
                        transitions.append((str(snapshot.get("scenario_id")), event_type, copy.deepcopy(snapshot)))
    if changed:
        try:
            _save_runtime_state()
        except Exception as exc:
            report.setdefault("warnings", []).append(f"Scenario lifecycle persistence warning: {type(exc).__name__}: {exc}")
            return

    for scenario_id, event_type, snapshot in transitions:
        scenario = snapshot.get("scenario") if isinstance(snapshot.get("scenario"), dict) else {}
        dedupe_key = f"scenario:{scenario_id}:event:{event_type}"
        payload = {
            "scenario_id": scenario_id,
            "symbol": snapshot.get("symbol"),
            "direction": snapshot.get("direction"),
            "event_id": dedupe_key,
            "occurred_at": utc_now(),
            "current_price": price,
            "approach_status": snapshot.get("entry_approach_status", "IN_ZONE" if snapshot.get("lifecycle_status") == "ENTRY_ZONE_ACTIVE" else "APPROACHING"),
            "scenario_approved": snapshot.get("signal_approved") is True,
            "final_approved": snapshot.get("final_approved") is True,
            "entry_price": scenario.get("entry_price"),
            "entry_zone_low": scenario.get("entry_zone_low"),
            "entry_zone_high": scenario.get("entry_zone_high"),
            "entry_confirmation": scenario.get("entry_confirmation"),
            "entry_confirmation_state": snapshot.get("entry_confirmation_state"),
            "entry_condition_confirmed_price": snapshot.get("entry_condition_confirmed_price"),
            "invalidation_condition": scenario.get("invalidation_condition"),
            "stop_loss": scenario.get("stop_loss"),
            "take_profit_1": scenario.get("take_profit_1"),
            "take_profit_2": scenario.get("take_profit_2"),
            "take_profit_3": scenario.get("take_profit_3"),
            "status": snapshot.get("lifecycle_status"),
            "title": event_type.replace("_", " "),
            "reason": "Scenario lifecycle changed; entry is not automatically executed.",
        }
        _queue_telegram_operational_event("SCANNER", event_type, payload, dedupe_key)


def _classify_scenario_actual_entry(snapshot: dict, actual_entry_price: float) -> dict:
    scenario = snapshot.get("scenario") if isinstance(snapshot.get("scenario"), dict) else {}
    direction = str(snapshot.get("direction") or "").upper()
    side = "LONG" if direction == "LONG BIAS" else "SHORT"
    stop = safe_float(scenario.get("stop_loss"))
    tp_values = [safe_float(scenario.get(f"take_profit_{index}")) for index in (1, 2, 3)]
    passed_targets = []
    if side == "LONG":
        if stop is not None and actual_entry_price <= stop:
            status = "BEYOND_PLANNED_SL"
            warnings = ["Фактический LONG-вход уже на/ниже планового SL; исходная геометрия риска нарушена. Сделка всё равно передана в мониторинг по подтверждению пользователя."]
        else:
            passed_targets = [f"TP{index}" for index, target in enumerate(tp_values, 1)
                              if target is not None and actual_entry_price >= target]
            if passed_targets:
                status = f"AFTER_{passed_targets[-1]}"
                warnings = [f"Фактический LONG-вход уже прошёл {', '.join(passed_targets)}. Это не новый вход по сценарию; позиция отслеживается только потому, что пользователь подтвердил её открытие."]
            else:
                status, warnings = "VALID", []
    else:
        if stop is not None and actual_entry_price >= stop:
            status = "BEYOND_PLANNED_SL"
            warnings = ["Фактический SHORT-вход уже на/выше планового SL; исходная геометрия риска нарушена. Сделка всё равно передана в мониторинг по подтверждению пользователя."]
        else:
            passed_targets = [f"TP{index}" for index, target in enumerate(tp_values, 1)
                              if target is not None and actual_entry_price <= target]
            if passed_targets:
                status = f"AFTER_{passed_targets[-1]}"
                warnings = [f"Фактический SHORT-вход уже прошёл {', '.join(passed_targets)}. Это не новый вход по сценарию; позиция отслеживается только потому, что пользователь подтвердил её открытие."]
            else:
                status, warnings = "VALID", []

    tp2 = tp_values[1] if len(tp_values) > 1 else None
    net_rr = None
    if stop is not None and tp2 is not None and actual_entry_price != stop:
        risk_distance = abs(actual_entry_price - stop)
        reward_distance = abs(tp2 - actual_entry_price)
        round_trip_cost = actual_entry_price * (TAKER_FEE_RATE * 2.0 + SLIPPAGE_RATE_PER_SIDE * 2.0)
        funding_rate = safe_float(scenario.get("funding_rate"))
        funding_cost = (actual_entry_price * funding_rate * FUNDING_SETTLEMENTS_ASSUMED
                        * (1.0 if side == "LONG" else -1.0)) if funding_rate is not None else 0.0
        net_reward = reward_distance - round_trip_cost - funding_cost
        net_risk = risk_distance + round_trip_cost + max(funding_cost, 0.0)
        net_rr = net_reward / net_risk if net_risk > 0 else None
        if net_rr is not None and net_rr < MIN_REWARD_TO_RISK and status == "VALID":
            status = "LOW_NET_RR"
            warnings.append(f"После фактической цены входа net R/R до TP2 составляет {net_rr:.2f}, ниже минимума {MIN_REWARD_TO_RISK:.2f}; бот не рекомендует добавлять риск, но продолжит мониторинг открытой сделки.")
    return {"entry_quality_status": status, "entry_quality_warnings": unique_messages(warnings),
            "targets_passed_before_confirmation": passed_targets, "actual_net_rr_to_tp2": net_rr}


def _scenario_entry_preflight_snapshot(snapshot: dict, *, actual_entry_price: Optional[float] = None) -> dict:
    """Validate the approved scenario record; never discard a user-reported real position.

    Lifecycle expiry/missed states prevent new scenario recommendations, but
    the existing Telegram button means the user states that a position was
    already opened manually. Such a position must remain monitorable; actual
    fill quality is classified and warned about rather than silently rejected.
    """
    if not isinstance(snapshot, dict):
        return {"valid": False, "reason": "Сценарий не найден"}
    scenario = snapshot.get("scenario") if isinstance(snapshot.get("scenario"), dict) else {}
    if (snapshot.get("signal_approved") is not True or snapshot.get("final_approved") is not True
            or scenario.get("scenario_created") is not True or scenario.get("approved") is not True
            or scenario.get("signal_approved") is not True or scenario.get("scenario_status") != "APPROVED"):
        return {"valid": False, "reason": "Сценарий не прошёл все проверки одобрения"}
    direction = str(snapshot.get("direction") or "").upper()
    planned_entry = safe_float(scenario.get("entry_price"))
    stop = safe_float(scenario.get("stop_loss"))
    tp1 = safe_float(scenario.get("take_profit_1"))
    if direction not in ("LONG BIAS", "SHORT BIAS") or None in (planned_entry, stop, tp1):
        return {"valid": False, "reason": "В сценарии отсутствуют корректные Entry/SL/TP1"}
    if direction == "LONG BIAS" and not stop < planned_entry < tp1:
        return {"valid": False, "reason": "Нарушена геометрия исходного LONG Entry/SL/TP1"}
    if direction == "SHORT BIAS" and not stop > planned_entry > tp1:
        return {"valid": False, "reason": "Нарушена геометрия исходного SHORT Entry/SL/TP1"}
    warnings = []
    try:
        age = _scenario_age_seconds(snapshot.get("created_at"))
        if age > SCENARIO_MAX_AGE_HOURS * 3600:
            warnings.append("Сценарий устарел; подтверждение принимается только как сообщение о уже открытой пользователем позиции, не как новый вход")
    except (TypeError, ValueError, OverflowError):
        age = None
        warnings.append("Время исходного сценария не удалось проверить; подтверждение используется только для сопровождения фактической позиции")
    lifecycle = str(snapshot.get("lifecycle_status") or "UNKNOWN")
    if lifecycle not in ("WAITING_FOR_ENTRY", "ENTRY_ZONE_ACTIVE"):
        warnings.append(f"Исходный сценарий имеет статус {lifecycle}; новый вход не рекомендуется, подтверждённая пользователем позиция всё равно будет сопровождаться")
    result = {"valid": True, "age_seconds": age, "scenario_lifecycle": lifecycle,
              "warnings": warnings}
    if actual_entry_price is not None:
        actual = safe_float(actual_entry_price)
        if actual is None or actual <= 0:
            return {"valid": False, "reason": "Фактическая цена входа должна быть положительным числом"}
        result.update(_classify_scenario_actual_entry(snapshot, actual))
    return result


def validate_scenario_entry_confirmation(scenario_id: str) -> dict:
    """Validate the tracked scenario before asking for the user's actual fill.

    Do not gate this step on the current market price: the user may have opened
    the position manually before tapping the Telegram button. The actual fill
    is checked against SL/TP1 in confirm_scenario_entry(), which prevents a
    late fill beyond the first target while still allowing monitoring of a
    genuinely earlier manual entry after price has subsequently moved.
    """
    state = _load_runtime_state()
    with RUNTIME_STATE_LOCK:
        snapshot = copy.deepcopy(state["scenarios"].get(str(scenario_id)))
    return _scenario_entry_preflight_snapshot(snapshot)


def confirm_scenario_entry(scenario_id: str, *, confirmed_by_user: bool,
                           actual_entry_price: float) -> dict:
    """Register only a manually opened position; user supplies only actual entry price."""
    if confirmed_by_user is not True:
        raise ValueError("confirmed_by_user=True is mandatory")
    entry = safe_float(actual_entry_price)
    if entry is None or entry <= 0:
        raise ValueError("actual_entry_price must be a finite positive number")
    state = _load_runtime_state()
    with RUNTIME_STATE_LOCK:
        snapshot_copy = copy.deepcopy(state["scenarios"].get(str(scenario_id)))
    if not isinstance(snapshot_copy, dict):
        raise KeyError(f"Unknown scenario_id: {scenario_id}")
    # Idempotent replay is required because Telegram may retry an inbound
    # update after MAIN committed the position but before the reply was acked.
    if snapshot_copy.get("lifecycle_status") == "ENTRY_CONFIRMED":
        existing_id = str(snapshot_copy.get("position_id") or f"POS-{scenario_id}")
        with RUNTIME_STATE_LOCK:
            existing = state["positions"].get(existing_id)
            if isinstance(existing, dict) and existing.get("confirmed_by_user") is True:
                if not math.isclose(float(existing.get("entry_price", 0)), entry, rel_tol=1e-12, abs_tol=1e-12):
                    raise ValueError("Scenario was already confirmed with a different actual entry price")
                return dict(existing)
        raise ValueError("Scenario is marked confirmed but its persisted position is missing")
    preflight = _scenario_entry_preflight_snapshot(snapshot_copy, actual_entry_price=entry)
    if preflight.get("valid") is not True:
        raise ValueError(str(preflight.get("reason") or "Scenario entry preflight failed"))
    # Reacquire the state lock and re-read/revalidate the canonical record
    # before commit, closing the race with scenario expiry/invalidation.
    with RUNTIME_STATE_LOCK:
        snapshot = state["scenarios"].get(str(scenario_id))
        if not isinstance(snapshot, dict):
            raise KeyError(f"Unknown scenario_id: {scenario_id}")
        if snapshot.get("lifecycle_status") == "ENTRY_CONFIRMED":
            existing_id = str(snapshot.get("position_id") or f"POS-{scenario_id}")
            existing = state["positions"].get(existing_id)
            if isinstance(existing, dict) and existing.get("confirmed_by_user") is True:
                if not math.isclose(float(existing.get("entry_price", 0)), entry, rel_tol=1e-12, abs_tol=1e-12):
                    raise ValueError("Scenario was already confirmed with a different actual entry price")
                return dict(existing)
            raise ValueError("Scenario is marked confirmed but its persisted position is missing")
        latest_preflight = _scenario_entry_preflight_snapshot(snapshot, actual_entry_price=entry)
        if latest_preflight.get("valid") is not True:
            raise ValueError(str(latest_preflight.get("reason") or "Scenario changed before confirmation"))
        lifecycle_at_confirmation = str(snapshot.get("lifecycle_status") or "UNKNOWN")
        performance = snapshot.setdefault("signal_performance", {})
        if isinstance(performance, dict):
            performance["actual_entry_price"] = entry
            performance["actual_entry_confirmed_at"] = utc_now()
            performance["actual_entry_source"] = "USER_REPORTED_MANUAL_FILL"
            performance["actual_entry_quality_status"] = latest_preflight.get("entry_quality_status", "UNKNOWN")
            performance["actual_entry_quality_warnings"] = list(latest_preflight.get("entry_quality_warnings") or [])
            performance["actual_net_rr_to_tp2"] = safe_float(latest_preflight.get("actual_net_rr_to_tp2"))
            performance["actual_entry_lifecycle_status"] = lifecycle_at_confirmation
            performance["outcome_status"] = "OPEN"
        if snapshot.get("signal_approved") is not True or snapshot.get("final_approved") is not True:
            raise ValueError("Only a fully approved scenario can be confirmed")
        scenario = snapshot.get("scenario")
        if (not isinstance(scenario, dict) or scenario.get("scenario_created") is not True
                or scenario.get("approved") is not True
                or scenario.get("signal_approved") is not True
                or scenario.get("scenario_status") != "APPROVED"):
            raise ValueError("Scenario itself is not fully approved")
        if snapshot.get("direction") not in ("LONG BIAS", "SHORT BIAS"):
            raise ValueError("Scenario direction must be LONG BIAS or SHORT BIAS")
        direction = "LONG" if snapshot.get("direction") == "LONG BIAS" else "SHORT"
        entry_quality = latest_preflight
        passed_before_confirmation = set(entry_quality.get("targets_passed_before_confirmation") or [])
        pos = {"symbol": snapshot.get("symbol"), "side": direction,
               "entry_price": entry, "stop_loss": scenario.get("stop_loss"),
               "take_profit_1": scenario.get("take_profit_1"),
               "take_profit_2": scenario.get("take_profit_2"),
               "take_profit_3": scenario.get("take_profit_3"),
               "scenario_id": str(scenario_id), "position_id": f"POS-{scenario_id}",
               "confirmed_by_user": True, "_scenario_fill_confirmed": True,
               "entry_quality_status": entry_quality.get("entry_quality_status", "VALID"),
               "entry_quality_warnings": entry_quality.get("entry_quality_warnings", []),
               "actual_net_rr_to_tp2": entry_quality.get("actual_net_rr_to_tp2"),
               "scenario_lifecycle_at_confirmation": lifecycle_at_confirmation,
               "scenario_preflight_warnings": latest_preflight.get("warnings", []),
               "planned_entry_price": scenario.get("entry_price"),
               # Targets already passed before this actual fill are NOT
               # successful position exits. Preserve the observation for
               # diagnostics, but never initialize TP hit flags from it.
               "tp1_preentry_crossed": "TP1" in passed_before_confirmation,
               "tp2_preentry_crossed": "TP2" in passed_before_confirmation,
               "tp3_preentry_crossed": "TP3" in passed_before_confirmation,
               "notes": "User confirmed the manually opened position and supplied its actual entry price. Any late/outside-scenario fill is flagged; monitoring continues. No order was placed."}
        record = _build_confirmed_position_record(pos)
        if record["position_id"] in state["positions"]:
            raise ValueError(f"position_id already exists and cannot be overwritten: {record['position_id']}")
        existing_symbol_position = _find_open_confirmed_position(record["symbol"], state)
        if existing_symbol_position:
            raise ValueError(
                f"{record['symbol']} already has an open user-confirmed position "
                f"({existing_symbol_position.get('position_id')}); new same-symbol entry is blocked"
            )
        state["positions"][record["position_id"]] = record
        # Retire other pre-entry alerts for this symbol and discard any legacy
        # reversal-scan requests. The opened position is now the sole active flow.
        for other_id, other in state.get("scenarios", {}).items():
            if (other_id != str(scenario_id) and isinstance(other, dict)
                    and str(other.get("symbol") or "").upper() == record["symbol"]
                    and other.get("lifecycle_status") in ("WAITING_FOR_ENTRY", "ENTRY_ZONE_ACTIVE")):
                other["lifecycle_status"] = "SUPERSEDED_BY_OPEN_POSITION"
                other["cancel_reason"] = "A user-confirmed position is already being monitored for this symbol"
                other["updated_at"] = utc_now()
        pending_reversals = state.setdefault("pending_reversal_scans", {})
        for pending_id, pending in list(pending_reversals.items()):
            if (not isinstance(pending, dict)
                    or str(pending.get("symbol") or "").upper() == record["symbol"]):
                pending_reversals.pop(pending_id, None)
        snapshot["lifecycle_status"] = "ENTRY_CONFIRMED"
        snapshot["position_id"] = record["position_id"]
        snapshot["updated_at"] = utc_now()
        _save_runtime_state()
        result = dict(record)
    scanner_key = f"scenario:{scenario_id}:event:ENTRY_CONFIRMED"
    _queue_telegram_operational_event("SCANNER", "ENTRY_CONFIRMED", {
        "scenario_id": str(scenario_id), "symbol": record["symbol"],
        "direction": snapshot.get("direction"), "event_id": scanner_key,
        "occurred_at": utc_now(), "current_price": entry, "entry_price": entry,
        "stop_loss": record.get("stop_loss"), "take_profit_1": record.get("take_profit_1"),
        "take_profit_2": record.get("take_profit_2"), "take_profit_3": record.get("take_profit_3"),
        "status": "ENTRY_CONFIRMED",
        "entry_quality_status": record.get("entry_quality_status"),
        "details": ("User supplied actual entry price. Position monitoring started; no order was submitted."
                    + (" Scenario warning: " + "; ".join(record.get("scenario_preflight_warnings", [])) if record.get("scenario_preflight_warnings") else "")
                    + (" Fill warning: " + "; ".join(record.get("level_warnings", [])) if record.get("level_warnings") else ""))}, scanner_key)
    position_key = f"position:{record['position_id']}:event:POSITION_OPENED"
    _queue_telegram_operational_event("POSITION", "POSITION_OPENED", {
        "position_id": record["position_id"], "symbol": record["symbol"],
        "direction": record["side"], "user_confirmed_open": True,
        "event_id": position_key, "occurred_at": utc_now(), "current_price": entry,
        "entry_price": entry, "stop_loss": record.get("stop_loss"),
        "take_profit_1": record.get("take_profit_1"), "take_profit_2": record.get("take_profit_2"),
        "take_profit_3": record.get("take_profit_3"), "status": "OPEN",
        "entry_quality_status": record.get("entry_quality_status"),
        "details": ("User-confirmed position; entry price only. No exchange order was placed."
                    + (" Scenario warning: " + "; ".join(record.get("scenario_preflight_warnings", [])) if record.get("scenario_preflight_warnings") else "")
                    + (" Fill warning: " + "; ".join(record.get("level_warnings", [])) if record.get("level_warnings") else ""))}, position_key)
    if record.get("level_warnings"):
        warning_key = f"position:{record['position_id']}:event:ENTRY_QUALITY_WARNING:ENTRY_QUALITY"
        _queue_telegram_operational_event("POSITION", "ENTRY_QUALITY_WARNING", {
            "position_id": record["position_id"], "symbol": record["symbol"],
            "direction": record["side"], "user_confirmed_open": True,
            "event_id": warning_key, "occurred_at": utc_now(),
            "current_price": entry, "entry_price": entry,
            "stop_loss": record.get("stop_loss"),
            "take_profit_1": record.get("take_profit_1"),
            "take_profit_2": record.get("take_profit_2"),
            "take_profit_3": record.get("take_profit_3"),
            "status": record.get("entry_quality_status"),
            "details": "Фактический пользовательский вход отличается от исходной геометрии сценария: "
                       + "; ".join(record.get("level_warnings", []))
                       + ". Проверь позицию и риск вручную. Бот продолжит мониторинг и не отправляет ордера."
        }, warning_key)
    ensure_position_monitor()
    ensure_emergency_risk_monitor()
    return result


def cancel_scenario(scenario_id: str, reason: str = "USER_CANCELLED") -> dict:
    state = _load_runtime_state()
    with RUNTIME_STATE_LOCK:
        snapshot = state["scenarios"].get(str(scenario_id))
        if not isinstance(snapshot, dict):
            raise KeyError(f"Unknown scenario_id: {scenario_id}")
        if snapshot.get("lifecycle_status") == "ENTRY_CONFIRMED":
            raise ValueError("An entered scenario must be managed through its confirmed position")
        snapshot["lifecycle_status"] = "CANCELLED"
        snapshot["cancel_reason"] = str(reason)[:300]
        snapshot["updated_at"] = utc_now()
        _save_runtime_state()
        result = copy.deepcopy(snapshot)
    scenario = result.get("scenario") if isinstance(result.get("scenario"), dict) else {}
    event_key = f"scenario:{scenario_id}:event:SCENARIO_CANCELLED"
    if result.get("signal_approved") is True and result.get("final_approved") is True:
        _queue_telegram_operational_event("SCANNER", "SCENARIO_CANCELLED", {
            "scenario_id": str(scenario_id), "symbol": result.get("symbol"),
            "direction": result.get("direction"), "event_id": event_key,
            "occurred_at": utc_now(), "current_price": result.get("last_price"),
            "entry_price": scenario.get("entry_price"),
            "stop_loss": scenario.get("stop_loss"),
            "take_profit_1": scenario.get("take_profit_1"),
            "take_profit_2": scenario.get("take_profit_2"),
            "take_profit_3": scenario.get("take_profit_3"),
            "status": "CANCELLED", "reason": str(reason)[:300],
        }, event_key)
    return result


def get_active_scenarios() -> list[dict]:
    state = _load_runtime_state()
    with RUNTIME_STATE_LOCK:
        return [json.loads(json.dumps(item, ensure_ascii=False, default=str))
                for item in state["scenarios"].values()
                if isinstance(item, dict)
                and item.get("lifecycle_status") in ("WAITING_FOR_ENTRY", "ENTRY_ZONE_ACTIVE")
                and item.get("signal_approved") is True
                and item.get("final_approved") is True
                and isinstance(item.get("scenario"), dict)
                and item["scenario"].get("approved") is True
                and isinstance(item["scenario"].get("risk_management"), dict)
                and item["scenario"]["risk_management"].get("approved") is True]

def _save_market_memory(report: dict) -> None:
    if not isinstance(report, dict) or report.get("core_validation_passed") is not True:
        return
    key = f"{report.get('symbol')}:{report.get('timeframe')}"
    now = time.monotonic()
    if now - _MEMORY_LAST_SAVED.get(key, 0.0) < MEMORY_SAVE_INTERVAL_SECONDS:
        return
    observation = {field: report.get(field) for field in (
        "timestamp_utc", "direction", "long_score", "short_score", "score_difference", "rsi14",
        "macd_histogram", "atr14", "adx", "volume_ratio", "vwap", "signal_status")}
    try:
        result = memory_component.save_market_observation(report.get("symbol"), report.get("timeframe"), report.get("price"), observation)
        if isinstance(result, dict) and result.get("saved") is not False:
            _MEMORY_LAST_SAVED[key] = now
    except Exception as exc:
        report.setdefault("warnings", []).append(f"MEMORY save warning: {type(exc).__name__}: {exc}")


def _risk_module_status(report: dict, scenario: dict) -> dict:
    """Market-only risk assessment. No private Bybit account access or sizing."""
    try:
        orderbook = report.get("orderbook_report") if isinstance(report.get("orderbook_report"), dict) else {}
        ob_signals = orderbook.get("signals") if isinstance(orderbook.get("signals"), dict) else {}
        ob_liquidity = ob_signals.get("liquidity") if isinstance(ob_signals.get("liquidity"), dict) else {}
        ob_metrics = orderbook.get("metrics") if isinstance(orderbook.get("metrics"), dict) else {}
        ob_validity = orderbook.get("signal_validity") if isinstance(orderbook.get("signal_validity"), dict) else {}
        expected_symbol = str(report.get("symbol") or "").upper()
        observed_symbol = str(orderbook.get("symbol") or "").upper()
        orderbook_ready = (bool(expected_symbol) and observed_symbol == expected_symbol
                           and orderbook.get("book_valid") is True
                           and orderbook.get("analysis_ready") is True
                           and ob_validity.get("liquidity") is True
                           and ob_liquidity.get("depth_data_complete") is True)
        # Invalid, stale, partially synchronized or incomplete depth must not
        # leak into RISK even as a secondary factor.
        depth_imbalance = safe_float(ob_liquidity.get("imbalance")) if orderbook_ready else None
        if depth_imbalance is None and orderbook_ready:
            depth_imbalance = safe_float(ob_metrics.get("depth_within_pct_imbalance"))
        derivatives_report = report.get("derivatives_report") if isinstance(report.get("derivatives_report"), dict) else {}
        derivatives_fresh = derivatives_report.get("valid") is True and derivatives_report.get("fresh") is True
        market = {
            "symbol": report.get("symbol"), "direction": report.get("direction"),
            "price": report.get("price"), "atr14": report.get("atr14"),
            "spread_pct": report.get("spread_pct"), "volume_ratio": report.get("volume_ratio"),
            "funding_rate": report.get("funding_rate") if derivatives_fresh else None,
            "open_interest_change_pct": report.get("open_interest_change_pct") if derivatives_fresh else None,
            "long_short_ratio": report.get("long_short_ratio") if derivatives_fresh else None,
            "adx": report.get("adx"),
            "depth_imbalance_pct": depth_imbalance * 100.0 if depth_imbalance is not None and -1.0 <= depth_imbalance <= 1.0 else None,
            "timestamp_utc": (datetime.fromtimestamp(safe_float(report.get("live_price_server_timestamp_ms")) / 1000.0, tz=timezone.utc).isoformat()
                              if safe_float(report.get("live_price_server_timestamp_ms")) is not None else None),
            "data_age_seconds": safe_float(report.get("live_price_server_age_seconds")),
            "derivatives_source_timestamp": report.get("derivatives_timestamp") if derivatives_fresh else None,
        }
        return risk_component.assess_market_risk(market, {
            "direction": "LONG" if report.get("direction") == "LONG BIAS" else "SHORT",
            "entry_price": scenario.get("entry_price"), "stop_loss": scenario.get("stop_loss"),
        })
    except Exception as exc:
        return {"status": "ERROR", "approved": False,
                "errors": [f"{type(exc).__name__}: {exc}"],
                "account_access_used": False, "position_sizing_performed": False}

def get_system_health() -> dict:
    """Return a read-only operational snapshot of MAIN and integrated modules."""
    try:
        memory_health = memory_component.memory_health()
        if not isinstance(memory_health, dict):
            memory_health = {"status": "INVALID_HEALTH_RESULT"}
    except Exception as exc:
        memory_health = {"status": "ERROR", "error": f"{type(exc).__name__}: {exc}"}
    memory_health = dict(memory_health)
    memory_health.setdefault("status", "available")
    memory_health["sync_worker_running"] = bool(
        _MEMORY_SYNC_THREAD is not None and _MEMORY_SYNC_THREAD.is_alive()
    )
    memory_health["sync_worker_last_report"] = dict(_MEMORY_SYNC_LAST_REPORT)
    try:
        whale_status = whales_component.get_whale_status()
    except Exception as exc:
        whale_status = {"status": "ERROR", "error": f"{type(exc).__name__}: {exc}"}
    with _ORDERBOOK_LOCK:
        orderbook_alive = bool(_ORDERBOOK_THREAD and _ORDERBOOK_THREAD.is_alive())
        orderbook_error = _ORDERBOOK_ERROR
    if not BLOCKCHAIN_AUTOSTART:
        blockchain_status = {"status": "DISABLED", "running": False, "signal_gate": False}
    else:
        try:
            blockchain_status = blockchain_component.get_blockchain_status()
        except Exception as exc:
            blockchain_status = {"status": "ERROR", "error": f"{type(exc).__name__}: {exc}"}
    with _MARKET_SCAN_LOCK:
        scanner_active = _MARKET_SCAN_ACTIVE
        scanner_last_start = _MARKET_SCAN_LAST_START
        scanner_last_finish = _MARKET_SCAN_LAST_FINISH
        scanner_last_error = _MARKET_SCAN_LAST_ERROR
    try:
        telegram_status = telegram_component.get_status()
    except Exception as exc:
        telegram_status = {"configured": False, "status": "ERROR", "error": f"{type(exc).__name__}: {exc}"}
    with _NEWS_LOCK:
        news_status = {
            "status": (_NEWS_LAST_REPORT or {}).get("status", "NOT_STARTED"),
            "age_seconds": round(max(0.0, time.monotonic() - _NEWS_LAST_RUN_MONO), 1)
                if _NEWS_LAST_REPORT is not None else None,
            "articles_count": (_NEWS_LAST_REPORT or {}).get("articles_count", 0),
        }
    try:
        adapter_status = adapter_component.get_adapter_status()
    except Exception as exc:
        adapter_status = {"status": "ERROR", "error": f"{type(exc).__name__}: {exc}"}
    return {
        "app": APP_NAME, "version": VERSION, "timestamp": utc_now(),
        "market_scanner": "RUNNING" if scanner_active else ("IDLE" if scanner_last_finish else "NOT_STARTED"),
        "market_scanner_last_start": scanner_last_start,
        "market_scanner_last_finish": scanner_last_finish,
        "market_scanner_last_error": scanner_last_error,
        "active_symbols": len(SYMBOLS),
        "orderbook": {"running": orderbook_alive, "error": orderbook_error},
        "blockchain": blockchain_status,
        "whales": whale_status,
        "memory": memory_health,
        "news": news_status,
        "adapter": adapter_status,
        "exchange_access": {"provider": "BYBIT_PUBLIC_MARKET_DATA", "private_api_access": False,
                            "wallet_access_enabled": False, "account_access_enabled": False},
        "risk_pretrade": {
            "status": "PUBLIC_MARKET_DATA_ONLY",
            "approved_by_default": False,
            "live_account_access_enabled": False,
            "wallet_access_enabled": False,
            "position_sizing_performed": False,
            "leverage_recommended": False,
            "user_controls_amount_and_leverage": True,
        },
        "runtime_state": {
            "loaded": RUNTIME_STATE_LOADED,
            "load_error": RUNTIME_STATE_LOAD_ERROR,
            "path": str(RUNTIME_STATE_PATH),
        },
        "position_monitor": {"running": bool(_POSITION_MONITOR_THREAD and _POSITION_MONITOR_THREAD.is_alive()),
                             "open_positions": len(get_confirmed_positions())},
        "emergency_risk_monitor": {"running": bool(_EMERGENCY_RISK_THREAD and _EMERGENCY_RISK_THREAD.is_alive()),
                                   "interval_seconds": _EMERGENCY_RISK_INTERVAL_SECONDS,
                                   "open_positions": len(get_confirmed_positions())},
        "telegram": {
            **telegram_status,
            "main_startup": copy.deepcopy(_TELEGRAM_STARTUP_STATUS),
        },
        "telegram_integration_scope": "STRICT_APPROVED_SIGNALS_AND_USER_CONFIRMED_POSITION_EVENTS_PLUS_ALLOWLISTED_COMMANDS",
        "live_trading_enabled": LIVE_TRADING_ENABLED,
        "demo_trading_enabled": DEMO_TRADING_ENABLED,
        "automatic_execution": False,
    }

def _orderbook_runner() -> None:
    global _ORDERBOOK_ERROR, _ORDERBOOK_RESTART_FAILURES
    try:
        if _ORDERBOOK_ENGINE is None:
            raise RuntimeError("ORDERBOOK engine was not initialized")
        asyncio.run(_ORDERBOOK_ENGINE.run())
        if not getattr(_ORDERBOOK_ENGINE, "stop_event", None) or not _ORDERBOOK_ENGINE.stop_event.is_set():
            raise RuntimeError("ORDERBOOK worker exited unexpectedly")
    except Exception as exc:
        with _ORDERBOOK_LOCK:
            _ORDERBOOK_ERROR = f"{type(exc).__name__}: {exc}"
            _ORDERBOOK_RESTART_FAILURES += 1


def _update_orderbook_symbols_safely(engine: OrderBookEngine, normalized: list[str]) -> bool:
    """Update subscriptions on the ORDERBOOK-owned event loop when it is running."""
    current = list(getattr(engine, "symbols", []) or [])
    # Subscription order has no semantic meaning. Avoid reconnects when the
    # selected universe contains the same symbols in a different ranking order.
    if set(current) == set(normalized):
        return False

    loop = getattr(engine, "_loop", None)
    running = bool(getattr(engine, "_running", False))
    loop_thread_id = getattr(engine, "_loop_thread_id", None)

    if running:
        if loop is None or not loop.is_running():
            raise RuntimeError("ORDERBOOK reports running but its event loop is unavailable")
        if threading.get_ident() == loop_thread_id:
            engine.update_symbols(normalized)
            return True

        async def apply_on_engine_loop():
            engine.update_symbols(normalized)
            return True

        future = asyncio.run_coroutine_threadsafe(apply_on_engine_loop(), loop)
        try:
            return bool(future.result(timeout=15.0))
        except Exception:
            future.cancel()
            raise
    engine.update_symbols(normalized)
    return True


def ensure_orderbook_engine(symbols: list[str]) -> dict:
    """Start ORDERBOOK once and update changed subscriptions on its own loop."""
    global _ORDERBOOK_ENGINE, _ORDERBOOK_THREAD, _ORDERBOOK_ERROR
    global _ORDERBOOK_LAST_START_MONO, _ORDERBOOK_RESTART_FAILURES
    with _ORDERBOOK_LOCK:
        try:
            normalized = list(dict.fromkeys(
                str(x).strip().upper() for x in symbols
                if isinstance(x, str) and re.fullmatch(r"[A-Z0-9]{2,26}USDT", str(x).strip().upper())
            ))
            if not normalized:
                return {"status": "NO_SYMBOLS", "error": "Empty or invalid symbol universe"}

            thread_alive = bool(_ORDERBOOK_THREAD is not None and _ORDERBOOK_THREAD.is_alive())
            engine_stop_event = getattr(_ORDERBOOK_ENGINE, "stop_event", None)
            engine_was_stopped = bool(
                engine_stop_event is not None
                and callable(getattr(engine_stop_event, "is_set", None))
                and engine_stop_event.is_set()
            )

            # An OrderBookEngine is not reusable after stop(): its internal
            # asyncio stop event belongs to the previous run. Recreate it before
            # restarting a dead worker, otherwise asyncio.run() can return
            # immediately and MAIN may report STARTING while no book is collected.
            if _ORDERBOOK_ENGINE is None or (not thread_alive and engine_was_stopped):
                _ORDERBOOK_ENGINE = OrderBookEngine(normalized, config=OrderBookConfig())
            else:
                _update_orderbook_symbols_safely(_ORDERBOOK_ENGINE, normalized)

            if not thread_alive:
                now = time.monotonic()
                if _ORDERBOOK_ERROR and _ORDERBOOK_LAST_START_MONO:
                    backoff = min(
                        _ORDERBOOK_RESTART_BACKOFF_MAX_SECONDS,
                        _ORDERBOOK_RESTART_BACKOFF_BASE_SECONDS * (2 ** max(0, _ORDERBOOK_RESTART_FAILURES - 1))
                    )
                    remaining = backoff - (now - _ORDERBOOK_LAST_START_MONO)
                    if remaining > 0:
                        return {"status": "RESTART_BACKOFF", "symbols": len(normalized),
                                "retry_in_seconds": round(remaining, 1), "error": _ORDERBOOK_ERROR}
                _ORDERBOOK_ERROR = None
                _ORDERBOOK_LAST_START_MONO = now
                _ORDERBOOK_THREAD = threading.Thread(
                    target=_orderbook_runner, name="KRYPTOMAN-ORDERBOOK", daemon=True
                )
                _ORDERBOOK_THREAD.start()
                return {"status": "STARTING", "symbols": len(normalized), "error": None}

            return {"status": "RUNNING", "symbols": len(normalized), "error": _ORDERBOOK_ERROR}
        except Exception as exc:
            _ORDERBOOK_ERROR = f"{type(exc).__name__}: {exc}"
            return {"status": "ERROR", "error": _ORDERBOOK_ERROR}


def get_orderbook_component_report(symbol: str) -> dict:
    with _ORDERBOOK_LOCK:
        engine = _ORDERBOOK_ENGINE
    if engine is None:
        return {
            "module": "orderbook", "symbol": symbol, "valid": False,
            "book_valid": False, "analysis_ready": False, "signal_validity": {},
            "warnings": ["ORDERBOOK engine unavailable"],
            "errors": [_ORDERBOOK_ERROR or "Engine not started"],
        }
    try:
        report = engine.get_analysis(symbol)
        if not isinstance(report, dict):
            raise TypeError("ORDERBOOK returned a non-dict report")
        if report.get("symbol") not in (None, symbol):
            raise RuntimeError(f"ORDERBOOK symbol mismatch: requested {symbol}, received {report.get('symbol')}")
        result = copy.deepcopy(report)
        try:
            diagnostics = engine.get_runtime_diagnostics()
            result["runtime_diagnostics"] = diagnostics if isinstance(diagnostics, dict) else {}
        except Exception as exc:
            result.setdefault("warnings", []).append(
                f"ORDERBOOK runtime diagnostics unavailable: {type(exc).__name__}: {exc}"
            )
        result["main_snapshot_at"] = utc_now()
        return result
    except Exception as exc:
        return {
            "module": "orderbook", "symbol": symbol, "valid": False,
            "book_valid": False, "analysis_ready": False, "signal_validity": {},
            "warnings": [], "errors": [f"{type(exc).__name__}: {exc}"],
        }


def ensure_blockchain_collector() -> dict:
    """Keep the collector alive; retry failed starts with bounded backoff."""
    global _BLOCKCHAIN_START_ATTEMPTED, _BLOCKCHAIN_START_REPORT
    global _BLOCKCHAIN_LAST_ATTEMPT_MONO, _BLOCKCHAIN_RESTART_FAILURES
    if not BLOCKCHAIN_AUTOSTART:
        return {"status": "UNAVAILABLE_OPTIONAL_CONTEXT", "informational_only": True,
                "error": _BLOCKCHAIN_LOAD_ERROR}
    with _BLOCKCHAIN_START_LOCK:
        try:
            current = blockchain_component.get_blockchain_status()
            if isinstance(current, dict) and current.get("running") is True:
                _BLOCKCHAIN_START_ATTEMPTED = True
                _BLOCKCHAIN_RESTART_FAILURES = 0
                _BLOCKCHAIN_START_REPORT = {"status": "ALREADY_RUNNING"}
                return dict(_BLOCKCHAIN_START_REPORT)
        except Exception:
            current = None

        now = time.monotonic()
        if _BLOCKCHAIN_LAST_ATTEMPT_MONO:
            backoff = min(300.0, 15.0 * (2 ** max(0, _BLOCKCHAIN_RESTART_FAILURES - 1)))
            remaining = backoff - (now - _BLOCKCHAIN_LAST_ATTEMPT_MONO)
            if remaining > 0:
                report = dict(_BLOCKCHAIN_START_REPORT)
                report.update({"status": "RESTART_BACKOFF", "retry_in_seconds": round(remaining, 1)})
                return report

        _BLOCKCHAIN_LAST_ATTEMPT_MONO = now
        try:
            result = blockchain_component.start_blockchain_collector()
            if not isinstance(result, dict):
                raise TypeError("BLOCKCHAIN start function returned a non-dict report")
            status = str(result.get("status", "")).upper()
            if status in {"STARTED", "ALREADY_RUNNING"}:
                _BLOCKCHAIN_START_REPORT = dict(result)
                _BLOCKCHAIN_START_ATTEMPTED = True
                _BLOCKCHAIN_RESTART_FAILURES = 0
            else:
                _BLOCKCHAIN_START_REPORT = dict(result)
                _BLOCKCHAIN_START_REPORT.setdefault("error", "Collector did not confirm successful startup")
                _BLOCKCHAIN_START_ATTEMPTED = False
                _BLOCKCHAIN_RESTART_FAILURES += 1
        except Exception as exc:
            _BLOCKCHAIN_START_REPORT = {"status": "ERROR", "error": f"{type(exc).__name__}: {exc}"}
            _BLOCKCHAIN_START_ATTEMPTED = False
            _BLOCKCHAIN_RESTART_FAILURES += 1
        return dict(_BLOCKCHAIN_START_REPORT)


def get_blockchain_component_report() -> dict:
    """Operational/raw-chain status; not a directional buy/sell signal."""
    # Disabled by default: do not touch the on-chain SQLite database or any
    # RPC/provider code on the market-scan critical path.
    if not BLOCKCHAIN_AUTOSTART:
        return {
            "module": "blockchain", "status": "DISABLED",
            "collector_running": False, "fresh": False,
            "analysis_type": "OPTIONAL_CONTEXT_DISABLED",
            "directional_signal": None, "optional_context_only": True,
            "signal_gate": False,
            "warnings": ["BLOCKCHAIN is disabled by default; it is not queried and cannot gate market signals."],
        }
    try:
        status = blockchain_component.get_blockchain_status()
        local_state = blockchain_component.analyze_blockchain_state()
        last_cycle = status.get("last_cycle")
        finished_at = last_cycle.get("finished_at") if isinstance(last_cycle, dict) else None
        age = _timestamp_age_seconds(finished_at)
        collector_running = status.get("running") is True
        # Blockchain scans networks sequentially. The freshness window must
        # cover the configured worst-case per-network budget; a fixed 180s
        # threshold falsely marks a healthy 10-network cycle stale.
        network_count = max(1, len(getattr(blockchain_component, "NETWORKS", {}) or {}))
        per_network_budget = safe_float(
            getattr(blockchain_component, "MAX_CYCLE_SECONDS_PER_NETWORK", 45.0)
        ) or 45.0
        poll_interval = safe_float(
            getattr(blockchain_component, "POLL_INTERVAL_SECONDS", 30.0)
        ) or 30.0
        freshness_limit = max(180.0, network_count * per_network_budget + 2.0 * poll_interval)
        fresh = collector_running and age is not None and age <= freshness_limit
        last_status = last_cycle.get("status", "INITIALIZING") if isinstance(last_cycle, dict) else "INITIALIZING"
        return {
            "module": "blockchain",
            "status": last_status if fresh else ("STALE" if collector_running else "UNAVAILABLE"),
            "last_cycle_status": last_status,
            "last_cycle_finished_at": finished_at,
            "age_seconds": round(age, 1) if age is not None else None,
            "freshness_limit_seconds": round(freshness_limit, 1),
            "fresh": fresh,
            "collector_running": collector_running,
            "network_health": status.get("network_health", {}),
            "local_state": local_state,
            "analysis_type": "RAW_BLOCKCHAIN_TRANSFER_FACTS_ONLY",
            "directional_signal": None,
            "warnings": ["On-chain transfer events (native and supported token transfers) are not equivalent to exchange net buying/selling."]
            + ([] if fresh else ["BLOCKCHAIN snapshot is stale or collector is not running; it is informational only."]),
        "optional_context_only": True,
        "signal_gate": False,
        }
    except Exception as exc:
        return {
            "module": "blockchain", "status": "UNAVAILABLE", "directional_signal": None,
            "errors": [f"{type(exc).__name__}: {exc}"],
        }


def _apply_decisions_preliminary(report: dict, orderbook_report: dict, blockchain_report: dict,
                                 whale_report: Optional[dict] = None) -> dict:
    """DECISIONS is preliminary only; MAIN remains final authority."""
    bb = report.get("bollinger_context") if isinstance(report.get("bollinger_context"), dict) else {}
    fib = report.get("fibonacci_context") if isinstance(report.get("fibonacci_context"), dict) else {}
    structure = report.get("market_structure") if isinstance(report.get("market_structure"), dict) else {}
    supports = report.get("support_levels") if isinstance(report.get("support_levels"), list) else []
    resistances = report.get("resistance_levels") if isinstance(report.get("resistance_levels"), list) else []
    price = safe_float(report.get("price"))
    atr_value = safe_float(report.get("atr14"))
    near_support = (price is not None and atr_value is not None and atr_value > 0
                    and any(valid_number(x) and 0 < price - x <= atr_value * 1.5 for x in supports))
    near_resistance = (price is not None and atr_value is not None and atr_value > 0
                       and any(valid_number(x) and 0 < x - price <= atr_value * 1.5 for x in resistances))
    sr_direction = "LONG" if near_support and not near_resistance else "SHORT" if near_resistance and not near_support else "NEUTRAL"
    sr_score = 0.15 if sr_direction in ("LONG", "SHORT") else 0.0
    volume_direction = ("LONG" if report.get("volume_confirmed") is True
                        and valid_number(price) and report.get("price") > 0
                        and report.get("direction") == "LONG BIAS" else "NEUTRAL")
    # Directional participation is derived from the last-candle evidence stored
    # by analyze_market, not from volume magnitude alone.
    family_scores = report.get("indicator_family_scores") if isinstance(report.get("indicator_family_scores"), dict) else {}
    participation = family_scores.get("participation") if isinstance(family_scores.get("participation"), dict) else {}
    volume_direction = participation.get("direction", "NEUTRAL")
    stochastic_value = safe_float(report.get("stochastic"))
    technical = {
        "ema20": report.get("ema20"), "ema50": report.get("ema50"),
        "ema200": report.get("ema200"), "rsi": report.get("rsi14"),
        "macd_histogram": report.get("macd_histogram"), "vwap": report.get("vwap"),
        "adx": report.get("adx"), "plus_di": report.get("plus_di"),
        "minus_di": report.get("minus_di"), "atr": report.get("atr14"),
        "supertrend_direction": report.get("supertrend_direction"),
        "bollinger_direction": bb.get("direction", "NEUTRAL"),
        "bollinger_score": bb.get("score", 0.0),
        "fibonacci_direction": fib.get("direction", "NEUTRAL"),
        "fibonacci_score": fib.get("score", 0.0),
        "structure_direction": structure.get("direction", "NEUTRAL"),
        "structure_score": structure.get("score", 0.0),
        "support_resistance_score": sr_score,
        "volume_ratio": report.get("volume_ratio"),
        "volume_direction": volume_direction,
        "stochastic_k": stochastic_value,
        "stochastic_state": ("OVERBOUGHT" if stochastic_value is not None and stochastic_value >= 80
                             else "OVERSOLD" if stochastic_value is not None and stochastic_value <= 20 else "NEUTRAL"),
    }
    micro = report.get("microstructure") if isinstance(report.get("microstructure"), dict) else {}
    flow = micro.get("trade_flow") if isinstance(micro.get("trade_flow"), dict) else {}
    keltner = micro.get("keltner") if isinstance(micro.get("keltner"), dict) else {}
    liquidity = micro.get("liquidity") if isinstance(micro.get("liquidity"), dict) else {}
    technical.update({
        "trade_flow_direction": flow.get("direction") if flow.get("status") == "READY" else "NEUTRAL",
        "trade_flow_delta_pct": flow.get("volume_delta_pct") if flow.get("status") == "READY" else None,
        "keltner_direction": keltner.get("direction") if keltner.get("status") == "READY" else "NEUTRAL",
        "keltner_expanding": keltner.get("expanding") is True,
        "liquidity_event_direction": liquidity.get("direction") if liquidity.get("status") == "READY" else "NEUTRAL",
        "liquidity_event": liquidity.get("event", "NONE"),
    })
    ticker = _TICKER_MARKET_CONTEXT.get(report.get("symbol"), {})
    whale_snapshot = whale_report if isinstance(whale_report, dict) else get_whale_component_report()
    whale_fresh = whale_snapshot.get("fresh") is True
    whale_context = {
        "status": whale_snapshot.get("status", "UNAVAILABLE") if whale_fresh else "STALE",
        "fresh": whale_fresh,
        "age_seconds": whale_snapshot.get("age_seconds"),
        "alerts": [item for item in whale_snapshot.get("alerts", [])
                   if whale_fresh and isinstance(item, dict)
                   and (item.get("asset") in {report.get("symbol"), str(report.get("symbol", "")).removesuffix("USDT")})],
    }
    result = analyze_decision(
        technical=technical, current_price=report.get("price"),
        orderbook=orderbook_report, derivatives=ticker, news=None,
        onchain=blockchain_report, whales=whale_context, social=None,
        min_confidence=DECISION_MIN_CONFIDENCE,
        required_votes=DECISION_REQUIRED_VOTES,
    )
    preliminary = result.to_report() if hasattr(result, "to_report") else {
        "status": "INVALID_REPORT", "direction": "NEUTRAL", "approved": False,
        "warnings": ["DECISIONS report contract unavailable"],
    }
    # Validate the complete DECISIONS contract before allowing it to influence
    # MAIN direction. A malformed/partial report is informational only.
    required_numeric = ("confidence", "score_long", "score_short")
    contract_errors = []
    if not isinstance(preliminary, dict):
        contract_errors.append("DECISIONS report is not a dict")
        preliminary = {}
    for field in required_numeric:
        if not valid_number(preliminary.get(field)):
            contract_errors.append(f"DECISIONS field {field} is missing/non-finite")
    if valid_number(preliminary.get("confidence")) and not 0.0 <= preliminary["confidence"] <= 1.0:
        contract_errors.append("DECISIONS confidence is outside 0..1")
    if preliminary.get("component") != "DECISIONS":
        contract_errors.append("DECISIONS component marker is missing/invalid")
    if not isinstance(preliminary.get("schema_version"), str) or not preliminary.get("schema_version"):
        contract_errors.append("DECISIONS schema_version is missing")
    if preliminary.get("decision_scope") != "PRELIMINARY_TECHNICAL_ONLY" or preliminary.get("final_decision") is not False:
        contract_errors.append("DECISIONS scope/finality contract is invalid")
    if not isinstance(preliminary.get("status"), str) or not preliminary.get("status"):
        contract_errors.append("DECISIONS status is missing")
    if preliminary.get("direction") not in ("LONG", "SHORT", "NEUTRAL"):
        contract_errors.append("DECISIONS direction is invalid")
    if not isinstance(preliminary.get("approved"), bool):
        contract_errors.append("DECISIONS approved must be bool")
    for field in ("evidence", "warnings", "missing_data"):
        if not isinstance(preliminary.get(field), list):
            contract_errors.append(f"DECISIONS {field} must be a list")
    if not isinstance(preliminary.get("source_status"), dict):
        contract_errors.append("DECISIONS source_status must be a dict")
    for field in ("directional_votes", "required_votes"):
        value = preliminary.get(field)
        if not isinstance(value, int) or isinstance(value, bool) or value < 0:
            contract_errors.append(f"DECISIONS {field} must be a non-negative integer")
    if contract_errors:
        report["direction"] = "NEUTRAL"
        report["decisions_report"] = {
            "status": "INVALID_REPORT", "direction": "NEUTRAL", "approved": False,
            "warnings": contract_errors, "final_decision": False,
        }
        report["warnings"] = unique_messages(list(report.get("warnings", [])) + contract_errors)
        return report

    # DECISIONS supplies capped per-family evidence and a preliminary single-
    # frame label. MAIN applies the final 4-of-5 rule only after cross-timeframe
    # aggregation; Order Book/news/derivatives cannot add technical-family votes.
    direction = preliminary["direction"] if preliminary.get("approved") is True else "NEUTRAL"
    report["direction"] = "LONG BIAS" if direction == "LONG" else "SHORT BIAS" if direction == "SHORT" else "NEUTRAL"
    report["long_score"] = float(preliminary["score_long"])
    report["short_score"] = float(preliminary["score_short"])
    report["score_difference"] = report["long_score"] - report["short_score"]
    report["evidence"] = list(preliminary.get("evidence", []))
    report["warnings"] = unique_messages(list(report.get("warnings", [])) + list(preliminary.get("warnings", [])))
    report["decisions_report"] = preliminary
    return report


def _reject_signal(report: dict, reason: str) -> None:
    report["signal_approved"] = False
    report["signal_status"] = "REJECTED"
    report.setdefault("signal_reasons", []).append(reason)
    report["signal_reasons"] = unique_messages(report["signal_reasons"])
    report["signal_message"] = "Отклонено: компонентная проверка не пройдена."
    scenario = report.get("profitability_scenario")
    if isinstance(scenario, dict):
        scenario["approved"] = False
        scenario["signal_approved"] = False
        scenario["scenario_status"] = "REJECTED"
        scenario.setdefault("reasons", []).append(reason)
        scenario["reasons"] = unique_messages(scenario["reasons"])


def apply_orderbook_gate(report: dict) -> None:
    """Treat ORDERBOOK availability as evidence quality, not a blanket veto.

    Only a fresh, valid and symbol-matched book may contribute directional
    evidence. Missing/stale/invalid book data is reported as unavailable and
    cannot be silently interpreted as bearish or bullish.
    """
    ob = report.get("orderbook_report")
    expected_symbol = report.get("symbol")
    if not isinstance(ob, dict):
        report.setdefault("warnings", []).append("ORDERBOOK unavailable: no usable report; other independent sources remain eligible")
        report["orderbook_usable"] = False
        return
    returned_symbol = ob.get("symbol")
    if returned_symbol not in (None, expected_symbol):
        report.setdefault("warnings", []).append(
            f"ORDERBOOK ignored because symbol mismatch: expected {expected_symbol!r}, received {returned_symbol!r}"
        )
        report["orderbook_usable"] = False
        return
    usable = ob.get("book_valid") is True and ob.get("analysis_ready") is True
    report["orderbook_usable"] = usable
    if not usable:
        errors = ob.get("errors") if isinstance(ob.get("errors"), list) else []
        detail = "; ".join(str(x) for x in errors[:2])
        warning = "ORDERBOOK is not analysis-ready; its absence does not veto the signal"
        if detail:
            warning += f": {detail}"
        report.setdefault("warnings", []).append(warning)


def apply_mtf_gate(report: dict) -> None:
    """Expose the already-computed shared MTF decision without weakening it.

    All 4h/2h/1h/30m/15m/5m frames are required and validated before admission.
    A direction-only disagreement on one senior frame is contextual, but a
    confirmed opposing BOS/MSS/CHoCH or strong opposing structure is a hard
    block. An opposing senior majority also blocks unless the shared evaluator
    confirms the documented structural-reversal exception.
    """
    alignment = report.get("multi_timeframe_alignment")
    if not isinstance(alignment, dict):
        return
    status = alignment.get("status")
    report["mtf_conflict_weight"] = 1.0 if status == "CONFLICT" else 0.5 if status == "PARTIAL" else 0.0
    if alignment.get("hard_higher_conflict") is True:
        strong_frames = alignment.get("strong_senior_conflict_frames") or []
        report.setdefault("warnings", []).append(
            "CRITICAL MTF BLOCK: "
            + ("strong opposing senior structure on " + ", ".join(str(x) for x in strong_frames) + "; "
               if strong_frames else "senior-frame majority opposes the candidate; ")
            + "shared MTF consensus withheld the trade direction."
        )
    elif status == "CONFLICT":
        report.setdefault("warnings", []).append(
            "MTF conflict: required 4h/2h/1h/30m/15m/5m coverage, 5m/15m working alignment, or structural admission checks failed. Confirmed opposing 30m/senior BOS/MSS/CHoCH and an opposing senior majority block unless a confirmed structural reversal passes."
        )


# ------------------------------ HELPERS ------------------------------
def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _timestamp_age_seconds(value: Any) -> Optional[float]:
    """Parse an ISO-8601 timestamp and return its non-negative age."""
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        age = (datetime.now(timezone.utc) - parsed.astimezone(timezone.utc)).total_seconds()
        if not math.isfinite(age) or age < -60:
            return None
        return max(0.0, age)
    except (TypeError, ValueError, OverflowError):
        return None


def valid_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def safe_float(value: Any, default: Optional[float] = None) -> Optional[float]:
    if isinstance(value, bool) or value is None:
        return default
    try:
        number = float(value)
        return number if math.isfinite(number) else default
    except (TypeError, ValueError, OverflowError):
        return default


def timeframe_label(tf: str) -> str:
    return {"1": "1m", "5": "5m", "15": "15m", "30": "30m", "60": "1h", "120": "2h", "240": "4h", "D": "1d"}.get(tf, str(tf))


def timeframe_label_from_minutes(minutes: int) -> str:
    return {1: "1m", 5: "5m", 15: "15m", 30: "30m", 60: "1h", 120: "2h", 240: "4h", 1440: "1d"}.get(minutes, f"{minutes}m")


def timeframe_seconds(tf: str) -> int:
    if tf not in TIMEFRAME_MINUTES:
        raise ValueError(f"Unsupported timeframe: {tf}")
    return TIMEFRAME_MINUTES[tf] * 60


def unique_messages(items: list[Any]) -> list[str]:
    output, seen = [], set()
    for item in items:
        if item is None:
            continue
        message = str(item).strip()
        if message and message not in seen:
            seen.add(message)
            output.append(message)
    return output


def validate_positive_number(value: Any, name: str) -> float:
    if not valid_number(value) or value <= 0:
        raise ValueError(f"{name} must be finite and positive")
    return float(value)

# ------------------------------ HTTP ------------------------------
def get_json(url: str, timeout: int = HTTP_TIMEOUT_SECONDS, retries: int = HTTP_RETRIES) -> dict:
    global _LAST_HTTP_REQUEST_TIME
    if not isinstance(url, str):
        raise ValueError("URL must be a string")
    parsed = urllib.parse.urlsplit(url)
    if (parsed.scheme.lower() != "https" or parsed.hostname is None
            or parsed.hostname.lower() != "api.bybit.com"
            or parsed.username is not None or parsed.password is not None
            or parsed.port not in (None, 443)):
        raise ValueError("Only HTTPS requests to api.bybit.com on the default port are allowed")
    if not isinstance(timeout, (int, float)) or isinstance(timeout, bool) or not math.isfinite(timeout) or timeout <= 0:
        raise ValueError("timeout must be a finite positive number")
    if not isinstance(retries, int) or isinstance(retries, bool) or retries < 0 or retries > 10:
        raise ValueError("retries must be an integer between 0 and 10")
    last_error: Optional[BaseException] = None
    for attempt in range(retries + 1):
        try:
            # Scanner and Position Monitor share this REST client. Serialize
            # request starts so concurrent workers cannot bypass the throttle.
            with _HTTP_RATE_LIMIT_LOCK:
                wait = HTTP_MIN_INTERVAL_SECONDS - (time.monotonic() - _LAST_HTTP_REQUEST_TIME)
                if wait > 0:
                    time.sleep(wait)
                request = urllib.request.Request(url, headers={"User-Agent": f"KRYPTOMAN-AI/{VERSION}", "Accept": "application/json"})
                _LAST_HTTP_REQUEST_TIME = time.monotonic()
            with urllib.request.urlopen(request, timeout=timeout) as response:
                if getattr(response, "status", 200) != 200:
                    raise RuntimeError(f"HTTP status error: {response.status}")
                raw = response.read(MAX_RESPONSE_BYTES + 1)
            if len(raw) > MAX_RESPONSE_BYTES:
                raise RuntimeError("HTTP response exceeded maximum size")
            payload = json.loads(raw.decode("utf-8"))
            if not isinstance(payload, dict):
                raise RuntimeError("JSON response is not an object")
            # Bybit commonly reports rate limiting as an application-level
            # retCode=10006 inside an otherwise successful HTTP 200 response.
            # The old transport retry handler never saw this as an exception,
            # because check_bybit_response() runs only after get_json returns.
            # Retry this specific transient response here, through the same
            # shared request-start limiter, before exposing the final payload.
            if str(payload.get("retCode")) == "10006" and attempt < retries:
                delay = min(12.0, HTTP_RETRY_DELAY_SECONDS * (2 ** attempt))
                time.sleep(delay)
                continue
            return payload
        except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError, RuntimeError) as exc:
            last_error = exc
            if attempt < retries:
                # Exponential backoff prevents synchronized worker retries
                # from recreating the same Bybit/API burst after a transient
                # network or HTTP failure.
                delay = min(12.0, HTTP_RETRY_DELAY_SECONDS * (2 ** attempt))
                time.sleep(delay)
    raise RuntimeError(f"HTTP request failed: {type(last_error).__name__}: {last_error}") from last_error


def check_bybit_response(payload: dict, endpoint: str) -> None:
    if not isinstance(payload, dict) or payload.get("retCode") != 0:
        code = payload.get("retCode") if isinstance(payload, dict) else "INVALID"
        message = payload.get("retMsg") if isinstance(payload, dict) else "invalid payload"
        raise RuntimeError(f"{endpoint}: Bybit error {code}: {message}")

# ------------------------------ UNIVERSE ------------------------------
def get_all_linear_usdt_perpetuals(force_refresh: bool = False) -> list[str]:
    global _INSTRUMENT_CACHE, _INSTRUMENT_CACHE_TIME
    now = time.monotonic()
    if _INSTRUMENT_CACHE and not force_refresh and now - _INSTRUMENT_CACHE_TIME < INSTRUMENT_CACHE_TTL_SECONDS:
        return list(_INSTRUMENT_CACHE)
    symbols, cursor, seen = set(), None, set()
    instrument_details: dict[str, dict[str, Any]] = {}
    while True:
        params: dict[str, Any] = {"category": CATEGORY, "status": "Trading", "limit": 1000}
        if cursor:
            params["cursor"] = cursor
        url = f"{BYBIT_BASE_URL}/v5/market/instruments-info?{urllib.parse.urlencode(params)}"
        payload = get_json(url)
        check_bybit_response(payload, "instruments-info")
        result = payload.get("result") or {}
        rows = result.get("list") or []
        if not isinstance(rows, list):
            raise RuntimeError("Invalid instruments list")
        for item in rows:
            if not isinstance(item, dict):
                continue
            if (item.get("status") == "Trading" and item.get("contractType") == "LinearPerpetual"
                    and item.get("quoteCoin") == "USDT" and item.get("settleCoin") == "USDT"):
                symbol = item.get("symbol")
                if isinstance(symbol, str) and re.fullmatch(r"[A-Z0-9]{2,26}USDT", symbol):
                    symbols.add(symbol)
                    lot = item.get("lotSizeFilter") or {}
                    price_filter = item.get("priceFilter") or {}
                    instrument_details[symbol] = {
                        "symbol": symbol, "category": CATEGORY,
                        "contractType": item.get("contractType"),
                        "status": item.get("status"),
                        "baseCoin": item.get("baseCoin"),
                        "quoteCoin": item.get("quoteCoin"),
                        "settleCoin": item.get("settleCoin"),
                        # Bybit linear USDT perpetual order quantity is expressed in base coin.
                        "quantityUnit": "base_coin",
                        "lotSizeFilter": dict(lot),
                        "priceFilter": dict(price_filter),
                        "leverageFilter": dict(item.get("leverageFilter") or {}),
                        "source": "bybit_v5_rest",
                        "timestamp": utc_now(),
                        "tick_size": safe_float(price_filter.get("tickSize")),
                        "qty_step": safe_float(lot.get("qtyStep")),
                        "min_order_qty": safe_float(lot.get("minOrderQty")),
                        "min_notional_value": safe_float(lot.get("minNotionalValue")),
                    }
        next_cursor = result.get("nextPageCursor") or ""
        if not next_cursor:
            break
        if next_cursor in seen:
            raise RuntimeError("Repeated instruments pagination cursor")
        seen.add(next_cursor)
        cursor = next_cursor
    if not symbols:
        raise RuntimeError("No active USDT linear perpetual instruments found")
    _INSTRUMENT_CACHE = sorted(symbols)
    global _INSTRUMENT_DETAILS
    _INSTRUMENT_DETAILS = instrument_details
    _INSTRUMENT_CACHE_TIME = time.monotonic()
    return list(_INSTRUMENT_CACHE)


def _select_symbols_with_daily_history(ranked_symbols: list[str], top_n: int) -> tuple[list[str], int, list[tuple[str, str]]]:
    """Select contracts only when every required decision frame is fresh.

    Missing, short, stale or invalid 4h/2h/1h/30m/15m/5m data rejects a symbol
    before analysis. The 1m pullback lifecycle is validated separately before
    final signal release; 1d remains optional background context.
    Successful snapshots are cached to avoid duplicate REST requests.
    """
    if not isinstance(ranked_symbols, list) or not isinstance(top_n, int) or isinstance(top_n, bool) or top_n < 1:
        raise ValueError("Invalid ranked universe selection")
    with _UNIVERSE_CANDLE_PREFLIGHT_LOCK:
        _UNIVERSE_CANDLE_PREFLIGHT_CACHE.clear()
    selected: list[str] = []
    rejected: list[tuple[str, str]] = []
    checked = 0
    required_frames = tuple(str(tf) for tf in sorted(_MTF_REQUIRED_TIMEFRAMES))
    for symbol in ranked_symbols:
        if len(selected) >= top_n:
            break
        checked += 1
        snapshots: dict[str, list[dict]] = {}
        errors: list[str] = []
        with ThreadPoolExecutor(max_workers=min(SCAN_CANDLE_WORKERS, len(required_frames)),
                                thread_name_prefix=f"KRYPTOMAN-UNIVERSE-{symbol}") as pool:
            futures = {tf: pool.submit(get_candles, symbol, tf) for tf in required_frames}
            for tf in required_frames:
                try:
                    candles = futures[tf].result()
                    interval = timeframe_seconds(tf)
                    validation = validate_candles(
                        candles, timeframe_seconds=interval,
                        max_age_seconds=interval * 2.5,
                    )
                    if (getattr(validation, "valid", False) is not True
                            or getattr(validation, "fresh", None) is not True
                            or getattr(validation, "ready_for_analysis", None) is not True):
                        details = "; ".join(map(str, getattr(validation, "errors", []) or []))
                        warnings = "; ".join(map(str, getattr(validation, "warnings", []) or []))
                        raise RuntimeError("invalid/stale/not-ready candles" +
                                           (f": {details}" if details else "") +
                                           (f"; {warnings}" if warnings else ""))
                    snapshots[tf] = candles
                except Exception as exc:
                    errors.append(f"{timeframe_label(tf)}: {type(exc).__name__}: {exc}")
        if errors:
            rejected.append((symbol, " | ".join(errors)))
            continue
        selected.append(symbol)
        with _UNIVERSE_CANDLE_PREFLIGHT_LOCK:
            for tf, candles in snapshots.items():
                _UNIVERSE_CANDLE_PREFLIGHT_CACHE[(symbol, tf)] = candles
    return selected, checked, rejected


def _get_scan_candles(symbol: str, timeframe: str) -> list[dict]:
    """Consume a preflight snapshot once; otherwise fetch fresh candles."""
    if timeframe != "D":
        with _UNIVERSE_CANDLE_PREFLIGHT_LOCK:
            cached = _UNIVERSE_CANDLE_PREFLIGHT_CACHE.pop((symbol, timeframe), None)
        if cached is not None:
            return cached
    return get_candles(symbol, timeframe)


def get_active_linear_usdt_perpetuals(top_n: int = MAX_SYMBOLS_PER_SCAN) -> list[str]:
    """Rank the active universe by turnover, spread, executable top depth and activity."""
    if not isinstance(top_n, int) or isinstance(top_n, bool) or top_n < 1:
        raise ValueError("top_n must be a positive integer")
    available = set(get_all_linear_usdt_perpetuals())
    payload = get_json(f"{BYBIT_BASE_URL}/v5/market/tickers?{urllib.parse.urlencode({'category': CATEGORY})}")
    check_bybit_response(payload, "tickers")
    server_ticker_time_ms, server_ticker_age = _validate_bybit_server_timestamp(
        payload.get("time"), "Universe ranking ticker snapshot"
    )
    rows = (payload.get("result") or {}).get("list") or []
    if not isinstance(rows, list):
        raise RuntimeError("Invalid ticker list")
    candidates: list[tuple[float, float, str]] = []
    ticker_context: dict[str, dict[str, Any]] = {}
    for row in rows:
        if not isinstance(row, dict) or row.get("symbol") not in available:
            continue
        symbol = row.get("symbol")
        turnover = safe_float(row.get("turnover24h"))
        bid, ask = safe_float(row.get("bid1Price")), safe_float(row.get("ask1Price"))
        if turnover is None or turnover < MIN_24H_TURNOVER_USDT or bid is None or ask is None or bid <= 0 or ask < bid:
            continue
        mid = (bid + ask) / 2
        spread = ((ask - bid) / mid) * 100 if mid > 0 else math.inf
        if not math.isfinite(spread) or spread > MAX_SPREAD_PCT:
            continue
        bid_size, ask_size = safe_float(row.get("bid1Size")), safe_float(row.get("ask1Size"))
        top_depth = ((bid * bid_size) + (ask * ask_size)) if bid_size is not None and ask_size is not None and bid_size > 0 and ask_size > 0 else None
        # Missing or zero executable depth is a data-quality failure, not a
        # neutral score. Such contracts cannot enter the ranked scan universe.
        if top_depth is None or not math.isfinite(top_depth) or top_depth <= 0:
            continue
        high, low = safe_float(row.get("highPrice24h")), safe_float(row.get("lowPrice24h"))
        range_pct = ((high - low) / mid * 100) if high is not None and low is not None and high >= low and mid > 0 else None
        price_change_pct = safe_float(row.get("price24hPcnt"))
        funding_rate = safe_float(row.get("fundingRate"))
        next_funding_time = row.get("nextFundingTime")
        open_interest = safe_float(row.get("openInterest"))
        open_interest_value = safe_float(row.get("openInterestValue"))
        if open_interest_value is None and open_interest is not None and open_interest > 0:
            open_interest_value = open_interest * mid
        if open_interest_value is None or open_interest_value <= 0:
            continue

        # Bounded deterministic ranking: turnover, spread, executable depth,
        # and OI notional are the primary suitability inputs. Price movement is
        # deliberately a small activity modifier, never a stand-alone reason.
        turnover_score = math.log10(max(turnover, 1.0))
        spread_score = 1.0 / (1.0 + spread)
        depth_score = math.log10(1.0 + top_depth)
        oi_score = math.log10(1.0 + open_interest_value)
        activity_score = min(abs(price_change_pct) * 100.0, 20.0) if price_change_pct is not None else 0.0
        range_score = min(range_pct, 30.0) if range_pct is not None else 0.0
        universe_score = (2.0 * turnover_score) + (1.5 * spread_score) + (0.5 * depth_score) + (0.35 * oi_score) + (0.05 * activity_score) + (0.03 * range_score)
        ticker_context[symbol] = {
            "turnover24h": turnover, "spread_pct": spread, "top_of_book_depth_usdt": top_depth,
            "open_interest": open_interest, "open_interest_value_usdt": open_interest_value,
            "range24h_pct": range_pct, "universe_score": universe_score,
            "funding_rate": funding_rate, "next_funding_time": next_funding_time,
            "mark_price": safe_float(row.get("markPrice")), "last_price": safe_float(row.get("lastPrice")),
            "price_24h_pct": price_change_pct, "high_price_24h": high, "low_price_24h": low,
            "ticker_timestamp": datetime.fromtimestamp(server_ticker_time_ms / 1000.0, tz=timezone.utc).isoformat(),
            "ticker_timestamp_ms": server_ticker_time_ms, "ticker_age_seconds": round(server_ticker_age, 3),
            "source": "BYBIT_PUBLIC_TICKER",
        }
        candidates.append((universe_score, turnover, symbol))
    candidates.sort(key=lambda item: (item[0], item[1], item[2]), reverse=True)
    ranked_symbols = [symbol for _, _, symbol in candidates]
    state_snapshot = _load_runtime_state()
    with RUNTIME_STATE_LOCK:
        decision_history_snapshot = copy.deepcopy(state_snapshot.get("decision_history", {}))
    ranked_symbols, sideways_priority = _prioritize_ranked_symbols(ranked_symbols, top_n, decision_history_snapshot)
    if sideways_priority.get("cooling_down") or sideways_priority.get("periodic_recheck"):
        print("SIDEWAYS UNIVERSE PRIORITY: "
              f"cooling_down={sideways_priority.get('cooling_down', 0)} | "
              f"periodic_recheck={sideways_priority.get('periodic_recheck') or 'NONE'}")
    selected, checked_count, rejected_candidates = _select_symbols_with_daily_history(ranked_symbols, top_n)
    global _TICKER_MARKET_CONTEXT
    _TICKER_MARKET_CONTEXT = {symbol: ticker_context[symbol] for symbol in selected}
    if not selected:
        raise RuntimeError("No ticker-eligible ranked USDT perpetual contracts available")
    print(
        f"DYNAMIC UNIVERSE: {len(selected)} intraday-ready contracts selected from "
        f"{checked_count} ranked candidates ({len(candidates)} ticker-eligible); "
        f"{len(rejected_candidates)} rejected for intraday candle readiness; "
        "daily timeframe is optional context; ranking=turnover/spread/depth/OI/activity"
    )
    for rejected_symbol, reason in rejected_candidates:
        print(f"UNIVERSE CANDIDATE SKIPPED | {rejected_symbol} | {reason[:500]}")
    return selected


def _exchange_timestamp_ms(value: Any) -> Optional[int]:
    number = safe_float(value)
    if number is None or number <= 0:
        return None
    if number < 10_000_000_000:
        number *= 1000
    return int(number) if number <= 253_402_300_799_000 else None


def _validate_bybit_server_timestamp(value: Any, source: str) -> tuple[int, float]:
    stamp_ms = _exchange_timestamp_ms(value)
    if stamp_ms is None:
        raise RuntimeError(f"{source} has no valid Bybit server timestamp")
    age_seconds = (time.time() * 1000.0 - stamp_ms) / 1000.0
    if age_seconds > MAX_TICKER_AGE_SECONDS:
        raise RuntimeError(f"{source} is stale: age={age_seconds:.3f}s")
    if age_seconds < -MAX_TICKER_FUTURE_SKEW_SECONDS:
        raise RuntimeError(f"{source} is future-dated: skew={-age_seconds:.3f}s")
    return stamp_ms, age_seconds


def collect_derivatives_context(symbol: str) -> dict:
    """Collect Bybit public open-interest and account-ratio context once per symbol."""
    context = dict(_TICKER_MARKET_CONTEXT.get(symbol, {}))
    timestamps = []
    errors = []
    try:
        params = urllib.parse.urlencode({"category": CATEGORY, "symbol": symbol, "intervalTime": "5min", "limit": 2})
        payload = get_json(f"{BYBIT_BASE_URL}/v5/market/open-interest?{params}", retries=1)
        check_bybit_response(payload, "open-interest")
        rows = (payload.get("result") or {}).get("list") or []
        oi_samples = []
        if isinstance(rows, list):
            for sample in rows:
                if not isinstance(sample, dict):
                    continue
                sample_value = safe_float(sample.get("openInterest"))
                sample_stamp = _exchange_timestamp_ms(sample.get("timestamp"))
                if sample_value is not None and sample_value > 0 and sample_stamp is not None:
                    oi_samples.append((sample_stamp, sample_value))
        oi_samples.sort(key=lambda item: item[0])
        if oi_samples:
            latest_oi_stamp, latest_oi = oi_samples[-1]
            context["open_interest"] = latest_oi
            timestamps.append(latest_oi_stamp)
            if len(oi_samples) >= 2:
                prior_oi_stamp, prior_oi = oi_samples[-2]
                if latest_oi_stamp > prior_oi_stamp and prior_oi > 0:
                    context["open_interest_change_pct"] = ((latest_oi - prior_oi) / prior_oi) * 100.0
                    context["open_interest_change_interval_minutes"] = (latest_oi_stamp - prior_oi_stamp) / 60000.0
                else:
                    context["open_interest_change_pct"] = None
                    errors.append("Open-interest change unavailable: invalid or non-increasing sample timestamps")
            else:
                context["open_interest_change_pct"] = None
                errors.append("Open-interest change unavailable: two valid timestamped samples required")
        else:
            errors.append("Open-interest endpoint returned no valid timestamped samples")
    except Exception as exc:
        errors.append(f"open_interest: {type(exc).__name__}: {exc}")
    try:
        params = urllib.parse.urlencode({"category": CATEGORY, "symbol": symbol, "period": "5min", "limit": 1})
        payload = get_json(f"{BYBIT_BASE_URL}/v5/market/account-ratio?{params}", retries=1)
        check_bybit_response(payload, "account-ratio")
        rows = (payload.get("result") or {}).get("list") or []
        if rows and isinstance(rows[0], dict):
            stamp = _exchange_timestamp_ms(rows[0].get("timestamp"))
            buy_ratio = safe_float(rows[0].get("buyRatio"))
            sell_ratio = safe_float(rows[0].get("sellRatio"))
            if stamp is not None:
                ratio_age = (time.time() * 1000.0 - stamp) / 1000.0
                if -MAX_TICKER_FUTURE_SKEW_SECONDS <= ratio_age <= 600.0:
                    context["buy_ratio"] = buy_ratio
                    context["sell_ratio"] = sell_ratio
                    if buy_ratio is not None and sell_ratio is not None and sell_ratio > 0:
                        context["long_short_ratio"] = buy_ratio / sell_ratio
                    timestamps.append(stamp)
                else:
                    context["buy_ratio"] = context["sell_ratio"] = context["long_short_ratio"] = None
                    errors.append(f"Account-ratio data stale/future-dated: age={ratio_age:.1f}s")
            else:
                context["buy_ratio"] = context["sell_ratio"] = context["long_short_ratio"] = None
                errors.append("Account-ratio timestamp unavailable; ratio excluded")
        else:
            context["buy_ratio"] = context["sell_ratio"] = context["long_short_ratio"] = None
            errors.append("Account-ratio endpoint returned no rows")
    except Exception as exc:
        errors.append(f"long_short_ratio: {type(exc).__name__}: {exc}")
    ticker_stamp = _exchange_timestamp_ms(context.get("ticker_timestamp_ms"))
    if ticker_stamp:
        timestamps.append(ticker_stamp)
    context["timestamp"] = min(timestamps) if timestamps else None
    context["source"] = "BYBIT_PUBLIC_MARKET"
    # Bybit public REST collection here does not provide a validated liquidation
    # event stream. Expose that limitation explicitly rather than inventing zero.
    context.setdefault("liquidation_context", None)
    context["liquidation_status"] = "UNAVAILABLE"
    context["open_interest_change_status"] = ("AVAILABLE" if context.get("open_interest_change_pct") is not None else "UNAVAILABLE")
    context["derivatives_status"] = "AVAILABLE" if not errors and all(context.get(key) is not None for key in ("open_interest", "open_interest_change_pct", "funding_rate", "long_short_ratio")) else "PARTIAL"
    context["derivatives_errors"] = errors
    return context

# ------------------------------ CANDLES ------------------------------
def validate_candle_structure(candle: dict) -> None:
    if not isinstance(candle, dict):
        raise ValueError("Candle must be a dictionary")
    required = ("timestamp", "open", "high", "low", "close", "volume", "turnover")
    if any(field not in candle for field in required):
        raise ValueError("Candle is missing required fields")
    ts = candle["timestamp"]
    if not isinstance(ts, int) or isinstance(ts, bool) or ts <= 0:
        raise ValueError("Invalid candle timestamp")
    for field in required[1:]:
        if not valid_number(candle[field]):
            raise ValueError(f"Invalid candle numeric field: {field}")
    if min(candle["open"], candle["high"], candle["low"], candle["close"]) <= 0:
        raise ValueError("Candle prices must be positive")
    if candle["volume"] < 0 or candle["turnover"] < 0:
        raise ValueError("Negative volume or turnover")
    if candle["high"] < max(candle["open"], candle["close"], candle["low"]):
        raise ValueError("Invalid candle high")
    if candle["low"] > min(candle["open"], candle["close"], candle["high"]):
        raise ValueError("Invalid candle low")


def get_live_market_quote(symbol: str) -> dict:
    """Fetch one fresh public ticker snapshot per symbol and scan cycle."""
    if not isinstance(symbol, str) or not re.fullmatch(r"[A-Z0-9]{2,26}USDT", symbol):
        raise ValueError("Invalid USDT perpetual symbol")
    params = urllib.parse.urlencode({"category": CATEGORY, "symbol": symbol})
    payload = get_json(f"{BYBIT_BASE_URL}/v5/market/tickers?{params}", retries=1)
    check_bybit_response(payload, "live ticker")
    rows = (payload.get("result") or {}).get("list") or []
    if not isinstance(rows, list) or not rows or not isinstance(rows[0], dict):
        raise RuntimeError(f"No live ticker returned for {symbol}")
    row = rows[0]
    if str(row.get("symbol", "")).upper() != symbol:
        raise RuntimeError(f"Live ticker symbol mismatch for {symbol}")
    server_time_ms, server_age_seconds = _validate_bybit_server_timestamp(
        payload.get("time"), f"Live ticker {symbol}"
    )
    last = safe_float(row.get("lastPrice"))
    mark = safe_float(row.get("markPrice"))
    bid, ask = safe_float(row.get("bid1Price")), safe_float(row.get("ask1Price"))
    if last is None or last <= 0:
        raise RuntimeError(f"Live ticker has invalid lastPrice for {symbol}")
    if mark is not None and mark <= 0:
        mark = None
    if bid is None or ask is None or bid <= 0 or ask < bid or ask <= 0:
        raise RuntimeError(f"Live ticker has invalid bid/ask for {symbol}")
    spread_pct = ((ask - bid) / ((ask + bid) / 2.0)) * 100.0
    if not math.isfinite(spread_pct) or spread_pct > MAX_SPREAD_PCT:
        raise RuntimeError(f"Live ticker spread is invalid or excessive for {symbol}")
    return {"last_price": last, "mark_price": mark, "bid": bid, "ask": ask,
            "spread_pct": spread_pct, "server_time_ms": int(server_time_ms),
            "server_age_seconds": round(server_age_seconds, 3),
            "received_at": utc_now(), "_received_monotonic": time.monotonic(),
            "source": "BYBIT_PUBLIC_TICKER"}


def get_recent_public_trades(symbol: str) -> dict:
    """Fetch one fresh Bybit public trade window per symbol and scan cycle."""
    if not isinstance(symbol, str) or not re.fullmatch(r"[A-Z0-9]{2,26}USDT", symbol):
        raise ValueError("Invalid USDT perpetual symbol")
    params = urllib.parse.urlencode({"category": CATEGORY, "symbol": symbol, "limit": 1000})
    payload = get_json(f"{BYBIT_BASE_URL}/v5/market/recent-trade?{params}", retries=1)
    check_bybit_response(payload, "recent public trades")
    server_time_ms, age = _validate_bybit_server_timestamp(payload.get("time"), f"Recent trades {symbol}")
    rows = (payload.get("result") or {}).get("list") or []
    if not isinstance(rows, list):
        raise RuntimeError("Invalid recent-trade list")
    normalized = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        if str(row.get("isRPITrade", "")).strip().lower() in ("true", "1"):
            continue
        normalized.append({"side": row.get("side"), "size": row.get("size"), "time": row.get("time"),
                           "price": row.get("price")})
    return {"symbol": symbol, "trades": normalized, "server_time_ms": int(server_time_ms),
            "server_age_seconds": round(age, 3), "source": "BYBIT_PUBLIC_RECENT_TRADES"}


def get_fresh_position_mark(symbol: str) -> dict:
    """Fetch a fresh public mark price without rejecting it solely for a wide spread.

    During fast markets a wide spread is itself important context, but it must
    not disable position monitoring when Bybit still supplies a fresh mark.
    """
    if not isinstance(symbol, str) or not re.fullmatch(r"[A-Z0-9]{2,26}USDT", symbol):
        raise ValueError("Invalid USDT perpetual symbol")
    params = urllib.parse.urlencode({"category": CATEGORY, "symbol": symbol})
    payload = get_json(f"{BYBIT_BASE_URL}/v5/market/tickers?{params}", retries=1)
    check_bybit_response(payload, "position-monitor tickers")
    rows = (payload.get("result") or {}).get("list") or []
    if not rows or not isinstance(rows[0], dict) or str(rows[0].get("symbol", "")).upper() != symbol:
        raise RuntimeError(f"No matching ticker returned for {symbol}")
    server_time_ms, age = _validate_bybit_server_timestamp(
        payload.get("time"), f"Position ticker {symbol}"
    )
    mark = safe_float(rows[0].get("markPrice"))
    last = safe_float(rows[0].get("lastPrice"))
    bid = safe_float(rows[0].get("bid1Price"))
    ask = safe_float(rows[0].get("ask1Price"))
    bid_size = safe_float(rows[0].get("bid1Size"))
    ask_size = safe_float(rows[0].get("ask1Size"))
    spread_pct = ((ask - bid) / ((ask + bid) / 2.0) * 100.0
                  if bid is not None and ask is not None and bid > 0 and ask >= bid else None)
    bid_depth = bid * bid_size if bid is not None and bid_size is not None and bid > 0 and bid_size > 0 else None
    ask_depth = ask * ask_size if ask is not None and ask_size is not None and ask > 0 and ask_size > 0 else None
    top_depth_usdt = bid_depth + ask_depth if bid_depth is not None and ask_depth is not None else None
    selected = mark if mark is not None and mark > 0 else last
    if selected is None or selected <= 0:
        raise RuntimeError(f"Position ticker has no positive markPrice/lastPrice for {symbol}")
    return {"price": selected, "mark_price": mark, "last_price": last,
            "bid_price": bid, "ask_price": ask,
            "bid_size": bid_size, "ask_size": ask_size,
            "bid_depth_usdt": bid_depth, "ask_depth_usdt": ask_depth,
            "top_depth_usdt": top_depth_usdt,
            "spread_pct": round(spread_pct, 6) if spread_pct is not None else None,
            "server_time_ms": int(server_time_ms), "server_age_seconds": round(age, 3),
            "source": "BYBIT_PUBLIC_TICKER"}


def get_candles(symbol: str, timeframe: str) -> list[dict]:
    if not isinstance(symbol, str) or not re.fullmatch(r"[A-Z0-9]{2,26}USDT", symbol):
        raise ValueError("Invalid USDT perpetual symbol")
    interval_ms = timeframe_seconds(timeframe) * 1000
    params = urllib.parse.urlencode({"category": CATEGORY, "symbol": symbol, "interval": timeframe, "limit": CANDLE_LIMIT})
    payload = get_json(f"{BYBIT_BASE_URL}/v5/market/kline?{params}")
    check_bybit_response(payload, "kline")
    rows = (payload.get("result") or {}).get("list") or []
    if not isinstance(rows, list):
        raise RuntimeError("Invalid candle list")
    now_ms = int(time.time() * 1000)
    candles = []
    for row in reversed(rows):
        if not isinstance(row, (list, tuple)) or len(row) < 7:
            raise RuntimeError("Invalid candle row")
        try:
            candle = {"timestamp": int(row[0]), "open": float(row[1]), "high": float(row[2]), "low": float(row[3]),
                      "close": float(row[4]), "volume": float(row[5]), "turnover": float(row[6])}
        except (TypeError, ValueError, OverflowError) as exc:
            raise RuntimeError(f"Invalid numeric candle value: {exc}") from exc
        validate_candle_structure(candle)
        if candle["timestamp"] + interval_ms <= now_ms:
            candles.append(candle)
    for previous, current in zip(candles, candles[1:]):
        delta = current["timestamp"] - previous["timestamp"]
        if delta <= 0:
            raise RuntimeError("Candle timestamps are not strictly increasing")
        if delta != interval_ms:
            missing = max(0, (delta // interval_ms) - 1)
            raise RuntimeError(
                f"Candle interval gap for {symbol} {timeframe_label(timeframe)}: "
                f"expected {interval_ms} ms, received {delta} ms "
                f"({missing} missing interval(s))"
            )
    if timeframe != "D" and len(candles) < MIN_CANDLES_REQUIRED:
        raise RuntimeError(f"Insufficient completed candles for {symbol} {timeframe_label(timeframe)}: {len(candles)}")
    return candles

# ------------------------------ INDICATORS ------------------------------
def calculate_ema(values: list[float], period: int) -> float:
    if not isinstance(period, int) or isinstance(period, bool) or period < 1 or len(values) < period:
        raise ValueError("Insufficient EMA data")
    if not all(valid_number(v) for v in values):
        raise ValueError("Invalid EMA input")
    alpha = 2.0 / (period + 1)
    result = sum(values[:period]) / period
    for value in values[period:]:
        result += alpha * (value - result)
    return result


def calculate_ema_series(values: list[float], period: int) -> list[Optional[float]]:
    if not isinstance(period, int) or isinstance(period, bool) or period < 1 or len(values) < period:
        raise ValueError("Insufficient EMA series data")
    if not all(valid_number(v) for v in values):
        raise ValueError("Invalid EMA input")
    alpha = 2.0 / (period + 1)
    ema = sum(values[:period]) / period
    result: list[Optional[float]] = [None] * (period - 1) + [ema]
    for value in values[period:]:
        ema += alpha * (value - ema)
        result.append(ema)
    return result


def calculate_rsi(values: list[float], period: int = 14) -> float:
    if not isinstance(period, int) or isinstance(period, bool) or period < 1 or len(values) <= period:
        raise ValueError("Insufficient RSI data")
    if not all(valid_number(v) for v in values):
        raise ValueError("Invalid RSI input")
    changes = [values[i] - values[i - 1] for i in range(1, len(values))]
    gains, losses = [max(x, 0.0) for x in changes], [max(-x, 0.0) for x in changes]
    avg_gain, avg_loss = sum(gains[:period]) / period, sum(losses[:period]) / period
    for i in range(period, len(gains)):
        avg_gain = (avg_gain * (period - 1) + gains[i]) / period
        avg_loss = (avg_loss * (period - 1) + losses[i]) / period
    if avg_loss == 0:
        return 100.0 if avg_gain > 0 else 50.0
    return 100.0 - 100.0 / (1.0 + avg_gain / avg_loss)


def calculate_macd(values: list[float], fast: int = 12, slow: int = 26, signal: int = 9) -> tuple[float, float, float]:
    if not all(isinstance(x, int) and not isinstance(x, bool) for x in (fast, slow, signal)) or fast < 1 or slow <= fast or signal < 1:
        raise ValueError("Invalid MACD periods")
    if len(values) < slow + signal:
        raise ValueError("Insufficient MACD data")
    fast_s, slow_s = calculate_ema_series(values, fast), calculate_ema_series(values, slow)
    macd_s = [a - b for a, b in zip(fast_s, slow_s) if a is not None and b is not None]
    signal_s = calculate_ema_series(macd_s, signal)
    if signal_s[-1] is None:
        raise ValueError("MACD signal unavailable")
    macd, sig = macd_s[-1], signal_s[-1]
    return macd, sig, macd - sig


def calculate_atr_series(candles: list[dict], period: int = 14) -> list[Optional[float]]:
    if not isinstance(period, int) or isinstance(period, bool) or period < 1 or len(candles) <= period:
        raise ValueError("Insufficient ATR data")
    tr = []
    for i in range(1, len(candles)):
        c, prev = candles[i], candles[i - 1]
        value = max(c["high"] - c["low"], abs(c["high"] - prev["close"]), abs(c["low"] - prev["close"]))
        if not valid_number(value) or value < 0:
            raise ValueError("Invalid true range")
        tr.append(value)
    output: list[Optional[float]] = [None] * len(candles)
    atr = sum(tr[:period]) / period
    output[period] = atr
    for i in range(period, len(tr)):
        atr = (atr * (period - 1) + tr[i]) / period
        output[i + 1] = atr
    return output


def calculate_atr(candles: list[dict], period: int = 14) -> float:
    value = calculate_atr_series(candles, period)[-1]
    if value is None or not valid_number(value) or value <= 0:
        raise ValueError("Latest ATR unavailable")
    return value


def calculate_volume_ratio(candles: list[dict], period: int = 20) -> float:
    if len(candles) < period + 1:
        raise ValueError("Insufficient volume data")
    average = sum(c["volume"] for c in candles[-period - 1:-1]) / period
    return candles[-1]["volume"] / average if average > 0 else 0.0


def calculate_vwap(candles: list[dict], timeframe: Optional[str] = None) -> Optional[float]:
    """Calculate an appropriate volume-weighted reference for the timeframe.

    Intraday frames use the UTC-session VWAP. A daily candle series uses a
    rolling 20-completed-day VWAP; using the last completed daily candle alone
    would collapse VWAP to that candle's HLC3 and create a false directional vote.
    Invalid timestamps/volumes never fall back to an unlabelled rolling average.
    """
    if not isinstance(candles, list) or not candles:
        return None
    try:
        daily_mode = str(timeframe or "").strip().upper() in {"D", "1D", "1440"}
        if daily_mode:
            sample = candles[-20:]
            if len(sample) < 20:
                return None
            weighted = []
            for candle in sample:
                stamp = _exchange_timestamp_ms(candle.get("timestamp"))
                high, low, close, volume = (safe_float(candle.get(key)) for key in ("high", "low", "close", "volume"))
                if (stamp is None or any(value is None for value in (high, low, close, volume))
                        or min(high, low, close) < 0 or volume <= 0):
                    return None
                weighted.append(((high + low + close) / 3.0, volume))
            denominator = sum(volume for _, volume in weighted)
            return sum(typical * volume for typical, volume in weighted) / denominator if denominator > 0 else None

        latest_ts = _exchange_timestamp_ms(candles[-1].get("timestamp"))
        if latest_ts is None:
            return None
        session_day = datetime.fromtimestamp(latest_ts / 1000.0, tz=timezone.utc).date()
        session_rows = []
        for candle in candles:
            stamp = _exchange_timestamp_ms(candle.get("timestamp"))
            if stamp is None:
                continue
            if datetime.fromtimestamp(stamp / 1000.0, tz=timezone.utc).date() != session_day:
                continue
            high, low, close, volume = (safe_float(candle.get(key)) for key in ("high", "low", "close", "volume"))
            if any(value is None for value in (high, low, close, volume)) or min(high, low, close) < 0 or volume < 0:
                continue
            session_rows.append(((high + low + close) / 3.0, volume))
        numerator = sum(typical * volume for typical, volume in session_rows)
        denominator = sum(volume for _, volume in session_rows)
        return numerator / denominator if denominator > 0 else None
    except (OverflowError, OSError, TypeError, ValueError):
        return None


def calculate_bollinger(values: list[float], period: int = 20, deviations: float = 2.0) -> tuple[float, float, float]:
    if not isinstance(period, int) or isinstance(period, bool) or period < 1 or len(values) < period or not valid_number(deviations) or deviations <= 0:
        raise ValueError("Invalid Bollinger input")
    sample = values[-period:]
    middle = sum(sample) / period
    variance = sum((v - middle) ** 2 for v in sample) / period
    sd = math.sqrt(variance)
    # Asset prices are non-negative. A mathematically negative lower band is
    # not a valid market price and violates the adapter's non-negative price
    # contract; floor only the lower band at zero without changing the period,
    # deviation multiplier, middle band or any decision threshold.
    lower = max(0.0, middle - deviations * sd)
    return middle + deviations * sd, middle, lower


def calculate_stochastic(candles: list[dict], period: int = 14) -> float:
    if not isinstance(period, int) or isinstance(period, bool) or period < 1 or len(candles) < period:
        raise ValueError("Insufficient Stochastic data")
    sample = candles[-period:]
    high, low, close = max(c["high"] for c in sample), min(c["low"] for c in sample), candles[-1]["close"]
    return 50.0 if high == low else (close - low) / (high - low) * 100.0


def calculate_adx_details(candles: list[dict], period: int = ADX_PERIOD) -> Optional[dict]:
    if not isinstance(period, int) or isinstance(period, bool) or period < 1:
        raise ValueError("ADX period must be positive")
    if len(candles) < 2 * period + 1:
        return None
    plus_dm, minus_dm, tr = [], [], []
    for i in range(1, len(candles)):
        c, p = candles[i], candles[i - 1]
        up, down = c["high"] - p["high"], p["low"] - c["low"]
        plus_dm.append(up if up > down and up > 0 else 0.0)
        minus_dm.append(down if down > up and down > 0 else 0.0)
        tr.append(max(c["high"] - c["low"], abs(c["high"] - p["close"]), abs(c["low"] - p["close"])))
    smooth_tr, smooth_plus, smooth_minus = sum(tr[:period]), sum(plus_dm[:period]), sum(minus_dm[:period])
    dx_values, latest_plus, latest_minus = [], 0.0, 0.0
    for i in range(period - 1, len(tr)):
        if i > period - 1:
            smooth_tr += tr[i] - smooth_tr / period
            smooth_plus += plus_dm[i] - smooth_plus / period
            smooth_minus += minus_dm[i] - smooth_minus / period
        if smooth_tr <= 0:
            pdi = mdi = 0.0
        else:
            pdi, mdi = 100.0 * smooth_plus / smooth_tr, 100.0 * smooth_minus / smooth_tr
        latest_plus, latest_minus = pdi, mdi
        total = pdi + mdi
        dx_values.append(100.0 * abs(pdi - mdi) / total if total > 0 else 0.0)
    if len(dx_values) < period:
        return None
    adx = sum(dx_values[:period]) / period
    for dx in dx_values[period:]:
        adx = (adx * (period - 1) + dx) / period
    if not all(valid_number(x) and 0 <= x <= 100 for x in (adx, latest_plus, latest_minus)):
        return None
    return {"adx": adx, "plus_di": latest_plus, "minus_di": latest_minus}


def calculate_supertrend(candles: list[dict], period: int = SUPERTREND_PERIOD, multiplier: float = SUPERTREND_MULTIPLIER) -> tuple[Optional[float], str]:
    if not isinstance(period, int) or isinstance(period, bool) or period < 1 or not valid_number(multiplier) or multiplier <= 0:
        raise ValueError("Invalid Supertrend parameters")
    if len(candles) <= period:
        return None, "UNAVAILABLE"
    atrs = calculate_atr_series(candles, period)
    first = next((i for i, a in enumerate(atrs) if a is not None), None)
    if first is None:
        return None, "UNAVAILABLE"
    upper: Optional[float] = None
    lower: Optional[float] = None
    trend: Optional[int] = None
    line: Optional[float] = None
    for i in range(first, len(candles)):
        atr = atrs[i]
        if atr is None or not valid_number(atr) or atr <= 0:
            return None, "UNAVAILABLE"
        c = candles[i]
        mid = (c["high"] + c["low"]) / 2.0
        basic_upper, basic_lower = mid + multiplier * atr, mid - multiplier * atr
        if i == first:
            upper, lower = basic_upper, basic_lower
            trend = 1 if c["close"] >= mid else -1
        else:
            prev_close = candles[i - 1]["close"]
            upper = basic_upper if basic_upper < upper or prev_close > upper else upper
            lower = basic_lower if basic_lower > lower or prev_close < lower else lower
            if trend == 1 and c["close"] < lower:
                trend = -1
            elif trend == -1 and c["close"] > upper:
                trend = 1
        line = lower if trend == 1 else upper
    if line is None or not valid_number(line) or line <= 0 or trend not in (1, -1):
        return None, "UNAVAILABLE"
    return line, "LONG" if trend == 1 else "SHORT"

# ------------------------------ PRICE / LOT PRECISION ------------------------------
def _round_to_step(value: float, step: Optional[float], rounding: str = "nearest") -> float:
    if not valid_number(value) or value <= 0 or not valid_number(step) or step <= 0:
        return value
    quotient = Decimal(str(value)) / Decimal(str(step))
    mode = ROUND_DOWN if rounding == "down" else ROUND_UP if rounding == "up" else ROUND_HALF_UP
    return float(quotient.to_integral_value(rounding=mode) * Decimal(str(step)))


def _numeric_price_levels(value: Any) -> list[float]:
    """Extract only explicitly named Fibonacci price fields; never ratios or arbitrary numbers."""
    found: list[float] = []
    price_keys = {"price", "level_price", "price_level", "target_price"}
    container_keys = {"levels", "price_levels", "retracement_levels", "extension_levels"}
    def walk(node: Any, allow_price: bool = False) -> None:
        if isinstance(node, dict):
            for key, child in node.items():
                token = str(key).strip().lower()
                if token in price_keys:
                    if valid_number(child) and child > 0:
                        found.append(float(child))
                    elif isinstance(child, (dict, list, tuple)):
                        walk(child, True)
                elif token in container_keys:
                    walk(child, True)
                elif allow_price and isinstance(child, (dict, list, tuple)):
                    walk(child, True)
        elif isinstance(node, (list, tuple)):
            for child in node:
                if isinstance(child, (dict, list, tuple)):
                    walk(child, allow_price)
                # Bare numeric list entries are ignored: schema is unknown.
    walk(value)
    # The supplied fibonacci.py returns models.FibonacciLevels with
    # ratio->price maps. Read only those documented price maps; never treat
    # ratio keys or arbitrary object numbers as prices.
    if value is not None and not isinstance(value, (dict, list, tuple)):
        for attribute in ("retracement", "extension"):
            mapping = getattr(value, attribute, None)
            if isinstance(mapping, dict):
                for price in mapping.values():
                    if valid_number(price) and price > 0:
                        found.append(float(price))
    return sorted(set(found))


# ------------------------------ STRUCTURE ------------------------------
def calculate_support_resistance(
    candles: list[dict], lookback: int = 100, current_price: Optional[float] = None
) -> tuple[list[float], list[float]]:
    """Return price-relative S/R, not merely pivot-low/pivot-high labels.

    A pivot low that is now above market is resistance after a breakdown; a
    pivot high that is now below market can act as support after a breakout.
    The old implementation labelled every pivot low as support and every
    pivot high as resistance regardless of the live price, which produced
    impossible reports such as all supports sitting above the market.
    """
    if not isinstance(lookback, int) or isinstance(lookback, bool) or lookback < 5:
        raise ValueError("Invalid support/resistance lookback")
    sample = candles[-lookback:]
    highs, lows = [], []
    for i in range(2, len(sample) - 2):
        h, l = sample[i]["high"], sample[i]["low"]
        if all(h > sample[j]["high"] for j in (i - 2, i - 1, i + 1, i + 2)):
            highs.append(float(h))
        if all(l < sample[j]["low"] for j in (i - 2, i - 1, i + 1, i + 2)):
            lows.append(float(l))
    if current_price is None:
        current_price = float(sample[-1]["close"]) if sample else None
    if not valid_number(current_price) or current_price <= 0:
        raise ValueError("Invalid current price for support/resistance classification")
    # Classify every confirmed pivot by its relation to current market price.
    # Keep the nearest eight levels on each side for actionable scenario logic.
    pivots = sorted(set(highs + lows))
    supports = [level for level in pivots if level < float(current_price)]
    resistances = [level for level in pivots if level > float(current_price)]
    return supports[-8:], resistances[:8]


def _build_entry_confirmation(direction: str, entry_low: float, entry_high: float) -> str:
    """Describe the internal 1m retest/recovery trigger; no 5m close wait."""
    if direction == "LONG BIAS":
        return (f"LONG: сначала цена должна вернуться в Entry Zone "
                f"{entry_low:.8g}–{entry_high:.8g}; затем отдельная более поздняя 1m-свеча "
                f"должна закрыться выше {entry_high:.8g} и своего открытия. "
                f"Без предварительного теста зоны подтверждение не засчитывается.")
    if direction == "SHORT BIAS":
        return (f"SHORT: сначала цена должна вернуться в Entry Zone "
                f"{entry_low:.8g}–{entry_high:.8g}; затем отдельная более поздняя 1m-свеча "
                f"должна закрыться ниже {entry_low:.8g} и своего открытия. "
                f"Без предварительного теста зоны подтверждение не засчитывается.")
    raise ValueError("Entry confirmation requires LONG BIAS or SHORT BIAS")


def _nearest_level(levels: list[float], price: float, side: str) -> Optional[float]:
    eligible = [x for x in levels if x < price] if side == "below" else [x for x in levels if x > price]
    return max(eligible) if side == "below" and eligible else min(eligible) if eligible else None

# ----------------------- ADVANCED INDICATOR CONTEXT -----------------------
def _bollinger_regime_context(closes: list[float], candles: list[dict], volume_ratio: float) -> dict:
    """Classify Bollinger squeeze/expansion, confirmed breakout and re-entry.

    Bands use the same 20-period population standard deviation as the legacy
    calculation. A band touch alone is never a directional signal.
    """
    period = 20
    if len(closes) < period + 2:
        return {"status": "UNAVAILABLE", "direction": "NEUTRAL", "score": 0.0}
    widths = []
    band_rows = []
    start = max(period - 1, len(closes) - 61)
    for end in range(start, len(closes)):
        sample = closes[end - period + 1:end + 1]
        middle = sum(sample) / period
        variance = sum((x - middle) ** 2 for x in sample) / period
        sd = math.sqrt(max(0.0, variance))
        upper, lower = middle + 2.0 * sd, middle - 2.0 * sd
        width = (upper - lower) / middle if middle > 0 else 0.0
        widths.append(width)
        band_rows.append((upper, middle, lower, width))
    if not band_rows:
        return {"status": "UNAVAILABLE", "direction": "NEUTRAL", "score": 0.0}
    upper, middle, lower, width = band_rows[-1]
    previous_upper, previous_middle, previous_lower, previous_width = band_rows[-2]
    sorted_widths = sorted(widths)
    q20 = sorted_widths[max(0, int((len(sorted_widths) - 1) * 0.20))]
    squeeze = len(widths) >= 20 and width <= q20 * 1.02
    expanding = width >= previous_width * 1.08 if previous_width > 0 else width > 0
    last, previous = candles[-1], candles[-2]
    price = closes[-1]
    volume_ok = valid_number(volume_ratio) and volume_ratio >= 1.2
    direction, state, score = "NEUTRAL", "INSIDE_BANDS", 0.0
    if squeeze:
        state = "SQUEEZE"
    elif price > upper and closes[-2] <= previous_upper and last["close"] > last["open"] and volume_ok and expanding:
        direction, state, score = "LONG", "CONFIRMED_BREAKOUT_UP", 0.55
    elif price < lower and closes[-2] >= previous_lower and last["close"] < last["open"] and volume_ok and expanding:
        direction, state, score = "SHORT", "CONFIRMED_BREAKOUT_DOWN", 0.55
    elif closes[-2] < previous_lower and price > lower and last["close"] > last["open"] and price > closes[-2]:
        direction, state, score = "LONG", "LOWER_BAND_REENTRY", 0.40
    elif closes[-2] > previous_upper and price < upper and last["close"] < last["open"] and price < closes[-2]:
        direction, state, score = "SHORT", "UPPER_BAND_REENTRY", 0.40
    elif price > middle:
        state = "ABOVE_MIDDLE"
    elif price < middle:
        state = "BELOW_MIDDLE"
    percent_b = (price - lower) / (upper - lower) if upper > lower else 0.5
    return {"status": "READY", "state": state, "direction": direction,
            "score": score, "upper": upper, "middle": middle, "lower": lower,
            "bandwidth": width, "previous_bandwidth": previous_width,
            "percent_b": percent_b, "squeeze": squeeze, "expanding": expanding,
            "volume_confirmed": volume_ok,
            "interpretation": "BAND_TOUCH_ALONE_IS_NOT_A_SIGNAL"}


def _market_structure_context(candles: list[dict], left: int = 2, right: int = 2) -> dict:
    """Find confirmed swing pivots and classify HH/HL/LH/LL, BOS and CHoCH."""
    sample = candles[-120:]
    highs, lows = [], []
    for i in range(left, len(sample) - right):
        h, lo = sample[i]["high"], sample[i]["low"]
        if all(h > sample[j]["high"] for j in range(i-left, i+right+1) if j != i):
            highs.append((i, float(h)))
        if all(lo < sample[j]["low"] for j in range(i-left, i+right+1) if j != i):
            lows.append((i, float(lo)))
    if len(highs) < 2 or len(lows) < 2:
        return {"status": "INSUFFICIENT", "trend": "UNKNOWN", "direction": "NEUTRAL",
                "event": "NONE", "score": 0.0, "swing_highs": [x[1] for x in highs[-2:]],
                "swing_lows": [x[1] for x in lows[-2:]]}
    h1, h2 = highs[-2][1], highs[-1][1]
    l1, l2 = lows[-2][1], lows[-1][1]
    higher_high, higher_low = h2 > h1, l2 > l1
    lower_high, lower_low = h2 < h1, l2 < l1
    trend = "BULLISH" if higher_high and higher_low else "BEARISH" if lower_high and lower_low else "RANGE_OR_MIXED"
    close = float(sample[-1]["close"])
    last_swing_high, last_swing_low = highs[-1][1], lows[-1][1]
    event, direction, score = "NONE", "NEUTRAL", 0.0
    if trend == "BULLISH" and close < last_swing_low:
        event, direction, score = "CHOCH_BEARISH", "SHORT", 0.80
    elif trend == "BEARISH" and close > last_swing_high:
        event, direction, score = "CHOCH_BULLISH", "LONG", 0.80
    elif close > last_swing_high:
        event, direction, score = "BOS_BULLISH", "LONG", 0.65
    elif close < last_swing_low:
        event, direction, score = "BOS_BEARISH", "SHORT", 0.65
    elif trend == "BULLISH":
        direction, score = "LONG", 0.25
    elif trend == "BEARISH":
        direction, score = "SHORT", 0.25
    labels = []
    if higher_high: labels.append("HH")
    elif lower_high: labels.append("LH")
    if higher_low: labels.append("HL")
    elif lower_low: labels.append("LL")
    return {"status": "READY", "trend": trend, "direction": direction,
            "event": event, "score": score, "labels": labels,
            "last_swing_high": last_swing_high, "last_swing_low": last_swing_low,
            "swing_highs": [h1, h2], "swing_lows": [l1, l2]}


def _fibonacci_reaction_context(fibonacci: Any, candles: list[dict], atr: float) -> dict:
    """Only score a Fibonacci retracement when price reacts at a valid level."""
    if fibonacci is None or len(candles) < 2:
        return {"status": "UNAVAILABLE", "direction": "NEUTRAL", "ratio": None, "score": 0.0}
    levels = getattr(fibonacci, "retracement", None)
    swing_direction = getattr(fibonacci, "direction", None)
    if not isinstance(levels, dict):
        return {"status": "UNAVAILABLE", "direction": "NEUTRAL", "ratio": None, "score": 0.0}
    last, previous = candles[-1], candles[-2]
    price = float(last["close"])
    tolerance = max(float(atr) * 0.25, price * 0.0005)
    candidates = []
    for ratio in (0.382, 0.5, 0.618, 0.786):
        level = safe_float(levels.get(ratio))
        if level is None:
            # Model instances normally retain float keys; tolerate exact text keys too.
            level = safe_float(levels.get(str(ratio)))
        if level is not None and level > 0:
            distance = abs(price - level)
            if distance <= tolerance or (last["low"] <= level <= last["high"]):
                candidates.append((distance, ratio, level))
    if not candidates:
        return {"status": "READY", "direction": "NEUTRAL", "ratio": None,
                "score": 0.0, "reaction": False, "tolerance": tolerance,
                "interpretation": "FIB_LEVEL_WITHOUT_REACTION_IS_CONTEXT_ONLY"}
    _, ratio, level = min(candidates)
    bullish_reaction = (swing_direction == "LONG" and last["close"] > last["open"]
                        and last["close"] > previous["close"] and last["close"] >= level)
    bearish_reaction = (swing_direction == "SHORT" and last["close"] < last["open"]
                        and last["close"] < previous["close"] and last["close"] <= level)
    direction = "LONG" if bullish_reaction else "SHORT" if bearish_reaction else "NEUTRAL"
    score = 0.55 if direction != "NEUTRAL" else 0.0
    return {"status": "READY", "direction": direction, "ratio": ratio,
            "level": level, "score": score, "reaction": direction != "NEUTRAL",
            "tolerance": tolerance,
            "label": "GOLDEN_RATIO_0.618" if ratio == 0.618 else f"FIB_{ratio:.3f}",
            "interpretation": "PRICE_REACTION_REQUIRED"}


# ------------------------------ MARKET ANALYSIS ------------------------------
def analyze_market(candles: list[dict], symbol: str, timeframe: str) -> dict:
    if timeframe not in TIMEFRAME_MINUTES:
        raise ValueError(f"Unsupported timeframe: {timeframe!r}")
    if not isinstance(candles, list) or len(candles) < MIN_CANDLES_REQUIRED:
        available = len(candles) if isinstance(candles, list) else 0
        raise ValueError(
            f"Insufficient completed candles for {symbol} {timeframe_label(timeframe)}: "
            f"{available}; EMA200 requires at least {MIN_CANDLES_REQUIRED}. "
            "No indicator values were fabricated."
        )
    closes = [c["close"] for c in candles]
    latest, previous, price = candles[-1], candles[-2], closes[-1]
    warnings: list[str] = []
    evidence: list[str] = []
    ema20, ema50, ema200 = calculate_ema(closes, 20), calculate_ema(closes, 50), calculate_ema(closes, 200)
    rsi = calculate_rsi(closes)
    macd, macd_signal, macd_hist = calculate_macd(closes)
    atr, volume_ratio = calculate_atr(candles), calculate_volume_ratio(candles)
    long_score = short_score = 0
    supplemental_long_score = supplemental_short_score = 0.0
    for condition, text in ((price > ema20, "Цена выше EMA20"), (ema20 > ema50, "EMA20 выше EMA50"), (price > ema200, "Цена выше EMA200")):
        if condition:
            long_score += 1; evidence.append(text)
    for condition, text in ((price < ema20, "Цена ниже EMA20"), (ema20 < ema50, "EMA20 ниже EMA50"), (price < ema200, "Цена ниже EMA200")):
        if condition:
            short_score += 1; evidence.append(text)
    if 50 < rsi < 70:
        long_score += 1; evidence.append("RSI поддерживает LONG")
    elif 30 < rsi < 50:
        short_score += 1; evidence.append("RSI поддерживает SHORT")
    elif rsi >= 70:
        warnings.append("RSI в зоне перекупленности")
    elif rsi <= 30:
        warnings.append("RSI в зоне перепроданности")
    if macd_hist > 0:
        long_score += 1; evidence.append("MACD histogram положительная")
    elif macd_hist < 0:
        short_score += 1; evidence.append("MACD histogram отрицательная")
    volume_confirmed = volume_ratio >= 1.2
    if volume_confirmed:
        if price > previous["close"]:
            long_score += 1; supplemental_long_score += 0.5; evidence.append("Объём подтверждает движение вверх")
        elif price < previous["close"]:
            short_score += 1; supplemental_short_score += 0.5; evidence.append("Объём подтверждает движение вниз")
    else:
        warnings.append("Объём не подтверждает импульс")
    vwap = calculate_vwap(candles, timeframe)
    vwap_method = "ROLLING_20D" if str(timeframe).upper() in {"D", "1D", "1440"} else "UTC_SESSION"
    if vwap is not None:
        if price > vwap: long_score += 1; evidence.append("Цена выше VWAP")
        elif price < vwap: short_score += 1; evidence.append("Цена ниже VWAP")
    adx_details = calculate_adx_details(candles)
    adx = plus_di = minus_di = None
    adx_direction, adx_strength = "UNAVAILABLE", "UNAVAILABLE"
    if adx_details:
        adx, plus_di, minus_di = adx_details["adx"], adx_details["plus_di"], adx_details["minus_di"]
        adx_direction = "LONG" if plus_di > minus_di else "SHORT" if minus_di > plus_di else "NEUTRAL"
        adx_strength = "STRONG" if adx >= ADX_TREND_THRESHOLD else "MODERATE" if adx >= ADX_MODERATE_THRESHOLD else "WEAK_OR_RANGING"
        # ADX measures strength, not direction. DI only modestly confirms an
        # already-supported direction; it is not counted as another core vote.
        if adx >= ADX_MODERATE_THRESHOLD and adx_direction == "LONG":
            supplemental_long_score += 0.20
            evidence.append("ADX/+DI/-DI: trend strength supports LONG context")
        elif adx >= ADX_MODERATE_THRESHOLD and adx_direction == "SHORT":
            supplemental_short_score += 0.20
            evidence.append("ADX/+DI/-DI: trend strength supports SHORT context")
        elif adx < ADX_MODERATE_THRESHOLD:
            warnings.append("ADX indicates weak trend/range; breakout confirmation is required")
    else:
        warnings.append("ADX unavailable: insufficient directional data")
    try:
        bb_upper, bb_middle, bb_lower = calculate_bollinger(closes)
        bollinger_context = _bollinger_regime_context(closes, candles, volume_ratio)
        if bollinger_context.get("direction") == "LONG":
            supplemental_long_score += float(bollinger_context.get("score", 0.0))
            evidence.append("Bollinger confirmed LONG: " + str(bollinger_context.get("state")))
        elif bollinger_context.get("direction") == "SHORT":
            supplemental_short_score += float(bollinger_context.get("score", 0.0))
            evidence.append("Bollinger confirmed SHORT: " + str(bollinger_context.get("state")))
        elif bollinger_context.get("state") == "SQUEEZE":
            warnings.append("Bollinger squeeze: volatility compression; direction awaits confirmed expansion")
    except Exception:
        bb_upper = bb_middle = bb_lower = None
        bollinger_context = {"status": "UNAVAILABLE", "direction": "NEUTRAL", "score": 0.0}
        warnings.append("Bollinger unavailable")
    try:
        stochastic = calculate_stochastic(candles)
    except Exception:
        stochastic = None
        warnings.append("Stochastic unavailable")
    try:
        supertrend, supertrend_direction = calculate_supertrend(candles)
        if supertrend_direction == "LONG":
            supplemental_long_score += 0.40
            evidence.append("Supertrend supports LONG")
        elif supertrend_direction == "SHORT":
            supplemental_short_score += 0.40
            evidence.append("Supertrend supports SHORT")
        else:
            warnings.append("Supertrend unavailable")
    except Exception:
        supertrend, supertrend_direction = None, "UNAVAILABLE"
        warnings.append("Supertrend unavailable")
    try:
        fibonacci = calculate_fibonacci(candles, left=3, right=3, timeframe_seconds=timeframe_seconds(timeframe))
        if fibonacci is None:
            warnings.append("Fibonacci swing structure unavailable")
    except Exception:
        fibonacci = None
        warnings.append("Fibonacci unavailable")
    fibonacci_context = _fibonacci_reaction_context(fibonacci, candles, atr)
    market_structure = _market_structure_context(candles)
    supports, resistances = calculate_support_resistance(candles, current_price=price)
    # Fibonacci + market structure + S/R form ONE structural family. This
    # avoids treating correlated swing-derived signals as independent votes.
    structural_long = structural_short = 0.0
    if fibonacci_context.get("direction") == "LONG":
        structural_long += float(fibonacci_context.get("score", 0.0))
        evidence.append("Fibonacci retracement reaction supports LONG at " + str(fibonacci_context.get("label")))
    elif fibonacci_context.get("direction") == "SHORT":
        structural_short += float(fibonacci_context.get("score", 0.0))
        evidence.append("Fibonacci retracement reaction supports SHORT at " + str(fibonacci_context.get("label")))
    elif fibonacci_context.get("ratio") is not None:
        warnings.append("Fibonacci level touched without directional candle reaction; no vote assigned")
    if market_structure.get("direction") == "LONG":
        structural_long += float(market_structure.get("score", 0.0))
        evidence.append("Market structure: " + str(market_structure.get("event") or market_structure.get("trend")))
    elif market_structure.get("direction") == "SHORT":
        structural_short += float(market_structure.get("score", 0.0))
        evidence.append("Market structure: " + str(market_structure.get("event") or market_structure.get("trend")))
    nearby_support = _nearest_level(supports, price, "below")
    nearby_resistance = _nearest_level(resistances, price, "above")
    if nearby_support is not None and atr > 0 and (price - nearby_support) <= atr * 1.5:
        structural_long += 0.15
        evidence.append("Nearby support is a structural LONG confluence zone")
    if nearby_resistance is not None and atr > 0 and (nearby_resistance - price) <= atr * 1.5:
        structural_short += 0.15
        evidence.append("Nearby resistance is a structural SHORT confluence zone")
    supplemental_long_score += min(0.95, structural_long)
    supplemental_short_score += min(0.95, structural_short)
    # Participation is one capped family; a volume spike alone cannot create
    # a direction without price movement and a technical baseline.
    if volume_confirmed:
        if price > previous["close"] and latest["close"] > latest["open"]:
            supplemental_long_score += 0.25
        elif price < previous["close"] and latest["close"] < latest["open"]:
            supplemental_short_score += 0.25
    atr_pct = atr / price if price > 0 else None
    difference = long_score - short_score
    direction = "LONG BIAS" if difference >= 2 else "SHORT BIAS" if difference <= -2 else "NEUTRAL"
    return {"timestamp_utc": utc_now(), "symbol": symbol, "timeframe": timeframe,
            "timeframe_minutes": TIMEFRAME_MINUTES[timeframe], "price": price,
            "ema20": ema20, "ema50": ema50, "ema200": ema200, "rsi14": rsi,
            "macd": macd, "macd_signal": macd_signal, "macd_histogram": macd_hist,
            "atr14": atr, "volume_ratio": volume_ratio, "volume_confirmed": volume_confirmed,
            "vwap": vwap, "vwap_method": vwap_method, "adx": adx, "plus_di": plus_di, "minus_di": minus_di,
            "adx_direction": adx_direction, "adx_trend_strength": adx_strength,
            "bollinger_upper": bb_upper, "bollinger_middle": bb_middle, "bollinger_lower": bb_lower,
            "stochastic": stochastic, "supertrend": supertrend, "supertrend_direction": supertrend_direction,
            "support_levels": supports, "resistance_levels": resistances, "fibonacci": fibonacci,
            "bollinger_context": bollinger_context, "fibonacci_context": fibonacci_context,
            "market_structure": market_structure, "atr_pct": atr_pct,
            "indicator_family_scores": {
                "trend_confirmation": {
                    "long": round((0.40 if supertrend_direction == "LONG" else 0.0) + (0.20 if adx_direction == "LONG" and adx is not None and adx >= ADX_MODERATE_THRESHOLD else 0.0), 4),
                    "short": round((0.40 if supertrend_direction == "SHORT" else 0.0) + (0.20 if adx_direction == "SHORT" and adx is not None and adx >= ADX_MODERATE_THRESHOLD else 0.0), 4),
                    "adx_is_strength_not_direction": True,
                },
                "momentum_core": "DECISIONS_UNIFIED_RSI_MACD_STOCHASTIC_FAMILY",
                "volatility_location": {"direction": bollinger_context.get("direction"), "score": round(float(bollinger_context.get("score", 0.0)), 4)},
                "structure_confluence": {"long": round(min(0.95, structural_long), 4), "short": round(min(0.95, structural_short), 4)},
                "participation": {"direction": "LONG" if volume_confirmed and price > previous["close"] and latest["close"] > latest["open"] else "SHORT" if volume_confirmed and price < previous["close"] and latest["close"] < latest["open"] else "NEUTRAL", "score": 0.25 if volume_confirmed else 0.0},
            },
            "long_score": long_score, "short_score": short_score, "score_difference": difference,
            "supplemental_long_score": round(min(3.0, supplemental_long_score), 4),
            "supplemental_short_score": round(min(3.0, supplemental_short_score), 4),
            "direction": direction, "evidence": evidence, "warnings": warnings}

# ------------------------------ SCENARIO ------------------------------
def _pullback_entry_candidates(report: dict, *, is_long: bool, price: float, atr: float) -> list[tuple[float, float, str]]:
    """Return only explicit 1m corrective swing levels; never fabricate a percentage/ATR-only entry."""
    context = report.get("pullback_entry_context")
    if not isinstance(context, dict) or context.get("status") != "CANDIDATE_CORRECTIVE_PULLBACK":
        return []
    structure = report.get("market_structure") if isinstance(report.get("market_structure"), dict) else {}
    mtf = report.get("mtf_structural_levels") if isinstance(report.get("mtf_structural_levels"), dict) else {}
    keys = ("swing_lows_1m", "pullback_lows_1m", "supports_1m", "swing_lows") if is_long else (
        "swing_highs_1m", "pullback_highs_1m", "resistances_1m", "swing_highs")
    raw = []
    for source in (report, structure, mtf):
        for key in keys:
            values = source.get(key, [])
            if isinstance(values, (list, tuple)):
                raw.extend(values)
    maximum_distance = max(2.5 * atr, price * 0.001)
    candidates = []
    for value in raw:
        level = safe_float(value)
        if level is None or level <= 0:
            continue
        if is_long and level < price and price - level <= maximum_distance:
            candidates.append((price - level, level, "1M_PULLBACK_SWING"))
        elif not is_long and level > price and level - price <= maximum_distance:
            candidates.append((level - price, level, "1M_PULLBACK_SWING"))
    # Deduplicate exact prices; closest valid confirmed pivot is preferred.
    return sorted({(distance, level, basis) for distance, level, basis in candidates}, key=lambda item: item[0])


def calculate_profitability_scenario(report: dict) -> dict:
    result = {"approved": False, "signal_approved": False, "scenario_created": False,
              "scenario_status": "NOT_CREATED", "entry_state": "NOT_CREATED", "entry_price": None, "entry_zone_low": None,
              "entry_zone_high": None, "entry_confirmation": None, "invalidation_condition": None,
              "entry_zone_basis": None, "tick_size": None, "qty_step": None,
              "stop_loss": None, "take_profit": None, "take_profit_1": None,
              "take_profit_2": None, "take_profit_3": None, "quantity": None,
              "position_notional_usdt": None, "margin_usdt": None, "risk_budget_usdt": None,
              "position_sizing_status": "USER_DECIDES_AMOUNT_AND_LEVERAGE", "leverage": None,
              "gross_profit_per_unit": None, "net_profit_per_unit": None, "net_loss_per_unit": None,
              "net_profit_on_notional_pct": None, "net_profit_on_margin_pct": None,
              "reward_to_risk": None, "reward_to_risk_target": "TP2", "funding_included": False,
              "funding_estimate_per_unit": None, "reasons": [], "warnings": []}
    price, atr, direction = report.get("price"), report.get("atr14"), report.get("direction")
    if not valid_number(price) or not valid_number(atr) or price <= 0 or atr <= 0:
        result["reasons"].append("Отсутствуют корректные цена или ATR"); return result
    if direction not in ("LONG BIAS", "SHORT BIAS"):
        result["reasons"].append("Нет определённого направления"); return result
    funding_rate = safe_float(report.get("funding_rate"))
    funding_available = funding_rate is not None
    if not funding_available:
        # Funding is a contextual cost for short-horizon scalps, not a mandatory
        # signal gate. Use zero only as an explicit unknown-cost fallback.
        # Preserve availability separately so the result never claims that an
        # unavailable funding rate was actually included in the estimate.
        funding_rate = 0.0
    try:
        validate_risk_configuration()
    except Exception as exc:
        result["reasons"].append(f"Ошибка конфигурации риска: {exc}"); return result
    is_long = direction == "LONG BIAS"
    supports = report.get("support_levels") or []
    resistances = report.get("resistance_levels") or []
    side_levels = supports if is_long else resistances
    side = "below" if is_long else "above"
    structural = _nearest_level(side_levels, price, side)
    fib_candidates = [x for x in _numeric_price_levels(report.get("fibonacci"))
                      if (x < price if is_long else x > price) and abs(x - price) <= atr]
    candidates = []
    # A valid nearby structural level may be up to 2 ATR away (or 0.10% of
    # price, whichever is wider). This permits a real pending retest zone while
    # still rejecting distant pivots; no synthetic entry levels are fabricated.
    entry_structure_distance = max(atr * 2.0, price * 0.001)
    if structural is not None and abs(structural - price) <= entry_structure_distance:
        candidates.append((abs(structural - price), structural, "SUPPORT_RESISTANCE"))
    if fib_candidates:
        fib_level = max(fib_candidates) if is_long else min(fib_candidates)
        candidates.append((abs(fib_level - price), fib_level, "FIBONACCI"))
    # If a qualified 1m counter-move was conservatively classified as a pullback,
    # use its explicit confirmed local swing as a prospective limit-entry candidate.
    # This supplements—not replaces—the existing structural and Fibonacci candidates.
    candidates.extend(_pullback_entry_candidates(report, is_long=is_long, price=price, atr=atr))
    impulse_forecast = report.get("impulse_forecast")
    forecast_entry = safe_float(impulse_forecast.get("entry_zone_mid")) if isinstance(impulse_forecast, dict) else None
    if forecast_entry is not None and forecast_entry > 0:
        forecast_distance = abs(forecast_entry - price)
        forecast_on_correct_side = forecast_entry < price if is_long else forecast_entry > price
        if forecast_on_correct_side and forecast_distance <= entry_structure_distance:
            candidates.append((forecast_distance, forecast_entry, "1M_IMPULSE_FORECAST_STRUCTURE_FIBONACCI"))
    if not candidates:
        result["reasons"].append("Нет обоснованной зоны входа по подтверждённой Support/Resistance или Fibonacci структуре")
        return result
    _, entry, entry_basis = min(candidates, key=lambda item: item[0])
    zone_half = atr * ENTRY_ZONE_ATR_WIDTH / 2.0
    entry_low, entry_high = entry - zone_half, entry + zone_half
    if entry_low <= 0:
        result["reasons"].append("Entry zone содержит недопустимую цену"); return result
    structure_context = report.get("market_structure") if isinstance(report.get("market_structure"), dict) else {}
    mtf_structural = report.get("mtf_structural_levels") if isinstance(report.get("mtf_structural_levels"), dict) else {}
    # Structural invalidation uses the nearest confirmed S/R or swing pivot
    # beyond entry. ATR supplies only the noise buffer/fallback distance; it
    # is never substituted for a missing structural entry or target.
    stop_source_levels = list(side_levels)
    stop_source_levels.extend(mtf_structural.get("supports" if is_long else "resistances", []) or [])
    stop_swing_key = "swing_lows" if is_long else "swing_highs"
    stop_swing_values = structure_context.get(stop_swing_key, [])
    if isinstance(stop_swing_values, (list, tuple)):
        stop_source_levels.extend(stop_swing_values)
    stop_source_levels.extend(mtf_structural.get(stop_swing_key, []) or [])
    stop_level = _nearest_level(
        [float(level) for level in stop_source_levels if valid_number(level) and level > 0],
        entry, side,
    )
    if stop_level is None:
        result["reasons"].append(
            "Нет подтверждённого структурного уровня инвалидации ниже/выше Entry; "
            "ATR-only Stop Loss запрещён"
        )
        return result
    candidate_distance = abs(entry - stop_level)
    if candidate_distance <= 0:
        result["reasons"].append("Структурный Stop Loss совпадает с Entry; сценарий отклонён")
        return result
    # The stop is anchored to the actual invalidation pivot. ATR only adds a
    # volatility/noise buffer; it never replaces missing or distant structure.
    structural_stop_distance = candidate_distance + max(0.15 * atr, entry * 0.00015)
    # Recent QQQUSDT replay showed the 0.35 ATR floor can place SL inside ordinary candle noise.
    # Keep a wider volatility floor while still anchoring the stop to a real invalidation pivot.
    minimum_stop_distance = max(0.75 * atr, entry * 0.0003)
    stop_distance = max(minimum_stop_distance, structural_stop_distance)
    stop = entry - stop_distance if is_long else entry + stop_distance
    # Profit targets must be real opposing structural levels, not arbitrary
    # ATR/R multiples. Combine confirmed S/R pivots, confirmed swing pivots,
    # and explicitly typed Fibonacci extension prices. If three ordered,
    # distinct structural objectives do not exist, fail closed (NO TRADE).
    target_source_levels = list(resistances if is_long else supports)
    target_source_levels.extend(mtf_structural.get("resistances" if is_long else "supports", []) or [])
    swing_key = "swing_highs" if is_long else "swing_lows"
    swing_values = structure_context.get(swing_key, [])
    if isinstance(swing_values, (list, tuple)):
        target_source_levels.extend(swing_values)
    target_source_levels.extend(mtf_structural.get(swing_key, []) or [])
    fib_obj = report.get("fibonacci")
    fib_extensions = getattr(fib_obj, "extension", None)
    if isinstance(fib_extensions, dict):
        target_source_levels.extend(fib_extensions.values())
    else:
        fib_context = report.get("fibonacci_context") if isinstance(report.get("fibonacci_context"), dict) else {}
        target_source_levels.extend(_numeric_price_levels(fib_context.get("extension_levels")))
    target_source_levels.extend(mtf_structural.get("fibonacci_extensions", []) or [])
    # Keep only structural targets whose projected net reward is positive
    # after the configured round-trip taker fee, slippage and funding estimate.
    # A too-close first pivot is skipped rather than invalidating otherwise
    # viable farther structural targets. No synthetic ATR targets are added.
    target_cost_rate = TAKER_FEE_RATE + SLIPPAGE_RATE_PER_SIDE
    target_funding_rate = funding_rate
    target_funding_cost = entry * target_funding_rate * (1.0 if is_long else -1.0)
    # ATR scales stop/entry geometry; keep the 8x-ATR horizon in volatile markets.
    # A 2% minimum search window prevents low ATR from making TP3>=1.00% unreachable.
    # Candidate objectives remain confirmed S/R, swing and Fibonacci levels only.
    valid_targets = sorted({float(level) for level in target_source_levels
                            if valid_number(level) and level > 0
                            and (level > entry if is_long else level < entry)
                            and abs(float(level) - entry) <= max(atr * 8.0, entry * 0.02)
                            and (abs(float(level) - entry)
                                 - entry * target_cost_rate
                                 - float(level) * target_cost_rate
                                 - target_funding_cost) > 0.0},
                           reverse=not is_long)
    # Deduplicate near-identical pivots (within one exchange tick or 0.05% if
    # tick metadata is unavailable) so the three targets represent distinct zones.
    tick_hint = safe_float(_INSTRUMENT_DETAILS.get(str(report.get("symbol")), {}).get("tick_size"))
    separation = tick_hint if tick_hint is not None and tick_hint > 0 else entry * 0.0005
    distinct_targets = []
    for level in valid_targets:
        if not distinct_targets or abs(level - distinct_targets[-1]) >= separation:
            distinct_targets.append(level)
    if len(distinct_targets) < 3:
        result["reasons"].append(
            f"Недостаточно подтверждённых структурных целей: найдено {len(distinct_targets)}/3; искусственные ATR-цели запрещены"
        )
        return result
    # Require meaningful price travel at every target. Select the nearest real
    # structural objective that clears each floor; never manufacture ATR targets.
    def move_pct(level: float) -> float:
        # Decimal-looking exchange prices can yield 0.299999999999997 in
        # binary float; normalize before inclusive percentage-floor checks.
        return round(abs(level - entry) / entry * 100.0, 8)

    # Detect a missed setup against the nearest real opposing structural level
    # before applying the stricter minimum-distance floors.
    nearest_structural_target = distinct_targets[0]
    if is_long and price >= nearest_structural_target:
        result["reasons"].append("Возможность LONG упущена: текущая цена уже достигла ближайшей структурной цели")
        return result
    if not is_long and price <= nearest_structural_target:
        result["reasons"].append("Возможность SHORT упущена: текущая цена уже достигла ближайшей структурной цели")
        return result

    tp1_candidates = [level for level in distinct_targets if move_pct(level) >= MIN_TP1_PRICE_MOVE_PCT]
    if not tp1_candidates:
        result["reasons"].append(
            f"Недостаточный потенциал до TP1: нет структурной цели на расстоянии >= {MIN_TP1_PRICE_MOVE_PCT:.2f}%"
        )
        return result
    tp1 = tp1_candidates[0]
    preliminary_risk_unit = (abs(entry - stop) + entry * target_cost_rate
                             + stop * target_cost_rate + max(target_funding_cost, 0.0))
    tp2_candidates = []
    for level in distinct_targets:
        if (is_long and level <= tp1) or (not is_long and level >= tp1):
            continue
        if move_pct(level) < MIN_TP2_PRICE_MOVE_PCT:
            continue
        net_reward = (abs(level - entry) - entry * target_cost_rate
                      - level * target_cost_rate - target_funding_cost)
        if preliminary_risk_unit > 0 and net_reward / preliminary_risk_unit >= MIN_REWARD_TO_RISK:
            tp2_candidates.append(level)
    if not tp2_candidates:
        result["reasons"].append(
            f"Нет структурной TP2 с движением >= {MIN_TP2_PRICE_MOVE_PCT:.2f}% и Net R/R >= {MIN_REWARD_TO_RISK:.2f}"
        )
        return result
    tp2 = tp2_candidates[0]
    tp3_candidates = [level for level in distinct_targets
                      if ((level > tp2) if is_long else (level < tp2))
                      and move_pct(level) >= MIN_TP3_PRICE_MOVE_PCT]
    if not tp3_candidates:
        result["reasons"].append(
            f"Нет третьей структурной цели с движением >= {MIN_TP3_PRICE_MOVE_PCT:.2f}%; сценарий отклонён"
        )
        return result
    tp3 = tp3_candidates[0]
    contract = _INSTRUMENT_DETAILS.get(str(report.get("symbol")), {})
    tick_size = contract.get("tick_size")
    if valid_number(tick_size) and tick_size > 0:
        entry = _round_to_step(entry, tick_size, "nearest")
        entry_low = _round_to_step(entry_low, tick_size, "down")
        entry_high = _round_to_step(entry_high, tick_size, "up")
        if is_long:
            stop = _round_to_step(stop, tick_size, "down")
            # Conservative target rounding: never push a LONG TP farther away.
            tp1, tp2, tp3 = (_round_to_step(x, tick_size, "down") for x in (tp1, tp2, tp3))
        else:
            stop = _round_to_step(stop, tick_size, "up")
            # Conservative target rounding: never push a SHORT TP farther away.
            tp1, tp2, tp3 = (_round_to_step(x, tick_size, "up") for x in (tp1, tp2, tp3))
    if min(entry, entry_low, entry_high, stop, tp1, tp2, tp3) <= 0:
        result["reasons"].append("Расчётные уровни содержат недопустимую цену"); return result
    # Conservative tick rounding can move targets closer; recheck every floor
    # against the rounded entry/targets before the scenario can be approved.
    rounded_moves = tuple(round(abs(level - entry) / entry * 100.0, 8)
                          for level in (tp1, tp2, tp3))
    if not (rounded_moves[0] >= MIN_TP1_PRICE_MOVE_PCT
            and rounded_moves[1] >= MIN_TP2_PRICE_MOVE_PCT
            and rounded_moves[2] >= MIN_TP3_PRICE_MOVE_PCT):
        result["reasons"].append(
            "После округления по tick size цели не проходят минимальные расстояния: "
            f"TP1 >= {MIN_TP1_PRICE_MOVE_PCT:.2f}%, "
            f"TP2 >= {MIN_TP2_PRICE_MOVE_PCT:.2f}%, "
            f"TP3 >= {MIN_TP3_PRICE_MOVE_PCT:.2f}%"
        )
        return result
    if not (entry_low <= entry <= entry_high):
        result["reasons"].append("Округлённый диапазон входа не содержит entry_price"); return result
    # Do not publish a fresh setup when its first structural target or stop
    # has already been crossed by the current market price. Such an alert is
    # a late entry, not a valid prospective scenario.
    if is_long and price <= stop:
        result["reasons"].append("Сценарий LONG уже инвалидирован: текущая цена достигла/пробила SL"); return result
    if is_long and price >= tp1:
        result["reasons"].append("Возможность LONG упущена: текущая цена уже достигла TP1"); return result
    if not is_long and price >= stop:
        result["reasons"].append("Сценарий SHORT уже инвалидирован: текущая цена достигла/пробила SL"); return result
    if not is_long and price <= tp1:
        result["reasons"].append("Возможность SHORT упущена: текущая цена уже достигла TP1"); return result
    if is_long and not (stop < entry < tp1 < tp2 < tp3):
        result["reasons"].append("После округления нарушена геометрия LONG уровней"); return result
    if not is_long and not (stop > entry > tp1 > tp2 > tp3):
        result["reasons"].append("После округления нарушена геометрия SHORT уровней"); return result

    # Taker fee + slippage are charged on both entry and exit notionals.
    entry_cost_rate = TAKER_FEE_RATE + SLIPPAGE_RATE_PER_SIDE
    exit_cost_rate = TAKER_FEE_RATE + SLIPPAGE_RATE_PER_SIDE
    # One funding interval is a transparent baseline, not a forecast of holding time.
    # Positive rate: longs pay; negative rate: shorts pay.
    funding_cost = entry * funding_rate * (1.0 if is_long else -1.0)
    risk_unit = abs(entry - stop) + entry * entry_cost_rate + stop * exit_cost_rate + max(funding_cost, 0.0)
    target_levels = (tp1, tp2, tp3)
    net_rewards = tuple(
        abs(target - entry) - entry * entry_cost_rate - target * exit_cost_rate - funding_cost
        for target in target_levels
    )
    if risk_unit <= 0 or not valid_number(risk_unit) or not all(valid_number(x) and x > 0 for x in net_rewards):
        result["reasons"].append("Чистая прибыль хотя бы по одной цели не покрывает торговые расходы"); return result
    net_rr_values = tuple(reward / risk_unit for reward in net_rewards)
    reward_unit = net_rewards[1]
    rr = net_rr_values[1]
    net_pct = reward_unit / entry * 100.0
    # Only underlying-price return is calculated. No leverage or margin ROI
    # is assumed, estimated, or recommended.
    net_margin_pct = None
    reasons, warnings = [], []
    if rr < MIN_REWARD_TO_RISK:
        reasons.append(f"Net Reward/Risk ниже минимума {MIN_REWARD_TO_RISK:.2f}")
    if funding_available:
        warnings.append("Funding rate учтён консервативно за один settlement; фактический платёж зависит от времени входа относительно расписания биржи и удержания позиции.")
    else:
        warnings.append("Funding rate unavailable; funding cost is unknown and excluded from the estimate.")
    # Do not claim an executable entry: require a future price confirmation and invalidate if structure breaks.
    confirmation = _build_entry_confirmation(direction, entry_low, entry_high)
    invalidation = (f"Отмена LONG: цена закрепляется ниже {stop:.8g} или теряется поддержка" if is_long
                    else f"Отмена SHORT: цена закрепляется выше {stop:.8g} или пробивается сопротивление")
    in_entry_zone = entry_low <= price <= entry_high
    initial_entry_state = "ENTRY_ZONE_ACTIVE" if in_entry_zone else "WAITING_FOR_ENTRY"
    result.update({"scenario_created": True, "entry_state": initial_entry_state, "entry_price": entry,
                   "entry_zone_low": entry_low, "entry_zone_high": entry_high,
                   "entry_approach_buffer": max(entry_high - entry_low, atr * ENTRY_APPROACH_ATR_BUFFER_MULTIPLIER),
                   "entry_zone_basis": entry_basis, "entry_type": ("PULLBACK_LIMIT_ZONE" if isinstance(report.get("pullback_entry_context"), dict) else "STRUCTURAL_ENTRY_ZONE"), "pullback_entry_context": copy.deepcopy(report.get("pullback_entry_context")) if isinstance(report.get("pullback_entry_context"), dict) else None, "tick_size": tick_size, "qty_step": contract.get("qty_step"),
                   "entry_confirmation": confirmation, "invalidation_condition": invalidation,
                   "forecast_direction": "LONG" if is_long else "SHORT",
                   "forecast_target_price": tp1,
                   "forecast_target_type": "NEAREST_VALIDATED_STRUCTURAL_TP1",
                   "forecast_expected_move_pct": move_pct(tp1),
                   "forecast_invalidation_price": stop,
                   "forecast_probability": None,
                   "forecast_horizon_minutes": None,
                   "forecast_calibration_status": "STRUCTURAL_TARGET_ONLY_NOT_CALIBRATED_PROBABILITY_OR_TIME",
                   "stop_loss": stop, "take_profit": tp3, "take_profit_1": tp1,
                   "take_profit_2": tp2, "take_profit_3": tp3, "gross_profit_per_unit": abs(tp2 - entry),
                   "net_profit_per_unit": reward_unit, "net_loss_per_unit": risk_unit,
                   "net_profit_tp1_per_unit": net_rewards[0], "net_profit_tp2_per_unit": net_rewards[1],
                   "net_profit_tp3_per_unit": net_rewards[2],
                   "net_reward_to_risk_tp1": net_rr_values[0],
                   "net_reward_to_risk_tp2": net_rr_values[1],
                   "net_reward_to_risk_tp3": net_rr_values[2],
                   "funding_included": funding_available, "funding_rate": funding_rate,
                   "funding_settlements_assumed": FUNDING_SETTLEMENTS_ASSUMED,
                   "funding_estimate_per_unit": funding_cost,
                   "net_profit_on_notional_pct": net_pct, "net_profit_on_margin_pct": net_margin_pct,
                   "reward_to_risk": rr, "reasons": reasons, "warnings": warnings})
    # No user account lookup and no automatic position sizing or leverage choice.
    result["quantity"] = None
    result["position_notional_usdt"] = None
    result["margin_usdt"] = None
    result["risk_budget_usdt"] = None
    result["position_sizing_status"] = "USER_DECIDES_AMOUNT_AND_LEVERAGE"
    result["leverage"] = None
    result["net_profit_on_margin_pct"] = None
    warnings.append("Сумму сделки и кредитное плечо самостоятельно выбирает пользователь; MAIN их не рассчитывает.")
    approved = not result["reasons"]
    result["approved"] = result["signal_approved"] = approved
    result["scenario_status"] = "APPROVED" if approved else "REJECTED"
    result["warnings"] = unique_messages(warnings)
    return result

# ------------------------------ SIGNAL QUALITY ------------------------------
def _classify_primary_market_regime(alignment: dict, candidate_side: Optional[str] = None) -> tuple[str, str]:
    """Classify 5m/15m regime; raw volume spikes alone do not prove participation."""
    frames = alignment.get("timeframes") if isinstance(alignment, dict) else None
    if not isinstance(frames, dict) or not all(isinstance(frames.get(tf), dict) for tf in ("5m", "15m")):
        return "UNKNOWN", "Primary 5m/15m diagnostics unavailable"
    primary = [frames["5m"], frames["15m"]]
    adx_values = [safe_float(frame.get("adx")) for frame in primary]
    weak_adx = [value is not None and value < ADX_MODERATE_THRESHOLD for value in adx_values]
    compressed = [str(frame.get("bollinger_state") or "").upper() == "SQUEEZE" for frame in primary]
    low_volume = [safe_float(frame.get("volume_ratio")) is not None and safe_float(frame.get("volume_ratio")) < 1.2 for frame in primary]
    structure_events = [str(frame.get("structure_event") or "NONE").upper() for frame in primary]
    confirmed_structure = any(event in {"BOS_BULLISH", "BOS_BEARISH", "CHOCH_BULLISH", "CHOCH_BEARISH"} for event in structure_events)
    confirmed_breakout = any(
        str(frame.get("bollinger_state") or "").upper() in {"CONFIRMED_BREAKOUT_UP", "CONFIRMED_BREAKOUT_DOWN"}
        or (str(frame.get("keltner_direction") or "NEUTRAL").upper() in {"LONG", "SHORT"} and frame.get("keltner_expanding") is True)
        for frame in primary)
    participation = [str((frame.get("family_directions") or {}).get("participation") or "NEUTRAL").upper() for frame in primary]
    side = str(candidate_side or "").upper()
    support_count = sum(value == side for value in participation) if side in {"LONG", "SHORT"} else 0
    if all(weak_adx) and (any(compressed) or any(low_volume)) and not confirmed_structure and not confirmed_breakout and support_count < 2:
        return "SIDEWAYS", "Both primary frames have weak ADX and compression/low activity without confirmed structure/breakout or participation on both frames"
    if side in {"LONG", "SHORT"} and all(value is not None and value >= ADX_TREND_THRESHOLD for value in adx_values):
        return "TRENDING", "Primary 5m/15m trend strength supports the candidate"
    if confirmed_structure or confirmed_breakout or any(value is not None and value >= ADX_MODERATE_THRESHOLD for value in adx_values):
        return "TRANSITIONAL", "Primary frames show movement without a fully established trend"
    return "RANGING", "Primary frames do not show a sufficiently strong directional regime"


def _update_sideways_watch_state(symbol: str, is_sideways: bool, now_epoch: Optional[float] = None, cooldown_seconds: int = 300) -> None:
    """Persist a short cooldown; the universe selector periodically rechecks sidelined symbols."""
    if not symbol:
        return
    now_value = float(now_epoch if now_epoch is not None else time.time())
    state = _load_runtime_state()
    with RUNTIME_STATE_LOCK:
        history_map = state.setdefault("decision_history", {})
        history = history_map.get(str(symbol).upper())
        if not isinstance(history, dict):
            history = {}
            history_map[str(symbol).upper()] = history
        if is_sideways:
            history["market_regime"] = "SIDEWAYS"
            history["sideways_last_recheck_epoch"] = now_value
            history["sideways_until_epoch"] = now_value + max(60, int(cooldown_seconds))
        else:
            history.pop("sideways_until_epoch", None)
            history.pop("sideways_last_recheck_epoch", None)
            if history.get("market_regime") == "SIDEWAYS":
                history["market_regime"] = "ACTIVE"
        _save_runtime_state()


def _prioritize_ranked_symbols(ranked_symbols: list[str], top_n: int, decision_history: dict, now_epoch: Optional[float] = None) -> tuple[list[str], dict]:
    """Demote sideways symbols while reserving one slot for a periodic range-exit recheck."""
    now_value = float(now_epoch if now_epoch is not None else time.time())
    history = decision_history if isinstance(decision_history, dict) else {}
    cooling, due = [], []
    ranked_set = {str(symbol).upper() for symbol in ranked_symbols}
    for symbol, record in history.items():
        normalized_symbol = str(symbol).upper()
        if normalized_symbol not in ranked_set or not isinstance(record, dict) or record.get("market_regime") != "SIDEWAYS":
            continue
        until = safe_float(record.get("sideways_until_epoch"))
        if until is None or until <= now_value:
            due.append((safe_float(record.get("sideways_last_recheck_epoch")) or 0.0, normalized_symbol))
        else:
            cooling.append(normalized_symbol)
    due.sort(key=lambda item: (item[0], item[1]))
    due_symbol = due[0][1] if due else None
    cooling_set = set(cooling)
    ordered = [str(symbol).upper() for symbol in ranked_symbols if str(symbol).upper() not in cooling_set and str(symbol).upper() != due_symbol]
    if due_symbol:
        ordered.insert(min(max(int(top_n) - 1, 0), len(ordered)), due_symbol)
    return ordered, {"cooling_down": len(cooling), "periodic_recheck": due_symbol}


def _is_validated_1m_counter_impulse_event(early_event: Optional[dict], continuation_side: Optional[str]) -> bool:
    """Return whether a 1m event is admissible timing evidence for an MTF side."""
    side = str(continuation_side or "").upper().replace(" BIAS", "").strip()
    if side not in ("LONG", "SHORT") or not isinstance(early_event, dict):
        return False
    expected_counter = "SHORT" if side == "LONG" else "LONG"
    if str(early_event.get("direction") or "").upper() != expected_counter:
        return False
    classification = str(early_event.get("classification") or "").upper()
    if classification == "COUNTER_IMPULSE_TIMING_ONLY":
        evidence = early_event.get("evidence")
        return (
            isinstance(evidence, list)
            and "COUNTER_IMPULSE_STRUCTURE_EMA20_MACD_ALIGNMENT" in evidence
        )
    if classification == "PROACTIVE_COUNTER_IMPULSE_FORECAST":
        try:
            extension_flags_passed = int(early_event.get("extension_flags_passed", 0))
        except (TypeError, ValueError, OverflowError):
            return False
        prevailing_side = str(early_event.get("prevailing_1m_direction") or "").upper()
        return extension_flags_passed >= 3 and prevailing_side == side
    return False


def _validated_countertrend_pullback(report: dict, continuation_side: Optional[str], early_event: Optional[dict]) -> bool:
    """Validate 1m counter-move as a scalp pullback against 5m direction confirmed by 15m."""
    if continuation_side not in ("LONG", "SHORT") or not isinstance(early_event, dict):
        return False
    if not _is_validated_1m_counter_impulse_event(early_event, continuation_side):
        return False
    alignment = report.get("multi_timeframe_alignment")
    frames = alignment.get("timeframes") if isinstance(alignment, dict) else None
    if not isinstance(frames, dict):
        return False
    # The pullback-timing path cannot bypass the shared MTF hard veto.
    if alignment.get("hard_higher_conflict") is True or (
        alignment.get("higher_majority_opposition") is True
        and alignment.get("confirmed_senior_reversal") is not True
    ):
        return False
    for tf in ("5m", "15m"):
        frame = frames.get(tf)
        if not isinstance(frame, dict):
            return False
        direction = str(frame.get("direction") or frame.get("bias") or "").upper().replace(" BIAS", "")
        if direction != continuation_side:
            return False
    # 30m is a mandatory local-structure frame; a confirmed opposing
    # BOS/MSS/CHoCH vetoes the pullback continuation. Missing-frame coverage
    # is rejected by the shared six-frame MTF admission gate upstream.
    frame30 = frames.get("30m")
    if isinstance(frame30, dict):
        direction30 = str(frame30.get("direction") or frame30.get("bias") or "").upper().replace(" BIAS", "")
        structure30 = str(frame30.get("structure_event") or frame30.get("event") or "").upper()
        if direction30 in ("LONG", "SHORT") and direction30 != continuation_side and any(
            token in structure30 for token in ("CHOCH", "MSS", "BOS")
        ):
            return False
    # Senior majority conflicts are hard-vetoed by shared MTF consensus;
    # this secondary pullback validator independently refuses that blocked state.
    mtf = report.get("indicator_context_mtf")
    structure_events = mtf.get("structure_events", []) if isinstance(mtf, dict) else []
    if isinstance(structure_events, list):
        opposite_event = "BEARISH" if continuation_side == "LONG" else "BULLISH"
        for item in structure_events:
            event_text = (str(item.get("event") or item.get("type") or item).upper()
                          if isinstance(item, dict) else str(item).upper())
            if opposite_event in event_text and any(token in event_text for token in ("CHOCH", "MSS", "BOS")) and str(item.get("timeframe") if isinstance(item, dict) else "").lower() in ("5m", "15m"):
                return False
    structure = report.get("market_structure") if isinstance(report.get("market_structure"), dict) else {}
    event = str(structure.get("event") or "").upper()
    if any(token in event for token in ("CHOCH", "MSS", "BOS")) and (
        ("BEARISH" in event and continuation_side == "LONG")
        or ("BULLISH" in event and continuation_side == "SHORT")):
        return False
    return True


def _crowding_exhaustion_gate(report: dict, direction: str) -> dict:
    """Block crowded, extended entries only when independent exhaustion risks cluster."""
    side = str(direction or "").upper().replace(" BIAS", "")
    if side not in ("LONG", "SHORT"):
        return {"blocked": False, "crowded": False, "risk_flags": [], "reason": None}
    derivatives = report.get("derivatives_report") if isinstance(report.get("derivatives_report"), dict) else {}
    ratio = safe_float(derivatives.get("long_short_ratio"))
    funding = safe_float(derivatives.get("funding_rate"))
    crowded = (
        (side == "LONG" and ((ratio is not None and ratio >= 1.8) or (funding is not None and funding >= 0.001)))
        or (side == "SHORT" and ((ratio is not None and ratio <= 0.55) or (funding is not None and funding <= -0.001)))
    )
    rsi = safe_float(report.get("rsi14"))
    stochastic = safe_float(report.get("stochastic"))
    extended = (
        (side == "LONG" and ((rsi is not None and rsi >= 70) or (stochastic is not None and stochastic >= 90)))
        or (side == "SHORT" and ((rsi is not None and rsi <= 30) or (stochastic is not None and stochastic <= 10)))
    )
    volume_ratio = safe_float(report.get("volume_ratio"))
    primary_participation = report.get("primary_participation_diagnostics")
    participation_confirmed = False
    opposing_participation_frames = []
    if isinstance(primary_participation, dict):
        for tf in ("5m", "15m"):
            evidence = primary_participation.get(tf)
            if not isinstance(evidence, dict) or str(evidence.get("status") or "").upper() != "CONFIRMED":
                continue
            evidence_side = str(evidence.get("direction") or "").upper().replace(" BIAS", "")
            if evidence_side == side:
                participation_confirmed = True
            elif evidence_side in ("LONG", "SHORT"):
                opposing_participation_frames.append(tf)
    # Weak/absent volume is a risk flag unless real trade-flow participation
    # confirms the candidate side. Opposing confirmed flow is tracked separately
    # so crowding + weak activity + aggressive opposite flow cannot pass as a
    # harmless warning merely because only one primary frame has confirmed it.
    participation = (volume_ratio is None or volume_ratio < 1.2) and not participation_confirmed
    atr = safe_float(report.get("atr14"))
    price = safe_float(report.get("price"))
    opposing_levels = report.get("resistance_levels" if side == "LONG" else "support_levels")
    near_opposing_level = False
    if atr is not None and atr > 0 and price is not None and price > 0 and isinstance(opposing_levels, (list, tuple)):
        max_distance = max(0.75 * atr, price * 0.001)
        near_opposing_level = any(
            (level := safe_float(value)) is not None
            and ((side == "LONG" and level > price and level - price <= max_distance)
                 or (side == "SHORT" and level < price and price - level <= max_distance))
            for value in opposing_levels
        )
    alignment = report.get("multi_timeframe_alignment") if isinstance(report.get("multi_timeframe_alignment"), dict) else {}
    senior_opposition = bool(alignment.get("context_opposite_frames"))
    mtf_context = report.get("indicator_context_mtf") if isinstance(report.get("indicator_context_mtf"), dict) else {}
    senior_choch = bool(mtf_context.get("senior_opposite_choch_frames"))
    structure_risk = senior_opposition or senior_choch
    flags = []
    if extended: flags.append("PRICE_EXHAUSTION")
    if participation: flags.append("WEAK_PARTICIPATION")
    if opposing_participation_frames: flags.append("OPPOSING_PARTICIPATION")
    if near_opposing_level: flags.append("NEAR_OPPOSING_STRUCTURE")
    if structure_risk: flags.append("OPPOSING_HIGHER_TIMEFRAME_CONTEXT")
    blocked = crowded and len(flags) >= 2
    return {
        "blocked": blocked, "crowded": crowded, "risk_flags": flags,
        "long_short_ratio": ratio, "funding_rate": funding,
        "participation_confirmed_by_trade_flow": participation_confirmed,
        "opposing_participation_frames": opposing_participation_frames,
        "reason": (f"{side} crowding combined with {', '.join(flags)}" if blocked else None),
    }


def evaluate_signal_quality(report: dict) -> dict:
    reasons, warnings = [], []
    for field in ("warnings", "core_warnings", "technical_contract_warnings"):
        values = report.get(field, [])
        if isinstance(values, list): warnings.extend(values)
    if report.get("core_technical_contract_passed") is not True:
        reasons.append("Адаптер не прошёл проверку symbol/timeframe/значений")
    if report.get("core_validation_passed") is not True:
        reasons.append("Основная проверка рыночных данных не пройдена")
    direction, difference = report.get("direction"), report.get("score_difference")
    if direction not in ("LONG BIAS", "SHORT BIAS") or not valid_number(difference) or abs(difference) < MIN_DIRECTIONAL_SCORE_MARGIN:
        reasons.append("Нет достаточного направленного преимущества")
    vr = report.get("volume_ratio")
    if not valid_number(vr): warnings.append("Объёмные данные отсутствуют")
    elif vr < 1.2: warnings.append("Слабое подтверждение объёмом")
    rsi, hist = report.get("rsi14"), report.get("macd_histogram")
    if direction == "LONG BIAS":
        if not valid_number(rsi) or rsi <= 50: warnings.append("RSI не подтверждает бычий импульс")
        if not valid_number(hist) or hist <= 0: warnings.append("MACD не подтверждает бычий импульс")
    elif direction == "SHORT BIAS":
        if not valid_number(rsi) or rsi >= 50: warnings.append("RSI не подтверждает медвежий импульс")
        if not valid_number(hist) or hist >= 0: warnings.append("MACD не подтверждает медвежий импульс")
    stochastic = safe_float(report.get("stochastic"))
    if stochastic is not None and 0 <= stochastic <= 100:
        if direction == "LONG BIAS" and stochastic >= 90:
            warnings.append("Stochastic is extremely overbought; avoid chasing an extended LONG")
        elif direction == "SHORT BIAS" and stochastic <= 10:
            warnings.append("Stochastic is extremely oversold; avoid chasing an extended SHORT")
    adx, pdi, mdi = report.get("adx"), report.get("plus_di"), report.get("minus_di")
    if not all(valid_number(x) and 0 <= x <= 100 for x in (adx, pdi, mdi)):
        warnings.append("ADX/+DI/-DI не полностью доступны")
    elif adx < ADX_MODERATE_THRESHOLD:
        warnings.append("ADX указывает на слабый тренд или боковой рынок")
    derivatives = report.get("derivatives_report")
    if not isinstance(derivatives, dict) or derivatives.get("ready_for_analysis") is not True:
        warnings.append("Derivatives context incomplete or not freshness-verified")
    else:
        funding = safe_float(derivatives.get("funding_rate"))
        ratio = safe_float(derivatives.get("long_short_ratio"))
        if funding is not None and abs(funding) >= 0.001:
            warnings.append("Funding rate elevated; crowded positioning/holding cost should be reviewed")
        if ratio is not None:
            if direction == "LONG BIAS" and ratio <= 0.70:
                warnings.append("Long/short account ratio is notably bearish against the LONG technical bias")
            elif direction == "SHORT BIAS" and ratio >= 1.40:
                warnings.append("Long/short account ratio is notably bullish against the SHORT technical bias")
    st, st_dir = report.get("supertrend"), report.get("supertrend_direction")
    if st is None or st_dir not in ("LONG", "SHORT") or not valid_number(st) or st <= 0:
        warnings.append("Supertrend не полностью доступен")
    bb_context = report.get("bollinger_context") if isinstance(report.get("bollinger_context"), dict) else {}
    if bb_context.get("state") == "SQUEEZE":
        warnings.append("Bollinger squeeze: breakout direction is not yet confirmed")
    fib_context = report.get("fibonacci_context") if isinstance(report.get("fibonacci_context"), dict) else {}
    if fib_context.get("ratio") is not None and fib_context.get("reaction") is not True:
        warnings.append("Fibonacci level is context only until a candle reaction confirms it")
    structure_context = report.get("market_structure") if isinstance(report.get("market_structure"), dict) else {}
    if structure_context.get("event", "").startswith("CHOCH_"):
        warnings.append("Market structure CHoCH: possible trend change requires confirmation")
    mtf_indicator_context = report.get("indicator_context_mtf") if isinstance(report.get("indicator_context_mtf"), dict) else {}
    structure_events = mtf_indicator_context.get("structure_events") if isinstance(mtf_indicator_context.get("structure_events"), list) else []
    final_side = "LONG" if direction == "LONG BIAS" else "SHORT" if direction == "SHORT BIAS" else None
    crowding_gate = _crowding_exhaustion_gate(report, final_side)
    report["crowding_exhaustion_diagnostics"] = crowding_gate
    if crowding_gate.get("blocked") is True:
        reasons.append("NO TRADE: " + str(crowding_gate.get("reason") or "crowding/exhaustion risk cluster"))
    early_event = report.get("early_market_warning") if isinstance(report.get("early_market_warning"), dict) else None
    validated_pullback = _validated_countertrend_pullback(report, final_side, early_event)
    if final_side and early_event and early_event.get("direction") in ("LONG", "SHORT") and early_event.get("direction") != final_side:
        if validated_pullback:
            report["pullback_entry_context"] = {
                "status": "CANDIDATE_CORRECTIVE_PULLBACK",
                "continuation_direction": final_side,
                "countermove_1m": early_event.get("direction"),
                "stage": early_event.get("stage"),
                "forecast_type": "1M_COUNTERMOVE_TO_STRUCTURAL_PULLBACK_ZONE",
                "forecast_direction": final_side,
                "note": "Forecast the continuation entry zone from confirmed 1m swing structure; 1m counter-move does not vote on trade direction.",
            }
            forecast_price = safe_float(report.get("price"))
            forecast_atr = safe_float(report.get("atr14"))
            if forecast_price is not None and forecast_atr is not None and forecast_atr > 0:
                forecast_candidates = _pullback_entry_candidates(
                    report, is_long=(final_side == "LONG"), price=forecast_price, atr=forecast_atr
                )
                if forecast_candidates:
                    _, forecast_level, forecast_basis = forecast_candidates[0]
                    forecast_half_width = forecast_atr * ENTRY_ZONE_ATR_WIDTH / 2.0
                    report["pullback_entry_context"].update({
                        "forecast_target_price": forecast_level,
                        "forecast_entry_zone_low": max(0.0, forecast_level - forecast_half_width),
                        "forecast_entry_zone_high": forecast_level + forecast_half_width,
                        "forecast_entry_zone_basis": forecast_basis,
                        "forecast_state": "ZONE_READY_WAITING_FOR_PRICE_APPROACH",
                    })
            warnings.append("1m counter-move classified as a corrective pullback; forecast zone is structural and entry confirmation still requires a later 1m recovery candle.")
            forecast_source = report.get("one_minute_forecast_source")
            if isinstance(forecast_source, dict):
                try:
                    impulse_forecast = impulse_forecast_component.build_impulse_forecast(
                        forecast_source, final_side, early_event
                    )
                except Exception as forecast_exc:
                    impulse_forecast = None
                    warnings.append(
                        f"1m impulse forecast helper unavailable for this candidate: {type(forecast_exc).__name__}"
                    )
                if isinstance(impulse_forecast, dict):
                    report["impulse_forecast"] = impulse_forecast
                    report["pullback_entry_context"].update({
                        "forecast_target_price": impulse_forecast.get("entry_zone_mid"),
                        "forecast_entry_zone_low": impulse_forecast.get("entry_zone_low"),
                        "forecast_entry_zone_high": impulse_forecast.get("entry_zone_high"),
                        "forecast_invalidation_price": impulse_forecast.get("invalidation_price"),
                        "forecast_target_basis": impulse_forecast.get("target_basis"),
                        "forecast_state": impulse_forecast.get("status", "PREPARED"),
                        "fibonacci_confluence_used": impulse_forecast.get("fibonacci_confluence_used"),
                        "fibonacci_selected_ratio": impulse_forecast.get("fibonacci_selected_ratio"),
                        "fibonacci_selected_price": impulse_forecast.get("fibonacci_selected_price"),
                    })
        else:
            reasons.append(
                f"СИЛЬНОЕ ПРОТИВОПОЛОЖНОЕ ДВИЖЕНИЕ НА 1m ({early_event.get('direction')}, {early_event.get('stage')}); "
                "нет подтверждённой коррекционной классификации — сценарий блокируется. NO TRADE."
            )
    # Final safety gate checks the required primary frame data exist and are valid.
    # No duplicated per-frame Trend/Momentum/Participation checklist is imposed:
    # direction is established by 5m, confirmed by 15m and family consensus above.
    alignment = report.get("multi_timeframe_alignment")
    alignment_frames = alignment.get("timeframes") if isinstance(alignment, dict) else None
    unified_final_scope = report.get("analysis_role") == "MAIN_AGGREGATED"
    if final_side and unified_final_scope:
        if not isinstance(alignment_frames, dict):
            reasons.append("NO TRADE: unified primary 5m/15m diagnostics are missing.")
        else:
            missing_primary = [tf for tf in ("5m", "15m") if not isinstance(alignment_frames.get(tf), dict)]
            if missing_primary:
                reasons.append("NO TRADE: missing required MTF data: " + ", ".join(missing_primary) + ".")
            opposite_side = "SHORT" if final_side == "LONG" else "LONG"
            opposite_structure = []
            for tf in ("5m", "15m"):
                frame = alignment_frames.get(tf)
                family_map = frame.get("family_directions") if isinstance(frame, dict) else {}
                if isinstance(family_map, dict) and str(family_map.get("market_structure", "")).upper() == opposite_side:
                    opposite_structure.append(tf)
            if opposite_structure:
                reasons.append("NO TRADE: primary market structure opposes " + final_side + " on " + ", ".join(opposite_structure) + ".")
            opposite_impulse_frames = []
            for tf in ("5m", "15m"):
                frame = alignment_frames.get(tf)
                if not isinstance(frame, dict):
                    continue
                price_value, ema20_value = safe_float(frame.get("price")), safe_float(frame.get("ema20"))
                rsi_value, macd_value = safe_float(frame.get("rsi14")), safe_float(frame.get("macd_histogram"))
                ema50_value = safe_float(frame.get("ema50"))
                st_direction = str(frame.get("supertrend_direction") or "").upper()
                if final_side == "SHORT":
                    price_ema_opposes = price_value is not None and ema20_value is not None and price_value > ema20_value
                    macd_opposes = macd_value is not None and macd_value > 0
                    extra = ((ema20_value is not None and ema50_value is not None and ema20_value > ema50_value)
                             or (rsi_value is not None and rsi_value > 50) or st_direction == "LONG")
                else:
                    price_ema_opposes = price_value is not None and ema20_value is not None and price_value < ema20_value
                    macd_opposes = macd_value is not None and macd_value < 0
                    extra = ((ema20_value is not None and ema50_value is not None and ema20_value < ema50_value)
                             or (rsi_value is not None and rsi_value < 50) or st_direction == "SHORT")
                if price_ema_opposes and macd_opposes and extra:
                    opposite_impulse_frames.append(tf)
            if len(opposite_impulse_frames) == 2:
                reasons.append("NO TRADE: a synchronized strong opposite impulse exists on both primary frames.")
    opposing_choch = ("CHOCH_BEARISH" if final_side == "LONG" else "CHOCH_BULLISH") if final_side else None
    opposing_choch_count = sum(1 for event in structure_events if event == opposing_choch) if opposing_choch else 0
    mtf_indicator_context["opposite_choch_count"] = opposing_choch_count
    mtf_indicator_context["structure_conflict"] = opposing_choch_count >= 2
    if mtf_indicator_context.get("structure_conflict") is True:
        reasons.append("Market structure CHoCH opposes the final candidate direction on both primary frames")
    elif mtf_indicator_context.get("senior_opposite_choch_frames"):
        warnings.append("A single higher-timeframe CHoCH is contextual risk; the separate 1h/2h/4h majority-direction gate can still hard-block the scalp")
    alignment = report.get("multi_timeframe_alignment") if isinstance(report.get("multi_timeframe_alignment"), dict) else {}
    market_regime, regime_reason = _classify_primary_market_regime(alignment, final_side)
    if market_regime == "SIDEWAYS":
        reasons.append("SIDEWAYS / NO TRADE: " + regime_reason + ".")
    if report.get("analysis_role") == "MAIN_AGGREGATED" and isinstance(report.get("symbol"), str):
        try:
            _update_sideways_watch_state(report["symbol"], market_regime == "SIDEWAYS")
        except Exception as state_exc:
            warnings.append(f"Sideways watchlist persistence unavailable: {type(state_exc).__name__}")
    scenario = calculate_profitability_scenario(report)
    reasons.extend(scenario.get("reasons", []) if isinstance(scenario.get("reasons"), list) else [])
    warnings.extend(scenario.get("warnings", []) if isinstance(scenario.get("warnings"), list) else [])
    reasons, warnings = unique_messages(reasons), unique_messages(warnings)
    approved = not reasons
    # One authoritative decision: a rejected quality gate must never leave a
    # downstream scenario independently marked APPROVED.
    if not approved and isinstance(scenario, dict):
        scenario["approved"] = False
        scenario["signal_approved"] = False
        scenario["scenario_status"] = "REJECTED"
        scenario["reasons"] = unique_messages(
            (scenario.get("reasons") if isinstance(scenario.get("reasons"), list) else []) + reasons
        )
    return {"signal_status": "CANDIDATE" if approved else "REJECTED", "signal_approved": approved,
            "market_regime": market_regime, "market_regime_reason": regime_reason,
            "signal_message": "Кандидат прошёл основные проверки; это не разрешение на торговлю." if approved else "Кандидат не прошёл основные проверки.",
            "signal_reasons": reasons, "signal_warnings": warnings, "profitability_scenario": scenario}

# ------------------------------ NEWS ------------------------------
def _collect_news_for_market() -> dict:
    result = {"status": "UNAVAILABLE", "articles_count": 0, "sentiment": "UNKNOWN", "mentioned_assets": [],
              "articles": [], "summary": "Новостной анализ недоступен.", "warnings": []}
    try:
        records = run_news_intelligence(active_symbols=SYMBOLS)
        if not isinstance(records, list):
            result["warnings"].append("Новостной модуль вернул неизвестный формат"); return result
        articles, assets = [], set()
        counts = {"positive": 0, "negative": 0, "mixed_or_neutral": 0, "unknown": 0}
        bad_status = {"error", "failed", "unavailable", "rejected", "processing_failed", "no_usable_article_text"}
        for record in records:
            if not isinstance(record, dict) or not isinstance(record.get("analysis"), dict): continue
            analysis = record["analysis"]
            status = str(analysis.get("status", "unknown")).strip().lower()
            summary = str(analysis.get("summary", "")).strip()
            if status in bad_status or not summary: continue
            sentiment = str(analysis.get("sentiment", "unknown")).strip().lower()
            if sentiment not in counts: sentiment = "unknown"
            counts[sentiment] += 1
            raw_assets = analysis.get("mentioned_assets", [])
            if not isinstance(raw_assets, list): raw_assets = []
            valid_assets = [x.strip().upper() for x in raw_assets if isinstance(x, str) and x.strip()]
            assets.update(valid_assets)
            articles.append({"title": str(record.get("title", ""))[:300], "source": str(record.get("source", "UNKNOWN"))[:150],
                             "url": str(record.get("url", ""))[:1000], "published_at": str(record.get("published_at", ""))[:100],
                             "summary": summary[:1500], "sentiment": sentiment.upper(), "mentioned_assets": valid_assets,
                             # NEWS explicitly labels lexical sentiment as non-directional.
                             # MAIN preserves that provenance and never turns it into a LONG/SHORT vote.
                             "sentiment_is_market_signal": analysis.get("sentiment_is_market_signal") is True,
                             "potential_market_impact": str(analysis.get("potential_market_impact", "unknown"))[:100],
                             "detected_impact_events": list(analysis.get("detected_impact_events", []))[:30] if isinstance(analysis.get("detected_impact_events", []), list) else [],
                             "event_verification_status": str(analysis.get("event_verification_status", "not_independently_verified"))[:100],
                             "analysis_status": status, "analysis_method": str(analysis.get("analysis_method", "unknown"))[:100],
                             "text_quality": str(analysis.get("text_quality", "unknown"))[:100]})
        if not articles:
            result.update({"status": "INSUFFICIENT_DATA", "summary": "Нет пригодных новостных материалов."}); return result
        pos, neg, mixed = counts["positive"], counts["negative"], counts["mixed_or_neutral"]
        classified = pos + neg + mixed
        sentiment = "UNKNOWN" if classified == 0 else "POSITIVE" if pos > neg and pos > mixed else "NEGATIVE" if neg > pos and neg > mixed else "MIXED_OR_NEUTRAL"
        result.update({"status": "AVAILABLE", "articles_count": len(articles), "sentiment": sentiment, "sentiment_counts": counts,
                       "mentioned_assets": sorted(assets), "articles": articles,
                       "summary": f"Содержательных новостных материалов: {len(articles)}. Тональность: {sentiment}. Новости вспомогательны и не формируют направление самостоятельно."})
        return result
    except Exception as exc:
        result["warnings"].append(f"{type(exc).__name__}: {exc}"); result["summary"] = "Новостной модуль временно недоступен."; return result


def _news_refresh_worker() -> None:
    """Refresh NEWS off the market-scan thread; market analysis never waits on publishers."""
    global _NEWS_LAST_REPORT, _NEWS_LAST_RUN_MONO, _NEWS_REFRESH_IN_PROGRESS
    try:
        result = _collect_news_for_market()
        result["cache_status"] = "FRESH"
        result["cache_age_seconds"] = 0.0
        result["collected_at"] = utc_now()
        try:
            full_report = get_last_run_report()
            if isinstance(full_report, dict):
                result["collection_quality"] = full_report.get("quality", {})
                result["collection_counts"] = full_report.get("counts", {})
                result["source_status"] = full_report.get("source_status", {})
                result["memory_status"] = full_report.get("memory", {})
        except Exception as exc:
            result.setdefault("warnings", []).append(
                f"NEWS diagnostics unavailable: {type(exc).__name__}: {exc}"
            )
    except Exception as exc:
        result = {
            "status": "UNAVAILABLE", "articles_count": 0, "sentiment": "UNKNOWN",
            "mentioned_assets": [], "articles": [],
            "summary": "Новостной анализ временно недоступен.",
            "warnings": [f"{type(exc).__name__}: {exc}"],
            "cache_status": "FAILED", "collected_at": utc_now(),
        }
    finally:
        with _NEWS_LOCK:
            if 'result' in locals():
                _NEWS_LAST_REPORT = copy.deepcopy(result)
                _NEWS_LAST_RUN_MONO = time.monotonic()
            _NEWS_REFRESH_IN_PROGRESS = False


def analyze_news_for_market(force: bool = False) -> dict:
    """Return immediately with cached NEWS; start at most one background refresh."""
    global _NEWS_REFRESH_IN_PROGRESS
    launch_worker = False
    with _NEWS_LOCK:
        now = time.monotonic()
        cached = copy.deepcopy(_NEWS_LAST_REPORT) if _NEWS_LAST_REPORT is not None else None
        if cached is not None and not force:
            age = max(0.0, now - _NEWS_LAST_RUN_MONO)
            retry_after = NEWS_RETRY_SECONDS if cached.get("status") == "UNAVAILABLE" else NEWS_REFRESH_SECONDS
            if age < retry_after:
                cached["cache_status"] = "CACHED"
                cached["cache_age_seconds"] = round(age, 1)
                cached["refresh_in_progress"] = _NEWS_REFRESH_IN_PROGRESS
                return cached
        if not _NEWS_REFRESH_IN_PROGRESS:
            _NEWS_REFRESH_IN_PROGRESS = True
            launch_worker = True
        if cached is None:
            cached = {
                "status": "PENDING", "articles_count": 0, "sentiment": "UNKNOWN",
                "mentioned_assets": [], "articles": [],
                "summary": "Новостной сбор выполняется в фоновом режиме; сканирование рынка не ожидает его.",
                "warnings": [], "cache_status": "PENDING",
                "cache_age_seconds": None, "refresh_in_progress": True,
            }
        else:
            cached["cache_status"] = "STALE_REFRESHING"
            cached["cache_age_seconds"] = round(max(0.0, now - _NEWS_LAST_RUN_MONO), 1)
            cached["refresh_in_progress"] = True
    if launch_worker:
        try:
            worker = threading.Thread(
                target=_news_refresh_worker, name=NEWS_BACKGROUND_THREAD_NAME, daemon=True
            )
            worker.start()
        except Exception as exc:
            with _NEWS_LOCK:
                _NEWS_REFRESH_IN_PROGRESS = False
            cached.setdefault("warnings", []).append(
                f"NEWS background worker could not start: {type(exc).__name__}: {exc}"
            )
            cached["cache_status"] = "WORKER_START_FAILED"
            cached["refresh_in_progress"] = False
    return cached



def build_symbol_news_report(news_report: dict, symbol: str) -> dict:
    if not isinstance(news_report, dict): return {"status": "UNAVAILABLE", "articles": [], "summary": "Нет новостных данных"}
    base = symbol[:-4].upper() if symbol.endswith("USDT") else symbol.upper()
    aliases = {"BTC": ("BTC", "BITCOIN", "XBT"), "ETH": ("ETH", "ETHEREUM", "ETHER"), "SOL": ("SOL", "SOLANA"),
               "XRP": ("XRP", "RIPPLE"), "DOGE": ("DOGE", "DOGECOIN")}
    target = aliases.get(base, (base,))
    global_terms = ("FEDERAL RESERVE", "INTEREST RATES", "INFLATION", "MONETARY POLICY", "CRYPTO MARKET", "CRYPTOCURRENCY MARKET", "GLOBAL MARKETS", "GEOPOLITICAL", "FOMC", "CPI")
    selected = []
    for article in news_report.get("articles", []):
        if not isinstance(article, dict): continue
        assets = article.get("mentioned_assets", [])
        normalized = {str(x).strip().upper() for x in assets} if isinstance(assets, list) else set()
        text = f" {article.get('title', '')} {article.get('summary', '')} ".upper()
        # Token boundaries tolerate punctuation, ticker prefixes and common separators.
        token_match = any(re.search(rf"(?<![A-Z0-9]){re.escape(alias)}(?![A-Z0-9])", text) for alias in target)
        if normalized.intersection(target) or token_match:
            copy = dict(article); copy["news_relevance"] = "SYMBOL_SPECIFIC"; selected.append(copy)
        elif any(term in text for term in global_terms):
            copy = dict(article); copy["news_relevance"] = "GLOBAL_MARKET"; selected.append(copy)
    return {"status": "AVAILABLE" if selected else "INSUFFICIENT_DATA", "symbol": symbol, "articles_count": len(selected),
            "articles": selected, "summary": f"Новостной контекст {symbol}: {len(selected)} подходящих материалов. Тональность не является самостоятельным сигналом."}

def build_component_consensus(report: dict, symbol_news: dict) -> dict:
    """Aggregate independent evidence without naive voting.

    The DECISIONS scores are the technical baseline. Order Book is recorded
    only as bounded RISK context and never changes directional scores.
    Derivatives crowding is a counter-risk, not proof of reversal. NEWS event labels are used only when
    independently corroborated and are classified conservatively. Raw whale
    transfers and native-chain transfers are context only unless a verified
    exchange-flow report provides interpretable provenance.

    Critical, corroborated adverse events can veto the affected direction;
    ordinary disagreements reduce its margin rather than suppressing all
    signals. The output score is a comparative evidence score, not a win
    probability.
    """
    decisions = report.get("decisions_report") if isinstance(report.get("decisions_report"), dict) else {}
    report_direction = str(report.get("direction") or "").upper()
    decision_direction = str(decisions.get("direction") or "").upper()
    technical_approved = (decisions.get("approved") is True
                          and report_direction in ("LONG BIAS", "SHORT BIAS")
                          and decision_direction == report_direction.replace(" BIAS", "")
                          and isinstance(decisions.get("directional_votes"), int)
                          and not isinstance(decisions.get("directional_votes"), bool)
                          and decisions.get("directional_votes", 0) >= DECISION_REQUIRED_VOTES)
    technical_long = (safe_float(decisions.get("score_long"), 0.0) or 0.0) if technical_approved else 0.0
    technical_short = (safe_float(decisions.get("score_short"), 0.0) or 0.0) if technical_approved else 0.0
    if not technical_approved:
        warnings = ["MAIN did not retain an approved unified technical direction after MTF/temporal gates; secondary sources cannot create or restore a trade direction."]
    else:
        warnings = []
    long_score, short_score = technical_long, technical_short
    confirmations: list[str] = []
    conflicts: list[str] = []
    context: dict[str, Any] = {}
    critical_blocks: list[str] = []
    event_evidence: list[dict[str, Any]] = []

    if technical_long > technical_short:
        confirmations.append("DECISIONS_TECHNICAL_LONG")
    elif technical_short > technical_long:
        confirmations.append("DECISIONS_TECHNICAL_SHORT")
    technical_direction = "LONG" if technical_long > technical_short else "SHORT" if technical_short > technical_long else None

    # Full-depth order book: strong evidence only when the feed and liquidity
    # validity flags are explicitly true and the imbalance is finite.
    ob = report.get("orderbook_report") if isinstance(report.get("orderbook_report"), dict) else {}
    signals = ob.get("signals") if isinstance(ob.get("signals"), dict) else {}
    liquidity = signals.get("liquidity") if isinstance(signals.get("liquidity"), dict) else {}
    metrics = ob.get("metrics") if isinstance(ob.get("metrics"), dict) else {}
    imbalance = safe_float(liquidity.get("imbalance"))
    if imbalance is None:
        imbalance = safe_float(metrics.get("depth_within_pct_imbalance"))
    validity = ob.get("signal_validity") if isinstance(ob.get("signal_validity"), dict) else {}
    expected_symbol = str(report.get("symbol") or "").upper()
    observed_symbol = str(ob.get("symbol") or "").upper()
    ob_ready = (bool(expected_symbol) and observed_symbol == expected_symbol
                and ob.get("book_valid") is True and ob.get("analysis_ready") is True
                and validity.get("liquidity") is True
                and liquidity.get("depth_data_complete") is True
                and imbalance is not None and -1.0 <= imbalance <= 1.0)
    ob_direction = None
    ob_risk_signal = "UNAVAILABLE"
    if ob_ready:
        if abs(imbalance) >= 0.15:
            ob_direction = "LONG" if imbalance > 0 else "SHORT"
            if technical_direction is None:
                ob_risk_signal = "UNCLASSIFIED"
            elif ob_direction == technical_direction:
                ob_risk_signal = "SUPPORTIVE"
            else:
                ob_risk_signal = "CONFLICTING"
                conflicts.append("ORDERBOOK_TECHNICAL_DISAGREEMENT")
                warnings.append("Order Book conflicts with the technical baseline; recorded as RISK context only and does not alter direction or technical scores.")
        else:
            ob_risk_signal = "BALANCED"
    context["orderbook"] = {
        "status": "READY" if ob_ready else "NOT_READY",
        "imbalance": imbalance, "direction": ob_direction,
        "risk_context_signal": ob_risk_signal,
        "role": "RISK_CONTEXT_ONLY",
        "directional_vote": False,
        "score_applied_to_trade_direction": False,
        "legacy_scoring_integration": "PENDING_USER_REFERENCE",
    }

    # Derivatives: positioning extremes increase reversal/crowding risk but are
    # not treated as a standalone direction prediction.
    derivatives = report.get("derivatives_report") if isinstance(report.get("derivatives_report"), dict) else {}
    funding = safe_float(derivatives.get("funding_rate"))
    ratio = safe_float(derivatives.get("long_short_ratio"))
    derivative_context = {"status": "READY" if derivatives.get("ready_for_analysis") is True else "PARTIAL_OR_STALE",
                          "funding_rate": funding, "long_short_ratio": ratio}
    if derivatives.get("ready_for_analysis") is True:
        if ratio is not None and technical_direction == "LONG" and ratio >= 2.0:
            short_score += 0.25
            conflicts.append("EXTREME_LONG_CROWDING")
            warnings.append("Extreme long crowding increases LONG reversal risk")
        elif ratio is not None and technical_direction == "SHORT" and ratio <= 0.5:
            long_score += 0.25
            conflicts.append("EXTREME_SHORT_CROWDING")
            warnings.append("Extreme short crowding increases SHORT squeeze/reversal risk")
        if funding is not None and abs(funding) >= 0.001:
            if funding > 0 and technical_direction == "LONG":
                short_score += 0.15
                conflicts.append("POSITIVE_FUNDING_LONG_COST_CROWDING")
            elif funding < 0 and technical_direction == "SHORT":
                long_score += 0.15
                conflicts.append("NEGATIVE_FUNDING_SHORT_COST_CROWDING")
    else:
        warnings.append("Derivatives data is incomplete or freshness is not verified; no directional vote assigned")
    context["derivatives"] = derivative_context

    # NEWS event labels: only corroborated events are considered. Sentiment
    # polarity is deliberately not converted into a trade vote. Event types
    # below are conservative risk classifications, not automatic market
    # predictions.
    articles = symbol_news.get("articles", []) if isinstance(symbol_news, dict) else []
    articles = [a for a in articles if isinstance(a, dict)]
    bearish_critical = {"exchange_disruption", "major_security_incident", "solvency_event",
                        "stablecoin_depeg", "protocol_disruption"}
    bearish_material = {"token_unlock_or_supply_event"}
    bullish_material = {"etf_decision", "token_listing_or_delisting", "institutional_or_fund_flow"}
    ambiguous = {"liquidation_event", "regulatory_decision", "monetary_policy", "macro_economic_data",
                 "on_chain_or_whale_flow", "derivatives_market_structure", "stablecoin_supply_or_flow",
                 "protocol_governance_or_upgrade", "token_launch_or_airdrop"}
    symbol_base = str(report.get("symbol", "")).upper().removesuffix("USDT")
    news_bearish_weight = 0.0
    for article in articles:
        assets = article.get("mentioned_assets", [])
        title_summary = f"{article.get('title', '')} {article.get('summary', '')}".upper()
        symbol_specific = (symbol_base in {str(x).upper() for x in assets if isinstance(x, str)}
                           or bool(re.search(rf"(?<![A-Z0-9]){re.escape(symbol_base)}(?![A-Z0-9])", title_summary)))
        global_relevant = article.get("news_relevance") == "GLOBAL_MARKET"
        if not (symbol_specific or global_relevant):
            continue
        if article.get("event_verification_status") != "corroborated_by_independent_sources":
            continue
        events = article.get("detected_impact_events", [])
        if not isinstance(events, list):
            continue
        for event in events:
            if not isinstance(event, str):
                continue
            event = event.strip().lower()
            item = {"event": event, "symbol_specific": symbol_specific,
                    "verification": "CORROBORATED", "article": str(article.get("title", ""))[:180]}
            event_evidence.append(item)
            if event in bearish_critical and symbol_specific:
                critical_blocks.append(f"CORROBORATED_{event.upper()}")
            elif event in bearish_material and symbol_specific:
                increment = min(0.35, max(0.0, 0.50 - news_bearish_weight))
                short_score += increment
                news_bearish_weight += increment
                conflicts.append(f"NEWS_{event.upper()}_BEARISH_RISK")
            elif event in bullish_material and symbol_specific:
                # Listing/ETF/fund-flow labels do not encode approval vs
                # rejection/inflow vs outflow, so retain them as context only.
                warnings.append(f"NEWS event {event} is corroborated but its directional polarity is ambiguous")
            elif event in ambiguous:
                warnings.append(f"NEWS event {event} is corroborated but not directionally classified")
    context["news"] = {"status": symbol_news.get("status", "UNAVAILABLE") if isinstance(symbol_news, dict) else "UNAVAILABLE",
                       "relevant_articles": len(articles), "corroborated_events": event_evidence,
                       "sentiment_used_as_vote": False}

    # Whale/on-chain transfers are never guessed to be buys or sells.
    whale_report = get_whale_component_report()
    base = str(report.get("symbol", "")).upper().removesuffix("USDT")
    whale_alerts = [x for x in whale_report.get("alerts", []) if isinstance(x, dict)
                    and str(x.get("status", "ACTIVE")).upper() == "ACTIVE"
                    and str(x.get("asset", "")).upper() in {base, str(report.get("symbol", "")).upper()}]
    context["whales"] = {"status": whale_report.get("status", "UNAVAILABLE"),
                         "active_relevant_alerts": len(whale_alerts),
                         "interpretation": "TRANSFER_DIRECTION_IS_NOT_BUY_SELL_DIRECTION"}
    blockchain = report.get("blockchain_report") if isinstance(report.get("blockchain_report"), dict) else {}
    context["blockchain"] = {"status": blockchain.get("status", "UNAVAILABLE"),
                             "interpretation": "RAW_NATIVE_TRANSFERS_ARE_NOT_MARKET_FLOWS"}

    # This secondary/context score treats disagreement as a penalty only;
    # the shared technical MTF evaluator separately enforces structural and
    # senior-majority hard vetoes before any final direction can be approved.
    mtf = report.get("multi_timeframe_alignment") if isinstance(report.get("multi_timeframe_alignment"), dict) else {}
    mtf_status = mtf.get("status")
    if mtf_status == "CONFLICT":
        if technical_direction == "LONG":
            short_score += 0.75
        elif technical_direction == "SHORT":
            long_score += 0.75
        conflicts.append("HIGHER_TIMEFRAME_CONFLICT")
    elif mtf_status == "PARTIAL":
        warnings.append("Partial higher-timeframe alignment")
    context["multi_timeframe"] = {"status": mtf_status or "UNAVAILABLE"}

    # Secondary/context feeds may confirm, reduce confidence or veto; they
    # never reverse the direction established by the unified technical engine.
    minimum_margin = MIN_DIRECTIONAL_SCORE_MARGIN
    if not technical_approved or technical_direction is None:
        winner = "NEUTRAL"
        margin = 0.0
    elif technical_direction == "LONG":
        margin = long_score - short_score
        winner = "LONG" if margin >= minimum_margin else "NEUTRAL"
    else:
        margin = short_score - long_score
        winner = "SHORT" if margin >= minimum_margin else "NEUTRAL"
    if critical_blocks:
        # A critical corroborated event blocks the technical LONG scenario;
        # it cannot manufacture a SHORT signal.
        if technical_direction == "LONG":
            winner = "NEUTRAL"
        warnings.append("Critical corroborated adverse event: LONG scenario blocked; no automatic reverse signal")
    result = {
        "status": "CRITICAL_CONFLICT" if critical_blocks else "DIRECTIONAL_EDGE" if winner != "NEUTRAL" else "BALANCED_OR_INSUFFICIENT",
        "direction": winner, "technical_direction": technical_direction,
        "score_long": round(max(0.0, long_score), 4), "score_short": round(max(0.0, short_score), 4),
        "score_difference": round(long_score - short_score, 4), "margin": round(margin, 4),
        "minimum_margin": minimum_margin, "directional_confirmations": confirmations,
        "directional_conflicts": conflicts, "critical_blocks": sorted(set(critical_blocks)),
        "event_evidence": event_evidence, "context_only_sources": context,
        "warnings": unique_messages(warnings),
        "score_interpretation": "COMPARATIVE_EVIDENCE_SCORE_NOT_PROBABILITY",
    }
    return result


def apply_component_consensus_gate(report: dict) -> None:
    """Apply weighted evidence result; preserve explanations and rebuild quality."""
    consensus = report.get("component_consensus")
    if not isinstance(consensus, dict):
        _reject_signal(report, "MAIN component consensus report is missing")
        return
    direction = consensus.get("direction")
    report["long_score"] = safe_float(consensus.get("score_long"), 0.0) or 0.0
    report["short_score"] = safe_float(consensus.get("score_short"), 0.0) or 0.0
    report["score_difference"] = report["long_score"] - report["short_score"]
    if direction == "LONG":
        report["direction"] = "LONG BIAS"
    elif direction == "SHORT":
        report["direction"] = "SHORT BIAS"
    else:
        report["direction"] = "NEUTRAL"
        _reject_signal(report, "Weighted component evidence does not establish a sufficient directional edge")
    if consensus.get("critical_blocks") and direction == "LONG":
        _reject_signal(report, "Critical corroborated adverse event blocks LONG despite positive technical evidence")
    report["warnings"] = unique_messages(list(report.get("warnings", [])) + list(consensus.get("warnings", [])))


# ------------------------------ MULTI-TIMEFRAME ------------------------------
def apply_multi_timeframe_alignment(reports: list[dict]) -> None:
    grouped: dict[str, dict[int, dict]] = {}
    for report in reports:
        if (isinstance(report, dict) and isinstance(report.get("symbol"), str)
                and isinstance(report.get("timeframe_minutes"), int)
                and not isinstance(report.get("timeframe_minutes"), bool)):
            grouped.setdefault(report["symbol"], {})[report["timeframe_minutes"]] = report
    for frames in grouped.values():
        for minutes, report in frames.items():
            current = report.get("direction", "NEUTRAL")
            higher = {tf: item.get("direction", "NEUTRAL") for tf, item in frames.items() if tf > minutes}
            directional = [d for d in higher.values() if d in ("LONG BIAS", "SHORT BIAS")]
            if not higher or not directional:
                status, aligned = "INSUFFICIENT", None
            elif current not in ("LONG BIAS", "SHORT BIAS"):
                status, aligned = "NO_CANDIDATE", False
            elif any(d != current for d in directional):
                status, aligned = "CONFLICT", False
            elif (len(higher) == sum(1 for tf in _MTF_WEIGHTS if tf > minutes)
                  and len(directional) == len(higher)):
                status, aligned = "ALIGNED", True
            else:
                # Agreement among only the available higher frames is partial,
                # never a claim that the configured timeframe set is aligned.
                status, aligned = "PARTIAL", None
            report["analysis_role"] = "MAIN_AGGREGATED"
            report["independent_eligible"] = False
            report["multi_timeframe_alignment"] = {
                "status": status, "aligned": aligned,
                "current_timeframe": minutes, "current_direction": current,
                "higher_timeframes": {timeframe_label_from_minutes(tf): d for tf, d in higher.items()},
                "reason": "Сопоставлены направления текущего и всех доступных старших таймфреймов; конфликт большинства 1h/2h/4h блокирует сценарий без подтверждённого структурного разворота на 30m и старшем кадре."
            }
            if status == "CONFLICT":
                report.setdefault("warnings", []).append("Направление конфликтует с одним или несколькими старшими таймфреймами.")


def _candle_timestamp_seconds(value: Any) -> Optional[float]:
    """Normalize Bybit millisecond/second or ISO candle timestamps to epoch seconds."""
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)):
        number = float(value)
        if not math.isfinite(number) or number <= 0:
            return None
        return number / 1000.0 if number > 100_000_000_000 else number
    if isinstance(value, str):
        raw = value.strip()
        if not raw:
            return None
        try:
            number = float(raw)
            if math.isfinite(number) and number > 0:
                return number / 1000.0 if number > 100_000_000_000 else number
        except (TypeError, ValueError, OverflowError):
            pass
        try:
            parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
            if parsed.tzinfo is None:
                parsed = parsed.replace(tzinfo=timezone.utc)
            return parsed.astimezone(timezone.utc).timestamp()
        except (TypeError, ValueError, OverflowError):
            return None
    return None


def _build_early_market_warning(report: dict) -> Optional[dict]:
    """Detect 1m timing events and anticipatory counter-impulse pullback forecasts.

    Events from this function are entry-timing context only. They never set or
    change global LONG/SHORT direction; MAIN still validates the 5m/15m side and
    all senior structural, financial, risk and final Telegram gates.
    """
    if not isinstance(report, dict) or report.get("timeframe_minutes") != 1:
        return None
    decision = report.get("decisions_report") if isinstance(report.get("decisions_report"), dict) else {}
    family_map = decision.get("family_directions") if isinstance(decision.get("family_directions"), dict) else {}
    long_families = sorted(name for name, value in family_map.items() if str(value).upper() == "LONG")
    short_families = sorted(name for name, value in family_map.items() if str(value).upper() == "SHORT")
    long_score = safe_float(decision.get("score_long")) or 0.0
    short_score = safe_float(decision.get("score_short")) or 0.0

    structure = report.get("market_structure") if isinstance(report.get("market_structure"), dict) else {}
    structure_trend = str(structure.get("trend") or "").upper()
    structure_trend_side = (
        "LONG" if structure_trend == "BULLISH"
        else "SHORT" if structure_trend == "BEARISH"
        else "NEUTRAL"
    )
    structure_event = str(structure.get("event") or "NONE").upper()
    structure_side = (
        "LONG" if structure_event.endswith("BULLISH")
        else "SHORT" if structure_event.endswith("BEARISH")
        else "NEUTRAL"
    )
    price = safe_float(report.get("price"))
    ema20 = safe_float(report.get("ema20"))
    macd_hist = safe_float(report.get("macd_histogram"))
    atr = safe_float(report.get("atr14"))
    rsi = safe_float(report.get("rsi14"))
    stochastic = safe_float(report.get("stochastic"))
    micro = report.get("microstructure") if isinstance(report.get("microstructure"), dict) else {}
    keltner = micro.get("keltner") if isinstance(micro.get("keltner"), dict) else {}
    keltner_upper = safe_float(keltner.get("upper"))
    keltner_lower = safe_float(keltner.get("lower"))

    family_side = None
    if len(long_families) >= 2 and len(long_families) > len(short_families):
        family_side = "LONG"
    elif len(short_families) >= 2 and len(short_families) > len(long_families):
        family_side = "SHORT"

    # Recognize an observed counter-impulse only when it is opposite to the
    # prevailing 1m family direction. A same-side trend/EMA/MACD alignment is
    # continuation context and must not mask the proactive pullback forecast.
    counter_side = None
    if (family_side == "LONG" and structure_trend_side == "SHORT"
            and structure_side in ("SHORT", "NEUTRAL")
            and price is not None and ema20 is not None and macd_hist is not None
            and price < ema20 and macd_hist < 0):
        counter_side = "SHORT"
    elif (family_side == "SHORT" and structure_trend_side == "LONG"
            and structure_side in ("LONG", "NEUTRAL")
            and price is not None and ema20 is not None and macd_hist is not None
            and price > ema20 and macd_hist > 0):
        counter_side = "LONG"

    # Anticipate a corrective impulse before a counter-direction candle sequence
    # is fully established. Require at least 3 of 4 independent extension facts
    # and no confirmed local structure break against the prevailing 1m side.
    # This forecast only prepares a structural pullback zone; it cannot authorize
    # an entry. Outcome statistics remain available for later false-forecast review.
    base_side = family_side or structure_side
    proactive_counter_side = None
    extension_atr = None
    extension_flags = []
    if (base_side in ("LONG", "SHORT") and price is not None and ema20 is not None
            and atr is not None and atr > 0 and structure_side in (base_side, "NEUTRAL")
            and structure_trend_side in (base_side, "NEUTRAL")
            and structure_trend in ("BULLISH", "BEARISH", "RANGE_OR_MIXED", "NEUTRAL", "")):
        extension_atr = ((price - ema20) / atr if base_side == "LONG" else (ema20 - price) / atr)
        if base_side == "LONG":
            extension_flags = [
                extension_atr >= 1.0,
                rsi is not None and rsi >= 65.0,
                stochastic is not None and stochastic >= 85.0,
                keltner_upper is not None and price >= keltner_upper - (0.25 * atr),
            ]
        else:
            extension_flags = [
                extension_atr >= 1.0,
                rsi is not None and rsi <= 35.0,
                stochastic is not None and stochastic <= 15.0,
                keltner_lower is not None and price <= keltner_lower + (0.25 * atr),
            ]
        if sum(bool(flag) for flag in extension_flags) >= 3:
            proactive_counter_side = "SHORT" if base_side == "LONG" else "LONG"

    if counter_side:
        side = counter_side
        aligned_families = short_families if side == "SHORT" else long_families
        evidence = ["COUNTER_IMPULSE_STRUCTURE_EMA20_MACD_ALIGNMENT"]
        event_families = {"market_structure", "trend", "momentum"}
        classification = "COUNTER_IMPULSE_TIMING_ONLY"
    elif proactive_counter_side:
        side = proactive_counter_side
        aligned_families = short_families if side == "SHORT" else long_families
        evidence = ["PROACTIVE_COUNTER_IMPULSE_OVEREXTENSION_3_OF_4"]
        event_families = {"trend", "momentum", "volatility_location"}
        classification = "PROACTIVE_COUNTER_IMPULSE_FORECAST"
    elif family_side == "LONG":
        side, aligned_families = "LONG", long_families
        if abs(long_score - short_score) < 0.5:
            return None
        evidence = []
        event_families = set()
        classification = "EARLY_MARKET_CONTEXT"
    elif family_side == "SHORT":
        side, aligned_families = "SHORT", short_families
        if abs(long_score - short_score) < 0.5:
            return None
        evidence = []
        event_families = set()
        classification = "EARLY_MARKET_CONTEXT"
    else:
        return None

    liquidity = micro.get("liquidity") if isinstance(micro.get("liquidity"), dict) else {}
    if structure_side == side and structure_event in {"BOS_BULLISH", "BOS_BEARISH", "CHOCH_BULLISH", "CHOCH_BEARISH"}:
        evidence.append(structure_event)
        event_families.add("market_structure")
    if liquidity.get("status") == "READY" and liquidity.get("direction") == side and liquidity.get("event") not in (None, "NONE"):
        evidence.append(str(liquidity.get("event")))
        event_families.add("market_structure")
    if keltner.get("status") == "READY" and keltner.get("direction") == side and keltner.get("expanding") is True:
        evidence.append("KELTNER_EXPANSION_BREAKOUT")
        event_families.add("volatility_location")

    volume_ratio = safe_float(report.get("volume_ratio"))
    candle = report.get("last_closed_candle") if isinstance(report.get("last_closed_candle"), dict) else {}
    candle_open, candle_close = safe_float(candle.get("open")), safe_float(candle.get("close"))
    candle_side = (
        "LONG" if candle_close is not None and candle_open is not None and candle_close > candle_open
        else "SHORT" if candle_close is not None and candle_open is not None and candle_close < candle_open
        else "NEUTRAL"
    )
    if volume_ratio is not None and volume_ratio >= 1.5 and candle_side == side:
        evidence.append(f"DIRECTIONAL_VOLUME_SPIKE_{volume_ratio:.2f}X")
        event_families.add("participation")

    momentum_agrees = (
        rsi is not None and macd_hist is not None
        and ((side == "LONG" and rsi >= 55.0 and macd_hist > 0)
             or (side == "SHORT" and rsi <= 45.0 and macd_hist < 0))
    )
    strong_family_confluence = (
        len(aligned_families) >= 3
        and abs(long_score - short_score) >= 1.0
        and candle_side == side
        and momentum_agrees
    )
    if strong_family_confluence and not evidence:
        evidence.append("THREE_FAMILY_MOMENTUM_CANDLE_CONFLUENCE")
        event_families.add("momentum")
    if not evidence:
        return None

    stage = "DEVELOPING REVERSAL" if len(aligned_families) >= 3 and len(event_families) >= 2 else "EARLY WARNING"
    signature = "|".join((side, *sorted(set(evidence))))
    event = {
        "symbol": str(report.get("symbol") or "").upper(),
        "direction": side,
        "stage": stage,
        "signature": signature,
        "families": aligned_families,
        "evidence": sorted(set(evidence)),
        "classification": classification,
        "current_price": price,
        "candle_timestamp": report.get("last_closed_candle_timestamp"),
    }
    if classification == "PROACTIVE_COUNTER_IMPULSE_FORECAST":
        event["prevailing_1m_direction"] = base_side
        event["extension_atr"] = extension_atr
        event["extension_flags_passed"] = sum(bool(flag) for flag in extension_flags)
    return event

def _advance_early_market_warning_state(previous: dict, event: Optional[dict], candle_timestamp: Any) -> tuple[dict, Optional[dict]]:
    """Emit once per 1m event episode/stage; re-arm only after two clear candles."""
    state = dict(previous) if isinstance(previous, dict) else {}
    current = _candle_timestamp_seconds(candle_timestamp)
    prior_ts = _candle_timestamp_seconds(state.get("last_candle_timestamp"))
    if current is None or (prior_ts is not None and current <= prior_ts):
        return state, None
    state["last_candle_timestamp"] = str(candle_timestamp)
    if not isinstance(event, dict):
        state["clear_count"] = int(state.get("clear_count", 0) or 0) + 1
        if state["clear_count"] >= 2:
            state.update({"stage": "IDLE", "direction": None, "signature": None,
                          "clear_count": 0, "last_event": None})
        return state, None
    state["clear_count"] = 0
    direction, signature, requested_stage = event.get("direction"), event.get("signature"), event.get("stage")
    previous_stage = state.get("stage", "IDLE")
    changed_episode = direction != state.get("direction") or signature != state.get("signature") or previous_stage in ("IDLE", "CANCELLED", None)
    stage_upgrade = requested_stage == "DEVELOPING REVERSAL" and previous_stage != "DEVELOPING REVERSAL"
    notification = dict(event) if changed_episode or stage_upgrade else None
    state.update({"stage": requested_stage, "direction": direction, "signature": signature,
                  "last_event_timestamp": str(candle_timestamp), "last_event": copy.deepcopy(event)})
    return state, notification


# Bounded local diagnostics. Runtime logs are intentionally git-ignored.
_MARKET_AUDIT_LOCK = threading.Lock()
_MARKET_AUDIT_PATH = Path(__file__).resolve().parent / "logs" / "market_scan_audit.jsonl"
_MARKET_AUDIT_MAX_AGE_SECONDS = 48 * 60 * 60
_MARKET_AUDIT_MAX_BYTES = 50 * 1024 * 1024
_MARKET_AUDIT_PRUNE_INTERVAL_SECONDS = 300
_MARKET_AUDIT_LAST_PRUNE_MONO = 0.0


def _prune_market_audit_file(force: bool = False) -> dict:
    """Retain at most 48 hours and 50 MiB, removing oldest records first."""
    global _MARKET_AUDIT_LAST_PRUNE_MONO
    now_mono = time.monotonic()
    try:
        if not _MARKET_AUDIT_PATH.exists():
            return {"removed": 0, "status": "NO_FILE"}
        current_size = _MARKET_AUDIT_PATH.stat().st_size
        if (not force and now_mono - _MARKET_AUDIT_LAST_PRUNE_MONO < _MARKET_AUDIT_PRUNE_INTERVAL_SECONDS
                and current_size <= _MARKET_AUDIT_MAX_BYTES):
            return {"removed": 0, "status": "SKIPPED_INTERVAL"}
        cutoff = datetime.now(timezone.utc) - timedelta(seconds=_MARKET_AUDIT_MAX_AGE_SECONDS)
        kept_reversed = []
        kept_bytes = 0
        removed = 0
        with _MARKET_AUDIT_PATH.open("r", encoding="utf-8") as source:
            for line in reversed(source.readlines()):
                size = len(line.encode("utf-8"))
                keep = True
                try:
                    item = json.loads(line)
                    stamp = item.get("observed_at") or item.get("timestamp") or item.get("created_at")
                    if stamp:
                        parsed = datetime.fromisoformat(str(stamp).replace("Z", "+00:00"))
                        if parsed.tzinfo is None:
                            parsed = parsed.replace(tzinfo=timezone.utc)
                        keep = parsed >= cutoff
                except (ValueError, TypeError, json.JSONDecodeError):
                    pass
                if keep and kept_bytes + size <= _MARKET_AUDIT_MAX_BYTES:
                    kept_reversed.append(line)
                    kept_bytes += size
                else:
                    removed += 1
        temporary = _MARKET_AUDIT_PATH.with_suffix(".jsonl.tmp")
        with temporary.open("w", encoding="utf-8") as target:
            target.writelines(reversed(kept_reversed))
        temporary.replace(_MARKET_AUDIT_PATH)
        _MARKET_AUDIT_LAST_PRUNE_MONO = now_mono
        return {"removed": removed, "kept_bytes": kept_bytes, "status": "PRUNED"}
    except Exception as exc:
        print(f"MARKET AUDIT PRUNE FAILED | {type(exc).__name__}: {exc}")
        return {"removed": 0, "status": "ERROR"}


def _append_market_audit_record(record: dict) -> bool:
    """Append one JSONL diagnostic record and enforce bounded retention."""
    try:
        _MARKET_AUDIT_PATH.parent.mkdir(parents=True, exist_ok=True)
        line = json.dumps(record, ensure_ascii=False, separators=(",", ":"), default=str)
        with _MARKET_AUDIT_LOCK:
            with _MARKET_AUDIT_PATH.open("a", encoding="utf-8") as audit_file:
                audit_file.write(line + "\n")
            _prune_market_audit_file()
        return True
    except Exception as exc:
        print(f"MARKET AUDIT WRITE FAILED | {type(exc).__name__}: {exc}")
        return False


def _emit_early_market_warnings(market_reports: list[dict]) -> dict:
    """Persist 1m observations locally; never send non-actionable early warnings to Telegram."""
    one_minute_by_symbol = {str(item.get("symbol") or "").upper(): item for item in market_reports
                            if isinstance(item, dict) and item.get("timeframe_minutes") == 1}
    logged_count = 0
    warnings_queued = 0
    for symbol, report in one_minute_by_symbol.items():
        event = _build_early_market_warning(report)
        state = _load_runtime_state()
        notify = None
        with RUNTIME_STATE_LOCK:
            history_map = state.setdefault("decision_history", {})
            history = history_map.get(symbol)
            if not isinstance(history, dict):
                history = {}
                history_map[symbol] = history
            previous = history.get("early_market_warning_state", {})
            updated, notify = _advance_early_market_warning_state(previous, event, report.get("last_closed_candle_timestamp"))
            active_event = event if isinstance(event, dict) else (
                updated.get("last_event") if updated.get("stage") not in (None, "IDLE", "CANCELLED")
                and int(updated.get("clear_count", 0) or 0) < 2 else None
            )
            if not isinstance(active_event, dict) and updated.get("stage") not in (None, "IDLE", "CANCELLED"):
                active_event = {"direction": updated.get("direction"), "stage": updated.get("stage")}
            report["early_market_warning"] = copy.deepcopy(active_event) if isinstance(active_event, dict) else None
            if updated != previous:
                history["early_market_warning_state"] = updated
                try:
                    _save_runtime_state()
                except Exception as exc:
                    print(f"EARLY MARKET WARNING STATE PERSISTENCE FAILED | {symbol} | {type(exc).__name__}: {exc}")
                    notify = None
        record = {
            "record_type": "EARLY_1M_OBSERVATION",
            "observed_at": utc_now(),
            "symbol": symbol,
            "timeframe": "1m",
            "last_closed_candle_timestamp": report.get("last_closed_candle_timestamp"),
            "event_detected": isinstance(event, dict),
            "event": event,
            "new_event_episode": notify,
            "price": report.get("price"),
            "decisions_report": report.get("decisions_report"),
            "market_structure": report.get("market_structure"),
            "core_validation_passed": report.get("core_validation_passed"),
            "core_technical_contract_passed": report.get("core_technical_contract_passed"),
            "data_quality": report.get("data_quality"),
        }
        if _append_market_audit_record(record):
            logged_count += 1
        if notify:
            print(f"EARLY MARKET OBSERVATION LOGGED ONLY | {symbol} | "
                  f"{notify.get('direction')} | {notify.get('stage')} | telegram=DISABLED")
    return {"symbols_checked": len(one_minute_by_symbol), "warnings_queued": 0,
            "warnings_logged": logged_count, "telegram_suppressed": True}


def _temporal_confirmation_step(prior: dict, candidate: Optional[str], candle_timestamp: Any,
                                required: int = 2, interval_seconds: int = 300) -> tuple[dict, str, int]:
    """Advance confirmation only on new, contiguous closed candles of the same direction.

    A direction change on a duplicate timestamp resets the sequence but does not
    count that already-seen candle. A gap/out-of-order timestamp starts a fresh
    sequence at one observation; neutral input resets it.
    """
    state = dict(prior) if isinstance(prior, dict) else {}
    current = _candle_timestamp_seconds(candle_timestamp)
    previous = _candle_timestamp_seconds(state.get("last_5m_candle_timestamp"))
    old_direction = state.get("candidate_direction")
    old_count = state.get("candidate_observations", 0)
    if not isinstance(old_count, int) or isinstance(old_count, bool) or old_count < 0:
        old_count = 0
    if candidate not in ("LONG BIAS", "SHORT BIAS") or current is None:
        state["candidate_direction"] = None
        state["candidate_observations"] = 0
        if current is not None and (previous is None or current > previous):
            state["last_5m_candle_timestamp"] = str(candle_timestamp)
        state.pop("confirmed_direction", None)
        return state, "NO_CANDIDATE", 0

    if previous is None:
        count = 1
    else:
        delta = current - previous
        if abs(delta) < 0.001:
            # Same candle cannot add evidence. A direction flip invalidates the
            # old direction's count but this duplicate candle contributes zero.
            if old_direction != candidate:
                state["candidate_direction"] = candidate
                state["candidate_observations"] = 0
                state.pop("confirmed_direction", None)
                return state, "DEVELOPING", 0
            return state, "CONFIRMED" if old_count >= required else "DEVELOPING", old_count
        if delta <= 0:
            state["candidate_direction"] = candidate
            state["candidate_observations"] = 0
            state.pop("confirmed_direction", None)
            return state, "OUT_OF_ORDER_TIMESTAMP", 0
        if abs(delta - interval_seconds) <= 1.0 and old_direction == candidate:
            count = old_count + 1
        else:
            # Missing/duplicate/out-of-order interval or direction transition:
            # start a new sequence; never carry old confirmations across it.
            count = 1
    state["candidate_direction"] = candidate
    state["candidate_observations"] = min(count, required)
    state["last_5m_candle_timestamp"] = str(candle_timestamp)
    if count >= required:
        state["confirmed_direction"] = candidate
        return state, "CONFIRMED", count
    state.pop("confirmed_direction", None)
    return state, "DEVELOPING", count


def _run_temporal_confirmation_self_tests() -> dict[str, Any]:
    """Focused regression tests for candle identity, direction flips and continuity."""
    checks = {}
    s, status, n = _temporal_confirmation_step({}, "LONG BIAS", 1000)
    checks["first close develops"] = status == "DEVELOPING" and n == 1
    s, status, n = _temporal_confirmation_step(s, "LONG BIAS", 1300)
    checks["second contiguous close confirms"] = status == "CONFIRMED" and n == 2
    s, status, n = _temporal_confirmation_step(s, "SHORT BIAS", 1300)
    checks["same-candle direction flip cannot inherit confirmation"] = status == "DEVELOPING" and n == 0
    s, status, n = _temporal_confirmation_step(s, "SHORT BIAS", 1600)
    checks["new direction needs two new closes"] = status == "DEVELOPING" and n == 1
    s, status, n = _temporal_confirmation_step(s, "SHORT BIAS", 2200)
    checks["gap resets consecutive count"] = status == "DEVELOPING" and n == 1
    s, status, n = _temporal_confirmation_step(s, "LONG BIAS", 1900)
    checks["out-of-order timestamp is rejected"] = status == "OUT_OF_ORDER_TIMESTAMP" and n == 0
    s, status, n = _temporal_confirmation_step(s, None, 2500)
    checks["neutral state resets candidate"] = status == "NO_CANDIDATE" and n == 0
    fixed_now = datetime(2026, 12, 10, 12, 0, 0, tzinfo=timezone.utc)
    checks["scenario timestamp accepts normal age"] = (
        abs(_scenario_age_seconds("2026-12-10T11:00:00Z", fixed_now) - 3600.0) < 1e-9
    )
    checks["scenario timestamp tolerates small future clock skew"] = (
        _scenario_age_seconds("2026-12-10T12:00:03Z", fixed_now) == 0.0
    )
    try:
        _scenario_age_seconds("2026-12-10T12:00:06Z", fixed_now)
        future_timestamp_rejected = False
    except ValueError:
        future_timestamp_rejected = True
    checks["scenario timestamp rejects future clock skew"] = future_timestamp_rejected
    try:
        _scenario_age_seconds("not-a-timestamp", fixed_now)
        malformed_timestamp_rejected = False
    except ValueError:
        malformed_timestamp_rejected = True
    checks["scenario timestamp rejects malformed value"] = malformed_timestamp_rejected
    try:
        _scenario_age_seconds(None, fixed_now)
        missing_timestamp_rejected = False
    except ValueError:
        missing_timestamp_rejected = True
    checks["scenario timestamp rejects missing value"] = missing_timestamp_rejected
    reversal_a, reversal_events_a = _advance_position_reversal_state({}, {
        "candle_snapshot_key": "5:300|15:900", "post_entry_confirmation_ready": True,
        "early_opposite_lower_timeframes": 1, "early_evidence_families": 1,
        "early_reversal_warning": True, "early_reversal_developing": False,
        "state": "THESIS_INTACT",
        "early_reversal_evidence": ["RSI/MACD против позиции"]})
    checks["early reversal evidence remains internal at the first stage"] = reversal_a.get("stage") == "EARLY" and reversal_events_a == ["EARLY_REVERSAL_WARNING"]
    reversal_b, reversal_events_b = _advance_position_reversal_state(reversal_a, {
        "candle_snapshot_key": "5:600|15:900", "post_entry_confirmation_ready": True,
        "early_opposite_lower_timeframes": 2, "early_evidence_families": 2,
        "early_reversal_warning": True, "early_reversal_developing": True,
        "state": "MARKET_UNCLEAR",
        "early_reversal_evidence": ["RSI/MACD против позиции", "Supertrend против позиции"]})
    checks["developing reversal evidence remains internal until full MTF confirmation"] = reversal_b.get("stage") == "DEVELOPING" and reversal_events_b == ["REVERSAL_WARNING"]
    reversal_c, reversal_events_c = _advance_position_reversal_state(reversal_b, {
        "candle_snapshot_key": "5:900|15:1800", "post_entry_confirmation_ready": True,
        "early_opposite_lower_timeframes": 2, "early_evidence_families": 2,
        "early_reversal_warning": True, "early_reversal_developing": True,
        "state": "OPPOSITE_CONFIRMED",
        "early_reversal_evidence": ["opposite MTF confirmed"]})
    checks["confirmed opposite MTF state is the only actionable reversal stage"] = reversal_c.get("stage") == "CONFIRMED" and reversal_events_c == ["REVERSAL_WARNING"]
    k_early = _position_alert_dedupe_key("POS-test", "EARLY_REVERSAL_WARNING", {}, reversal_a, {}, {}, 0)
    k_developing = _position_alert_dedupe_key("POS-test", "REVERSAL_WARNING", {}, reversal_b, {}, {}, 0)
    k_confirmed = _position_alert_dedupe_key("POS-test", "REVERSAL_WARNING", {}, reversal_c, {}, {}, 0)
    checks["reversal escalation stages have independent durable alert identities"] = len({k_early, k_developing, k_confirmed}) == 3
    profit = {"peak_r_multiple": None}
    first_profit = _update_profit_protection_state(profit, 0.60, -0.10, 1.0, None, 0.50)
    giveback = _update_profit_protection_state(profit, 0.40, -0.20, 1.0, None, 0.40)
    repeated_giveback = _update_profit_protection_state(profit, 0.30, -0.30, 1.0, None, 0.30)
    checks["R giveback alone never warns while current net PnL is negative"] = (not first_profit["warning"] and not giveback["warning"] and not repeated_giveback["warning"])
    positive_profit = {"peak_r_multiple": None}
    positive_first = _update_profit_protection_state(positive_profit, 1.0, 1.79, 1.0, None, 2.00)
    positive_giveback = _update_profit_protection_state(positive_profit, 0.75, 1.29, 1.0, None, 1.50, threat_confirmed=True)
    checks["profit protection waits for +2% price move then warns near +1.5% retained move"] = (
        not positive_first["warning"] and positive_giveback["warning"]
    )
    adaptive_profit = {"peak_net_pnl_pct": None, "last_profit_giveback_alert_bucket": None}
    adaptive_first = _update_profit_protection_state(adaptive_profit, None, 1.79, 1.0, None, 2.00)
    adaptive_giveback = _update_profit_protection_state(adaptive_profit, None, 1.29, 1.0, None, 1.50, threat_confirmed=True)
    checks["net-profit protection activates on a 2% price move and warns near +1.5% retained move"] = (
        not adaptive_first["warning"] and adaptive_giveback["warning"]
        and adaptive_giveback["peak_net_pnl_pct"] == 1.79
        and adaptive_giveback["peak_price_move_pct"] == 2.0
        and adaptive_giveback["giveback_net_pct"] >= adaptive_giveback["giveback_threshold_pct"]
    )
    adaptive_repeat = _update_profit_protection_state(adaptive_profit, None, 1.50, 1.0, threat_confirmed=True)
    checks["adaptive profit warning is deduplicated within the same peak bucket"] = not adaptive_repeat["warning"]
    milestone_position = {"last_profit_milestone_bucket": 0}
    milestone_first = _update_profit_milestone_state(milestone_position, 0.55)
    milestone_same = _update_profit_milestone_state(milestone_position, 0.72)
    milestone_next = _update_profit_milestone_state(milestone_position, 1.02)
    checks["partial-profit review alerts once per new 0.5R milestone"] = (milestone_first["warning"] and milestone_first["milestone_r"] == 0.5 and not milestone_same["warning"] and milestone_next["warning"] and milestone_next["milestone_r"] == 1.0)
    checks["profit milestone is never sent as a target-achieved Telegram event"] = (
        "PROFIT_MILESTONE" not in _filter_position_telegram_events(["PROFIT_MILESTONE"], "IDLE")
    )
    checks["profit giveback and milestone alerts have distinct dedupe identities"] = (
        _position_alert_dedupe_key("POS-test", "PROFIT_GIVEBACK_WARNING", {}, {}, {"peak_bucket": 2}, {}, 0)
        != _position_alert_dedupe_key("POS-test", "PROFIT_MILESTONE", {}, {}, {}, {"milestone_bucket": 2}, 0))
    return {"passed": sum(checks.values()), "failed": len(checks)-sum(checks.values()), "checks": checks}


_MTF_WEIGHTS = {1: 0.10, 5: 1.00, 15: 1.00, 30: 0.80, 60: 0.90, 120: 0.80, 240: 0.70, 1440: 0.0}
# Final admission requires the complete decision hierarchy: 4h, 2h, 1h,
# 30m, 15m and 5m. 1m is mandatory in the separate pullback-entry lifecycle;
# 1d remains background context and never votes on scalp direction.
_MTF_REQUIRED_TIMEFRAMES = frozenset({5, 15, 30, 60, 120, 240})


_PRELIMINARY_ONLY_WARNING_MARKERS = (
    "preliminary technical signal only; final decision belongs to main.py",
    "snapshot remains watch/no trade",
    "insufficient directional technical evidence:",
    "only 3/5 independent technical families align",
    "shared mtf evaluator withheld candidate:",
    "mtf: критическое противоречие между 5m и старшими таймфреймами",
    "mtf: единого направленного преимущества недостаточно",
    "main did not retain an approved unified technical direction after mtf/temporal gates",
    "higher-timeframe direction conflicts with this timeframe;",
    "early/developing:",
)


def _finalize_unified_warning_sets(preliminary_warnings, final_decision_warnings,
                                   direction, mtf_status, temporal_status):
    """Separate timeframe-local preliminary warnings from the unified final warning set."""
    preliminary = unique_messages([
        str(item) for item in (preliminary_warnings or [])
        if isinstance(item, str) and item.strip()
    ])
    final_decision = [
        str(item) for item in (final_decision_warnings or [])
        if isinstance(item, str) and item.strip()
    ]
    # Keep DECISIONS' preliminary-only notices in the diagnostic field even
    # when they are intentionally removed from the final approved warning set.
    preliminary = unique_messages(preliminary + [
        item for item in final_decision
        if any(marker in item.casefold() for marker in _PRELIMINARY_ONLY_WARNING_MARKERS)
    ])
    final = list(preliminary)
    if (
        direction in ("LONG BIAS", "SHORT BIAS")
        and mtf_status in ("ALIGNED", "PARTIAL")
        and temporal_status == "CONFIRMED"
    ):
        # DECISIONS warnings are generated from preliminary timeframe snapshots
        # too. Filter the preliminary-only markers from BOTH sources; otherwise
        # the generic "final decision belongs to MAIN" notice is reintroduced
        # after MTF aggregation and leaks into approved final signal cards.
        final = [
            item for item in final + final_decision
            if not any(marker in item.casefold() for marker in _PRELIMINARY_ONLY_WARNING_MARKERS)
        ]
    else:
        final.extend(final_decision)
    final = unique_messages(final)
    return preliminary, final


def build_unified_symbol_reports(reports: list[dict]) -> list[dict]:
    """Collapse timeframe analyses into one candidate under the strict MTF hierarchy.

    Fresh valid 4h/2h/1h/30m/15m/5m frames are all mandatory. 5m/15m establish
    the working direction and 4-of-5 family evidence; 30m/1h/2h/4h are mandatory
    structure/regime vetoes. Confirmed opposing BOS/MSS/CHoCH or strong opposing
    structure blocks unless the confirmed structural-reversal exception passes.
    The separate 1m counter-impulse -> Entry Zone -> pullback -> confirmed-return
    lifecycle controls entry timing only; 1d is background.
    """
    grouped: dict[str, dict[int, dict]] = {}
    for item in reports:
        if not isinstance(item, dict):
            continue
        symbol = item.get("symbol")
        minutes = item.get("timeframe_minutes")
        if (isinstance(symbol, str) and isinstance(minutes, int)
                and not isinstance(minutes, bool) and minutes in _MTF_WEIGHTS):
            grouped.setdefault(symbol, {})[minutes] = item

    unified: list[dict] = []
    for symbol in sorted(grouped):
        frames = grouped[symbol]
        # A scalp scenario must use a real, validated 5m execution reference.
        # Never relabel 15m/1m/other data as 5m when the 5m feed is absent.
        base_minutes = 5
        base_source = frames.get(base_minutes)
        if (not isinstance(base_source, dict)
                or base_source.get("core_validation_passed") is not True
                or base_source.get("core_technical_contract_passed") is not True):
            continue
        base_decision = base_source.get("decisions_report")
        if not isinstance(base_decision, dict):
            continue
        # 5m must be a valid execution/price reference, but it does not need
        # to pass an isolated family vote before the other timeframes are combined.
        # The mandatory 4/5 threshold is applied once to the unified five-family
        # consensus below; a strong opposing 5m direction still triggers veto.
        base = copy.deepcopy(base_source)
        one_minute_source = frames.get(1)
        if isinstance(one_minute_source, dict):
            base["one_minute_forecast_source"] = copy.deepcopy(one_minute_source)
        if isinstance(one_minute_source, dict) and isinstance(one_minute_source.get("early_market_warning"), dict):
            base["early_market_warning"] = copy.deepcopy(one_minute_source["early_market_warning"] )
        usable: list[tuple[int, dict, float, float, float]] = []
        for tf, item in sorted(frames.items()):
            decision = item.get("decisions_report") if isinstance(item.get("decisions_report"), dict) else {}
            long_value = safe_float(decision.get("score_long"))
            short_value = safe_float(decision.get("score_short"))
            if long_value is None:
                long_value = safe_float(item.get("long_score"))
            if short_value is None:
                short_value = safe_float(item.get("short_score"))
            if long_value is None or short_value is None or long_value < 0 or short_value < 0:
                continue
            if item.get("core_validation_passed") is not True or item.get("core_technical_contract_passed") is not True:
                continue
            if not isinstance(item.get("decisions_report"), dict):
                continue
            if decision.get("status") in {"INVALID_INPUT", "INVALID_CONFIGURATION", "STALE_DATA", "INSUFFICIENT_DATA", "INVALID_REPORT_STATE"}:
                continue
            # DECISIONS v4 already scores every technical family. Supplemental
            # legacy points are intentionally excluded to prevent double counting.
            weight = _MTF_WEIGHTS[tf]
            usable.append((tf, item, long_value, short_value, weight))

        # A 5m reference must also contribute a valid directional score.
        # Otherwise the unified report has no defensible execution anchor.
        if not any(row[0] == 5 for row in usable):
            continue
        # 1m is timing-only and 1d is context-only: neither contributes to
        # directional scalp scoring, while both remain in frame diagnostics.
        scalp_rows = [row for row in usable if row[0] not in (1, 1440)]
        total_weight = sum(row[4] for row in scalp_rows)
        coverage = len(usable)
        long_score = (sum(row[2] * row[4] for row in scalp_rows) / total_weight) if total_weight else 0.0
        short_score = (sum(row[3] * row[4] for row in scalp_rows) / total_weight) if total_weight else 0.0
        difference = long_score - short_score
        total_directional_score = long_score + short_score
        mtf_dominance = (max(long_score, short_score) / total_directional_score
                         if total_directional_score > 0 else 0.0)
        # All six decision frames are mandatory and fail closed when missing.
        # 5m/15m provide working direction/family votes; 30m/senior frames are
        # mandatory structural/regime gates and confirmed opposing breaks veto.
        required_timeframes = set(_MTF_REQUIRED_TIMEFRAMES)
        available_timeframes = {row[0] for row in usable}
        enough_coverage = required_timeframes.issubset(available_timeframes)
        mtf_consensus = _evaluate_mtf_family_consensus({tf: item for tf, item, _lv, _sv, _w in usable})
        family_aggregate = mtf_consensus["family_aggregate"]
        family_long_votes = mtf_consensus["family_long_votes"]
        family_short_votes = mtf_consensus["family_short_votes"]
        weighted_candidate = ("LONG BIAS" if difference >= MIN_DIRECTIONAL_SCORE_MARGIN and mtf_dominance >= DECISION_MIN_CONFIDENCE else
                              "SHORT BIAS" if difference <= -MIN_DIRECTIONAL_SCORE_MARGIN and mtf_dominance >= DECISION_MIN_CONFIDENCE else "NEUTRAL")
        raw_direction = "LONG BIAS" if mtf_consensus["direction"] == "LONG" else "SHORT BIAS" if mtf_consensus["direction"] == "SHORT" else "NEUTRAL"
        if weighted_candidate != "NEUTRAL" and raw_direction == "NEUTRAL":
            base.setdefault("warnings", []).append(
                "Shared MTF evaluator withheld candidate: required 4h/2h/1h/30m/15m/5m coverage, 5m/15m working alignment, 4-of-5 family votes, confirmed opposing 30m/senior structure, or opposing primary CHoCH veto failed."
            )
        direction = raw_direction
        # Scalp signals are evaluated immediately from the current MTF evidence.
        # Do NOT impose a wait for one/two newly closed 5m candles or 5m hysteresis.
        # 5m remains an analytical timeframe; pullback/entry timing is handled on 1m.
        temporal_status = "CONFIRMED" if raw_direction in ("LONG BIAS", "SHORT BIAS") else "NO_CANDIDATE"
        temporal_observations = 0
        temporal_required = 0
        base_candle_ts = base_source.get("last_closed_candle_timestamp") if isinstance(base_source, dict) else None
        if raw_direction in ("LONG BIAS", "SHORT BIAS"):
            # No temporal delay: current MTF consensus proceeds to the existing
            # structural, risk, target, cost, R/R and final Telegram gates.
            direction = raw_direction
        else:
            # Any neutral or hard-conflict snapshot resets candidate hysteresis.
            _load_runtime_state()
            with RUNTIME_STATE_LOCK:
                history = RUNTIME_STATE.setdefault("decision_history", {})
                prior = history.get(symbol, {}) if isinstance(history.get(symbol), dict) else {}
                updated, _status, _count = _temporal_confirmation_step(prior, None, base_candle_ts)
                updated["updated_at"] = utc_now()
                history[symbol] = updated
                try:
                    _save_runtime_state()
                except Exception as state_exc:
                    temporal_status = "STATE_PERSISTENCE_FAILED"
                    base.setdefault("warnings", []).append(
                        f"Decision history reset could not be persisted ({type(state_exc).__name__}).")
        if not enough_coverage:
            direction = "NEUTRAL"
            base.setdefault("warnings", []).append(
                f"Недостаточное покрытие обязательных intraday таймфреймов для единого сценария: "
                f"{len(available_timeframes & required_timeframes)}/{len(required_timeframes)}; 1d используется только как дополнительный контекст."
            )

        # Consolidate structural objectives from 5m and higher frames. Higher
        # timeframe pivots are more relevant to profit targets than isolated 1m noise.
        mtf_supports, mtf_resistances = [], []
        mtf_swing_highs, mtf_swing_lows, mtf_fib_extensions = [], [], []
        # Keep confirmed 1m pivots separately for entry timing only. They are
        # deliberately excluded from directional votes and senior objectives.
        pullback_swing_highs_1m, pullback_swing_lows_1m = [], []
        for tf, item, _lv, _sv, _w in usable:
            structure_item = item.get("market_structure") if isinstance(item.get("market_structure"), dict) else {}
            if tf == 1:
                pullback_swing_highs_1m.extend(
                    x for x in (structure_item.get("swing_highs") or []) if valid_number(x) and x > 0
                )
                pullback_swing_lows_1m.extend(
                    x for x in (structure_item.get("swing_lows") or []) if valid_number(x) and x > 0
                )
                continue
            if tf < 5:
                continue
            mtf_supports.extend(x for x in (item.get("support_levels") or []) if valid_number(x) and x > 0)
            mtf_resistances.extend(x for x in (item.get("resistance_levels") or []) if valid_number(x) and x > 0)
            if tf >= 15:
                mtf_swing_highs.extend(x for x in (structure_item.get("swing_highs") or []) if valid_number(x) and x > 0)
                mtf_swing_lows.extend(x for x in (structure_item.get("swing_lows") or []) if valid_number(x) and x > 0)
                fib_item = item.get("fibonacci")
                fib_extension_map = getattr(fib_item, "extension", None)
                if isinstance(fib_extension_map, dict):
                    mtf_fib_extensions.extend(x for x in fib_extension_map.values() if valid_number(x) and x > 0)
        base["mtf_structural_levels"] = {
            "supports": sorted(set(mtf_supports)), "resistances": sorted(set(mtf_resistances)),
            "swing_highs": sorted(set(mtf_swing_highs)), "swing_lows": sorted(set(mtf_swing_lows)),
            "swing_highs_1m": sorted(set(pullback_swing_highs_1m)),
            "swing_lows_1m": sorted(set(pullback_swing_lows_1m)),
            "fibonacci_extensions": sorted(set(mtf_fib_extensions)),
            "source_timeframes": [timeframe_label_from_minutes(tf) for tf, *_ in usable if tf >= 5],
        }
        execution_price = safe_float(base.get("price"))
        combined_structural_levels = sorted(set(
            [x for x in (base.get("support_levels") or []) + mtf_supports if valid_number(x) and x > 0]
            + [x for x in (base.get("resistance_levels") or []) + mtf_resistances if valid_number(x) and x > 0]
        ))
        if execution_price is not None and execution_price > 0:
            # Timeframes can have slightly different last prices. Reclassify
            # the union against the one 5m execution reference before it is
            # used for entry selection or structural TP objectives.
            base["support_levels"] = [x for x in combined_structural_levels if x < execution_price][-8:]
            base["resistance_levels"] = [x for x in combined_structural_levels if x > execution_price][:8]
        else:
            base["support_levels"] = sorted(set((base.get("support_levels") or []) + mtf_supports))
            base["resistance_levels"] = sorted(set((base.get("resistance_levels") or []) + mtf_resistances))

        frame_directions = []
        frame_details = {}
        candidate_side_for_display = "LONG" if raw_direction == "LONG BIAS" else "SHORT" if raw_direction == "SHORT BIAS" else None
        opposing_side_for_display = "SHORT" if candidate_side_for_display == "LONG" else "LONG" if candidate_side_for_display == "SHORT" else None
        for tf, item, long_value, short_value, weight in usable:
            frame_difference = long_value - short_value
            score_direction = ("LONG BIAS" if frame_difference >= MIN_DIRECTIONAL_SCORE_MARGIN else
                               "SHORT BIAS" if frame_difference <= -MIN_DIRECTIONAL_SCORE_MARGIN else "NEUTRAL")
            decision_frame = item.get("decisions_report") if isinstance(item.get("decisions_report"), dict) else {}
            family_map = _decision_family_map_with_diagnostics(decision_frame)
            supporting_families = sorted(name for name, value in family_map.items()
                                          if str(value).upper() == candidate_side_for_display) if candidate_side_for_display else []
            opposing_families = sorted(name for name, value in family_map.items()
                                       if str(value).upper() == opposing_side_for_display) if opposing_side_for_display else []
            if candidate_side_for_display and len(supporting_families) >= 2 and len(supporting_families) > len(opposing_families):
                frame_direction = f"{candidate_side_for_display} BIAS"
            elif candidate_side_for_display and len(opposing_families) >= 2 and len(opposing_families) > len(supporting_families):
                frame_direction = f"{opposing_side_for_display} BIAS"
            else:
                frame_direction = "NEUTRAL" if candidate_side_for_display else score_direction
            frame_directions.append(frame_direction)
            frame_details[timeframe_label_from_minutes(tf)] = {
                "direction": frame_direction,
                "score_direction": score_direction,
                "price": item.get("price"),
                "ema20": item.get("ema20"),
                "ema50": item.get("ema50"),
                "family_directions": family_map,
                "participation_diagnostics": decision_frame.get("participation_diagnostics"),
                "supporting_families": supporting_families,
                "opposing_families": opposing_families,
                "score_long": round(long_value, 4),
                "score_short": round(short_value, 4),
                "weight": weight,
                "rsi14": item.get("rsi14"),
                "macd_histogram": item.get("macd_histogram"),
                "adx": item.get("adx"),
                "supertrend_direction": item.get("supertrend_direction"),
                "volume_ratio": item.get("volume_ratio"),
                "bollinger_state": (item.get("bollinger_context") or {}).get("state"),
                "bollinger_direction": (item.get("bollinger_context") or {}).get("direction"),
                "keltner_direction": ((item.get("microstructure") or {}).get("keltner") or {}).get("direction"),
                "keltner_expanding": ((item.get("microstructure") or {}).get("keltner") or {}).get("expanding") is True,
                "liquidity_event": ((item.get("microstructure") or {}).get("liquidity") or {}).get("event", "NONE"),
                "liquidity_direction": ((item.get("microstructure") or {}).get("liquidity") or {}).get("direction", "NEUTRAL"),
                "fibonacci_ratio": (item.get("fibonacci_context") or {}).get("ratio"),
                "fibonacci_reaction": (item.get("fibonacci_context") or {}).get("reaction"),
                "structure_trend": (item.get("market_structure") or {}).get("trend"),
                "structure_event": (item.get("market_structure") or {}).get("event"),
                "last_closed_candle_timestamp": item.get("last_closed_candle_timestamp"),
                "directional_votes": (item.get("decisions_report") or {}).get("directional_votes"),
            }
        # Promote primary-frame participation into the unified report.
        # The final crowding/participation gate must see the actual 5m/15m
        # diagnostics, not only their warnings or a serialized log summary.
        base["primary_participation_diagnostics"] = {
            label: copy.deepcopy(frame_details.get(label, {}).get("participation_diagnostics"))
            if isinstance(frame_details.get(label, {}).get("participation_diagnostics"), dict)
            else None
            for label in ("5m", "15m")
        }
        directional_frames = [timeframe_label_from_minutes(tf) for tf in (5, 15, 30, 60, 120, 240)
                               if timeframe_label_from_minutes(tf) in frame_details]
        directional = [frame_details[name]["direction"] for name in directional_frames
                        if frame_details[name]["direction"] in ("LONG BIAS", "SHORT BIAS")]
        critical_directions = [frame_details[name]["direction"] for name in directional_frames]
        if not enough_coverage:
            mtf_status = "INSUFFICIENT"
        elif mtf_consensus.get("hard_higher_conflict") or mtf_consensus.get("opposite_choch_block") or mtf_consensus.get("execution_conflict") or mtf_consensus.get("context_conflict"):
            mtf_status = "CONFLICT"
        elif mtf_consensus.get("direction") in ("LONG", "SHORT"):
            mtf_status = "PARTIAL" if mtf_consensus.get("context_disagrees") else "ALIGNED"
        elif directional:
            mtf_status = "PARTIAL"
        else:
            mtf_status = "NO_CANDIDATE"

        base["timeframe"] = "5m"
        # 5m remains the price/entry reference for a scalp; all other frames
        # are retained in the explicit consensus object below.
        base["timeframe_minutes"] = 5
        base["analysis_role"] = "MAIN_AGGREGATED"
        base["direction"] = direction
        base["long_score"] = round(long_score, 6)
        base["short_score"] = round(short_score, 6)
        base["score_difference"] = round(difference, 6)
        daily_detail = frame_details.get("1d", {})
        daily_direction = daily_detail.get("direction", "UNAVAILABLE")
        candidate_for_daily = "LONG BIAS" if raw_direction == "LONG BIAS" else "SHORT BIAS" if raw_direction == "SHORT BIAS" else None
        daily_opposes_candidate = bool(candidate_for_daily and daily_direction in ("LONG BIAS", "SHORT BIAS")
                                        and daily_direction != candidate_for_daily)
        daily_context_state = ("OPPOSING_BACKGROUND" if daily_opposes_candidate else
                               "ALIGNED_BACKGROUND" if candidate_for_daily and daily_direction == candidate_for_daily else
                               "NEUTRAL_BACKGROUND" if daily_direction == "NEUTRAL" else "UNAVAILABLE")
        if daily_opposes_candidate:
            base.setdefault("warnings", []).append(
                "1d-контекст направлен против краткосрочного сигнала: это только фоновое предупреждение и не самостоятельный запрет. "
                "Одиночное расхождение лишь по направлению на одном 1h/2h/4h кадре остаётся контекстом; однако подтверждённый встречный BOS/MSS/CHoCH "
                "или сильная встречная структура на 30m/1h/2h/4h блокирует сценарий. Два и более противоположных senior-кадра также блокируют, "
                "кроме независимо подтверждённого структурного разворота на 30m и хотя бы одном старшем кадре при согласии STRUCTURE на 5m/15m. "
                "Все шесть decision-кадров 4h/2h/1h/30m/15m/5m обязательны."
            )
        base["daily_context"] = {
            "available": daily_direction != "UNAVAILABLE",
            "direction": daily_direction,
            "candidate_direction": candidate_for_daily or "NONE",
            "state": daily_context_state,
            "opposes_candidate": daily_opposes_candidate,
            "vetoes_intraday_signal": False,
            "role": "BACKGROUND_REGIME_AND_RISK_CONTEXT_ONLY",
        }
        base["multi_timeframe_alignment"] = {
            "status": mtf_status,
            "aligned": True if mtf_status == "ALIGNED" else False if mtf_status == "CONFLICT" else None,
            "current_timeframe": 5,
            "current_direction": direction,
            "higher_timeframes": {name: data["direction"] for name, data in frame_details.items()},
            "frames_analyzed": coverage,
            "frames_expected": len(ANALYSIS_TIMEFRAMES),
            "required_frames": len(required_timeframes),
            "required_coverage": mtf_consensus.get("required_coverage") is True,
            "required_timeframes": mtf_consensus.get("required_timeframes", []),
            "missing_required_timeframes": mtf_consensus.get("missing_required_timeframes", []),
            "daily_context_optional": True,
            "daily_context_state": daily_context_state,
            "daily_context_opposes_candidate": daily_opposes_candidate,
            "daily_context_is_veto": False,
            "agreement": {"long": directional.count("LONG BIAS"),
                          "short": directional.count("SHORT BIAS"),
                          "neutral": sum(frame_details[name]["direction"] == "NEUTRAL"
                                         for name in directional_frames)},
            "timeframes": frame_details,
            "weighted_score_long": round(long_score, 6),
            "weighted_score_short": round(short_score, 6),
            "independent_family_consensus": family_aggregate,
            "higher_context": mtf_consensus.get("higher_context", {}),
            "context_disagrees": mtf_consensus.get("context_disagrees", False),
            "context_opposite_frames": mtf_consensus.get("context_opposite_frames", []),
            "higher_context_side": mtf_consensus.get("higher_context_side"),
            "higher_context_support_frames": mtf_consensus.get("context_support_frames", []),
            "opposite_choch_block": mtf_consensus.get("opposite_choch_block", False),
            "opposite_choch_frames": mtf_consensus.get("opposite_choch_frames", []),
            "higher_majority_opposition": mtf_consensus.get("higher_majority_opposition", False),
            "higher_opposing_frames": mtf_consensus.get("higher_opposing_frames", []),
            "strong_senior_conflict_frames": mtf_consensus.get("strong_senior_conflict_frames", []),
            "strong_senior_structure_conflict": mtf_consensus.get("strong_senior_structure_conflict", False),
            "hard_higher_conflict": mtf_consensus.get("hard_higher_conflict", False),
            "confirmed_senior_reversal": mtf_consensus.get("confirmed_senior_reversal", False),
            "family_long_votes": family_long_votes,
            "family_short_votes": family_short_votes,
            "family_required_votes": DECISION_REQUIRED_VOTES,
            "reason": "Для допуска обязательны свежие 4h/2h/1h/30m/15m/5m. 5m/15m определяют рабочее направление и 4/5 голосов семейств; 30m/1h/2h/4h являются обязательными режимными и структурными фильтрами. Подтверждённый встречный BOS/MSS/CHoCH или сильная встречная структура блокирует; большинство встречных senior-кадров блокирует, кроме независимо подтверждённого структурного разворота. 1m используется только для counter-impulse → Entry Zone → pullback → exhaustion/rejection → confirmed return, 1d — фон.",
            "temporal_confirmation": temporal_status,
            "temporal_observations": temporal_observations,
            "temporal_required": temporal_required,
        }
        decision = dict(base.get("decisions_report") or {})
        total_score = long_score + short_score
        dominance = max(long_score, short_score) / total_score if total_score > 0 else 0.0
        decision.update({
            "direction": "LONG" if direction == "LONG BIAS" else "SHORT" if direction == "SHORT BIAS" else "NEUTRAL",
            "score_long": round(long_score, 6),
            "score_short": round(short_score, 6),
            "confidence": round(dominance, 8),
            "directional_dominance": round(dominance, 8),
            "approved": direction in ("LONG BIAS", "SHORT BIAS"),
            "status": "PRELIMINARY_SIGNAL" if direction in ("LONG BIAS", "SHORT BIAS") else "INSUFFICIENT_EVIDENCE",
            "decision_scope": "PRELIMINARY_TECHNICAL_ONLY",
            "final_decision": False,
            "directional_votes": family_long_votes if direction == "LONG BIAS" else family_short_votes if direction == "SHORT BIAS" else 0,
            "required_votes": DECISION_REQUIRED_VOTES,
            "family_directions": {key: value["direction"] for key, value in family_aggregate.items()},
            "temporal_confirmation": temporal_status,
            "temporal_observations": temporal_observations,
            "temporal_required": temporal_required,
        })
        base["decisions_report"] = decision
        base["mtf_frame_details"] = frame_details
        # 5m/15m establish the working direction; the shared MTF consensus
        # requires all six decision frames and hard-vetoes confirmed opposing
        # 30m/1h/2h/4h BOS/MSS/CHoCH or strong senior structure.
        all_structure_events = [frame_details[name].get("structure_event") for name in directional_frames]
        primary_structure_events = [frame_details[name].get("structure_event")
                                    for name in ("5m", "15m") if name in frame_details]
        veto_structure_frames = ("30m", "1h", "2h", "4h")
        # A senior CHoCH alone is diagnostic; majority opposing 1h/2h/4h direction is hard-vetoed by MTF consensus above.
        candidate_side = "LONG" if direction == "LONG BIAS" else "SHORT" if direction == "SHORT BIAS" else None
        opposite_choch = ("CHOCH_BEARISH" if candidate_side == "LONG" else "CHOCH_BULLISH") if candidate_side else None
        primary_opposite_choch_count = sum(1 for event in primary_structure_events if event == opposite_choch)
        opposite_choch_count = primary_opposite_choch_count
        senior_opposite_choch_frames = [name for name in veto_structure_frames
                                        if name in frame_details
                                        and frame_details[name].get("structure_event") == opposite_choch]
        base["indicator_context_mtf"] = {
            "bollinger_squeezes": sum(1 for data in frame_details.values() if data.get("bollinger_state") == "SQUEEZE"),
            "bollinger_confirmed_breakouts": sum(1 for data in frame_details.values() if data.get("bollinger_state") in ("CONFIRMED_BREAKOUT_UP", "CONFIRMED_BREAKOUT_DOWN")),
            "fibonacci_reactions": sum(1 for data in frame_details.values() if data.get("fibonacci_reaction") is True),
            # Only primary 5m/15m CHoCH events count toward the primary CHoCH veto.
            # Senior CHoCH remains context by itself; senior directional majority is a separate hard MTF veto.
            "structure_events": primary_structure_events,
            "all_structure_events": all_structure_events,
            "opposite_choch_count": opposite_choch_count,
            "primary_opposite_choch_count": primary_opposite_choch_count,
            "senior_opposite_choch_frames": senior_opposite_choch_frames,
            "structure_conflict": primary_opposite_choch_count >= 2,
            "interpretation": "5M_15M_PRIMARY_PAIR_VETO; 30M_STRONG_CONFLICT_ONLY; 1H_2H_4H_MAJORITY_DIRECTION_CONFLICT_VETO; COUNTERTREND_REQUIRES_30M_AND_SENIOR_CHOCH",
        }
        base["mtf_coverage_complete"] = enough_coverage
        base["mtf_required_coverage"] = len(available_timeframes & required_timeframes)
        base["mtf_required_timeframes"] = sorted(required_timeframes)
        base["mtf_daily_context_available"] = 1440 in available_timeframes
        preliminary_warnings, unified_warnings = _finalize_unified_warning_sets(
            base.get("warnings", []), decision.get("warnings", []),
            direction, mtf_status, temporal_status,
        )
        base["preliminary_warnings"] = preliminary_warnings
        base["warning_scope"] = "UNIFIED_MTF_DECISION"
        base["warnings"] = unique_messages(unified_warnings + (
            [f"MTF: обязательные intraday таймфреймы {len(available_timeframes & required_timeframes)}/{len(required_timeframes)}; 1d — необязательный контекст."]
            if not enough_coverage else
            ([f"MTF: дневной контекст 1d недоступен; решение принято по {len(required_timeframes)} обязательным intraday таймфреймам."]
             if 1440 not in available_timeframes else [])
        ))
        if mtf_status == "CONFLICT":
            direction = "NEUTRAL"
            base["direction"] = "NEUTRAL"
            base["warnings"] = unique_messages(base["warnings"] + [
                "MTF: критическое противоречие между 5m и старшими таймфреймами; CONFIRMED SETUP заблокирован."
            ])
        if direction == "NEUTRAL":
            base["warnings"] = unique_messages(base["warnings"] + [
                "MTF: единого направленного преимущества недостаточно; торговый сценарий не создаётся."
            ])
        unified.append(base)
    return unified

# ------------------------------ VALIDATION ------------------------------
def validate_risk_configuration() -> None:
    if not valid_number(MIN_REWARD_TO_RISK) or MIN_REWARD_TO_RISK <= 0: raise ValueError("Invalid minimum reward/risk")
    for name, value in (("TAKER_FEE_RATE", TAKER_FEE_RATE), ("SLIPPAGE_RATE_PER_SIDE", SLIPPAGE_RATE_PER_SIDE),
                        ("STOP_LOSS_ATR_MULTIPLIER", STOP_LOSS_ATR_MULTIPLIER), ("TP1_R_MULTIPLIER", TP1_R_MULTIPLIER),
                        ("TP2_R_MULTIPLIER", TP2_R_MULTIPLIER), ("TP3_R_MULTIPLIER", TP3_R_MULTIPLIER),
                        ("ENTRY_ZONE_ATR_WIDTH", ENTRY_ZONE_ATR_WIDTH), ("ADX_TREND_THRESHOLD", ADX_TREND_THRESHOLD),
                        ("ADX_MODERATE_THRESHOLD", ADX_MODERATE_THRESHOLD), ("SUPERTREND_MULTIPLIER", SUPERTREND_MULTIPLIER)):
        if not valid_number(value) or value <= 0: raise ValueError(f"Invalid configuration: {name}")
    if ADX_MODERATE_THRESHOLD >= ADX_TREND_THRESHOLD: raise ValueError("ADX moderate threshold must be below trend threshold")
    if not 0 < TP1_R_MULTIPLIER < TP2_R_MULTIPLIER < TP3_R_MULTIPLIER: raise ValueError("TP multipliers must increase")
    if FUNDING_RATE is not None and not valid_number(FUNDING_RATE): raise ValueError("Invalid funding rate")
    if not isinstance(FUNDING_SETTLEMENTS_ASSUMED, int) or isinstance(FUNDING_SETTLEMENTS_ASSUMED, bool) or FUNDING_SETTLEMENTS_ASSUMED != 1: raise ValueError("Exactly one conservative funding settlement must be assumed")
    if not isinstance(ADX_PERIOD, int) or isinstance(ADX_PERIOD, bool) or ADX_PERIOD <= 0: raise ValueError("Invalid ADX period")
    if not isinstance(SUPERTREND_PERIOD, int) or isinstance(SUPERTREND_PERIOD, bool) or SUPERTREND_PERIOD <= 0: raise ValueError("Invalid Supertrend period")
    if LIVE_TRADING_ENABLED or DEMO_TRADING_ENABLED: raise RuntimeError("Order execution must remain disabled")


def validate_python_analysis(report: dict) -> dict:
    if not isinstance(report, dict):
        return {"critic_available": False, "critic_verdict": "INVALID", "critic_warnings": [], "critic_errors": ["Отчёт не является словарём"], "financial_scenario_valid": False, "final_status": "INVALID", "final_approved": False}
    errors, warnings = [], []
    required_numeric = ("price", "ema20", "ema50", "ema200", "rsi14", "macd", "macd_signal", "macd_histogram", "atr14", "volume_ratio", "long_score", "short_score", "score_difference")
    for field in required_numeric:
        if not valid_number(report.get(field)): errors.append(f"Отсутствует или повреждено поле {field}")
    if not errors:
        if any(report[x] <= 0 for x in ("price", "ema20", "ema50", "ema200", "atr14")): errors.append("Цена, EMA и ATR должны быть положительными")
        if not 0 <= report["rsi14"] <= 100: errors.append("RSI вне диапазона 0–100")
        if report["volume_ratio"] < 0: errors.append("Отрицательное отношение объёма")
        if report["score_difference"] != report["long_score"] - report["short_score"]: errors.append("Несоответствие score difference")
        if not math.isclose(report["macd_histogram"], report["macd"] - report["macd_signal"], rel_tol=1e-8, abs_tol=1e-10): errors.append("Некорректная гистограмма MACD")
    for field in ("adx", "plus_di", "minus_di"):
        value = report.get(field)
        if value is not None and (not valid_number(value) or not 0 <= value <= 100): errors.append(f"{field} вне диапазона 0–100")
    st = report.get("supertrend")
    if st is not None and (not valid_number(st) or st <= 0): errors.append("Некорректное значение Supertrend")
    if report.get("supertrend_direction") not in ("LONG", "SHORT", "UNAVAILABLE"): errors.append("Некорректное направление Supertrend")
    if report.get("supertrend_direction") in ("LONG", "SHORT") and st is None: errors.append("Supertrend direction задан без линии")
    if report.get("core_validation_passed") is not True: errors.append("Основная проверка рыночных данных не пройдена")
    if report.get("core_technical_contract_passed") is not True: errors.append("Внутренний технический контракт MAIN не прошёл проверку")
    tf = report.get("timeframe_minutes")
    if not isinstance(tf, int) or isinstance(tf, bool) or tf not in TIMEFRAME_MINUTES.values(): errors.append("Некорректный таймфрейм")
    if report.get("analysis_role") != "MAIN_AGGREGATED": errors.append("Отсутствует статус агрегации MAIN")
    alignment = report.get("multi_timeframe_alignment")
    if not isinstance(alignment, dict) or alignment.get("status") not in ("ALIGNED", "PARTIAL", "CONFLICT", "INSUFFICIENT", "NO_CANDIDATE"): errors.append("Некорректная MTF-структура")
    scenario = report.get("profitability_scenario")
    financial_valid = False
    signal_approved = report.get("signal_approved")
    if not isinstance(scenario, dict):
        errors.append("Финансовый сценарий отсутствует")
    elif scenario.get("scenario_created") is not True:
        if scenario.get("approved") is True or signal_approved is True: errors.append("Одобрение без созданного финансового сценария")
        warnings.append("Финансовые уровни не созданы; допустимо для нейтрального/отклонённого сигнала")
    else:
        fields = ("entry_price", "entry_zone_low", "entry_zone_high", "stop_loss", "take_profit_1", "take_profit_2", "take_profit_3", "reward_to_risk", "net_profit_per_unit", "net_loss_per_unit")
        missing = [f for f in fields if not valid_number(scenario.get(f))]
        if missing: errors.extend(f"Некорректное финансовое поле: {f}" for f in missing)
        else:
            entry, low, high, stop = (scenario[x] for x in ("entry_price", "entry_zone_low", "entry_zone_high", "stop_loss"))
            direction = report.get("direction")
            tp1, tp2, tp3 = (scenario[x] for x in ("take_profit_1", "take_profit_2", "take_profit_3"))
            if low <= 0 or high <= 0 or not low <= entry <= high: errors.append("Entry вне зоны")
            if direction == "LONG BIAS" and not stop < entry < tp1 < tp2 < tp3: errors.append("Нарушен порядок LONG уровней")
            elif direction == "SHORT BIAS" and not stop > entry > tp1 > tp2 > tp3: errors.append("Нарушен порядок SHORT уровней")
            elif direction not in ("LONG BIAS", "SHORT BIAS"): errors.append("Финансовый сценарий имеет неизвестное направление")
            if scenario["reward_to_risk"] <= 0 or scenario["net_profit_per_unit"] <= 0 or scenario["net_loss_per_unit"] <= 0: errors.append("Некорректная чистая прибыль/риск")
            expected_rr = scenario["net_profit_per_unit"] / scenario["net_loss_per_unit"]
            if not math.isclose(expected_rr, scenario["reward_to_risk"], rel_tol=1e-7, abs_tol=1e-9): errors.append("Reward/Risk не соответствует чистой прибыли и риску")
            if not isinstance(scenario.get("funding_included"), bool): warnings.append("Неизвестный статус funding")
            if scenario.get("approved") is True and scenario.get("reasons"): errors.append("Сценарий одобрен при наличии причин отказа")
            if scenario.get("approved") is True and scenario.get("scenario_status") != "APPROVED": errors.append("Статус сценария не соответствует одобрению")
            if scenario.get("approved") is False and scenario.get("scenario_status") == "APPROVED": errors.append("Отклонённый сценарий имеет APPROVED")
            sizing = scenario.get("position_sizing_status")
            if sizing != "USER_DECIDES_AMOUNT_AND_LEVERAGE":
                errors.append("Нарушен контракт: KRYPTOMAN не должен рассчитывать размер позиции или плечо")
            for f in ("quantity", "position_notional_usdt", "margin_usdt", "risk_budget_usdt", "leverage"):
                if scenario.get(f) is not None:
                    errors.append(f"Поле {f} должно оставаться пустым: сумму и плечо выбирает пользователь")
        financial_valid = not errors
    if not isinstance(signal_approved, bool): errors.append("Некорректный статус одобрения сигнала")
    if report.get("signal_status") not in ("CANDIDATE", "REJECTED"): errors.append("Некорректный статус сигнала")
    if signal_approved is True and report.get("signal_status") != "CANDIDATE": errors.append("Одобренный сигнал должен быть CANDIDATE")
    if signal_approved is False and report.get("signal_status") != "REJECTED": errors.append("Отклонённый сигнал должен быть REJECTED")
    if signal_approved is True and (not isinstance(scenario, dict) or scenario.get("approved") is not True): errors.append("Сигнал одобрен без одобренного сценария")
    for field in ("warnings", "core_warnings", "signal_warnings"):
        if isinstance(report.get(field), list): warnings.extend(report[field])
    errors, warnings = unique_messages(errors), unique_messages(warnings)
    if errors: status, approved = "CRITICAL_ERRORS", False
    elif signal_approved is not True: status, approved = "SIGNAL_REJECTED", False
    elif not financial_valid: status, approved = "FINANCIAL_VALIDATION_FAILED", False
    else: status, approved = ("APPROVED_WITH_WARNINGS" if warnings else "APPROVED"), True
    return {"critic_available": True, "critic_verdict": status, "critic_warnings": warnings, "critic_errors": errors,
            "financial_scenario_valid": financial_valid, "final_status": status, "final_approved": approved}

def _enforce_final_decision_consistency(report: dict) -> bool:
    """Keep approved and rejected signal/scenario states internally consistent.

    This is a fail-closed consistency check, not an additional market filter:
    it cannot approve a candidate and never changes the required signal criteria.
    """
    if not isinstance(report, dict):
        return False
    # Preserve the pre-final quality result for accurate scan summary counts.
    report.setdefault("quality_gate_approved", report.get("signal_approved") is True)
    scenario = report.get("profitability_scenario")
    scenario = scenario if isinstance(scenario, dict) else None
    approved_statuses = {"APPROVED", "APPROVED_WITH_WARNINGS"}

    if report.get("signal_approved") is True:
        consistent = (
            report.get("signal_status") == "CANDIDATE"
            and report.get("final_approved") is True
            and report.get("critic_available") is True
            and report.get("financial_scenario_valid") is True
            and report.get("final_status") in approved_statuses
            and scenario is not None
            and scenario.get("scenario_created") is True
            and scenario.get("approved") is True
            and scenario.get("signal_approved") is True
            and scenario.get("scenario_status") == "APPROVED"
        )
    else:
        scenario_rejected = (
            scenario is None
            or (
                scenario.get("scenario_created") is not True
                and scenario.get("approved") is not True
                and scenario.get("signal_approved") is not True
                and scenario.get("scenario_status") in ("NOT_CREATED", "REJECTED")
            )
            or (
                scenario.get("scenario_created") is True
                and scenario.get("approved") is False
                and scenario.get("signal_approved") is False
                and scenario.get("scenario_status") == "REJECTED"
            )
        )
        consistent = (
            report.get("signal_status") == "REJECTED"
            and report.get("final_approved") is False
            and scenario_rejected
        )
    if consistent:
        return True

    reasons = []
    if report.get("signal_approved") is not True:
        reasons.append("signal_approved is not true")
    if report.get("signal_status") != "REJECTED":
        reasons.append(f"signal_status is {report.get('signal_status', 'UNKNOWN')}")
    if report.get("final_approved") is not True:
        reasons.append(f"final gate status={report.get('final_status', 'UNKNOWN')}")
    if report.get("critic_available") is not True:
        reasons.append("final validation is unavailable")
    if report.get("financial_scenario_valid") is not True:
        reasons.append("financial scenario validation did not pass")
    if report.get("final_status") not in approved_statuses:
        reasons.append(f"final_status is {report.get('final_status', 'UNKNOWN')}")
    if scenario is None or scenario.get("scenario_created") is not True:
        reasons.append("financial scenario was not created")
    elif not (
        scenario.get("approved") is True
        and scenario.get("signal_approved") is True
        and scenario.get("scenario_status") == "APPROVED"
    ):
        reasons.append("scenario approval flags are inconsistent")

    reason = "FINAL_APPROVAL_CONTRACT_REJECTED: " + "; ".join(unique_messages(reasons))
    report["signal_approved"] = False
    report["signal_status"] = "REJECTED"
    report["final_approved"] = False
    report["signal_reasons"] = unique_messages(
        (report.get("signal_reasons") if isinstance(report.get("signal_reasons"), list) else []) + [reason]
    )
    if scenario is not None:
        scenario["approved"] = False
        scenario["signal_approved"] = False
        scenario["scenario_status"] = "REJECTED"
        scenario["reasons"] = unique_messages(
            (scenario.get("reasons") if isinstance(scenario.get("reasons"), list) else []) + [reason]
        )
    if report.get("final_status") in approved_statuses:
        report["final_status"] = "FINAL_APPROVAL_CONTRACT_REJECTED"
    return False


# ------------------------------ REPORTS ------------------------------
def print_report(report: dict) -> None:
    def fmt(value: Any, decimals: int = 5) -> str:
        return f"{value:,.{decimals}f}" if valid_number(value) else "N/A"
    print("\n" + "=" * 64)
    print(f"{APP_NAME} — VERSION {VERSION} | {report.get('symbol')} / {timeframe_label_from_minutes(report.get('timeframe_minutes', 0))}")
    print(f"UTC: {report.get('timestamp_utc')} | Price: {fmt(report.get('price'))} | Direction: {report.get('direction')}")
    for key in ("ema20", "ema50", "ema200", "rsi14", "macd", "macd_signal", "macd_histogram", "atr14", "volume_ratio", "vwap", "adx", "plus_di", "minus_di", "supertrend"):
        print(f"{key}: {fmt(report.get(key))}")
    bb = report.get("bollinger_context") if isinstance(report.get("bollinger_context"), dict) else {}
    fib = report.get("fibonacci_context") if isinstance(report.get("fibonacci_context"), dict) else {}
    structure = report.get("market_structure") if isinstance(report.get("market_structure"), dict) else {}
    print(f"Bollinger: {bb.get('state', 'N/A')} | %B={fmt(bb.get('percent_b'), 3)} | squeeze={bb.get('squeeze', False)} | expanding={bb.get('expanding', False)}")
    print(f"Fibonacci: {fib.get('label', 'no confirmed reaction')} | direction={fib.get('direction', 'NEUTRAL')} | reaction={fib.get('reaction', False)}")
    print(f"Market structure: {structure.get('trend', 'N/A')} | {structure.get('labels', [])} | event={structure.get('event', 'NONE')}")
    micro = report.get("microstructure") if isinstance(report.get("microstructure"), dict) else {}
    flow = micro.get("trade_flow") if isinstance(micro.get("trade_flow"), dict) else {}
    profile = micro.get("volume_profile") if isinstance(micro.get("volume_profile"), dict) else {}
    keltner = micro.get("keltner") if isinstance(micro.get("keltner"), dict) else {}
    liquidity = micro.get("liquidity") if isinstance(micro.get("liquidity"), dict) else {}
    print(f"Trade flow/CVD: {flow.get('status', 'UNAVAILABLE')} | delta={fmt(flow.get('volume_delta'), 4)} | delta%={fmt((flow.get('volume_delta_pct') or 0) * 100, 2)}% | direction={flow.get('direction', 'NEUTRAL')} | trades={flow.get('trade_count', 0)}")
    print(f"Volume Profile: {profile.get('status', 'UNAVAILABLE')} | POC={fmt(profile.get('poc'))} | VAH={fmt(profile.get('vah'))} | VAL={fmt(profile.get('val'))} | method={profile.get('method', 'N/A')} (context only)")
    print(f"Keltner: {keltner.get('status', 'UNAVAILABLE')} | upper={fmt(keltner.get('upper'))} | middle={fmt(keltner.get('middle'))} | lower={fmt(keltner.get('lower'))} | breakout={keltner.get('direction', 'NEUTRAL')} | expanding={keltner.get('expanding', False)}")
    print(f"Liquidity: {liquidity.get('event', 'NONE')} | direction={liquidity.get('direction', 'NEUTRAL')} | swept_level={fmt(liquidity.get('swept_level'))}")
    print(f"Stochastic %K: {fmt(report.get('stochastic'), 1)} | ATR%: {fmt(report.get('atr_pct') * 100 if valid_number(report.get('atr_pct')) else None, 3)} | S/R supports={report.get('support_levels', [])[-3:]} resistances={report.get('resistance_levels', [])[-3:]}")
    # Per-timeframe reports are preliminary only. Final approval is assigned
    # later by MAIN after unified MTF, temporal, risk and financial gates.
    display_status = ("PRELIMINARY_CANDIDATE"
                      if report.get("signal_status") == "CANDIDATE"
                      else report.get("signal_status"))
    print(f"Scores LONG/SHORT: {report.get('long_score')}/{report.get('short_score')} | "
          f"Signal: {display_status} | Preliminary approved: {report.get('signal_approved')} | "
          "FINAL DECISION: NOT YET MADE")
    for reason in report.get("signal_reasons", []): print(f"REASON: {reason}")
    for warning in report.get("signal_warnings", []): print(f"WARNING: {warning}")
    s = report.get("profitability_scenario", {})
    if isinstance(s, dict) and s.get("scenario_created"):
        # Financial levels must retain enough precision for low-priced contracts.
        # Five decimals can collapse a narrow entry zone into identical displayed boundaries.
        price_fmt = lambda value: fmt(value, 10)
        print(f"Entry zone: {price_fmt(s.get('entry_zone_low'))} — {price_fmt(s.get('entry_zone_high'))}; reference: {price_fmt(s.get('entry_price'))}; basis: {s.get('entry_zone_basis')}")
        print(f"SL: {price_fmt(s.get('stop_loss'))}; TP1/2/3: {price_fmt(s.get('take_profit_1'))}/{price_fmt(s.get('take_profit_2'))}/{price_fmt(s.get('take_profit_3'))}")
        print(f"Net R/R to TP2: {fmt(s.get('reward_to_risk'), 3)}; amount and leverage: USER DECIDES")
        market_risk = s.get('risk_management') if isinstance(s.get('risk_management'), dict) else {}
        print(f"MARKET RISK ASSESSMENT (separate from trade approval): {market_risk.get('status', 'NOT_EVALUATED')} | market_risk_approved={market_risk.get('approved', False)}")
        print(f"SCENARIO APPROVAL: approved={s.get('approved', False)} | status={s.get('scenario_status', 'NOT_EVALUATED')} | reasons={s.get('reasons', [])}")
        print(f"Confirmation: {s.get('entry_confirmation')}")
        print(f"Invalidation: {s.get('invalidation_condition')}")
    print("LIVE ORDERS: DISABLED | DEMO ORDERS: DISABLED | AUTO EXECUTION: NOT IMPLEMENTED")
    print("SIGNAL SCANNER: independent of any user-confirmed position; a signal never implies an opened position.")


def build_python_analysis_report(report: dict, news_report: Optional[dict] = None) -> str:
    s = report.get("profitability_scenario", {})
    lines = ["KRYPTOMAN AI — PYTHON MARKET ANALYSIS", f"Symbol: {report.get('symbol')}",
             f"Timeframe: {timeframe_label_from_minutes(report.get('timeframe_minutes', 0))}", f"Price: {report.get('price')}",
             f"Direction: {report.get('direction')}", f"Signal: {report.get('signal_status')}",
             f"Approved: {report.get('signal_approved')}", f"Evidence: {report.get('evidence', [])}",
             f"Warnings: {report.get('warnings', [])}",
              f"DECISIONS preliminary: {report.get('decisions_report', {})}",
              f"ORDERBOOK: book_valid={report.get('orderbook_report', {}).get('book_valid')} analysis_ready={report.get('orderbook_report', {}).get('analysis_ready')}",
              f"MAIN component consensus: {report.get('component_consensus', {})}",
              f"MTF alignment: {report.get('multi_timeframe_alignment', {})}",
              f"Indicator context: BB={report.get('bollinger_context', {})}; Fibonacci={report.get('fibonacci_context', {})}; market_structure={report.get('market_structure', {})}; ATR%={report.get('atr_pct')}; MTF_indicator_context={report.get('indicator_context_mtf', {})}",
              f"Indicator family scores: {report.get('indicator_family_scores', {})}",
              f"Support/resistance: supports={report.get('support_levels', [])}; resistances={report.get('resistance_levels', [])}",
              f"BLOCKCHAIN: {report.get('blockchain_report', {}).get('status')} (raw facts only)",
              f"DERIVATIVES: {report.get('derivatives_report', {})}"]
    if isinstance(s, dict):
        for key in ("scenario_status", "entry_zone_low", "entry_zone_high", "entry_price", "entry_confirmation", "invalidation_condition", "stop_loss", "take_profit_1", "take_profit_2", "take_profit_3", "reward_to_risk", "net_profit_per_unit", "net_loss_per_unit", "net_profit_on_notional_pct", "net_profit_on_margin_pct", "position_sizing_status", "quantity", "margin_usdt", "funding_included"):
            lines.append(f"{key}: {s.get(key)}")
        lines.append(f"scenario reasons: {s.get('reasons', [])}")
        lines.append(f"scenario warnings: {s.get('warnings', [])}")
        lines.append(f"RISK module: {s.get('risk_management', {})}")
    if isinstance(news_report, dict): lines.extend(["NEWS", f"Status: {news_report.get('status')}", f"Articles: {news_report.get('articles_count')}", f"Summary: {news_report.get('summary')}"])
    lines.extend(["No LLM/Ollama/AI API participation.", "No automatic order execution.", "Signal approval is not trading authorization."])
    return "\n".join(lines)

# ------------------------------ SCAN ------------------------------
def _main_technical_contract_check(technical: Any, symbol: str, timeframe: str, report: dict) -> list[str]:
    errors = []
    if technical is None: return ["MAIN technical snapshot returned None"]
    if getattr(technical, "symbol", None) != symbol: errors.append(f"MAIN technical snapshot symbol mismatch: expected {symbol}, received {getattr(technical, 'symbol', None)}")
    if str(getattr(technical, "timeframe", "")) != timeframe: errors.append(f"MAIN technical snapshot timeframe mismatch: expected {timeframe}, received {getattr(technical, 'timeframe', None)}")
    # Required native technical fields must exist and be finite; absence is not success.
    aliases = {"price": ("price",), "ema20": ("ema20",), "ema50": ("ema50",), "ema200": ("ema200",),
               "rsi14": ("rsi14", "rsi"), "macd": ("macd",), "macd_signal": ("macd_signal",),
               "macd_histogram": ("macd_histogram",), "atr14": ("atr14", "atr")}
    for core_name, candidates in aliases.items():
        exposed = [name for name in candidates if hasattr(technical, name)]
        if not exposed:
            errors.append(f"MAIN technical snapshot missing required field: {core_name}")
            continue
        snapshot_value = getattr(technical, exposed[0])
        report_value = report.get(core_name)
        if not valid_number(snapshot_value):
            errors.append(f"MAIN technical field is missing or non-finite: {core_name}")
        elif not valid_number(report_value) or not math.isclose(float(snapshot_value), float(report_value), rel_tol=1e-7, abs_tol=1e-9):
            errors.append(f"MAIN technical value mismatch: {core_name}")
    return errors


def _run_market_scan_impl() -> None:
    global SYMBOLS
    validate_risk_configuration()
    print(f"\n{APP_NAME} v{VERSION} — MARKET SCAN | PUBLIC DATA ONLY | ORDERS DISABLED")
    market_reports: list[dict] = []
    failed_scans: list[str] = []
    # Independent collectors/position monitoring continue even when Bybit's
    # current market-universe request fails.
    ensure_position_monitor()
    ensure_emergency_risk_monitor()
    # Start the blockchain collector before WHALES so the first whale scan
    # cannot race an unstarted event source.
    blockchain_start = ensure_blockchain_collector()
    ensure_whale_scanner()
    whale_cycle_snapshot = get_whale_component_report()
    state_snapshot = _load_runtime_state()
    blocked_position_symbols = _open_confirmed_position_symbols(state_snapshot)
    try:
        # Request extra ranked candidates so open-position symbols do not shrink
        # the normal entry universe below its configured target of ten. Symbols
        # with a confirmed reversal request are added only for a position-linked
        # opposite-direction scan; _record_scenario rejects every other direction.
        pending_reversal_symbols = sorted({
            str(item.get("symbol") or "").strip().upper()
            for item in (state_snapshot.get("pending_reversal_scans") or {}).values()
            if isinstance(item, dict) and item.get("symbol")
        })
        ranked_limit = (MAX_SYMBOLS_PER_SCAN + len(blocked_position_symbols)
                        + len(pending_reversal_symbols))
        ranked_symbols = get_active_linear_usdt_perpetuals(ranked_limit)
    except Exception as exc:
        print(f"Dynamic universe selection failed: {type(exc).__name__}: {exc}")
        print("No fixed-list fallback is used; this scan cycle is skipped.")
        return
    # Position monitoring has its own independent market-data loop. Keep symbols
    # with a confirmed open position out of the entry scanner entirely.
    suppressed_symbols = sorted(set(ranked_symbols).intersection(blocked_position_symbols))
    normal_symbols = [symbol for symbol in ranked_symbols if symbol not in blocked_position_symbols][:MAX_SYMBOLS_PER_SCAN]
    reversal_symbols = [
        symbol for symbol in pending_reversal_symbols
        if symbol in ranked_symbols and symbol in blocked_position_symbols
    ]
    SYMBOLS = list(dict.fromkeys(normal_symbols + reversal_symbols))
    print(
        f"Active entry-scan symbols: {len(normal_symbols)} | "
        f"position-monitor-only symbols: {len(suppressed_symbols)} | "
        f"confirmed-reversal rechecks: {len(reversal_symbols)}"
    )
    if suppressed_symbols:
        print("ENTRY SIGNALS SUPPRESSED FOR OPEN POSITIONS: " + ", ".join(suppressed_symbols))
    for symbol in SYMBOLS:
        try:
            _TICKER_MARKET_CONTEXT[symbol] = collect_derivatives_context(symbol)
        except Exception as exc:
            _TICKER_MARKET_CONTEXT.setdefault(symbol, {}).update({"derivatives_status": "UNAVAILABLE", "derivatives_errors": [f"{type(exc).__name__}: {exc}"]})
    # Order Book is an optional secondary liquidity/risk context source.
    # It never creates or changes LONG/SHORT direction; the five technical
    # families remain the only directional decision engine.
    orderbook_start = ensure_orderbook_engine(SYMBOLS)
    blockchain_report = get_blockchain_component_report()
    print(f"ORDERBOOK: {orderbook_start.get('status')} | symbols={orderbook_start.get('symbols', 0)} | directional_vote=DISABLED")
    print(f"BLOCKCHAIN: {blockchain_start.get('status')} | collector_running={blockchain_report.get('collector_running')}")
    cycle_id = uuid.uuid4().hex[:12]
    cycle_started_at = utc_now()
    for symbol in SYMBOLS:
        # Snapshot is secondary context only. RISK may use fresh validated
        # depth imbalance as a bounded market-risk factor; DECISIONS does not
        # count Order Book as a directional family or independent vote.
        orderbook_cycle_snapshot = get_orderbook_component_report(symbol)
        try:
            live_quote = get_live_market_quote(symbol)
            _TICKER_MARKET_CONTEXT.setdefault(symbol, {}).update(
                {key: value for key, value in live_quote.items()
                 if key != "_received_monotonic"}
            )
        except Exception as quote_exc:
            live_quote = None
            print(f"LIVE TICKER UNAVAILABLE | {symbol} | {type(quote_exc).__name__}: {quote_exc}")
        try:
            trade_flow_snapshot = get_recent_public_trades(symbol)
        except Exception as trade_exc:
            trade_flow_snapshot = {"symbol": symbol, "trades": [], "server_time_ms": int(time.time() * 1000),
                                   "source": "BYBIT_PUBLIC_RECENT_TRADES",
                                   "error": f"{type(trade_exc).__name__}: {trade_exc}"}
            print(f"TRADE FLOW UNAVAILABLE | {symbol} | {trade_flow_snapshot['error']}")
        # Fetch all configured timeframe snapshots concurrently.
        # get_json() serializes request starts through its shared Bybit throttle.
        with ThreadPoolExecutor(max_workers=min(SCAN_CANDLE_WORKERS, len(ANALYSIS_TIMEFRAMES)),
                                thread_name_prefix=f"KRYPTOMAN-CANDLES-{symbol}") as candle_pool:
            candle_futures = {
                tf: candle_pool.submit(_get_scan_candles, symbol, tf)
                for tf in ANALYSIS_TIMEFRAMES
            }
        for timeframe in ANALYSIS_TIMEFRAMES:
            label = timeframe_label(timeframe)
            print(f"\nSCANNING {symbol} / {label}")
            try:
                candles = candle_futures[timeframe].result()
                interval = timeframe_seconds(timeframe)
                candle_validation = validate_candles(candles, timeframe_seconds=interval, max_age_seconds=interval * 2.5)
                if (getattr(candle_validation, "valid", False) is not True
                        or getattr(candle_validation, "fresh", None) is not True
                        or getattr(candle_validation, "ready_for_analysis", None) is not True):
                    raise RuntimeError("Candle validation/readiness failed: " + "; ".join(map(str, getattr(candle_validation, "errors", []) or [])) + "; " + "; ".join(map(str, getattr(candle_validation, "warnings", []) or [])))
                market_data = _build_native_market_data(candles[-1], symbol, timeframe)
                market_validation = validate_market_data(market_data, max_age_seconds=interval * 2.5)
                if (getattr(market_validation, "valid", False) is not True
                        or getattr(market_validation, "fresh", None) is not True
                        or getattr(market_validation, "ready_for_analysis", None) is not True):
                    raise RuntimeError("Market data validation/readiness failed: " + "; ".join(map(str, getattr(market_validation, "errors", []) or [])) + "; " + "; ".join(map(str, getattr(market_validation, "warnings", []) or [])))
                if timeframe == "D" and len(candles) < MIN_CANDLES_REQUIRED:
                    print(f"DAILY CONTEXT UNAVAILABLE | {symbol} | completed_candles={len(candles)} | required_for_EMA200={MIN_CANDLES_REQUIRED} | scanner_continues")
                    continue
                report = analyze_market(candles, symbol, timeframe)
                report["microstructure"] = microstructure_component.analyze_microstructure(
                    candles, trade_flow_snapshot.get("trades", []) if timeframe == "5" else [],
                    now_ms=trade_flow_snapshot.get("server_time_ms"),
                )
                report["microstructure"]["trade_flow"]["collector_error"] = trade_flow_snapshot.get("error")
                # Preserve the timestamp of the last fully closed and validated
                # candle. MTF temporal confirmation must use this exchange candle
                # timestamp, never wall-clock time or a live ticker timestamp.
                report["last_closed_candle_timestamp"] = int(candles[-1]["timestamp"])
                report["last_closed_candle"] = {
                    key: candles[-1].get(key)
                    for key in ("timestamp", "open", "high", "low", "close", "volume", "turnover")
                }
                report["indicator_close"] = report.get("price")
                quote_age = (
                    time.monotonic() - live_quote.get("_received_monotonic", 0.0)
                    if isinstance(live_quote, dict) else float("inf")
                )
                if isinstance(live_quote, dict) and 0.0 <= quote_age <= MAX_TICKER_AGE_SECONDS:
                    report["price"] = live_quote["last_price"]
                    report["live_mark_price"] = live_quote.get("mark_price")
                    report["live_bid"] = live_quote.get("bid")
                    report["live_ask"] = live_quote.get("ask")
                    report["live_spread_pct"] = live_quote.get("spread_pct")
                    report["spread_pct"] = live_quote.get("spread_pct")
                    report["live_price_server_timestamp_ms"] = live_quote.get("server_time_ms")
                    report["live_price_server_age_seconds"] = live_quote.get("server_age_seconds")
                    report["live_price_received_at"] = live_quote.get("received_at")
                    report["live_price_source"] = live_quote.get("source")
                    report["live_price_status"] = "FRESH_TICKER"
                    report["live_price_age_seconds"] = round(quote_age, 3)
                else:
                    # Fail closed: never present a completed higher-timeframe
                    # candle close as a current scalp entry reference.
                    report["price"] = None
                    report["live_price_status"] = "STALE_OR_UNAVAILABLE"
                    report["live_price_server_timestamp_ms"] = None
                    report["live_price_server_age_seconds"] = None
                    report["spread_pct"] = None
                    report["live_price_age_seconds"] = (
                        round(quote_age, 3) if math.isfinite(quote_age) else None
                    )
                    report.setdefault("warnings", []).append(
                        "Fresh Bybit ticker unavailable or expired before analysis; "
                        "scenario entry generation must fail closed"
                    )
                # Enforce the shared MODELS/ADAPTER contract on every live scan.
                # This is an additional boundary check; MAIN keeps ownership of
                # the existing analysis loop and final decision logic.
                adapter_snapshot = adapter_component.adapt_snapshot(
                    candles[-1], report,
                    max_age_seconds=max(1, int(interval * 2.5)),
                    strict_freshness=True,
                )
                adapter_validation = adapter_snapshot.get("validation")
                if (not isinstance(adapter_validation, validator_component.ValidationResult)
                        or adapter_validation.valid is not True
                        or adapter_validation.fresh is not True
                        or adapter_validation.ready_for_analysis is not True):
                    adapter_errors = list(getattr(adapter_validation, "errors", []) or [])
                    adapter_warnings = list(getattr(adapter_validation, "warnings", []) or [])
                    raise RuntimeError(
                        "ADAPTER contract/readiness failed: "
                        + "; ".join(adapter_errors + adapter_warnings)
                    )
                adapter_models = {
                    "market_data": adapter_snapshot["market_data"],
                    "technical_analysis": adapter_snapshot["technical_analysis"],
                }
                # Keep rich dataclass instances out of the public report/JSON
                # payload; publish only a deterministic, serializable summary.
                report["adapter_contract"] = {
                    "status": "VALIDATED",
                    "valid": True,
                    "fresh": True,
                    "ready_for_analysis": True,
                    "symbol": adapter_models["market_data"].symbol,
                    "timeframe": adapter_models["market_data"].timeframe,
                    "candle_timestamp": adapter_models["market_data"].timestamp,
                    "technical_timestamp": adapter_models["technical_analysis"].timestamp,
                    "indicator_fields_available": sum(
                        getattr(adapter_models["technical_analysis"], field, None) is not None
                        for field in ("ema20", "ema50", "ema200", "rsi", "macd", "macd_signal",
                                      "macd_histogram", "atr", "vwap", "adx", "supertrend",
                                      "stochastic_k", "stochastic_d", "bollinger_upper",
                                      "bollinger_middle", "bollinger_lower", "fibonacci", "volume_ratio")
                    ),
                    "warnings": list(getattr(adapter_validation, "warnings", []) or []),
                }
                orderbook_report = copy.deepcopy(orderbook_cycle_snapshot)
                report["orderbook_report"] = orderbook_report
                report["blockchain_report"] = copy.deepcopy(blockchain_report)
                report["cycle_id"] = cycle_id
                report["cycle_started_at"] = cycle_started_at
                _apply_decisions_preliminary(report, orderbook_report, blockchain_report,
                                             whale_report=whale_cycle_snapshot)
                ticker_context = _TICKER_MARKET_CONTEXT.get(symbol, {})
                report["funding_rate"] = ticker_context.get("funding_rate")
                report["open_interest"] = ticker_context.get("open_interest")
                report["open_interest_change_pct"] = ticker_context.get("open_interest_change_pct")
                report["long_short_ratio"] = ticker_context.get("long_short_ratio")
                report["derivatives_timestamp"] = ticker_context.get("timestamp")
                report["ticker_timestamp"] = ticker_context.get("ticker_timestamp")
                report["next_funding_time"] = ticker_context.get("next_funding_time")
                report["turnover24h"] = ticker_context.get("turnover24h")
                report["spread_pct"] = (report.get("live_spread_pct")
                                        if report.get("live_spread_pct") is not None
                                        else ticker_context.get("spread_pct"))
                report["contract_rules"] = _INSTRUMENT_DETAILS.get(symbol, {})
                derivatives_validation = validate_derivatives(ticker_context, max_age_seconds=600, strict_freshness=False)
                report["derivatives_report"] = {
                    "status": ticker_context.get("derivatives_status", "PARTIAL"),
                    "valid": derivatives_validation.valid,
                    "fresh": derivatives_validation.fresh,
                    "ready_for_analysis": derivatives_validation.ready_for_analysis,
                    "errors": list(derivatives_validation.errors),
                    "warnings": list(derivatives_validation.warnings),
                    "source": ticker_context.get("source", "BYBIT_PUBLIC_MARKET"),
                    "open_interest": ticker_context.get("open_interest"),
                    "open_interest_change_pct": ticker_context.get("open_interest_change_pct"),
                    "open_interest_change_interval_minutes": ticker_context.get("open_interest_change_interval_minutes"),
                    "open_interest_change_status": ticker_context.get("open_interest_change_status", "UNAVAILABLE"),
                    "liquidation_status": ticker_context.get("liquidation_status", "UNAVAILABLE"),
                    "funding_rate": ticker_context.get("funding_rate"),
                    "long_short_ratio": ticker_context.get("long_short_ratio"),
                }
                technical = _build_native_technical_snapshot(report)
                technical_contract_errors = _main_technical_contract_check(technical, symbol, timeframe, report)
                report["core_technical_contract_passed"] = not technical_contract_errors
                report["core_validation_passed"] = True
                candle_warnings = getattr(candle_validation, "warnings", []) or []
                market_warnings = getattr(market_validation, "warnings", []) or []
                report["technical_contract_warnings"] = []
                report["technical_contract_errors"] = technical_contract_errors
                report["core_warnings"] = unique_messages(list(candle_warnings) + list(market_warnings) + list(derivatives_validation.warnings) + list(ticker_context.get("derivatives_errors", [])))
                report["core_errors"] = technical_contract_errors
                report["warnings"] = unique_messages(list(report.get("warnings", [])) + report["core_warnings"])
                quality = evaluate_signal_quality(report)
                if technical_contract_errors:
                    quality["signal_approved"] = False
                    quality["signal_status"] = "REJECTED"
                    quality["signal_reasons"] = unique_messages(quality["signal_reasons"] + technical_contract_errors)
                    quality["signal_message"] = "Отклонено: ошибка внутреннего технического контракта MAIN."
                    quality["profitability_scenario"]["approved"] = False
                    quality["profitability_scenario"]["signal_approved"] = False
                    quality["profitability_scenario"]["scenario_status"] = "REJECTED"
                    quality["profitability_scenario"]["reasons"] = unique_messages(quality["profitability_scenario"].get("reasons", []) + technical_contract_errors)
                report.update(quality)
                scenario = report.get("profitability_scenario")
                if isinstance(scenario, dict) and scenario.get("scenario_created") is True:
                    scenario["risk_management"] = _risk_module_status(report, scenario)
                    if scenario["risk_management"].get("status") == "CRITICAL_MARKET_RISK":
                        scenario.setdefault("warnings", []).append("Критический рыночный риск: сценарий не проходит риск-фильтр.")
                _update_impulse_forecast_lifecycle(report)
                _save_market_memory(report)
                market_reports.append(report)
                print_report(report)
            except Exception as exc:
                message = f"{symbol} / {label}: {type(exc).__name__}: {exc}"
                failed_scans.append(message)
                print(f"SCAN FAILED: {message}")
    apply_multi_timeframe_alignment(market_reports)
    early_warning_summary = _emit_early_market_warnings(market_reports)
    if early_warning_summary.get("warnings_queued") or early_warning_summary.get("symbols_checked"):
        print("1m EARLY EVENT SCAN: "
              f"symbols_checked={early_warning_summary.get('symbols_checked')} | "
              f"warnings_queued={early_warning_summary.get('warnings_queued')} | warnings_logged={early_warning_summary.get('warnings_logged', 0)}")
    raw_timeframe_report_count = len(market_reports)
    market_reports = build_unified_symbol_reports(market_reports)
    for item in market_reports:
        apply_mtf_gate(item)
        _append_market_audit_record({
            "record_type": "UNIFIED_SYMBOL_RESULT",
            "observed_at": utc_now(),
            "symbol": item.get("symbol"),
            "report": item,
        })
    print(f"MARKET AUDIT FILE: {_MARKET_AUDIT_PATH}")
    print("\n" + "=" * 64 + "\nMARKET SCAN SUMMARY")
    primary_pair_failures = [
        failure for failure in failed_scans
        if re.search(r"/\s*(?:5m|15m|5|15)\s*:", failure, re.IGNORECASE)
    ]
    optional_context_failures = [
        failure for failure in failed_scans if failure not in primary_pair_failures
    ]
    print(f"Timeframe analyses: {raw_timeframe_report_count} | Unified coin reports: {len(market_reports)} | "
          f"Failed analyses: {len(failed_scans)} | Coverage: {'COMPLETE' if not failed_scans else 'PARTIAL'}")
    print("Coverage detail: "
          f"primary 5m/15m failures={len(primary_pair_failures)} | "
          f"optional context/timing failures={len(optional_context_failures)}")
    for failure in failed_scans: print(f"ERROR: {failure}")
    if not market_reports:
        print("No valid market reports."); return
    print("\nNEWS INTELLIGENCE")
    news_report = analyze_news_for_market()
    try:
        full_news_report = get_last_run_report()
        if isinstance(full_news_report, dict):
            news_report["collection_quality"] = full_news_report.get("quality", {})
            news_report["collection_counts"] = full_news_report.get("counts", {})
            news_report["source_status"] = full_news_report.get("source_status", {})
            news_report["memory_status"] = full_news_report.get("memory", {})
    except Exception as exc:
        news_report.setdefault("warnings", []).append(f"NEWS diagnostics unavailable: {type(exc).__name__}: {exc}")
    print(f"News status: {news_report.get('status')} | Articles: {news_report.get('articles_count')} | {news_report.get('summary')}")
    for report in market_reports:
        symbol_news = build_symbol_news_report(news_report, report["symbol"])
        report["news_context"] = symbol_news
        report["news_snapshot"] = {
            "cache_status": news_report.get("cache_status"),
            "cache_age_seconds": news_report.get("cache_age_seconds"),
            "collected_at": news_report.get("collected_at"),
        }
        report["component_consensus"] = build_component_consensus(report, symbol_news)
        apply_component_consensus_gate(report)
        # Rebuild scenario levels/approval using the final aggregated direction,
        # rather than retaining a scenario calculated from preliminary-only data.
        rebuilt_quality = evaluate_signal_quality(report)
        report.update(rebuilt_quality)
        # Reattach the fail-closed RISK result to the rebuilt final-direction
        # scenario; rebuilding quality must never silently drop this gate.
        final_scenario = report.get("profitability_scenario")
        if isinstance(final_scenario, dict) and final_scenario.get("scenario_created") is True:
            final_scenario["risk_management"] = _risk_module_status(report, final_scenario)
            if final_scenario["risk_management"].get("status") == "CRITICAL_MARKET_RISK":
                final_scenario.setdefault("warnings", []).append("Критический рыночный риск: сценарий не проходит риск-фильтр.")
        apply_orderbook_gate(report)
        _update_existing_scenarios(report)
        try:
            print("\n" + build_python_analysis_report(report, symbol_news))
        except Exception as exc:
            report["critic_available"] = False; report["final_status"] = "REPORT_ERROR"; report["final_approved"] = False
            report.setdefault("signal_warnings", []).append(f"Report error: {type(exc).__name__}: {exc}")
            continue
        try:
            validation = validate_python_analysis(report)
            report.update(validation)
            scenario = report.get("profitability_scenario")
            risk_gate = scenario.get("risk_management") if isinstance(scenario, dict) else None
            if report.get("final_approved") is True and (not isinstance(risk_gate, dict) or risk_gate.get("approved") is not True):
                report["final_approved"] = False
                report["final_status"] = "RISK_MARKET_ASSESSMENT_REQUIRED" if isinstance(risk_gate, dict) and risk_gate.get("status") == "INSUFFICIENT_MARKET_DATA" else "RISK_MARKET_ASSESSMENT_REJECTED"
                report.setdefault("critic_warnings", []).append("RISK market assessment did not pass; refresh market data and review the risk factors.")
            _enforce_final_decision_consistency(report)
            print(f"Validation: {report['final_status']} | Final approval: {report['final_approved']}")
            for error in report.get("critic_errors", []): print(f"CRITICAL: {error}")
            for warning in report.get("critic_warnings", []): print(f"WARNING: {warning}")
        except Exception as exc:
            report["critic_available"] = False; report["final_status"] = "VALIDATION_ERROR"; report["final_approved"] = False
            report.setdefault("signal_warnings", []).append(f"Validation error: {type(exc).__name__}: {exc}")
    telegram_queue_attempts = 0
    telegram_queue_rejections = 0
    for report in market_reports:
        delivery_outcome = _record_scenario(report)
        if delivery_outcome == "QUEUED":
            telegram_queue_attempts += 1
        elif delivery_outcome in ("QUEUE_REJECTED", "ENQUEUE_ERROR"):
            telegram_queue_rejections += 1
    initial = sum(r.get("quality_gate_approved", r.get("signal_approved")) is True for r in market_reports)
    final = sum(r.get("final_approved") is True for r in market_reports)
    rejected = sum(r.get("signal_approved") is not True for r in market_reports)
    val_errors = sum(r.get("critic_available") is False or bool(r.get("critic_errors")) for r in market_reports)
    telegram_eligible = 0
    for item in market_reports:
        scenario = item.get("profitability_scenario")
        if not isinstance(scenario, dict):
            continue
        if (item.get("signal_approved") is True and item.get("final_approved") is True
                and item.get("signal_status") == "CANDIDATE"
                and item.get("critic_available") is True
                and item.get("financial_scenario_valid") is True
                and item.get("final_status") in ("APPROVED", "APPROVED_WITH_WARNINGS")
                and scenario.get("scenario_created") is True
                and scenario.get("approved") is True
                and scenario.get("signal_approved") is True
                and scenario.get("scenario_status") == "APPROVED"):
            telegram_eligible += 1
    print("\n" + "=" * 64 + "\nKRYPTOMAN AI — FINAL SCAN SUMMARY")
    print(f"Successful analyses: {len(market_reports)} | Failed analyses: {len(failed_scans)}")
    print(f"Initial candidates: {initial} | Pre-entry approved: {final} | Initially rejected: {rejected} | Validation errors: {val_errors}")
    print(f"PRE-ENTRY TELEGRAM CANDIDATES: eligible={telegram_eligible} | not_eligible={len(market_reports) - telegram_eligible}")
    print(f"TELEGRAM DELIVERY QUEUE: accepted={telegram_queue_attempts} | rejected={telegram_queue_rejections}")
    if telegram_eligible == 0:
        print("TELEGRAM: no pre-entry scenario passed the initial approval checks. Any pre-entry approval still requires confirmed 1m pullback and the fresh unconditional final market gate before a LONG/SHORT card can be queued.")
    print("LIVE ORDERS: DISABLED | DEMO ORDERS: DISABLED | AUTO EXECUTION: NOT IMPLEMENTED")
    print("SIGNAL SCANNER: independent of any user-confirmed position; a signal never implies an opened position.")


def run_market_scan() -> None:
    """Track scanner lifecycle accurately while preserving the scan implementation."""
    global _MARKET_SCAN_ACTIVE, _MARKET_SCAN_LAST_START, _MARKET_SCAN_LAST_FINISH, _MARKET_SCAN_LAST_ERROR
    with _MARKET_SCAN_LOCK:
        if _MARKET_SCAN_ACTIVE:
            print("MARKET SCANNER: overlapping scan prevented")
            return
        _MARKET_SCAN_ACTIVE = True
        _MARKET_SCAN_LAST_START = utc_now()
        _MARKET_SCAN_LAST_ERROR = None
    try:
        expiry_result = _expire_stale_scenarios()
        if expiry_result.get("expired"):
            print(f"SCENARIO EXPIRY: expired={expiry_result['expired']} | notifications_queued={expiry_result['notifications_queued']}")
        _run_market_scan_impl()
    except Exception as exc:
        with _MARKET_SCAN_LOCK:
            _MARKET_SCAN_LAST_ERROR = f"{type(exc).__name__}: {exc}"
        raise
    finally:
        with _MARKET_SCAN_LOCK:
            _MARKET_SCAN_ACTIVE = False
            _MARKET_SCAN_LAST_FINISH = utc_now()


def _shutdown_telegram_after_position_monitor(*, timeout: float = 10.0) -> dict:
    """Stop Telegram with a hard deadline after requesting producer shutdown.

    The Telegram module keeps its notification queue durable in SQLite. If its
    bounded shutdown cannot drain every worker, it reports that fact and queued
    work remains recoverable on the next start; MAIN never waits indefinitely.
    """
    _TELEGRAM_SHUTDOWN_REQUESTED.set()
    # Wait briefly for a queue submission that began before shutdown was requested.
    # The monitor checks the event under the same lock, so later submissions are blocked.
    submit_lock_acquired = _POSITION_MONITOR_ALERT_SUBMIT_LOCK.acquire(timeout=5.0)
    if submit_lock_acquired:
        _POSITION_MONITOR_ALERT_SUBMIT_LOCK.release()
    else:
        print(
            "POSITION ALERT shutdown warning: a queue submission did not release its "
            "lock within 5s; Telegram shutdown remains bounded and durable queue "
            "recovery is enabled"
        )
    monitor = _POSITION_MONITOR_THREAD
    if monitor is not None and monitor.is_alive() and monitor is not threading.current_thread():
        print(
            "POSITION MONITOR shutdown warning: worker is still finishing an in-flight "
            "request; Telegram shutdown is bounded and durable queued notifications "
            "will be recovered on the next start"
        )
    try:
        telegram_shutdown = telegram_component.shutdown(timeout=max(0.1, min(30.0, float(timeout))))
        if not isinstance(telegram_shutdown, dict):
            print(f"TELEGRAM shutdown warning: unexpected result: {telegram_shutdown!r}")
            return {"stopped": False, "durable_queue_preserved": None, "result": telegram_shutdown}
        if telegram_shutdown.get("stopped") is not True:
            print(
                "TELEGRAM shutdown warning: one or more workers remain active; "
                f"durable_queue_preserved={telegram_shutdown.get('durable_queue_preserved')}; "
                f"details={telegram_shutdown}"
            )
        return telegram_shutdown
    except Exception as exc:
        print(f"TELEGRAM shutdown warning: {type(exc).__name__}: {exc}")
        return {"stopped": False, "error": f"{type(exc).__name__}: {exc}"}


def _memory_sync_once() -> dict[str, Any]:
    """Run one bounded local-queue -> Supabase sync attempt without blocking scans."""
    sync_function = getattr(memory_component, "sync_pending", None)
    health_function = getattr(memory_component, "memory_health", None)
    if not callable(sync_function):
        return {"status": "UNAVAILABLE", "reason": "memory.sync_pending API missing"}
    health: dict[str, Any] = {}
    if callable(health_function):
        try:
            candidate = health_function()
            if isinstance(candidate, dict):
                health = candidate
        except Exception as exc:
            return {"status": "HEALTH_ERROR", "error": f"{type(exc).__name__}: {exc}"}
    if not health.get("supabase_configured", bool((os.getenv("KRYPTOMAN_SUPABASE_DB_URL") or "").strip())):
        return {"status": "LOCAL_ONLY", "attempted": 0, "synced": 0, "failed": 0,
                "reason": "KRYPTOMAN_SUPABASE_DB_URL not configured"}
    if health.get("psycopg_available") is False:
        return {"status": "DRIVER_UNAVAILABLE", "attempted": 0, "synced": 0, "failed": 0,
                "reason": "psycopg driver unavailable"}
    try:
        result = sync_function(limit=MEMORY_SYNC_BATCH_LIMIT)
        if not isinstance(result, dict):
            return {"status": "INVALID_RESULT", "result_type": type(result).__name__}
        status = "OK" if int(result.get("failed", 0) or 0) == 0 else "RETRY_PENDING"
        return {"status": status, **result}
    except Exception as exc:
        return {"status": "ERROR", "error": f"{type(exc).__name__}: {exc}"}


def _memory_sync_worker() -> None:
    """Retry durable Supabase sync work periodically; never place it on the scan path."""
    global _MEMORY_SYNC_LAST_REPORT
    while not _MEMORY_SYNC_STOP.is_set():
        with _MEMORY_SYNC_LOCK:
            report = _memory_sync_once()
            _MEMORY_SYNC_LAST_REPORT = dict(report)
        if report.get("status") not in ("OK", "LOCAL_ONLY"):
            print(f"MEMORY Supabase sync: {report}")
        elif report.get("status") == "OK" and (report.get("attempted") or report.get("synced")):
            print(f"MEMORY Supabase sync: attempted={report.get('attempted', 0)} "
                  f"synced={report.get('synced', 0)} failed={report.get('failed', 0)}")
        _MEMORY_SYNC_STOP.wait(MEMORY_SYNC_INTERVAL_SECONDS)


def _start_memory_sync_worker() -> dict[str, Any]:
    global _MEMORY_SYNC_THREAD, _MEMORY_SYNC_LAST_REPORT
    if not (os.getenv("KRYPTOMAN_SUPABASE_DB_URL") or "").strip():
        _MEMORY_SYNC_LAST_REPORT = {
            "status": "LOCAL_ONLY", "reason": "KRYPTOMAN_SUPABASE_DB_URL not configured",
            "local_memory_available": True,
        }
        return {"started": False, "reason": "Supabase not configured; local SQLite remains active"}
    if not callable(getattr(memory_component, "sync_pending", None)):
        _MEMORY_SYNC_LAST_REPORT = {"status": "UNAVAILABLE", "reason": "memory.sync_pending API missing"}
        return {"started": False, "reason": "memory.sync_pending API missing"}
    if _MEMORY_SYNC_THREAD is not None and _MEMORY_SYNC_THREAD.is_alive():
        return {"started": True, "reason": "already_running"}
    _MEMORY_SYNC_STOP.clear()
    _MEMORY_SYNC_THREAD = threading.Thread(
        target=_memory_sync_worker, name="KRYPTOMAN-MEMORY-SUPABASE-SYNC", daemon=True
    )
    _MEMORY_SYNC_THREAD.start()
    return {"started": True, "reason": "periodic durable queue sync active",
            "interval_seconds": MEMORY_SYNC_INTERVAL_SECONDS,
            "batch_limit": MEMORY_SYNC_BATCH_LIMIT}


def _stop_memory_sync_worker(timeout: float = 5.0) -> dict[str, Any]:
    _MEMORY_SYNC_STOP.set()
    worker = _MEMORY_SYNC_THREAD
    if worker is not None and worker.is_alive() and worker is not threading.current_thread():
        worker.join(timeout=max(0.1, min(10.0, float(timeout))))
    return {"stopped": worker is None or not worker.is_alive(),
            "last_report": dict(_MEMORY_SYNC_LAST_REPORT)}


def shutdown_components() -> None:
    """Request worker stops, wait only within bounded budgets, and persist state."""
    _POSITION_MONITOR_STOP.set()
    _EMERGENCY_RISK_STOP.set()
    _WHALE_STOP.set()
    _TELEGRAM_SHUTDOWN_REQUESTED.set()
    memory_sync_shutdown = _stop_memory_sync_worker(timeout=5.0)
    if memory_sync_shutdown.get("stopped") is not True:
        print("MEMORY sync shutdown warning: worker is still finishing a bounded sync operation")

    emergency_monitor = _EMERGENCY_RISK_THREAD
    if emergency_monitor is not None and emergency_monitor.is_alive() and emergency_monitor is not threading.current_thread():
        emergency_monitor.join(timeout=min(15.0, max(2.0, float(HTTP_TIMEOUT_SECONDS) + 2.0)))
        if emergency_monitor.is_alive():
            print("EMERGENCY RISK MONITOR shutdown warning: in-flight public ticker request remains bounded; no new checks will start.")

    monitor = _POSITION_MONITOR_THREAD
    if monitor is not None and monitor.is_alive() and monitor is not threading.current_thread():
        try:
            # _position_monitor_once checks the stop event between positions.
            # It can finish at most one in-flight Bybit request (retries=1 means
            # two attempts), plus its retry/rate-limit delay and local bookkeeping.
            request_attempts = 2
            retry_budget = sum(
                HTTP_RETRY_DELAY_SECONDS * (attempt + 1)
                for attempt in range(request_attempts - 1)
            )
            monitor_join_timeout = min(
                75.0,
                max(
                    5.0,
                    float(HTTP_TIMEOUT_SECONDS) * request_attempts
                    + float(retry_budget)
                    + float(HTTP_MIN_INTERVAL_SECONDS)
                    + 10.0,
                ),
            )
            monitor.join(timeout=monitor_join_timeout)
            if monitor.is_alive():
                print(
                    "POSITION MONITOR shutdown warning: bounded wait expired after "
                    f"{monitor_join_timeout:.1f}s; no new position checks will start. "
                    "The daemon worker cannot block process exit; any not-yet-queued "
                    "threshold event will be re-evaluated from persisted open positions "
                    "on the next start."
                )
        except Exception as exc:
            print(f"POSITION MONITOR shutdown warning: {type(exc).__name__}: {exc}")

    # Do not wait forever for the producer. The Telegram queue is durable, and
    # Telegram's own shutdown reports whether its workers actually stopped.
    _shutdown_telegram_after_position_monitor(timeout=10.0)

    try:
        with _ORDERBOOK_LOCK:
            engine = _ORDERBOOK_ENGINE
            orderbook_thread = _ORDERBOOK_THREAD
        if engine is not None:
            engine.stop()
        if orderbook_thread is not None and orderbook_thread.is_alive():
            orderbook_thread.join(timeout=10.0)
    except Exception as exc:
        print(f"ORDERBOOK shutdown warning: {type(exc).__name__}: {exc}")
    try:
        if _WHALE_THREAD is not None and _WHALE_THREAD.is_alive():
            _WHALE_THREAD.join(timeout=10.0)
    except Exception as exc:
        print(f"WHALES worker shutdown warning: {type(exc).__name__}: {exc}")
    if BLOCKCHAIN_AUTOSTART:
        try:
            # Stop the event source only after the WHALES worker has been asked to exit.
            blockchain_stop = blockchain_component.stop_blockchain_collector(timeout=10.0)
            if isinstance(blockchain_stop, dict) and blockchain_stop.get("status") != "STOPPED":
                print(
                    "BLOCKCHAIN shutdown warning: collector has not fully stopped "
                    f"within the 10-second wait ({blockchain_stop.get('status')}). "
                    "It will stop after the current bounded RPC returns."
                )
        except Exception as exc:
            print(f"BLOCKCHAIN shutdown warning: {type(exc).__name__}: {exc}")
    try:
        whales_component.close_whale_tracker()
    except Exception as exc:
        print(f"WHALES shutdown warning: {type(exc).__name__}: {exc}")
    try:
        close_news_transport = getattr(news_component, "close_http_collector", None)
        if callable(close_news_transport):
            close_news_transport()
    except Exception as exc:
        print(f"NEWS shutdown warning: {type(exc).__name__}: {exc}")
    try:
        _save_runtime_state()
    except Exception as exc:
        print(f"RUNTIME STATE shutdown warning: {type(exc).__name__}: {exc}")


def replay_pending_position_confirmation_buttons() -> dict:
    """Recover the tiny crash window between signal delivery and keyboard enqueue."""
    state = _load_runtime_state()
    with RUNTIME_STATE_LOCK:
        scenarios = [(str(sid), copy.deepcopy(item)) for sid, item in state["scenarios"].items()
                     if isinstance(item, dict)
                     and item.get("lifecycle_status") in ("WAITING_FOR_ENTRY", "ENTRY_ZONE_ACTIVE")
                     and item.get("signal_approved") is True and item.get("final_approved") is True]
    queued = 0
    skipped = 0
    already_attached = 0
    legacy_missing_markup = 0
    not_sent = 0
    for scenario_id, snapshot in scenarios:
        signal_key = f"scenario:{scenario_id}"
        try:
            status = telegram_component.get_notification_delivery_status(signal_key)
            if status.get("status") != "SENT":
                skipped += 1
                not_sent += 1
                continue
            # New signal cards enqueue text and keyboard atomically. A SENT
            # card with markup already attached needs no recovery; a legacy
            # SENT card without markup is deliberately skipped because a
            # detached button cannot be safely correlated with its message.
            if status.get("has_reply_markup") is True:
                already_attached += 1
                continue
            skipped += 1
            legacy_missing_markup += 1
        except Exception as exc:
            skipped += 1
            not_sent += 1
            print(f"TELEGRAM confirmation-button recovery warning {scenario_id}: {type(exc).__name__}: {exc}")
    return {
        "queued": queued, "skipped": skipped, "checked": len(scenarios),
        "already_attached": already_attached,
        "legacy_missing_markup": legacy_missing_markup,
        "not_sent": not_sent,
    }


# ------------------------------ CONTINUOUS MONITORING ------------------------------
def _validate_telegram_startup_readiness(delivery_status: dict, command_status: dict) -> None:
    """Refuse to run a scanner whose Telegram delivery or control path is unavailable."""
    failures = []
    for label, status in (
        ("delivery worker", delivery_status),
        ("command listener", command_status),
    ):
        if not isinstance(status, dict) or status.get("started") is not True:
            reason = status.get("reason") if isinstance(status, dict) else "missing startup status"
            failures.append(f"{label}: {reason or 'not started'}")
    if failures:
        raise RuntimeError(
            "Telegram startup incomplete; market scanner was NOT started: "
            + "; ".join(failures)
        )



def _submit_telegram_startup_receipt(delivery_status: dict, command_status: dict) -> None:
    """Queue the startup receipt only after both Telegram services are confirmed ready."""
    _validate_telegram_startup_readiness(delivery_status, command_status)
    try:
        startup_key = f"system:startup:{uuid.uuid4().hex}"
        startup_delivery = telegram_component.send_system_event(
            "RECOVERY_NOTICE",
            {
                "component": "TELEGRAM DELIVERY",
                "title": "KRYPTOMAN Telegram delivery-path check",
                "details": "Сканер запущен. Это проверочное системное сообщение, не торговый сигнал. Торговые уведомления отправляются только после полного финального одобрения.",
                "event_id": startup_key,
                "occurred_at": utc_now(),
            },
            dedupe_key=startup_key, asynchronous=True,
        )
        _track_telegram_delivery(startup_key, startup_delivery, "startup delivery check")
        print("TELEGRAM STARTUP CHECK: submitted to durable delivery queue")
    except Exception as startup_exc:
        print(f"TELEGRAM STARTUP CHECK FAILED: {type(startup_exc).__name__}: {startup_exc}")

def main() -> None:
    # Diagnose missing configuration before attempting the live Telegram check.
    # Never print token/chat values: only report whether each setting is present.
    telegram_status = telegram_component.get_status()
    if not telegram_status.get("configured"):
        env_path = Path(__file__).resolve().with_name(".env")
        print("TELEGRAM CONFIGURATION ERROR: required KRYPTOMAN credentials are missing.")
        print(f"Expected local .env file: {env_path}")
        print(f".env file exists: {'YES' if env_path.is_file() else 'NO'}")
        print("KRYPTOMAN_TELEGRAM_BOT_TOKEN: "
              + ("PRESENT" if telegram_status.get("token_present") else "MISSING"))
        print("KRYPTOMAN_TELEGRAM_CHAT_ID: "
              + ("PRESENT" if telegram_status.get("chat_id_present") else "MISSING"))
        print("Add the two exact variable names to the process environment or this .env file.")
        print("Never paste credential values into chat or commit .env to Git.")
        raise SystemExit(2)

    # Refuse to scan unless the configured token is the dedicated KRYPTOMAN bot
    # and its destination is the configured private owner chat.
    telegram_identity = telegram_component.verify_identity("KRYPTOMAN_AI_bot")
    print("TELEGRAM IDENTITY VERIFIED: @" + str(telegram_identity.get("bot_username")) + " -> private owner chat")
    _load_runtime_state()
    _TELEGRAM_SHUTDOWN_REQUESTED.clear()
    _MEMORY_SYNC_STOP.clear()
    try:
        memory_sync_start = _start_memory_sync_worker()
        if memory_sync_start.get("started"):
            print("MEMORY: Supabase synchronization worker active "
                  f"(every {memory_sync_start.get('interval_seconds')}s, "
                  f"batch={memory_sync_start.get('batch_limit')})")
        else:
            print(f"MEMORY: {memory_sync_start.get('reason')}")
        # Start Telegram's durable delivery worker before the position monitor can
        # produce alerts. This avoids a startup race where the first position event
        # is submitted before the delivery service is ready.
        try:
            telegram_delivery_start = telegram_component.start_delivery_worker()
        except Exception as exc:
            telegram_delivery_start = {"started": False, "reason": f"{type(exc).__name__}: {exc}"}
            try:
                recovery = replay_pending_operational_events()
                if recovery.get("replayed") or recovery.get("skipped"):
                    print(f"TELEGRAM event recovery: replayed={recovery['replayed']} skipped={recovery['skipped']}")
            except Exception as exc:
                print(f"TELEGRAM event recovery warning: {type(exc).__name__}: {exc}")
            try:
                button_recovery = replay_pending_position_confirmation_buttons()
                if button_recovery.get("checked"):
                    print(
                        "TELEGRAM confirmation-button recovery: "
                        f"queued={button_recovery['queued']} skipped={button_recovery['skipped']} "
                        f"already_attached={button_recovery.get('already_attached', 0)} "
                        f"legacy_missing_markup={button_recovery.get('legacy_missing_markup', 0)} "
                        f"not_sent={button_recovery.get('not_sent', 0)}"
                    )
            except Exception as exc:
                print(f"TELEGRAM confirmation-button recovery warning: {type(exc).__name__}: {exc}")
        try:
            telegram_component.register_position_confirmation_handler(
                confirm_scenario_entry, validator=validate_scenario_entry_confirmation)
            telegram_component.register_position_close_handler(close_confirmed_position)
            telegram_component.register_position_monitor_stop_handler(stop_position_monitoring)
            telegram_component.register_position_monitor_resume_handler(resume_position_monitoring)
            telegram_start = telegram_component.start_command_listener(status_provider=get_system_health)
        except Exception as exc:
            telegram_start = {"started": False, "reason": f"{type(exc).__name__}: {exc}"}
        # A scanner without an active delivery worker or command listener is a
        # half-working bot: it could analyze silently and the owner could not
        # operate confirmation/monitor controls. Fail startup instead.
        _validate_telegram_startup_readiness(telegram_delivery_start, telegram_start)
        _TELEGRAM_STARTUP_STATUS["delivery_worker"] = dict(telegram_delivery_start)
        _TELEGRAM_STARTUP_STATUS["command_listener"] = dict(telegram_start)
        # Only announce startup after BOTH Telegram services passed the readiness gate.
        try:
            startup_key = f"system:startup:{uuid.uuid4().hex}"
            startup_delivery = telegram_component.send_system_event(
                "RECOVERY_NOTICE",
                {
                    "component": "TELEGRAM DELIVERY",
                    "title": "KRYPTOMAN Telegram delivery-path check",
                    "details": "Сканер запущен. Это проверочное системное сообщение, не торговый сигнал. Торговые уведомления отправляются только после полного финального одобрения.",
                    "event_id": startup_key,
                    "occurred_at": utc_now(),
                },
                dedupe_key=startup_key, asynchronous=True,
            )
            _track_telegram_delivery(startup_key, startup_delivery, "startup delivery check")
            print("TELEGRAM STARTUP CHECK: submitted to durable delivery queue")
        except Exception as startup_exc:
            print(f"TELEGRAM STARTUP CHECK FAILED: {type(startup_exc).__name__}: {startup_exc}")
        ensure_position_monitor()
        ensure_emergency_risk_monitor()
        try:
            monitor_panels = _publish_active_position_monitor_panels()
            if monitor_panels.get("submitted"):
                print(f"POSITION MONITOR PANELS: submitted {monitor_panels['submitted']} active stop-control panel(s)")
        except Exception as panel_exc:
            print(f"POSITION MONITOR PANEL STARTUP WARNING: {type(panel_exc).__name__}: {panel_exc}")
        print(f"{APP_NAME} v{VERSION}: continuous monitoring started.")
        print(
            "TELEGRAM: "
            f"delivery worker={'active' if telegram_delivery_start.get('started') else 'inactive'} "
            f"({telegram_delivery_start.get('reason', 'ok')}); "
            f"command listener={'active' if telegram_start.get('started') else 'inactive'} "
            f"({telegram_start.get('reason', 'ok')})"
        )
        print("Python-only | Bybit public market data only | no account/wallet access | no amount sizing | no leverage recommendation | NEWS + DECISIONS + RISK + MEMORY + WHALES + ORDERBOOK SECONDARY CONTEXT + OPTIONAL BLOCKCHAIN (OFF BY DEFAULT) + FIBONACCI + TELEGRAM ALERTS")
        print("No LLM/Ollama | No automatic trading | Position monitor requires explicit user confirmation")
        consecutive_failures = 0
        while True:
            started = time.monotonic()
            failed = False
            try:
                run_market_scan()
            except KeyboardInterrupt:
                print("\nKRYPTOMAN AI monitoring stopped.")
                break
            except Exception as exc:
                failed = True
                consecutive_failures += 1
                print(f"\nMARKET SCAN ERROR: {type(exc).__name__}: {exc}")
            if not failed:
                consecutive_failures = 0
            elapsed = time.monotonic() - started
            if failed:
                backoff = min(300.0, float(MIN_SCAN_PAUSE_SECONDS) * (2 ** min(consecutive_failures - 1, 6)))
                wait = max(MIN_SCAN_PAUSE_SECONDS, backoff - elapsed)
            else:
                wait = max(MIN_SCAN_PAUSE_SECONDS, REFRESH_SECONDS - elapsed)
            print(f"\nScan duration: {elapsed:.1f}s. Next scan in {wait:.1f}s.")
            try:
                time.sleep(wait)
            except KeyboardInterrupt:
                print("\nKRYPTOMAN AI monitoring stopped.")
                break
    finally:
        # One cleanup path covers normal loop exit and every Python-level failure.
        shutdown_components()

if __name__ == "__main__":
    main()