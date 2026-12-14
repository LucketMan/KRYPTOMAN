"""KRYPTONITE AI — ORDERBOOK.PY
Version: 2.1.5
Reliability corrections: reject changed standard/RPI snapshots when the channel update ID is unchanged.
Bybit USDT perpetual public order-book, liquidity and microstructure analysis.
Python-only; no LLM, API keys, account access or order placement.

`valid` means the module can provide a currently usable book payload; `book_valid`
means the local book structure is synchronized and non-crossed. `analysis_ready`
means requested-depth analysis has passed freshness, history and trade-data gates.
Top-of-book-only output is explicitly not full-depth liquidity analysis.

Stop-hunt, absorption, sweep and spoofing outputs are probabilistic heuristics.
Public L2 data cannot prove trader intent, hidden stops, or whether a removed
limit order was cancelled versus executed.

Dependency: pip install 'websockets>=15.0.0' (psutil optional; current RSS via Linux /proc, macOS Mach, Windows working set)
"""
from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
import copy
from decimal import Decimal, InvalidOperation
from array import array as FloatArray
import inspect
import ipaddress
import socket
import http.client
import ssl
import threading
from functools import wraps
from bisect import bisect_left, bisect_right
import json
import logging
import math
import os
import random
import re
import sys
import time
import urllib.parse
import urllib.request
from collections import deque
from dataclasses import dataclass, field
from typing import Any, Optional

VERSION = "2.1.5"
BYBIT_REST_URL = "https://api.bybit.com"
BYBIT_WS_URL = "wss://stream.bybit.com/v5/public/linear"
CATEGORY = "linear"
SUPPORTED_DEPTHS = {1, 50, 200, 1000}
DEFAULT_DEPTH = 50
REST_TIMEOUT = 12
MAX_REST_RESPONSE_BYTES = 5_000_000
STALE_AFTER_SECONDS = 10.0
TRADE_STALE_AFTER_SECONDS = 10.0
# A quiet L2 channel cannot be proven live by a shared socket heartbeat.
# After this interval the book is treated as unverified and signals fail closed.
BOOK_CHANNEL_UNVERIFIED_AFTER_SECONDS = 45.0
MAX_EVENT_AGE_SECONDS = 120.0
MAX_FUTURE_EVENT_SECONDS = 10.0
HISTORY_SECONDS = 180
MIN_HISTORY_SAMPLE_INTERVAL = 0.20
BOOK_HISTORY_READY_COVERAGE_SECONDS = 4.0
MIN_BOOK_HISTORY_SAMPLES = math.ceil(BOOK_HISTORY_READY_COVERAGE_SECONDS / MIN_HISTORY_SAMPLE_INTERVAL) + 1
MAX_CALLBACK_QUEUE = 500
MAX_TRADES_PER_MESSAGE = 1024  # Bybit publicTrade documented maximum per message.
DEFAULT_HISTORY_MEMORY_MB = 128.0
MAX_TRACKED_WALLS_PER_SIDE = 100
MEMORY_BASE_OVERHEAD_BYTES = 32768
BOOK_SAMPLE_OVERHEAD_BYTES = 4096
TRADE_ITEM_ESTIMATE_BYTES = 768
WALL_ITEM_ESTIMATE_BYTES = 768
EVENT_ITEM_ESTIMATE_BYTES = 1536
RPI_BOOK_ESTIMATE_BYTES = 2 * 50 * 256  # two sides, 50 levels, conservative dict/value overhead
RPI_DELTA_BUFFER_MAX_BYTES = 512 * 1024  # serialized JSON bytes, hard per-symbol cap
RPI_DELTA_BUFFER_MEMORY_ESTIMATE_BYTES = RPI_DELTA_BUFFER_MAX_BYTES * 4  # Python object/deepcopy overhead
SUBSCRIPTION_TIMEOUT = 15.0
logger = logging.getLogger("KRYPTONITE.ORDERBOOK")


def _state_locked(method):
    """Serialize access to shared engine state; the lock is re-entrant."""
    @wraps(method)
    def wrapper(self, *args, **kwargs):
        lock = getattr(self, "_state_lock", None)
        if lock is None:
            return method(self, *args, **kwargs)
        with lock:
            return method(self, *args, **kwargs)
    return wrapper


# ---------------------------------------------------------------------------
# WebSocket dependency and pinned multi-address connection helpers
# ---------------------------------------------------------------------------
def _websockets_version_tuple(version):
    """Parse stable websockets X.Y or X.Y.Z versions; reject prereleases and dev builds."""
    match = re.fullmatch(r"(\d+)\.(\d+)(?:\.(\d+))?(?:\+[A-Za-z0-9.-]+)?", str(version or "").strip())
    if not match:
        return None
    return tuple(int(part or 0) for part in match.groups())


def _require_supported_websockets(websockets_module):
    version = _websockets_version_tuple(getattr(websockets_module, "__version__", None))
    if version is None or version < (15, 0, 0):
        raise RuntimeError(
            "ORDERBOOK 2.1.0 requires websockets >= 15.0.0; "
            "install or upgrade with: pip install 'websockets>=15.0.0'"
        )


@asynccontextmanager
async def _pinned_websocket_connection(websockets_module, url, addresses, kwargs):
    """Try each DNS-validated IP, but yield only after a successful handshake.

    The URL hostname remains authoritative for TLS SNI and HTTP Host. Only the
    TCP destination is pinned to an address already checked by _resolve_public_host.
    Errors raised by the caller after the connection is yielded are never retried
    against another IP.
    """
    last_error = None

    # Redirect handling belongs to the connect() manager, not ClientConnection.
    # Override it here so every 3xx response is returned as the original error
    # and cannot cause a second handshake to another URI.
    base_connect = getattr(websockets_module, "connect", None)
    if base_connect is None or not isinstance(base_connect, type):
        raise RuntimeError("Unsupported websockets API: connect manager class is unavailable")
    if not callable(getattr(base_connect, "process_redirect", None)):
        raise RuntimeError("Unsupported websockets API: redirect hook is unavailable")

    class _NoRedirectConnect(base_connect):
        def process_redirect(self, exc):
            return exc

    for address in addresses:
        connect_kwargs = dict(kwargs)
        connect_kwargs["host"] = address
        connector = _NoRedirectConnect(url, **connect_kwargs)
        try:
            websocket = await connector.__aenter__()
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            last_error = exc
            logger.warning("Bybit WS connection failed for validated IP %s: %s", address, exc)
            continue
        try:
            yield websocket
        except BaseException:
            exc_info = sys.exc_info()
            await connector.__aexit__(*exc_info)
            raise
        else:
            await connector.__aexit__(None, None, None)
        return
    if last_error is not None:
        raise last_error
    raise RuntimeError("DNS validation returned no usable Bybit WebSocket addresses")


# ---------------------------------------------------------------------------
# Numeric and parsing helpers
# ---------------------------------------------------------------------------
def number(value: Any, default=None):
    """Return a finite float; bool is deliberately not accepted as numeric data."""
    if value is None or isinstance(value, bool):
        return default
    try:
        result = float(value)
        return result if math.isfinite(result) else default
    except (TypeError, ValueError, OverflowError):
        return default


def integer(value: Any, default=None):
    """Parse an exact integer without routing identifiers through binary float."""
    if value is None or isinstance(value, bool):
        return default
    if isinstance(value, int):
        return value if abs(value) <= 2**64 - 1 else default
    # Float inputs above 2**53 may already have lost integer precision before
    # reaching us. Reject them rather than silently changing sequence IDs.
    if isinstance(value, float):
        if not math.isfinite(value) or not value.is_integer() or abs(value) > 2**53:
            return default
        return int(value)
    try:
        parsed = Decimal(str(value).strip())
        if (not parsed.is_finite() or parsed != parsed.to_integral_value()
                or parsed.adjusted() > 19 or abs(parsed) > Decimal(2**64 - 1)):
            return default
        return int(parsed)
    except (InvalidOperation, TypeError, ValueError, OverflowError):
        return default


def normalize_depth(value, default=DEFAULT_DEPTH):
    """Validate a Bybit order-book depth without silently coercing bad input."""
    if value is None:
        value = default
    parsed = integer(value)
    if parsed is None:
        raise ValueError(f"Order-book depth must be an integer; got {value!r}")
    if parsed not in SUPPORTED_DEPTHS:
        raise ValueError(f"Unsupported depth {parsed}; supported: {sorted(SUPPORTED_DEPTHS)}")
    return parsed


def finite_positive(value, default):
    result = number(value)
    return result if result is not None and result > 0 else default


def safe_ratio(a, b):
    a, b = number(a), number(b)
    if a is None or b is None or b == 0:
        return None
    result = a / b
    return result if math.isfinite(result) else None


def percentage_change(old, new):
    """Return a finite percentage; unrepresentable extremes fail closed to 0."""
    old, new = number(old), number(new)
    if old is None or new is None or old == 0:
        return 0.0
    try:
        result = (Decimal(str(new)) - Decimal(str(old))) / Decimal(str(old)) * Decimal(100)
        converted = float(result)
        return converted if math.isfinite(converted) else 0.0
    except (InvalidOperation, ZeroDivisionError, OverflowError, ValueError):
        return 0.0


def _finite_fsum(values):
    """Return a finite accurate sum, or None if it cannot be represented."""
    try:
        result = math.fsum(values)
        return result if math.isfinite(result) else None
    except (OverflowError, ValueError, TypeError):
        return None


def _finite_rpi_book(levels):
    """Validate per-level RPI components and all side aggregates."""
    try:
        non_rpi = _finite_fsum(pair[0] for pair in levels.values())
        rpi = _finite_fsum(pair[1] for pair in levels.values())
        combined = _finite_fsum((non_rpi, rpi)) if non_rpi is not None and rpi is not None else None
        return combined is not None and all(
            math.isfinite(pair[0] + pair[1]) for pair in levels.values()
        )
    except (TypeError, IndexError):
        return False


def clamp(value, low, high):
    value = number(value, low)
    return max(low, min(high, value))


def valid_symbol(symbol):
    if not isinstance(symbol, str):
        return None
    symbol = symbol.strip().upper()
    if (not symbol or len(symbol) <= 4 or len(symbol) > 30
            or not symbol.endswith("USDT") or not symbol.isalnum()):
        return None
    return symbol


def calculate_subscription_delta(expected_topics, desired_symbols, depth, enable_rpi=False):
    """Return the minimal Bybit public-WS topic delta for a desired symbol set.

    Topic membership, not ranking order, defines a subscription change.
    This pure helper keeps universe churn from forcing a shared socket restart.
    """
    if not isinstance(depth, int) or isinstance(depth, bool) or depth not in SUPPORTED_DEPTHS:
        raise ValueError("Unsupported orderbook depth for subscription delta")
    desired = {symbol for raw in (desired_symbols or []) if (symbol := valid_symbol(raw))}
    expected = {str(topic) for topic in (expected_topics or []) if isinstance(topic, str)}
    subscribed = {
        symbol for topic in expected
        if topic.startswith(f"orderbook.{depth}.")
        if (symbol := valid_symbol(topic.rsplit(".", 1)[-1]))
    }
    removed_symbols = sorted(subscribed - desired)
    added_symbols = sorted(desired - subscribed)
    removed_topics, added_core_topics, added_rpi_topics = [], [], []
    for symbol in removed_symbols:
        removed_topics.extend((f"orderbook.{depth}.{symbol}", f"publicTrade.{symbol}"))
        if enable_rpi:
            removed_topics.append(f"orderbook.rpi.{symbol}")
    for symbol in added_symbols:
        added_core_topics.extend((f"orderbook.{depth}.{symbol}", f"publicTrade.{symbol}"))
        if enable_rpi:
            added_rpi_topics.append(f"orderbook.rpi.{symbol}")
    return {"removed_symbols": removed_symbols, "added_symbols": added_symbols,
            "removed_topics": removed_topics, "added_core_topics": added_core_topics,
            "added_rpi_topics": added_rpi_topics}


def unique_list(items):
    return list(dict.fromkeys(items))


def _finite_book_notional(levels):
    """Return whether the aggregate price*size value is finite.

    math.fsum is used to reduce rounding error; OverflowError is treated as
    invalid input rather than allowing inf/nan into downstream analytics.
    """
    try:
        return math.isfinite(math.fsum(price * size for price, size in levels.items()))
    except (OverflowError, ValueError, TypeError):
        return False


def parse_levels(raw, strict=False):
    if not isinstance(raw, (list, tuple)):
        return None if strict else {}
    result = {}
    seen = set()
    for item in raw:
        if not isinstance(item, (list, tuple)) or len(item) != 2:
            if strict:
                return None
            continue
        price, size = number(item[0]), number(item[1])
        if price is None or size is None or price <= 0 or size < 0:
            if strict:
                return None
            continue
        if strict and price in seen:
            return None
        seen.add(price)
        if size > 0 and not math.isfinite(price * size):
            return None if strict else {}
        if size == 0:
            result.pop(price, None)
        else:
            result[price] = size
    if not _finite_book_notional(result):
        return None if strict else {}
    return result


def parse_delta_updates(raw):
    if not isinstance(raw, (list, tuple)):
        return None
    result = []
    seen = set()
    for item in raw:
        if not isinstance(item, (list, tuple)) or len(item) != 2:
            return None
        price, size = number(item[0]), number(item[1])
        if (price is None or size is None or price <= 0 or size < 0 or price in seen
                or (size > 0 and not math.isfinite(price * size))):
            return None
        seen.add(price)
        result.append((price, size))
    return result


def apply_updates_copy(book, updates):
    result = dict(book)
    for price, size in updates:
        if size == 0:
            result.pop(price, None)
        else:
            result[price] = size
    return result


def process_rss_bytes():
    """Return current resident-set size (RSS), never a historical peak.

    psutil is preferred. Platform fallbacks use current working-set/resident
    memory APIs. If a current measurement is unavailable, return None so the
    engine can fail closed instead of confusing peak RSS with current RSS.
    """
    try:
        import psutil
        return int(psutil.Process().memory_info().rss)
    except Exception:
        pass
    if sys.platform.startswith("linux"):
        try:
            with open("/proc/self/statm", "r", encoding="ascii") as handle:
                resident_pages = int(handle.read().split()[1])
            return resident_pages * int(os.sysconf("SC_PAGE_SIZE"))
        except Exception:
            pass
    if sys.platform == "darwin":
        try:
            import ctypes
            from ctypes import c_int, c_uint32, c_uint64, Structure, byref, sizeof
            class TimeValue(Structure):
                _fields_ = [("seconds", c_int), ("microseconds", c_int)]
            class MachTaskBasicInfo(Structure):
                _fields_ = [("virtual_size", c_uint64), ("resident_size", c_uint64),
                            ("resident_size_max", c_uint64), ("user_time", TimeValue),
                            ("system_time", TimeValue), ("policy", c_int),
                            ("suspend_count", c_int)]
            lib = ctypes.CDLL("/usr/lib/libSystem.B.dylib", use_errno=True)
            # mach_task_self_ is an exported task-port variable on Darwin, not
            # a callable function. Read the variable with in_dll(); retain the
            # function fallback for SDK/runtime variants that expose it.
            try:
                task_port = c_uint32.in_dll(lib, "mach_task_self_").value
            except (ValueError, OSError):
                task_self_fn = getattr(lib, "mach_task_self", None)
                if task_self_fn is None:
                    raise RuntimeError("Mach task-self symbol unavailable")
                task_self_fn.restype = c_uint32
                task_self_fn.argtypes = []
                task_port = int(task_self_fn())
            if not task_port:
                raise RuntimeError("Invalid Mach task port")
            task_info = lib.task_info
            task_info.argtypes = [c_uint32, c_int, ctypes.c_void_p, ctypes.POINTER(c_uint32)]
            task_info.restype = c_int
            info = MachTaskBasicInfo()
            count = c_uint32(sizeof(info) // sizeof(c_int))
            result = task_info(task_port, 20, byref(info), byref(count))  # MACH_TASK_BASIC_INFO
            if result == 0 and info.resident_size > 0:
                return int(info.resident_size)
        except Exception:
            pass
    if sys.platform == "win32":
        try:
            import ctypes
            from ctypes import wintypes
            class PROCESS_MEMORY_COUNTERS(ctypes.Structure):
                _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD),
                            ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                            ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
                            ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                            ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t)]
            counters = PROCESS_MEMORY_COUNTERS()
            counters.cb = ctypes.sizeof(counters)
            kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
            psapi = ctypes.WinDLL("psapi", use_last_error=True)
            get_current_process = kernel32.GetCurrentProcess
            get_current_process.argtypes = []
            get_current_process.restype = wintypes.HANDLE
            get_process_memory_info = psapi.GetProcessMemoryInfo
            get_process_memory_info.argtypes = [
                wintypes.HANDLE, ctypes.POINTER(PROCESS_MEMORY_COUNTERS), wintypes.DWORD
            ]
            get_process_memory_info.restype = wintypes.BOOL
            handle = get_current_process()
            ok = get_process_memory_info(handle, ctypes.byref(counters), counters.cb)
            if ok and counters.WorkingSetSize > 0:
                return int(counters.WorkingSetSize)
        except Exception:
            pass
    return None


# ---------------------------------------------------------------------------
# Configuration and data structures
# ---------------------------------------------------------------------------
@dataclass
class OrderBookConfig:
    depth: int = DEFAULT_DEPTH
    stale_after_seconds: float = STALE_AFTER_SECONDS
    trade_stale_after_seconds: float = TRADE_STALE_AFTER_SECONDS
    history_seconds: int = HISTORY_SECONDS
    max_book_levels: int = 1100
    trade_history_limit: int = 5000
    book_history_limit: int = 1500
    wall_history_limit: int = 2000
    min_wall_notional_usdt: float = 25000.0
    wall_multiplier: float = 5.0
    wall_tracking_distance_pct: float = 0.03
    imbalance_depth_pct: float = 1.0
    emit_interval: float = 0.5
    large_trade_notional_usdt: float = 50000.0
    absorption_min_notional_usdt: float = 10000.0
    absorption_min_pressure_ratio: float = 1.5
    absorption_max_price_change_pct: float = 0.03
    absorption_min_replenishment_ratio: float = 1.15
    sweep_min_depth_reduction_pct: float = 35.0
    sweep_min_price_change_pct: float = 0.03
    stop_hunt_lookback_seconds: float = 30.0
    stop_hunt_min_wick_pct: float = 0.05
    stop_hunt_max_recovery_seconds: float = 8.0
    stop_hunt_min_trade_notional_usdt: float = 15000.0
    spoofing_fast_removal_seconds: float = 5.0
    spoofing_min_size_reduction_pct: float = 70.0
    spoofing_min_repetitions: int = 2
    execution_notional_usdt: float = 1000.0
    reconnect_min_seconds: float = 1.0
    reconnect_max_seconds: float = 30.0
    rest_timeout: int = REST_TIMEOUT
    subscription_timeout: float = SUBSCRIPTION_TIMEOUT
    callback_queue_size: int = MAX_CALLBACK_QUEUE
    callback_warning_seconds: float = 2.0
    max_history_memory_mb: float = DEFAULT_HISTORY_MEMORY_MB
    # Appended to preserve positional compatibility with previous config fields.
    book_channel_unverified_after_seconds: float = BOOK_CHANNEL_UNVERIFIED_AFTER_SECONDS
    rest_base_url: str = BYBIT_REST_URL
    websocket_url: str = BYBIT_WS_URL
    max_process_memory_mb: float = 1024.0
    process_memory_check_interval_seconds: float = 5.0
    # RPI is a separate Bybit stream; keep its book isolated from standard L2.
    enable_rpi_orderbook: bool = False

    def __post_init__(self):
        self.depth = normalize_depth(self.depth)
        self.stale_after_seconds = max(0.5, min(30.0, finite_positive(self.stale_after_seconds, 10.0)))
        self.trade_stale_after_seconds = max(1.0, finite_positive(self.trade_stale_after_seconds, 10.0))
        self.book_channel_unverified_after_seconds = max(5.0, min(300.0, finite_positive(self.book_channel_unverified_after_seconds, BOOK_CHANNEL_UNVERIFIED_AFTER_SECONDS)))
        self.rest_base_url = str(self.rest_base_url or BYBIT_REST_URL).strip().rstrip("/")
        self.websocket_url = str(self.websocket_url or BYBIT_WS_URL).strip()
        rest_parsed = _validate_public_rest_url(self.rest_base_url, base_only=True)
        ws_parsed = _validate_public_websocket_url(self.websocket_url)
        _validate_matching_bybit_environment(rest_parsed.hostname, ws_parsed.hostname)
        self.max_process_memory_mb = clamp(self.max_process_memory_mb, 64.0, 8192.0)
        self.process_memory_check_interval_seconds = clamp(self.process_memory_check_interval_seconds, 1.0, 60.0)
        if isinstance(self.enable_rpi_orderbook, str):
            flag = self.enable_rpi_orderbook.strip().lower()
            if flag not in ("true", "false", "1", "0", "yes", "no", "on", "off"):
                raise ValueError("enable_rpi_orderbook must be a boolean value")
            self.enable_rpi_orderbook = flag in ("true", "1", "yes", "on")
        else:
            self.enable_rpi_orderbook = bool(self.enable_rpi_orderbook)
        # Keep rolling snapshots bounded even when external config is excessive.
        self.history_seconds = min(600, max(10, integer(self.history_seconds, HISTORY_SECONDS)))
        # Hard caps prevent accidental unbounded memory/CPU use from config files.
        self.max_book_levels = min(5000, max(self.depth, integer(self.max_book_levels, 1100)))
        self.trade_history_limit = min(20000, max(100, integer(self.trade_history_limit, 5000)))
        self.book_history_limit = min(3000, max(50, integer(self.book_history_limit, 1500)))
        self.wall_history_limit = min(10000, max(100, integer(self.wall_history_limit, 2000)))
        self.min_wall_notional_usdt = max(0.0, number(self.min_wall_notional_usdt, 25000.0))
        self.wall_multiplier = max(1.0, finite_positive(self.wall_multiplier, 5.0))
        self.wall_tracking_distance_pct = max(0.001, number(self.wall_tracking_distance_pct, 0.03))
        self.imbalance_depth_pct = clamp(self.imbalance_depth_pct, 0.01, 20.0)
        self.emit_interval = max(0.1, finite_positive(self.emit_interval, 0.5))
        self.large_trade_notional_usdt = max(0.0, number(self.large_trade_notional_usdt, 50000.0))
        self.absorption_min_notional_usdt = max(0.0, number(self.absorption_min_notional_usdt, 10000.0))
        self.absorption_min_pressure_ratio = max(1.0, number(self.absorption_min_pressure_ratio, 1.5))
        self.absorption_max_price_change_pct = max(0.001, number(self.absorption_max_price_change_pct, 0.03))
        self.absorption_min_replenishment_ratio = max(1.01, number(self.absorption_min_replenishment_ratio, 1.15))
        self.sweep_min_depth_reduction_pct = clamp(self.sweep_min_depth_reduction_pct, 5.0, 95.0)
        self.sweep_min_price_change_pct = max(0.001, number(self.sweep_min_price_change_pct, 0.03))
        self.stop_hunt_lookback_seconds = max(5.0, number(self.stop_hunt_lookback_seconds, 30.0))
        self.stop_hunt_min_wick_pct = max(0.005, number(self.stop_hunt_min_wick_pct, 0.05))
        self.stop_hunt_max_recovery_seconds = max(1.0, number(self.stop_hunt_max_recovery_seconds, 8.0))
        self.stop_hunt_min_trade_notional_usdt = max(0.0, number(self.stop_hunt_min_trade_notional_usdt, 15000.0))
        self.spoofing_fast_removal_seconds = max(0.5, number(self.spoofing_fast_removal_seconds, 5.0))
        self.spoofing_min_size_reduction_pct = clamp(self.spoofing_min_size_reduction_pct, 10.0, 99.0)
        self.spoofing_min_repetitions = max(1, integer(self.spoofing_min_repetitions, 2))
        self.execution_notional_usdt = max(0.0, number(self.execution_notional_usdt, 1000.0))
        self.reconnect_min_seconds = max(0.1, finite_positive(self.reconnect_min_seconds, 1.0))
        self.reconnect_max_seconds = max(self.reconnect_min_seconds, finite_positive(self.reconnect_max_seconds, 30.0))
        self.rest_timeout = max(1, integer(self.rest_timeout, REST_TIMEOUT))
        self.subscription_timeout = max(2.0, finite_positive(self.subscription_timeout, 15.0))
        self.callback_queue_size = min(5000, max(10, integer(self.callback_queue_size, MAX_CALLBACK_QUEUE)))
        self.callback_warning_seconds = max(0.1, finite_positive(self.callback_warning_seconds, 2.0))
        self.max_history_memory_mb = clamp(self.max_history_memory_mb, 16.0, 1024.0)
        self.stop_hunt_lookback_seconds = min(300.0, self.stop_hunt_lookback_seconds)


@dataclass
class BookState:
    symbol: str
    bids: dict[float, float] = field(default_factory=dict)
    asks: dict[float, float] = field(default_factory=dict)
    update_id: Optional[int] = None
    cross_sequence: Optional[int] = None
    timestamp_ms: Optional[int] = None
    matching_engine_timestamp_ms: Optional[int] = None
    received_at: float = 0.0
    synchronized: bool = False
    resync_count: int = 0
    last_message_type: Optional[str] = None
    # Appended to preserve positional construction compatibility.
    event_age_at_receive_seconds: Optional[float] = None

    def clear(self):
        self.bids.clear(); self.asks.clear()
        self.update_id = self.cross_sequence = None
        self.timestamp_ms = self.matching_engine_timestamp_ms = None
        self.received_at = 0.0
        self.event_age_at_receive_seconds = None
        self.synchronized = False
        self.last_message_type = None


@dataclass
class Trade:
    price: float
    size: float
    side: str
    timestamp_ms: int
    received_at: float
    trade_id: Optional[str] = None
    # Appended fields preserve the original six-position constructor contract.
    # Dataclass serialization now retains Bybit's special-trade classifications.
    rpi: bool = False
    block_trade: bool = False

    @property
    def notional(self):
        return self.price * self.size


# Official public Bybit REST and WebSocket hosts. Custom hosts are deliberately
# rejected to prevent SSRF through an untrusted endpoint in configuration.
BYBIT_REST_ALLOWED_HOSTS = frozenset({
    # Global, testnet/demo and currently documented regional REST hosts.
    "api.bybit.com", "api-testnet.bybit.com", "api-demo.bybit.com",
    "api.bytick.com", "api.bybit.eu", "api.bytick.eu", "api-testnet.bybit.eu",
    "api.bybit.kz", "api.bybit.tr",
    "api.bybitgeorgia.ge", "api.bybit.ae", "api.bybit.id",
    "api.manepa.jp", "api-testnet.manepa.jp",
    "api.spark-fintech.com", "api-testnet.spark-fintech.com",
})
BYBIT_WS_ALLOWED_HOSTS = frozenset({
    # Regional WS hosts are enabled only where Bybit documents a dedicated
    # V5 public stream. EEA/UAE and global accounts use stream.bybit.com.
    "stream.bybit.com", "stream-testnet.bybit.com",
    "stream.bybit.tr", "stream.bybit.id", "stream.bybit.kz",
    "stream.bybitgeorgia.ge", "stream.manepa.jp", "stream.spark-fintech.com",
})
BYBIT_WS_ALLOWED_PATHS = frozenset({"/v5/public/linear"})


def _bybit_environment(host):
    """Return the broad Bybit environment class for an approved endpoint."""
    host = str(host or "").lower().rstrip(".")
    if "testnet" in host:
        return "testnet"
    if "demo" in host:
        return "demo"
    return "production"


def _validate_matching_bybit_environment(rest_host, websocket_host):
    """Validate REST/WS environment pairing for Bybit public market data.

    Bybit Demo Trading uses the demo REST host for account/trading context,
    but its public market-data WebSocket is the production public stream.
    The demo WebSocket hostname is not an approved public market-data endpoint.
    """
    rest_host = str(rest_host or "").lower().rstrip(".")
    websocket_host = str(websocket_host or "").lower().rstrip(".")
    rest_env = _bybit_environment(rest_host)
    ws_env = _bybit_environment(websocket_host)

    # Demo public market data is served by the ordinary public stream.
    if rest_env == "demo" and websocket_host == "stream.bybit.com":
        return

    if rest_env != ws_env:
        raise ValueError(
            f"Bybit REST/WebSocket environment mismatch: REST={rest_env}, WebSocket={ws_env}"
        )


def _resolve_public_host(host, port=443):
    """Resolve a pre-approved host and reject every non-global DNS answer.

    The returned IPs are used directly by the transports, avoiding a second DNS
    lookup between validation and connection (DNS-rebinding / TOCTOU protection).
    """
    try:
        records = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except OSError as exc:
        raise ConnectionError(f"DNS resolution failed for Bybit host {host}") from exc
    addresses: list[ipaddress.IPv4Address | ipaddress.IPv6Address] = []
    seen: set[str] = set()
    for record in records:
        try:
            ip = ipaddress.ip_address(record[4][0])
        except (ValueError, IndexError, TypeError):
            raise ValueError("DNS returned an invalid address for Bybit host")
        if not ip.is_global:
            raise ValueError(f"Bybit host resolved to a non-public IP address: {ip}")
        normalized = str(ip)
        if normalized not in seen:
            seen.add(normalized)
            addresses.append(ip)
    if not addresses:
        raise ConnectionError(f"No usable public DNS addresses for Bybit host {host}")
    # Prefer IPv4 first in constrained Codespaces/mobile networks where IPv6
    # routes are often unavailable. Every candidate is still DNS-validated,
    # public-only, IP-pinned and certificate-checked against the official host.
    addresses.sort(key=lambda ip: (ip.version != 4, int(ip)))
    return [str(ip) for ip in addresses]


def _validate_public_rest_url(url, base_only=False):
    """Validate an official HTTPS endpoint without performing network I/O."""
    parsed = urllib.parse.urlsplit(str(url))
    if parsed.scheme.lower() != "https" or not parsed.hostname:
        raise ValueError("Bybit REST URL must be an absolute HTTPS URL")
    if parsed.username is not None or parsed.password is not None or parsed.fragment:
        raise ValueError("REST URL credentials and fragments are not permitted")
    if base_only and (parsed.path not in ("", "/") or parsed.query):
        raise ValueError("REST base URL must not contain a path or query")
    host = parsed.hostname.rstrip(".").lower()
    if host not in BYBIT_REST_ALLOWED_HOSTS:
        raise ValueError(f"Unapproved Bybit REST host: {host}")
    try:
        port = parsed.port or 443
    except ValueError as exc:
        raise ValueError("Invalid REST URL port") from exc
    if port != 443:
        raise ValueError("Bybit REST endpoint must use TCP port 443")
    return parsed


def _validate_public_websocket_url(url):
    """Validate the exact public Bybit linear WebSocket endpoint."""
    parsed = urllib.parse.urlsplit(str(url))
    if parsed.scheme.lower() != "wss" or not parsed.hostname:
        raise ValueError("Bybit WebSocket URL must be an absolute WSS URL")
    if parsed.username is not None or parsed.password is not None:
        raise ValueError("WebSocket URL credentials are not permitted")
    if parsed.query or parsed.fragment:
        raise ValueError("WebSocket URL query strings and fragments are not permitted")
    host = parsed.hostname.rstrip(".").lower()
    if host not in BYBIT_WS_ALLOWED_HOSTS:
        raise ValueError(f"Unapproved Bybit WebSocket host: {host}")
    try:
        port = parsed.port or 443
    except ValueError as exc:
        raise ValueError("Invalid WebSocket URL port") from exc
    if port != 443:
        raise ValueError("Bybit WebSocket endpoint must use TCP port 443")
    if parsed.path not in BYBIT_WS_ALLOWED_PATHS:
        raise ValueError(f"Unapproved Bybit WebSocket path: {parsed.path}")
    return parsed


class _PinnedHTTPSConnection(http.client.HTTPSConnection):
    """HTTPS connection pinned to an IP already checked by _resolve_public_host."""

    def __init__(self, host, port, addresses, timeout):
        super().__init__(host, port=port, timeout=timeout, context=ssl.create_default_context())
        self._validated_addresses = tuple(addresses)

    def connect(self):
        if self._tunnel_host:
            raise OSError("HTTPS tunnels and proxies are disabled for Bybit REST")
        last_error = None
        for address in self._validated_addresses:
            raw_socket = None
            try:
                raw_socket = socket.create_connection(
                    (address, self.port), self.timeout, source_address=self.source_address
                )
                # Keep the official hostname for SNI and certificate verification
                # while connecting to the exact IP that passed the public-IP check.
                self.sock = self._context.wrap_socket(raw_socket, server_hostname=self.host)
                return
            except OSError as exc:
                last_error = exc
                if raw_socket is not None:
                    try:
                        raw_socket.close()
                    except OSError:
                        pass
        if last_error is not None:
            raise last_error
        raise ConnectionError(f"No validated IP addresses available for {self.host}")


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Legacy compatibility helper; REST transport below never follows redirects."""
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


# ---------------------------------------------------------------------------
# REST
# ---------------------------------------------------------------------------
def rest_get_json(url, timeout=REST_TIMEOUT):
    parsed = _validate_public_rest_url(url)
    host = parsed.hostname.rstrip(".").lower()
    port = parsed.port or 443
    # Resolve once, validate every answer, then connect to one of those exact IPs.
    # This prevents proxies, redirects and DNS rebinding from bypassing the checks.
    addresses = _resolve_public_host(host, port)
    path = urllib.parse.urlunsplit(("", "", parsed.path or "/", parsed.query, ""))
    connection = _PinnedHTTPSConnection(host, port, addresses, max(1, finite_positive(timeout, REST_TIMEOUT)))
    try:
        connection.request("GET", path, headers={
            "User-Agent": f"KRYPTONITE-AI/{VERSION}",
            "Accept": "application/json",
            "Connection": "close",
        })
        response = connection.getresponse()
        if response.status != 200:
            # In particular, do not follow any 3xx response.
            response.read(min(MAX_REST_RESPONSE_BYTES, 65536))
            raise RuntimeError(f"Bybit REST HTTP status: {response.status}")
        raw = response.read(MAX_REST_RESPONSE_BYTES + 1)
        if len(raw) > MAX_REST_RESPONSE_BYTES:
            raise ValueError("Bybit REST response too large")
        payload = json.loads(raw.decode("utf-8"))
        if not isinstance(payload, dict):
            raise ValueError("Invalid REST JSON")
        return payload
    finally:
        connection.close()


def get_rest_snapshot(symbol, depth=DEFAULT_DEPTH, timeout=REST_TIMEOUT, rest_base_url=BYBIT_REST_URL):
    symbol = valid_symbol(symbol)
    depth = normalize_depth(depth)
    if symbol is None:
        raise ValueError("Invalid USDT symbol")
    base = str(rest_base_url or BYBIT_REST_URL).strip().rstrip("/")
    query = urllib.parse.urlencode({"category": CATEGORY, "symbol": symbol, "limit": depth})
    payload = rest_get_json(f"{base}/v5/market/orderbook?{query}", max(1, integer(timeout, REST_TIMEOUT)))
    if payload.get("retCode") != 0:
        raise RuntimeError(f"Bybit REST error: {payload.get('retMsg')}")
    data = payload.get("result")
    if not isinstance(data, dict) or str(data.get("s", "")).upper() != symbol:
        raise RuntimeError("Missing result or snapshot symbol mismatch")
    raw_bids, raw_asks = data.get("b"), data.get("a")
    bids, asks = parse_levels(raw_bids, True), parse_levels(raw_asks, True)
    def valid_rest_rows(rows):
        if not isinstance(rows, (list, tuple)) or not rows:
            return False
        seen = set()
        for row in rows:
            if not isinstance(row, (list, tuple)) or len(row) != 2:
                return False
            price, size = number(row[0]), number(row[1])
            if price is None or size is None or price <= 0 or size <= 0 or price in seen:
                return False
            seen.add(price)
        return True
    if (not valid_rest_rows(raw_bids) or not valid_rest_rows(raw_asks)
            or len(raw_bids) > depth or len(raw_asks) > depth
            or not bids or not asks or max(bids) >= min(asks)):
        raise RuntimeError("Empty, invalid or crossed REST orderbook")
    timestamp = integer(data.get("ts"))
    update_id = integer(data.get("u"))
    sequence = integer(data.get("seq"))
    if timestamp is None or timestamp <= 0:
        raise RuntimeError("Invalid REST timestamp")
    if update_id is None or update_id <= 0:
        raise RuntimeError("Invalid REST update ID")
    if sequence is None or sequence <= 0:
        raise RuntimeError("Missing or invalid REST cross sequence (seq)")
    return {"symbol": symbol, "timestamp_ms": timestamp, "update_id": update_id,
            "cross_sequence": sequence,
            "bids": sorted([[p, q] for p, q in bids.items()], reverse=True),
            "asks": sorted([[p, q] for p, q in asks.items()])}


def get_rpi_rest_snapshot(symbol, timeout=REST_TIMEOUT, rest_base_url=BYBIT_REST_URL):
    """Fetch and validate Bybit's independent 50-level RPI orderbook snapshot."""
    symbol = valid_symbol(symbol)
    if symbol is None:
        raise ValueError("Invalid USDT symbol")
    base = str(rest_base_url or BYBIT_REST_URL).strip().rstrip("/")
    query = urllib.parse.urlencode({"category": CATEGORY, "symbol": symbol, "limit": 50})
    payload = rest_get_json(f"{base}/v5/market/rpi_orderbook?{query}",
                            max(1, integer(timeout, REST_TIMEOUT)))
    if payload.get("retCode") != 0:
        raise RuntimeError(f"Bybit RPI REST error: {payload.get('retMsg')}")
    data = payload.get("result")
    if not isinstance(data, dict) or str(data.get("s", "")).upper() != symbol:
        raise RuntimeError("Missing RPI result or snapshot symbol mismatch")

    def parse_rows(rows):
        if not isinstance(rows, (list, tuple)) or not rows or len(rows) > 50:
            raise ValueError("RPI REST side is empty or exceeds 50 levels")
        parsed, seen = [], set()
        for row in rows:
            if not isinstance(row, (list, tuple)) or len(row) != 3:
                raise ValueError("Malformed RPI REST level")
            price, non_rpi, rpi = number(row[0]), number(row[1]), number(row[2])
            if (price is None or non_rpi is None or rpi is None or price <= 0
                    or non_rpi < 0 or rpi < 0 or price in seen
                    or (non_rpi == 0 and rpi == 0)):
                raise ValueError("Invalid or duplicate RPI REST level")
            if not math.isfinite(non_rpi + rpi):
                raise ValueError("RPI level component sum overflows")
            seen.add(price)
            parsed.append([price, non_rpi, rpi])
        candidate = {row[0]: [row[1], row[2]] for row in parsed}
        if not _finite_rpi_book(candidate):
            raise ValueError("RPI side aggregate overflows")
        return parsed

    bids, asks = parse_rows(data.get("b")), parse_rows(data.get("a"))
    bid_prices = [row[0] for row in bids]
    ask_prices = [row[0] for row in asks]
    if max(bid_prices) >= min(ask_prices):
        raise RuntimeError("Empty, invalid or crossed RPI REST orderbook")
    timestamp = integer(data.get("ts"))
    update_id = integer(data.get("u"))
    sequence = integer(data.get("seq"))
    if timestamp is None or timestamp <= 0 or update_id is None or update_id <= 0:
        raise RuntimeError("Invalid RPI REST timestamp or update ID")
    if sequence is None or sequence <= 0:
        raise RuntimeError("Missing or invalid RPI REST cross sequence")
    return {"symbol": symbol, "timestamp_ms": timestamp, "update_id": update_id,
            "cross_sequence": sequence, "bids": bids, "asks": asks}


# ---------------------------------------------------------------------------
# Engine
# ---------------------------------------------------------------------------
class OrderBookEngine:
    def _exchange_now_ms(self):
        """Current wall time expressed in Bybit server-clock milliseconds."""
        offset = self._server_clock_offset_ms if self._server_clock_sampled_at else 0.0
        return int(time.time() * 1000.0 + offset)

    def _calibrate_server_clock(self):
        """Estimate Bybit/local clock offset from the official public time endpoint.

        Uses the request midpoint to bound network latency. Samples with excessive
        RTT or implausible offsets are rejected; no stale-age threshold is relaxed.
        """
        base = self.config.rest_base_url.rstrip("/")
        wall_before = time.time() * 1000.0
        mono_before = time.monotonic()
        payload = rest_get_json(f"{base}/v5/market/time", timeout=self.config.rest_timeout)
        mono_after = time.monotonic()
        wall_after = time.time() * 1000.0
        rtt_ms = max(0.0, (mono_after - mono_before) * 1000.0)
        if rtt_ms > 3000.0:
            raise RuntimeError(f"Bybit server-time calibration RTT too high: {rtt_ms:.1f}ms")
        if not isinstance(payload, dict) or payload.get("retCode") != 0:
            raise RuntimeError("Bybit server-time endpoint returned an invalid response")
        server_ms = integer(payload.get("time"))
        result = payload.get("result") if isinstance(payload.get("result"), dict) else {}
        if server_ms is None or server_ms <= 0:
            nano = integer(result.get("timeNano"))
            seconds = integer(result.get("timeSecond"))
            if nano is not None and nano > 0:
                server_ms = nano // 1_000_000
            elif seconds is not None and seconds > 0:
                server_ms = seconds * 1000
        if server_ms is None or server_ms <= 0:
            raise RuntimeError("Bybit server-time response has no valid timestamp")
        midpoint_ms = (wall_before + wall_after) / 2.0
        offset_ms = float(server_ms) - midpoint_ms
        if not math.isfinite(offset_ms) or abs(offset_ms) > 60_000.0:
            raise RuntimeError(f"Bybit/local clock offset is implausible: {offset_ms:.1f}ms")
        self._server_clock_offset_ms = offset_ms
        self._server_clock_sampled_at = mono_after
        self._server_clock_rtt_ms = rtt_ms
        logger.info("Bybit clock calibrated: offset=%+.1fms rtt=%.1fms", offset_ms, rtt_ms)
        return {"offset_ms": round(offset_ms, 1), "rtt_ms": round(rtt_ms, 1)}

    def __init__(self, symbols, config=None):
        self.config = config or OrderBookConfig()
        self.symbols = []
        self.books, self.trades = {}, {}
        self.rpi_books, self.rpi_subscription_status = {}, {}
        self.rpi_subscription_confirmed_at, self.rpi_last_ws_rx_at = {}, {}
        self.rpi_awaiting_ws_snapshot_after_rest = {}
        self.rpi_snapshot_deadlines = {}
        self.rpi_resync_buffering = {}
        self.rpi_delta_buffers = {}
        self.rpi_delta_buffer_bytes = {}
        self.rpi_resync_buffer_overflow = {}
        self.rpi_resync_started_rx = {}
        self._rpi_resync_tasks = {}
        self._rpi_resync_failures = {}
        # Epochs prevent cancelled asynchronous work from mutating a symbol
        # that was removed and subsequently re-added under the same name.
        self._symbol_epochs = {}
        self._book_resync_tasks = {}
        self._book_resync_failures = {}
        self.awaiting_ws_snapshot_after_rest = {}
        self._websocket = None
        # Bybit event timestamps are exchange-clock timestamps. Calibrate the
        # local/exchange offset so a host clock skew does not falsely invalidate
        # every symbol at the same age boundary. A failed calibration falls back
        # to the original strict local-clock checks.
        self._server_clock_offset_ms = 0.0
        self._server_clock_sampled_at = 0.0
        self._server_clock_rtt_ms = None
        self._ws_generation = 0
        self._book_resubscribe_counter = 0
        self._book_resubscribe_topics = set()
        self._book_resubscribe_requests = {}
        self._book_unsubscribe_requests = {}
        self._book_resubscribe_waiters = {}
        self.book_resync_diagnostics = {}
        self.trade_ids, self.trade_id_sets = {}, {}
        self.book_history, self.wall_history = {}, {}
        self.previous_walls, self.wall_events = {}, {}
        self.wall_behavior_cache, self.spoofing_events = {}, {}
        self.stop_hunt_events, self.stop_hunt_event_keys = {}, {}
        self.subscription_status, self.last_emit = {}, {}
        self.book_subscription_status, self.trade_subscription_status = {}, {}
        self.book_subscription_confirmed_at, self.trade_subscription_confirmed_at = {}, {}
        self.wall_lineage_counters = {}
        self.trade_history_incomplete_until_ms = {}
        self.trade_stream_started_at_ms = {}
        self.snapshot_deadlines = {}
        self.book_snapshot_status = {}
        self.event_age_diagnostics = {"stale_rejected": 0, "future_rejected": 0, "last_stale_age_seconds": None}
        self.effective_book_history_limit = {}
        self.effective_trade_history_limit = {}
        self.effective_wall_history_limit = {}
        self.effective_event_history_limit = {}
        self.estimated_history_memory_bytes = 0
        self._last_process_memory_check_at = 0.0
        self._process_rss_bytes = None
        self._memory_pressure = False
        self._memory_monitor_unavailable = False
        self._memory_shed_stage = 0
        self._state_lock = threading.RLock()
        self._loop = None
        self._loop_thread_id = None
        self._last_ws_rx_at = 0.0
        self._last_ws_pong_at = 0.0
        # Per-symbol activity clocks prevent one active market from making
        # every other symbol appear fresh merely because the shared socket lives.
        self.symbol_last_ws_rx_at = {}
        self.book_last_ws_rx_at = {}
        self.trade_last_ws_rx_at = {}
        self.trade_message_last_ws_rx_at = {}
        self.stop_event = asyncio.Event()
        self._running = False
        self._ws_connected = False
        self._subscription_revision = 0
        self._callback_queue = self._callback_task = None
        self._callback_dropped = 0
        # A synchronous callback cannot be force-stopped. Permit at most one
        # outstanding callback thread per engine, even across run() restarts.
        self._sync_callback_lock = threading.Lock()
        self._sync_callback_active = False
        self._sync_callback_started_at = None
        self._sync_callback_last_duration = None
        self._sync_callback_last_finished_at = None
        self._dns_resolution_lock = threading.Lock()
        self._dns_resolution_active = False
        self.update_symbols(symbols, reconnect=False)

    @_state_locked
    def update_symbols(self, symbols, reconnect=True):
        normalized = []
        for raw in symbols or []:
            symbol = valid_symbol(raw)
            if symbol and symbol not in normalized:
                normalized.append(symbol)
        if not normalized:
            raise ValueError("At least one valid USDT symbol is required")
        depth_for_budget = min(self.config.depth, self.config.max_book_levels)
        rpi_fixed_bytes = (RPI_BOOK_ESTIMATE_BYTES + RPI_DELTA_BUFFER_MEMORY_ESTIMATE_BYTES
                           if self.config.enable_rpi_orderbook else 0)
        minimum_per_symbol = (MEMORY_BASE_OVERHEAD_BYTES + 2 * self.config.max_book_levels * 192
                              + 2 * MAX_TRACKED_WALLS_PER_SIDE * WALL_ITEM_ESTIMATE_BYTES + rpi_fixed_bytes
                              + MIN_BOOK_HISTORY_SAMPLES * (32 * depth_for_budget + BOOK_SAMPLE_OVERHEAD_BYTES)
                              + 100 * TRADE_ITEM_ESTIMATE_BYTES
                              + 2 * 10 * WALL_ITEM_ESTIMATE_BYTES
                              + 40 * EVENT_ITEM_ESTIMATE_BYTES)
        safe_history_budget_bytes = int(self.config.max_history_memory_mb * 1024 * 1024 * 0.90)
        maximum_symbols = max(1, int(safe_history_budget_bytes // minimum_per_symbol))
        if len(normalized) > maximum_symbols:
            raise ValueError(f"Too many symbols for configured history memory budget: {len(normalized)} > {maximum_symbols}; "
                             f"estimated minimum {minimum_per_symbol} bytes per symbol with 10% allocator headroom")
        fixed_bytes = (MEMORY_BASE_OVERHEAD_BYTES + 2 * self.config.max_book_levels * 192
                       + 2 * MAX_TRACKED_WALLS_PER_SIDE * WALL_ITEM_ESTIMATE_BYTES + rpi_fixed_bytes)
        book_sample_bytes = 32 * min(self.config.depth, self.config.max_book_levels) + BOOK_SAMPLE_OVERHEAD_BYTES
        minimum_history_bytes = (MIN_BOOK_HISTORY_SAMPLES * book_sample_bytes + 100 * TRADE_ITEM_ESTIMATE_BYTES
                                 + 2 * 10 * WALL_ITEM_ESTIMATE_BYTES + 40 * EVENT_ITEM_ESTIMATE_BYTES)
        minimum_total = (fixed_bytes + minimum_history_bytes) * len(normalized)
        if minimum_total > safe_history_budget_bytes:
            raise ValueError(f"Insufficient estimated history memory budget including 10% headroom: "
                             f"need at least {minimum_total} bytes, safe budget is {safe_history_budget_bytes}")
        changed = set(normalized) != set(self.symbols)
        if self._running and threading.get_ident() != self._loop_thread_id:
            raise RuntimeError("update_symbols() while running must be called on the engine event-loop thread")
        if changed and self._running and not reconnect:
            raise RuntimeError("Cannot change symbols while running without reconnect=True")
        old, new = set(self.symbols), set(normalized)
        # A task may be awaiting a blocking REST worker. Cancel its coroutine
        # before removing the symbol so it cannot commit stale state later.
        # update_symbols() is restricted to the event-loop thread while running.
        for removed_symbol in old - new:
            self._symbol_epochs[removed_symbol] = self._symbol_epochs.get(removed_symbol, 0) + 1
            for task_map in (self._book_resync_tasks, self._rpi_resync_tasks):
                task = task_map.get(removed_symbol)
                if task is not None and not task.done():
                    task.cancel()
                task_map.pop(removed_symbol, None)
            # Remove the old symbol's targeted-resubscribe marker and only its
            # own pending ACK routes. Otherwise an orphaned topic can cause a
            # later uncorrelated rejection to be attributed to the wrong symbol.
            removed_topic = f"orderbook.{self.config.depth}.{removed_symbol}"
            self._book_resubscribe_topics.discard(removed_topic)
            for mapping in (self._book_unsubscribe_requests, self._book_resubscribe_requests):
                for request_id, request_topic in list(mapping.items()):
                    if request_topic == removed_topic:
                        mapping.pop(request_id, None)
                        waiter = self._book_resubscribe_waiters.pop(request_id, None)
                        if waiter is not None and not waiter.done():
                            waiter.cancel()
        collections = (self.books, self.trades, self.trade_ids, self.trade_id_sets,
                       self.book_history, self.wall_history, self.previous_walls,
                       self.wall_events, self.wall_behavior_cache, self.spoofing_events,
                       self.stop_hunt_events, self.stop_hunt_event_keys, self.subscription_status, self.last_emit,
                       self.wall_lineage_counters, self.trade_history_incomplete_until_ms,
                       self.trade_stream_started_at_ms, self.snapshot_deadlines, self.book_snapshot_status,
                       self.effective_book_history_limit, self.effective_trade_history_limit,
                       self.effective_wall_history_limit, self.effective_event_history_limit,
                       self.symbol_last_ws_rx_at, self.book_last_ws_rx_at, self.trade_last_ws_rx_at,
                       self.trade_message_last_ws_rx_at, self.book_subscription_status,
                       self.trade_subscription_status, self.book_subscription_confirmed_at,
                       self.trade_subscription_confirmed_at, self.rpi_books,
                       self.rpi_subscription_status, self.rpi_subscription_confirmed_at,
                       self.rpi_last_ws_rx_at, self.rpi_awaiting_ws_snapshot_after_rest,
                       self.rpi_snapshot_deadlines, self.rpi_resync_buffering,
                       self.rpi_delta_buffers, self.rpi_delta_buffer_bytes, self.rpi_resync_buffer_overflow,
                       self.rpi_resync_started_rx, self._rpi_resync_failures, self._rpi_resync_tasks,
                       self._book_resync_tasks, self._book_resync_failures, self.book_resync_diagnostics,
                       self.awaiting_ws_snapshot_after_rest)
        for symbol in old - new:
            for collection in collections:
                collection.pop(symbol, None)
        for symbol in new - old:
            self._symbol_epochs.setdefault(symbol, 1)
            self.books[symbol] = BookState(symbol)
            self.trades[symbol] = deque(maxlen=self.config.trade_history_limit)
            self.trade_ids[symbol] = deque(maxlen=self.config.trade_history_limit)
            self.trade_id_sets[symbol] = set()
            self.trade_history_incomplete_until_ms[symbol] = 0
            self.trade_stream_started_at_ms[symbol] = None
            self.symbol_last_ws_rx_at[symbol] = 0.0
            self.book_last_ws_rx_at[symbol] = 0.0
            self.trade_last_ws_rx_at[symbol] = 0.0
            self.trade_message_last_ws_rx_at[symbol] = 0.0
            self.rpi_books[symbol] = {"bids": {}, "asks": {}, "update_id": None,
                                      "cross_sequence": None, "timestamp_ms": None,
                                      "received_at": 0.0, "synchronized": False}
            self.rpi_subscription_status[symbol] = "UNCONFIRMED" if self.config.enable_rpi_orderbook else "DISABLED"
            self.rpi_subscription_confirmed_at[symbol] = 0.0
            self.rpi_last_ws_rx_at[symbol] = 0.0
            self.rpi_awaiting_ws_snapshot_after_rest[symbol] = False
            self.rpi_snapshot_deadlines.pop(symbol, None)
            self.rpi_resync_buffering[symbol] = False
            self.rpi_delta_buffers[symbol] = deque(maxlen=2000)
            self.rpi_delta_buffer_bytes[symbol] = 0
            self.rpi_resync_buffer_overflow[symbol] = False
            self.rpi_resync_started_rx[symbol] = 0.0
            self._rpi_resync_failures[symbol] = 0
            self.awaiting_ws_snapshot_after_rest[symbol] = False
            self.book_subscription_status[symbol] = "UNCONFIRMED"
            self.trade_subscription_status[symbol] = "UNCONFIRMED"
            self.book_subscription_confirmed_at[symbol] = 0.0
            self.trade_subscription_confirmed_at[symbol] = 0.0
            self.snapshot_deadlines.pop(symbol, None)
            self.book_snapshot_status[symbol] = "WAITING_FOR_SUBSCRIPTION"
            self.book_resync_diagnostics[symbol] = {"attempts": 0, "last_reason": None,
                "last_attempt_at": None, "last_success_at": None, "last_ack_stage": None,
                "last_generation": None, "last_attempt_number": 0,
                "last_unsubscribe_req_id": None, "last_subscribe_req_id": None,
                "last_unsubscribe_ack_at": None, "last_subscribe_ack_at": None,
                "last_snapshot_at": None}
            self.wall_lineage_counters[symbol] = 0
            self.book_history[symbol] = deque(maxlen=self.config.book_history_limit)
            self.wall_history[symbol] = {s: deque(maxlen=self.config.wall_history_limit) for s in ("bid", "ask")}
            self.previous_walls[symbol] = {s: {} for s in ("bid", "ask")}
            self.wall_events[symbol] = deque(maxlen=1000)
            self.spoofing_events[symbol] = deque(maxlen=500)
            self.stop_hunt_events[symbol] = deque(maxlen=100)
            self.stop_hunt_event_keys[symbol] = set()
            self.wall_behavior_cache[symbol] = {"bid": [], "ask": [], "spoofing_suspicion": 0.0,
                                                 "spoofing_is_confirmed": False, "warnings": []}
        self.symbols = normalized
        self._reconfigure_history_limits()
        if changed and reconnect:
            self._subscription_revision += 1

    def _reconfigure_history_limits(self):
        """Estimate bounded internal-history memory; this is not a hard process-RSS cap."""
        if not self.symbols:
            self.estimated_history_memory_bytes = 0
            return
        # Leave 10% headroom for allocator variance and objects not represented
        # in the rolling-history estimate; this estimate is not a hard RSS cap.
        per_symbol_budget = (self.config.max_history_memory_mb * 1024 * 1024 * 0.90) / len(self.symbols)
        depth = min(self.config.depth, self.config.max_book_levels)
        book_sample_bytes = 32 * depth + BOOK_SAMPLE_OVERHEAD_BYTES
        # Include the live bid/ask dictionaries (price and size float objects,
        # hash-table slots and allocator slack), not just rolling history.
        fixed_bytes = (MEMORY_BASE_OVERHEAD_BYTES + 2 * self.config.max_book_levels * 192
                       + 2 * MAX_TRACKED_WALLS_PER_SIDE * WALL_ITEM_ESTIMATE_BYTES
                       + (RPI_BOOK_ESTIMATE_BYTES + RPI_DELTA_BUFFER_MEMORY_ESTIMATE_BYTES
                          if self.config.enable_rpi_orderbook else 0))
        usable = max(0.0, per_symbol_budget - fixed_bytes)
        # Reserve safe minimum histories first; distribute only the remaining
        # budget so lower bounds can never silently push the estimate over cap.
        minimum_history_bytes = (MIN_BOOK_HISTORY_SAMPLES * book_sample_bytes + 100 * TRADE_ITEM_ESTIMATE_BYTES
                                 + 2 * 10 * WALL_ITEM_ESTIMATE_BYTES + 40 * EVENT_ITEM_ESTIMATE_BYTES)
        if usable < minimum_history_bytes:
            raise ValueError(f"Configured history memory budget is too small for {len(self.symbols)} symbols; "
                             f"need at least {int((fixed_bytes + minimum_history_bytes) * len(self.symbols))} bytes")
        remaining = usable - minimum_history_bytes
        book_limit = min(self.config.book_history_limit, MIN_BOOK_HISTORY_SAMPLES + int((remaining * 0.45) // book_sample_bytes))
        trade_limit = min(self.config.trade_history_limit, 100 + int((remaining * 0.25) // TRADE_ITEM_ESTIMATE_BYTES))
        wall_limit = min(self.config.wall_history_limit, 10 + int((remaining * 0.15) // (2 * WALL_ITEM_ESTIMATE_BYTES)))
        event_slots = 40 + int((remaining * 0.15) // EVENT_ITEM_ESTIMATE_BYTES)
        wall_event_limit = max(10, min(1000, int(event_slots * 0.50)))
        spoof_event_limit = max(10, min(500, int(event_slots * 0.25)))
        stop_event_limit = max(10, min(100, event_slots - wall_event_limit - spoof_event_limit))
        estimate = 0
        for symbol in self.symbols:
            history = self.book_history[symbol]
            if history.maxlen != book_limit:
                self.book_history[symbol] = deque(history, maxlen=book_limit)
            self.effective_book_history_limit[symbol] = book_limit

            trades = self.trades[symbol]
            if trades.maxlen != trade_limit:
                retained = list(trades)[-trade_limit:]
                dropped = list(trades)[:-trade_limit]
                if dropped:
                    horizon_ms = int(max(60.0, self.config.stop_hunt_lookback_seconds) * 1000)
                    recent_dropped = [t.timestamp_ms for t in dropped if t.timestamp_ms > int(time.time()*1000)-horizon_ms]
                    if recent_dropped:
                        self.trade_history_incomplete_until_ms[symbol] = max(
                            self.trade_history_incomplete_until_ms.get(symbol, 0), max(recent_dropped) + horizon_ms)
                self.trades[symbol] = deque(retained, maxlen=trade_limit)
                retained_ids = [t.trade_id for t in retained if t.trade_id is not None]
                self.trade_ids[symbol] = deque(retained_ids, maxlen=trade_limit)
                self.trade_id_sets[symbol] = set(retained_ids)
            self.effective_trade_history_limit[symbol] = trade_limit

            for side in ("bid", "ask"):
                items = self.wall_history[symbol][side]
                if items.maxlen != wall_limit:
                    self.wall_history[symbol][side] = deque(items, maxlen=wall_limit)
            self.effective_wall_history_limit[symbol] = wall_limit

            if self.wall_events[symbol].maxlen != wall_event_limit:
                self.wall_events[symbol] = deque(self.wall_events[symbol], maxlen=wall_event_limit)
            if self.spoofing_events[symbol].maxlen != spoof_event_limit:
                self.spoofing_events[symbol] = deque(self.spoofing_events[symbol], maxlen=spoof_event_limit)
            if self.stop_hunt_events[symbol].maxlen != stop_event_limit:
                retained_events = list(self.stop_hunt_events[symbol])[-stop_event_limit:]
                self.stop_hunt_events[symbol] = deque(retained_events, maxlen=stop_event_limit)
                self.stop_hunt_event_keys[symbol] = {event.get("_event_key") for event in retained_events
                                                     if event.get("_event_key") is not None}
            self.effective_event_history_limit[symbol] = {
                "wall_events": wall_event_limit,
                "spoofing_events": spoof_event_limit,
                "stop_hunt_events": stop_event_limit,
            }
            estimate += fixed_bytes + book_limit * book_sample_bytes
            estimate += trade_limit * TRADE_ITEM_ESTIMATE_BYTES
            estimate += 2 * wall_limit * WALL_ITEM_ESTIMATE_BYTES
            estimate += (wall_event_limit + spoof_event_limit + stop_event_limit) * EVENT_ITEM_ESTIMATE_BYTES
        self.estimated_history_memory_bytes = int(estimate)
        if self.estimated_history_memory_bytes > self.config.max_history_memory_mb * 1024 * 1024:
            raise RuntimeError("Internal history-memory budget calculation exceeded configured limit")

    @_state_locked
    def _check_process_memory_budget(self, force=False):
        """Measure process RSS and shed optional history under sustained memory pressure."""
        now = time.monotonic()
        if (not force and self._last_process_memory_check_at and
                now - self._last_process_memory_check_at < self.config.process_memory_check_interval_seconds):
            return self._memory_pressure
        self._last_process_memory_check_at = now
        rss = process_rss_bytes()
        self._process_rss_bytes = rss
        if rss is None:
            # Unknown RSS is not evidence that memory is safe. Keep the engine
            # fail-closed until a real measurement becomes available.
            newly_unavailable = not self._memory_monitor_unavailable
            self._memory_monitor_unavailable = True
            self._memory_pressure = True
            if newly_unavailable:
                logger.error("Process RSS measurement unavailable; ORDERBOOK signals blocked fail-closed")
            return True
        self._memory_monitor_unavailable = False
        limit = int(self.config.max_process_memory_mb * 1024 * 1024)
        warning_limit = int(limit * 0.85)
        # Four one-way shedding stages avoid repeatedly halving histories at
        # every RSS polling interval while pressure remains in the same band.
        desired_stage = (4 if rss >= limit else 3 if rss >= int(limit * 0.95)
                         else 2 if rss >= int(limit * 0.90)
                         else 1 if rss >= warning_limit else 0)
        self._memory_pressure = rss >= limit
        if desired_stage > self._memory_shed_stage:
            shed_rounds = desired_stage - self._memory_shed_stage
            self._memory_shed_stage = desired_stage
            # Apply each crossed pressure stage, even if RSS jumps directly to
            # the hard limit between polling intervals.
            now_ms = int(time.time() * 1000)
            horizon_ms = int(max(60.0, self.config.stop_hunt_lookback_seconds) * 1000)
            for symbol in self.symbols:
                for _shed_round in range(shed_rounds):
                    # Reduce optional rolling histories and invalidate trade-dependent
                    # windows whenever recent trades are shed.
                    book = self.book_history[symbol]
                    if book.maxlen and book.maxlen > MIN_BOOK_HISTORY_SAMPLES:
                        keep = max(MIN_BOOK_HISTORY_SAMPLES, book.maxlen // 2)
                        self.book_history[symbol] = deque(list(book)[-keep:], maxlen=keep)
                    trades = self.trades[symbol]
                    if trades.maxlen and trades.maxlen > 500:
                        keep = max(100, trades.maxlen // 2)
                        retained = list(trades)[-keep:]
                        dropped = list(trades)[:-keep]
                        if any(t.timestamp_ms > now_ms - horizon_ms for t in dropped):
                            self.trade_history_incomplete_until_ms[symbol] = max(
                                self.trade_history_incomplete_until_ms.get(symbol, 0), now_ms + horizon_ms)
                        self.trades[symbol] = deque(retained, maxlen=keep)
                        retained_ids = [t.trade_id for t in retained if t.trade_id is not None]
                        self.trade_ids[symbol] = deque(retained_ids, maxlen=keep)
                        self.trade_id_sets[symbol] = set(retained_ids)
                    for side in ("bid", "ask"):
                        items = self.wall_history[symbol][side]
                        if items.maxlen and items.maxlen > 100:
                            keep = max(50, items.maxlen // 2)
                            self.wall_history[symbol][side] = deque(list(items)[-keep:], maxlen=keep)
                    # Events are capped already; keep only recent records under pressure.
                    for name, keep in (("wall_events", 100), ("spoofing_events", 50), ("stop_hunt_events", 20)):
                        items = getattr(self, name)[symbol]
                        if len(items) > keep:
                            getattr(self, name)[symbol] = deque(list(items)[-keep:], maxlen=keep)
                self.stop_hunt_event_keys[symbol] = {event.get("_event_key") for event in self.stop_hunt_events[symbol]
                                                     if event.get("_event_key") is not None}
                self.effective_book_history_limit[symbol] = self.book_history[symbol].maxlen
                self.effective_trade_history_limit[symbol] = self.trades[symbol].maxlen
                self.effective_wall_history_limit[symbol] = min(
                    self.wall_history[symbol]["bid"].maxlen, self.wall_history[symbol]["ask"].maxlen)
                self.effective_event_history_limit[symbol] = {
                    "wall_events": self.wall_events[symbol].maxlen,
                    "spoofing_events": self.spoofing_events[symbol].maxlen,
                    "stop_hunt_events": self.stop_hunt_events[symbol].maxlen}
            # Refresh the conservative retained-capacity estimate after shedding.
            depth = min(self.config.depth, self.config.max_book_levels)
            book_sample_bytes = 32 * depth + BOOK_SAMPLE_OVERHEAD_BYTES
            fixed_bytes = (MEMORY_BASE_OVERHEAD_BYTES + 2 * self.config.max_book_levels * 192
                           + 2 * MAX_TRACKED_WALLS_PER_SIDE * WALL_ITEM_ESTIMATE_BYTES
                           + (RPI_BOOK_ESTIMATE_BYTES + RPI_DELTA_BUFFER_MEMORY_ESTIMATE_BYTES
                          if self.config.enable_rpi_orderbook else 0))
            estimate = 0
            for symbol in self.symbols:
                estimate += fixed_bytes
                estimate += self.book_history[symbol].maxlen * book_sample_bytes
                estimate += self.trades[symbol].maxlen * TRADE_ITEM_ESTIMATE_BYTES
                estimate += sum(self.wall_history[symbol][side].maxlen for side in ("bid", "ask")) * WALL_ITEM_ESTIMATE_BYTES
                estimate += sum(getattr(self, name)[symbol].maxlen for name in ("wall_events", "spoofing_events", "stop_hunt_events")) * EVENT_ITEM_ESTIMATE_BYTES
            self.estimated_history_memory_bytes = int(estimate)
            if rss >= limit:
                logger.error("Process RSS %s reached/exceeded configured ORDERBOOK limit %s; optional histories reduced and signals fail-closed",
                             rss, limit)
            else:
                logger.warning("Process RSS %s reached memory-pressure stage %s (85%%/90%%/95%%/100%%); optional histories reduced proactively",
                               rss, desired_stage)
        else:
            self._memory_pressure = False
            if rss < int(limit * 0.80):
                self._memory_shed_stage = 0
        return self._memory_pressure

    @_state_locked
    def _reset_book_session(self, symbol):
        """Reset only on a new WS session, not on every exchange snapshot."""
        self.books[symbol].clear()
        self.book_history[symbol].clear()
        for side in ("bid", "ask"):
            self.wall_history[symbol][side].clear()
            self.previous_walls[symbol][side] = {}
        self.wall_events[symbol].clear(); self.spoofing_events[symbol].clear(); self.stop_hunt_events[symbol].clear()
        self.stop_hunt_event_keys[symbol].clear()
        self.wall_behavior_cache[symbol] = {"bid": [], "ask": [], "spoofing_suspicion": 0.0,
                                             "spoofing_is_confirmed": False,
                                             "warnings": ["Ожидание нового snapshot"]}
        self.trades[symbol].clear(); self.trade_ids[symbol].clear(); self.trade_id_sets[symbol].clear()
        self.trade_history_incomplete_until_ms[symbol] = 0
        self.trade_stream_started_at_ms[symbol] = None
        self.symbol_last_ws_rx_at[symbol] = 0.0
        self.book_last_ws_rx_at[symbol] = 0.0
        self.trade_last_ws_rx_at[symbol] = 0.0
        self.trade_message_last_ws_rx_at[symbol] = 0.0
        self.rpi_books[symbol] = {"bids": {}, "asks": {}, "update_id": None,
                                  "cross_sequence": None, "timestamp_ms": None,
                                  "received_at": 0.0, "synchronized": False}
        self.rpi_last_ws_rx_at[symbol] = 0.0
        self.rpi_awaiting_ws_snapshot_after_rest[symbol] = False
        self.rpi_snapshot_deadlines.pop(symbol, None)
        self.rpi_resync_buffering[symbol] = False
        self._clear_rpi_delta_buffer(symbol)
        self.rpi_resync_buffer_overflow[symbol] = False
        self.rpi_resync_started_rx[symbol] = 0.0
        self._rpi_resync_failures[symbol] = 0
        self.rpi_subscription_status[symbol] = "PENDING" if self.config.enable_rpi_orderbook else "DISABLED"
        self.rpi_subscription_confirmed_at[symbol] = 0.0
        self.awaiting_ws_snapshot_after_rest[symbol] = False
        self.book_subscription_status[symbol] = "PENDING"
        self.trade_subscription_status[symbol] = "PENDING"
        self.book_subscription_confirmed_at[symbol] = 0.0
        self.trade_subscription_confirmed_at[symbol] = 0.0
        self.snapshot_deadlines.pop(symbol, None)
        self.book_snapshot_status[symbol] = "WAITING_FOR_SUBSCRIPTION"

    @_state_locked
    def _apply_rest_snapshot(self, symbol, snapshot, symbol_epoch=None):
        """Atomically apply a REST snapshot only when it cannot roll back WS state.

        The HTTP request runs outside the state lock. At commit time we compare
        its update/sequence identifiers with the latest locally processed WS
        state. A REST response that lost the race is diagnostic-only and is not
        allowed to overwrite a newer book.
        """
        state = self.books.get(symbol)
        if (state is None or
                (symbol_epoch is not None and self._symbol_epochs.get(symbol) != symbol_epoch)):
            return {"applied": False, "reason": "Symbol was removed or recreated before REST snapshot commit"}
        if not isinstance(snapshot, dict) or snapshot.get("symbol") != symbol:
            return {"applied": False, "reason": "Invalid REST snapshot or symbol mismatch"}
        update_id = integer(snapshot.get("update_id"))
        sequence = integer(snapshot.get("cross_sequence"))
        timestamp = integer(snapshot.get("timestamp_ms"))
        if update_id is None or update_id <= 0 or sequence is None or sequence <= 0 or timestamp is None or timestamp <= 0:
            return {"applied": False, "reason": "REST snapshot has invalid update ID, cross sequence or timestamp"}
        age = (self._exchange_now_ms() - timestamp) / 1000.0
        if age > self.config.stale_after_seconds or age < -MAX_FUTURE_EVENT_SECONDS:
            return {"applied": False, "reason": "REST snapshot is stale or has a future timestamp"}
        def valid_rest_rows(rows):
            if not isinstance(rows, (list, tuple)) or not rows or len(rows) > self.config.depth:
                return False
            seen = set()
            for row in rows:
                if not isinstance(row, (list, tuple)) or len(row) != 2:
                    return False
                price, size = number(row[0]), number(row[1])
                if price is None or size is None or price <= 0 or size <= 0 or price in seen:
                    return False
                seen.add(price)
            return True
        raw_bids, raw_asks = snapshot.get("bids"), snapshot.get("asks")
        if not valid_rest_rows(raw_bids) or not valid_rest_rows(raw_asks):
            return {"applied": False, "reason": "REST snapshot contains malformed, duplicate or zero-size levels"}
        bids = parse_levels(raw_bids, True)
        asks = parse_levels(raw_asks, True)
        if (not bids or not asks or len(bids) > self.config.depth or len(asks) > self.config.depth
                or max(bids) >= min(asks)):
            return {"applied": False, "reason": "REST snapshot has invalid depth or crossed prices"}
        # REST orderbook `u` belongs to the 1000-level update-ID domain.
        # For shallower WS subscriptions, use the cross-sequence for ordering
        # and do not compare REST `u` with the local WS `u`.
        same_update_id_domain = (
            self.config.depth == 1000 or state.last_message_type == "rest_snapshot"
        )
        if state.cross_sequence is not None:
            if sequence < state.cross_sequence:
                return {"applied": False, "reason": "REST snapshot cross sequence is older than local state"}
            if (same_update_id_domain and sequence == state.cross_sequence
                    and state.update_id is not None and update_id != state.update_id):
                return {"applied": False, "reason": "REST snapshot update ID conflicts at identical cross sequence"}
        if same_update_id_domain and state.update_id is not None and update_id != 1:
            if update_id < state.update_id and (state.cross_sequence is None or sequence <= state.cross_sequence):
                return {"applied": False, "reason": "REST snapshot update ID regressed without a newer cross-sequence epoch"}
        if (same_update_id_domain and state.synchronized
                and update_id == state.update_id):
            if bids != state.bids or asks != state.asks:
                return {"applied": False, "reason": "REST snapshot content differs at the same update ID"}
            if sequence == state.cross_sequence:
                return {"applied": True,
                        "reason": "Local WS book already matches REST snapshot; existing live state preserved",
                        "unchanged": True, "update_id": update_id,
                        "cross_sequence": sequence, "timestamp_ms": timestamp}
        else:
            self._reset_book_epoch(symbol)
        received = time.monotonic()
        state.bids, state.asks = bids, asks
        state.update_id, state.cross_sequence = update_id, sequence
        state.timestamp_ms = timestamp
        state.matching_engine_timestamp_ms = None
        state.received_at = received
        state.event_age_at_receive_seconds = age
        state.synchronized = True
        state.last_message_type = "rest_snapshot"
        state.resync_count += 1
        self._trim_book(state)
        self._record_history(symbol, baseline=True)
        self._update_wall_tracking(symbol)
        # REST recovery must not masquerade as fresh WS-channel activity.
        # Require a post-resync WS book packet before any book signal is valid.
        self.book_last_ws_rx_at[symbol] = 0.0
        self.awaiting_ws_snapshot_after_rest[symbol] = True
        self.snapshot_deadlines[symbol] = time.monotonic() + self.config.subscription_timeout
        self.book_snapshot_status[symbol] = "READY_FROM_REST_WAITING_FOR_WS_SNAPSHOT"
        return {"applied": True, "reason": "REST snapshot atomically applied; waiting for fresh WS confirmation",
                "update_id": update_id, "cross_sequence": sequence, "timestamp_ms": timestamp}

    async def resync(self, symbol):
        """Fetch and atomically apply a sequence-checked REST recovery snapshot."""
        symbol = valid_symbol(symbol)
        if symbol not in self.books:
            raise ValueError("Unknown symbol")
        with self._state_lock:
            symbol_epoch = self._symbol_epochs.get(symbol, 0)
        snapshot = await asyncio.to_thread(get_rest_snapshot, symbol, self.config.depth,
                                           self.config.rest_timeout, self.config.rest_base_url)
        with self._state_lock:
            if symbol not in self.books or self._symbol_epochs.get(symbol) != symbol_epoch:
                return {"symbol": symbol, "resync": {
                    "applied": False, "reason": "Symbol was removed or recreated while the REST request was in flight"}}
        result = self._apply_rest_snapshot(symbol, snapshot, symbol_epoch=symbol_epoch)
        # A REST baseline is provisional: immediately request an authoritative
        # WS snapshot through the existing ACK-correlated targeted resubscribe.
        # The snapshot-deadline watchdog remains the fallback if scheduling is
        # unavailable; this avoids waiting for the timeout on a healthy socket.
        resubscribe_scheduled = False
        if result.get("applied"):
            with self._state_lock:
                needs_ws_confirmation = self.awaiting_ws_snapshot_after_rest.get(symbol, False)
            if needs_ws_confirmation:
                resubscribe_scheduled = self._schedule_book_resync(symbol)
        return {**snapshot, "resync": result,
                "ws_resubscribe_scheduled": resubscribe_scheduled}

    def _reset_book_epoch(self, symbol):
        """Discard book-derived baselines after an exchange service reset without fabricating removals."""
        self.book_history[symbol].clear()
        for side in ("bid", "ask"):
            self.wall_history[symbol][side].clear()
            self.previous_walls[symbol][side] = {}
        self.wall_events[symbol].clear()
        self.spoofing_events[symbol].clear()
        self.stop_hunt_events[symbol].clear()
        self.stop_hunt_event_keys[symbol].clear()
        self.wall_behavior_cache[symbol] = {
            "bid": [], "ask": [], "spoofing_suspicion": 0.0,
            "spoofing_is_confirmed": False,
            "warnings": ["Биржа перезапустила поток стакана; создан новый baseline"],
        }

    def _invalidate_book(self, state, reason):
        state.synchronized = False
        logger.warning("Orderbook invalidated %s: %s", state.symbol, reason)

    def _trim_book(self, state):
        # The live book must never contain more levels than the subscribed channel.
        maximum = min(self.config.depth, self.config.max_book_levels)
        if len(state.bids) > maximum:
            prices = sorted(state.bids, reverse=True)[:maximum]
            state.bids = {p: state.bids[p] for p in prices}
        if len(state.asks) > maximum:
            prices = sorted(state.asks)[:maximum]
            state.asks = {p: state.asks[p] for p in prices}

    @_state_locked
    def process_orderbook_message(self, message):
        if not isinstance(message, dict):
            return False
        parts = str(message.get("topic", "")).split(".")
        if len(parts) != 3 or parts[0] != "orderbook" or integer(parts[1]) != self.config.depth:
            return False
        symbol = valid_symbol(parts[2]); state = self.books.get(symbol)
        if state is None:
            return False
        data = message.get("data")
        if not isinstance(data, dict) or str(data.get("s", "")).upper() != symbol:
            self._invalidate_book(state, "Invalid message data or symbol mismatch")
            return False
        msg_type = str(message.get("type", "")).lower()
        if msg_type not in ("snapshot", "delta"):
            return False
        update_id, sequence = integer(data.get("u")), integer(data.get("seq"))
        timestamp = integer(message.get("ts"))
        now_ms = self._exchange_now_ms()
        if update_id is None or update_id <= 0 or sequence is None or sequence <= 0 or timestamp is None or timestamp <= 0:
            self._invalidate_book(state, "Missing or invalid update ID, cross sequence or event timestamp")
            return False
        age = (self._exchange_now_ms() - timestamp) / 1000.0
        if age > MAX_EVENT_AGE_SECONDS or age < -MAX_FUTURE_EVENT_SECONDS:
            if age < -MAX_FUTURE_EVENT_SECONDS:
                self.event_age_diagnostics["future_rejected"] += 1
            else:
                self.event_age_diagnostics["stale_rejected"] += 1
                self.event_age_diagnostics["last_stale_age_seconds"] = round(age, 3)
            self._invalidate_book(state, "Event timestamp outside limits")
            self.book_snapshot_status[symbol] = "SNAPSHOT_REQUIRED_STALE_EVENT"
            return False
        if age > self.config.stale_after_seconds:
            self.event_age_diagnostics["stale_rejected"] += 1
            self.event_age_diagnostics["last_stale_age_seconds"] = round(age, 3)
            self._invalidate_book(
                state,
                f"Stale orderbook event age={age:.3f}s threshold={self.config.stale_after_seconds:.3f}s; fresh snapshot required",
            )
            self.book_snapshot_status[symbol] = "SNAPSHOT_REQUIRED_STALE_EVENT"
            return False
        cts = integer(message.get("cts"))
        if cts is not None and (cts <= 0 or cts > now_ms + 30000):
            cts = None
        received_mono = time.monotonic()

        if msg_type == "snapshot":
            raw_bids, raw_asks = data.get("b"), data.get("a")
            if (not isinstance(raw_bids, (list, tuple)) or not isinstance(raw_asks, (list, tuple))
                    or len(raw_bids) > self.config.depth or len(raw_asks) > self.config.depth):
                self._invalidate_book(state, "Snapshot depth exceeds requested channel depth")
                return False
            bids, asks = parse_levels(raw_bids, True), parse_levels(raw_asks, True)
            # Snapshot rows must be unique and strictly positive; zero-size
            # rows are delta deletions, not valid snapshot levels.
            def valid_snapshot_rows(rows):
                prices = []
                for row in rows:
                    if not isinstance(row, (list, tuple)) or len(row) != 2:
                        return False
                    price, size = number(row[0]), number(row[1])
                    if price is None or size is None or price <= 0 or size <= 0:
                        return False
                    prices.append(price)
                return len(prices) == len(set(prices))
            if (not valid_snapshot_rows(raw_bids) or not valid_snapshot_rows(raw_asks)
                    or not bids or not asks or max(bids) >= min(asks)):
                self._invalidate_book(state, "Empty, malformed or crossed snapshot")
                return False
            was_synchronized = state.synchronized
            previous_update_id, previous_sequence = state.update_id, state.cross_sequence
            # Within one already-established WS channel epoch, an unchanged
            # update ID cannot describe different book contents. `seq` is a
            # cross-sequence and may advance independently; it must not be used
            # to legitimize changed levels under the same channel update ID.
            # During REST -> WS handover this check is intentionally deferred:
            # REST `u` corresponds to the 1000-level stream and may differ from
            # the subscribed depth's update-ID domain.
            if (was_synchronized
                    and not self.awaiting_ws_snapshot_after_rest.get(symbol, False)
                    and update_id == previous_update_id
                    and (bids != state.bids or asks != state.asks)):
                self._invalidate_book(state, "Snapshot content changed without update ID advance")
                self.book_snapshot_status[symbol] = "SNAPSHOT_REQUIRED_UPDATE_ID_CONFLICT"
                return False
            if previous_sequence is not None and sequence < previous_sequence:
                if self.awaiting_ws_snapshot_after_rest.get(symbol, False):
                    self.book_snapshot_status[symbol] = "WAITING_FOR_WS_SNAPSHOT_AFTER_REST"
                else:
                    self._invalidate_book(state, "Snapshot cross sequence regressed")
                    self.book_snapshot_status[symbol] = "SNAPSHOT_REQUIRED_SEQUENCE_REGRESSION"
                return False
            rest_ws_update_ids_comparable = not (
                self.awaiting_ws_snapshot_after_rest.get(symbol, False)
                and self.config.depth != 1000
                and state.last_message_type == "rest_snapshot"
            )
            if (rest_ws_update_ids_comparable
                    and previous_sequence is not None and sequence == previous_sequence
                    and previous_update_id is not None and update_id != previous_update_id):
                self._invalidate_book(state, "Snapshot update ID conflicts at identical cross sequence")
                self.book_snapshot_status[symbol] = "SNAPSHOT_REQUIRED_SEQUENCE_CONFLICT"
                return False
            if self.awaiting_ws_snapshot_after_rest.get(symbol, False):
                if (rest_ws_update_ids_comparable and previous_update_id is not None
                        and update_id < previous_update_id
                        and (previous_sequence is None or sequence <= previous_sequence)):
                    self.book_snapshot_status[symbol] = "WAITING_FOR_WS_SNAPSHOT_AFTER_REST"
                    return False
            # u=1 is Bybit's explicit service-restart marker. A lower u with
            # a strictly newer cross sequence is accepted as a new epoch.
            if rest_ws_update_ids_comparable and previous_update_id is not None and update_id != 1:
                if (update_id < previous_update_id
                        and (previous_sequence is None or sequence <= previous_sequence)):
                    self._invalidate_book(state, "Snapshot update ID regressed without newer cross sequence")
                    self.book_snapshot_status[symbol] = "SNAPSHOT_REQUIRED_SEQUENCE_REGRESSION"
                    return False
            same_version = (was_synchronized and update_id == previous_update_id
                            and (sequence is None or previous_sequence is None or sequence == previous_sequence))
            if same_version:
                # Depth-1 channels periodically resend the same snapshot when
                # the book has not changed. It is a heartbeat, not a new wall
                # observation or a new book epoch.
                if bids != state.bids or asks != state.asks:
                    self._invalidate_book(state, "Snapshot content changed without update/sequence advance")
                    return False
                state.timestamp_ms, state.matching_engine_timestamp_ms = timestamp, cts
                state.received_at, state.last_message_type = received_mono, "snapshot"
                state.event_age_at_receive_seconds = age
                self.book_last_ws_rx_at[symbol] = received_mono
                self.symbol_last_ws_rx_at[symbol] = max(self.symbol_last_ws_rx_at.get(symbol, 0.0), received_mono)
                if self.book_subscription_status.get(symbol) in (None, "UNCONFIRMED", "PENDING"):
                    self.book_subscription_status[symbol] = "OBSERVED"
                self.snapshot_deadlines.pop(symbol, None)
                self.book_snapshot_status[symbol] = "READY"
                self.awaiting_ws_snapshot_after_rest[symbol] = False
                self._record_history(symbol)
                return True

            # For depth 1, Bybit publishes a full snapshot on every book change.
            # Advancing identifiers are normal updates and must preserve rolling
            # analytics history. For deeper channels, replacement snapshots after
            # invalidation or an identifier change start a fresh analytical epoch.
            normal_depth1_update = (
                self.config.depth == 1 and was_synchronized
                and not self.awaiting_ws_snapshot_after_rest.get(symbol, False)
                and previous_update_id is not None and previous_sequence is not None
                and update_id >= previous_update_id and sequence >= previous_sequence
                and (update_id > previous_update_id or sequence > previous_sequence)
            )
            epoch_reset = (previous_update_id is not None and not normal_depth1_update and
                           (not was_synchronized or update_id != previous_update_id or
                            (previous_sequence is not None and sequence != previous_sequence)))
            if epoch_reset:
                self._reset_book_epoch(symbol)
            state.bids, state.asks = bids, asks
            state.update_id, state.cross_sequence = update_id, sequence
            state.timestamp_ms, state.matching_engine_timestamp_ms = timestamp, cts
            state.received_at, state.synchronized = received_mono, True
            state.event_age_at_receive_seconds = age
            self.book_last_ws_rx_at[symbol] = received_mono
            self.symbol_last_ws_rx_at[symbol] = max(self.symbol_last_ws_rx_at.get(symbol, 0.0), received_mono)
            if self.book_subscription_status.get(symbol) in (None, "UNCONFIRMED", "PENDING"):
                self.book_subscription_status[symbol] = "OBSERVED"
            state.last_message_type = "snapshot"
            if epoch_reset or not was_synchronized:
                state.resync_count += 1
            self.snapshot_deadlines.pop(symbol, None)
            self.book_snapshot_status[symbol] = "READY"
            self.awaiting_ws_snapshot_after_rest[symbol] = False
            self._trim_book(state)
            self._record_history(symbol, baseline=not bool(self.book_history[symbol]))
            self._update_wall_tracking(symbol)
            return True

        if self.awaiting_ws_snapshot_after_rest.get(symbol, False):
            # A REST snapshot is only a provisional recovery baseline. A delta
            # cannot prove that the WS stream and REST snapshot share the same
            # update epoch. Wait for an authoritative WS snapshot first.
            self.book_snapshot_status[symbol] = "WAITING_FOR_WS_SNAPSHOT_AFTER_REST"
            return False
        if not state.synchronized:
            return False
        if update_id == 1:
            self._invalidate_book(state, "Update ID reset; new snapshot required")
            return False
        # Check both monotonic identifiers before classifying a packet as old.
        # Otherwise a regressed u can be silently ignored even when seq proves
        # that it is not an old duplicate.
        if state.cross_sequence is not None and sequence < state.cross_sequence:
            self._invalidate_book(state, "Cross sequence regressed")
            self.book_snapshot_status[symbol] = "SNAPSHOT_REQUIRED_SEQUENCE_REGRESSION"
            return False
        if state.update_id is not None and update_id <= state.update_id:
            if state.cross_sequence is not None and sequence > state.cross_sequence:
                self._invalidate_book(state, "Update ID did not advance while cross sequence advanced")
                self.book_snapshot_status[symbol] = "SNAPSHOT_REQUIRED_SEQUENCE_CONFLICT"
                return False
            return False  # consistent duplicate/old packet
        raw_bid_updates, raw_ask_updates = data.get("b"), data.get("a")
        if (not isinstance(raw_bid_updates, (list, tuple)) or not isinstance(raw_ask_updates, (list, tuple))
                or len(raw_bid_updates) > self.config.max_book_levels
                or len(raw_ask_updates) > self.config.max_book_levels):
            self._invalidate_book(state, "Delta update count exceeds safety limit")
            return False
        bid_updates, ask_updates = parse_delta_updates(raw_bid_updates), parse_delta_updates(raw_ask_updates)
        if bid_updates is None or ask_updates is None:
            self._invalidate_book(state, "Malformed delta")
            return False
        new_bids, new_asks = apply_updates_copy(state.bids, bid_updates), apply_updates_copy(state.asks, ask_updates)
        if (not new_bids or not new_asks or max(new_bids) >= min(new_asks)
                or not _finite_book_notional(new_bids) or not _finite_book_notional(new_asks)):
            self._invalidate_book(state, "Empty, crossed or numerically overflowing book after delta")
            return False
        state.bids, state.asks = new_bids, new_asks
        state.update_id = update_id
        if sequence is not None:
            state.cross_sequence = sequence
        state.timestamp_ms, state.matching_engine_timestamp_ms = timestamp, cts
        state.received_at, state.last_message_type = received_mono, "delta"
        state.event_age_at_receive_seconds = age
        self.book_last_ws_rx_at[symbol] = received_mono
        self.symbol_last_ws_rx_at[symbol] = max(self.symbol_last_ws_rx_at.get(symbol, 0.0), received_mono)
        if self.book_subscription_status.get(symbol) in (None, "UNCONFIRMED", "PENDING"):
            self.book_subscription_status[symbol] = "OBSERVED"
        self._trim_book(state)
        self._record_history(symbol)
        self._update_wall_tracking(symbol)
        return True

    def _clear_rpi_delta_buffer(self, symbol):
        buffer = self.rpi_delta_buffers.get(symbol)
        if buffer is not None:
            buffer.clear()
        self.rpi_delta_buffer_bytes[symbol] = 0

    @_state_locked
    def _apply_rpi_rest_snapshot(self, symbol, snapshot, started_ws_rx=None, symbol_epoch=None):
        """Reconcile an RPI REST snapshot with deltas buffered during its request."""
        symbol = valid_symbol(symbol)
        if (symbol not in self.rpi_books
                or (symbol_epoch is not None and self._symbol_epochs.get(symbol) != symbol_epoch)
                or not isinstance(snapshot, dict) or snapshot.get("symbol") != symbol):
            return {"applied": False, "reason": "Invalid, expired-generation or mismatched RPI REST snapshot"}
        state = self.rpi_books[symbol]
        started_ws_rx = (self.rpi_resync_started_rx.get(symbol, 0.0)
                         if started_ws_rx is None else float(started_ws_rx))

        # If a new WS snapshot arrived while HTTP was in flight, it supersedes
        # the REST response. Any later deltas were applied to that WS baseline.
        if (state.get("synchronized") and self.rpi_last_ws_rx_at.get(symbol, 0.0) > started_ws_rx):
            self.rpi_resync_buffering[symbol] = False
            self._clear_rpi_delta_buffer(symbol)
            self.rpi_resync_buffer_overflow[symbol] = False
            self.rpi_snapshot_deadlines.pop(symbol, None)
            self.rpi_awaiting_ws_snapshot_after_rest[symbol] = False
            self.rpi_subscription_status[symbol] = "OBSERVED"
            return {"applied": True, "reason": "A newer WS snapshot superseded the REST response"}

        update_id = integer(snapshot.get("update_id"))
        sequence = integer(snapshot.get("cross_sequence"))
        timestamp = integer(snapshot.get("timestamp_ms"))
        if (update_id is None or update_id <= 0 or sequence is None or sequence <= 0
                or timestamp is None or timestamp <= 0):
            return {"applied": False, "reason": "Invalid RPI REST identifiers or timestamp"}
        age = (self._exchange_now_ms() - timestamp) / 1000.0
        if age > self.config.stale_after_seconds or age < -MAX_FUTURE_EVENT_SECONDS:
            return {"applied": False, "reason": "RPI REST snapshot is stale or future-dated"}

        def parse_side(rows):
            if not isinstance(rows, (list, tuple)) or not rows or len(rows) > 50:
                return None
            result, seen = {}, set()
            for row in rows:
                if not isinstance(row, (list, tuple)) or len(row) != 3:
                    return None
                price, non_rpi, rpi = number(row[0]), number(row[1]), number(row[2])
                if (price is None or non_rpi is None or rpi is None or price <= 0
                        or non_rpi < 0 or rpi < 0 or price in seen
                        or (non_rpi == 0 and rpi == 0)):
                    return None
                if not math.isfinite(non_rpi + rpi):
                    return None
                seen.add(price)
                result[price] = [non_rpi, rpi]
            return result if _finite_rpi_book(result) else None

        bids, asks = parse_side(snapshot.get("bids")), parse_side(snapshot.get("asks"))
        if not bids or not asks or max(bids) >= min(asks):
            return {"applied": False, "reason": "Malformed, empty or crossed RPI REST snapshot"}
        old_sequence = state.get("cross_sequence")
        old_update_id = state.get("update_id")
        if old_sequence is not None:
            if sequence < old_sequence:
                return {"applied": False, "reason": "RPI REST cross sequence is older than local state"}
            if sequence == old_sequence and old_update_id is not None and update_id != old_update_id:
                return {"applied": False, "reason": "RPI REST update ID conflicts at identical cross sequence"}
        if old_update_id is not None and update_id != 1:
            if update_id < old_update_id and (old_sequence is None or sequence <= old_sequence):
                return {"applied": False, "reason": "RPI REST update ID regressed without newer cross sequence"}
        if (state.get("synchronized") and update_id == state.get("update_id")
                and sequence == state.get("cross_sequence")
                and (bids != state.get("bids") or asks != state.get("asks"))):
            return {"applied": False, "reason": "RPI REST content differs at identical version"}
        if self.rpi_resync_buffer_overflow.get(symbol, False):
            return {"applied": False, "reason": "RPI delta buffer overflow; snapshot cannot be reconciled safely"}

        buffered = list(self.rpi_delta_buffers[symbol])
        self.rpi_resync_buffering[symbol] = False
        self._clear_rpi_delta_buffer(symbol)
        self.rpi_resync_buffer_overflow[symbol] = False
        state.update({"bids": bids, "asks": asks, "update_id": update_id,
                      "cross_sequence": sequence, "timestamp_ms": timestamp,
                      "received_at": time.monotonic(), "synchronized": True,
                      "last_message_type": "rest_snapshot"})
        self.rpi_awaiting_ws_snapshot_after_rest[symbol] = False
        self.rpi_snapshot_deadlines.pop(symbol, None)

        replayed = 0
        for buffered_item in buffered:
            if (not isinstance(buffered_item, dict) or "message" not in buffered_item
                    or not isinstance(buffered_item.get("received_mono"), (int, float))):
                state["synchronized"] = False
                return {"applied": False, "reason": "Malformed buffered RPI delta envelope"}
            delta = buffered_item["message"]
            delta_data = delta.get("data", {}) if isinstance(delta, dict) else {}
            delta_seq = integer(delta_data.get("seq")) if isinstance(delta_data, dict) else None
            delta_u = integer(delta_data.get("u")) if isinstance(delta_data, dict) else None
            if delta_seq is None or delta_u is None:
                state["synchronized"] = False
                return {"applied": False, "reason": "Malformed buffered RPI delta"}
            # Match the live RPI validator exactly: u is the per-stream
            # sequential Update ID; seq is a cross-sequence and may remain
            # unchanged for a newer u. Older/equal pairs are duplicates, while
            # a newer seq without a newer u is contradictory.
            if delta_u <= state["update_id"]:
                if delta_seq > state["cross_sequence"]:
                    state["synchronized"] = False
                    return {"applied": False,
                            "reason": "Buffered RPI delta advances cross sequence without advancing update ID"}
                continue
            if delta_seq < state["cross_sequence"]:
                state["synchronized"] = False
                return {"applied": False,
                        "reason": "Buffered RPI delta cross sequence regressed"}
            if not self.process_rpi_orderbook_message(
                    delta, _validated_replay=True,
                    _received_mono=float(buffered_item["received_mono"]),
                    _event_age_at_receive_seconds=number(buffered_item.get("event_age_seconds"))):
                state["synchronized"] = False
                return {"applied": False, "reason": "Buffered RPI delta replay failed; another snapshot is required"}
            replayed += 1

        if not state.get("synchronized"):
            return {"applied": False, "reason": "RPI book lost synchronization during delta replay"}
        self.rpi_subscription_status[symbol] = "OBSERVED" if replayed else "REST_RECOVERED"
        self._rpi_resync_failures[symbol] = 0
        return {"applied": True,
                "reason": "RPI REST snapshot reconciled with buffered WebSocket deltas",
                "update_id": state["update_id"], "cross_sequence": state["cross_sequence"],
                "buffered_deltas_replayed": replayed}

    async def resync_rpi(self, symbol):
        """Fetch RPI REST snapshot while buffering WS deltas for race-free reconciliation."""
        symbol = valid_symbol(symbol)
        if symbol not in self.rpi_books:
            raise ValueError("Unknown symbol")
        symbol_epoch = self._symbol_epochs.get(symbol, 0)
        with self._state_lock:
            if self._symbol_epochs.get(symbol) != symbol_epoch or symbol not in self.rpi_books:
                return {"symbol": symbol, "resync": {"applied": False, "reason": "Symbol generation changed before RPI resync"}}
            started_ws_rx = self.rpi_last_ws_rx_at.get(symbol, 0.0)
            self.rpi_resync_started_rx[symbol] = started_ws_rx
            self.rpi_resync_buffering[symbol] = True
            self._clear_rpi_delta_buffer(symbol)
            self.rpi_resync_buffer_overflow[symbol] = False
            self.rpi_books[symbol]["synchronized"] = False
            self.rpi_subscription_status[symbol] = "REST_RESYNC_IN_PROGRESS"
        try:
            snapshot = await asyncio.to_thread(get_rpi_rest_snapshot, symbol,
                                               self.config.rest_timeout, self.config.rest_base_url)
        except asyncio.CancelledError:
            with self._state_lock:
                if symbol in self.rpi_books and self._symbol_epochs.get(symbol) == symbol_epoch:
                    self.rpi_resync_buffering[symbol] = False
                    self._clear_rpi_delta_buffer(symbol)
            raise
        except Exception:
            with self._state_lock:
                if symbol not in self.rpi_books or self._symbol_epochs.get(symbol) != symbol_epoch:
                    raise
                state = self.rpi_books[symbol]
                if state.get("synchronized") and self.rpi_last_ws_rx_at.get(symbol, 0.0) > started_ws_rx:
                    self.rpi_resync_buffering[symbol] = False
                    self._clear_rpi_delta_buffer(symbol)
                    self.rpi_resync_buffer_overflow[symbol] = False
                    self.rpi_snapshot_deadlines.pop(symbol, None)
                    self.rpi_subscription_status[symbol] = "OBSERVED"
                    return {"symbol": symbol, "resync": {"applied": True,
                            "reason": "WS snapshot recovered the RPI book while REST request failed"}}
                self.rpi_resync_buffering[symbol] = False
                self._clear_rpi_delta_buffer(symbol)
            raise
        if symbol not in self.rpi_books or self._symbol_epochs.get(symbol) != symbol_epoch:
            return {"symbol": symbol, "resync": {
                "applied": False, "reason": "Symbol was removed or recreated while the RPI REST request was in flight"}}
        result = self._apply_rpi_rest_snapshot(symbol, snapshot, started_ws_rx, symbol_epoch)
        if not result.get("applied"):
            with self._state_lock:
                if symbol in self.rpi_books and self._symbol_epochs.get(symbol) == symbol_epoch:
                    self.rpi_resync_buffering[symbol] = False
                    self._clear_rpi_delta_buffer(symbol)
                    self.rpi_resync_buffer_overflow[symbol] = False
                    self.rpi_books[symbol]["synchronized"] = False
                    self.rpi_subscription_status[symbol] = "REST_RESYNC_REJECTED"
            raise RuntimeError(result.get("reason", "RPI REST snapshot was not applied"))
        return {**snapshot, "resync": result}

    def _schedule_rpi_resync(self, symbol):
        """Schedule isolated RPI recovery on the engine loop; never tear down core L2."""
        if (not self.config.enable_rpi_orderbook or symbol not in self.rpi_books
                or self._loop is None or self.stop_event.is_set()):
            return False
        symbol_epoch = self._symbol_epochs.get(symbol, 0)
        existing = self._rpi_resync_tasks.get(symbol)
        if existing is not None and not existing.done():
            return True
        def create_task():
            if (symbol not in self.rpi_books or self._symbol_epochs.get(symbol) != symbol_epoch
                    or self.stop_event.is_set()):
                return
            current = self._rpi_resync_tasks.get(symbol)
            if current is None or current.done():
                self._rpi_resync_tasks[symbol] = self._loop.create_task(
                    self._rpi_resync_worker(symbol, symbol_epoch))
        try:
            if threading.get_ident() == self._loop_thread_id:
                create_task()
            else:
                self._loop.call_soon_threadsafe(create_task)
            return True
        except RuntimeError:
            return False

    async def _rpi_resync_worker(self, symbol, symbol_epoch=None):
        """Bounded retry worker; failures affect RPI only, never the main orderbook."""
        if symbol_epoch is None:
            symbol_epoch = self._symbol_epochs.get(symbol, 0)
        try:
            for attempt in range(3):
                if (self.stop_event.is_set() or symbol not in self.rpi_books
                        or self._symbol_epochs.get(symbol) != symbol_epoch):
                    return
                with self._state_lock:
                    self.rpi_subscription_status[symbol] = "REST_RESYNC_IN_PROGRESS"
                    self.rpi_books[symbol]["synchronized"] = False
                try:
                    await self.resync_rpi(symbol)
                    return
                except asyncio.CancelledError:
                    raise
                except Exception as exc:
                    with self._state_lock:
                        if symbol not in self.rpi_books or self._symbol_epochs.get(symbol) != symbol_epoch:
                            return
                        self._rpi_resync_failures[symbol] = self._rpi_resync_failures.get(symbol, 0) + 1
                        self.rpi_subscription_status[symbol] = "REST_RESYNC_FAILED"
                        self.rpi_snapshot_deadlines[symbol] = time.monotonic() + min(30.0, 2.0 ** (attempt + 1))
                    logger.warning("RPI REST resync failed for %s (attempt %s/3): %s",
                                   symbol, attempt + 1, exc)
                    if attempt < 2:
                        await asyncio.sleep(min(2 ** attempt, 4))
        finally:
            with self._state_lock:
                current = self._rpi_resync_tasks.get(symbol)
                if current is asyncio.current_task():
                    self._rpi_resync_tasks.pop(symbol, None)

    @_state_locked
    def process_rpi_orderbook_message(self, message, _validated_replay=False,
                                       _received_mono=None, _event_age_at_receive_seconds=None):
        """Process RPI messages while preserving original receive time during validated replay."""
        if not self.config.enable_rpi_orderbook or not isinstance(message, dict):
            return False
        parts = str(message.get("topic", "")).split(".")
        if len(parts) != 3 or parts[0] != "orderbook" or parts[1] != "rpi":
            return False
        symbol = valid_symbol(parts[2])
        if symbol not in self.rpi_books:
            return False
        state = self.rpi_books[symbol]
        if _validated_replay:
            if _received_mono is None or _event_age_at_receive_seconds is None:
                return False
            try:
                received_mono = float(_received_mono)
                age = float(_event_age_at_receive_seconds)
            except (TypeError, ValueError, OverflowError):
                return False
            if (not math.isfinite(received_mono) or not math.isfinite(age)
                    or received_mono <= 0 or received_mono > time.monotonic()
                    or age < -MAX_FUTURE_EVENT_SECONDS
                    or age > self.config.stale_after_seconds):
                return False
        else:
            received_mono = time.monotonic()
            age = None
        data = message.get("data")
        def invalidate(status):
            state["synchronized"] = False
            if self.rpi_resync_buffering.get(symbol, False):
                self.rpi_resync_buffer_overflow[symbol] = True
            self.rpi_subscription_status[symbol] = status
            return False
        if not isinstance(data, dict) or str(data.get("s", "")).upper() != symbol:
            return invalidate("INVALID_DATA_RESYNC_REQUIRED")
        msg_type = str(message.get("type", "")).lower()
        if msg_type not in ("snapshot", "delta"):
            return False
        update_id, sequence = integer(data.get("u")), integer(data.get("seq"))
        timestamp = integer(message.get("ts"))
        now_ms = self._exchange_now_ms()
        if (update_id is None or update_id <= 0 or sequence is None or sequence <= 0
                or timestamp is None or timestamp <= 0):
            return invalidate("INVALID_SEQUENCE_OR_TIMESTAMP_RESYNC_REQUIRED")
        if not _validated_replay:
            age = (now_ms - timestamp) / 1000.0
            if age > self.config.stale_after_seconds or age < -MAX_FUTURE_EVENT_SECONDS:
                return invalidate("STALE_RESYNC_REQUIRED")

        def parse_rows(rows, snapshot=False):
            if not isinstance(rows, (list, tuple)) or len(rows) > 50:
                return None
            parsed, seen = [], set()
            for row in rows:
                if not isinstance(row, (list, tuple)) or len(row) != 3:
                    return None
                price, non_rpi, rpi = number(row[0]), number(row[1]), number(row[2])
                if (price is None or non_rpi is None or rpi is None or price <= 0
                        or non_rpi < 0 or rpi < 0 or price in seen
                        or (snapshot and non_rpi == 0 and rpi == 0)):
                    return None
                if not math.isfinite(non_rpi + rpi):
                    return None
                seen.add(price)
                parsed.append((price, non_rpi, rpi))
            candidate = {price: [non_rpi, rpi] for price, non_rpi, rpi in parsed
                         if non_rpi > 0 or rpi > 0}
            return parsed if _finite_rpi_book(candidate) else None

        bids = parse_rows(data.get("b"), snapshot=(msg_type == "snapshot"))
        asks = parse_rows(data.get("a"), snapshot=(msg_type == "snapshot"))
        if bids is None or asks is None:
            return invalidate("MALFORMED_LEVELS_RESYNC_REQUIRED")

        # While REST is in flight, retain only the fields required to replay
        # validated RPI deltas. Bybit messages may contain additional metadata;
        # copying/serializing it inflated the per-symbol buffer and caused
        # avoidable overflows during slow public-RPC responses.
        if msg_type == "delta" and self.rpi_resync_buffering.get(symbol, False):
            buffer = self.rpi_delta_buffers[symbol]
            compact_message = {
                "topic": f"orderbook.rpi.{symbol}",
                "type": "delta",
                "ts": timestamp,
                "data": {
                    "s": symbol,
                    "u": update_id,
                    "seq": sequence,
                    "b": [[price, non_rpi, rpi] for price, non_rpi, rpi in bids],
                    "a": [[price, non_rpi, rpi] for price, non_rpi, rpi in asks],
                },
            }
            try:
                message_bytes = len(json.dumps(
                    compact_message, separators=(",", ":"), ensure_ascii=True
                ).encode("ascii"))
            except (TypeError, ValueError, UnicodeError):
                return invalidate("UNSERIALIZABLE_BUFFERED_DELTA_RESYNC_REQUIRED")
            current_bytes = self.rpi_delta_buffer_bytes.get(symbol, 0)
            if (len(buffer) >= buffer.maxlen or
                    current_bytes + message_bytes > RPI_DELTA_BUFFER_MAX_BYTES):
                self.rpi_resync_buffer_overflow[symbol] = True
                self.rpi_subscription_status[symbol] = "RESYNC_BUFFER_OVERFLOW"
                return False
            buffer.append({
                "message": compact_message,
                "received_mono": received_mono,
                "event_age_seconds": age,
            })
            self.rpi_delta_buffer_bytes[symbol] = current_bytes + message_bytes
            return False

        awaiting_rest_confirmation = self.rpi_awaiting_ws_snapshot_after_rest.get(symbol, False)
        if msg_type == "snapshot":
            if (not awaiting_rest_confirmation and state.get("synchronized")
                    and update_id == state.get("update_id")):
                current_bids, current_asks = state.get("bids", {}), state.get("asks", {})
                incoming_bids = {p: [n, r] for p, n, r in bids if n > 0 or r > 0}
                incoming_asks = {p: [n, r] for p, n, r in asks if n > 0 or r > 0}
                if incoming_bids != current_bids or incoming_asks != current_asks:
                    return invalidate("SNAPSHOT_CONTENT_CHANGED_WITHOUT_UPDATE_ID_ADVANCE_RESYNC_REQUIRED")
            if awaiting_rest_confirmation:
                base_update = state.get("update_id")
                base_sequence = state.get("cross_sequence")
                if base_sequence is not None and sequence < base_sequence:
                    self.rpi_subscription_status[symbol] = "WAITING_FOR_FRESH_WS_SNAPSHOT"
                    return False
                if (base_sequence is not None and sequence == base_sequence
                        and base_update is not None and update_id != base_update):
                    return invalidate("REST_WS_VERSION_CONFLICT_RESYNC_REQUIRED")
                if (base_update is not None and update_id < base_update
                        and (base_sequence is None or sequence <= base_sequence)):
                    self.rpi_subscription_status[symbol] = "WAITING_FOR_FRESH_WS_SNAPSHOT"
                    return False
                if (base_update == update_id and base_sequence == sequence):
                    rest_bids, rest_asks = state.get("bids", {}), state.get("asks", {})
                    ws_bids = {p: [n, r] for p, n, r in bids if n > 0 or r > 0}
                    ws_asks = {p: [n, r] for p, n, r in asks if n > 0 or r > 0}
                    if ws_bids != rest_bids or ws_asks != rest_asks:
                        return invalidate("REST_WS_VERSION_CONTENT_MISMATCH_RESYNC_REQUIRED")
            new_bids = {p: [n, r] for p, n, r in bids if n > 0 or r > 0}
            new_asks = {p: [n, r] for p, n, r in asks if n > 0 or r > 0}
            if not new_bids or not new_asks or max(new_bids) >= min(new_asks):
                return invalidate("CROSSED_OR_EMPTY_RESYNC_REQUIRED")
            if not awaiting_rest_confirmation and state.get("update_id") is not None:
                if sequence < state["cross_sequence"]:
                    return invalidate("CROSS_SEQUENCE_REGRESSION_RESYNC_REQUIRED")
                if sequence == state["cross_sequence"] and update_id != state["update_id"]:
                    return invalidate("UPDATE_ID_CONFLICT_AT_IDENTICAL_SEQUENCE_RESYNC_REQUIRED")
                if (update_id < state["update_id"] and sequence <= state["cross_sequence"]):
                    return False
                if (state.get("synchronized") and update_id == state["update_id"]
                        and sequence == state["cross_sequence"]
                        and (new_bids != state["bids"] or new_asks != state["asks"])):
                    return invalidate("SAME_VERSION_CONTENT_MISMATCH_RESYNC_REQUIRED")
            state["bids"], state["asks"] = new_bids, new_asks
            self.rpi_awaiting_ws_snapshot_after_rest[symbol] = False
            self.rpi_snapshot_deadlines.pop(symbol, None)
            if self.rpi_resync_buffering.get(symbol, False):
                self.rpi_resync_buffering[symbol] = False
                self._clear_rpi_delta_buffer(symbol)
                self.rpi_resync_buffer_overflow[symbol] = False
        else:
            # REST is provisional only. A delta cannot prove that the RPI WS
            # stream and REST snapshot belong to the same sequence epoch.
            if awaiting_rest_confirmation or not state.get("synchronized"):
                self.rpi_subscription_status[symbol] = "WAITING_FOR_WS_SNAPSHOT"
                return False
            if update_id == 1:
                return invalidate("UPDATE_ID_RESET_SNAPSHOT_REQUIRED")
            if sequence < state["cross_sequence"]:
                return invalidate("CROSS_SEQUENCE_REGRESSION_RESYNC_REQUIRED")
            if update_id <= state["update_id"]:
                if sequence > state["cross_sequence"]:
                    return invalidate("UPDATE_ID_REGRESSION_WITH_NEWER_SEQUENCE_RESYNC_REQUIRED")
                return False  # consistent duplicate/old packet; do not mutate state
            # Bybit's RPI REST contract explicitly describes its u as always
            # sequential with the 50-level RPI WS stream. Unlike standard L2,
            # a forward gap here means a missing RPI delta and requires recovery.
            if update_id != state["update_id"] + 1:
                return invalidate("RPI_UPDATE_ID_GAP_RESYNC_REQUIRED")
            new_bids, new_asks = copy.deepcopy(state["bids"]), copy.deepcopy(state["asks"])
            for side_book, rows in ((new_bids, bids), (new_asks, asks)):
                for price, non_rpi, rpi in rows:
                    updated = [non_rpi, rpi]
                    if updated == [0.0, 0.0]:
                        side_book.pop(price, None)
                    else:
                        side_book[price] = updated
            if (not new_bids or not new_asks or max(new_bids) >= min(new_asks)
                    or not _finite_rpi_book(new_bids) or not _finite_rpi_book(new_asks)):
                return invalidate("CROSSED_EMPTY_OR_NUMERICALLY_INVALID_RESYNC_REQUIRED")
            state["bids"], state["asks"] = new_bids, new_asks

        state["update_id"], state["cross_sequence"] = update_id, sequence
        state["timestamp_ms"], state["received_at"] = timestamp, received_mono
        state["event_age_at_receive_seconds"] = age
        state["synchronized"] = True
        state["last_message_type"] = msg_type
        self.rpi_last_ws_rx_at[symbol] = state["received_at"]
        if self.rpi_subscription_status.get(symbol) not in ("SUBSCRIBED", "OBSERVED"):
            self.rpi_subscription_status[symbol] = "OBSERVED"
        return True

    def _rpi_analysis(self, symbol):
        state = self.rpi_books.get(symbol) or {}
        now = time.monotonic()
        age = (now - state.get("received_at", 0.0)) if state.get("received_at") else None
        silence_limit = max(self.config.stale_after_seconds,
                            self.config.book_channel_unverified_after_seconds)
        transport_age = now - self._last_ws_rx_at if self._last_ws_rx_at else None
        transport_alive = bool(self._ws_connected and transport_age is not None
                               and 0.0 <= transport_age <= 45.0)
        rpi_status = self.rpi_subscription_status.get(symbol)
        snapshot_valid = bool(state.get("synchronized")
                              and not self.rpi_awaiting_ws_snapshot_after_rest.get(symbol, False)
                              and age is not None and 0.0 <= age <= silence_limit)
        rpi_ws_age = (now - self.rpi_last_ws_rx_at.get(symbol, 0.0)
                      if self.rpi_last_ws_rx_at.get(symbol, 0.0) else None)
        subscription_confirmed = rpi_status in ("SUBSCRIBED", "OBSERVED")
        channel_confirmed = bool(transport_alive and rpi_ws_age is not None
                                 and 0.0 <= rpi_ws_age <= self.config.stale_after_seconds
                                 and subscription_confirmed)
        stream_valid = bool(snapshot_valid and channel_confirmed)
        last_source = state.get("last_message_type")
        if channel_confirmed:
            channel_status = "RECENT_RPI_MESSAGE"
        elif snapshot_valid and last_source == "rest_snapshot":
            channel_status = "REST_SNAPSHOT_ONLY_UNVERIFIED"
        elif snapshot_valid and not transport_alive:
            channel_status = "RPI_TRANSPORT_UNAVAILABLE"
        elif snapshot_valid and not subscription_confirmed:
            channel_status = "RPI_SUBSCRIPTION_UNCONFIRMED"
        elif snapshot_valid and rpi_ws_age is not None and rpi_ws_age > self.config.stale_after_seconds:
            # A shared socket heartbeat does not prove this topic is active.
            # Keep the last snapshot available for diagnostics, but do not
            # mark the stream valid or manufacture a disconnect diagnosis.
            channel_status = "RPI_CHANNEL_QUIET_UNVERIFIED"
        elif snapshot_valid:
            channel_status = "RPI_CHANNEL_UNVERIFIED"
        else:
            channel_status = "STALE_OR_UNAVAILABLE"
        def side_summary(levels):
            ordered = sorted(levels.items(), reverse=(levels is state.get("bids")))
            non_rpi_total = _finite_fsum(v[0] for _, v in ordered)
            rpi_total = _finite_fsum(v[1] for _, v in ordered)
            combined = (_finite_fsum((non_rpi_total, rpi_total))
                        if non_rpi_total is not None and rpi_total is not None else None)
            if combined is None or not _finite_rpi_book(dict(ordered)):
                return {"non_rpi_size": None, "rpi_size": None,
                        "combined_size": None, "top10": [], "levels": len(ordered),
                        "aggregation_valid": False}
            top = [{"price": p, "non_rpi_size": v[0], "rpi_size": v[1],
                    "total_size": v[0] + v[1]} for p, v in ordered[:10]]
            return {"non_rpi_size": non_rpi_total, "rpi_size": rpi_total,
                    "combined_size": combined, "top10": top,
                    "levels": len(ordered), "aggregation_valid": True}
        return {"enabled": self.config.enable_rpi_orderbook,
                "status": self.rpi_subscription_status.get(symbol, "DISABLED"),
                "valid": stream_valid, "stream_valid": stream_valid,
                "snapshot_valid": snapshot_valid, "data_available": snapshot_valid,
                "source": ("WEBSOCKET" if snapshot_valid and last_source in ("snapshot", "delta") else
                           "REST_SNAPSHOT" if snapshot_valid else "NONE"),
                "synchronized": bool(state.get("synchronized")),
                 "freshness_seconds": age, "freshness_grace_seconds": silence_limit,
                "channel_freshness_threshold_seconds": self.config.stale_after_seconds,
                "channel_quiet_policy": "FAIL_CLOSED_WITH_LAST_SNAPSHOT_RETAINED",
                "event_age_at_receive_seconds": state.get("event_age_at_receive_seconds"),
                "websocket_receive_age_seconds": rpi_ws_age,
                "subscription_confirmed": subscription_confirmed,
                "channel_confirmed": channel_confirmed, "channel_status": channel_status,
                "transport_alive": transport_alive, "update_id": state.get("update_id"),
                "cross_sequence": state.get("cross_sequence"),
                "bids": side_summary(state.get("bids", {})),
                "asks": side_summary(state.get("asks", {})),
                "scope": "SEPARATE_RPI_STREAM_NOT_MERGED_WITH_STANDARD_L2",
                "note": "RPI feed exposes non-RPI and RPI size components separately; do not add its non-RPI component to standard L2 because that would double-count visible liquidity."}

    @_state_locked
    def process_trade_message(self, message):
        """Accept only validated trades; empty/malformed packets never refresh activity or history coverage."""
        if not isinstance(message, dict):
            return 0
        parts = str(message.get("topic", "")).split(".")
        if len(parts) != 2 or parts[0] != "publicTrade":
            return 0
        symbol = valid_symbol(parts[1])
        if symbol not in self.trades or not isinstance(message.get("data"), list):
            return 0
        if len(message["data"]) > MAX_TRADES_PER_MESSAGE:
            logger.warning("Rejected oversized publicTrade message for %s: %s trades", symbol, len(message["data"]))
            return 0
        now_ms, received, count = self._exchange_now_ms(), time.monotonic(), 0
        # This clock is diagnostic only. It is deliberately not used as proof
        # of trade activity or to extend history coverage.
        self.trade_message_last_ws_rx_at[symbol] = received
        for item in message["data"]:
            if not isinstance(item, dict):
                continue
            if str(item.get("s", "")).upper() != symbol:
                continue
            price, size = number(item.get("p")), number(item.get("v"))
            side, timestamp = str(item.get("S", "")).strip().lower(), integer(item.get("T"))
            if (price is None or size is None or price <= 0 or size <= 0
                    or not math.isfinite(price * size)
                    or side not in ("buy", "sell") or not timestamp or timestamp <= 0):
                continue
            age = (now_ms - timestamp) / 1000.0
            if age > MAX_EVENT_AGE_SECONDS or age < -MAX_FUTURE_EVENT_SECONDS:
                continue
            raw_trade_id = item.get("i")
            trade_id = str(raw_trade_id).strip() if raw_trade_id is not None else None
            if not trade_id:
                trade_id = None
            if trade_id is not None:
                if trade_id in self.trade_id_sets[symbol]:
                    continue
                ids = self.trade_ids[symbol]
                if len(ids) == ids.maxlen and ids:
                    self.trade_id_sets[symbol].discard(ids[0])
                ids.append(trade_id)
                self.trade_id_sets[symbol].add(trade_id)
            buffer = self.trades[symbol]
            if buffer.maxlen is not None and len(buffer) >= buffer.maxlen and buffer:
                evicted = buffer[0]
                horizon_ms = int(max(60.0, self.config.stop_hunt_lookback_seconds) * 1000)
                if evicted.timestamp_ms > now_ms - horizon_ms:
                    self.trade_history_incomplete_until_ms[symbol] = max(
                        self.trade_history_incomplete_until_ms[symbol], evicted.timestamp_ms + horizon_ms)
            rpi = item.get("RPI", False) is True
            block_trade = item.get("BT", False) is True
            trade = Trade(price, size, side, timestamp, received, trade_id, rpi, block_trade)
            buffer.append(trade)
            count += 1
        if count:
            self.trade_last_ws_rx_at[symbol] = received
            self.symbol_last_ws_rx_at[symbol] = max(self.symbol_last_ws_rx_at.get(symbol, 0.0), received)
            if self.trade_subscription_status.get(symbol) in (None, "UNCONFIRMED", "PENDING"):
                self.trade_subscription_status[symbol] = "OBSERVED"
            # Direct/synthetic integrations without an ACK may start coverage
            # only after the first valid trade, never on an empty packet.
            if self.trade_stream_started_at_ms.get(symbol) is None:
                self.trade_stream_started_at_ms[symbol] = now_ms
        return count

    # -----------------------------------------------------------------------
    # Rolling history: both local monotonic time and exchange event time.
    # cts is preferred for book/trade ordering; ts is fallback.
    # -----------------------------------------------------------------------
    def _trim_history(self, symbol):
        cutoff = time.monotonic() - self.config.history_seconds
        hist = self.book_history[symbol]
        while hist and hist[0]["received_at"] < cutoff:
            hist.popleft()
        for side in ("bid", "ask"):
            items = self.wall_history[symbol][side]
            while items and items[0]["received_at"] < cutoff:
                items.popleft()

    def _record_history(self, symbol, baseline=False):
        state = self.books[symbol]
        if not state.synchronized or not state.bids or not state.asks:
            return
        bid, ask = max(state.bids), min(state.asks)
        if bid >= ask:
            return
        mono, wall = time.monotonic(), time.time()
        history = self.book_history[symbol]
        if history and not baseline and mono - history[-1]["received_at"] < MIN_HISTORY_SAMPLE_INTERVAL:
            return
        mid, pct = bid / 2 + ask / 2, self.config.imbalance_depth_pct
        bid_depth = _finite_fsum(p*q for p, q in state.bids.items())
        ask_depth = _finite_fsum(p*q for p, q in state.asks.items())
        bid_near = _finite_fsum(p*q for p, q in state.bids.items()
                                if mid*(1-pct/100) <= p <= mid)
        ask_near = _finite_fsum(p*q for p, q in state.asks.items()
                                if mid <= p <= mid*(1+pct/100))
        if any(value is None for value in (mid, bid_depth, ask_depth, bid_near, ask_near)):
            logger.warning("Skipped non-finite orderbook history sample for %s", symbol)
            return
        exchange_ms = state.matching_engine_timestamp_ms or state.timestamp_ms
        snapshot_limit = min(self.config.max_book_levels, self.config.depth)
        history.append({"time": wall, "received_at": mono, "exchange_timestamp_ms": exchange_ms,
                        "best_bid": bid, "best_ask": ask, "mid": mid,
                        "bid_size": state.bids[bid], "ask_size": state.asks[ask],
                        "bid_depth": bid_depth,
                        "ask_depth": ask_depth,
                        "bid_near_depth": bid_near, "ask_near_depth": ask_near,
                        # Compact flat float arrays halve/strongly reduce Python-object
                        # overhead while retaining the same price/size information.
                        "bid_levels_snapshot": FloatArray("d", (v for pair in sorted(state.bids.items(), reverse=True)[:snapshot_limit] for v in pair)),
                        "ask_levels_snapshot": FloatArray("d", (v for pair in sorted(state.asks.items())[:snapshot_limit] for v in pair)),
                        "baseline": bool(baseline), "stored_bid_levels": min(len(state.bids), snapshot_limit),
                        "stored_ask_levels": min(len(state.asks), snapshot_limit),
                        "requested_depth": self.config.depth})
        self._trim_history(symbol)

    # -----------------------------------------------------------------------
    # Liquidity and execution
    # -----------------------------------------------------------------------
    def _liquidity_metrics(self, state):
        bids, asks = state.bids, state.asks
        if not bids or not asks:
            return {}
        best_bid, best_ask = max(bids), min(asks)
        if best_bid >= best_ask:
            return {}
        # Divide before adding so two individually finite high prices cannot
        # overflow merely while calculating their midpoint.
        mid, spread = best_bid/2 + best_ask/2, best_ask-best_bid
        try:
            bid_total = math.fsum(p*q for p,q in bids.items())
            ask_total = math.fsum(p*q for p,q in asks.items())
            total = math.fsum((bid_total, ask_total))
        except (OverflowError, ValueError):
            return {}
        if not all(math.isfinite(value) for value in (bid_total, ask_total, total)):
            return {}
        pct = self.config.imbalance_depth_pct
        lower, upper = mid*(1-pct/100), mid*(1+pct/100)
        try:
            bid_near = math.fsum(p*q for p,q in bids.items() if lower <= p <= mid)
            ask_near = math.fsum(p*q for p,q in asks.items() if mid <= p <= upper)
            near_total = math.fsum((bid_near, ask_near))
        except (OverflowError, ValueError):
            return {}
        if not all(math.isfinite(value) for value in (bid_near, ask_near, near_total)):
            return {}
        top_bids, top_asks = sorted(bids.items(), reverse=True)[:10], sorted(asks.items())[:10]
        bid_prices, ask_prices = sorted(bids, reverse=True), sorted(asks)
        bid_gaps = [(a-b)/a*100 for a,b in zip(bid_prices,bid_prices[1:]) if a > 0]
        ask_gaps = [(b-a)/a*100 for a,b in zip(ask_prices,ask_prices[1:]) if a > 0]
        return {"best_bid":best_bid,"best_ask":best_ask,"mid_price":mid,"spread":spread,
                "spread_bps":spread/mid*10000,"bid_depth_usdt":bid_total,"ask_depth_usdt":ask_total,
                "total_depth_usdt":total,"depth_imbalance":(bid_total-ask_total)/total if total else 0.0,
                "depth_within_pct_bid_usdt":bid_near,"depth_within_pct_ask_usdt":ask_near,
                "depth_within_pct_imbalance":(bid_near-ask_near)/near_total if near_total else 0.0,
                "far_bid_depth_usdt":max(0.0,bid_total-bid_near),"far_ask_depth_usdt":max(0.0,ask_total-ask_near),
                "bid_top10_concentration":sum(p*q for p,q in top_bids)/bid_total if bid_total else 0.0,
                "ask_top10_concentration":sum(p*q for p,q in top_asks)/ask_total if ask_total else 0.0,
                "largest_bid_gap_pct":max(bid_gaps,default=0.0),"largest_ask_gap_pct":max(ask_gaps,default=0.0),
                "bid_levels":len(bids),"ask_levels":len(asks),
                "top10_bids":[{"price":p,"size":q,"notional_usdt":p*q} for p,q in top_bids],
                "top10_asks":[{"price":p,"size":q,"notional_usdt":p*q} for p,q in top_asks]}

    def _estimate_execution(self, state, side, notional):
        notional = number(notional)
        if notional is None or notional <= 0:
            return {"valid":False,"reason":"Invalid notional"}
        if not state.synchronized or not state.bids or not state.asks:
            return {"valid":False,"reason":"Book not synchronized"}
        best_bid, best_ask = max(state.bids), min(state.asks)
        if best_bid >= best_ask:
            return {"valid":False,"reason":"Invalid book"}
        if side == "buy":
            levels, reference = sorted(state.asks.items()), best_ask
        elif side == "sell":
            levels, reference = sorted(state.bids.items(), reverse=True), best_bid
        else:
            return {"valid":False,"reason":"Invalid side"}
        remaining = filled = quantity = 0.0
        remaining, used = notional, 0
        for price, size in levels:
            available = price*size
            take = min(remaining, available)
            if take <= 0:
                continue
            filled += take; quantity += take/price; remaining -= take; used += 1
            if remaining <= max(1e-8, notional*1e-12):
                remaining = 0.0
                break
        if quantity <= 0:
            return {"valid":False,"reason":"No visible liquidity"}
        vwap = filled/quantity
        slippage_pct = abs(vwap-reference)/reference*100
        covered = remaining <= max(1e-8, notional*1e-8)
        return {"valid":covered,"side":side,"requested_notional_usdt":notional,
                "filled_notional_usdt":filled,"unfilled_notional_usdt":max(0.0,remaining),
                "coverage_pct":min(100.0,filled/notional*100),"estimated_quantity":quantity,
                "reference_price":reference,"estimated_vwap":vwap,"slippage_pct":slippage_pct,
                "slippage_bps":slippage_pct*100,"levels_consumed":used,
                "warning":"Расчёт по видимой глубине; фактическое исполнение и проскальзывание не гарантируются."}

    # -----------------------------------------------------------------------
    # Walls / lifecycle / spoofing suspicion
    # -----------------------------------------------------------------------
    def _find_walls(self, state):
        if self.config.depth == 1:
            return {"bid": [], "ask": [], "threshold_usdt": self.config.min_wall_notional_usdt,
                    "available": False, "reason": "TOP_OF_BOOK_ONLY"}
        values = sorted([p*q for p,q in state.bids.items()] + [p*q for p,q in state.asks.items()])
        median = values[len(values)//2] if values else 0.0
        threshold = max(self.config.min_wall_notional_usdt, median*self.config.wall_multiplier)
        result = {"bid":[],"ask":[],"threshold_usdt":threshold}
        for side, book in (("bid",state.bids),("ask",state.asks)):
            for price,size in book.items():
                notional = price*size
                if notional >= threshold:
                    result[side].append({"price":price,"size":size,"notional_usdt":notional})
            result[side].sort(key=lambda x:x["notional_usdt"],reverse=True)
            result[side] = result[side][:MAX_TRACKED_WALLS_PER_SIDE]
        return result

    def _match_previous_wall(self, wall, previous, already_matched=None):
        """Find the nearest unused prior wall; one old wall can match only once."""
        if already_matched is None:
            already_matched = set()
        key = round(wall["price"], 10)
        if key in previous and key not in already_matched:
            return key, previous[key]
        tolerance = self.config.wall_tracking_distance_pct / 100.0
        candidates = []
        for old_key, old in previous.items():
            if old_key in already_matched or old["price"] <= 0:
                continue
            distance = abs(wall["price"] - old["price"]) / old["price"]
            if distance <= tolerance:
                candidates.append((distance, old_key, old))
        if not candidates:
            return None, None
        _, old_key, old = min(candidates, key=lambda x: x[0])
        return old_key, old


    def _update_wall_tracking(self, symbol):
        state = self.books[symbol]
        if not state.synchronized:
            return
        if self.config.depth == 1:
            self.wall_behavior_cache[symbol] = {"bid": [], "ask": [], "spoofing_suspicion": 0.0,
                "spoofing_is_confirmed": False, "warnings": ["Wall/spoofing analysis unavailable: TOP_OF_BOOK_ONLY"],
                "analysis_available": False}
            return
        walls, now, mono = self._find_walls(state), time.time(), time.monotonic()
        output = {"bid": [], "ask": [], "spoofing_suspicion": 0.0,
                  "spoofing_is_confirmed": False, "warnings": []}
        tolerance = self.config.wall_tracking_distance_pct / 100.0

        for side in ("bid", "ask"):
            previous = self.previous_walls[symbol][side]
            current, matched_old = {}, set()
            fallback_used_prices = set()
            book = state.bids if side == "bid" else state.asks

            for wall in walls[side]:
                old_key, old = self._match_previous_wall(wall, previous, matched_old)
                if old is None:
                    self.wall_lineage_counters[symbol] += 1
                    lineage_id = self.wall_lineage_counters[symbol]
                    item = {**wall, "first_seen": now, "last_seen": now,
                            "wall_lineage": lineage_id,
                            "observations": 1, "max_notional": wall["notional_usdt"],
                            "status": "NEW", "previous_price": None}
                    self.wall_events[symbol].append({"time": now, "side": side, "event": "APPEARED", **wall})
                else:
                    matched_old.add(old_key)
                    gap = max(0.0, now - old["last_seen"])
                    age = max(0.0, now - old["first_seen"])
                    size_change = (wall["size"] - old["size"]) / max(old["size"], 1e-12)
                    moved = abs(wall["price"] - old["price"]) / max(old["price"], 1e-12) > 1e-10
                    status = "MOVED" if moved else "STRENGTHENED" if size_change >= .20 else "WEAKENED" if size_change <= -.20 else "PERSISTENT"
                    item = {**wall, "first_seen": old["first_seen"], "last_seen": now,
                            "wall_lineage": old.get("wall_lineage", old.get("first_seen")),
                            "observations": old["observations"] + 1,
                            "max_notional": max(old["max_notional"], wall["notional_usdt"]),
                            "status": status, "previous_price": old["price"],
                            "size_change_pct": size_change * 100.0,
                            "age_seconds": age, "observation_gap_seconds": gap}
                    if status != "PERSISTENT":
                        self.wall_events[symbol].append({"time": now, "side": side, "event": status, **wall})
                    if (size_change <= -self.config.spoofing_min_size_reduction_pct / 100.0
                            and old["observations"] >= 2
                            and gap <= self.config.spoofing_fast_removal_seconds):
                        score = clamp(abs(size_change), 0.0, 1.0)
                        self.spoofing_events[symbol].append({"time": now, "side": side,
                            "event": "RAPID_SIZE_REDUCTION", "price": wall["price"],
                            "wall_lineage": old.get("wall_lineage", old.get("first_seen")),
                            "wall_age_seconds": age, "observation_gap_seconds": gap,
                            "size_reduction_pct": abs(size_change) * 100.0, "score": score})
                        output["warnings"].append("Резкое сокращение ранее наблюдавшейся крупной заявки")

                current[round(wall["price"], 10)] = item
                fallback_used_prices.add(round(wall["price"], 10))
                self.wall_history[symbol][side].append({"time": now, "received_at": mono,
                    "price": wall["price"], "size": wall["size"], "notional": wall["notional_usdt"]})

            # A wall may stop qualifying only because the global median/threshold
            # moved. If its price level is still present in L2, preserve its lineage
            # and mark it below threshold instead of falsely declaring removal.
            for old_key, old in previous.items():
                if old_key in matched_old:
                    continue
                candidates = [(abs(price - old["price"]) / max(old["price"], 1e-12), price, size)
                              for price, size in book.items()
                              if size > 0 and round(price, 10) not in fallback_used_prices
                              and abs(price - old["price"]) / max(old["price"], 1e-12) <= tolerance]
                if candidates:
                    _, price, size = min(candidates, key=lambda item: item[0])
                    fallback_used_prices.add(round(price, 10))
                    notional = price * size
                    size_change = (size - old["size"]) / max(old["size"], 1e-12)
                    gap = max(0.0, now - old["last_seen"])
                    age = max(0.0, now - old["first_seen"])
                    item = {**old, "price": price, "size": size, "notional_usdt": notional,
                            "wall_lineage": old.get("wall_lineage", old.get("first_seen")),
                            "last_seen": now, "observations": old["observations"] + 1,
                            "status": "BELOW_WALL_THRESHOLD", "previous_price": old["price"],
                            "age_seconds": age, "observation_gap_seconds": gap}
                    if (size_change <= -self.config.spoofing_min_size_reduction_pct / 100.0
                            and old["observations"] >= 2
                            and gap <= self.config.spoofing_fast_removal_seconds):
                        self.spoofing_events[symbol].append({"time": now, "side": side,
                            "event": "RAPID_SIZE_REDUCTION", "price": price,
                            "wall_lineage": item["wall_lineage"], "wall_age_seconds": age,
                            "observation_gap_seconds": gap,
                            "size_reduction_pct": abs(size_change) * 100.0,
                            "score": clamp(abs(size_change), 0.0, 1.0)})
                        output["warnings"].append("Резкое сокращение ранее наблюдавшейся крупной заявки")
                    current[round(price, 10)] = item
                    self.wall_history[symbol][side].append({"time": now, "received_at": mono,
                        "price": price, "size": size, "notional": notional})
                    continue

                age = max(0.0, now - old["first_seen"])
                gap = max(0.0, now - old["last_seen"])
                self.wall_events[symbol].append({"time": now, "side": side, "event": "REMOVED",
                    "price": old["price"], "notional_usdt": old["notional_usdt"],
                    "age_seconds": age, "observation_gap_seconds": gap,
                    "interpretation": "Уровень исчез из видимой L2-глубины; снятие, исполнение или выход за глубину неразличимы"})
                # A disappearance and a size reduction are two observations of
                # one wall lifecycle, not two independent spoofing repetitions.
                if age <= self.config.spoofing_fast_removal_seconds and old["observations"] >= 2:
                    self.spoofing_events[symbol].append({"time": now, "side": side,
                        "event": "SHORT_LIVED_WALL_REMOVED", "price": old["price"],
                        "wall_lineage": old.get("wall_lineage", old.get("first_seen")),
                        "wall_age_seconds": age, "observation_gap_seconds": gap, "score": 0.35})
                    output["warnings"].append("Краткоживущая стенка исчезла; причина исчезновения неизвестна")

            self.previous_walls[symbol][side] = current

        cutoff = now - 60.0
        while self.spoofing_events[symbol] and self.spoofing_events[symbol][0]["time"] < cutoff:
            self.spoofing_events[symbol].popleft()

        # Count unique wall lifecycles, not raw event records. A size reduction
        # followed by disappearance for the same lineage contributes only once.
        recent = list(self.spoofing_events[symbol])
        lineages = {}
        for event in recent:
            price = number(event.get("price"))
            lineage = event.get("wall_lineage")
            if price is None or price <= 0 or lineage is None:
                continue
            key = (event.get("side"), lineage)
            existing = lineages.get(key)
            if existing is None or number(event.get("score"), 0.0) > number(existing.get("score"), 0.0):
                lineages[key] = event

        clusters = []
        for event in lineages.values():
            price = number(event.get("price"))
            matched = None
            for cluster in clusters:
                if cluster["side"] == event.get("side") and abs(price - cluster["anchor"]) / cluster["anchor"] <= tolerance:
                    matched = cluster
                    break
            if matched is None:
                clusters.append({"side": event.get("side"), "anchor": price, "events": [event]})
            else:
                matched["events"].append(event)
        repetitions = max((len(cluster["events"]) for cluster in clusters), default=0)
        score = max((number(event.get("score"), 0.0) for event in lineages.values()), default=0.0)
        if repetitions >= self.config.spoofing_min_repetitions:
            score = max(score, min(0.90, 0.40 + repetitions * 0.08))
        output["spoofing_suspicion"] = round(clamp(score, 0.0, 0.95), 3)
        output["spoofing_event_count_60s"] = len(recent)
        output["spoofing_unique_wall_lifecycles_60s"] = len(lineages)
        output["spoofing_correlated_repetitions_60s"] = repetitions
        for side in ("bid", "ask"):
            output[side] = [{**item, "age_seconds": round(now - item["first_seen"], 2)}
                            for item in self.previous_walls[symbol][side].values()]
        self.wall_behavior_cache[symbol] = output
        self._trim_history(symbol)


    # -----------------------------------------------------------------------
    # Trade flow
    # -----------------------------------------------------------------------
    def _analyze_trade_flow(self, symbol):
        now_mono, now_ms = time.monotonic(), int(time.time()*1000)
        trades = list(self.trades[symbol])
        # Standard public L2 excludes RPI liquidity. Keep RPI and block trades
        # visible as separate telemetry, but do not mix them into L2-correlated
        # absorption/sweep/stop-hunt validation.
        correlated_trades = [t for t in trades if not t.rpi and not t.block_trade]
        def select(seconds):
            return [t for t in correlated_trades if 0 <= (now_ms-t.timestamp_ms)/1000 <= seconds]
        def totals(items):
            buy = _finite_fsum(t.notional for t in items if t.side == "buy")
            sell = _finite_fsum(t.notional for t in items if t.side == "sell")
            return buy, sell
        t5,t10,t60 = select(5),select(10),select(60)
        raw_totals = [totals(items) for items in (t5, t10, t60)]
        aggregation_valid = all(value is not None for pair in raw_totals for value in pair)
        if aggregation_valid:
            (buy5,sell5),(buy10,sell10),(buy60,sell60) = raw_totals
            large_notional = _finite_fsum(t.notional for t in t60
                                          if t.notional >= self.config.large_trade_notional_usdt)
            aggregation_valid = large_notional is not None
        if not aggregation_valid:
            buy5 = sell5 = buy10 = sell10 = buy60 = sell60 = 0.0
            large_notional = 0.0
        valid_recent = [t for t in correlated_trades if 0 <= (now_ms - t.timestamp_ms) / 1000 <= self.config.trade_stale_after_seconds]
        latest=max(valid_recent,key=lambda t:t.timestamp_ms,default=None)
        event_age=(now_ms-latest.timestamp_ms)/1000 if latest else None
        receive_age=now_mono-latest.received_at if latest else None
        fresh=bool(latest and event_age is not None and receive_age is not None and
                   0 <= event_age <= self.config.trade_stale_after_seconds and
                   0 <= receive_age <= self.config.trade_stale_after_seconds)
        large=[t for t in t60 if t.notional >= self.config.large_trade_notional_usdt]
        stream_started = self.trade_stream_started_at_ms.get(symbol)
        incomplete_until = self.trade_history_incomplete_until_ms.get(symbol, 0)
        def window_complete(seconds):
            # This is elapsed observation coverage, NOT proof of lossless feed
            # continuity. The public stream has no per-symbol heartbeat/sequence
            # guarantee; report that limitation explicitly in the output.
            # Known buffer eviction invalidates affected windows.
            topic_status = self.trade_subscription_status.get(symbol)
            subscription_usable = topic_status in ("OBSERVED", "SUBSCRIBED")
            return bool(stream_started is not None and subscription_usable and fresh
                        and now_ms - stream_started >= int(seconds * 1000)
                        and now_ms >= incomplete_until)
        history_complete_5s = window_complete(5.0)
        history_complete_10s = window_complete(10.0)
        history_complete_60s = window_complete(60.0)
        stop_hunt_horizon_ms = int(max(60.0, self.config.stop_hunt_lookback_seconds) * 1000)
        history_complete_stop = window_complete(stop_hunt_horizon_ms / 1000.0)
        trade_rx = self.trade_last_ws_rx_at.get(symbol, 0.0)
        trade_channel_age = now_mono - trade_rx if trade_rx else None
        subscribed = self.trade_subscription_status.get(symbol) == "SUBSCRIBED"
        trade_topic_status = self.trade_subscription_status.get(symbol)
        trade_stream_status = ("RECENT_TRADE_ACTIVITY" if fresh else
                               "SUBSCRIBED_NO_RECENT_TRADES" if subscribed and self._ws_connected else
                               "OBSERVED_NO_RECENT_TRADES" if trade_topic_status == "OBSERVED" and self._ws_connected else
                               "SUBSCRIPTION_UNCONFIRMED")
        return {"trades_5s":len(t5),"trades_10s":len(t10),"trades_60s":len(t60),
                "buy_notional_5s":buy5,"sell_notional_5s":sell5,"delta_5s":buy5-sell5,
                "buy_notional_10s":buy10,"sell_notional_10s":sell10,"delta_10s":buy10-sell10,
                "buy_notional_60s":buy60,"sell_notional_60s":sell60,"delta_60s":buy60-sell60,
                "buy_sell_ratio_60s":safe_ratio(buy60,sell60),"large_trades_count_60s":len(large),
                "large_trades_notional_60s":large_notional,
                "trade_notional_aggregation_valid":aggregation_valid,
                "last_trade_price":latest.price if latest else None,
                "last_trade_timestamp_ms":latest.timestamp_ms if latest else None,
                "last_trade_age_seconds":event_age,"last_trade_receive_age_seconds":receive_age,
                "trade_data_fresh":fresh,
                "trade_activity_recent":fresh,
                "trade_stream_status":trade_stream_status,
                "trade_channel_receive_age_seconds":trade_channel_age,
                "trade_message_receive_age_seconds": (now_mono - self.trade_message_last_ws_rx_at.get(symbol, 0.0)
                                                       if self.trade_message_last_ws_rx_at.get(symbol, 0.0) else None),
                "trade_subscription_status":self.trade_subscription_status.get(symbol, "UNCONFIRMED"),
                "trade_history_complete_5s":history_complete_5s,
                "trade_history_complete_10s":history_complete_10s,
                "trade_history_complete_60s":history_complete_60s,
                "trade_history_complete_for_stop_hunt":history_complete_stop,
                "trade_stream_started_at_ms":stream_started,
                "trade_history_coverage_origin":"FIRST_VALID_TRADE",
                "trade_history_coverage_elapsed_5s": history_complete_5s,
                "trade_history_coverage_elapsed_10s": history_complete_10s,
                "trade_history_coverage_elapsed_60s": history_complete_60s,
                "trade_history_continuity_verified": False,
                "trade_history_completeness_semantics":"elapsed subscription/observation coverage only; packet-loss-free continuity is not provable from this public stream",
                "rpi_trade_count_60s":sum(1 for t in trades if t.rpi and 0 <= (now_ms-t.timestamp_ms)/1000 <= 60),
                "block_trade_count_60s":sum(1 for t in trades if t.block_trade and 0 <= (now_ms-t.timestamp_ms)/1000 <= 60),
                "excluded_special_trade_count_60s":sum(1 for t in trades if (t.rpi or t.block_trade) and 0 <= (now_ms-t.timestamp_ms)/1000 <= 60),
                "trade_history_incomplete_until_ms":incomplete_until}

    # -----------------------------------------------------------------------
    # Absorption and sweep heuristics
    # -----------------------------------------------------------------------
    def _trade_totals_between(self, symbol, start_exchange_ms, end_exchange_ms):
        """Return buy/sell notionals only inside the book-observation interval."""
        start_ms, end_ms = integer(start_exchange_ms), integer(end_exchange_ms)
        if start_ms is None or end_ms is None or end_ms < start_ms:
            return 0.0, 0.0, 0
        buy_values, sell_values = [], []
        count = 0
        for trade in self.trades[symbol]:
            if start_ms <= trade.timestamp_ms <= end_ms and not trade.rpi and not trade.block_trade:
                (buy_values if trade.side == "buy" else sell_values).append(trade.notional)
                count += 1
        buys, sells = _finite_fsum(buy_values), _finite_fsum(sell_values)
        if buys is None or sells is None:
            return 0.0, 0.0, 0
        return buys, sells, count

    def _detect_absorption(self, symbol, flow):
        if not flow.get("trade_notional_aggregation_valid", True):
            return {"detected": False, "side": None, "confidence": 0.0,
                    "type": "heuristic", "reason": "Переполнение агрегатов торгового объёма; сигнал отключён"}
        now=time.monotonic()
        recent=[x for x in self.book_history[symbol] if now-x["received_at"]<=5]
        base={"detected":False,"side":None,"confidence":0.0,"type":"heuristic",
              "data_scope":"TOP_OF_BOOK_ONLY",
              "data_scope_note":"Absorption detector compares only the best bid/ask levels across observations; it does not inspect the full requested depth."}
        if len(recent)<3:
            return {**base,"reason":"Недостаточно истории стакана"}
        first,last=recent[0],recent[-1]
        elapsed=last["received_at"]-first["received_at"]
        if elapsed<1.0 or elapsed > 5.0 or now-last["received_at"] > self.config.stale_after_seconds:
            return {**base,"reason":"Недостаточный или устаревший интервал наблюдения"}
        if not flow.get("trade_history_complete_5s", False):
            return {**base,"reason":"История сделок за 5 секунд ещё не накоплена полностью или была усечена"}
        if not flow["trade_data_fresh"]:
            return {**base,"reason":"Нет недавней торговой активности для подтверждения поглощения"}
        price_change=percentage_change(first["mid"],last["mid"])
        cfg=self.config
        buy, sell, interval_trade_count = self._trade_totals_between(
            symbol, first.get("exchange_timestamp_ms"), last.get("exchange_timestamp_ms"))
        if interval_trade_count == 0:
            return {**base,"interval_trade_count":0,"reason":"Нет сделок внутри фактического интервала наблюдения стакана"}
        bid_sizes = [x["bid_size"] for x in recent if x["best_bid"] == first["best_bid"]]
        ask_sizes = [x["ask_size"] for x in recent if x["best_ask"] == first["best_ask"]]
        bid_trough = min(bid_sizes) if bid_sizes else first["bid_size"]
        ask_trough = min(ask_sizes) if ask_sizes else first["ask_size"]
        bid_replenished = (first["best_bid"] == last["best_bid"] and
                           bid_trough <= first["bid_size"] * 0.90 and
                           last["bid_size"] >= bid_trough * cfg.absorption_min_replenishment_ratio)
        ask_replenished = (first["best_ask"] == last["best_ask"] and
                           ask_trough <= first["ask_size"] * 0.90 and
                           last["ask_size"] >= ask_trough * cfg.absorption_min_replenishment_ratio)
        bid_depletion_pct = max(0.0, (first["bid_size"] - bid_trough) / max(first["bid_size"], 1e-12) * 100)
        ask_depletion_pct = max(0.0, (first["ask_size"] - ask_trough) / max(first["ask_size"], 1e-12) * 100)
        if sell >= max(cfg.absorption_min_notional_usdt, buy * cfg.absorption_min_pressure_ratio) and abs(price_change) <= cfg.absorption_max_price_change_pct and bid_replenished:
            return {**base, "detected": True, "side": "BUY_SIDE_ABSORPTION",
                    "confidence": round(clamp(.45 + min(.20, sell/max(cfg.absorption_min_notional_usdt,1)*.05) + .15, 0, .85), 2),
                    "aggressive_sell_notional": sell, "aggressive_buy_notional": buy,
                    "price_change_pct": price_change, "level_replenished": True,
                    "initial_level_size": first["bid_size"], "minimum_level_size": bid_trough,
                    "final_level_size": last["bid_size"], "level_depletion_pct": bid_depletion_pct,
                    "replenishment_ratio": last["bid_size"] / max(bid_trough, 1e-12),
                    "observation_seconds": elapsed, "interval_trade_count": interval_trade_count,
                    "interval_buy_notional_usdt": buy, "interval_sell_notional_usdt": sell,
                    "reason": "Агрессивные продажи, предварительное сокращение Bid и последующее восстановление того же уровня при ограниченной реакции цены",
                    "warning": "Возможное поглощение продаж; не самостоятельный сигнал входа"}
        if buy >= max(cfg.absorption_min_notional_usdt, sell * cfg.absorption_min_pressure_ratio) and abs(price_change) <= cfg.absorption_max_price_change_pct and ask_replenished:
            return {**base, "detected": True, "side": "SELL_SIDE_ABSORPTION",
                    "confidence": round(clamp(.45 + min(.20, buy/max(cfg.absorption_min_notional_usdt,1)*.05) + .15, 0, .85), 2),
                    "aggressive_buy_notional": buy, "aggressive_sell_notional": sell,
                    "price_change_pct": price_change, "level_replenished": True,
                    "initial_level_size": first["ask_size"], "minimum_level_size": ask_trough,
                    "final_level_size": last["ask_size"], "level_depletion_pct": ask_depletion_pct,
                    "replenishment_ratio": last["ask_size"] / max(ask_trough, 1e-12),
                    "observation_seconds": elapsed, "interval_trade_count": interval_trade_count,
                    "interval_buy_notional_usdt": buy, "interval_sell_notional_usdt": sell,
                    "reason": "Агрессивные покупки, предварительное сокращение Ask и последующее восстановление того же уровня при ограниченной реакции цены",
                    "warning": "Возможное поглощение покупок; не самостоятельный сигнал входа"}
        return {**base,"reason":"Условия поглощения одновременно не подтверждены"}

    def _detect_sweep(self, symbol, flow):
        if not flow.get("trade_notional_aggregation_valid", True):
            return {"detected": False, "side": None, "confidence": 0.0,
                    "type": "possible_sweep", "reason": "Переполнение агрегатов торгового объёма; сигнал отключён"}
        if self.config.depth == 1:
            return {"detected": False, "side": None, "confidence": 0.0,
                    "type": "possible_sweep", "reason": "Недостаточная глубина: доступен только TOP_OF_BOOK"}
        state = self.books[symbol]
        if len(state.bids) < self.config.depth or len(state.asks) < self.config.depth:
            return {"detected": False, "side": None, "confidence": 0.0,
                    "type": "possible_sweep", "reason": "Фактическая глубина стакана меньше запрошенной; Sweep заблокирован"}
        now = time.monotonic()
        recent = [x for x in self.book_history[symbol] if now - x["received_at"] <= 10]
        base = {"detected": False, "side": None, "confidence": 0.0, "type": "possible_sweep"}
        if len(recent) < 4:
            return {**base, "reason": "Недостаточно истории"}
        first, last = recent[0], recent[-1]
        elapsed = last["received_at"] - first["received_at"]
        if elapsed < 2 or elapsed > 10 or now-last["received_at"] > self.config.stale_after_seconds:
            return {**base, "reason": "Недостаточный или устаревший интервал"}
        if not flow.get("trade_history_complete_10s", False):
            return {**base, "reason": "История сделок за 10 секунд ещё не накоплена полностью или была усечена"}
        if not flow["trade_data_fresh"]:
            return {**base, "reason": "Нет недавней торговой активности для подтверждения Sweep"}
        # Measure every snapshot against the SAME price band anchored to the
        # first sample. Moving-mid bands create artificial depth changes.
        anchor = first["mid"]
        pct = self.config.imbalance_depth_pct / 100.0
        bid_floor, ask_ceiling = anchor * (1.0 - pct), anchor * (1.0 + pct)
        def fixed_depth(sample, side):
            levels = sample.get("bid_levels_snapshot" if side == "bid" else "ask_levels_snapshot", ())
            total = 0.0
            # New history samples use a compact flat array: price,size,price,size...
            if isinstance(levels, FloatArray):
                for index in range(0, len(levels) - 1, 2):
                    price, size = levels[index], levels[index + 1]
                    if (bid_floor <= price <= anchor) if side == "bid" else (anchor <= price <= ask_ceiling):
                        total += price * size
                return total
            # Backward compatibility for already-created/legacy in-memory samples.
            if side == "bid":
                return sum(p * q for p, q in levels if bid_floor <= p <= anchor)
            return sum(p * q for p, q in levels if anchor <= p <= ask_ceiling)
        first_bid, last_bid = fixed_depth(first, "bid"), fixed_depth(last, "bid")
        first_ask, last_ask = fixed_depth(first, "ask"), fixed_depth(last, "ask")
        # Use the actual starting notional, even when it is below 1 USDT.
        # A zero starting depth cannot produce a meaningful percentage drop.
        bid_drop = (max(0.0, (first_bid - last_bid) / first_bid)
                    if math.isfinite(first_bid) and first_bid > 0 else 0.0)
        ask_drop = (max(0.0, (first_ask - last_ask) / first_ask)
                    if math.isfinite(first_ask) and first_ask > 0 else 0.0)
        move = percentage_change(first["mid"], last["mid"])
        threshold = self.config.sweep_min_depth_reduction_pct / 100.0
        minimum = self.config.absorption_min_notional_usdt
        buy, sell, interval_trade_count = self._trade_totals_between(
            symbol, first.get("exchange_timestamp_ms"), last.get("exchange_timestamp_ms"))
        if interval_trade_count == 0:
            return {**base, "interval_trade_count": 0, "reason": "Нет сделок внутри фактического интервала наблюдения стакана"}
        if bid_drop >= threshold and sell >= max(minimum, buy * 1.3) and move <= -self.config.sweep_min_price_change_pct:
            return {**base, "detected": True, "side": "DOWN_SWEEP",
                    "confidence": round(clamp(.45 + bid_drop * .5, 0, .85), 2),
                    "depth_removed_pct": bid_drop * 100, "price_change_pct": move,
                    "sell_pressure_usdt": sell, "buy_pressure_usdt": buy,
                    "observation_seconds": elapsed, "depth_band_anchor": anchor,
                    "interval_trade_count": interval_trade_count,
                    "interval_buy_notional_usdt": buy, "interval_sell_notional_usdt": sell,
                    "warning": "Возможный Sweep вниз; глубина измерена в фиксированном ценовом диапазоне"}
        if ask_drop >= threshold and buy >= max(minimum, sell * 1.3) and move >= self.config.sweep_min_price_change_pct:
            return {**base, "detected": True, "side": "UP_SWEEP",
                    "confidence": round(clamp(.45 + ask_drop * .5, 0, .85), 2),
                    "depth_removed_pct": ask_drop * 100, "price_change_pct": move,
                    "buy_pressure_usdt": buy, "sell_pressure_usdt": sell,
                    "observation_seconds": elapsed, "depth_band_anchor": anchor,
                    "interval_trade_count": interval_trade_count,
                    "interval_buy_notional_usdt": buy, "interval_sell_notional_usdt": sell,
                    "warning": "Возможный Sweep вверх; глубина измерена в фиксированном ценовом диапазоне"}
        return {**base, "depth_removed_pct": max(bid_drop, ask_drop) * 100,
                "price_change_pct": move, "observation_seconds": elapsed,
                "depth_band_anchor": anchor,
                "reason": "Нет одновременного подтверждения глубиной, сделками и ценой"}


    # -----------------------------------------------------------------------
    # Stop-hunt heuristic: compare exchange event timestamps (ms) to exchange
    # timestamps from trades, never local wall-clock receipt time.
    # -----------------------------------------------------------------------
    def _detect_stop_hunt(self, symbol, flow):
        if not flow.get("trade_notional_aggregation_valid", True):
            return {"detected": False, "side": None, "confidence": 0.0,
                    "type": "stop_hunt_heuristic", "reason": "Переполнение агрегатов торгового объёма; сигнал отключён"}
        now_mono, now_ms = time.monotonic(), int(time.time() * 1000)
        lookback = self.config.stop_hunt_lookback_seconds
        samples = [x for x in self.book_history[symbol]
                   if 0 <= now_mono - x["received_at"] <= lookback and x.get("exchange_timestamp_ms")]
        base = {"detected": False, "side": None, "confidence": 0.0, "type": "stop_hunt_heuristic"}
        if len(samples) < 5:
            return {**base, "reason": "Недостаточно ценовой истории"}
        if not flow["trade_data_fresh"]:
            return {**base, "reason": "Нет свежих сделок"}
        if not flow.get("trade_history_complete_for_stop_hunt", True):
            return {**base, "reason": "История сделок ещё не накоплена полностью или была усечена; подтверждение Stop Hunt неполное"}
        trades = [t for t in self.trades[symbol]
                  if 0 <= (now_ms - t.timestamp_ms) / 1000 <= lookback
                  and not t.rpi and not t.block_trade]
        if not trades:
            return {**base, "reason": "Нет сделок в окне наблюдения"}
        samples.sort(key=lambda x: x["exchange_timestamp_ms"])
        trades.sort(key=lambda x: x.timestamp_ms)
        sample_times = [x["exchange_timestamp_ms"] for x in samples]
        trade_times = [t.timestamp_ms for t in trades]
        buy_prefix, sell_prefix = [0.0], [0.0]
        for trade in trades:
            next_buy = _finite_fsum((buy_prefix[-1], trade.notional if trade.side == "buy" else 0.0))
            next_sell = _finite_fsum((sell_prefix[-1], trade.notional if trade.side == "sell" else 0.0))
            if next_buy is None or next_sell is None:
                return {**base, "reason": "Переполнение префиксных агрегатов сделок; сигнал отключён"}
            buy_prefix.append(next_buy)
            sell_prefix.append(next_sell)
        current_price = samples[-1]["mid"]
        min_wick = self.config.stop_hunt_min_wick_pct
        max_recovery_ms = int(self.config.stop_hunt_max_recovery_seconds * 1000)
        min_volume = self.config.stop_hunt_min_trade_notional_usdt
        local_level_ms = min(5000, int(lookback * 1000))
        candidates = []

        for direction in ("down", "up"):
            expected_aggressor = "sell" if direction == "down" else "buy"
            volume_prefix = sell_prefix if direction == "down" else buy_prefix
            for trade in trades:
                # A downside liquidity sweep must be initiated by aggressive
                # selling; an upside sweep by aggressive buying. Price alone
                # is not enough to assign the direction of the trigger.
                if trade.side != expected_aggressor:
                    continue
                tms = trade.timestamp_ms
                prior_start = bisect_left(sample_times, tms - local_level_ms)
                prior_end = bisect_left(sample_times, tms)
                if prior_end - prior_start < 2:
                    continue
                prior_prices = [x["mid"] for x in samples[prior_start:prior_end]]
                level = min(prior_prices) if direction == "down" else max(prior_prices)
                if direction == "down":
                    if trade.price >= level:
                        continue
                    wick = (level - trade.price) / level * 100.0
                else:
                    if trade.price <= level:
                        continue
                    wick = (trade.price - level) / level * 100.0
                if wick < min_wick:
                    continue
                recovery_limit = bisect_right(sample_times, tms + max_recovery_ms)
                recovery_start = bisect_right(sample_times, tms)  # strictly after the trigger timestamp
                recovery = None
                for index in range(recovery_start, recovery_limit):
                    px = samples[index]["mid"]
                    if (direction == "down" and px > level) or (direction == "up" and px < level):
                        recovery = samples[index]
                        break
                if recovery is None:
                    continue
                if (direction == "down" and current_price <= level) or (direction == "up" and current_price >= level):
                    continue
                recovery_ms = recovery["exchange_timestamp_ms"]
                left, right = bisect_left(trade_times, tms), bisect_right(trade_times, recovery_ms)
                directional_volume = volume_prefix[right] - volume_prefix[left]
                if directional_volume < min_volume:
                    continue
                candidates.append({"direction": direction, "level": level,
                    "extreme_price": trade.price, "recovery_price": recovery["mid"],
                    "wick_pct": wick, "recovery_seconds": (recovery_ms - tms) / 1000.0,
                    "directional_volume": directional_volume,
                    "recovery_timestamp_ms": recovery_ms, "trigger_timestamp_ms": tms})

        if not candidates:
            return {**base, "reason": "Нет последовательности локального прокола и возврата в заданном временном окне"}
        # Prefer the most recent completed event; confidence breaks same-time ties.
        c = max(candidates, key=lambda item: (item["recovery_timestamp_ms"], item["trigger_timestamp_ms"],
                                                item["wick_pct"], item["directional_volume"]))
        confidence = clamp(.40 + min(.20, c["wick_pct"] / max(min_wick, .001) * .04)
                           + min(.15, c["directional_volume"] / max(min_volume, 1) * .05), 0, .80)
        direction = c["direction"]
        side = "POTENTIAL_BEAR_TRAP" if direction == "down" else "POTENTIAL_BULL_TRAP"
        # Several trades can print through one wick before the same recovery
        # sample arrives. Key the event by its recovery and breached level so
        # repeated get_analysis() calls do not turn one sweep into many events.
        event_key = (direction, int(c["recovery_timestamp_ms"]), round(c["level"], 8))
        result = {**base, "detected": True, "side": side, "confidence": round(confidence, 2),
            "prior_low" if direction == "down" else "prior_high": c["level"],
            "extreme_price": c["extreme_price"], "recovery_price": c["recovery_price"],
            "wick_pct": c["wick_pct"], "recovery_seconds": c["recovery_seconds"],
            "directional_volume_usdt": c["directional_volume"],
            "exchange_recovery_timestamp_ms": c["recovery_timestamp_ms"],
            "exchange_trigger_timestamp_ms": c["trigger_timestamp_ms"],
            "interpretation": "Прокол локального экстремума и возврат за уровень; возможен сбор ликвидности",
            "warning": "Stop Hunt не доказан: возможны обычная волатильность, пробой с возвратом или новостной импульс"}
        keys = self.stop_hunt_event_keys[symbol]
        if event_key not in keys:
            if len(self.stop_hunt_events[symbol]) == self.stop_hunt_events[symbol].maxlen:
                oldest = self.stop_hunt_events[symbol][0]
                keys.discard(oldest.get("_event_key"))
            stored = {"time": time.time(), **result, "_event_key": event_key}
            self.stop_hunt_events[symbol].append(stored)
            keys.add(event_key)
        return result


    # -----------------------------------------------------------------------
    # Final analysis / public API
    # -----------------------------------------------------------------------
    @_state_locked
    def _build_analysis(self, symbol):
        symbol=valid_symbol(symbol); state=self.books.get(symbol)
        if state is None:
            return {"module":"orderbook","version":VERSION,"symbol":symbol,"valid":False,
                    "book_valid":False,"trade_data_valid":False,"history_complete":False,
                    "analysis_ready":False,"signal_validity":{"top_of_book":False,"liquidity":False,"walls":False,"spoofing":False,
                                      "absorption":False,"sweep":False,"stop_hunt":False},
                    "metrics":{},"trade_flow":{},"signals":{},"warnings":[],
                    "missing_data":["orderbook"],"errors":["Symbol not subscribed"]}
        warnings,missing=[],[]
        memory_pressure = self._check_process_memory_budget()
        now,now_ms=time.monotonic(),int(time.time()*1000)
        receive_age=now-state.received_at if state.received_at else None
        event_age=(now_ms-state.timestamp_ms)/1000 if state.timestamp_ms else None
        # A quiet L2 channel is not automatically disconnected: Bybit sends deltas
        # on changes, not as a guaranteed per-topic heartbeat. Keep quietness as a
        # separate diagnostic while requiring a live WS heartbeat, confirmed
        # subscription, and acceptable event-to-receive latency at the last update.
        transport_age = now - self._last_ws_rx_at if self._last_ws_rx_at else None
        symbol_rx = self.symbol_last_ws_rx_at.get(symbol, 0.0)
        symbol_transport_age = now - symbol_rx if symbol_rx else None
        book_rx = self.book_last_ws_rx_at.get(symbol, 0.0)
        book_channel_age = now - book_rx if book_rx else None
        # Shared socket pong or trade activity cannot prove the L2 channel is
        # delivering. A silent book is explicitly UNVERIFIED (not assumed fresh).
        silence_limit = self.config.book_channel_unverified_after_seconds
        book_channel_alive = bool(self._ws_connected and book_rx > 0 and book_channel_age is not None
                                  and 0.0 <= book_channel_age <= silence_limit)
        symbol_transport_alive = bool(self._ws_connected and symbol_transport_age is not None
                                      and 0.0 <= symbol_transport_age <= silence_limit)
        book_sub_status = self.book_subscription_status.get(symbol)
        book_subscription_ok = book_sub_status in ("OBSERVED", "SUBSCRIBED")
        transport_alive = bool(self._ws_connected and transport_age is not None and transport_age <= 45.0)
        # A live socket heartbeat plus an acknowledged subscription keeps a quiet
        # L2 channel distinct from a disconnected one. No delta means "unchanged or
        # unverified", not proof of a disconnect. The exchange timestamp is still
        # bounded: old packets cannot be made fresh by receiving them locally.
        event_age_at_receive = state.event_age_at_receive_seconds
        event_time_valid_at_receive = bool(event_age_at_receive is not None and
                                           -MAX_FUTURE_EVENT_SECONDS <= event_age_at_receive <= self.config.stale_after_seconds)
        # The exchange timestamp is validated when the packet arrives. It must
        # not age out an unchanged Level-50 book merely because no delta was
        # needed; Bybit does not send periodic Level-50 snapshots as heartbeats.
        # Local silence is bounded separately by book_channel_unverified_after_seconds.
        receive_time_valid_now = bool(receive_age is not None and
                                      0.0 <= receive_age <= silence_limit)
        subscription_session_alive = bool(book_subscription_ok and self._ws_connected and
                                           transport_age is not None and 0.0 <= transport_age <= 45.0)
        fresh=bool(state.synchronized and subscription_session_alive and
                   event_time_valid_at_receive and receive_time_valid_now)
        if not state.synchronized:
            missing.append("synchronized_orderbook"); warnings.append("Стакан не синхронизирован")
        if not fresh:
            missing.append("fresh_orderbook"); warnings.append("Последнее событие стакана устарело по биржевому времени или локальному времени получения")
        if not book_channel_alive:
            missing.append("book_channel_confirmation")
            warnings.append("Канал стакана не передавал валидных обновлений в контрольном интервале; состояние не подтверждено")
        flow=self._analyze_trade_flow(symbol)
        if memory_pressure:
            # Memory pressure blocks analysis/signals, but does not by itself
            # invalidate a synchronized, non-crossed local order book.
            memory_pressure_book_valid = bool(
                state.synchronized
                and not self.awaiting_ws_snapshot_after_rest.get(symbol, False)
                and state.bids and state.asks
                and max(state.bids) < min(state.asks)
            )
            return {"module":"orderbook","version":VERSION,"symbol":symbol,"category":CATEGORY,
                    "timestamp":time.time(),"valid":False,"book_valid":memory_pressure_book_valid,"trade_data_valid":False,
                    "history_complete":False,"analysis_ready":False,"signal_validity":{"top_of_book":False,"liquidity":False,"walls":False,"spoofing":False,
                                      "absorption":False,"sweep":False,"stop_hunt":False},
                    "metrics":{},"trade_flow":flow,"signals":{},
                    "warnings":unique_list(warnings+["Превышен лимит RSS процесса; аналитические сигналы временно заблокированы"]),
                    "missing_data":unique_list(missing+["process_memory_budget"]),"errors":[],
                    "diagnostics":{"process_rss_bytes":self._process_rss_bytes,
                                   "process_memory_limit_bytes":int(self.config.max_process_memory_mb*1024*1024),
                                   "memory_pressure":True,"memory_monitor_status":"UNAVAILABLE" if self._memory_monitor_unavailable else "LIMIT_EXCEEDED",
                                   "memory_budget_scope":"PROCESS_RSS_AND_INTERNAL_HISTORY"}}
        if not state.bids or not state.asks:
            return {"module":"orderbook","version":VERSION,"symbol":symbol,"category":CATEGORY,
                    "timestamp":time.time(),"valid":False,"book_valid":False,
                    "trade_data_valid":bool(flow.get("trade_data_fresh")),
                    "history_complete":bool(flow.get("trade_history_complete_60s")),
                    "analysis_ready":False,"signal_validity":{"top_of_book":False,"liquidity":False,"walls":False,"spoofing":False,
                                      "absorption":False,"sweep":False,"stop_hunt":False},
                    "metrics":{},"trade_flow":flow,"signals":{},
                    "warnings":unique_list(warnings),"missing_data":unique_list(missing+["orderbook"]),"errors":["Empty orderbook"]}
        if max(state.bids)>=min(state.asks):
            return {"module":"orderbook","version":VERSION,"symbol":symbol,"category":CATEGORY,
                    "timestamp":time.time(),"valid":False,"book_valid":False,"trade_data_valid":bool(flow.get("trade_data_fresh")),
                    "history_complete":bool(flow.get("trade_history_complete_60s")),"analysis_ready":False,"signal_validity":{"top_of_book":False,"liquidity":False,"walls":False,"spoofing":False,
                                      "absorption":False,"sweep":False,"stop_hunt":False},
                    "metrics":{},"trade_flow":flow,"signals":{},
                    "warnings":unique_list(warnings+["Crossed orderbook"]),"missing_data":unique_list(missing+["valid_orderbook"]),
                    "errors":["Crossed orderbook"]}
        if not fresh or not book_channel_alive:
            return {"module":"orderbook","version":VERSION,"symbol":symbol,"category":CATEGORY,
                    "timestamp":time.time(),"valid":False,
                    "book_valid":bool(state.synchronized and not self.awaiting_ws_snapshot_after_rest.get(symbol, False)
                                       and state.bids and state.asks and max(state.bids) < min(state.asks)),
                    "trade_data_valid":bool(flow.get("trade_data_fresh")),
                    "history_complete":bool(flow.get("trade_history_complete_60s")),"analysis_ready":False,
                    "signal_validity":{"top_of_book":False,"liquidity":False,"walls":False,"spoofing":False,
                                       "absorption":False,"sweep":False,"stop_hunt":False},
                    "metrics":{},"trade_flow":flow,"signals":{},
                    "warnings":unique_list(warnings),"missing_data":unique_list(missing),"errors":[],
                    "diagnostics":{"book_receive_age_seconds":receive_age,"book_event_age_seconds":event_age,
                                   "book_event_age_at_receive_seconds":event_age_at_receive,
                                   "websocket_receive_age_seconds":transport_age,
                                   "symbol_receive_age_seconds":symbol_transport_age,
                                   "book_channel_receive_age_seconds":book_channel_age,
                                   "book_channel_status":("RECENT_VALID_BOOK_MESSAGE" if book_channel_alive else
                                                           "QUIET_OR_UNVERIFIED" if subscription_session_alive else "UNAVAILABLE"),
                                   "book_channel_confirmed":book_channel_alive,
                                   "awaiting_ws_snapshot_after_rest": self.awaiting_ws_snapshot_after_rest.get(symbol, False),
                                   "book_subscription_status":book_sub_status or "UNCONFIRMED_DIRECT_MODE",
                                   "trade_subscription_status":self.trade_subscription_status.get(symbol),
                                   "transport_alive":transport_alive,
                                   "symbol_transport_alive":symbol_transport_alive,
                                   "book_snapshot_status":self.book_snapshot_status.get(symbol),
                                   "book_resync_diagnostics":copy.deepcopy(self.book_resync_diagnostics.get(symbol, {})),
                                   "update_id":state.update_id,"cross_sequence":state.cross_sequence,
                                   "resync_count":state.resync_count,"trade_data_fresh":flow["trade_data_fresh"],
                                   "data_quality":"DEGRADED","book_synchronized":state.synchronized,
                                   "book_fresh":fresh,
                                   "effective_book_history_limit":self.effective_book_history_limit.get(symbol),
                                   "effective_trade_history_limit":self.effective_trade_history_limit.get(symbol),
                                   "effective_wall_history_limit":self.effective_wall_history_limit.get(symbol),
                                   "estimated_history_memory_bytes_all_symbols":self.estimated_history_memory_bytes,
                                   "process_rss_bytes":self._process_rss_bytes,
                                   "process_memory_monitor_status":"AVAILABLE" if self._process_rss_bytes is not None else "UNAVAILABLE",
                                   "process_memory_limit_bytes":int(self.config.max_process_memory_mb*1024*1024),
                                   "memory_pressure":self._memory_pressure,
                                   "memory_monitor_status":"UNAVAILABLE" if self._memory_monitor_unavailable else "AVAILABLE",
                                   "memory_budget_scope":"PROCESS_RSS_AND_INTERNAL_HISTORY",
                               "memory_budget_semantics":"SOFT_RSS_PRESSURE_GUARD_NOT_OS_HARD_LIMIT",
                               "numeric_representation":"IEEE754_BINARY64_FLOAT_APPROXIMATION",
                               "price_tick_size_metadata_loaded":False,
                               "trade_history_continuity_verified":False,
                               "trade_history_continuity_semantics":"PUBLICTRADE_PACKET_LOSS_FREE_CONTINUITY_CANNOT_BE_PROVEN",
                                   "callback_dropped":self._callback_dropped}}
        # Signal validity is tied to the detector's actual evidence, not merely
        # to broad freshness flags. A neutral/untestable detector is not valid.
        metrics=self._liquidity_metrics(state)
        if not metrics:
            return {"module":"orderbook","version":VERSION,"symbol":symbol,"valid":False,"metrics":{},
                    "trade_flow":flow,"signals":{},"warnings":warnings,"missing_data":["valid_orderbook"],
                    "errors":["Unable to calculate metrics"]}
        walls=self._find_walls(state); behavior=self.wall_behavior_cache[symbol]
        if book_channel_alive:
            absorption=self._detect_absorption(symbol,flow)
            sweep=self._detect_sweep(symbol,flow)
            stop_hunt=self._detect_stop_hunt(symbol,flow)
        else:
            quiet_reason = "Канал стакана давно не передавал валидных обновлений; сигналы заблокированы до подтверждения"
            absorption={"detected":False,"side":None,"confidence":0.0,"type":"heuristic","reason":quiet_reason}
            sweep={"detected":False,"side":None,"confidence":0.0,"type":"possible_sweep","reason":quiet_reason}
            stop_hunt={"detected":False,"side":None,"confidence":0.0,"type":"stop_hunt_heuristic","reason":quiet_reason}
        # Execution estimates are now part of the published analysis payload.
        execution={"buy":self._estimate_execution(state,"buy",self.config.execution_notional_usdt),
                   "sell":self._estimate_execution(state,"sell",self.config.execution_notional_usdt)}
        if not self.trades[symbol]:
            missing.append("public_trades"); warnings.append("Публичные сделки ещё не накоплены")
        elif not flow["trade_data_fresh"]:
            missing.append("fresh_public_trades"); warnings.append("Поток сделок устарел")
        if len(self.book_history[symbol])<5:
            missing.append("book_history"); warnings.append("Недостаточно истории стакана")
        if not flow.get("trade_history_complete_5s", False):
            missing.append("complete_trade_history_5s")
        if not flow.get("trade_history_complete_10s", False):
            missing.append("complete_trade_history_10s")
        if not flow.get("trade_history_complete_60s", False):
            missing.append("complete_trade_history_60s"); warnings.append("История сделок за 60 секунд ещё не накоплена полностью или усечена ограничением буфера")
        warnings.extend(behavior.get("warnings",[]))
        for signal in (absorption,sweep,stop_hunt):
            if signal.get("detected") and signal.get("warning"):
                warnings.append(signal["warning"])
        trade_valid = bool(flow["trade_data_fresh"] and
                            self.trade_subscription_status.get(symbol) in ("SUBSCRIBED", "OBSERVED"))
        top_of_book_only = self.config.depth == 1
        depth_data_complete = bool(not top_of_book_only and
                                   len(state.bids) >= self.config.depth and
                                   len(state.asks) >= self.config.depth)
        if not top_of_book_only and not depth_data_complete:
            warnings.append("Получена неполная глубина стакана: доступны только фактически полученные уровни; полная depth-аналитика отключена")
            missing.append("requested_depth_incomplete")
        wall_observations = sum(len(self.wall_history[symbol][side]) for side in ("bid", "ask"))
        wall_times = [item["received_at"] for side in ("bid", "ask") for item in self.wall_history[symbol][side]]
        # Wall samples alone do not establish spoofing lifecycle coverage.
        # Require several distinct lineages, repeated observations over time,
        # and at least one observed lifecycle transition (or matured persistent
        # walls) before publishing a valid negative/positive spoofing assessment.
        current_lineages = [item for side in ("bid", "ask")
                            for item in self.previous_walls[symbol][side].values()]
        mature_lineages = [item for item in current_lineages
                           if integer(item.get("observations"), 0) >= 3
                           and (now - number(item.get("first_seen"), now)) >= self.config.spoofing_fast_removal_seconds]
        lifecycle_events = [event for event in self.wall_events[symbol]
                            if event.get("event") in ("REMOVED", "MOVED", "STRENGTHENED", "WEAKENED", "BELOW_WALL_THRESHOLD")]
        distinct_lineages = {item.get("wall_lineage") for item in current_lineages
                             if item.get("wall_lineage") is not None and integer(item.get("observations"), 0) >= 2}
        lifecycle_evidence_ready = (len(lifecycle_events) >= 1 or len(mature_lineages) >= 3)
        spoofing_history_ready = bool(len(distinct_lineages) >= 3 and len(wall_times) >= 6
                                     and max(wall_times) - min(wall_times) >= 1.0
                                     and lifecycle_evidence_ready and book_channel_alive and depth_data_complete)
        book_hist = list(self.book_history[symbol])
        recent5 = [x for x in book_hist if 0.0 <= now - x["received_at"] <= 5.5]
        recent10 = [x for x in book_hist if 0.0 <= now - x["received_at"] <= 10.5]
        recent_stop = [x for x in book_hist if 0.0 <= now - x["received_at"] <= self.config.stop_hunt_lookback_seconds]
        book_history_coverage = (book_hist[-1]["received_at"] - book_hist[0]["received_at"]
                                 if len(book_hist) >= 2 else 0.0)
        book_coverage_5s = (recent5[-1]["received_at"] - recent5[0]["received_at"]
                            if len(recent5) >= 2 else 0.0)
        book_coverage_10s = (recent10[-1]["received_at"] - recent10[0]["received_at"]
                             if len(recent10) >= 2 else 0.0)
        book_history_ready = bool(len(recent5) >= 5 and book_coverage_5s >= BOOK_HISTORY_READY_COVERAGE_SECONDS and
                                  recent5 and now - recent5[-1]["received_at"] <= self.config.stale_after_seconds)
        absorption_book_ready = bool(len(recent5) >= 3 and book_coverage_5s >= 1.0)
        sweep_book_ready = bool(len(recent10) >= 4 and book_coverage_10s >= 2.0)
        absorption_interval_trade_count = 0
        sweep_interval_trade_count = 0
        if absorption_book_ready:
            _, _, absorption_interval_trade_count = self._trade_totals_between(
                symbol, recent5[0].get("exchange_timestamp_ms"), recent5[-1].get("exchange_timestamp_ms"))
        if sweep_book_ready:
            _, _, sweep_interval_trade_count = self._trade_totals_between(
                symbol, recent10[0].get("exchange_timestamp_ms"), recent10[-1].get("exchange_timestamp_ms"))
        stop_book_ready = len(recent_stop) >= 5
        stop_interval_trade_count = 0
        if stop_book_ready:
            _, _, stop_interval_trade_count = self._trade_totals_between(
                symbol, recent_stop[0].get("exchange_timestamp_ms"), recent_stop[-1].get("exchange_timestamp_ms"))
        history_complete = bool(flow.get("trade_history_complete_60s", False) and book_history_ready)
        absorption_evidence_ready = bool(
            fresh and book_channel_alive and trade_valid
            and flow.get("trade_history_complete_5s", False)
            and absorption_book_ready and absorption_interval_trade_count > 0
        )
        sweep_evidence_ready = bool(
            fresh and book_channel_alive and trade_valid and depth_data_complete
            and flow.get("trade_history_complete_10s", False)
            and sweep_book_ready and sweep_interval_trade_count > 0
        )
        stop_hunt_evidence_ready = bool(
            fresh and book_channel_alive and trade_valid
            and flow.get("trade_history_complete_for_stop_hunt", False)
            and stop_book_ready and stop_interval_trade_count > 0
        )
        analysis_ready = bool(fresh and book_channel_alive and trade_valid and history_complete and depth_data_complete)

        imbalance=metrics["depth_within_pct_imbalance"]
        liquidity_bias=("TOP_OF_BOOK_ONLY" if top_of_book_only else
                        "PARTIAL_DEPTH_UNVERIFIED" if not depth_data_complete else
                        "BID_DOMINANT" if imbalance>.15 else "ASK_DOMINANT" if imbalance<-.15 else "BALANCED")
        depth_scope = ("TOP_OF_BOOK_ONLY" if top_of_book_only else
                       "FULL_REQUESTED_DEPTH_EXCLUDING_RPI" if depth_data_complete else "PARTIAL_REQUESTED_DEPTH_EXCLUDING_RPI")
        metrics["depth_scope"] = depth_scope
        metrics["requested_depth"] = self.config.depth
        metrics["available_bid_levels"] = len(state.bids)
        metrics["available_ask_levels"] = len(state.asks)
        metrics["depth_data_complete"] = depth_data_complete
        metrics["rpi_liquidity_included"] = False
        metrics["rpi_orderbook_stream_enabled"] = self.config.enable_rpi_orderbook
        metrics["rpi_liquidity_scope_note"] = "RPI book is maintained as a separate stream and exposed under rpi_orderbook; it is not merged into standard L2 metrics to prevent double counting."
        metrics["depth_signal_valid"] = depth_data_complete
        metrics["requested_depth"] = self.config.depth
        signals={"liquidity_bias":liquidity_bias,
                 "liquidity":{"depth_signal_valid":depth_data_complete,
                              "depth_data_complete":depth_data_complete,
                              "depth_scope":depth_scope,
                              "near_bid_depth_usdt":metrics["depth_within_pct_bid_usdt"],
                              "near_ask_depth_usdt":metrics["depth_within_pct_ask_usdt"],
                              "far_bid_depth_usdt":metrics["far_bid_depth_usdt"],
                              "far_ask_depth_usdt":metrics["far_ask_depth_usdt"],"imbalance":imbalance,
                              "bid_concentration":metrics["bid_top10_concentration"],
                              "ask_concentration":metrics["ask_top10_concentration"],
                              "largest_bid_gap_pct":metrics["largest_bid_gap_pct"],
                              "largest_ask_gap_pct":metrics["largest_ask_gap_pct"]},
                 "large_bid_walls":walls["bid"][:15],"large_ask_walls":walls["ask"][:15],
                 "wall_threshold_usdt":walls["threshold_usdt"],
                 "wall_analysis_available":bool(walls.get("available", True) and depth_data_complete),
                 "wall_analysis_scope":depth_scope,
                 "wall_behavior":copy.deepcopy(behavior),
                 "wall_lifecycle":{"recent_events":list(self.wall_events[symbol])[-100:],
                                    "bid_history_size":len(self.wall_history[symbol]["bid"]),
                                    "ask_history_size":len(self.wall_history[symbol]["ask"])},
                 "spoofing":{"suspicion":behavior["spoofing_suspicion"],"is_confirmed":False,
                             "history_ready":spoofing_history_ready,
                             "wall_observation_count":wall_observations,
                             "data_scope":"FULL_REQUESTED_DEPTH_EXCLUDING_RPI" if depth_data_complete else "INCOMPLETE_DEPTH",
                             "recent_events":list(self.spoofing_events[symbol])[-50:],
                             "event_count_60s":behavior.get("spoofing_event_count_60s",0),
                             "interpretation":"Подозрительная динамика крупных заявок; манипуляция не доказуема только по L2"},
                 "absorption":{**absorption,"interval_trade_count":absorption.get("interval_trade_count", absorption_interval_trade_count),
                               "evidence_ready":absorption_evidence_ready},
                 "liquidity_sweep":{**sweep,"interval_trade_count":sweep.get("interval_trade_count", sweep_interval_trade_count),
                                    "evidence_ready":sweep_evidence_ready},
                 "stop_hunt":{**stop_hunt, "evidence_ready":stop_hunt_evidence_ready},
                 "stop_hunt_history": [{k: v for k, v in event.items() if k != "_event_key"}
                                       for event in list(self.stop_hunt_events[symbol])[-50:]],
                 "execution_estimate":execution,"trade_dependent_data_valid":flow["trade_data_fresh"],
                 "trade_history_complete_5s":flow.get("trade_history_complete_5s", False),
                 "trade_history_complete_10s":flow.get("trade_history_complete_10s", False),
                 "trade_history_complete_60s":flow.get("trade_history_complete_60s", False)}
        return {"module":"orderbook","version":VERSION,"symbol":symbol,"category":CATEGORY,
                "timestamp":time.time(),
                "valid":bool(fresh and book_channel_alive),
                "book_valid":bool(state.synchronized and not self.awaiting_ws_snapshot_after_rest.get(symbol, False)),
                "trade_data_valid":trade_valid,"history_complete":history_complete,
                "analysis_ready":analysis_ready,
                "analysis_readiness":{
                    "top_of_book":"READY" if bool(fresh and book_channel_alive) else "UNAVAILABLE",
                    "liquidity":("READY" if bool(fresh and book_channel_alive and depth_data_complete) else
                                 "PARTIAL" if bool(fresh and book_channel_alive) else "UNAVAILABLE"),
                    "full_analysis":"READY" if analysis_ready else "WARMING_UP_OR_UNAVAILABLE",
                },
                "signal_validity":{"top_of_book":bool(fresh and book_channel_alive),
                                    "liquidity":bool(fresh and book_channel_alive and depth_data_complete),
                                    "walls":bool(fresh and book_channel_alive and depth_data_complete),
                                    "spoofing":bool(fresh and spoofing_history_ready),
                                    "absorption":absorption_evidence_ready,
                                    "sweep":sweep_evidence_ready,
                                    "stop_hunt":stop_hunt_evidence_ready},
                "metrics":metrics,"trade_flow":flow,"signals":signals,
                "liquidity_scope":"STANDARD_BYBIT_L2_EXCLUDING_RPI",
                "warnings":unique_list(warnings),"missing_data":unique_list(missing),"errors":[],
                "diagnostics":{"book_receive_age_seconds":receive_age,"book_event_age_seconds":event_age,
                                   "websocket_receive_age_seconds":transport_age,
                               "symbol_receive_age_seconds":symbol_transport_age,
                               "book_channel_receive_age_seconds":book_channel_age,
                               "transport_alive":transport_alive,
                               "symbol_transport_alive":symbol_transport_alive,
                               "update_id":state.update_id,"cross_sequence":state.cross_sequence,
                               "resync_count":state.resync_count,"last_message_type":state.last_message_type,
                               "bid_levels":len(state.bids),"ask_levels":len(state.asks),
                               "trade_buffer_size":len(self.trades[symbol]),"history_size":len(self.book_history[symbol]),
                               "spoofing_wall_observation_count":wall_observations,
                               "spoofing_distinct_wall_lineages":len(distinct_lineages),
                               "spoofing_lifecycle_event_count":len(lifecycle_events),
                               "spoofing_mature_lineage_count":len(mature_lineages),
                               "spoofing_history_ready":spoofing_history_ready,
                               "absorption_interval_trade_count":absorption_interval_trade_count,
                               "sweep_interval_trade_count":sweep_interval_trade_count,
                               "stop_hunt_interval_trade_count":stop_interval_trade_count,
                               "effective_book_history_limit":self.effective_book_history_limit.get(symbol),
                               "effective_trade_history_limit":self.effective_trade_history_limit.get(symbol),
                               "effective_wall_history_limit":self.effective_wall_history_limit.get(symbol),
                               "effective_event_history_limits":self.effective_event_history_limit.get(symbol),
                               "estimated_history_memory_bytes_all_symbols":self.estimated_history_memory_bytes,
                               "history_memory_budget_bytes":int(self.config.max_history_memory_mb*1024*1024),
                               "history_memory_budget_utilization_pct":round(
                                   self.estimated_history_memory_bytes /
                                   max(1, int(self.config.max_history_memory_mb*1024*1024)) * 100.0, 2),
                               "process_rss_bytes":self._process_rss_bytes,
                               "process_memory_monitor_status":"AVAILABLE" if self._process_rss_bytes is not None else "UNAVAILABLE",
                               "process_memory_limit_bytes":int(self.config.max_process_memory_mb*1024*1024),
                               "memory_pressure":self._memory_pressure,
                               "memory_monitor_status":"UNAVAILABLE" if self._memory_monitor_unavailable else "AVAILABLE",
                               "memory_budget_scope":"PROCESS_RSS_AND_INTERNAL_HISTORY",
                               "memory_budget_semantics":"SOFT_RSS_PRESSURE_GUARD_NOT_OS_HARD_LIMIT",
                               "numeric_representation":"IEEE754_BINARY64_FLOAT_APPROXIMATION",
                               "price_tick_size_metadata_loaded":False,
                               "trade_history_continuity_verified":False,
                               "trade_history_continuity_semantics":"PUBLICTRADE_PACKET_LOSS_FREE_CONTINUITY_CANNOT_BE_PROVEN",
                               "book_history_coverage_seconds":book_history_coverage,
                               "book_history_sample_interval_seconds":MIN_HISTORY_SAMPLE_INTERVAL,
                               "book_history_coverage_5s_seconds":book_coverage_5s,
                               "book_history_samples_5s":len(recent5),
                               "book_history_ready":book_history_ready,
                               "depth_data_complete":depth_data_complete,
                               "requested_depth":self.config.depth,
                               "actual_bid_levels":len(state.bids),
                               "actual_ask_levels":len(state.asks),
                               "analysis_ready":analysis_ready,
                               "book_valid":True,"trade_data_valid":trade_valid,
                               "history_complete":history_complete,
                               "trade_history_complete_5s":flow.get("trade_history_complete_5s", False),
                               "trade_history_complete_10s":flow.get("trade_history_complete_10s", False),
                               "trade_history_complete_60s":flow.get("trade_history_complete_60s", False),
                               "trade_history_incomplete_until_ms":flow.get("trade_history_incomplete_until_ms"),
                               "subscription_status":self.subscription_status.get(symbol),
                               "book_subscription_status":self.book_subscription_status.get(symbol),
                               "trade_subscription_status":self.trade_subscription_status.get(symbol),
                               "trade_data_fresh":flow["trade_data_fresh"],
                               "data_quality": ("DEGRADED" if not fresh or not book_channel_alive else
                                                "PARTIAL_DEPTH" if not top_of_book_only and not depth_data_complete else
                                                "TOP_OF_BOOK_ONLY" if top_of_book_only and book_history_ready else
                                                "TOP_OF_BOOK_ONLY_WARMING_UP" if top_of_book_only else
                                                "READY" if analysis_ready else "WARMING_UP"),
                               "book_synchronized": state.synchronized,
                               "awaiting_ws_snapshot_after_rest": self.awaiting_ws_snapshot_after_rest.get(symbol, False),
                               "websocket_connected": self._ws_connected,
                               "book_snapshot_status": self.book_snapshot_status.get(symbol),
                               "book_fresh": fresh,
                               "book_channel_status": ("RECENT_VALID_BOOK_MESSAGE" if book_channel_alive else
                                                       "QUIET_TRANSPORT_HEALTHY_UNVERIFIED" if subscription_session_alive and transport_alive else
                                                       "TRANSPORT_UNHEALTHY_OR_UNAVAILABLE"),
                               "book_channel_confirmed":book_channel_alive,
                               "book_channel_quiet": bool(not book_channel_alive and subscription_session_alive and transport_alive),
                               "book_channel_unverified": not book_channel_alive,
                               "callback_dropped":self._callback_dropped}}

    @_state_locked
    def get_analysis(self, symbol):
        """Return a detached snapshot; callers cannot mutate engine internals."""
        result = copy.deepcopy(self._build_analysis(symbol))
        validity = result.get("signal_validity") or {}
        top_ready = bool(validity.get("top_of_book"))
        liquidity_ready = bool(validity.get("liquidity"))
        result.setdefault("analysis_readiness", {
            "top_of_book": "READY" if top_ready else "UNAVAILABLE",
            "liquidity": "READY" if liquidity_ready else ("PARTIAL" if top_ready else "UNAVAILABLE"),
            "full_analysis": "READY" if result.get("analysis_ready") else "WARMING_UP_OR_UNAVAILABLE",
        })
        result["rpi_orderbook"] = self._rpi_analysis(symbol)
        result.setdefault("diagnostics", {})["rpi_subscription_status"] = self.rpi_subscription_status.get(symbol)
        result["diagnostics"]["rpi_delta_buffer_bytes"] = self.rpi_delta_buffer_bytes.get(symbol, 0)
        result["diagnostics"]["rpi_delta_buffer_limit_bytes"] = RPI_DELTA_BUFFER_MAX_BYTES
        result["diagnostics"]["rpi_delta_buffer_messages"] = len(self.rpi_delta_buffers.get(symbol, ()))
        result["diagnostics"]["exchange_clock_offset_ms"] = (round(self._server_clock_offset_ms, 1)
            if self._server_clock_sampled_at else None)
        result["diagnostics"]["exchange_clock_rtt_ms"] = self._server_clock_rtt_ms
        result["diagnostics"]["event_age_rejections"] = dict(self.event_age_diagnostics)
        result["liquidity_scope"] = "STANDARD_BYBIT_L2_EXCLUDING_RPI"
        result["rpi_scope"] = "SEPARATE_RPI_STREAM_NOT_MERGED_WITH_STANDARD_L2"
        return result

    @_state_locked
    def get_all_analysis(self):
        return {symbol:self.get_analysis(symbol) for symbol in self.symbols}

    # -----------------------------------------------------------------------
    # Subscription / callbacks / dispatch
    # -----------------------------------------------------------------------
    @_state_locked
    def _process_control_message(self, message):
        """Apply a successful ACK only after validating the complete topic list."""
        if not isinstance(message, dict) or message.get("op") != "subscribe":
            return
        if message.get("success") is not True:
            for symbol in self.symbols:
                self.subscription_status[symbol] = "SUBSCRIPTION_FAILED"
                self.book_subscription_status[symbol] = "FAILED"
                self.trade_subscription_status[symbol] = "FAILED"
                if self.config.enable_rpi_orderbook:
                    self.rpi_subscription_status[symbol] = "FAILED"
            return
        if "args" not in message:
            # ACKs without args are correlated by req_id in the async run loop.
            return
        args = message.get("args")
        if not isinstance(args, list) or not args or any(not isinstance(x, str) for x in args):
            raise ValueError("Malformed subscription ACK args")
        if len(args) != len(set(args)):
            raise ValueError("Duplicate topic in subscription ACK")
        validated = []
        for topic in args:
            parts = topic.split(".")
            if len(parts) == 3 and parts[0] == "orderbook" and integer(parts[1]) == self.config.depth:
                symbol = valid_symbol(parts[2])
                if symbol not in self.books:
                    raise ValueError(f"Unexpected orderbook topic: {topic}")
                validated.append(("book", symbol))
            elif len(parts) == 2 and parts[0] == "publicTrade":
                symbol = valid_symbol(parts[1])
                if symbol not in self.trades:
                    raise ValueError(f"Unexpected trade topic: {topic}")
                validated.append(("trade", symbol))
            elif len(parts) == 3 and parts[0] == "orderbook" and parts[1] == "rpi":
                symbol = valid_symbol(parts[2])
                if not self.config.enable_rpi_orderbook or symbol not in self.rpi_books:
                    raise ValueError(f"Unexpected RPI topic: {topic}")
                validated.append(("rpi", symbol))
            else:
                raise ValueError(f"Unexpected subscription ACK topic: {topic}")
        now_mono = time.monotonic()
        for kind, symbol in validated:
            if kind == "book":
                self.book_subscription_status[symbol] = "SUBSCRIBED"
                self.book_subscription_confirmed_at[symbol] = now_mono
                if not self.books[symbol].synchronized:
                    self.snapshot_deadlines[symbol] = now_mono + self.config.subscription_timeout
                    self.book_snapshot_status[symbol] = "WAITING_FOR_FIRST_SNAPSHOT"
            elif kind == "trade":
                self.trade_subscription_status[symbol] = "SUBSCRIBED"
                self.trade_subscription_confirmed_at[symbol] = now_mono
                # Coverage starts with the first valid trade, never merely with ACK.
            elif kind == "rpi":
                self.rpi_subscription_status[symbol] = "SUBSCRIBED"
                self.rpi_subscription_confirmed_at[symbol] = now_mono
                if not self.rpi_books[symbol].get("synchronized"):
                    self.rpi_snapshot_deadlines[symbol] = now_mono + self.config.subscription_timeout
        for symbol in self.symbols:
            book_ok = self.book_subscription_status.get(symbol) == "SUBSCRIBED"
            trade_ok = self.trade_subscription_status.get(symbol) == "SUBSCRIBED"
            if book_ok and trade_ok:
                self.subscription_status[symbol] = "SUBSCRIBED"
            elif book_ok or trade_ok:
                self.subscription_status[symbol] = "PARTIALLY_SUBSCRIBED"

    async def _invoke_callback(self,callback,result):
        if inspect.iscoroutinefunction(callback):
            await callback(result)
            return

        # Synchronous callbacks run in a daemon thread. Since Python cannot
        # safely kill a running thread, enforce one outstanding callback per
        # engine across all run() lifetimes to prevent thread accumulation.
        with self._sync_callback_lock:
            if self._sync_callback_active:
                raise RuntimeError(
                    "Previous synchronous callback is still running; "
                    "new callback invocation was skipped"
                )
            self._sync_callback_active = True
            self._sync_callback_started_at = time.monotonic()

        loop = asyncio.get_running_loop()
        completed = loop.create_future()

        def deliver(value=None, error=None):
            if completed.done():
                return
            if error is not None:
                completed.set_exception(error)
            else:
                completed.set_result(value)

        def invoke():
            try:
                value = callback(result)
            except BaseException as exc:
                if not isinstance(exc, Exception):
                    exc = RuntimeError(f"Callback terminated with {type(exc).__name__}")
                try:
                    loop.call_soon_threadsafe(deliver, None, exc)
                except RuntimeError:
                    pass
            else:
                try:
                    loop.call_soon_threadsafe(deliver, value, None)
                except RuntimeError:
                    pass
            finally:
                finished_at = time.monotonic()
                with self._sync_callback_lock:
                    started_at = self._sync_callback_started_at
                    self._sync_callback_last_duration = (
                        max(0.0, finished_at - started_at) if started_at is not None else None
                    )
                    self._sync_callback_last_finished_at = time.time()
                    self._sync_callback_started_at = None
                    self._sync_callback_active = False

        try:
            threading.Thread(
                target=invoke,
                name="orderbook-callback",
                daemon=True,
            ).start()
        except BaseException:
            with self._sync_callback_lock:
                self._sync_callback_active = False
                self._sync_callback_started_at = None
            raise

        returned = await completed
        if inspect.isawaitable(returned):
            await returned

    async def _callback_worker(self,callback):
        while True:
            result=await self._callback_queue.get()
            try:
                if result is None:
                    return
                started=time.monotonic()
                try:
                    await self._invoke_callback(callback,result)
                except asyncio.CancelledError:
                    raise
                except Exception:
                    logger.exception("Callback failed for %s",result.get("symbol"))
                elapsed=time.monotonic()-started
                if elapsed>self.config.callback_warning_seconds:
                    logger.warning("Slow callback %.2fs for %s",elapsed,result.get("symbol"))
            finally:
                self._callback_queue.task_done()

    def _queue_callback(self,result):
        if self._callback_queue is None:
            return
        try:
            self._callback_queue.put_nowait(result)
        except asyncio.QueueFull:
            try:
                self._callback_queue.get_nowait(); self._callback_queue.task_done(); self._callback_dropped+=1
            except asyncio.QueueEmpty:
                pass
            try:
                self._callback_queue.put_nowait(result)
            except asyncio.QueueFull:
                self._callback_dropped+=1

    def _schedule_book_resync(self, symbol):
        """Schedule bounded REST recovery for one core L2 symbol only."""
        if symbol not in self.books or self._loop is None or self.stop_event.is_set():
            return False
        symbol_epoch = self._symbol_epochs.get(symbol, 0)
        existing = self._book_resync_tasks.get(symbol)
        if existing is not None and not existing.done():
            return True

        def create_task():
            if (symbol not in self.books or self._symbol_epochs.get(symbol) != symbol_epoch
                    or self.stop_event.is_set()):
                return
            current = self._book_resync_tasks.get(symbol)
            if current is None or current.done():
                self._book_resync_tasks[symbol] = self._loop.create_task(
                    self._book_resync_worker(symbol, symbol_epoch))
        try:
            if threading.get_ident() == self._loop_thread_id:
                create_task()
            else:
                self._loop.call_soon_threadsafe(create_task)
            return True
        except RuntimeError:
            return False

    async def _book_resync_worker(self, symbol, symbol_epoch=None):
        """Recover one L2 topic using ACK-correlated unsubscribe then subscribe."""
        if symbol_epoch is None:
            symbol_epoch = self._symbol_epochs.get(symbol, 0)
        generation = self._ws_generation
        attempt = 0
        rest_fallback_attempted = False
        preserve_rest_baseline = False
        topic = f"orderbook.{self.config.depth}.{symbol}"
        loop = asyncio.get_running_loop()
        owned_request_ids = set()

        async def send_and_wait_ack(op, request_id, timeout):
            future = loop.create_future()
            with self._state_lock:
                self._book_resubscribe_waiters[request_id] = future
                target = self._book_unsubscribe_requests if op == "unsubscribe" else self._book_resubscribe_requests
                target[request_id] = topic
                owned_request_ids.add(request_id)
            try:
                await self._websocket.send(json.dumps({"op": op, "args": [topic], "req_id": request_id}))
                await asyncio.wait_for(future, timeout=timeout)
            finally:
                with self._state_lock:
                    self._book_resubscribe_waiters.pop(request_id, None)
                    self._book_unsubscribe_requests.pop(request_id, None)
                    self._book_resubscribe_requests.pop(request_id, None)

        try:
            while (not self.stop_event.is_set() and symbol in self.books
                   and self._symbol_epochs.get(symbol) == symbol_epoch):
                if generation != self._ws_generation or not self._ws_connected or self._websocket is None:
                    return
                attempt += 1
                attempt_started = time.monotonic()
                request_base = f"ob-resub-{generation}-{symbol}-{attempt}-{int(attempt_started * 1000)}"
                try:
                    with self._state_lock:
                        if symbol not in self.books or self._symbol_epochs.get(symbol) != symbol_epoch:
                            return
                        state = self.books[symbol]
                        if not preserve_rest_baseline:
                            state.clear()
                            self._reset_book_epoch(symbol)
                            self.awaiting_ws_snapshot_after_rest[symbol] = False
                        self.book_snapshot_status[symbol] = (
                            "REST_BASELINE_WAITING_FOR_WS_CONFIRMATION"
                            if preserve_rest_baseline else "TARGETED_RESUBSCRIBE_IN_PROGRESS"
                        )
                        self.book_subscription_status[symbol] = "PENDING"
                        self.book_last_ws_rx_at[symbol] = 0.0
                        self.snapshot_deadlines[symbol] = attempt_started + self.config.subscription_timeout
                        self._book_resync_failures[symbol] = self._book_resync_failures.get(symbol, 0)
                        diag = self.book_resync_diagnostics.setdefault(symbol, {})
                        diag.update({"attempts": attempt, "last_attempt_at": time.time(),
                                     "last_reason": None, "last_ack_stage": "WAITING_UNSUBSCRIBE_ACK",
                                     "last_generation": generation, "last_attempt_number": attempt,
                                     "last_unsubscribe_req_id": request_base + "-unsub",
                                     "last_subscribe_req_id": request_base + "-sub"})
                        self._book_resubscribe_topics.add(topic)

                    # ACK must confirm unsubscribe before subscribe is sent. A fixed sleep
                    # cannot establish server-side ordering and is unsafe under latency.
                    await send_and_wait_ack("unsubscribe", request_base + "-unsub",
                                             self.config.subscription_timeout)
                    if (generation != self._ws_generation or not self._ws_connected
                            or symbol not in self.books or self._symbol_epochs.get(symbol) != symbol_epoch):
                        return
                    with self._state_lock:
                        if symbol not in self.books or self._symbol_epochs.get(symbol) != symbol_epoch:
                            return
                        self.book_resync_diagnostics[symbol].update({
                            "last_ack_stage": "UNSUBSCRIBE_ACKED",
                            "last_unsubscribe_ack_at": time.time()})

                    await send_and_wait_ack("subscribe", request_base + "-sub",
                                             self.config.subscription_timeout)
                    if (generation != self._ws_generation or not self._ws_connected
                            or symbol not in self.books or self._symbol_epochs.get(symbol) != symbol_epoch):
                        return
                    with self._state_lock:
                        if symbol not in self.books or self._symbol_epochs.get(symbol) != symbol_epoch:
                            return
                        self.book_snapshot_status[symbol] = "WAITING_FOR_TARGETED_WS_SNAPSHOT"
                        self.book_resync_diagnostics[symbol].update({
                            "last_ack_stage": "SUBSCRIBE_ACKED_WAITING_SNAPSHOT",
                            "last_subscribe_ack_at": time.time()})

                    deadline = time.monotonic() + self.config.subscription_timeout
                    while (time.monotonic() < deadline and not self.stop_event.is_set()
                           and symbol in self.books and self._symbol_epochs.get(symbol) == symbol_epoch):
                        if generation != self._ws_generation or not self._ws_connected:
                            return
                        with self._state_lock:
                            state = self.books.get(symbol)
                            recovered = bool(state and state.synchronized and
                                self.book_last_ws_rx_at.get(symbol, 0.0) >= attempt_started and
                                not self.awaiting_ws_snapshot_after_rest.get(symbol, False))
                        if recovered:
                            with self._state_lock:
                                self._book_resync_failures[symbol] = 0
                                self.book_snapshot_status[symbol] = "READY_AFTER_TARGETED_RESUBSCRIBE"
                                self.snapshot_deadlines.pop(symbol, None)
                                diag = self.book_resync_diagnostics[symbol]
                                diag.update({"last_success_at": time.time(), "last_snapshot_at": time.time(),
                                             "last_reason": None, "last_ack_stage": "SNAPSHOT_CONFIRMED"})
                            logger.info("Core orderbook recovered by targeted WS resubscribe: %s", symbol)
                            return
                        await asyncio.sleep(0.20)
                    raise asyncio.TimeoutError("WebSocket snapshot not received after subscribe ACK")
                except asyncio.CancelledError:
                    raise
                except Exception as exc:
                    with self._state_lock:
                        if symbol not in self.books or self._symbol_epochs.get(symbol) != symbol_epoch:
                            return
                        self._book_resync_failures[symbol] = self._book_resync_failures.get(symbol, 0) + 1
                        self.book_snapshot_status[symbol] = "TARGETED_RESUBSCRIBE_FAILED"
                        self.snapshot_deadlines.pop(symbol, None)
                        diag = self.book_resync_diagnostics.setdefault(symbol, {})
                        diag["last_reason"] = f"{type(exc).__name__}: {exc}"[:240]
                        diag["last_ack_stage"] = "FAILED"
                    logger.warning("Targeted orderbook resubscribe failed for %s (attempt %s): %s",
                                   symbol, attempt, exc)

                    # One bounded REST fallback provides a provisional baseline
                    # when WS unsubscribe/subscribe recovery is failing. The
                    # baseline is never treated as live: _apply_rest_snapshot
                    # requires a subsequent authoritative WS snapshot.
                    if not rest_fallback_attempted and not self.stop_event.is_set():
                        rest_fallback_attempted = True
                        try:
                            rest_snapshot = await asyncio.to_thread(
                                get_rest_snapshot, symbol, self.config.depth,
                                self.config.rest_timeout, self.config.rest_base_url
                            )
                            with self._state_lock:
                                if (symbol not in self.books
                                        or self._symbol_epochs.get(symbol) != symbol_epoch
                                        or generation != self._ws_generation):
                                    return
                                rest_result = self._apply_rest_snapshot(
                                    symbol, rest_snapshot, symbol_epoch=symbol_epoch
                                )
                                preserve_rest_baseline = bool(rest_result.get("applied"))
                                if preserve_rest_baseline:
                                    self.book_resync_diagnostics.setdefault(symbol, {}).update({
                                        "rest_fallback_at": time.time(),
                                        "rest_fallback_status": "APPLIED_PROVISIONAL",
                                        "rest_fallback_update_id": rest_result.get("update_id"),
                                        "rest_fallback_cross_sequence": rest_result.get("cross_sequence"),
                                    })
                                else:
                                    self.book_resync_diagnostics.setdefault(symbol, {}).update({
                                        "rest_fallback_at": time.time(),
                                        "rest_fallback_status": "REJECTED",
                                        "rest_fallback_reason": rest_result.get("reason"),
                                    })
                            if preserve_rest_baseline:
                                logger.info("Applied provisional REST orderbook baseline for %s; awaiting WS confirmation",
                                            symbol)
                        except asyncio.CancelledError:
                            raise
                        except Exception as rest_exc:
                            with self._state_lock:
                                self.book_resync_diagnostics.setdefault(symbol, {}).update({
                                    "rest_fallback_at": time.time(),
                                    "rest_fallback_status": "FAILED",
                                    "rest_fallback_reason": f"{type(rest_exc).__name__}: {rest_exc}"[:240],
                                })
                            logger.warning("REST orderbook fallback failed for %s: %s", symbol, rest_exc)
                # Keep trying with capped exponential backoff; no tight retry loop.
                await asyncio.sleep(min(30.0, 2.0 ** min(attempt - 1, 5)))
        finally:
            with self._state_lock:
                # Only this worker may clean up request IDs it registered.
                # An old cancelled worker must not erase a replacement worker's
                # requests for the same symbol/topic.
                for request_id in tuple(owned_request_ids):
                    self._book_unsubscribe_requests.pop(request_id, None)
                    self._book_resubscribe_requests.pop(request_id, None)
                    future = self._book_resubscribe_waiters.pop(request_id, None)
                    if future is not None and not future.done():
                        future.cancel()
                current = self._book_resync_tasks.get(symbol)
                if current is asyncio.current_task():
                    self._book_resync_tasks.pop(symbol, None)
                    self._book_resubscribe_topics.discard(topic)

    def _dispatch_market_message(self,message):
        if not isinstance(message,dict):
            return None
        topic=str(message.get("topic",""))
        if topic.startswith("orderbook.rpi."):
            parts = topic.split(".")
            symbol = valid_symbol(parts[-1]) if parts else None
            changed = self.process_rpi_orderbook_message(message)
            if (not changed and symbol in self.rpi_books
                    and not self.rpi_books[symbol].get("synchronized")
                    and not self.rpi_awaiting_ws_snapshot_after_rest.get(symbol, False)):
                self._schedule_rpi_resync(symbol)
            return symbol if changed else None
        if topic.startswith("orderbook."):
            parts = topic.split(".")
            symbol = valid_symbol(parts[-1]) if parts else None
            changed=self.process_orderbook_message(message)
            if not changed:
                state=self.books.get(symbol)
                if state is not None and not state.synchronized:
                    # Isolate a bad symbol: REST-recover it independently instead
                    # of tearing down the shared socket for every subscribed market.
                    self._schedule_book_resync(symbol)
            return symbol if changed else None
        if topic.startswith("publicTrade."):
            parts = topic.split(".")
            symbol = valid_symbol(parts[-1]) if parts else None
            return symbol if self.process_trade_message(message) else None
        return None

    async def _emit(self,callback,interval,symbols=None):
        if callback is None:
            return
        now=time.monotonic()
        selected = list(self.symbols) if symbols is None else [s for s in unique_list(symbols) if s in self.books]
        for symbol in selected:
            if now-self.last_emit.get(symbol,0)<interval:
                continue
            self.last_emit[symbol]=now
            self._queue_callback(self.get_analysis(symbol))

    async def _resolve_websocket_addresses(self, host, timeout):
        """Resolve DNS in one daemon thread, with timeout and single-flight protection.

        getaddrinfo cannot be force-cancelled safely. If it outlives the timeout,
        the outstanding daemon thread remains the sole resolver until it exits;
        subsequent reconnects won't create additional resolver threads.
        """
        with self._dns_resolution_lock:
            if self._dns_resolution_active:
                raise RuntimeError("Previous DNS resolution is still running")
            self._dns_resolution_active = True

        loop = asyncio.get_running_loop()
        result_future = loop.create_future()

        def publish(value=None, error=None):
            if result_future.done():
                return
            if error is not None:
                result_future.set_exception(error)
            else:
                result_future.set_result(value)

        def resolve():
            try:
                addresses = _resolve_public_host(host, 443)
            except BaseException as exc:
                if not isinstance(exc, Exception):
                    exc = RuntimeError(f"DNS resolver terminated with {type(exc).__name__}")
                try:
                    loop.call_soon_threadsafe(publish, None, exc)
                except RuntimeError:
                    pass
            else:
                try:
                    loop.call_soon_threadsafe(publish, addresses, None)
                except RuntimeError:
                    pass
            finally:
                with self._dns_resolution_lock:
                    self._dns_resolution_active = False

        try:
            threading.Thread(
                target=resolve,
                name="orderbook-dns-resolver",
                daemon=True,
            ).start()
        except BaseException:
            with self._dns_resolution_lock:
                self._dns_resolution_active = False
            raise

        if self.stop_event.is_set():
            result_future.cancel()
            raise asyncio.CancelledError

        stop_task = asyncio.create_task(self.stop_event.wait())
        try:
            done, _ = await asyncio.wait(
                {result_future, stop_task},
                timeout=max(1.0, float(timeout)),
                return_when=asyncio.FIRST_COMPLETED,
            )
            if result_future in done:
                return result_future.result()
            result_future.cancel()
            if stop_task in done and self.stop_event.is_set():
                raise asyncio.CancelledError
            raise asyncio.TimeoutError("DNS resolution timed out")
        finally:
            if not stop_task.done():
                stop_task.cancel()
            await asyncio.gather(stop_task, return_exceptions=True)

    async def run(self,on_update=None,emit_interval=None):
        try:
            import websockets
        except ImportError as exc:
            raise RuntimeError(
                "ORDERBOOK 2.1.0 requires websockets >= 15.0.0; "
                "install with: pip install 'websockets>=15.0.0'"
            ) from exc
        if self._running:
            raise RuntimeError("OrderBookEngine already running")
        _require_supported_websockets(websockets)
        # Bind a fresh event to this run's event loop. Reusing an asyncio.Event
        # across separate asyncio.run()/event-loop lifetimes is not safe.
        self.stop_event = asyncio.Event()
        self._running=True
        self._loop = asyncio.get_running_loop()
        self._loop_thread_id = threading.get_ident()
        interval=max(.1,finite_positive(emit_interval,self.config.emit_interval))
        if on_update is not None:
            self._callback_queue=asyncio.Queue(maxsize=self.config.callback_queue_size)
            self._callback_task=asyncio.create_task(self._callback_worker(on_update))
        delay=self.config.reconnect_min_seconds
        try:
            while not self.stop_event.is_set():
                if (not self._server_clock_sampled_at
                        or time.monotonic() - self._server_clock_sampled_at > 60.0):
                    try:
                        clock_result = await asyncio.to_thread(self._calibrate_server_clock)
                        logger.info("ORDERBOOK exchange clock ready: %s", clock_result)
                    except Exception as clock_exc:
                        # Keep the last known-good calibration for up to five minutes.
                        # If none exists, freshness checks remain fail-closed on local time.
                        if (not self._server_clock_sampled_at
                                or time.monotonic() - self._server_clock_sampled_at > 300.0):
                            self._server_clock_sampled_at = 0.0
                            self._server_clock_offset_ms = 0.0
                        logger.warning("Bybit clock calibration unavailable; using %s clock: %s",
                                       "last known-good exchange" if self._server_clock_sampled_at else "local",
                                       f"{type(clock_exc).__name__}: {clock_exc}")
                try:
                    ws_parsed = _validate_public_websocket_url(self.config.websocket_url)
                    ws_host = ws_parsed.hostname.rstrip(".").lower()
                    # DNS is blocking; resolve it off-loop with a bounded wait,
                    # then pin every attempt to a validated public IP (no second lookup).
                    # A timed-out system resolver cannot be force-stopped safely;
                    # single-flight protection prevents additional resolver threads.
                    ws_addresses = await self._resolve_websocket_addresses(
                        ws_host, timeout=max(3.0, float(self.config.rest_timeout))
                    )
                    # _resolve_public_host returns validated addresses in IPv4-first order.
                    # Do not randomize: constrained Codespaces networks often have no IPv6 route.
                    # Keep the official hostname for TLS SNI and the HTTP Host header.
                    ws_connect_kwargs = {
                        "port": 443,
                        "server_hostname": ws_host,
                        "ping_interval": 20,
                        "ping_timeout": 20,
                        "close_timeout": 5,
                        "open_timeout": 15,
                        "max_size": 8 * 1024 * 1024,
                        "proxy": None,
                    }
                    async with _pinned_websocket_connection(
                        websockets, self.config.websocket_url, ws_addresses, ws_connect_kwargs
                    ) as websocket:
                        self._ws_generation += 1
                        self._book_resubscribe_topics.clear()
                        self._book_resubscribe_requests.clear()
                        self._book_unsubscribe_requests.clear()
                        for waiter in self._book_resubscribe_waiters.values():
                            if not waiter.done(): waiter.cancel()
                        self._book_resubscribe_waiters.clear()
                        self._websocket = websocket
                        with self._state_lock:
                            self._ws_connected = True
                            self._last_ws_rx_at = time.monotonic()
                            self._last_ws_pong_at = self._last_ws_rx_at
                            for symbol in list(self.symbols):
                                self._reset_book_session(symbol)
                        self.subscription_status.clear()
                        self.snapshot_deadlines.clear()
                        core_topics, rpi_topics = [], []
                        for symbol in self.symbols:
                            core_topics.extend((f"orderbook.{self.config.depth}.{symbol}", f"publicTrade.{symbol}"))
                            if self.config.enable_rpi_orderbook:
                                rpi_topics.append(f"orderbook.rpi.{symbol}")
                        topics = core_topics + rpi_topics
                        # Capture the revision together with the symbol snapshot.
                        # Updates before this point are included in the initial subscribe.
                        revision = self._subscription_revision
                        batches = []
                        batch_index = 0
                        # Keep optional RPI subscriptions in isolated batches:
                        # an unsupported RPI topic must not take down core L2/trades.
                        for topic_group in (core_topics, rpi_topics):
                            for start_index in range(0, len(topic_group), 10):
                                batch = topic_group[start_index:start_index + 10]
                                req_id = f"ob{revision}-{batch_index}"
                                batches.append((req_id, batch))
                                batch_index += 1
                        expected = set(topics)
                        pending_requests = {req_id: list(batch) for req_id, batch in batches}
                        pending_order = deque(req_id for req_id, _ in batches)
                        ignored_optional_ack_ids = set()
                        dynamic_request_ids = set()
                        topic_status = set()
                        for req_id, batch in batches:
                            await websocket.send(json.dumps({"op": "subscribe", "args": batch, "req_id": req_id}))
                        connected_at = last_ping = time.monotonic()
                        delay = self.config.reconnect_min_seconds
                        with self._state_lock:
                            for symbol in self.symbols:
                                self.subscription_status[symbol] = "PENDING_SUBSCRIPTION"
                                self.book_subscription_status[symbol] = "PENDING"
                                self.trade_subscription_status[symbol] = "PENDING"
                                self.rpi_subscription_status[symbol] = "PENDING" if self.config.enable_rpi_orderbook else "DISABLED"
                        while not self.stop_event.is_set():
                            self._check_process_memory_budget()
                            # Apply symbol-universe changes incrementally on the live
                            # socket. Wait until the current subscribe ACK batch is
                            # complete, then diff acknowledged topics against the
                            # latest desired symbol set. A ranking refresh alone no
                            # longer forces a shared-WebSocket reconnect.
                            if self._subscription_revision != revision and not pending_requests:
                                delta = calculate_subscription_delta(
                                    expected, self.symbols, self.config.depth, self.config.enable_rpi_orderbook
                                )
                                removed_symbols = delta["removed_symbols"]
                                added_symbols = delta["added_symbols"]
                                removed_topics = delta["removed_topics"]
                                if removed_topics:
                                    for topic in removed_topics:
                                        expected.discard(topic)
                                        topic_status.discard(topic)
                                    try:
                                        await websocket.send(json.dumps({"op": "unsubscribe", "args": removed_topics}))
                                    except Exception as unsubscribe_exc:
                                        logger.warning("Dynamic Bybit unsubscribe request failed; stale topics will be ignored locally: %s", unsubscribe_exc)
                                added_core_topics = delta["added_core_topics"]
                                added_rpi_topics = delta["added_rpi_topics"]
                                for symbol in added_symbols:
                                    self.subscription_status[symbol] = "PENDING_SUBSCRIPTION"
                                    self.book_subscription_status[symbol] = "PENDING"
                                    self.trade_subscription_status[symbol] = "PENDING"
                                    self.rpi_subscription_status[symbol] = "PENDING" if self.config.enable_rpi_orderbook else "DISABLED"
                                dynamic_batches = []
                                dynamic_index = 0
                                for topic_group in (added_core_topics, added_rpi_topics):
                                    for start_index in range(0, len(topic_group), 10):
                                        batch = topic_group[start_index:start_index + 10]
                                        req_id = f"ob-dyn-{self._subscription_revision}-{int(time.monotonic() * 1000)}-{dynamic_index}"
                                        dynamic_batches.append((req_id, batch))
                                        dynamic_index += 1
                                for req_id, batch in dynamic_batches:
                                    pending_requests[req_id] = list(batch)
                                    pending_order.append(req_id)
                                    dynamic_request_ids.add(req_id)
                                    expected.update(batch)
                                    await websocket.send(json.dumps({"op": "subscribe", "args": batch, "req_id": req_id}))
                                if pending_requests:
                                    connected_at = time.monotonic()
                                revision = self._subscription_revision
                            if pending_requests and time.monotonic() - connected_at > self.config.subscription_timeout:
                                optional_rpi_ids = [rid for rid, batch in pending_requests.items()
                                                    if batch and all(topic.startswith("orderbook.rpi.") for topic in batch)]
                                for rid in optional_rpi_ids:
                                    batch = pending_requests.pop(rid, [])
                                    # A late optional ACK/rejection must never be
                                    # mistaken for an unknown core subscription ACK.
                                    ignored_optional_ack_ids.add(str(rid))
                                    dynamic_request_ids.discard(rid)
                                    try:
                                        pending_order.remove(rid)
                                    except ValueError:
                                        pass
                                    recovery_deadline = time.monotonic() + 0.1
                                    for topic in batch:
                                        symbol = valid_symbol(topic.rsplit(".", 1)[-1])
                                        if symbol in self.rpi_subscription_status:
                                            self.rpi_subscription_status[symbol] = "ACK_TIMEOUT"
                                            # Trigger the existing per-symbol REST
                                            # recovery path without restarting shared L2.
                                            if not self.rpi_books[symbol].get("synchronized"):
                                                self.rpi_snapshot_deadlines[symbol] = recovery_deadline
                                # A missing ACK for a dynamically added symbol is
                                # isolated to that symbol batch. Do not reconnect all
                                # healthy markets because one new topic is unavailable.
                                dynamic_timeouts = [rid for rid in list(dynamic_request_ids)
                                                    if rid in pending_requests]
                                for rid in dynamic_timeouts:
                                    batch = pending_requests.pop(rid, [])
                                    dynamic_request_ids.discard(rid)
                                    try:
                                        pending_order.remove(rid)
                                    except ValueError:
                                        pass
                                    for topic in batch:
                                        expected.discard(topic)
                                        timed_out_symbol = valid_symbol(topic.rsplit(".", 1)[-1])
                                        if not timed_out_symbol:
                                            continue
                                        if topic.startswith(f"orderbook.{self.config.depth}."):
                                            self.book_subscription_status[timed_out_symbol] = "ACK_TIMEOUT"
                                            self.book_snapshot_status[timed_out_symbol] = "DYNAMIC_SUBSCRIPTION_ACK_TIMEOUT"
                                        elif topic.startswith("publicTrade."):
                                            self.trade_subscription_status[timed_out_symbol] = "ACK_TIMEOUT"
                                        elif topic.startswith("orderbook.rpi."):
                                            self.rpi_subscription_status[timed_out_symbol] = "ACK_TIMEOUT"
                                        self.subscription_status[timed_out_symbol] = "PARTIAL_SUBSCRIPTION_TIMEOUT"
                                if pending_requests:
                                    raise RuntimeError("Subscription acknowledgement timeout: " + ", ".join(sorted(pending_requests)))
                            now_mono = time.monotonic()
                            expired_snapshots = [symbol for symbol, deadline in list(self.snapshot_deadlines.items())
                                                 if now_mono > deadline and
                                                 (not self.books[symbol].synchronized or
                                                  self.awaiting_ws_snapshot_after_rest.get(symbol, False))
                                                 and (self._book_resync_tasks.get(symbol) is None
                                                      or self._book_resync_tasks[symbol].done())]
                            expired_initial = []
                            for expired_symbol in expired_snapshots:
                                if self.awaiting_ws_snapshot_after_rest.get(expired_symbol, False):
                                    # A manually requested REST baseline is provisional. Recover
                                    # only this topic instead of restarting the shared socket.
                                    self.snapshot_deadlines.pop(expired_symbol, None)
                                    self._schedule_book_resync(expired_symbol)
                                else:
                                    expired_initial.append(expired_symbol)
                            if expired_initial:
                                # Initial snapshot failure is isolated to its symbol.
                                # Keep healthy instruments on the existing shared socket.
                                for expired_symbol in expired_initial:
                                    self.snapshot_deadlines.pop(expired_symbol, None)
                                    self.book_snapshot_status[expired_symbol] = "INITIAL_SNAPSHOT_TIMEOUT_TARGETED_RECOVERY"
                                    self._schedule_book_resync(expired_symbol)
                            # RPI initial data timeout or failed REST reconciliation is
                            # retried independently; standard L2 is never reconnected for RPI alone.
                            expired_rpi = [symbol for symbol, deadline in list(self.rpi_snapshot_deadlines.items())
                                           if now_mono > deadline and
                                           (self.rpi_awaiting_ws_snapshot_after_rest.get(symbol, False)
                                            or not self.rpi_books[symbol].get("synchronized"))]
                            for rpi_symbol in expired_rpi:
                                self.rpi_books[rpi_symbol]["synchronized"] = False
                                self.rpi_awaiting_ws_snapshot_after_rest[rpi_symbol] = False
                                self.rpi_snapshot_deadlines.pop(rpi_symbol, None)
                                self.rpi_subscription_status[rpi_symbol] = "WS_CONFIRMATION_TIMEOUT"
                                self._schedule_rpi_resync(rpi_symbol)
                            if now_mono - self._last_ws_pong_at > 45.0:
                                raise RuntimeError("Bybit application heartbeat timeout")
                            # Bybit application-level heartbeat is checked on every
                            # loop iteration, including malformed/control-message paths.
                            if time.monotonic() - last_ping >= 20:
                                await websocket.send(json.dumps({"op": "ping"}))
                                last_ping = time.monotonic()
                            try:
                                raw = await asyncio.wait_for(websocket.recv(), timeout=1.0)
                            except asyncio.TimeoutError:
                                await self._emit(on_update, interval)
                                continue
                            with self._state_lock:
                                self._last_ws_rx_at = time.monotonic()
                            try:
                                message = json.loads(raw)
                            except (json.JSONDecodeError, TypeError):
                                logger.warning("Invalid WS JSON")
                                continue
                            if not isinstance(message, dict):
                                continue
                            if message.get("op") == "unsubscribe":
                                req_id_text = str(message.get("req_id") or "").strip()
                                target_topic = self._book_unsubscribe_requests.pop(req_id_text, None) if req_id_text else None
                                if target_topic is not None:
                                    waiter = self._book_resubscribe_waiters.get(req_id_text)
                                    ack_args = message.get("args")
                                    # Bybit public WS command ACK examples omit `args`.
                                    # Correlate by req_id + op; validate topic only when
                                    # the server actually includes an args field.
                                    if ack_args is not None and (
                                            not isinstance(ack_args, list) or ack_args != [target_topic]):
                                        if waiter is not None and not waiter.done():
                                            waiter.set_exception(RuntimeError("Unsubscribe ACK topic mismatch"))
                                        logger.warning("Ignoring unsubscribe ACK with mismatched topic for %s", req_id_text)
                                        continue
                                    if message.get("success") is True:
                                        if waiter is not None and not waiter.done():
                                            waiter.set_result(True)
                                    else:
                                        error = RuntimeError(str(message.get("ret_msg") or message.get("retMsg") or "unsubscribe rejected"))
                                        if waiter is not None and not waiter.done():
                                            waiter.set_exception(error)
                                    continue
                                logger.debug("Ignoring unmatched unsubscribe ACK: %s", req_id_text)
                                continue
                            if message.get("op") == "subscribe":
                                if message.get("success") is not True:
                                    failed_req = str(message.get("req_id") or "").strip()
                                    if failed_req and failed_req in ignored_optional_ack_ids:
                                        ignored_optional_ack_ids.discard(failed_req)
                                        logger.debug("Ignoring late optional RPI rejection ACK: %s", failed_req)
                                        continue
                                    failed_batch = pending_requests.get(failed_req, []) if failed_req else []
                                    rejected_args = message.get("args")
                                    rejected_topics_for_dynamic = ([str(x) for x in rejected_args if isinstance(x, str)]
                                                                    if isinstance(rejected_args, list) else [])
                                    if not failed_req and rejected_topics_for_dynamic:
                                        dynamic_match = next((rid for rid in dynamic_request_ids
                                                              if set(pending_requests.get(rid, [])) == set(rejected_topics_for_dynamic)), None)
                                        if dynamic_match:
                                            failed_req = dynamic_match
                                            failed_batch = pending_requests.get(failed_req, [])
                                    if failed_req and failed_req in dynamic_request_ids:
                                        pending_requests.pop(failed_req, None)
                                        dynamic_request_ids.discard(failed_req)
                                        try:
                                            pending_order.remove(failed_req)
                                        except ValueError:
                                            pass
                                        for topic in failed_batch:
                                            expected.discard(topic)
                                            failed_symbol = valid_symbol(topic.rsplit(".", 1)[-1])
                                            if not failed_symbol:
                                                continue
                                            if topic.startswith(f"orderbook.{self.config.depth}."):
                                                self.book_subscription_status[failed_symbol] = "DYNAMIC_SUBSCRIPTION_REJECTED"
                                                self.book_snapshot_status[failed_symbol] = "DYNAMIC_SUBSCRIPTION_REJECTED"
                                            elif topic.startswith("publicTrade."):
                                                self.trade_subscription_status[failed_symbol] = "DYNAMIC_SUBSCRIPTION_REJECTED"
                                            elif topic.startswith("orderbook.rpi."):
                                                self.rpi_subscription_status[failed_symbol] = "REJECTED"
                                            self.subscription_status[failed_symbol] = "PARTIAL_SUBSCRIPTION_REJECTED"
                                        logger.warning("Dynamic Bybit subscription rejected; other symbols remain connected: %s",
                                                       message.get("ret_msg") or message.get("retMsg") or message)
                                        continue
                                    if not failed_req and pending_order:
                                        candidate_id = pending_order[0]
                                        candidate_batch = pending_requests.get(candidate_id, [])
                                        if candidate_batch and all(topic.startswith("orderbook.rpi.") for topic in candidate_batch):
                                            failed_req, failed_batch = candidate_id, candidate_batch
                                    if failed_batch and all(topic.startswith("orderbook.rpi.") for topic in failed_batch):
                                        pending_requests.pop(failed_req, None)
                                        dynamic_request_ids.discard(failed_req)
                                        try:
                                            pending_order.remove(failed_req)
                                        except ValueError:
                                            pass
                                        for topic in failed_batch:
                                            failed_symbol = valid_symbol(topic.rsplit(".", 1)[-1])
                                            if failed_symbol in self.rpi_subscription_status:
                                                self.rpi_subscription_status[failed_symbol] = "REJECTED"
                                        logger.warning("Optional Bybit RPI subscription rejected: %s", message.get("ret_msg") or message.get("retMsg") or message)
                                        continue
                                    targeted_rejected = self._book_resubscribe_requests.pop(failed_req, None) if failed_req else None
                                    if failed_req.startswith("ob-resub-") and targeted_rejected is None:
                                        logger.debug("Ignoring late targeted orderbook resubscribe rejection ACK: %s", failed_req)
                                        continue
                                    if targeted_rejected:
                                        waiter = self._book_resubscribe_waiters.get(failed_req)
                                        if waiter is not None and not waiter.done():
                                            waiter.set_exception(RuntimeError(str(message.get("ret_msg") or message.get("retMsg") or "subscribe rejected")))
                                        self._book_resubscribe_topics.discard(targeted_rejected)
                                        rejected_symbol = valid_symbol(targeted_rejected.rsplit(".", 1)[-1])
                                        if rejected_symbol in self.book_snapshot_status:
                                            self.book_snapshot_status[rejected_symbol] = "TARGETED_RESUBSCRIBE_REJECTED"
                                        logger.warning("Targeted Bybit orderbook resubscribe rejected: %s",
                                                       message.get("ret_msg") or message.get("retMsg") or message)
                                        continue
                                    rejected_args = message.get("args")
                                    rejected_topics = ([str(x) for x in rejected_args if isinstance(x, str)]
                                                       if isinstance(rejected_args, list) else [])
                                    isolated_rejections = [topic for topic in rejected_topics
                                                           if topic in self._book_resubscribe_topics]
                                    if not isolated_rejections and not failed_req and len(self._book_resubscribe_topics) == 1:
                                        isolated_rejections = list(self._book_resubscribe_topics)
                                    if isolated_rejections:
                                        for topic in isolated_rejections:
                                            self._book_resubscribe_topics.discard(topic)
                                            rejected_symbol = valid_symbol(topic.rsplit(".", 1)[-1])
                                            if rejected_symbol in self.book_snapshot_status:
                                                self.book_snapshot_status[rejected_symbol] = "TARGETED_RESUBSCRIBE_REJECTED"
                                        logger.warning("Targeted Bybit orderbook resubscribe rejected: %s",
                                                       message.get("ret_msg") or message.get("retMsg") or message)
                                        continue
                                    raise RuntimeError("Bybit subscription rejected: " + str(message.get("ret_msg") or message.get("retMsg") or message))
                                ack_topics = message.get("args")
                                if "args" in message and (not isinstance(ack_topics, list) or not ack_topics):
                                    raise RuntimeError("Malformed subscription ACK args")
                                req_id = message.get("req_id")
                                req_id_text = str(req_id).strip() if req_id is not None else ""
                                batch_topics = None
                                if req_id_text:
                                    if req_id_text in ignored_optional_ack_ids:
                                        ignored_optional_ack_ids.discard(req_id_text)
                                        logger.debug("Ignoring late optional RPI subscription ACK: %s", req_id_text)
                                        continue
                                    targeted_topic = self._book_resubscribe_requests.pop(req_id_text, None)
                                    if req_id_text.startswith("ob-resub-") and targeted_topic is None:
                                        logger.debug("Ignoring late targeted orderbook resubscribe ACK: %s", req_id_text)
                                        continue
                                    if targeted_topic is not None:
                                        # Bybit's documented public subscribe ACK may omit
                                        # `args`; req_id and op are the authoritative correlation.
                                        if "args" in message and (
                                                not isinstance(ack_topics, list) or ack_topics != [targeted_topic]):
                                            waiter = self._book_resubscribe_waiters.get(req_id_text)
                                            if waiter is not None and not waiter.done():
                                                waiter.set_exception(RuntimeError("Targeted resubscribe ACK topic mismatch"))
                                            logger.warning("Ignoring mismatched targeted resubscribe ACK for %s", req_id_text)
                                            continue
                                        waiter = self._book_resubscribe_waiters.get(req_id_text)
                                        if waiter is not None and not waiter.done():
                                            waiter.set_result(True)
                                        batch_topics = [targeted_topic]
                                    else:
                                        if req_id_text not in pending_requests:
                                            raise RuntimeError("Unmatched subscription ACK request id")
                                        expected_batch = pending_requests[req_id_text]
                                        if isinstance(ack_topics, list) and (len(ack_topics) != len(set(map(str, ack_topics)))
                                                or set(map(str, ack_topics)) != set(expected_batch)):
                                            raise RuntimeError("Subscription ACK topics do not match request batch")
                                        batch_topics = pending_requests.pop(req_id_text)
                                        dynamic_request_ids.discard(req_id_text)
                                        try:
                                            pending_order.remove(req_id_text)
                                        except ValueError:
                                            pass
                                elif isinstance(ack_topics, list) and ack_topics:
                                    if (any(not isinstance(topic, str) or topic not in expected for topic in ack_topics)
                                            or len(ack_topics) != len(set(ack_topics))):
                                        raise RuntimeError("Subscription ACK contains an unexpected or duplicate topic")
                                    batch_topics = [str(topic) for topic in ack_topics]
                                    for pending_id, pending_batch in list(pending_requests.items()):
                                        remaining = [topic for topic in pending_batch if topic not in batch_topics]
                                        if remaining:
                                            pending_requests[pending_id] = remaining
                                        else:
                                            pending_requests.pop(pending_id, None)
                                            dynamic_request_ids.discard(pending_id)
                                            try:
                                                pending_order.remove(pending_id)
                                            except ValueError:
                                                pass
                                elif req_id_text:
                                    raise RuntimeError("Unmatched subscription ACK request id")
                                elif pending_order:
                                    fallback_id = pending_order.popleft()
                                    batch_topics = pending_requests.pop(fallback_id, [])
                                else:
                                    logger.warning("Received unmatched successful subscription ACK")
                                    continue
                                ack_time_mono = time.monotonic()
                                for acknowledged_topic in batch_topics or []:
                                    self._book_resubscribe_topics.discard(acknowledged_topic)
                                with self._state_lock:
                                    for topic in batch_topics or []:
                                        topic_status.add(topic)
                                        if topic.startswith(f"orderbook.{self.config.depth}."):
                                            symbol = valid_symbol(topic.rsplit(".", 1)[-1])
                                            if symbol in self.books:
                                                self.book_subscription_status[symbol] = "SUBSCRIBED"
                                                self.book_subscription_confirmed_at[symbol] = ack_time_mono
                                                if not self.books[symbol].synchronized:
                                                    self.snapshot_deadlines[symbol] = ack_time_mono + self.config.subscription_timeout
                                                    self.book_snapshot_status[symbol] = "WAITING_FOR_FIRST_SNAPSHOT"
                                        elif topic.startswith("publicTrade."):
                                            symbol = valid_symbol(topic.rsplit(".", 1)[-1])
                                            if symbol in self.trades:
                                                self.trade_subscription_status[symbol] = "SUBSCRIBED"
                                                self.trade_subscription_confirmed_at[symbol] = ack_time_mono
                                                # Do not claim trade-history coverage from ACK alone.
                                        elif topic.startswith("orderbook.rpi."):
                                            symbol = valid_symbol(topic.rsplit(".", 1)[-1])
                                            if symbol in self.rpi_books:
                                                self.rpi_subscription_status[symbol] = "SUBSCRIBED"
                                                self.rpi_subscription_confirmed_at[symbol] = ack_time_mono
                                                if not self.rpi_books[symbol].get("synchronized"):
                                                    self.rpi_snapshot_deadlines[symbol] = ack_time_mono + self.config.subscription_timeout
                                    for symbol in self.symbols:
                                        book_ok = self.book_subscription_status.get(symbol) == "SUBSCRIBED"
                                        trade_ok = self.trade_subscription_status.get(symbol) == "SUBSCRIBED"
                                        if book_ok and trade_ok:
                                            self.subscription_status[symbol] = "SUBSCRIBED"
                                        elif book_ok or trade_ok:
                                            self.subscription_status[symbol] = "PARTIALLY_SUBSCRIBED"
                                await self._emit(on_update, interval)
                                continue
                            op = message.get("op")
                            if op == "pong" or (op == "ping" and
                                    (message.get("ret_msg") == "pong" or message.get("retMsg") == "pong"
                                     or message.get("success") is True)):
                                # Bybit public WS has emitted both op=pong and
                                # success/ret_msg=pong responses using op=ping.
                                self._last_ws_pong_at = time.monotonic()
                                continue
                            if op == "ping":
                                # Be defensive if the server initiates an
                                # application-level ping rather than replying.
                                await websocket.send(json.dumps({"op": "pong"}))
                                continue
                            touched_symbol = self._dispatch_market_message(message)
                            if time.monotonic() - last_ping >= 20:
                                await websocket.send(json.dumps({"op": "ping"}))
                                last_ping = time.monotonic()
                            if touched_symbol:
                                await self._emit(on_update, interval, [touched_symbol])
                except asyncio.CancelledError:
                    raise
                except Exception as exc:
                    with self._state_lock:
                        self._ws_connected = False
                        self._websocket = None
                        for symbol in self.symbols:
                            self.subscription_status[symbol] = "DISCONNECTED"
                            self.book_subscription_status[symbol] = "DISCONNECTED"
                            self.trade_subscription_status[symbol] = "DISCONNECTED"
                            if self.config.enable_rpi_orderbook:
                                self.rpi_subscription_status[symbol] = "DISCONNECTED"
                    if self.stop_event.is_set():
                        break
                    logger.warning("Bybit WS error: %s",exc)
                    with self._state_lock:
                        for symbol in self.symbols:
                            if symbol in self.books:
                                self.books[symbol].synchronized=False
                                self.snapshot_deadlines.pop(symbol, None)
                                self.book_snapshot_status[symbol] = "WAITING_FOR_RECONNECT"
                                self.trade_stream_started_at_ms[symbol] = None
                                self.book_subscription_status[symbol] = "RECONNECTING"
                                self.trade_subscription_status[symbol] = "RECONNECTING"
                                if self.config.enable_rpi_orderbook:
                                    self.rpi_subscription_status[symbol] = "RECONNECTING"
                                    self.rpi_books[symbol]["synchronized"] = False
                                    self.rpi_awaiting_ws_snapshot_after_rest[symbol] = False
                                    self.rpi_snapshot_deadlines.pop(symbol, None)
                                    self.rpi_resync_buffering[symbol] = False
                                    self._clear_rpi_delta_buffer(symbol)
                                    self.rpi_resync_buffer_overflow[symbol] = False
                            self.subscription_status[symbol]="RECONNECTING"
                    # A REST request started on the old socket must not commit
                    # after a reconnect has begun and contaminate the new epoch.
                    stale_rpi_tasks = [task for task in self._rpi_resync_tasks.values()
                                       if task is not None and not task.done()]
                    for task in stale_rpi_tasks:
                        task.cancel()
                    if stale_rpi_tasks:
                        await asyncio.gather(*stale_rpi_tasks, return_exceptions=True)
                    self._rpi_resync_tasks.clear()
                    stale_book_tasks = [task for task in self._book_resync_tasks.values()
                                        if task is not None and not task.done()]
                    for task in stale_book_tasks:
                        task.cancel()
                    if stale_book_tasks:
                        await asyncio.gather(*stale_book_tasks, return_exceptions=True)
                    self._book_resync_tasks.clear()
                    self._book_resubscribe_topics.clear()
                    self._book_resubscribe_requests.clear()
                    self._book_unsubscribe_requests.clear()
                    for waiter in self._book_resubscribe_waiters.values():
                        if not waiter.done(): waiter.cancel()
                    self._book_resubscribe_waiters.clear()
                    wait=delay+random.uniform(0,delay*.2)
                    try:
                        await asyncio.wait_for(self.stop_event.wait(),timeout=wait)
                    except asyncio.TimeoutError:
                        pass
                    delay=min(delay*2,self.config.reconnect_max_seconds)
        finally:
            with self._state_lock:
                self._ws_connected = False
                self._websocket = None
            self.stop_event.set()
            pending_book_tasks = [task for task in self._book_resync_tasks.values() if task and not task.done()]
            for task in pending_book_tasks:
                task.cancel()
            if pending_book_tasks:
                await asyncio.gather(*pending_book_tasks, return_exceptions=True)
            self._book_resync_tasks.clear()
            self._book_resubscribe_topics.clear()
            self._book_resubscribe_requests.clear()
            self._book_unsubscribe_requests.clear()
            for waiter in self._book_resubscribe_waiters.values():
                if not waiter.done(): waiter.cancel()
            self._book_resubscribe_waiters.clear()
            pending_rpi_tasks = [task for task in self._rpi_resync_tasks.values() if task and not task.done()]
            for task in pending_rpi_tasks:
                task.cancel()
            if pending_rpi_tasks:
                await asyncio.gather(*pending_rpi_tasks, return_exceptions=True)
            self._rpi_resync_tasks.clear()
            if self._callback_task is not None:
                try:
                    await asyncio.wait_for(self._callback_queue.join(),timeout=3.0)
                except asyncio.TimeoutError:
                    self._callback_dropped+=self._callback_queue.qsize()
                self._callback_task.cancel()
                try:
                    await self._callback_task
                except asyncio.CancelledError:
                    pass
                self._callback_task=None
            self._callback_queue=None; self._running=False
            self._loop = None
            self._loop_thread_id = None

    def get_runtime_diagnostics(self):
        """Return lightweight lifecycle diagnostics without changing analysis payloads."""
        now_mono = time.monotonic()
        with self._sync_callback_lock:
            callback_active = self._sync_callback_active
            callback_started = self._sync_callback_started_at
            callback_age = (
                max(0.0, now_mono - callback_started)
                if callback_active and callback_started is not None else None
            )
        callback_status = (
            "STALLED" if callback_active and callback_age is not None
            and callback_age >= self.config.callback_warning_seconds
            else "RUNNING" if callback_active
            else "IDLE"
        )
        with self._state_lock:
            return {
                "module": "orderbook",
                "version": VERSION,
                "running": bool(self._running),
                "websocket_connected": bool(self._ws_connected),
                "callback_status": callback_status,
                "callback_active": bool(callback_active),
                "callback_age_seconds": callback_age,
                "callback_last_duration_seconds": self._sync_callback_last_duration,
                "callback_last_finished_at": self._sync_callback_last_finished_at,
                "callback_dropped": int(self._callback_dropped),
                "dns_resolution_active": bool(self._dns_resolution_active),
            }

    def stop(self):
        loop = self._loop
        if loop is not None and loop.is_running():
            try:
                loop.call_soon_threadsafe(self.stop_event.set)
                return
            except RuntimeError:
                pass
        self.stop_event.set()


# ---------------------------------------------------------------------------
# Integration helpers / exports
# ---------------------------------------------------------------------------
async def stream_orderbook(symbols,on_update,config=None):
    engine=OrderBookEngine(symbols=symbols,config=config)
    try:
        await engine.run(on_update=on_update)
    finally:
        engine.stop()


def get_orderbook_snapshot(symbol,depth=DEFAULT_DEPTH,rest_base_url=BYBIT_REST_URL):
    return get_rest_snapshot(symbol,depth,REST_TIMEOUT,rest_base_url)


__all__=["VERSION","OrderBookConfig","OrderBookEngine","BookState","Trade",
         "get_orderbook_snapshot","stream_orderbook"]

# ---------------------------------------------------------------------------
# Offline regression smoke tests
# ---------------------------------------------------------------------------
def run_self_tests():
    """Run deterministic, offline checks: python orderbook.py --self-test.

    These tests exercise parsing, configuration guards and core L2 state
    transitions. They do not replace live Bybit integration or load testing.
    """
    import traceback
    import inspect as _inspect
    source_text = _inspect.getsource(sys.modules[__name__])

    passed = []
    failed = []

    def check(name, callback):
        try:
            result = callback()
            if result is False:
                raise AssertionError("check returned False")
            passed.append(name)
        except Exception as exc:
            failed.append((name, exc, traceback.format_exc()))

    def raises(callback, exception_type=Exception):
        try:
            callback()
        except exception_type:
            return True
        return False

    def make_message(kind, update_id, sequence, bids, asks, timestamp_ms):
        return {
            "topic": "orderbook.50.BTCUSDT",
            "type": kind,
            "ts": timestamp_ms,
            "data": {
                "s": "BTCUSDT",
                "u": update_id,
                "seq": sequence,
                "b": bids,
                "a": asks,
            },
        }

    check("number rejects bool", lambda: number(True) is None)
    check("number rejects NaN", lambda: number("nan") is None)
    check("integer preserves exact large decimal",
          lambda: integer("9007199254740993") == 9007199254740993)
    check("integer rejects imprecise large float",
          lambda: integer(float(9007199254740995)) is None)
    check("unsupported depth rejected", lambda: raises(lambda: normalize_depth(25), ValueError))
    check("duplicate snapshot prices rejected",
          lambda: parse_levels([["100", "1"], ["100", "2"]], strict=True) is None)
    check("duplicate delta prices rejected",
          lambda: parse_delta_updates([["100", "1"], ["100", "2"]]) is None)
    def ipv4_preferred():
        original_getaddrinfo = socket.getaddrinfo
        try:
            socket.getaddrinfo = lambda host, port, type=None: [
                (socket.AF_INET6, socket.SOCK_STREAM, 6, "", ("2606:4700:4700::1111", port, 0, 0)),
                (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("8.8.8.8", port)),
            ]
            return _resolve_public_host("api.bybit.com", 443) == ["8.8.8.8", "2606:4700:4700::1111"]
        finally:
            socket.getaddrinfo = original_getaddrinfo

    check("IPv4 is preferred when both public address families resolve", ipv4_preferred)
    check("unapproved REST host rejected",
          lambda: raises(lambda: OrderBookConfig(rest_base_url="https://example.com"), ValueError))
    check("unapproved WebSocket host rejected",
          lambda: raises(lambda: OrderBookConfig(
              websocket_url="wss://example.com/v5/public/linear"), ValueError))
    check("REST credentials rejected",
          lambda: raises(lambda: _validate_public_rest_url(
              "https://user:pass@api.bybit.com"), ValueError))
    check("REST nonstandard port rejected",
          lambda: raises(lambda: _validate_public_rest_url(
              "https://api.bybit.com:8443"), ValueError))
    check("WebSocket query string rejected",
          lambda: raises(lambda: _validate_public_websocket_url(
              "wss://stream.bybit.com/v5/public/linear?token=x"), ValueError))
    check("WebSocket fragment rejected",
          lambda: raises(lambda: _validate_public_websocket_url(
              "wss://stream.bybit.com/v5/public/linear#fragment"), ValueError))
    check("self-test command matches release version",
          lambda: "python orderbook.py --self-test" in run_self_tests.__doc__)
    check("RPI stream is opt-in by default",
          lambda: OrderBookConfig().enable_rpi_orderbook is False)
    check("balanced orderbook freshness window defaults to 10 seconds",
          lambda: OrderBookConfig().stale_after_seconds == 10.0)

    # Reproduce the observed ~5-second uniform age offset and verify exchange-clock
    # calibration. The operational freshness window is 10 seconds to tolerate
    # modest transport/queue jitter without accepting genuinely old books.
    clock_engine = OrderBookEngine(["BTCUSDT"], OrderBookConfig(enable_rpi_orderbook=False))
    original_rest_get_json = globals()["rest_get_json"]
    try:
        globals()["rest_get_json"] = lambda url, timeout=REST_TIMEOUT: {
            "retCode": 0, "time": int(time.time() * 1000.0) - 5000
        }
        clock_calibration = clock_engine._calibrate_server_clock()
    finally:
        globals()["rest_get_json"] = original_rest_get_json
    check("exchange clock calibration corrects a five-second local skew",
          lambda: abs(clock_calibration["offset_ms"] + 5000.0) < 10.0
          and abs(clock_engine._exchange_now_ms() - int(time.time() * 1000.0) + 5000) < 20)
    check("fresh book event remains accepted after clock calibration", lambda:
          clock_engine.process_orderbook_message(make_message(
              "snapshot", 100, 1000, [["100", "1"]], [["101", "1"]],
              clock_engine._exchange_now_ms() - 1000
          )) and clock_engine.books["BTCUSDT"].synchronized)

    now_ms = int(time.time() * 1000)
    engine = OrderBookEngine(["BTCUSDT"])

    check("valid L2 snapshot accepted", lambda:
          engine.process_orderbook_message(make_message(
              "snapshot", 100, 1000, [["100", "1"]], [["101", "1"]], now_ms
          )) and engine.books["BTCUSDT"].synchronized)

    check("valid L2 delta accepted", lambda:
          engine.process_orderbook_message(make_message(
              "delta", 103, 1003, [["100", "2"]], [], now_ms
          )) and engine.books["BTCUSDT"].bids.get(100.0) == 2.0)

    check("old duplicate delta does not mutate book", lambda:
          (not engine.process_orderbook_message(make_message(
              "delta", 103, 1003, [["100", "9"]], [], now_ms
          ))) and engine.books["BTCUSDT"].bids.get(100.0) == 2.0)

    check("malformed delta invalidates book", lambda:
          (not engine.process_orderbook_message(make_message(
              "delta", 104, 1004, [["100", "nan"]], [], now_ms
          ))) and not engine.books["BTCUSDT"].synchronized)

    crossed_engine = OrderBookEngine(["BTCUSDT"])
    check("crossed snapshot rejected", lambda:
          (not crossed_engine.process_orderbook_message(make_message(
              "snapshot", 100, 1000, [["102", "1"]], [["101", "1"]], now_ms
          ))) and not crossed_engine.books["BTCUSDT"].synchronized)

    stale_engine = OrderBookEngine(["BTCUSDT"])
    check("stale snapshot rejected", lambda:
          (not stale_engine.process_orderbook_message(make_message(
              "snapshot", 100, 1000, [["100", "1"]], [["101", "1"]],
              now_ms - int((STALE_AFTER_SECONDS + 2) * 1000)
          ))) and not stale_engine.books["BTCUSDT"].synchronized)

    conflict_engine = OrderBookEngine(
        ["BTCUSDT"], OrderBookConfig(depth=50, enable_rpi_orderbook=False)
    )
    check("same standard update ID cannot change snapshot contents", lambda:
          conflict_engine.process_orderbook_message(make_message(
              "snapshot", 100, 1000, [["100", "1"]], [["101", "1"]], now_ms
          )) and
          (not conflict_engine.process_orderbook_message(make_message(
              "snapshot", 100, 1001, [["100.5", "1"]], [["101.5", "1"]], now_ms
          ))) and not conflict_engine.books["BTCUSDT"].synchronized)

    depth1_engine = OrderBookEngine(
        ["BTCUSDT"], OrderBookConfig(depth=1, enable_rpi_orderbook=False)
    )
    check("depth-1 unchanged snapshot heartbeat remains valid", lambda:
          depth1_engine.process_orderbook_message({
              "topic": "orderbook.1.BTCUSDT", "type": "snapshot", "ts": now_ms,
              "data": {"s": "BTCUSDT", "u": 10, "seq": 1000,
                       "b": [["100", "1"]], "a": [["101", "1"]]},
          }) and depth1_engine.process_orderbook_message({
              "topic": "orderbook.1.BTCUSDT", "type": "snapshot", "ts": now_ms,
              "data": {"s": "BTCUSDT", "u": 10, "seq": 1000,
                       "b": [["100", "1"]], "a": [["101", "1"]]},
          }) and depth1_engine.books["BTCUSDT"].synchronized)

    handover_engine = OrderBookEngine(
        ["BTCUSDT"], OrderBookConfig(depth=50, enable_rpi_orderbook=False)
    )
    def handover_rest_snapshot():
        return handover_engine._apply_rest_snapshot("BTCUSDT", {
            "symbol": "BTCUSDT", "update_id": 200, "cross_sequence": 2000,
            "timestamp_ms": now_ms,
            "bids": [[100, 1]], "asks": [[101, 1]],
        })
    check("REST-to-WS handover allows depth-specific update ID domain", lambda:
          handover_rest_snapshot().get("applied") and
          handover_engine.process_orderbook_message(make_message(
              "snapshot", 100, 2001, [["100.5", "1"]], [["101.5", "1"]], now_ms
          )) and handover_engine.books["BTCUSDT"].synchronized)

    rpi_engine = OrderBookEngine(["BTCUSDT"], OrderBookConfig(enable_rpi_orderbook=True))
    def rpi_message(bid, ask, update_id, sequence):
        return {
            "topic": "orderbook.rpi.BTCUSDT",
            "type": "snapshot",
            "ts": now_ms,
            "data": {
                "s": "BTCUSDT", "u": update_id, "seq": sequence,
                "b": [[str(bid), "1", "0"]],
                "a": [[str(ask), "1", "0"]],
            },
        }
    check("same RPI update ID cannot change snapshot contents", lambda:
          rpi_engine.process_rpi_orderbook_message(rpi_message(100, 101, 100, 1000)) and
          (not rpi_engine.process_rpi_orderbook_message(rpi_message(100.5, 101.5, 100, 1001)))
          and not rpi_engine.rpi_books["BTCUSDT"]["synchronized"])

    compact_buffer_engine = OrderBookEngine(["BTCUSDT"], OrderBookConfig(enable_rpi_orderbook=True))
    compact_buffer_engine.rpi_resync_buffering["BTCUSDT"] = True
    compact_delta = {
        "topic": "orderbook.rpi.BTCUSDT", "type": "delta", "ts": now_ms,
        "data": {"s": "BTCUSDT", "u": 2, "seq": 3,
                 "b": [["100", "1", "0"]], "a": [["101", "1", "0"]]},
        "irrelevant_provider_metadata": "x" * 10000,
    }
    compact_buffer_engine.process_rpi_orderbook_message(compact_delta)
    compact_item = compact_buffer_engine.rpi_delta_buffers["BTCUSDT"][0]
    check("RPI resync buffer stores only replay-required fields", lambda:
          set(compact_item["message"]) == {"topic", "type", "ts", "data"}
          and set(compact_item["message"]["data"]) == {"s", "u", "seq", "b", "a"}
          and compact_buffer_engine.rpi_delta_buffer_bytes["BTCUSDT"] < 1000)

    check("history memory budget accepts explicit values above 256 MB", lambda:
          OrderBookConfig(max_history_memory_mb=512).max_history_memory_mb == 512.0)

    check("REST mainnet cannot be paired with testnet WebSocket", lambda:
          raises(lambda: OrderBookConfig(
              rest_base_url="https://api.bybit.com",
              websocket_url="wss://stream-testnet.bybit.com/v5/public/linear"
          ), ValueError))

    check("REST and WebSocket testnet pair is accepted", lambda:
          OrderBookConfig(
              rest_base_url="https://api-testnet.bybit.com",
              websocket_url="wss://stream-testnet.bybit.com/v5/public/linear"
          ).depth in SUPPORTED_DEPTHS)

    check("Demo REST uses the documented public market-data WebSocket", lambda:
          OrderBookConfig(
              rest_base_url="https://api-demo.bybit.com",
              websocket_url="wss://stream.bybit.com/v5/public/linear"
          ).depth in SUPPORTED_DEPTHS)

    check("unsupported demo WebSocket host is rejected", lambda:
          raises(lambda: OrderBookConfig(
              rest_base_url="https://api-demo.bybit.com",
              websocket_url="wss://stream-demo.bybit.com/v5/public/linear"
          ), ValueError))

    shallow_rest_engine = OrderBookEngine(
        ["BTCUSDT"], OrderBookConfig(depth=50, enable_rpi_orderbook=False)
    )
    check("shallow WS and REST update IDs are not compared across domains", lambda:
          shallow_rest_engine.process_orderbook_message(make_message(
              "snapshot", 77, 900, [["100", "1"]], [["101", "1"]], now_ms
          )) and shallow_rest_engine._apply_rest_snapshot("BTCUSDT", {
              "symbol": "BTCUSDT", "update_id": 12, "cross_sequence": 901,
              "timestamp_ms": now_ms,
              "bids": [[100, 2]], "asks": [[101, 2]]
          })["applied"] and shallow_rest_engine.process_orderbook_message(make_message(
              "snapshot", 5, 902, [["100.5", "2"]], [["101.5", "2"]], now_ms
          )) and shallow_rest_engine.books["BTCUSDT"].synchronized)

    # RPI channel silence must be diagnosed separately from a dead shared
    # transport. The retained snapshot stays available but is not stream-valid.
    quiet_engine = OrderBookEngine(
        ["BTCUSDT"], OrderBookConfig(enable_rpi_orderbook=True)
    )
    quiet_now = time.monotonic()
    quiet_engine._ws_connected = True
    quiet_engine._last_ws_rx_at = quiet_now
    quiet_engine.rpi_subscription_status["BTCUSDT"] = "OBSERVED"
    quiet_engine.rpi_last_ws_rx_at["BTCUSDT"] = quiet_now - 12.0
    quiet_engine.rpi_books["BTCUSDT"].update({
        "bids": {100.0: [1.0, 0.0]}, "asks": {101.0: [1.0, 0.0]},
        "update_id": 10, "cross_sequence": 20, "timestamp_ms": now_ms,
        "received_at": quiet_now, "synchronized": True,
        "last_message_type": "snapshot",
    })
    check("quiet RPI topic is explicit and fails closed", lambda:
          (lambda result: result["channel_status"] == "RPI_CHANNEL_QUIET_UNVERIFIED"
           and result["snapshot_valid"] and not result["stream_valid"]
           and not result["valid"])(quiet_engine._rpi_analysis("BTCUSDT")))

    check("100 symbols supported with explicitly sized memory budget", lambda:
          (lambda engine: len(engine.symbols) == 100 and
           engine.estimated_history_memory_bytes <= 512 * 1024 * 1024)(
               OrderBookEngine(
                   [f"SYM{i}USDT" for i in range(100)],
                   OrderBookConfig(depth=1000, max_book_levels=1000,
                                   max_history_memory_mb=512,
                                   max_process_memory_mb=1024,
                                   enable_rpi_orderbook=True)
               )))

    # PublicTrade does not provide a lossless per-symbol continuity proof.
    continuity_engine = OrderBookEngine(
        ["BTCUSDT"], OrderBookConfig(enable_rpi_orderbook=False)
    )
    continuity_flow = continuity_engine._analyze_trade_flow("BTCUSDT")
    check("trade history continuity is never claimed as verified",
          lambda: continuity_flow["trade_history_continuity_verified"] is False
          and "not provable" in continuity_flow["trade_history_completeness_semantics"])

    # An unavailable RSS measurement must never be interpreted as safe memory.
    original_rss_reader = process_rss_bytes
    try:
        globals()["process_rss_bytes"] = lambda: None
        memory_engine = OrderBookEngine(
            ["BTCUSDT"], OrderBookConfig(enable_rpi_orderbook=False)
        )
        memory_engine._last_process_memory_check_at = 0.0
        memory_result = memory_engine._check_process_memory_budget(force=True)
    finally:
        globals()["process_rss_bytes"] = original_rss_reader
    check("unavailable RSS monitor blocks analysis fail-closed",
          lambda: memory_result is True and memory_engine._memory_monitor_unavailable)

    check("numeric and memory limitations are explicitly documented",
          lambda: "IEEE754_BINARY64_FLOAT_APPROXIMATION" in source_text
          and "SOFT_RSS_PRESSURE_GUARD_NOT_OS_HARD_LIMIT" in source_text)

    print(f"ORDERBOOK {VERSION} self-test: {len(passed)} passed, {len(failed)} failed")
    for name in passed:
        print(f"  PASS  {name}")
    for name, exc, _ in failed:
        print(f"  FAIL  {name}: {type(exc).__name__}: {exc}")
    return 0 if not failed else 1


if __name__ == "__main__" and sys.argv[1:] == ["--self-test"]:
    raise SystemExit(run_self_tests())
