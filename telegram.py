"""KRYPTOMAN AI Telegram v1.36.17.

Python standard-library only. Sends explicitly approved MAIN alerts, persists
per-part delivery state, serializes duplicate delivery claims, retries only
transient failures, and optionally handles an allow-listed command set through a durable SQLite inbox.
Never places, changes, or manages exchange orders.

Environment:
  KRYPTOMAN_TELEGRAM_BOT_TOKEN, KRYPTOMAN_TELEGRAM_CHAT_ID (required; chat ID must be a positive
      numeric private-user chat ID, never a group/channel ID)
  KRYPTOMAN_TELEGRAM_STATE_DB (optional; defaults beside this file)
  KRYPTOMAN_TELEGRAM_POLLING (default true when configured)
  TELEGRAM_REQUEST_TIMEOUT (default 12 seconds)
  TELEGRAM_MAX_RETRIES (default 3)
  KRYPTOMAN_TELEGRAM_ALLOWED_USER_IDS (optional comma-separated Telegram user IDs;
      recommended/required for group chats; private chat defaults to chat ID)
  TELEGRAM_IN_PROGRESS_TTL (default 900 seconds)

Delivery semantics: successful parts are not deliberately resent. Telegram's
sendMessage API has no idempotency key, so a process/network failure after
Telegram accepted a message but before its response was received can never be
made mathematically exactly-once. Such ambiguous attempts are recorded and
reported rather than silently claimed to be exactly-once.
"""
from __future__ import annotations

import hashlib
import http.client
import json
import math
import multiprocessing
import uuid
from concurrent.futures import Future
import os
import random
import re
import sqlite3
import socket
import ssl
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Optional


def _load_env_file(env_path: Path) -> None:
    """Load non-empty KEY=VALUE entries without overriding populated process values."""
    try:
        lines = env_path.expanduser().read_text(encoding="utf-8").splitlines()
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
        if not key or not key.replace("_", "A").isalnum():
            continue
        if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
            value = value[1:-1]
        if value and not os.environ.get(key, "").strip():
            os.environ[key] = value


def _load_local_env_file() -> None:
    """Load project secrets from an explicit path, project .env, or /secrets/.env."""
    candidates = []
    explicit_path = os.getenv("KRYPTOMAN_ENV_FILE", "").strip()
    if explicit_path:
        candidates.append(Path(explicit_path).expanduser())
    candidates.extend((
        Path(__file__).resolve().with_name(".env"),
        Path("/secrets/.env"),
    ))
    seen = set()
    for env_path in candidates:
        identity = str(env_path.expanduser().resolve(strict=False))
        if identity in seen:
            continue
        seen.add(identity)
        _load_env_file(env_path)


_load_local_env_file()

VERSION = "1.36.17"

_TOKEN_RE = re.compile(r"^[0-9]+:[A-Za-z0-9_-]+$")

def _validate_bot_token(value: Any) -> str:
    """Validate Telegram's token shape without ever echoing the secret."""
    token_value = str(value).strip() if value is not None else ""
    if token_value and not _TOKEN_RE.fullmatch(token_value):
        raise ValueError("Invalid TELEGRAM_BOT_TOKEN format; expected digits:letters_numbers_or_hyphens")
    return token_value

def _validate_private_chat_id(value: Any) -> str:
    """Accept only a positive numeric Telegram private-user chat ID."""
    raw = str(value).strip() if value is not None else ""
    if not raw:
        return ""
    if not re.fullmatch(r"[1-9][0-9]{0,19}", raw):
        raise ValueError("TELEGRAM_CHAT_ID must be a positive numeric private-user chat ID; group/channel IDs are rejected")
    return raw

def _env_float(name: str, default: float, low: float, high: float) -> float:
    try:
        value = float(os.getenv(name, str(default)).strip())
        if not math.isfinite(value):
            raise ValueError("not finite")
        return max(low, min(high, value))
    except (TypeError, ValueError, OverflowError):
        return default

def _env_int(name: str, default: int, low: int, high: int) -> int:
    raw = os.getenv(name, str(default)).strip()
    try:
        # Reject decimal strings and booleans rather than silently coercing them.
        value = int(raw, 10)
        return max(low, min(high, value))
    except (TypeError, ValueError, OverflowError):
        return default

_API_BASE = "https://api.telegram.org/bot{token}/{method}"
_LOCK = threading.RLock()
_STOP = threading.Event()
_POLL_THREAD: Optional[threading.Thread] = None
_STATUS_PROVIDER: Optional[Callable[[], Any]] = None
_POSITION_CONFIRMATION_HANDLER: Optional[Callable[..., Any]] = None
_POSITION_CONFIRMATION_VALIDATOR: Optional[Callable[[str], Any]] = None
_POSITION_CLOSE_HANDLER: Optional[Callable[..., Any]] = None
_POSITION_MONITOR_STOP_HANDLER: Optional[Callable[..., Any]] = None
_POSITION_MONITOR_RESUME_HANDLER: Optional[Callable[..., Any]] = None
_TOKEN = (os.getenv("KRYPTOMAN_TELEGRAM_BOT_TOKEN") or "").strip()
try:
    _CHAT_ID = _validate_private_chat_id((os.getenv("KRYPTOMAN_TELEGRAM_CHAT_ID") or ""))
except ValueError as _chat_id_error:
    _CHAT_ID = ""
    print(f"TELEGRAM configuration warning: {type(_chat_id_error).__name__}; private chat ID rejected")
_TIMEOUT = _env_float("TELEGRAM_REQUEST_TIMEOUT", 12.0, 3.0, 60.0)
_MAX_RETRIES = _env_int("TELEGRAM_MAX_RETRIES", 3, 1, 8)
_IN_PROGRESS_TTL = max(180, 3 * _TIMEOUT + 30, _env_int("TELEGRAM_IN_PROGRESS_TTL", 900, 60, 86400))
_DB_PATH = Path((os.getenv("KRYPTOMAN_TELEGRAM_STATE_DB") or str(Path(__file__).resolve().with_name("kryptoman_telegram.sqlite3")))).expanduser()
_ALLOWED_USER_IDS = {x.strip() for x in (os.getenv("KRYPTOMAN_TELEGRAM_ALLOWED_USER_IDS") or "").split(",") if x.strip()}
_OFFSET = 0
_POLLING_ENABLED = (os.getenv("KRYPTOMAN_TELEGRAM_POLLING") or "true").strip().lower() not in {"0", "false", "no", "off"}
_ASYNC_CAPACITY = _env_int("TELEGRAM_ASYNC_QUEUE_CAPACITY", 100, 4, 1000)
_MAX_QUEUE_ATTEMPTS = _env_int("TELEGRAM_QUEUE_MAX_ATTEMPTS", 8, 1, 30)
_QUEUE_LEASE_INTERVAL = max(15.0, min(120.0, _IN_PROGRESS_TTL / 3.0))
_FUTURES: dict[int, list[Future]] = {}
_FUTURE_DEADLINES: dict[int, float] = {}  # keyed by id(Future); monotonic deadlines
_FUTURE_WAIT_TIMEOUT = _env_float("TELEGRAM_FUTURE_WAIT_TIMEOUT", 86400.0, 1.0, 604800.0)
_FUTURES_LOCK = threading.RLock()
_FUTURE_WATCH_STOP = threading.Event()
_FUTURE_WATCH_WAKE = threading.Event()
_FUTURE_WATCH_THREAD: Optional[threading.Thread] = None
_QUEUE_LOCK = threading.RLock()
_QUEUE_WAKE = threading.Event()
_QUEUE_THREAD: Optional[threading.Thread] = None
_QUEUE_STOP = threading.Event()
_RATE_LOCK = threading.Lock()
_LAST_SEND_MONOTONIC = 0.0
_MIN_SEND_INTERVAL = _env_float("TELEGRAM_MIN_SEND_INTERVAL", 1.05, 0.0, 5.0)
_SELFTEST_ACTIVE = False
_SELFTEST_OWNER_THREAD: Optional[int] = None
_ACTIVE_SENDS = 0
_ACTIVE_OPERATIONS = 0
_ACTIVE_DB_CONNECTIONS = 0
_SELFTEST_INTERNAL = threading.local()


class _TrackedSQLiteConnection(sqlite3.Connection):
    """Track open SQLite handles so runtime configuration cannot switch DB paths mid-use."""
    def __init__(self, *args, **kwargs):
        global _ACTIVE_DB_CONNECTIONS
        super().__init__(*args, **kwargs)
        self._telegram_close_counted = True
        with _LOCK:
            _ACTIVE_DB_CONNECTIONS += 1

    def close(self):
        global _ACTIVE_DB_CONNECTIONS
        counted = getattr(self, "_telegram_close_counted", False)
        try:
            return super().close()
        finally:
            if counted:
                self._telegram_close_counted = False
                with _LOCK:
                    _ACTIVE_DB_CONNECTIONS = max(0, _ACTIVE_DB_CONNECTIONS - 1)


class TelegramError(RuntimeError):
    def __init__(self, message: str, *, retryable: bool = False,
                 retry_after: Optional[float] = None, http_status: Optional[int] = None, ambiguous: bool = False):
        super().__init__(message)
        self.retryable = retryable
        self.retry_after = retry_after
        self.http_status = http_status
        self.ambiguous = ambiguous


def _lock_record(raw: Any) -> dict:
    """Parse persisted lease metadata defensively; malformed values are stale."""
    try:
        value = json.loads(raw) if isinstance(raw, str) else raw
        if not isinstance(value, dict):
            return {}
        owner = value.get("owner")
        until = float(value.get("until", 0))
        if not isinstance(owner, str) or not owner or not math.isfinite(until):
            return {}
        return {"owner": owner, "until": until}
    except (TypeError, ValueError, OverflowError, json.JSONDecodeError):
        return {}

def _owns_live_lease(conn: sqlite3.Connection, key: str, owner: str) -> bool:
    row = conn.execute("SELECT value FROM metadata WHERE key=?", (key,)).fetchone()
    record = _lock_record(row[0]) if row else {}
    return record.get("owner") == owner and record.get("until", 0) > time.time()


def _utc() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _db() -> sqlite3.Connection:
    # Snapshot path and register the connection atomically with configure().
    with _LOCK:
        if (_SELFTEST_ACTIVE and threading.get_ident() != _SELFTEST_OWNER_THREAD
                and not getattr(_SELFTEST_INTERNAL, "allowed", False)):
            raise RuntimeError("Telegram self_test is running; database access is temporarily blocked")
        db_path = Path(_DB_PATH)
        db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(db_path), timeout=15.0, isolation_level=None, factory=_TrackedSQLiteConnection)
    try:
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA busy_timeout=15000")
        conn.execute("PRAGMA foreign_keys=ON")
        # The database contains chat IDs, message bodies and operational metadata.
        # Restrict the DB and SQLite sidecars to the current user where supported.
        for protected_path in (Path(str(db_path)), Path(str(db_path) + "-wal"), Path(str(db_path) + "-shm")):
            try:
                if protected_path.exists():
                    os.chmod(protected_path, 0o600)
            except OSError:
                pass
        conn.execute("""CREATE TABLE IF NOT EXISTS deliveries (
            dedupe_key TEXT PRIMARY KEY, status TEXT NOT NULL, created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL, message_hash TEXT NOT NULL, error TEXT,
            parts_total INTEGER NOT NULL DEFAULT 0, lease_until REAL NOT NULL DEFAULT 0)""")
        conn.execute("""CREATE TABLE IF NOT EXISTS delivery_parts (
            dedupe_key TEXT NOT NULL, part_no INTEGER NOT NULL, status TEXT NOT NULL,
            message_hash TEXT NOT NULL, updated_at TEXT NOT NULL, error TEXT,
            PRIMARY KEY(dedupe_key, part_no),
            FOREIGN KEY(dedupe_key) REFERENCES deliveries(dedupe_key) ON DELETE CASCADE)""")
        conn.execute("CREATE TABLE IF NOT EXISTS metadata (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
        conn.execute("""CREATE TABLE IF NOT EXISTS notification_queue (
            queue_id INTEGER PRIMARY KEY AUTOINCREMENT, dedupe_key TEXT NOT NULL UNIQUE,
            message TEXT NOT NULL, message_hash TEXT NOT NULL, status TEXT NOT NULL,
            created_at TEXT NOT NULL, updated_at TEXT NOT NULL, attempts INTEGER NOT NULL DEFAULT 0,
            last_error TEXT, disable_notification INTEGER NOT NULL DEFAULT 0)""")
        queue_columns = {r[1] for r in conn.execute("PRAGMA table_info(notification_queue)").fetchall()}
        if "disable_notification" not in queue_columns:
            conn.execute("ALTER TABLE notification_queue ADD COLUMN disable_notification INTEGER NOT NULL DEFAULT 0")
        if "owner_token" not in queue_columns:
            conn.execute("ALTER TABLE notification_queue ADD COLUMN owner_token TEXT")
        if "lease_until" not in queue_columns:
            conn.execute("ALTER TABLE notification_queue ADD COLUMN lease_until REAL NOT NULL DEFAULT 0")
        if "next_attempt_at" not in queue_columns:
            conn.execute("ALTER TABLE notification_queue ADD COLUMN next_attempt_at REAL NOT NULL DEFAULT 0")
        if "priority" not in queue_columns:
            conn.execute("ALTER TABLE notification_queue ADD COLUMN priority INTEGER NOT NULL DEFAULT 50")
        if "reply_markup_json" not in queue_columns:
            conn.execute("ALTER TABLE notification_queue ADD COLUMN reply_markup_json TEXT")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_notification_queue_priority ON notification_queue(status,priority DESC,queue_id)")
        # Forward-compatible migration for databases created by v1.1.0.
        columns = {r[1] for r in conn.execute("PRAGMA table_info(deliveries)").fetchall()}
        if "owner_token" not in columns:
            conn.execute("ALTER TABLE deliveries ADD COLUMN owner_token TEXT")
        conn.execute("CREATE TABLE IF NOT EXISTS processed_updates (update_id INTEGER PRIMARY KEY, processed_at TEXT NOT NULL)")
        # Durable inbox: Telegram offsets acknowledge updates only after their full
        # payload has been committed here. Processing may then be retried safely.
        conn.execute("""CREATE TABLE IF NOT EXISTS inbound_updates (
            update_id INTEGER PRIMARY KEY, payload TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'PENDING',
            attempts INTEGER NOT NULL DEFAULT 0, last_error TEXT, created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL, claim_owner TEXT, claim_until REAL NOT NULL DEFAULT 0)""")
        inbox_columns = {r[1] for r in conn.execute("PRAGMA table_info(inbound_updates)").fetchall()}
        if "claim_owner" not in inbox_columns:
            conn.execute("ALTER TABLE inbound_updates ADD COLUMN claim_owner TEXT")
        if "claim_until" not in inbox_columns:
            conn.execute("ALTER TABLE inbound_updates ADD COLUMN claim_until REAL NOT NULL DEFAULT 0")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_inbound_updates_claim ON inbound_updates(status,claim_until,update_id)")
        conn.execute("CREATE TABLE IF NOT EXISTS pending_position_confirmations (scenario_id TEXT NOT NULL, chat_id TEXT NOT NULL, user_id TEXT NOT NULL, status TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL, PRIMARY KEY(scenario_id,chat_id,user_id))")
        confirmation_columns = {r[1] for r in conn.execute("PRAGMA table_info(pending_position_confirmations)").fetchall()}
        if "source_message_id" not in confirmation_columns:
            conn.execute("ALTER TABLE pending_position_confirmations ADD COLUMN source_message_id INTEGER")
        conn.execute("CREATE TABLE IF NOT EXISTS gateway_audit (audit_id INTEGER PRIMARY KEY AUTOINCREMENT, action TEXT NOT NULL, dedupe_key TEXT, part_no INTEGER, old_status TEXT, new_status TEXT, actor TEXT NOT NULL, reason TEXT, created_at TEXT NOT NULL)")
        return conn
    except BaseException:
        try:
            conn.close()
        except Exception:
            pass
        raise


def configure(*, token: Optional[str] = None, chat_id: Optional[str] = None,
              state_db: Optional[str] = None,
              status_provider: Optional[Callable[[], Any]] = None,
              allowed_user_ids: Optional[list[str] | set[str]] = None) -> dict:
    """Configure runtime settings atomically; failed DB validation rolls back all changes."""
    global _TOKEN, _CHAT_ID, _DB_PATH, _STATUS_PROVIDER, _ALLOWED_USER_IDS
    if status_provider is not None and not callable(status_provider):
        raise TypeError("status_provider must be callable")
    with _LOCK:
        if _SELFTEST_ACTIVE and threading.get_ident() != _SELFTEST_OWNER_THREAD:
            raise RuntimeError("Telegram self_test is running; configuration changes are temporarily blocked")
        changes_credentials = any(x is not None for x in (token, chat_id, state_db, allowed_user_ids))
        if ((_POLL_THREAD is not None and _POLL_THREAD.is_alive()) or
                (_QUEUE_THREAD is not None and _QUEUE_THREAD.is_alive()) or
                (_FUTURE_WATCH_THREAD is not None and _FUTURE_WATCH_THREAD.is_alive()) or
                _ACTIVE_SENDS > 0 or _ACTIVE_OPERATIONS > 0 or _ACTIVE_DB_CONNECTIONS > 0) and changes_credentials:
            raise RuntimeError("Stop Telegram workers and wait for in-flight operations before changing credentials, chat, database, or access list")

        previous = (_TOKEN, _CHAT_ID, _DB_PATH, _STATUS_PROVIDER, _ALLOWED_USER_IDS)
        try:
            if token is not None:
                _TOKEN = _validate_bot_token(token)
            if chat_id is not None:
                _CHAT_ID = _validate_private_chat_id(chat_id)
            if state_db is not None:
                _DB_PATH = Path(state_db).expanduser()
            if allowed_user_ids is not None:
                _ALLOWED_USER_IDS = {str(x).strip() for x in allowed_user_ids if str(x).strip()}
            # Validate the selected database before publishing the new runtime config.
            conn = _db()
            conn.close()
            if status_provider is not None:
                _STATUS_PROVIDER = status_provider
        except BaseException:
            _TOKEN, _CHAT_ID, _DB_PATH, _STATUS_PROVIDER, _ALLOWED_USER_IDS = previous
            raise
    return get_status()


def register_position_confirmation_handler(handler: Callable[..., Any],
                                            validator: Optional[Callable[[str], Any]] = None) -> None:
    """Register MAIN's confirmation and preflight callbacks; no exchange orders are sent."""
    global _POSITION_CONFIRMATION_HANDLER, _POSITION_CONFIRMATION_VALIDATOR
    if not callable(handler):
        raise TypeError("handler must be callable")
    if validator is not None and not callable(validator):
        raise TypeError("validator must be callable when supplied")
    with _LOCK:
        _POSITION_CONFIRMATION_HANDLER = handler
        _POSITION_CONFIRMATION_VALIDATOR = validator


def register_position_close_handler(handler: Callable[..., Any]) -> None:
    """Register MAIN's explicit user-confirmed manual-close recorder."""
    global _POSITION_CLOSE_HANDLER
    if not callable(handler):
        raise TypeError("handler must be callable")
    with _LOCK:
        _POSITION_CLOSE_HANDLER = handler


def register_position_monitor_stop_handler(handler: Callable[..., Any]) -> None:
    """Register MAIN's monitoring-only stop callback; this never closes a trade."""
    global _POSITION_MONITOR_STOP_HANDLER
    if not callable(handler):
        raise TypeError("handler must be callable")
    with _LOCK:
        _POSITION_MONITOR_STOP_HANDLER = handler


def register_position_monitor_resume_handler(handler: Callable[..., Any]) -> None:
    """Register MAIN's monitoring-only resume callback; this never opens a trade."""
    global _POSITION_MONITOR_RESUME_HANDLER
    if not callable(handler):
        raise TypeError("handler must be callable")
    with _LOCK:
        _POSITION_MONITOR_RESUME_HANDLER = handler


def is_configured() -> bool:
    return bool(_TOKEN and _CHAT_ID)


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Never follow redirects: the bot token is embedded in the request URL."""
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


_OPENER = urllib.request.build_opener(_NoRedirect())


def _safe_retry_after(value: Any) -> Optional[float]:
    """Normalize Telegram retry_after without allowing malformed values to crash handling."""
    if isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    if not math.isfinite(number) or number < 0:
        return None
    return min(3600.0, number)


def _rate_limit_send() -> None:
    """Serialize outbound sends for the configured chat to avoid burst-driven 429s."""
    global _LAST_SEND_MONOTONIC
    with _RATE_LOCK:
        now = time.monotonic()
        wait = _MIN_SEND_INTERVAL - (now - _LAST_SEND_MONOTONIC)
        if wait > 0:
            time.sleep(wait)
        _LAST_SEND_MONOTONIC = time.monotonic()


def _decode_api_json(raw: bytes, method: str) -> dict:
    """Decode Telegram JSON with method-aware retry semantics.

    getUpdates is read-only: malformed/truncated responses are safe to retry,
    and no update offset is advanced until a valid response is durably stored.
    sendMessage remains ambiguous because Telegram may have accepted it.
    """
    try:
        result = json.loads(raw.decode("utf-8"))
    except Exception as exc:
        is_send = method == "sendMessage"
        is_poll = method == "getUpdates"
        raise TelegramError(
            "Telegram returned invalid JSON; delivery result is ambiguous" if is_send
            else "Telegram returned invalid JSON; read operation can be retried",
            retryable=is_poll, ambiguous=is_send) from exc
    if not isinstance(result, dict):
        is_send = method == "sendMessage"
        is_poll = method == "getUpdates"
        raise TelegramError("Telegram returned an invalid API response",
                            retryable=is_poll, ambiguous=is_send)
    return result


def _api_impl(method: str, payload: Optional[dict] = None, *, timeout: Optional[float] = None) -> dict:
    if _SELFTEST_ACTIVE and threading.get_ident() != _SELFTEST_OWNER_THREAD:
        raise TelegramError("Telegram self_test is running; API access is temporarily blocked", retryable=False)
    if not _TOKEN:
        raise TelegramError("TELEGRAM_BOT_TOKEN is not configured")
    try:
        _validate_bot_token(_TOKEN)
    except ValueError as exc:
        raise TelegramError("TELEGRAM_BOT_TOKEN has an invalid format", retryable=False) from exc
    if not method.isidentifier():
        raise ValueError("invalid Telegram API method")
    url = _API_BASE.format(token=_TOKEN, method=method)
    data = urllib.parse.urlencode(payload or {}).encode("utf-8")
    request = urllib.request.Request(url, data=data,
        headers={"Content-Type": "application/x-www-form-urlencoded", "User-Agent": f"KRYPTOMAN-Telegram/{VERSION}"}, method="POST")
    try:
        with _OPENER.open(request, timeout=timeout or _TIMEOUT) as response:
            raw = response.read(2_000_001)
            if len(raw) > 2_000_000:
                raise TelegramError("Telegram response exceeds 2 MB", retryable=False, ambiguous=(method == "sendMessage"))
    except urllib.error.HTTPError as exc:
        # Reading an HTTPError body can itself fail (for example, an
        # IncompleteRead after the server has already processed the POST).
        # Never let that raw protocol exception fall through as an ordinary
        # retryable error for sendMessage. Preserve the HTTP status semantics.
        try:
            raw = exc.read(2000).decode("utf-8", "replace")
        except Exception as body_exc:
            ambiguous = method == "sendMessage" and (exc.code in (408, 425) or exc.code >= 500)
            retryable = exc.code == 429
            raise TelegramError(
                f"Telegram HTTP {exc.code}; response body read failed: {type(body_exc).__name__}: {body_exc}",
                retryable=retryable, http_status=exc.code, ambiguous=ambiguous) from body_exc
        retry_after = None
        description = raw
        try:
            body = json.loads(raw)
            description = str(body.get("description", raw)) if isinstance(body, dict) else raw
            params = body.get("parameters", {}) if isinstance(body, dict) else {}
            if isinstance(params, dict) and params.get("retry_after") is not None:
                retry_after = _safe_retry_after(params["retry_after"])
        except Exception:
            pass
        # For sendMessage, a 5xx response may be emitted after Telegram has
        # accepted the message. Treat it as ambiguous rather than blindly retry.
        ambiguous = method == "sendMessage" and (exc.code in (408, 425) or exc.code >= 500)
        retryable = exc.code == 429 or (exc.code in (408, 425) and method != "sendMessage")
        raise TelegramError(f"Telegram HTTP {exc.code}: {description[:1000]}",
                            retryable=retryable, retry_after=retry_after, http_status=exc.code,
                            ambiguous=ambiguous) from exc
    except urllib.error.URLError as exc:
        reason = getattr(exc, "reason", exc)
        # DNS failure, refused connection and certificate verification fail
        # before an HTTP request can be accepted: safe to retry. Timeouts and
        # connection resets may happen after bytes were transmitted: ambiguous.
        definitely_pre_send = isinstance(reason, (socket.gaierror, ConnectionRefusedError, ssl.SSLCertVerificationError))
        ambiguous = method == "sendMessage" and not definitely_pre_send
        raise TelegramError(f"Telegram transport error: {type(reason).__name__}: {reason}",
                            retryable=definitely_pre_send, ambiguous=ambiguous) from exc
    except http.client.HTTPException as exc:
        # IncompleteRead/BadStatusLine may happen after Telegram accepted a
        # sendMessage request but before a complete response reached this client.
        ambiguous = method == "sendMessage"
        raise TelegramError(f"Telegram HTTP protocol error: {type(exc).__name__}: {exc}",
                            retryable=not ambiguous, ambiguous=ambiguous) from exc
    except (TimeoutError, OSError) as exc:
        definitely_pre_send = isinstance(exc, (socket.gaierror, ConnectionRefusedError, ssl.SSLCertVerificationError))
        ambiguous = method == "sendMessage" and not definitely_pre_send
        raise TelegramError(f"Telegram transport error: {type(exc).__name__}: {exc}",
                            retryable=definitely_pre_send, ambiguous=ambiguous) from exc
    result = _decode_api_json(raw, method)
    if result.get("ok") is not True:
        description = result.get("description", "unknown Telegram API error") if isinstance(result, dict) else "invalid API response"
        params = result.get("parameters", {}) if isinstance(result, dict) else {}
        retry_after = params.get("retry_after") if isinstance(params, dict) else None
        code = result.get("error_code") if isinstance(result, dict) else None
        # A sendMessage 5xx JSON error is ambiguous just like an HTTP 5xx:
        # Telegram may have accepted the message before producing the error.
        ambiguous = method == "sendMessage" and isinstance(code, int) and code >= 500
        retryable = code == 429 or (isinstance(code, int) and code >= 500 and method != "sendMessage")
        raise TelegramError(str(description), retryable=retryable,
                            retry_after=_safe_retry_after(retry_after),
                            http_status=code if isinstance(code, int) else None,
                            ambiguous=ambiguous)
    return result


def _api(method: str, payload: Optional[dict] = None, *, timeout: Optional[float] = None) -> dict:
    """Track every API operation so credentials cannot change mid-request."""
    global _ACTIVE_OPERATIONS
    with _LOCK:
        if _SELFTEST_ACTIVE and threading.get_ident() != _SELFTEST_OWNER_THREAD:
            raise TelegramError("Telegram self_test is running; API access is temporarily blocked", retryable=False)
        _ACTIVE_OPERATIONS += 1
    try:
        return _api_impl(method, payload, timeout=timeout)
    finally:
        with _LOCK:
            _ACTIVE_OPERATIONS = max(0, _ACTIVE_OPERATIONS - 1)


def get_me() -> dict:
    result = _api("getMe", {})
    return result.get("result", {}) if isinstance(result.get("result"), dict) else {}



def verify_identity(expected_username: str = "KRYPTOMAN_AI_bot") -> dict:
    """Verify that the configured token and destination belong to the dedicated KRYPTOMAN bot/private chat."""
    if not is_configured():
        raise TelegramError("KRYPTOMAN Telegram is not configured; set the dedicated bot token and private chat ID", retryable=False)
    me = get_me()
    actual_username = str(me.get("username") or "").lstrip("@")
    if me.get("is_bot") is not True or actual_username.casefold() != str(expected_username).lstrip("@").casefold():
        raise TelegramError("Configured Telegram token does not belong to @KRYPTOMAN_AI_bot; refusing to start signal delivery", retryable=False)
    response = _api("getChat", {"chat_id": _CHAT_ID})
    chat = response.get("result") if isinstance(response, dict) else None
    if not isinstance(chat, dict):
        raise TelegramError("Telegram did not return the configured destination chat", retryable=False)
    if str(chat.get("id", "")) != _CHAT_ID or chat.get("type") != "private":
        raise TelegramError("KRYPTOMAN destination must be the configured private owner chat", retryable=False)
    return {"ok": True, "bot_username": actual_username, "chat_type": "private",
            "chat_id_verified": True, "bot_id_verified": True}

def get_updates(*, offset: Optional[int] = None, timeout: int = 0) -> list[dict]:
    long_timeout = max(0, min(20, int(timeout)))
    params: dict[str, Any] = {"timeout": long_timeout, "allowed_updates": json.dumps(["message", "callback_query"])}
    if offset is not None:
        params["offset"] = int(offset)
    result = _api("getUpdates", params, timeout=max(_TIMEOUT, long_timeout + 5))
    rows = result.get("result")
    if not isinstance(rows, list):
        raise TelegramError("Telegram getUpdates response has no valid result list",
                            retryable=True, ambiguous=False)
    return rows


def discover_chat_ids() -> list[dict]:
    """Return recent chat IDs only when the module polling listener is stopped."""
    if _POLL_THREAD is not None and _POLL_THREAD.is_alive():
        raise RuntimeError("discover_chat_ids cannot call getUpdates while the polling listener is active")
    discovered: dict[str, dict] = {}
    for update in get_updates(timeout=0):
        message = update.get("message") if isinstance(update, dict) else None
        if not isinstance(message, dict):
            continue
        chat = message.get("chat") if isinstance(message.get("chat"), dict) else {}
        chat_id = chat.get("id")
        if chat_id is not None:
            discovered[str(chat_id)] = {"chat_id": str(chat_id), "type": chat.get("type"),
                "username": chat.get("username"), "first_name": chat.get("first_name")}
    return list(discovered.values())


def test_connection() -> dict:
    try:
        me = get_me()
        return {"ok": True, "bot_id": me.get("id"), "username": me.get("username"),
                "configured_chat": bool(_CHAT_ID)}
    except Exception as exc:
        return {"ok": False, "error": f"{type(exc).__name__}: {exc}"}


def _validate_send_receipt(api_result: Any, expected_chat_id: str) -> dict:
    """Require Telegram's successful send receipt to identify the intended chat.

    A successful HTTP/API status alone is not enough to mark delivery SENT: the
    response must contain a message_id and the exact destination chat.id. Any
    missing/mismatched receipt is quarantined as ambiguous to avoid duplicate
    retries when Telegram may already have accepted the message.
    """
    if not isinstance(api_result, dict) or api_result.get("ok") is not True:
        raise TelegramError("Telegram sendMessage returned no successful API receipt",
                            retryable=False, ambiguous=True)
    message = api_result.get("result")
    if not isinstance(message, dict):
        raise TelegramError("Telegram sendMessage receipt is missing result",
                            retryable=False, ambiguous=True)
    message_id = message.get("message_id")
    chat = message.get("chat")
    returned_chat_id = chat.get("id") if isinstance(chat, dict) else None
    if not isinstance(message_id, int) or isinstance(message_id, bool) or message_id <= 0:
        raise TelegramError("Telegram sendMessage receipt is missing a valid message_id",
                            retryable=False, ambiguous=True)
    if returned_chat_id is None or str(returned_chat_id) != str(expected_chat_id):
        raise TelegramError("Telegram sendMessage receipt destination does not match TELEGRAM_CHAT_ID",
                            retryable=False, ambiguous=True)
    return api_result


def _send_one(text: str, *, disable_notification: bool = False, reply_markup: Optional[dict] = None) -> dict:
    global _ACTIVE_SENDS
    with _LOCK:
        if _SELFTEST_ACTIVE and threading.get_ident() != _SELFTEST_OWNER_THREAD:
            raise TelegramError("Telegram self_test is running; send is temporarily blocked", retryable=False)
        _ACTIVE_SENDS += 1
        chat_id = _CHAT_ID
    send_owner = None
    stop_heartbeat = threading.Event()
    heartbeat = None
    heartbeat_started = False
    request_started = False
    active_error = False
    mark_error = None
    release_error = None
    try:
        if not chat_id:
            raise TelegramError("TELEGRAM_CHAT_ID is not configured")
        payload = {"chat_id": chat_id, "text": text,
            "disable_notification": "true" if disable_notification else "false",
            "protect_content": "false"}
        if reply_markup is not None:
            payload["reply_markup"] = json.dumps(reply_markup, ensure_ascii=False, separators=(",", ":"))
        send_owner = _persistent_send_lock_acquire()
        def renew_send_lock() -> None:
            interval = max(2.0, min(10.0, _TIMEOUT / 3.0))
            while not stop_heartbeat.wait(interval):
                try:
                    if not _persistent_send_lock_renew(send_owner):
                        return
                except Exception:
                    return
        heartbeat = threading.Thread(target=renew_send_lock, name="KRYPTOMAN-TELEGRAM-SEND-LOCK", daemon=True)
        heartbeat.start()
        heartbeat_started = True
        _rate_limit_send()
        _persistent_rate_limit_send()
        request_started = True
        api_result = _api("sendMessage", payload)
        return _validate_send_receipt(api_result, chat_id)
    except BaseException:
        active_error = True
        raise
    finally:
        if request_started:
            try:
                _persistent_rate_limit_mark_sent()
            except Exception as exc:
                mark_error = exc
        stop_heartbeat.set()
        if heartbeat_started and heartbeat is not None:
            heartbeat.join(timeout=1.0)
        if send_owner is not None:
            try:
                _persistent_send_lock_release(send_owner)
            except Exception as exc:
                release_error = exc
        with _LOCK:
            _ACTIVE_SENDS = max(0, _ACTIVE_SENDS - 1)
        if not active_error and mark_error is not None:
            raise TelegramError(
                f"Telegram request completed but rate-limit state could not be persisted: {type(mark_error).__name__}: {mark_error}",
                retryable=False, ambiguous=True) from mark_error
        if not active_error and release_error is not None:
            raise TelegramError(f"Send completed but persistent send-lock release failed: {type(release_error).__name__}: {release_error}",
                                retryable=False, ambiguous=True) from release_error


def _persistent_send_lock_renew(owner: str) -> bool:
    """Atomically renew only a still-live lease owned by this process."""
    conn = _db()
    try:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT value FROM metadata WHERE key='telegram_send_lock'").fetchone()
        current = _lock_record(row[0]) if row else {}
        now = time.time()
        if current.get("owner") != owner or current.get("until", 0.0) <= now:
            conn.rollback()
            return False
        renewed = json.dumps({"owner": owner, "until": now + _TIMEOUT + 45.0})
        cur = conn.execute(
            "UPDATE metadata SET value=? WHERE key='telegram_send_lock' AND value=?",
            (renewed, row[0]))
        if cur.rowcount != 1:
            conn.rollback()
            return False
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _persistent_rate_limit_mark_sent() -> None:
    """Record request completion so the next process waits a full interval."""
    if _MIN_SEND_INTERVAL <= 0:
        return
    conn = _db()
    try:
        conn.execute("INSERT INTO metadata(key,value) VALUES('telegram_last_send_wall',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                     (repr(time.time()),))
    finally:
        conn.close()


def _persistent_send_lock_acquire(*, wait_timeout: float = 300.0) -> str:
    """Serialize sends with a bounded wait; stale/corrupt leases are recoverable."""
    owner = uuid.uuid4().hex
    deadline = time.monotonic() + max(1.0, min(900.0, float(wait_timeout)))
    while True:
        conn = _db()
        wait = 0.0
        try:
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute("SELECT value FROM metadata WHERE key='telegram_send_lock'").fetchone()
            current = _lock_record(row[0]) if row else {}
            now = time.time()
            current_until = current.get('until', 0.0)
            # A lease implausibly far in the future indicates clock corruption.
            if current_until > now + 3600.0:
                current = {}
                current_until = 0.0
            if not current or current_until <= now:
                # Compute the lease at the instant of acquisition, not before
                # potentially waiting for another process to release it.
                lease_until = now + _TIMEOUT + 45.0
                conn.execute("INSERT INTO metadata(key,value) VALUES('telegram_send_lock',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                             (json.dumps({'owner': owner, 'until': lease_until}),))
                conn.commit()
                return owner
            wait = min(1.0, max(0.05, current_until - now))
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TelegramError("Timed out waiting for persistent Telegram send lock", retryable=True)
        time.sleep(min(wait, remaining))


def _persistent_send_lock_release(owner: str) -> None:
    conn = _db()
    try:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT value FROM metadata WHERE key='telegram_send_lock'").fetchone()
        if row:
            current = _lock_record(row[0])
            if current.get('owner') == owner:
                conn.execute("DELETE FROM metadata WHERE key='telegram_send_lock'")
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _persistent_rate_limit_send() -> None:
    """Wait for a full interval after the last completed request."""
    if _MIN_SEND_INTERVAL <= 0:
        return
    while True:
        conn = _db()
        wait = 0.0
        try:
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute("SELECT value FROM metadata WHERE key='telegram_last_send_wall'").fetchone()
            now = time.time()
            try:
                last = float(row[0]) if row else 0.0
                if not math.isfinite(last) or last > now + 3600.0:
                    last = 0.0
            except (TypeError, ValueError, OverflowError):
                last = 0.0
            wait = max(0.0, _MIN_SEND_INTERVAL - (now - last))
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
        if wait <= 0:
            return
        time.sleep(min(wait, 1.0))


def _poll_lock_acquire(owner: str, ttl: float = 90.0) -> bool:
    conn = _db()
    try:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT value FROM metadata WHERE key='telegram_poll_owner'").fetchone()
        current = _lock_record(row[0]) if row else {}
        now = time.time()
        if current:
            expired = current.get("until", 0) <= now
            if (expired and current.get("owner") == owner) or (not expired and current.get("owner") != owner):
                conn.rollback(); return False
        conn.execute("INSERT INTO metadata(key,value) VALUES('telegram_poll_owner',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (json.dumps({"owner": owner, "until": now + ttl}),))
        conn.commit(); return True
    except Exception:
        conn.rollback(); raise
    finally: conn.close()

def _poll_lock_release(owner: str) -> None:
    conn = _db()
    try:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT value FROM metadata WHERE key='telegram_poll_owner'").fetchone()
        if row:
            current = _lock_record(row[0])
            if current.get("owner") == owner:
                conn.execute("DELETE FROM metadata WHERE key='telegram_poll_owner'")
        conn.commit()
    except Exception:
        conn.rollback(); raise
    finally: conn.close()

def reconcile_state() -> dict:
    """Repair expired deliveries and queue rows without replaying uncertain sends."""
    conn = _db()
    try:
        conn.execute("BEGIN IMMEDIATE")
        now_epoch = time.time()
        now_text = _utc()
        # Expired in-flight parts may have reached Telegram before a process crash.
        # Quarantine them instead of silently converting them back to retryable work.
        # A SENDING part is ambiguous even if an earlier error path already
        # changed its parent delivery to PARTIAL/RETRY. Never make it replayable.
        conn.execute("""UPDATE delivery_parts SET status='UNKNOWN',updated_at=?,
            error='A prior send was left in flight; manual reconciliation required'
            WHERE status='SENDING' AND dedupe_key IN
            (SELECT dedupe_key FROM deliveries WHERE status!='SENT'
             AND (status!='IN_PROGRESS' OR lease_until<=?))""",
            (now_text, now_epoch))
        cur = conn.execute("""UPDATE deliveries SET status='UNKNOWN',updated_at=?,
            error='A send part was left in flight; manual reconciliation required',owner_token=NULL,lease_until=0
            WHERE status!='SENT' AND (status!='IN_PROGRESS' OR lease_until<=?) AND EXISTS
            (SELECT 1 FROM delivery_parts p WHERE p.dedupe_key=deliveries.dedupe_key AND p.status='UNKNOWN')""",
            (now_text, now_epoch))
        expired_unknown = cur.rowcount
        # If no part was in flight, remaining PENDING parts are safe to resume.
        conn.execute("""UPDATE deliveries SET status=CASE WHEN EXISTS
            (SELECT 1 FROM delivery_parts p WHERE p.dedupe_key=deliveries.dedupe_key AND p.status='SENT')
            THEN 'PARTIAL' ELSE 'RETRY' END,updated_at=?,owner_token=NULL,lease_until=0,
            error='Recovered expired lease; no in-flight part was recorded'
            WHERE status='IN_PROGRESS' AND lease_until<=?""", (now_text, now_epoch))
        cur = conn.execute("UPDATE notification_queue SET status='SENT',owner_token=NULL,lease_until=0,next_attempt_at=0,last_error=NULL,updated_at=? WHERE status IN ('PROCESSING','QUEUED','UNKNOWN') AND dedupe_key IN (SELECT dedupe_key FROM deliveries WHERE status='SENT')", (now_text,))
        repaired_sent = cur.rowcount
        cur = conn.execute("UPDATE notification_queue SET status='UNKNOWN',owner_token=NULL,lease_until=0,next_attempt_at=0,last_error=COALESCE(last_error,'Delivery state requires reconciliation'),updated_at=? WHERE status IN ('PROCESSING','QUEUED') AND dedupe_key IN (SELECT dedupe_key FROM deliveries WHERE status='UNKNOWN')", (now_text,))
        repaired_unknown = cur.rowcount
        cur = conn.execute("UPDATE notification_queue SET status='QUEUED',owner_token=NULL,lease_until=0,next_attempt_at=0,last_error='Recovered expired delivery lease; safe unsent parts may resume',updated_at=? WHERE status IN ('PROCESSING','UNKNOWN') AND dedupe_key IN (SELECT dedupe_key FROM deliveries WHERE status IN ('PARTIAL','RETRY'))", (now_text,))
        repaired_retryable = cur.rowcount
        conn.commit()
        return {"repaired_sent": repaired_sent, "repaired_unknown": repaired_unknown,
                "expired_unknown": expired_unknown, "repaired_retryable": repaired_retryable}
    except Exception:
        conn.rollback(); raise
    finally: conn.close()


def _utf16_units(value: str) -> int:
    return len(value.encode("utf-16-le")) // 2


def _split_message(message: str, limit: int = 3900) -> list[str]:
    """Split within Telegram's UTF-16 length limit without splitting code points."""
    text = str(message)
    if not text:
        raise ValueError("message must not be empty")
    if limit < 1:
        raise ValueError("limit must be positive")
    chunks: list[str] = []
    while text:
        used = 0
        end = 0
        for i, char in enumerate(text):
            units = 2 if ord(char) > 0xFFFF else 1
            if used + units > limit:
                break
            used += units
            end = i + 1
        if end == 0:
            raise ValueError("limit is too small for next character")
        if end < len(text):
            newline = text.rfind("\n", 0, end)
            if newline >= end // 2:
                end = newline + 1
        chunk, text = text[:end], text[end:]
        if chunk:
            chunks.append(chunk)
    return chunks


def _claim_delivery(key: str, msg_hash: str, parts: list[str], owner: str) -> tuple[str, list[bool]]:
    """Atomically claim/resume a delivery. Every mutation is fenced by owner token."""
    now = time.time()
    conn = _db()
    try:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT status,message_hash,lease_until FROM deliveries WHERE dedupe_key=?", (key,)).fetchone()
        if row and row["message_hash"] != msg_hash:
            conn.commit()
            return "KEY_CONFLICT", []
        if row and row["status"] == "SENT":
            conn.commit()
            return "ALREADY_SENT", [True] * len(parts)
        if row and row["status"] == "UNKNOWN":
            conn.commit()
            return "DELIVERY_UNKNOWN", []
        if row and row["status"] == "FAILED":
            conn.commit()
            return "FAILED", []
        if row and row["status"] == "IN_PROGRESS" and float(row["lease_until"] or 0) > now:
            conn.commit()
            return "IN_PROGRESS", []
        # A process may die after Telegram accepted a request but before SENT was
        # committed. Also cover a failed state-write path that left the parent
        # PARTIAL/RETRY while its child part remained SENDING.
        uncertain = conn.execute("SELECT part_no FROM delivery_parts WHERE dedupe_key=? AND status='SENDING' ORDER BY part_no", (key,)).fetchall()
        if uncertain:
            now_text = _utc()
            conn.execute("UPDATE delivery_parts SET status='UNKNOWN',updated_at=?,error='Previous send was left in flight; manual reconciliation required' WHERE dedupe_key=? AND status='SENDING'", (now_text, key))
            conn.execute("UPDATE deliveries SET status='UNKNOWN',updated_at=?,error='A Telegram send part was left in flight',owner_token=NULL,lease_until=0 WHERE dedupe_key=?", (now_text, key))
            conn.commit()
            return "DELIVERY_UNKNOWN", []
        conn.execute("""INSERT INTO deliveries(dedupe_key,status,created_at,updated_at,message_hash,error,parts_total,lease_until,owner_token)
            VALUES(?,'IN_PROGRESS',?,?,?,?,?,?,?) ON CONFLICT(dedupe_key) DO UPDATE SET
            status='IN_PROGRESS',updated_at=excluded.updated_at,error=NULL,parts_total=excluded.parts_total,
            lease_until=excluded.lease_until,owner_token=excluded.owner_token""",
            (key, _utc(), _utc(), msg_hash, None, len(parts), now + _IN_PROGRESS_TTL, owner))
        for i, part in enumerate(parts):
            part_hash = hashlib.sha256(part.encode("utf-8")).hexdigest()
            conn.execute("INSERT OR IGNORE INTO delivery_parts(dedupe_key,part_no,status,message_hash,updated_at,error) VALUES(?,?,'PENDING',?,?,NULL)",
                         (key, i, part_hash, _utc()))
        states = conn.execute("SELECT part_no,status FROM delivery_parts WHERE dedupe_key=? ORDER BY part_no", (key,)).fetchall()
        sent = [False] * len(parts)
        for r in states:
            if 0 <= r["part_no"] < len(sent):
                if r["status"] == "UNKNOWN":
                    conn.commit()
                    return "DELIVERY_UNKNOWN", []
                sent[r["part_no"]] = r["status"] == "SENT"
        conn.commit()
        return "CLAIMED", sent
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _renew_lease(key: str, owner: str) -> bool:
    """Renew only if this worker still owns the active delivery."""
    conn = _db()
    try:
        cur = conn.execute("UPDATE deliveries SET lease_until=?,updated_at=? WHERE dedupe_key=? AND owner_token=? AND status='IN_PROGRESS' AND lease_until>?",
                           (time.time() + _IN_PROGRESS_TTL, _utc(), key, owner, time.time()))
        return cur.rowcount == 1
    finally:
        conn.close()


def _lease_aware_wait(seconds: float, key: str, owner: str) -> bool:
    """Wait in short intervals while renewing the delivery fencing lease."""
    deadline = time.monotonic() + max(0.0, seconds)
    while True:
        if not _renew_lease(key, owner):
            return False
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return True
        time.sleep(min(10.0, remaining))


def _set_part(key: str, part_no: int, status: str, owner: str, error: Optional[str] = None) -> bool:
    conn = _db()
    try:
        conn.execute("BEGIN IMMEDIATE")
        cur = conn.execute("UPDATE delivery_parts SET status=?,updated_at=?,error=? WHERE dedupe_key=? AND part_no=? AND EXISTS (SELECT 1 FROM deliveries WHERE dedupe_key=? AND owner_token=? AND status='IN_PROGRESS' AND lease_until>?)",
            (status, _utc(), error[:1000] if error else None, key, part_no, key, owner, time.time()))
        if cur.rowcount != 1:
            conn.rollback()
            return False
        parent = conn.execute("UPDATE deliveries SET updated_at=?,lease_until=? WHERE dedupe_key=? AND owner_token=? AND status='IN_PROGRESS' AND lease_until>?",
                     (_utc(), time.time() + _IN_PROGRESS_TTL, key, owner, time.time()))
        if parent.rowcount != 1:
            conn.rollback()
            return False
        conn.commit()
        return True
    finally:
        conn.close()


def _finish_delivery(key: str, status: str, owner: str, error: Optional[str] = None) -> bool:
    conn = _db()
    try:
        conn.execute("BEGIN IMMEDIATE")
        cur = conn.execute("UPDATE deliveries SET status=?,updated_at=?,error=?,lease_until=0,owner_token=NULL WHERE dedupe_key=? AND owner_token=? AND status='IN_PROGRESS' AND lease_until>?",
            (status, _utc(), error[:1000] if error else None, key, owner, time.time()))
        if cur.rowcount != 1:
            conn.rollback()
            return False
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _mark_ambiguous(key: str, part_no: int, owner: str, error: str) -> bool:
    """Atomically quarantine a part and its parent delivery under the owner fence."""
    conn = _db()
    try:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT 1 FROM deliveries WHERE dedupe_key=? AND owner_token=? AND status='IN_PROGRESS' AND lease_until>?",
                           (key, owner, time.time())).fetchone()
        if row is None:
            conn.rollback()
            return False
        now = _utc()
        part = conn.execute("UPDATE delivery_parts SET status='UNKNOWN',updated_at=?,error=? WHERE dedupe_key=? AND part_no=?",
                            (now, error[:1000], key, part_no))
        if part.rowcount != 1:
            conn.rollback()
            return False
        parent = conn.execute("UPDATE deliveries SET status='UNKNOWN',updated_at=?,error=?,lease_until=0,owner_token=NULL WHERE dedupe_key=? AND owner_token=? AND status='IN_PROGRESS' AND lease_until>?",
                              (now, error[:1000], key, owner, time.time()))
        if parent.rowcount != 1:
            conn.rollback()
            return False
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def _send_message_impl(message: str, *, dedupe_key: Optional[str] = None,
                 disable_notification: bool = False, reply_markup: Optional[dict] = None) -> dict:
    """Send text with fenced delivery ownership and conservative ambiguous-result handling."""
    if _SELFTEST_ACTIVE and threading.get_ident() != _SELFTEST_OWNER_THREAD:
        return {"sent": False, "status": "SELF_TEST_IN_PROGRESS",
                "reason": "Telegram self_test temporarily isolates Telegram state"}
    if not isinstance(message, str) or not message.strip():
        raise ValueError("message must be a non-empty string")
    if not is_configured():
        return {"sent": False, "status": "NOT_CONFIGURED", "reason": "Set KRYPTOMAN_TELEGRAM_BOT_TOKEN and KRYPTOMAN_TELEGRAM_CHAT_ID"}
    parts = _split_message(message)
    if reply_markup is not None and not isinstance(reply_markup, dict):
        raise TypeError("reply_markup must be a dictionary")
    canonical_markup = json.dumps(reply_markup, ensure_ascii=False, sort_keys=True, separators=(",", ":")) if reply_markup is not None else ""
    msg_hash = hashlib.sha256((message + "\0" + canonical_markup).encode("utf-8")).hexdigest() if reply_markup is not None else hashlib.sha256(message.encode("utf-8")).hexdigest()
    key = str(dedupe_key).strip() if dedupe_key is not None else ""
    owner = uuid.uuid4().hex
    sent_flags = [False] * len(parts)
    if key:
        claim, sent_flags = _claim_delivery(key, msg_hash, parts, owner)
        if claim == "ALREADY_SENT":
            return {"sent": True, "status": "ALREADY_SENT", "deduplicated": True}
        if claim in ("IN_PROGRESS", "KEY_CONFLICT", "DELIVERY_UNKNOWN", "FAILED"):
            return {"sent": False, "status": claim, "reason": {
                "IN_PROGRESS": "Another live sender owns this delivery key",
                "KEY_CONFLICT": "dedupe_key already belongs to different message content",
                "DELIVERY_UNKNOWN": "Previous attempt has an ambiguous delivery result; manual reconciliation required",
                "FAILED": "A previous attempt failed permanently; manual intervention required"}[claim]}
    sent_count = sum(sent_flags)
    telegram_message_ids = []
    try:
        for index, part in enumerate(parts):
            if sent_flags[index]:
                continue
            if key and not _renew_lease(key, owner):
                return {"sent": False, "status": "OWNERSHIP_LOST", "parts_sent": sent_count,
                        "reason": "Delivery lease ownership expired or was taken over"}
            last_error: Optional[Exception] = None
            for attempt in range(_MAX_RETRIES):
                if key and not _renew_lease(key, owner):
                    return {"sent": False, "status": "OWNERSHIP_LOST", "parts_sent": sent_count,
                            "reason": "Delivery lease ownership expired or was taken over"}
                try:
                    if key and not _set_part(key, index, "SENDING", owner):
                        return {"sent": False, "status": "STATE_COMMIT_FAILED", "retryable": False,
                                "parts_sent": sent_count, "part_no": index,
                                "reason": "Could not persist in-flight marker; refusing to send"}
                    api_result = (_send_one(part, disable_notification=disable_notification, reply_markup=reply_markup)
                                  if reply_markup is not None and index == len(parts)-1
                                  else _send_one(part, disable_notification=disable_notification))
                    api_message = api_result.get("result") if isinstance(api_result, dict) else None
                    api_message_id = api_message.get("message_id") if isinstance(api_message, dict) else None
                    if isinstance(api_message_id, int) and not isinstance(api_message_id, bool):
                        telegram_message_ids.append(api_message_id)
                    last_error = None
                    break
                except Exception as exc:
                    last_error = exc
                    if isinstance(exc, TelegramError) and exc.ambiguous:
                        if key:
                            try:
                                quarantined = _mark_ambiguous(key, index, owner, f"{type(exc).__name__}: {exc}")
                            except Exception as persist_exc:
                                return {"sent": False, "status": "DELIVERY_UNKNOWN", "parts_sent": sent_count,
                                        "part_no": index, "quarantine_persisted": False,
                                        "error": f"{type(exc).__name__}: {exc}",
                                        "persistence_error": f"{type(persist_exc).__name__}: {persist_exc}",
                                        "reason": "Delivery outcome is ambiguous; database quarantine failed. Do not retry automatically."}
                            if not quarantined:
                                return {"sent": False, "status": "DELIVERY_UNKNOWN", "parts_sent": sent_count,
                                        "part_no": index, "quarantine_persisted": False,
                                        "error": f"{type(exc).__name__}: {exc}",
                                        "reason": "Delivery outcome is ambiguous and ownership/state could not be quarantined. Do not retry automatically."}
                        return {"sent": False, "status": "DELIVERY_UNKNOWN", "parts_sent": sent_count,
                                "part_no": index, "quarantine_persisted": bool(key),
                                "error": f"{type(exc).__name__}: {exc}"}
                    if key and not _set_part(key, index, "PENDING", owner,
                                             f"Definite non-ambiguous failure: {type(exc).__name__}: {exc}"):
                        return {"sent": False, "status": "STATE_COMMIT_FAILED", "retryable": False,
                                "parts_sent": sent_count, "part_no": index,
                                "error": f"{type(exc).__name__}: {exc}",
                                "reason": "Could not clear in-flight marker after a definite failure; refusing retry"}
                    retryable = isinstance(exc, TelegramError) and exc.retryable
                    if not retryable or attempt + 1 >= _MAX_RETRIES:
                        break
                    delay = exc.retry_after if isinstance(exc, TelegramError) and exc.retry_after is not None else min(30.0, (1.5 ** attempt) + random.random() * 0.25)
                    bounded_delay = min(3600.0, max(0.0, delay))
                    if key:
                        if not _lease_aware_wait(bounded_delay, key, owner):
                            return {"sent": False, "status": "OWNERSHIP_LOST", "parts_sent": sent_count,
                                    "reason": "Delivery lease ownership lost during retry wait"}
                    else:
                        time.sleep(bounded_delay)
            if last_error is not None:
                raise last_error
            sent_count += 1
            if key and not _set_part(key, index, "SENT", owner):
                return {"sent": False, "status": "OWNERSHIP_LOST", "parts_sent": sent_count,
                        "reason": "Delivery lease ownership was lost; refusing further sends"}
        if key and not _finish_delivery(key, "SENT", owner):
            return {"sent": False, "status": "OWNERSHIP_LOST", "parts_sent": sent_count}
        return {"sent": True, "status": "SENT", "parts": sent_count,
                "message_ids": telegram_message_ids, "deduplicated": False}
    except Exception as exc:
        retryable = isinstance(exc, TelegramError) and exc.retryable
        permanent = isinstance(exc, TelegramError) and not exc.retryable and not exc.ambiguous
        delivery_status = "FAILED" if permanent else ("PARTIAL" if sent_count else "RETRY")
        finish_error = None
        if key:
            try:
                if not _finish_delivery(key, delivery_status, owner, f"{type(exc).__name__}: {exc}"):
                    finish_error = "delivery state ownership lost or lease expired"
            except Exception as state_exc:
                finish_error = f"{type(state_exc).__name__}: {state_exc}"
        if finish_error:
            return {"sent": False, "status": "STATE_COMMIT_FAILED", "retryable": False,
                    "parts_sent": sent_count, "error": f"{type(exc).__name__}: {exc}",
                    "state_error": finish_error,
                    "reason": "Delivery state could not be committed; inspect SQLite before any manual retry"}
        return {"sent": False, "status": delivery_status,
                "retryable": retryable,
                "retry_after": (exc.retry_after if isinstance(exc, TelegramError) else None),
                "parts_sent": sent_count,
                "error": f"{type(exc).__name__}: {exc}"}


def send_message(message: str, *, dedupe_key: Optional[str] = None,
                 disable_notification: bool = False, reply_markup: Optional[dict] = None) -> dict:
    """Count the full durable-send operation, including DB claims and reconciliation."""
    global _ACTIVE_OPERATIONS
    with _LOCK:
        if _SELFTEST_ACTIVE and threading.get_ident() != _SELFTEST_OWNER_THREAD:
            return {"sent": False, "status": "SELF_TEST_IN_PROGRESS",
                    "reason": "Telegram self_test temporarily isolates state"}
        _ACTIVE_OPERATIONS += 1
    try:
        if dedupe_key is not None and (not isinstance(dedupe_key, str) or not dedupe_key.strip()):
            return {"sent": False, "status": "INVALID_KEY", "reason": "dedupe_key must be a non-empty string when supplied"}
        return _send_message_impl(message, dedupe_key=dedupe_key.strip() if isinstance(dedupe_key, str) else dedupe_key,
                                  disable_notification=disable_notification, reply_markup=reply_markup)
    finally:
        with _LOCK:
            _ACTIVE_OPERATIONS = max(0, _ACTIVE_OPERATIONS - 1)


def _queue_put(message: str, dedupe_key: str, *, disable_notification: bool = False, priority: int = 50, reply_markup: Optional[dict] = None) -> dict:
    if not isinstance(message, str) or not message.strip():
        raise ValueError("message must be a non-empty string")
    if not isinstance(dedupe_key, str) or not dedupe_key.strip():
        raise ValueError("persistent asynchronous delivery requires a non-empty dedupe_key")
    dedupe_key = dedupe_key.strip()
    if isinstance(priority, bool) or not isinstance(priority, int):
        raise ValueError("priority must be an integer")
    priority = max(0, min(100, priority))
    if reply_markup is not None and not isinstance(reply_markup, dict):
        raise TypeError("reply_markup must be a dictionary")
    markup_json = json.dumps(reply_markup, ensure_ascii=False, sort_keys=True, separators=(",", ":")) if reply_markup is not None else None
    digest = hashlib.sha256((message + "\0" + markup_json).encode("utf-8")).hexdigest() if markup_json is not None else hashlib.sha256(message.encode("utf-8")).hexdigest()
    conn = _db()
    try:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT message_hash,status,queue_id FROM notification_queue WHERE dedupe_key=?", (dedupe_key,)).fetchone()
        if row:
            if row["message_hash"] != digest:
                conn.rollback()
                return {"queued": False, "status": "KEY_CONFLICT"}
            conn.commit()
            return {"queued": row["status"] not in ("SENT", "UNKNOWN", "FAILED"),
                    "status": row["status"], "queue_id": row["queue_id"], "existing": True}
        active = conn.execute("SELECT COUNT(*) FROM notification_queue WHERE status IN ('QUEUED','PROCESSING')").fetchone()[0]
        if active >= _ASYNC_CAPACITY:
            conn.rollback()
            return {"queued": False, "status": "QUEUE_FULL", "capacity": _ASYNC_CAPACITY}
        now = _utc()
        cur = conn.execute("INSERT INTO notification_queue(dedupe_key,message,message_hash,status,created_at,updated_at,disable_notification,priority,reply_markup_json) VALUES(?,?,?,'QUEUED',?,?,?,?,?)",
                           (dedupe_key, message, digest, now, now, int(bool(disable_notification)), priority, markup_json))
        conn.commit()
        return {"queued": True, "status": "QUEUED", "queue_id": cur.lastrowid, "existing": False}
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _queue_claim_one() -> Optional[tuple[int, str, str, bool, str, Optional[str]]]:
    """Atomically claim one due queue item and return its fencing token."""
    owner = uuid.uuid4().hex
    now = time.time()
    conn = _db()
    try:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("""SELECT queue_id,message,dedupe_key,disable_notification,reply_markup_json
            FROM notification_queue
            WHERE (status='QUEUED' AND next_attempt_at<=?)
               OR (status='PROCESSING' AND lease_until<=?)
            ORDER BY priority DESC, queue_id ASC LIMIT 1""", (now, now)).fetchone()
        if not row:
            conn.commit()
            return None
        cur = conn.execute("""UPDATE notification_queue SET status='PROCESSING',
            attempts=attempts+1,updated_at=?,owner_token=?,lease_until=?
            WHERE queue_id=? AND ((status='QUEUED' AND next_attempt_at<=?) OR
            (status='PROCESSING' AND lease_until<=?))""",
            (_utc(), owner, now + _IN_PROGRESS_TTL, row['queue_id'], now, now))
        if cur.rowcount != 1:
            conn.rollback()
            return None
        conn.commit()
        return (int(row['queue_id']), str(row['message']), str(row['dedupe_key']),
                bool(row['disable_notification']), owner, row['reply_markup_json'])
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _queue_renew_lease(queue_id: int, owner: str) -> bool:
    """Heartbeat for long-running Telegram sends; fenced by the queue owner."""
    conn = _db()
    try:
        now = time.time()
        cur = conn.execute("UPDATE notification_queue SET lease_until=?,updated_at=? WHERE queue_id=? AND owner_token=? AND status='PROCESSING' AND lease_until>?",
                           (now + _IN_PROGRESS_TTL, _utc(), queue_id, owner, now))
        return cur.rowcount == 1
    finally:
        conn.close()


def _queue_finish(queue_id: int, owner: str, result: dict) -> bool:
    status = str(result.get('status', 'FAILED'))
    conn = _db()
    try:
        conn.execute("BEGIN IMMEDIATE")
        now_epoch = time.time()
        row = conn.execute("SELECT attempts FROM notification_queue WHERE queue_id=? AND owner_token=? AND status='PROCESSING' AND lease_until>?", (queue_id, owner, now_epoch)).fetchone()
        if row is None:
            conn.rollback()
            return False
        attempts = int(row['attempts'])
        if result.get('sent') or status in ('SENT', 'ALREADY_SENT'):
            mapped, next_at = 'SENT', 0.0
        elif status in ('DELIVERY_UNKNOWN', 'UNKNOWN', 'STATE_COMMIT_FAILED', 'QUEUE_STATE_COMMIT_FAILED'):
            mapped, next_at = 'UNKNOWN', 0.0
        elif status in ('FAILED', 'KEY_CONFLICT', 'INVALID_SCENARIO', 'NOT_APPROVED', 'INVALID_REPORT', 'NOT_CONFIGURED'):
            mapped, next_at = 'FAILED', 0.0
        elif status in ('RETRY', 'PARTIAL', 'PENDING', 'OWNERSHIP_LOST', 'IN_PROGRESS'):
            # Contention is not a delivery attempt: do not exhaust the retry budget
            # while another process legitimately owns the delivery key.
            contention = status in ('OWNERSHIP_LOST', 'IN_PROGRESS')
            if attempts >= _MAX_QUEUE_ATTEMPTS and not contention:
                mapped, next_at = 'FAILED', 0.0
            else:
                mapped = 'QUEUED'
                retry_after = _safe_retry_after(result.get('retry_after'))
                delay = retry_after if retry_after is not None else (min(60.0, 2.0 ** min(attempts, 6)) if contention else min(3600.0, 2.0 ** min(attempts, 10)))
                if contention:
                    conn.execute("UPDATE notification_queue SET attempts=MAX(0, attempts-1) WHERE queue_id=?", (queue_id,))
                next_at = time.time() + min(3600.0, delay)
        else:
            mapped, next_at = 'FAILED', 0.0
        error = None if mapped == 'SENT' else str(result.get('error') or result.get('reason') or status)[:1000]
        cur = conn.execute("""UPDATE notification_queue SET status=?,updated_at=?,last_error=?,
            owner_token=NULL,lease_until=0,next_attempt_at=?
            WHERE queue_id=? AND owner_token=? AND status='PROCESSING' AND lease_until>?""",
            (mapped, _utc(), error, next_at, queue_id, owner, time.time()))
        if cur.rowcount != 1:
            conn.rollback()
            return False
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _queue_process_claimed(item: tuple) -> dict:
    queue_id, message, key, disable_notification, owner = item[:5]
    markup_raw = item[5] if len(item) > 5 else None
    reply_markup = json.loads(markup_raw) if markup_raw else None
    stop_heartbeat = threading.Event()
    def heartbeat() -> None:
        while not stop_heartbeat.wait(_QUEUE_LEASE_INTERVAL):
            try:
                if not _queue_renew_lease(queue_id, owner):
                    return
            except Exception:
                # The delivery-level lease is still independently fenced. The
                # queue lease will expire and be recovered if the DB is unavailable.
                return
    beat = threading.Thread(target=heartbeat, name='KRYPTOMAN-TELEGRAM-LEASE', daemon=True)
    try:
        beat.start()
    except Exception as exc:
        try:
            _queue_finish(queue_id, owner, {"sent": False, "status": "RETRY",
                                            "error": f"Queue heartbeat startup failed: {type(exc).__name__}: {exc}"})
        except Exception:
            pass
        return {"sent": False, "status": "RETRY", "queue_id": queue_id,
                "error": f"Queue heartbeat startup failed: {type(exc).__name__}: {exc}"}
    try:
        result = send_message(message, dedupe_key=key, disable_notification=disable_notification, reply_markup=reply_markup)
        if not _queue_finish(queue_id, owner, result):
            failed_commit = {"sent": False, "status": "QUEUE_STATE_COMMIT_FAILED", "queue_id": queue_id,
                    "delivery_status": result.get("status"),
                    "reason": "Delivery result exists but queue ownership/state could not be committed; inspect persistent state before retrying"}
            print(f"TELEGRAM DELIVERY STATE ERROR | queue_id={queue_id} | delivery_status={result.get('status')}")
            return failed_commit
        if result.get("sent") is True or result.get("status") in ("SENT", "ALREADY_SENT"):
            message_ids = result.get("message_ids") or []
            masked_chat = ("***" + _CHAT_ID[-4:]) if len(_CHAT_ID) > 4 else ("configured" if _CHAT_ID else "missing")
            print(f"TELEGRAM DELIVERY SENT | queue_id={queue_id} | status={result.get('status')} | chat={masked_chat} | message_ids={message_ids}")
        else:
            detail = str(result.get("error") or result.get("reason") or result.get("status") or "UNKNOWN")[:300]
            print(f"TELEGRAM DELIVERY NOT SENT | queue_id={queue_id} | status={result.get('status')} | reason={detail}")
        return result
    finally:
        stop_heartbeat.set()
        beat.join(timeout=1.0)

def _queue_worker_loop() -> None:
    while not _QUEUE_STOP.is_set():
        try:
            item = _queue_claim_one()
            if item is None:
                _QUEUE_WAKE.wait(1.0)
                _QUEUE_WAKE.clear()
                continue
            queue_id = item[0]
            try:
                result = _queue_process_claimed(item)
            except Exception as exc:
                result = {'sent': False, 'status': 'RETRY', 'error': f'{type(exc).__name__}: {exc}'}
                if not _queue_finish(queue_id, item[4], result):
                    result = {"sent": False, "status": "QUEUE_STATE_COMMIT_FAILED", "queue_id": queue_id,
                              "reason": "Queue error result could not be committed"}
            futures = _take_futures(queue_id)
            for future in futures:
                _resolve_future_safely(future, result)
        except Exception as exc:
            print(f"TELEGRAM durable queue warning: {type(exc).__name__}: {exc}")
            _QUEUE_STOP.wait(2.0)

def start_delivery_worker() -> dict:
    """Start/recover the persistent SQLite notification queue. Safe to call at MAIN startup."""
    global _QUEUE_THREAD
    if _SELFTEST_ACTIVE and threading.get_ident() != _SELFTEST_OWNER_THREAD:
        return {"started": False, "reason": "SELF_TEST_IN_PROGRESS"}
    if not is_configured():
        return {"started": False, "reason": "NOT_CONFIGURED",
                "note": "No worker was started; existing durable queue rows are left untouched"}
    with _QUEUE_LOCK:
        if _QUEUE_THREAD is not None and _QUEUE_THREAD.is_alive():
            return {"started": True, "already_running": True}
        _QUEUE_STOP.clear()
        try:
            recovery = reconcile_state()
        except Exception as exc:
            return {"started": False, "reason": f"STATE_RECONCILIATION_FAILED: {type(exc).__name__}: {exc}"}
        _QUEUE_THREAD = threading.Thread(target=_queue_worker_loop, name="KRYPTOMAN-TELEGRAM-QUEUE", daemon=True)
        try:
            _QUEUE_THREAD.start()
        except Exception as exc:
            _QUEUE_THREAD = None
            return {"started": False, "reason": f"WORKER_START_FAILED: {type(exc).__name__}: {exc}"}
    _QUEUE_WAKE.set()
    return {"started": True, "recovered": True, "reconciliation": recovery}


def stop_delivery_worker(*, timeout: float = 5.0) -> None:
    _QUEUE_STOP.set()
    _QUEUE_WAKE.set()
    thread = _QUEUE_THREAD
    if thread and thread.is_alive() and thread is not threading.current_thread():
        thread.join(timeout=max(0.1, min(30.0, timeout)))


def _resolve_future_safely(future: Future, result: dict) -> bool:
    with _FUTURES_LOCK:
        if future.done():
            return False
        try:
            future.set_result(result)
            return True
        except Exception:
            return False

def _take_futures(queue_id: int) -> list[Future]:
    """Detach all local waiters for a queue row and discard their deadlines."""
    with _FUTURES_LOCK:
        futures = _FUTURES.pop(queue_id, [])
        for future in futures:
            _FUTURE_DEADLINES.pop(id(future), None)
        return futures

def _future_watcher_loop() -> None:
    """One bounded watcher; query each distinct queue row once per polling pass."""
    while not _FUTURE_WATCH_STOP.is_set():
        _FUTURE_WATCH_WAKE.wait(0.5)
        _FUTURE_WATCH_WAKE.clear()
        now_mono = time.monotonic()
        with _FUTURES_LOCK:
            snapshot = {qid: list(group) for qid, group in _FUTURES.items() if group}
            deadlines = {id(f): float(getattr(f, "_kryptoman_deadline", now_mono + _FUTURE_WAIT_TIMEOUT))
                         for group in snapshot.values() for f in group}
        if not snapshot:
            continue
        # A single SELECT handles all distinct queue IDs; chunk for SQLite's
        # conservative parameter limit and avoid N queries for N waiters.
        states: dict[int, Any] = {}
        qids = list(snapshot)
        db_read_ok = False
        try:
            conn = _db()
            try:
                for offset in range(0, len(qids), 500):
                    chunk = qids[offset:offset + 500]
                    marks = ",".join("?" for _ in chunk)
                    rows = conn.execute(
                        f"SELECT queue_id,status,last_error FROM notification_queue WHERE queue_id IN ({marks})",
                        tuple(chunk)).fetchall()
                    states.update({int(row["queue_id"]): row for row in rows})
                db_read_ok = True
            finally:
                conn.close()
        except Exception:
            # Transient DB errors are retried; individual Future deadlines still apply.
            states = {}
        for queue_id, group in snapshot.items():
            row = states.get(queue_id)
            terminal = _terminal_queue_result(queue_id, row) if (row is not None or db_read_ok) else None
            for future in group:
                if future.done():
                    continue
                if terminal is not None:
                    _resolve_future_safely(future, terminal)
                elif time.monotonic() >= deadlines[id(future)]:
                    _resolve_future_safely(future, {
                        "sent": False, "status": "FUTURE_WAIT_TIMEOUT", "queue_id": queue_id,
                        "reason": "Local wait expired; durable queue remains authoritative and may still complete"})
            # Remove completed/expired waiters regardless of which process
            # completed the durable queue item.
            with _FUTURES_LOCK:
                current = _FUTURES.get(queue_id, [])
                kept = []
                for future in current:
                    if future.done():
                        _FUTURE_DEADLINES.pop(id(future), None)
                    else:
                        kept.append(future)
                if kept:
                    _FUTURES[queue_id] = kept
                else:
                    _FUTURES.pop(queue_id, None)

def _ensure_future_watcher() -> bool:
    """Start the singleton watcher, returning False rather than leaking waiters on failure."""
    global _FUTURE_WATCH_THREAD
    with _FUTURES_LOCK:
        if _FUTURE_WATCH_THREAD is not None and _FUTURE_WATCH_THREAD.is_alive():
            if _FUTURE_WATCH_STOP.is_set():
                # Do not report a stopping thread as a usable watcher.
                return False
            _FUTURE_WATCH_WAKE.set()
            return True
        _FUTURE_WATCH_STOP.clear()
        thread = threading.Thread(target=_future_watcher_loop,
            name="KRYPTOMAN-TELEGRAM-FUTURE-WATCHER", daemon=True)
        try:
            thread.start()
        except Exception:
            _FUTURE_WATCH_THREAD = None
            return False
        _FUTURE_WATCH_THREAD = thread
        return True

def _send_message_async_impl(message: str, *, dedupe_key: Optional[str] = None,
                        disable_notification: bool = False, priority: int = 50,
                        reply_markup: Optional[dict] = None) -> Future:
    """Persist and register a bounded local waiter for durable queue completion."""
    if not dedupe_key:
        raise ValueError("dedupe_key is required for durable asynchronous delivery")
    if not is_configured():
        future: Future = Future()
        future.set_result({"sent": False, "status": "NOT_CONFIGURED",
            "reason": "Set KRYPTOMAN_TELEGRAM_BOT_TOKEN and KRYPTOMAN_TELEGRAM_CHAT_ID before queuing notifications"})
        return future
    future: Future = Future()
    with _FUTURES_LOCK:
        queued = _queue_put(message, str(dedupe_key).strip(), disable_notification=disable_notification, priority=priority, reply_markup=reply_markup)
        if not queued.get("queued"):
            already_sent = queued.get("status") == "SENT"
            future.set_result({"sent": already_sent, "status": "ALREADY_SENT" if already_sent else queued.get("status"),
                               **({"deduplicated": True} if already_sent else {}),
                               **({k: v for k, v in queued.items() if k != "status"})})
            return future
        queue_id = int(queued["queue_id"])
        _FUTURES.setdefault(queue_id, []).append(future)
        deadline = time.monotonic() + _FUTURE_WAIT_TIMEOUT
        _FUTURE_DEADLINES[id(future)] = deadline
        future._kryptoman_deadline = deadline
    if not _ensure_future_watcher():
        _take_futures(queue_id)
        _resolve_future_safely(future, {"sent": False, "status": "QUEUED_WATCHER_UNAVAILABLE",
            "queue_id": queue_id, "persisted": True,
            "reason": "Durable notification remains queued; local Future watcher could not start"})
        return future
    worker = start_delivery_worker()
    if not worker.get("started"):
        _take_futures(queue_id)
        _resolve_future_safely(future, {"sent": False, "status": "QUEUED_WORKER_UNAVAILABLE",
            "queue_id": queue_id, "persisted": True,
            "worker_error": worker.get("reason", "worker did not start")})
        return future
    _QUEUE_WAKE.set()
    _FUTURE_WATCH_WAKE.set()
    return future

def send_message_async(message: str, *, dedupe_key: Optional[str] = None,
                        disable_notification: bool = False, priority: int = 50,
                        reply_markup: Optional[dict] = None) -> Future:
    """Track queue insertion and worker startup as one configuration-safe operation."""
    global _ACTIVE_OPERATIONS
    with _LOCK:
        if _SELFTEST_ACTIVE and threading.get_ident() != _SELFTEST_OWNER_THREAD:
            future = Future()
            future.set_result({"sent": False, "status": "SELF_TEST_IN_PROGRESS"})
            return future
        _ACTIVE_OPERATIONS += 1
    try:
        return _send_message_async_impl(message, dedupe_key=dedupe_key,
                                        disable_notification=disable_notification, priority=priority,
                                        reply_markup=reply_markup)
    finally:
        with _LOCK:
            _ACTIVE_OPERATIONS = max(0, _ACTIVE_OPERATIONS - 1)


def _watch_persistent_future(queue_id: int, future: Future, *, poll_interval: float = 0.5, timeout: float = 86400.0) -> None:
    """Compatibility diagnostic helper; production uses the shared bounded watcher."""
    deadline = time.monotonic() + max(0.0, float(timeout))
    while not future.done() and time.monotonic() < deadline:
        try:
            conn = _db()
            try:
                row = conn.execute("SELECT status,last_error FROM notification_queue WHERE queue_id=?", (queue_id,)).fetchone()
            finally:
                conn.close()
            result = _terminal_queue_result(queue_id, row)
            if result is not None:
                _resolve_future_safely(future, result)
                return
        except Exception:
            pass
        time.sleep(max(0.01, min(5.0, float(poll_interval))))
    _resolve_future_safely(future, {"sent": False, "status": "FUTURE_WAIT_TIMEOUT", "queue_id": queue_id,
        "reason": "Local wait expired; durable queue remains authoritative"})

def _terminal_queue_result(queue_id: int, row: Any) -> Optional[dict]:
    if row is None:
        return {"sent": False, "status": "QUEUE_RECORD_MISSING", "queue_id": queue_id}
    status = row["status"]
    if status == "SENT":
        return {"sent": True, "status": "SENT", "queue_id": queue_id, "observed_from_persistent_state": True}
    if status == "FAILED":
        return {"sent": False, "status": "FAILED", "queue_id": queue_id, "error": row["last_error"]}
    if status == "UNKNOWN":
        return {"sent": False, "status": "DELIVERY_UNKNOWN", "queue_id": queue_id, "error": row["last_error"]}
    return None


def _finite_number(value: Any) -> Optional[float]:
    if isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return number if math.isfinite(number) and number > 0 else None


def _build_signal_message(report: dict, dedupe_key: Optional[str] = None) -> tuple[Optional[str], Optional[str], Optional[dict]]:
    """Validate and format the actual MAIN v3.0 approved-report contract."""
    if not isinstance(report, dict):
        raise TypeError("report must be a dict")
    # Fail closed against the actual MAIN v3.0 validator contract.  The two
    # top-level booleans alone are not sufficient: a malformed/inconsistent
    # report must never be promoted into a Telegram trading signal.
    if report.get("signal_approved") is not True or report.get("final_approved") is not True:
        return None, None, {"sent": False, "status": "NOT_APPROVED", "reason": "Both top-level approval flags must be exactly True"}
    if report.get("signal_status") != "CANDIDATE":
        return None, None, {"sent": False, "status": "NOT_APPROVED", "reason": "MAIN signal_status must be CANDIDATE"}
    if report.get("critic_available") is not True or report.get("financial_scenario_valid") is not True:
        return None, None, {"sent": False, "status": "NOT_APPROVED", "reason": "MAIN critic and financial validation must both be explicitly successful"}
    final_status = report.get("final_status")
    if not isinstance(final_status, str):
        return None, None, {"sent": False, "status": "INVALID_REPORT",
                            "reason": "MAIN final_status must be a string"}
    if final_status not in {"APPROVED", "APPROVED_WITH_WARNINGS"}:
        return None, None, {"sent": False, "status": "NOT_APPROVED", "reason": "MAIN final_status is not approved"}
    scenario = report.get("profitability_scenario")
    if not isinstance(scenario, dict) or not scenario:
        return None, None, {"sent": False, "status": "INVALID_SCENARIO", "reason": "Missing profitability_scenario"}
    if scenario.get("scenario_created") is not True:
        return None, None, {"sent": False, "status": "INVALID_SCENARIO", "reason": "scenario_created must be exactly True"}
    if scenario.get("approved") is not True:
        return None, None, {"sent": False, "status": "NOT_APPROVED", "reason": "Nested financial scenario is not explicitly approved"}
    if scenario.get("signal_approved") is not True:
        return None, None, {"sent": False, "status": "NOT_APPROVED", "reason": "Nested signal approval is not explicitly True"}
    if scenario.get("scenario_status") != "APPROVED":
        return None, None, {"sent": False, "status": "NOT_APPROVED", "reason": "Nested scenario_status must be APPROVED"}
    symbol = str(report.get("symbol", "")).strip().upper()
    raw_direction = str(report.get("direction", "")).upper().strip()
    direction_aliases = {"LONG": "LONG", "LONG BIAS": "LONG", "SHORT": "SHORT", "SHORT BIAS": "SHORT"}
    direction = direction_aliases.get(raw_direction, "")
    if not re.fullmatch(r"[A-Z0-9]{2,25}USDT", symbol) or not direction:
        return None, None, {"sent": False, "status": "INVALID_REPORT", "reason": "A valid Bybit USDT perpetual symbol and LONG/SHORT (or MAIN LONG BIAS/SHORT BIAS) direction are required"}
    fields = {name: _finite_number(scenario.get(name)) for name in
              ("entry_price", "stop_loss", "take_profit_1", "take_profit_2", "take_profit_3")}
    missing = [k for k, v in fields.items() if v is None]
    if missing:
        return None, None, {"sent": False, "status": "INVALID_SCENARIO", "reason": "Missing/invalid positive finite prices: " + ", ".join(missing)}
    entry, stop, tp1, tp2, tp3 = (fields[k] for k in ("entry_price", "stop_loss", "take_profit_1", "take_profit_2", "take_profit_3"))
    if direction == "LONG" and not (stop < entry < tp1 <= tp2 <= tp3):
        return None, None, {"sent": False, "status": "INVALID_SCENARIO", "reason": "LONG geometry must satisfy SL < Entry < TP1 <= TP2 <= TP3"}
    if direction == "SHORT" and not (stop > entry > tp1 >= tp2 >= tp3):
        return None, None, {"sent": False, "status": "INVALID_SCENARIO", "reason": "SHORT geometry must satisfy SL > Entry > TP1 >= TP2 >= TP3"}
    report_scenario_id = str(report.get("scenario_id") or "").strip()
    nested_scenario_id = str(scenario.get("scenario_id") or "").strip()
    if report_scenario_id and nested_scenario_id and report_scenario_id != nested_scenario_id:
        return None, None, {"sent": False, "status": "INVALID_SCENARIO", "reason": "Report and profitability scenario IDs do not match"}
    scenario_id = report_scenario_id or nested_scenario_id
    timeframe = str(report.get("timeframe") or "").strip()
    if not timeframe:
        minutes = report.get("timeframe_minutes")
        if isinstance(minutes, int) and not isinstance(minutes, bool) and minutes > 0:
            timeframe = {1: "1m", 5: "5m", 15: "15m", 30: "30m", 60: "1h", 240: "4h", 1440: "1d"}.get(minutes, f"{minutes}m")
        else:
            timeframe = "—"
    # MAIN v3.0 does not yet assign scenario_id. Derive a stable identity from
    # the scenario's immutable trade geometry so repeated scans do not vanish
    # behind a missing identifier and a changed live price does not duplicate it.
    if not scenario_id:
        identity = {"symbol": symbol, "timeframe": timeframe, "direction": direction,
                    "entry": entry, "stop": stop, "tp1": tp1, "tp2": tp2, "tp3": tp3}
        canonical = json.dumps(identity, sort_keys=True, separators=(",", ":"))
        scenario_id = "MAIN-" + hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]
    if dedupe_key is None:
        revision = str(scenario.get("revision") or scenario.get("version") or report.get("scenario_version") or "initial").strip()
        dedupe_key = f"signal:{scenario_id}:{revision}"
    # One unified, user-readable card. Optional context is included only when
    # the source report actually contains it; missing values are never invented.
    def _fmt(value, suffix=""):
        number = _finite_number(value)
        return f"{number:.3f}{suffix}" if number is not None else "UNAVAILABLE"

    def _price(value):
        number = _finite_number(value)
        if number is None:
            return "UNAVAILABLE"
        rendered = f"{number:.10f}".rstrip("0").rstrip(".")
        return rendered if rendered not in {"", "-0"} else "0"

    def _short(value, limit=120):
        if value is None:
            return "UNAVAILABLE"
        text_value = re.sub(r"\s+", " ", str(value)).strip()
        return text_value[:limit] if text_value else "UNAVAILABLE"

    mtf = report.get("multi_timeframe_alignment") if isinstance(report.get("multi_timeframe_alignment"), dict) else {}
    mtf_frames = mtf.get("timeframes") if isinstance(mtf.get("timeframes"), dict) else {}
    decision = report.get("decisions_report") if isinstance(report.get("decisions_report"), dict) else {}
    family_map = decision.get("family_directions") if isinstance(decision.get("family_directions"), dict) else {}
    family_names = {"trend": "TREND", "momentum": "MOMENTUM", "volatility_location": "VOLATILITY/LOCATION",
                    "market_structure": "MARKET STRUCTURE", "participation": "PARTICIPATION"}
    families = [f"{family_names.get(key, key)}: {value}" for key, value in family_map.items()]
    unified_family_map = mtf.get("independent_family_consensus")
    if isinstance(unified_family_map, dict):
        confirmed_groups = sum(
            1 for family in unified_family_map.values()
            if isinstance(family, dict)
            and family.get("direction") == direction
            and family.get("qualifying") is True
        )
    else:
        confirmed_groups = sum(1 for value in family_map.values() if value == direction)
    confidence = _finite_number(decision.get("score_long" if direction == "LONG" else "score_short"))
    confidence = max(0.0, min(10.0, confidence if confidence is not None else 0.0))
    scenario_expiry = scenario.get("expires_at") or report.get("scenario_expires_at") or report.get("scenario_expiration")
    orderbook = report.get("orderbook_report") if isinstance(report.get("orderbook_report"), dict) else {}
    ob_status = "UNAVAILABLE"
    if orderbook.get("book_valid") is True and orderbook.get("analysis_ready") is True:
        ob_signals = orderbook.get("signals") if isinstance(orderbook.get("signals"), dict) else {}
        liquidity_bias = str(ob_signals.get("liquidity_bias") or "").upper()
        if liquidity_bias == "BID_DOMINANT":
            ob_status = "SUPPORTIVE" if direction == "LONG" else "CONFLICTING"
        elif liquidity_bias == "ASK_DOMINANT":
            ob_status = "SUPPORTIVE" if direction == "SHORT" else "CONFLICTING"
        elif liquidity_bias == "BALANCED":
            ob_status = "NEUTRAL"
        else:
            ob_status = "UNAVAILABLE"
    elif orderbook:
        ob_status = "UNAVAILABLE / NOT READY"
    news = report.get("news_context") if isinstance(report.get("news_context"), dict) else (report.get("news_report") if isinstance(report.get("news_report"), dict) else {})
    blockchain = report.get("blockchain_report") if isinstance(report.get("blockchain_report"), dict) else {}
    derivatives = report.get("derivatives_report") if isinstance(report.get("derivatives_report"), dict) else {}
    component_consensus = report.get("component_consensus") if isinstance(report.get("component_consensus"), dict) else {}
    component_context = component_consensus.get("context") if isinstance(component_consensus.get("context"), dict) else {}
    whales_context = component_context.get("whales") if isinstance(component_context.get("whales"), dict) else {}
    rr1 = scenario.get("net_reward_to_risk_tp1")
    rr2 = scenario.get("net_reward_to_risk_tp2", scenario.get("reward_to_risk"))
    rr3 = scenario.get("net_reward_to_risk_tp3")
    current_price = _finite_number(report.get("price"))
    news_count_value = _finite_number(news.get("articles_count"))
    news_count_text = f"{int(news_count_value)} articles" if news_count_value is not None and news_count_value >= 0 else "article count unavailable"
    regime = report.get("market_regime") or report.get("regime")
    if not regime:
        adx_value = _finite_number(report.get("adx"))
        regime = ("TRENDING" if adx_value is not None and adx_value >= 25.0 else
                  "RANGING" if adx_value is not None and adx_value < 20.0 else
                  "TRANSITIONAL" if adx_value is not None else "UNAVAILABLE")
    entry_low = _finite_number(scenario.get("entry_zone_low"))
    entry_high = _finite_number(scenario.get("entry_zone_high"))
    entry_zone = (f"{_price(entry_low)} – {_price(entry_high)}" if entry_low is not None and entry_high is not None else _price(entry))

    # Show the exact planned limit price as well as the wider Entry Zone.
    # Structural levels are sourced only from the validated MAIN report; never infer or fabricate them.
    def _nearest_structural_levels(values, *, below_entry):
        if not isinstance(values, (list, tuple)):
            return []
        parsed = sorted(
            {number for value in values if (number := _finite_number(value)) is not None},
            reverse=below_entry,
        )
        return [value for value in parsed if value < entry] if below_entry else [value for value in parsed if value > entry]

    nearest_supports = _nearest_structural_levels(report.get("support_levels"), below_entry=True)[:2]
    nearest_resistances = _nearest_structural_levels(report.get("resistance_levels"), below_entry=False)[:2]
    structural_parts = []
    structure = report.get("market_structure") if isinstance(report.get("market_structure"), dict) else {}
    structure_trend = str(structure.get("trend") or "").strip()
    structure_event = str(structure.get("event") or "").strip()
    if structure_trend and structure_trend.upper() not in {"UNKNOWN", "UNAVAILABLE", "NONE"}:
        structural_parts.append(f"структура {structure_trend}")
    if structure_event and structure_event.upper() not in {"UNKNOWN", "UNAVAILABLE", "NONE"}:
        structural_parts.append(f"событие {structure_event}")
    if nearest_supports:
        structural_parts.append("поддержка " + ", ".join(_price(value) for value in nearest_supports))
    if nearest_resistances:
        structural_parts.append("сопротивление " + ", ".join(_price(value) for value in nearest_resistances))
    structural_levels_line = "Структурные уровни: " + " | ".join(structural_parts) if structural_parts else None
    timeframe_order = ("4h", "2h", "1h", "30m", "15m", "5m", "1d")
    mtf_text = " | ".join(f"{tf}:{_short((mtf_frames.get(tf) or {}).get('direction'), 18)}" for tf in timeframe_order) if mtf_frames else "UNAVAILABLE"
    # Only the six active MTF frames are shown as trading evidence; 1d is context.
    directional_timeframes = ("4h", "2h", "1h", "30m", "15m", "5m")
    confirming_frames = [tf for tf in directional_timeframes if str((mtf_frames.get(tf) or {}).get("direction", "")).upper().replace(" BIAS", "") == direction]
    opposing_frames = [tf for tf in directional_timeframes if str((mtf_frames.get(tf) or {}).get("direction", "")).upper().replace(" BIAS", "") in ("LONG", "SHORT") and str((mtf_frames.get(tf) or {}).get("direction", "")).upper().replace(" BIAS", "") != direction]
    daily_context_direction = _short((mtf_frames.get("1d") or {}).get("direction") or "UNAVAILABLE", 30)
    net_profit_tp1 = _finite_number(scenario.get("net_profit_tp1_per_unit"))
    net_profit_tp2 = _finite_number(scenario.get("net_profit_tp2_per_unit"))
    net_profit_tp3 = _finite_number(scenario.get("net_profit_tp3_per_unit"))
    if net_profit_tp2 is None:
        net_profit_tp2 = _finite_number(scenario.get("net_profit_per_unit"))
    net_loss_per_unit = _finite_number(scenario.get("net_loss_per_unit"))
    expected_profit_tp1_pct = (net_profit_tp1 / entry * 100.0) if net_profit_tp1 is not None and entry > 0 else None
    expected_profit_tp2_pct = (net_profit_tp2 / entry * 100.0) if net_profit_tp2 is not None and entry > 0 else _finite_number(scenario.get("net_profit_on_notional_pct"))
    expected_profit_tp3_pct = (net_profit_tp3 / entry * 100.0) if net_profit_tp3 is not None and entry > 0 else None
    expected_loss_pct = (net_loss_per_unit / entry * 100.0) if net_loss_per_unit is not None and entry > 0 else None
    # Compact, actionable card: retain trade geometry, confirmation, MTF and context.
    def _brief(value, limit=90):
        if value is None:
            return "—"
        value = re.sub(r"\s+", " ", str(value)).strip()
        return value[:limit] if value else "—"

    # The minimum Net R/R gate is evaluated against TP2. Display TP2 first;
    # TP1 is shown separately so a low first-target ratio cannot be mistaken
    # for the approved scenario's overall TP2 risk/reward.
    rr_tp2 = _fmt(rr2) if _finite_number(rr2) is not None else "—"
    rr_tp1 = _fmt(rr1) if _finite_number(rr1) is not None else "—"
    net_profit_per_unit = _finite_number(scenario.get("net_profit_tp2_per_unit"))
    if net_profit_per_unit is None:
        net_profit_per_unit = _finite_number(scenario.get("net_profit_per_unit"))
    net_percent_text = f"{expected_profit_tp2_pct:+.3f}% цены" if expected_profit_tp2_pct is not None else "—"
    def _tf_direction(tf):
        value = str((mtf_frames.get(tf) or {}).get("direction") or "—").upper().replace(" BIAS", "")
        return _brief(value, 12)
    mtf_compact = " ".join(
        f"{tf}:{_tf_direction(tf)}"
        for tf in ("4h", "2h", "1h", "30m", "15m", "5m", "1d") if tf in mtf_frames
    ) or "—"
    mtf_main = " ".join(
        f"{tf}:{_tf_direction(tf)}"
        for tf in ("4h", "2h", "1h", "30m", "15m", "5m") if tf in mtf_frames
    ) or "—"
    group_labels = {"trend":"T", "momentum":"M", "volatility_location":"V/L",
                    "market_structure":"MS", "participation":"P"}
    group_compact = ", ".join(f"{group_labels.get(k,k[:5])}:{_brief(v,8)}" for k,v in family_map.items())
    context_bits = [f"OB {ob_status}"]
    for label, value in (("News", news.get("risk_level") or news.get("risk") or news.get("status")),
                         ("Chain", blockchain.get("status")), ("Whales", whales_context.get("status")),
                         ("Deriv", derivatives.get("status"))):
        if value:
            context_bits.append(f"{label} {_brief(value,18)}")
    daily = _brief((mtf_frames.get("1d") or {}).get("direction") or "—", 12)
    pullback_context = {}
    entry_basis = (
        scenario.get("entry_zone_basis")
        or scenario.get("entry_basis")
        or scenario.get("entry_source")
    )
    continuation = f"Сценарий: вероятное структурное продолжение {direction} после планового MTF отката к Entry Zone"
    lines = [
        f"🟣 {symbol} — ИТОГОВЫЙ СИГНАЛ",
        direction,
        f"Текущая цена: {_price(current_price)}",
        f"Основное направление: {direction}",
        f"Плановая точка входа: {_price(entry)}",
        f"MTF: {mtf_main}",
        f"Зона лимитного входа: {entry_zone}",
        *([structural_levels_line] if structural_levels_line else []),
        *([f"Основание зоны: {_brief(entry_basis, 140)}"] if entry_basis else []),
        continuation,
        f"SL: {_price(stop)} | TP1: {_price(tp1)} | TP2: {_price(tp2)} | TP3: {_price(tp3)}",
        f"Технические семейства: {confirmed_groups}/5",
        f"Согласованность: {confidence:.1f}/10",
        f"Net R/R (TP2): {rr_tp2}",
        "Отмена: подтверждённый структурный слом основного направления или достижение SL.",
    ]
    reversal_from = str(report.get("reversal_from_direction") or "").upper()
    if reversal_from in ("LONG", "SHORT"):
        lines.append(f"Закрой прежний {reversal_from} вручную; новый вход подтверждай отдельно.")
    lines.append(f"Scenario ID: {scenario_id}")
    lines.append("Все торговые действия выполняются вручную.")
    return "\n".join(lines), str(dedupe_key), None


def _signal_confirmation_markup(message: str) -> Optional[dict]:
    """First follow the scenario; only then reveal the actual-fill confirmation."""
    match = re.search(r"(?m)^Scenario ID: ([A-Za-z0-9_-]{1,48})$", str(message)) or re.search(r"(?m)^ID: ([A-Za-z0-9_-]{1,48})$", str(message))
    if not match:
        return None
    scenario_id = match.group(1)
    return {"inline_keyboard": [[{
        "text": "ОТСЛЕЖИВАТЬ СИГНАЛ",
        "callback_data": f"kryptoman:watch:{scenario_id}",
    }]]}


def send_signal(report: dict, *, dedupe_key: Optional[str] = None) -> dict:
    """Validate and synchronously send an approved signal with its entry button attached."""
    message, key, error = _build_signal_message(report, dedupe_key)
    if error:
        return error
    markup = _signal_confirmation_markup(message)
    if markup is None:
        return {"sent": False, "status": "INVALID_SCENARIO_ID",
                "reason": "Approved signal has no valid scenario ID for its entry button"}
    return send_message(message, dedupe_key=key, reply_markup=markup)


def get_notification_delivery_status(dedupe_key: str) -> dict:
    """Read durable queue status for restart recovery; never infer delivery from memory."""
    if not isinstance(dedupe_key, str) or not dedupe_key.strip():
        raise ValueError("dedupe_key must be a non-empty string")
    conn = _db()
    try:
        row = conn.execute("SELECT status,last_error,queue_id,reply_markup_json FROM notification_queue WHERE dedupe_key=?",
                           (dedupe_key.strip(),)).fetchone()
        if row is None:
            return {"found": False, "status": "NOT_FOUND"}
        return {"found": True, "status": str(row["status"]),
                "last_error": row["last_error"], "queue_id": int(row["queue_id"]),
                "has_reply_markup": bool(row["reply_markup_json"])}
    finally:
        conn.close()

def send_position_confirmation_button(scenario_id: str, symbol: Optional[str] = None,
                                       direction: Optional[str] = None) -> Future:
    """Send the existing entry keyboard with its instrument and side clearly identified."""
    if not isinstance(scenario_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,48}", scenario_id):
        future: Future = Future()
        future.set_result({"sent": False, "status": "INVALID_SCENARIO_ID"})
        return future
    normalized_symbol = str(symbol or "").strip().upper()
    normalized_direction = str(direction or "").strip().upper().replace(" BIAS", "")
    if normalized_symbol and not re.fullmatch(r"[A-Z0-9]{2,25}USDT", normalized_symbol):
        normalized_symbol = ""
    if normalized_direction not in ("LONG", "SHORT"):
        normalized_direction = ""
    identity = " | ".join(value for value in (normalized_symbol, normalized_direction) if value)
    identity_line = f"\nПозиция: {identity}" if identity else ""
    keyboard = {"inline_keyboard": [[{"text": ("ОТКРЫЛ СДЕЛКУ")[:64],
        "callback_data": f"kryptoman:enter:{scenario_id}"}]]}
    return send_message_async(
        f"Если ты вручную открыл позицию по сценарию {scenario_id}{identity_line}, подтверди вход:",
        dedupe_key=f"position-confirm-button:{scenario_id}", priority=84,
        reply_markup=keyboard)


def send_signal_async(report: dict, *, dedupe_key: Optional[str] = None, priority: int = 85) -> Future:
    """Validate MAIN's approved report and enqueue one message with its inline button."""
    message, key, error = _build_signal_message(report, dedupe_key)
    if error:
        print(
            "TELEGRAM SIGNAL REJECTED BEFORE QUEUE | "
            f"status={error.get('status', 'UNKNOWN')} | "
            f"reason={str(error.get('reason') or 'invalid approved-report contract')[:300]}"
        )
        future: Future = Future()
        future.set_result(error)
        return future
    markup = _signal_confirmation_markup(message)
    if markup is None:
        future = Future()
        future.set_result({"sent": False, "status": "INVALID_SCENARIO_ID",
                           "reason": "Approved signal has no valid scenario ID for its entry button"})
        return future
    # The signal text and the existing entry keyboard are one durable queue item.
    # This prevents orphaned follow-up button messages and preserves exact scenario identity.
    return send_message_async(message, dedupe_key=key, priority=priority,
                              reply_markup=markup)



# -------------------------- SCANNER / POSITION EVENT API --------------------------
_SCANNER_EVENT_PRIORITY = {
    "SIGNAL_NEW": 85, "PREPARED_ENTRY_ZONE": 72, "ENTRY_APPROACH": 60, "ENTRY_CONDITION_CONFIRMED": 78, "ENTRY_CONFIRMED": 80,
    "ENTRY_MISSED": 55, "SCENARIO_UPDATED": 50, "SCENARIO_CANCELLED": 75,
    "SCENARIO_EXPIRED": 45, "REVERSAL_WARNING": 90,
    "IMPORTANT_NEWS": 70, "TECHNICAL_WARNING": 55,
}
_POSITION_EVENT_PRIORITY = {
    "POSITION_OPENED": 85, "MONITORING_ACTIVE": 86, "POSITION_UPDATE": 45, "TP1_HIT": 75,
    "TP2_HIT": 85, "TP3_HIT": 95, "SL_WARNING": 100, "SL_HIT": 100,
    "EARLY_REVERSAL_WARNING": 93, "REVERSAL_WARNING": 98, "EXIT_WARNING": 95,
    "ENTRY_QUALITY_WARNING": 96,
    "PROFIT_MILESTONE": 88, "PROFIT_GIVEBACK_WARNING": 96, "MONITORING_UNAVAILABLE": 85,
    "EMERGENCY_RISK_WARNING": 100, "POSITION_CLOSED": 100,
}


def _event_identity(kind: str, payload: dict, entity_key: str, dedupe_key: Optional[str]) -> str:
    supplied = str(dedupe_key or payload.get("dedupe_key") or "").strip()
    if supplied:
        return supplied
    event_id = str(payload.get("event_id") or "").strip()
    revision = str(payload.get("revision") or payload.get("event_revision") or "").strip()
    occurred = str(payload.get("occurred_at") or payload.get("timestamp") or "").strip()
    discriminator = event_id or revision or occurred
    if not discriminator:
        raise ValueError("event_id, revision, occurred_at or explicit dedupe_key is required for durable event deduplication")
    return f"{kind.lower()}:{entity_key}:{discriminator}"


def _format_operational_event(domain: str, kind: str, payload: dict) -> str:
    symbol = str(payload.get("symbol") or "—").strip()[:40]
    entity = str(payload.get("scenario_id") if domain == "SCANNER" else payload.get("position_id") or "—").strip()[:100]
    direction = str(payload.get("direction") or "—").upper().strip()[:10]
    title = str(payload.get("title") or kind.replace("_", " ")).strip()[:160]
    if domain == "SCANNER" and kind == "PREPARED_ENTRY_ZONE":
        lines = ["🔎 PREPARED ENTRY ZONE", f"{symbol} · {direction}"]
        if entity and entity != "None":
            lines.append(f"Scenario ID: {entity}")
        impulse = str(payload.get("impulse_direction") or "—").upper()
        lines.append(f"Ожидаемый импульс 1m: {impulse}")
        target_low, target_high = payload.get("impulse_target_low"), payload.get("impulse_target_high")
        entry_low, entry_high = payload.get("entry_zone_low"), payload.get("entry_zone_high")
        if target_low is not None and target_high is not None:
            lines.append(f"Цель импульса: {str(target_low)[:24]}–{str(target_high)[:24]}")
        if entry_low is not None and entry_high is not None:
            lines.append(f"Зона ручного входа: {str(entry_low)[:24]}–{str(entry_high)[:24]}")
        invalidation = payload.get("invalidation_price")
        if invalidation is not None:
            lines.append(f"Отмена прогноза: {str(invalidation)[:32]}")
        ratio, fib_price = payload.get("fibonacci_selected_ratio"), payload.get("fibonacci_selected_price")
        if ratio is not None and fib_price is not None:
            ratio_text = f"{float(ratio):.3f}".rstrip("0").rstrip(".")
            lines.append(f"Fibonacci Confluence: {ratio_text} · {str(fib_price)[:24]}")
        extensions = payload.get("fibonacci_extension_context_levels")
        if isinstance(extensions, list) and extensions:
            extension_text = " / ".join(
                f"{str(item.get('ratio'))}: {str(item.get('price'))}"
                for item in extensions if isinstance(item, dict)
            )
            if extension_text:
                lines.append(f"Fibonacci Extension (контекст): {extension_text[:140]}")
        lines.append("Предварительная зона по структуре; это не подтверждение сделки. Торговые действия вручную.")
        return "\n".join(lines)
    if domain == "SCANNER" and kind in ("ENTRY_APPROACH", "ENTRY_CONDITION_CONFIRMED", "ENTRY_MISSED", "SCENARIO_EXPIRED"):
        identity = f"Scenario ID: {entity}" if entity and entity != "None" else "Scenario"
        short_lines = [f"🔎 {symbol} · {direction}"]
        if kind == "ENTRY_APPROACH":
            approach = str(payload.get("approach_status") or "IN_ZONE").upper()
            status_text = "Цена подошла к зоне входа." if approach == "APPROACHING" else "Цена вошла в зону входа."
            current, low, high, entry = (payload.get(k) for k in ("current_price", "entry_zone_low", "entry_zone_high", "entry_price"))
            price_zone = [status_text]
            if current is not None:
                price_zone.append(f"цена {str(current)[:32]}")
            if low is not None and high is not None:
                price_zone.append(f"зона {str(low)[:24]}–{str(high)[:24]}")
            elif entry is not None:
                price_zone.append(f"вход {str(entry)[:32]}")
            short_lines.append(" · ".join(price_zone))
            short_lines.extend([f"{identity} · ЭТО НЕ ПОДТВЕРЖДЁННЫЙ ВХОД. Сценарий аналитический; сделку открываешь вручную."])
        elif kind == "ENTRY_CONDITION_CONFIRMED":
            short_lines.extend([
                "Условие входа подтверждено на 1m: реакция в зоне, истощение отката и последующий направленный пробой.",
                identity,
                "Если открыл вручную — подтверди сделку на исходной карточке.",
            ])
        elif kind == "ENTRY_MISSED":
            short_lines.extend([
                "Цель TP1 пройдена до подтверждения входа. Поздний вход не рекомендуется.",
                f"{identity} · Не догоняй цену.",
            ])
        else:
            short_lines.extend([
                "Срок сценария истёк. Новый вход по этой карточке не рассматривай.",
                f"{identity} · Дождись нового сценария.",
            ])
        # The original signal card already contains the actionable price levels.
        # Lifecycle notices stay short and do not repeat volatile ticks or long conditions.
        return "\n".join(short_lines)
    if domain == "SYSTEM" and kind == "MARKET_EARLY_WARNING":
        stage = str(payload.get("stage") or "EARLY WARNING").upper()[:32]
        lines = ["⚠️ РАННЕЕ ДВИЖЕНИЕ РЫНКА", f"{symbol} · {direction}", f"Стадия: {stage}"]
        current = payload.get("current_price")
        if current is not None:
            lines.append(f"Цена: {str(current)[:32]}")
        details = payload.get("details")
        if details:
            lines.append(f"Событие: {re.sub(r'\s+', ' ', str(details)).strip()[:150]}")
        families = payload.get("families")
        if families:
            lines.append(f"Доказательства: {re.sub(r'\s+', ' ', str(families)).strip()[:100]}")
        lines.append("1m-предупреждение, не подтверждённый вход. Дождись основного сценария 5m/15m.")
        return "\n".join(lines)
    if domain == "POSITION MONITOR":
        if kind == "POSITION_CLOSED":
            lines = ["⚪ ПОЗИЦИЯ ЗАКРЫТА", f"{symbol} · {direction}"]
            if entity and entity != "None": lines.append(f"Position ID: {entity}")
            for key, label in (("exit_price", "Выход"), ("realized_pnl", "Результат"),
                               ("pnl_percent", "PnL"), ("reason", "Причина")):
                value = payload.get(key)
                if value is not None and str(value).strip():
                    lines.append(f"{label}: {str(value).strip()[:90]}")
            lines.append("Позиция закрыта пользователем/на бирже; мониторинг завершён.")
            return "\n".join(lines)

        event_titles = {
            "POSITION_OPENED": "🟢 ПОЗИЦИЯ ПОДТВЕРЖДЕНА",
            "MONITORING_ACTIVE": "🔴 МОНИТОРИНГ АКТИВЕН",
            "POSITION_UPDATE": "🔴 ОБНОВЛЕНИЕ ПОЗИЦИИ",
            "TP1_HIT": "🟢 ДОСТИГНУТ TP1", "TP2_HIT": "🟢 ДОСТИГНУТ TP2",
            "TP3_HIT": "🟢 ДОСТИГНУТ TP3", "SL_WARNING": "🟠 ПРЕДУПРЕЖДЕНИЕ ПО SL",
            "SL_HIT": "🔴 ЦЕНА ДОСТИГЛА УРОВНЯ STOP LOSS",
            "EMERGENCY_RISK_WARNING": "🚨 ЭКСТРЕННОЕ ПРЕДУПРЕЖДЕНИЕ РИСКА",
            "EARLY_REVERSAL_WARNING": "⚠️ РАННИЕ ПРИЗНАКИ РАЗВОРОТА",
            "REVERSAL_WARNING": "🔴 ПОДТВЕРЖДЁННЫЙ РАЗВОРОТ ПРОТИВ ПОЗИЦИИ",
            "EXIT_WARNING": "⚠️ РЕКОМЕНДАЦИЯ ПЕРЕОЦЕНКИ ВЫХОДА",
            "ENTRY_QUALITY_WARNING": "⚠️ ФАКТИЧЕСКИЙ ВХОД ОТЛИЧАЕТСЯ ОТ СЦЕНАРИЯ",
            "PROFIT_MILESTONE": "ℹ️ ПРОМЕЖУТОЧНЫЙ УРОВЕНЬ PNL — ЭТО НЕ TP1",
            "PROFIT_GIVEBACK_WARNING": "🟠 ОТДАЧА НАКОПЛЕННОЙ ПРИБЫЛИ",
            "MONITORING_UNAVAILABLE": "⚠️ МОНИТОРИНГ ВРЕМЕННО НЕДОСТУПЕН",
        }
        lines = [event_titles.get(kind, "🔴 МОНИТОРИНГ ПОЗИЦИИ"),
                 "🔴 ОТСЛЕЖИВАНИЕ АКТИВНО", f"{symbol} · {direction}"]
        if entity and entity != "None": lines.append(f"Position ID: {entity}")
        entry_value, current_value = payload.get("entry_price"), payload.get("current_price")
        if entry_value is not None or current_value is not None:
            lines.append("Вход: " + (str(entry_value)[:28] if entry_value is not None else "—")
                         + " | Сейчас: " + (str(current_value)[:28] if current_value is not None else "—"))
        if kind in ("TP1_HIT", "TP2_HIT", "TP3_HIT") and payload.get("price_basis") == "LAST_PRICE":
            lines.append("TP проверен по последней сделке (Last Price), не по Mark Price.")
        sl_value = payload.get("stop_loss")
        tp_values = [payload.get(k) for k in ("take_profit_1", "take_profit_2", "take_profit_3")]
        if sl_value is not None or any(v is not None for v in tp_values):
            lines.append("SL: " + (str(sl_value)[:24] if sl_value is not None else "—")
                         + " | TP: " + " / ".join(str(v)[:20] if v is not None else "—" for v in tp_values))
        pnl = payload.get("unrealized_pnl_pct")
        if pnl is None: pnl = payload.get("pnl_percent")
        r_value, realized = payload.get("r_multiple"), payload.get("realized_pnl")
        pnl_bits = []
        if pnl is not None: pnl_bits.append(f"PnL {str(pnl)[:24]}%")
        if r_value is not None: pnl_bits.append(f"R {str(r_value)[:16]}")
        if realized is not None: pnl_bits.append(f"Реализовано {str(realized)[:24]}")
        if pnl_bits: lines.append(" | ".join(pnl_bits))
        detail = payload.get("reason") or payload.get("details") or payload.get("title")
        if detail: lines.append(f"Событие: {re.sub(r'\s+', ' ', str(detail)).strip()[:100]}")
        if kind == "SL_HIT":
            lines.append("ВАЖНО: публичная mark price достигла/пересекла уровень SL. Это НЕ подтверждает исполнение биржевого стоп-ордера; проверь фактический статус позиции и ордера на Bybit.")
        lines.append("Кнопка ниже завершает только отслеживание, не закрывает сделку на бирже.")
        return "\n".join(lines)

    if domain == "SCANNER":
        event_titles = {
            "SIGNAL_NEW":"🟣 НОВЫЙ СЦЕНАРИЙ", "ENTRY_APPROACH":"🟡 ЦЕНА У ЗОНЫ ВХОДА",
            "ENTRY_CONDITION_CONFIRMED":"🟢 УСЛОВИЕ ВХОДА ПОДТВЕРЖДЕНО",
            "ENTRY_CONFIRMED":"🟢 УСЛОВИЕ ВХОДА ПОДТВЕРЖДЕНО",
            "ENTRY_MISSED":"⚪ ВХОД ПРОПУЩЕН", "SCENARIO_UPDATED":"🔄 СЦЕНАРИЙ ОБНОВЛЁН",
            "SCENARIO_CANCELLED":"⛔ СЦЕНАРИЙ ОТМЕНЁН", "SCENARIO_EXPIRED":"⌛ СЦЕНАРИЙ ИСТЁК",
            "REVERSAL_WARNING":"⚠️ РИСК РАЗВОРОТА", "IMPORTANT_NEWS":"📰 ВАЖНАЯ НОВОСТЬ",
            "TECHNICAL_WARNING":"⚠️ ТЕХНИЧЕСКОЕ ПРЕДУПРЕЖДЕНИЕ",
        }
        lines = [event_titles.get(kind,"🔎 ОБНОВЛЕНИЕ СЦЕНАРИЯ"), f"{symbol} · {direction}"]
        if entity and entity != "None": lines.append(f"Scenario ID: {entity}")
        current, low, high, entry = (payload.get(k) for k in ("current_price","entry_zone_low","entry_zone_high","entry_price"))
        if current is not None: lines.append(f"Цена: {str(current)[:32]}")
        if low is not None and high is not None: lines.append(f"Зона входа: {str(low)[:24]}–{str(high)[:24]}")
        elif entry is not None: lines.append(f"Вход: {str(entry)[:32]}")
        sl = payload.get("stop_loss")
        tps = [payload.get(k) for k in ("take_profit_1","take_profit_2","take_profit_3")]
        if sl is not None or any(v is not None for v in tps):
            lines.append("SL: " + (str(sl)[:24] if sl is not None else "—") + " | TP: " +
                         " / ".join(str(v)[:20] if v is not None else "—" for v in tps))
        rr_value = payload.get("reward_to_risk")
        if rr_value is not None: lines.append(f"Net RR: {str(rr_value)[:24]}")
        detail = payload.get("entry_confirmation_state") or payload.get("details") or payload.get("reason") or payload.get("title")
        if detail: lines.append(f"Условие: {re.sub(r'\s+', ' ', str(detail)).strip()[:130]}")
        invalidation = payload.get("invalidation_condition")
        if invalidation: lines.append(f"Отмена: {re.sub(r'\s+', ' ', str(invalidation)).strip()[:100]}")
        if kind == "SCENARIO_CANCELLED":
            cancel_reason = str(payload.get("reason") or "UNSPECIFIED")[:90]
            lines.append(f"Сценарий CANCELLED: {cancel_reason}")
        if kind in ("ENTRY_CONDITION_CONFIRMED","ENTRY_CONFIRMED"):
            lines.append("Это не подтверждает открытие сделки. Если вход выполнен вручную — подтверди его на исходной карточке.")
        else:
            lines.append("Сценарий аналитический; сделку открываешь вручную.")
        return "\n".join(lines)

    lines = [f"KRYPTOMAN AI — {domain}"]
    if domain == "POSITION MONITOR":
        if kind == "POSITION_CLOSED":
            lines.extend(["⚪ ПОЗИЦИЯ ЗАКРЫТА", f"{title}"])
        else:
            lines.extend(["🔴 МОНИТОРИНГ АКТИВЕН", f"{title}"])
    else:
        lines.extend(["🟣 СЦЕНАРИЙ ОТСЛЕЖИВАЕТСЯ", f"{title}"])
    if domain == "SCANNER" and kind == "ENTRY_APPROACH":
        approach_status = str(payload.get("approach_status") or "IN_ZONE").upper()
        lines.append("Цена приближается к Entry Zone." if approach_status == "APPROACHING" else "Цена вошла в Entry Zone.")
    elif domain == "SCANNER" and kind == "ENTRY_CONDITION_CONFIRMED":
        lines.append("Условие входа подтверждено на 1m после ретеста зоны и отдельной свечи истощения/реакции. Это аналитическое подтверждение, не команда на открытие сделки.")
        lines.append("Это НЕ подтверждает открытие сделки. Если ты уже открыл её вручную, нажми «ОТКРЫЛ СДЕЛКУ» на исходной карточке.")
    lines.extend([f"Instrument: {symbol}", f"Direction: {direction}"])
    if entity and entity != "None":
        lines.append(f"{'Scenario' if domain == 'SCANNER' else 'Position'} ID: {entity}")
    fields = (
        ("current_price", "Current price"), ("entry_price", "Entry"),
        ("entry_zone_low", "Entry zone low"), ("entry_zone_high", "Entry zone high"),
        ("entry_confirmation", "Entry confirmation"),
        ("entry_confirmation_state", "Entry condition state"),
        ("entry_condition_confirmed_price", "Entry condition confirmed price"),
        ("invalidation_condition", "Invalidation"),
        ("stop_loss", "Stop Loss"), ("take_profit", "Take Profit"),
        ("take_profit_1", "TP1"), ("take_profit_2", "TP2"), ("take_profit_3", "TP3"),
        ("exit_price", "Exit price"), ("liquidation_price", "Liquidation price"),
        ("reward_to_risk", "Net R/R"), ("pnl", "PnL"), ("pnl_percent", "PnL %"),
        ("unrealized_pnl_pct_gross", "Gross PnL %"),
        ("unrealized_pnl_pct", "Net PnL estimate %"),
        ("pnl_cost_estimate_pct", "Estimated fees/slippage %"),
        ("pnl_estimate_excludes_funding", "Funding excluded from live PnL estimate"),
        ("realized_pnl", "Realized PnL"), ("unrealized_pnl", "Unrealized PnL"),
        ("roe", "ROE"), ("peak_r_multiple", "Peak R"), ("r_multiple", "Current R"),
        ("peak_favorable_price", "Max favorable price"),
        ("peak_price_move_pct", "Peak favorable move %"),
        ("profit_giveback_r", "Profit giveback R"),
        ("status", "Status"), ("reason", "Reason"), ("details", "Details"),
    )
    for key, label in fields:
        value = payload.get(key)
        if value is not None and str(value).strip():
            text_value = str(value).strip().replace("\x00", "")[:500]
            lines.append(f"{label}: {text_value}")
    stamp = str(payload.get("occurred_at") or payload.get("timestamp") or _utc())
    lines.append(f"Time: {stamp[:80]}")
    if domain == "SCANNER":
        lines.append("Analysis only. A signal is not an opened position; execute manually.")
    else:
        lines.append("Position event for a user-confirmed position. No exchange order was placed.")
    return "\n".join(lines)


def send_scanner_event(event_type: str, payload: dict, *, dedupe_key: Optional[str] = None,
                       asynchronous: bool = True) -> dict | Future:
    """Telegram gateway: only a final, fully approved LONG/SHORT signal card is deliverable."""
    kind = str(event_type or "").upper().strip()
    if kind not in _SCANNER_EVENT_PRIORITY:
        return {"sent": False, "status": "UNSUPPORTED_EVENT", "event_type": kind}
    if not isinstance(payload, dict):
        return {"sent": False, "status": "INVALID_EVENT", "reason": "payload must be a dict"}
    # Entry-zone proximity/arrival notices are disabled by the current policy.
    # Lifecycle tracking remains internal; only SIGNAL_NEW reaches the scanner sender.
    if kind == "ENTRY_APPROACH":
        return {"sent": False, "status": "SUPPRESSED_INTERNAL_SCANNER_LIFECYCLE",
                "event_type": kind}
    if kind != "SIGNAL_NEW":
        return {"sent": False, "status": "SUPPRESSED_INTERNAL_SCANNER_LIFECYCLE", "event_type": kind}
    report = payload.get("report", payload)
    return send_signal_async(report, dedupe_key=dedupe_key, priority=_SCANNER_EVENT_PRIORITY[kind]) if asynchronous else send_signal(report, dedupe_key=dedupe_key)

def send_position_event(event_type: str, payload: dict, *, dedupe_key: Optional[str] = None,
                        asynchronous: bool = True) -> dict | Future:
    """Publish events only for positions explicitly confirmed by the user."""
    kind = str(event_type or "").upper().strip()
    if kind not in _POSITION_EVENT_PRIORITY:
        return {"sent": False, "status": "UNSUPPORTED_EVENT", "event_type": kind}
    if not isinstance(payload, dict):
        return {"sent": False, "status": "INVALID_EVENT", "reason": "payload must be a dict"}
    if payload.get("user_confirmed_open") is not True and payload.get("position_confirmed") is not True:
        return {"sent": False, "status": "POSITION_NOT_CONFIRMED", "reason": "Position events require explicit user_confirmed_open=True or position_confirmed=True"}
    # Defense in depth: no early/developing/unclear/cancelled reversal notice
    # may reach Telegram. Require MAIN's full post-entry MTF confirmation.
    if kind in {"EARLY_REVERSAL_WARNING", "EXIT_WARNING"}:
        return {"sent": False, "status": "SUPPRESSED_UNCONFIRMED_POSITION_REVERSAL",
                "event_type": kind}
    if kind == "REVERSAL_WARNING":
        assessment = payload.get("technical_assessment")
        if (str(payload.get("reversal_stage") or "").upper() != "CONFIRMED"
                or not isinstance(assessment, dict)
                or assessment.get("state") != "OPPOSITE_CONFIRMED"
                or assessment.get("post_entry_confirmation_ready") is not True):
            return {"sent": False, "status": "SUPPRESSED_UNCONFIRMED_POSITION_REVERSAL",
                    "event_type": kind}
    position_id = str(payload.get("position_id") or "").strip()
    symbol = str(payload.get("symbol") or "").strip().upper()
    if not position_id or not re.fullmatch(r"[A-Z0-9]{2,25}USDT", symbol):
        return {"sent": False, "status": "INVALID_EVENT", "reason": "position_id and valid Bybit USDT perpetual symbol are required"}
    try:
        key = _event_identity(kind, payload, position_id, dedupe_key)
    except ValueError as exc:
        return {"sent": False, "status": "INVALID_EVENT", "reason": str(exc)}
    message = _format_operational_event("POSITION MONITOR", kind, payload)
    reply_markup = None
    # Keep the stop control on every live-position notification, not only the
    # startup panel: the user can end tracking from whichever card is visible.
    if kind != "POSITION_CLOSED" and re.fullmatch(r"POS-[A-Za-z0-9_-]{1,36}", position_id):
        reply_markup = {"inline_keyboard": [[{
            "text": "🔴 ЗАВЕРШИТЬ ОТСЛЕЖИВАНИЕ",
            "callback_data": f"kryptoman:monitor_stop:{position_id}",
        }]]}
    if asynchronous:
        return send_message_async(message, dedupe_key=key, priority=_POSITION_EVENT_PRIORITY[kind], reply_markup=reply_markup)
    return send_message(message, dedupe_key=key, reply_markup=reply_markup)


def send_system_event(event_type: str, payload: dict, *, dedupe_key: Optional[str] = None,
                      asynchronous: bool = True) -> dict | Future:
    """Publish service-health/important operational warnings with durable dedupe."""
    kind = str(event_type or "SYSTEM_WARNING").upper().strip()
    if kind == "MARKET_EARLY_WARNING":
        return {"sent": False, "status": "SUPPRESSED_NON_ACTIONABLE_EARLY_OBSERVATION",
                "event_type": kind}
    if kind not in {"SYSTEM_WARNING", "SYSTEM_ERROR", "DATA_SOURCE_WARNING",
                    "RECOVERY_NOTICE", "MARKET_EARLY_WARNING"}:
        return {"sent": False, "status": "UNSUPPORTED_EVENT", "event_type": kind}
    if not isinstance(payload, dict):
        return {"sent": False, "status": "INVALID_EVENT", "reason": "payload must be a dict"}
    entity = str(payload.get("component") or "KRYPTOMAN").strip()[:80]
    try:
        key = _event_identity(kind, payload, entity, dedupe_key)
    except ValueError as exc:
        return {"sent": False, "status": "INVALID_EVENT", "reason": str(exc)}
    message = _format_operational_event("SYSTEM", kind, {**payload, "symbol": payload.get("symbol", entity)})
    priority = 90 if kind == "SYSTEM_ERROR" else 82 if kind == "MARKET_EARLY_WARNING" else 65
    if asynchronous:
        return send_message_async(message, dedupe_key=key, priority=priority)
    return send_message(message, dedupe_key=key)

def retry_failed_notification(dedupe_key: str) -> dict:
    """Manually requeue a terminal FAILED notification after operator review.

    UNKNOWN deliveries are deliberately excluded: Telegram may already have
    accepted them, so blind resend could create a duplicate.
    """
    key = str(dedupe_key or "").strip()
    if not key:
        return {"updated": False, "status": "INVALID_KEY"}
    conn = _db()
    try:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT queue_id,status FROM notification_queue WHERE dedupe_key=?", (key,)).fetchone()
        if not row:
            conn.rollback(); return {"updated": False, "status": "NOT_FOUND"}
        if row["status"] != "FAILED":
            conn.rollback(); return {"updated": False, "status": "NOT_FAILED", "current_status": row["status"]}
        # Preserve previously SENT parts and retry only unsent parts.
        conn.execute("UPDATE deliveries SET status='PARTIAL',owner_token=NULL,lease_until=0,error=NULL,updated_at=? WHERE dedupe_key=? AND status='FAILED'", (_utc(), key))
        conn.execute("UPDATE notification_queue SET status='QUEUED',attempts=0,last_error=NULL,next_attempt_at=0,owner_token=NULL,lease_until=0,updated_at=? WHERE queue_id=?", (_utc(), row["queue_id"]))
        conn.execute("INSERT INTO gateway_audit(action,dedupe_key,old_status,new_status,actor,reason,created_at) VALUES(?,?,?,?,?,?,?)", ("RETRY_FAILED", key, "FAILED", "QUEUED", "local_operator", "manual retry request", _utc()))
        conn.commit()
        _QUEUE_WAKE.set()
        return {"updated": True, "status": "QUEUED", "queue_id": row["queue_id"]}
    except Exception:
        conn.rollback(); raise
    finally:
        conn.close()


def resolve_unknown_notification(dedupe_key: str, *, delivered: bool, part_no: Optional[int] = None, actor: str = "local_operator", reason: str = "manual reconciliation") -> dict:
    """Resolve only UNKNOWN parts; remaining PENDING parts stay eligible for delivery.

    delivered=True confirms the ambiguous part was received. delivered=False explicitly
    authorizes retrying that part. Other parts are never marked delivered implicitly.
    """
    key = str(dedupe_key or "").strip()
    if not key or not isinstance(delivered, bool) or (part_no is not None and (isinstance(part_no, bool) or not isinstance(part_no, int) or part_no < 0)):
        return {"updated": False, "status": "INVALID_ARGUMENT"}
    conn = _db()
    try:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT queue_id,status FROM notification_queue WHERE dedupe_key=?", (key,)).fetchone()
        delivery = conn.execute("SELECT status FROM deliveries WHERE dedupe_key=?", (key,)).fetchone()
        if (not row or row["status"] not in ("UNKNOWN", "QUEUED") or not delivery
                or delivery["status"] not in ("UNKNOWN", "PARTIAL")):
            conn.rollback(); return {"updated": False, "status": "NOT_UNKNOWN"}
        unknown_rows = conn.execute("SELECT part_no FROM delivery_parts WHERE dedupe_key=? AND status='UNKNOWN' ORDER BY part_no", (key,)).fetchall()
        if not unknown_rows:
            conn.rollback(); return {"updated": False, "status": "NO_UNKNOWN_PART"}
        if part_no is None:
            if len(unknown_rows) != 1:
                conn.rollback(); return {"updated": False, "status": "PART_NO_REQUIRED", "unknown_parts": [int(r[0]) for r in unknown_rows]}
            target_part = int(unknown_rows[0][0])
        else:
            target_part = part_no
            if target_part not in {int(r[0]) for r in unknown_rows}:
                conn.rollback(); return {"updated": False, "status": "PART_NOT_UNKNOWN", "part_no": target_part}
        now = _utc()
        part_status = "SENT" if delivered else "PENDING"
        conn.execute("UPDATE delivery_parts SET status=?,updated_at=?,error=NULL WHERE dedupe_key=? AND part_no=? AND status='UNKNOWN'", (part_status, now, key, target_part))
        conn.execute("INSERT INTO gateway_audit(action,dedupe_key,part_no,old_status,new_status,actor,reason,created_at) VALUES(?,?,?,?,?,?,?,?)", ("RESOLVE_UNKNOWN", key, target_part, "UNKNOWN", part_status, str(actor)[:128], str(reason)[:1000], now))
        remaining = int(conn.execute("SELECT COUNT(*) FROM delivery_parts WHERE dedupe_key=? AND status!='SENT'", (key,)).fetchone()[0])
        unknown_remaining = int(conn.execute("SELECT COUNT(*) FROM delivery_parts WHERE dedupe_key=? AND status='UNKNOWN'", (key,)).fetchone()[0])
        if remaining == 0:
            conn.execute("UPDATE deliveries SET status='SENT',updated_at=?,owner_token=NULL,lease_until=0,error=NULL WHERE dedupe_key=?", (now, key))
            conn.execute("UPDATE notification_queue SET status='SENT',updated_at=?,owner_token=NULL,lease_until=0,last_error=NULL WHERE queue_id=?", (now, row["queue_id"]))
            final = "SENT"
        elif unknown_remaining:
            # Keep the job quarantined until every ambiguous part is explicitly reconciled.
            conn.execute("UPDATE deliveries SET status='UNKNOWN',updated_at=?,owner_token=NULL,lease_until=0,error='Additional parts require reconciliation' WHERE dedupe_key=?", (now, key))
            conn.execute("UPDATE notification_queue SET status='UNKNOWN',updated_at=?,owner_token=NULL,lease_until=0,last_error='Additional parts require reconciliation' WHERE queue_id=?", (now, row["queue_id"]))
            final = "UNKNOWN"
        else:
            conn.execute("UPDATE deliveries SET status='PARTIAL',updated_at=?,owner_token=NULL,lease_until=0,error=NULL WHERE dedupe_key=?", (now, key))
            conn.execute("UPDATE notification_queue SET status='QUEUED',attempts=0,updated_at=?,owner_token=NULL,lease_until=0,next_attempt_at=0,last_error=NULL WHERE queue_id=?", (now, row["queue_id"]))
            final = "QUEUED"
        conn.commit()
        if final == "QUEUED": _QUEUE_WAKE.set()
        return {"updated": True, "status": final, "queue_id": row["queue_id"], "part_no": target_part, "part_status": part_status, "manual_confirmation": True, "remaining_parts": int(remaining), "unknown_parts_remaining": unknown_remaining}
    except Exception:
        conn.rollback(); raise
    finally:
        conn.close()

def get_notification_status(dedupe_key: str) -> dict:
    """Read durable queue and per-part delivery state for a notification."""
    key = str(dedupe_key or "").strip()
    if not key:
        return {"found": False, "status": "INVALID_KEY"}
    conn = _db()
    try:
        q = conn.execute("SELECT queue_id,status,attempts,created_at,updated_at,next_attempt_at,last_error,lease_until FROM notification_queue WHERE dedupe_key=?", (key,)).fetchone()
        d = conn.execute("SELECT status,parts_total,error,lease_until FROM deliveries WHERE dedupe_key=?", (key,)).fetchone()
        parts = conn.execute("SELECT part_no,status,error,updated_at FROM delivery_parts WHERE dedupe_key=? ORDER BY part_no", (key,)).fetchall()
        if q is None and d is None:
            return {"found": False, "status": "NOT_FOUND"}
        return {"found": True, "dedupe_key": key, "queue": dict(q) if q else None,
                "delivery": dict(d) if d else None, "parts": [dict(r) for r in parts]}
    finally:
        conn.close()


def get_status() -> dict:
    return {"module": "KRYPTOMAN TELEGRAM", "version": VERSION,
        "configured": is_configured(), "token_present": bool(_TOKEN),
        "chat_id_present": bool(_CHAT_ID), "polling_enabled": _POLLING_ENABLED, "polling": bool(_POLL_THREAD and _POLL_THREAD.is_alive()),
        "state_db": str(_DB_PATH), "allowed_user_count": len(_ALLOWED_USER_IDS), "timestamp": _utc()}


def _authorized_update(message: dict, chat_id: str) -> bool:
    if not _CHAT_ID or chat_id != _CHAT_ID:
        return False
    sender = message.get("from") if isinstance(message.get("from"), dict) else {}
    sender_id = str(sender.get("id", ""))
    chat = message.get("chat") if isinstance(message.get("chat"), dict) else {}
    chat_type = str(chat.get("type", ""))
    # KRYPTOMAN is a private owner bot: an allow-listed user is still denied
    # when the update originates from a group, supergroup, or channel.
    if chat_type != "private":
        return False
    if _ALLOWED_USER_IDS:
        return sender_id in _ALLOWED_USER_IDS
    return sender_id == _CHAT_ID


def _queue_put_owned(message: str, dedupe_key: str, poll_owner: str, update_id: int,
                     *, claim_token: Optional[str] = None,
                     disable_notification: bool = False) -> dict:
    """Fence command-reply enqueue against lease takeover in the same SQLite transaction.

    BEGIN IMMEDIATE serializes this ownership check with competing lease changes.
    Once this transaction commits, a later lease takeover cannot retroactively
    authorize an older handler to enqueue another reply.
    """
    if not isinstance(message, str) or not message.strip():
        raise ValueError("message must be a non-empty string")
    if not dedupe_key:
        raise ValueError("persistent asynchronous delivery requires dedupe_key")
    digest = hashlib.sha256(message.encode("utf-8")).hexdigest()
    conn = _db()
    try:
        conn.execute("BEGIN IMMEDIATE")
        if not _owns_live_lease(conn, "telegram_poll_owner", poll_owner):
            conn.rollback()
            return {"queued": False, "status": "OWNERSHIP_LOST"}
        inbox = conn.execute("SELECT status,claim_owner,claim_until FROM inbound_updates WHERE update_id=?", (update_id,)).fetchone()
        if (not inbox or inbox["status"] != "PROCESSING" or not claim_token
                or inbox["claim_owner"] != claim_token or float(inbox["claim_until"] or 0) <= time.time()):
            conn.rollback()
            return {"queued": False, "status": "UPDATE_NOT_OWNED"}
        row = conn.execute("SELECT message_hash,status,queue_id FROM notification_queue WHERE dedupe_key=?", (dedupe_key,)).fetchone()
        if row:
            if row["message_hash"] != digest:
                conn.rollback()
                return {"queued": False, "status": "KEY_CONFLICT"}
            conn.commit()
            return {"queued": row["status"] not in ("SENT", "UNKNOWN", "FAILED"),
                    "status": row["status"], "queue_id": row["queue_id"], "existing": True}
        active = conn.execute("SELECT COUNT(*) FROM notification_queue WHERE status IN ('QUEUED','PROCESSING')").fetchone()[0]
        if active >= _ASYNC_CAPACITY:
            conn.rollback()
            return {"queued": False, "status": "QUEUE_FULL", "capacity": _ASYNC_CAPACITY}
        now = _utc()
        cur = conn.execute("INSERT INTO notification_queue(dedupe_key,message,message_hash,status,created_at,updated_at,disable_notification) VALUES(?,?,?,'QUEUED',?,?,?)",
                           (dedupe_key, message, digest, now, now, int(bool(disable_notification))))
        conn.commit()
        return {"queued": True, "status": "QUEUED", "queue_id": cur.lastrowid, "existing": False}
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _reply(chat_id: str, message: str, *, dedupe_key: Optional[str] = None,
           poll_owner: Optional[str] = None, update_id: Optional[int] = None,
           claim_token: Optional[str] = None) -> dict:
    """Durably enqueue replies; inbound command replies are fenced atomically."""
    if str(chat_id) != _CHAT_ID:
        return {"sent": False, "status": "UNAUTHORIZED"}
    if not dedupe_key:
        dedupe_key = "telegram-command-reply:" + hashlib.sha256(message.encode("utf-8")).hexdigest()
    if poll_owner is not None and update_id is not None:
        queued = _queue_put_owned(message, dedupe_key, poll_owner, update_id, claim_token=claim_token)
    else:
        queued = _queue_put(message, dedupe_key)
    if queued.get("queued"):
        worker = start_delivery_worker()
        if not worker.get("started"):
            return {**queued, "sent": False, "status": "QUEUED_WORKER_UNAVAILABLE",
                    "worker_error": worker.get("reason", "worker did not start")}
        _QUEUE_WAKE.set()
        return {**queued, "sent": False, "status": "QUEUED_FOR_DELIVERY"}
    return queued


def _renew_inbound_claim(poll_owner: str, update_id: int, claim_token: str,
                         ttl: Optional[float] = None) -> bool:
    """Atomically renew both polling lease and inbox claim, or renew neither."""
    claim_seconds = max(300.0, float(ttl if ttl is not None else _IN_PROGRESS_TTL))
    poll_seconds = 90.0
    conn = _db()
    try:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT value FROM metadata WHERE key='telegram_poll_owner'").fetchone()
        record = _lock_record(row[0]) if row else {}
        now = time.time()
        if record.get("owner") != poll_owner or record.get("until", 0) <= now:
            conn.rollback()
            return False
        changed = conn.execute(
            "UPDATE inbound_updates SET claim_until=?,updated_at=? "
            "WHERE update_id=? AND status='PROCESSING' AND claim_owner=? AND claim_until>?",
            (now + claim_seconds, _utc(), update_id, claim_token, now)
        ).rowcount
        if changed != 1:
            conn.rollback()
            return False
        conn.execute(
            "UPDATE metadata SET value=? WHERE key='telegram_poll_owner'",
            (json.dumps({"owner": poll_owner, "until": now + poll_seconds}),)
        )
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def _start_claim_heartbeat(poll_owner: str, update_id: int, claim_token: str,
                           interval: float = 30.0):
    """Keep both polling lease and command claim alive; stop immediately on lost ownership."""
    stop = threading.Event()
    state = {"owned": True}
    cadence = max(0.02, min(60.0, float(interval)))
    def run() -> None:
        if _SELFTEST_ACTIVE:
            _SELFTEST_INTERNAL.allowed = True
        while not stop.wait(cadence):
            try:
                if not _renew_inbound_claim(poll_owner, update_id, claim_token):
                    state["owned"] = False
                    return
            except Exception:
                state["owned"] = False
                return
    thread = threading.Thread(target=run, name="telegram-inbox-claim-heartbeat", daemon=True)
    thread.start()
    return stop, thread, state


def _reply_is_durably_accepted(result: Any) -> bool:
    return isinstance(result, dict) and (
        result.get("queued") is True or result.get("sent") is True or
        result.get("status") in ("QUEUED_FOR_DELIVERY", "ALREADY_SENT", "SENT")
    )

def _parse_user_entry_price(value: str) -> Optional[float]:
    """Accept a plain positive decimal; a single comma may be used as decimal separator."""
    raw = str(value).strip().replace(" ", "")
    if raw.count(",") == 1 and "." not in raw:
        raw = raw.replace(",", ".")
    if not re.fullmatch(r"(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?", raw):
        return None
    return _finite_number(raw)

def _answer_callback(callback_id: str, text: str = "") -> None:
    try:
        _api("answerCallbackQuery", {"callback_query_id": callback_id, "text": text[:180], "show_alert": "false"})
    except Exception as exc:
        print(f"TELEGRAM callback acknowledgement warning: {type(exc).__name__}: {exc}")

def _authorized_sender(chat_id: str, sender: dict, chat: dict) -> bool:
    sender_id = str(sender.get("id", ""))
    if not _CHAT_ID or chat_id != _CHAT_ID:
        return False
    # Apply the private-chat restriction before the optional user allow-list.
    if str(chat.get("type", "")) != "private":
        return False
    if _ALLOWED_USER_IDS:
        return sender_id in _ALLOWED_USER_IDS
    return sender_id == _CHAT_ID

def _handle_update(update: dict, *, poll_owner: Optional[str] = None,
                   claim_token: Optional[str] = None) -> bool:
    if not isinstance(update, dict):
        return True
    update_id = update.get("update_id")
    valid_update_id = update_id if isinstance(update_id, int) and not isinstance(update_id, bool) else None
    reply_key = f"telegram-update:{valid_update_id}" if valid_update_id is not None else None
    reply_fence = {"poll_owner": poll_owner, "update_id": valid_update_id, "claim_token": claim_token} if poll_owner is not None and valid_update_id is not None else {}
    callback = update.get("callback_query")
    if isinstance(callback, dict):
        callback_id = str(callback.get("id", ""))
        sender = callback.get("from") if isinstance(callback.get("from"), dict) else {}
        message = callback.get("message") if isinstance(callback.get("message"), dict) else {}
        chat = message.get("chat") if isinstance(message.get("chat"), dict) else {}
        chat_id, user_id = str(chat.get("id", "")), str(sender.get("id", ""))
        data = str(callback.get("data", ""))
        if not _authorized_sender(chat_id, sender, chat):
            _answer_callback(callback_id, "Нет доступа")
            return True
        watch_match = re.fullmatch(r"kryptoman:watch:([A-Za-z0-9_-]{1,48})", data)
        if watch_match:
            scenario_id = watch_match.group(1)
            message_id = message.get("message_id")
            if not isinstance(message_id, int) or isinstance(message_id, bool):
                _answer_callback(callback_id, "Не удалось обновить карточку сигнала")
                return True
            next_markup = {"inline_keyboard": [[{
                "text": "ОТКРЫЛ СДЕЛКУ",
                "callback_data": f"kryptoman:enter:{scenario_id}",
            }]]}
            try:
                _api("editMessageReplyMarkup", {
                    "chat_id": chat_id, "message_id": message_id,
                    "reply_markup": json.dumps(next_markup, separators=(",", ":")),
                })
                _answer_callback(callback_id, "Сигнал отслеживается. После реального входа нажми «ОТКРЫЛ СДЕЛКУ».")
                return True
            except Exception as watch_exc:
                print(f"TELEGRAM watch-button update warning: {type(watch_exc).__name__}: {watch_exc}")
                fallback = send_message_async(
                    f"🔎 СИГНАЛ ОТСЛЕЖИВАЕТСЯ\nScenario ID: {scenario_id}\nПосле фактического ручного входа подтверди сделку:",
                    dedupe_key=f"scenario-watch-ack:{scenario_id}:{user_id}",
                    priority=82, reply_markup=next_markup,
                )
                _answer_callback(callback_id, "Карточка не обновилась; отправляю кнопку подтверждения отдельно")
                try:
                    result = fallback.result(timeout=_TIMEOUT + 5.0)
                    return bool(isinstance(result, dict) and (result.get("queued") or result.get("sent") or result.get("status") in ("QUEUED", "QUEUED_FOR_DELIVERY", "SENT")))
                except Exception:
                    return False
        stop_match = re.fullmatch(r"kryptoman:monitor_stop:(POS-[A-Za-z0-9_-]{1,36})", data)
        if stop_match:
            if _POSITION_MONITOR_STOP_HANDLER is None:
                _answer_callback(callback_id, "Остановка мониторинга временно недоступна")
                return True
            position_id = stop_match.group(1)
            try:
                stopped = _POSITION_MONITOR_STOP_HANDLER(position_id, reason="USER_REQUESTED_MONITORING_STOP_VIA_TELEGRAM")
                _answer_callback(callback_id, "Мониторинг этой позиции остановлен")
                # Update the exact panel the user pressed: red active marker becomes
                # a neutral stopped marker and its stop button is removed.
                original_text = str(message.get("text") or "")
                message_id = message.get("message_id")
                edited = False
                if original_text and isinstance(message_id, int) and not isinstance(message_id, bool):
                    try:
                        updated_text = (original_text
                            .replace("🔴 ОТСЛЕЖИВАНИЕ АКТИВНО", "⚪ ОТСЛЕЖИВАНИЕ ЗАВЕРШЕНО", 1)
                            .replace("🔴 МОНИТОРИНГ АКТИВЕН", "⚪ МОНИТОРИНГ ОСТАНОВЛЕН", 1)
                            .replace("🟣 МОНИТОРИНГ АКТИВЕН", "⚪ МОНИТОРИНГ ОСТАНОВЛЕН", 1))
                        _api("editMessageText", {"chat_id": chat_id, "message_id": message_id,
                            "text": updated_text,
                            "reply_markup": json.dumps({"inline_keyboard": []}, separators=(",", ":"))})
                        edited = True
                    except Exception as edit_exc:
                        print(f"TELEGRAM monitoring panel update warning: {type(edit_exc).__name__}: {edit_exc}")
                if edited:
                    return True
                result = _reply(chat_id, f"⚪ ОТСЛЕЖИВАНИЕ ЗАВЕРШЕНО\nПозиция: {position_id}\nСделка на бирже не закрыта. Бот больше не отслеживает эту позицию.", dedupe_key=f"monitor-stop-confirm:{position_id}", **reply_fence)
                return _reply_is_durably_accepted(result)
            except Exception as stop_exc:
                _answer_callback(callback_id, f"Не удалось остановить: {type(stop_exc).__name__}")
                print(f"TELEGRAM position-monitor stop warning: {type(stop_exc).__name__}: {stop_exc}")
                return True
        match = re.fullmatch(r"kryptoman:enter:([A-Za-z0-9_-]{1,48})", data)
        resume_match = re.fullmatch(r"kryptoman:monitor_resume:(POS-[A-Za-z0-9_-]{1,36})", data)
        if resume_match:
            if _POSITION_MONITOR_RESUME_HANDLER is None:
                _answer_callback(callback_id, "Возобновление мониторинга временно недоступно")
                return True
            position_id = resume_match.group(1)
            try:
                _POSITION_MONITOR_RESUME_HANDLER(
                    position_id, reason="USER_REQUESTED_MONITORING_RESUME_VIA_TELEGRAM"
                )
                _answer_callback(callback_id, "Мониторинг этой позиции возобновлён")
                original_text = str(message.get("text") or "")
                message_id = message.get("message_id")
                edited = False
                if original_text and isinstance(message_id, int) and not isinstance(message_id, bool):
                    try:
                        updated_text = original_text.replace(
                            "⚪ МОНИТОРИНГ ОСТАНОВЛЕН", "🔴 МОНИТОРИНГ АКТИВЕН", 1
                        )
                        _api("editMessageText", {"chat_id": chat_id, "message_id": message_id,
                            "text": updated_text,
                            "reply_markup": json.dumps({"inline_keyboard": [[{
                                "text": "🔴 ЗАВЕРШИТЬ ОТСЛЕЖИВАНИЕ",
                                "callback_data": f"kryptoman:monitor_stop:{position_id}",
                            }]]}, ensure_ascii=False, separators=(",", ":"))})
                        edited = True
                    except Exception as edit_exc:
                        print(f"TELEGRAM monitoring panel resume warning: {type(edit_exc).__name__}: {edit_exc}")
                if edited:
                    return True
                result = _reply(chat_id, f"🟣 МОНИТОРИНГ ВОЗОБНОВЛЁН\nПозиция: {position_id}\nБот снова отслеживает открытую сделку. Сделка на бирже не изменялась.",
                    dedupe_key=f"monitor-resume-confirm:{position_id}", **reply_fence)
                return _reply_is_durably_accepted(result)
            except Exception as resume_exc:
                _answer_callback(callback_id, f"Не удалось возобновить: {type(resume_exc).__name__}")
                print(f"TELEGRAM position-monitor resume warning: {type(resume_exc).__name__}: {resume_exc}")
                return True
        if not match:
            _answer_callback(callback_id, "Кнопка недействительна")
            return True
        scenario_id = match.group(1)
        # If the prompt was already durably delivered, complete this callback
        # instead of retrying an expired Telegram callback_query indefinitely.
        conn = _db()
        try:
            pending_row = conn.execute(
                "SELECT status FROM pending_position_confirmations WHERE scenario_id=? AND chat_id=? AND user_id=?",
                (scenario_id, chat_id, user_id),
            ).fetchone()
            prompt_row = conn.execute(
                "SELECT status FROM notification_queue WHERE dedupe_key=?",
                (f"position-price-prompt:{scenario_id}:{user_id}",),
            ).fetchone()
        finally:
            conn.close()
        if (pending_row and pending_row["status"] in ("WAITING_PRICE", "DONE")
                and prompt_row and prompt_row["status"] in ("SENT", "QUEUED", "PROCESSING")):
            _answer_callback(callback_id, "Запрос цены уже отправлен")
            return True
        validator = _POSITION_CONFIRMATION_VALIDATOR
        if validator is None:
            _answer_callback(callback_id, "Подтверждение временно недоступно")
            return True
        validation_warnings = []
        try:
            validation = validator(scenario_id)
            if isinstance(validation, dict):
                validation_warnings = [str(x) for x in (validation.get("warnings") or []) if str(x).strip()]
            if validation is False or (isinstance(validation, dict) and validation.get("valid") is not True):
                reason = validation.get("reason", "Сценарий недействителен или уже закрыт") if isinstance(validation, dict) else "Сценарий недействителен или уже закрыт"
                _answer_callback(callback_id, str(reason)[:180])
                return True
        except Exception as exc:
            _answer_callback(callback_id, "Не удалось проверить сценарий; попробуй позже")
            print(f"TELEGRAM scenario confirmation preflight warning: {type(exc).__name__}: {exc}")
            return False
        conn = _db()
        try:
            conn.execute("BEGIN IMMEDIATE")
            now = _utc()
            # One active price prompt per authorized user/chat. A newer button
            # click supersedes older pending prompts so a later number cannot
            # accidentally confirm an earlier scenario.
            conn.execute("UPDATE pending_position_confirmations SET status='SUPERSEDED',updated_at=? WHERE chat_id=? AND user_id=? AND status='WAITING_PRICE' AND scenario_id<>?",
                         (now, chat_id, user_id, scenario_id))
            source_message_id = message.get("message_id")
            source_message_id = source_message_id if isinstance(source_message_id, int) and not isinstance(source_message_id, bool) else None
            conn.execute("INSERT INTO pending_position_confirmations(scenario_id,chat_id,user_id,status,created_at,updated_at,source_message_id) VALUES(?,?,?,'WAITING_PRICE',?,?,?) ON CONFLICT(scenario_id,chat_id,user_id) DO UPDATE SET status=CASE WHEN pending_position_confirmations.status='DONE' THEN 'DONE' ELSE 'WAITING_PRICE' END,updated_at=excluded.updated_at,source_message_id=excluded.source_message_id", (scenario_id,chat_id,user_id,now,now,source_message_id))
            row = conn.execute("SELECT status FROM pending_position_confirmations WHERE scenario_id=? AND chat_id=? AND user_id=?", (scenario_id,chat_id,user_id)).fetchone()
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
        if row and row["status"] == "DONE":
            _answer_callback(callback_id, "Эта позиция уже подтверждена")
            return True
        _answer_callback(callback_id, "Ожидаю фактическую цену входа")
        warning_text = ("\nВажно: " + "; ".join(validation_warnings)
                         + "\nПодтверждай только уже реально открытую вручную позицию; это не рекомендация нового входа."
                         if validation_warnings else
                         "\nПодтверждай только уже реально открытую вручную позицию; это не команда на вход.")
        prompt_result = _reply(chat_id, f"Сценарий {scenario_id}. Введи следующим сообщением только фактическую цену, по которой ты реально открыл сделку (например: 1468.2). Reply к сообщению не нужен. Сумму и плечо бот не запрашивает.{warning_text}", dedupe_key=f"position-price-prompt:{scenario_id}:{user_id}", **reply_fence)
        return _reply_is_durably_accepted(prompt_result)
    message = update.get("message")
    if not isinstance(message, dict):
        return True
    chat = message.get("chat") if isinstance(message.get("chat"), dict) else {}
    chat_id = str(chat.get("id", ""))
    sender = message.get("from") if isinstance(message.get("from"), dict) else {}
    if not _authorized_sender(chat_id, sender, chat):
        return True
    text_value = str(message.get("text", "")).strip()
    command = text_value.split()[0].split("@")[0].lower() if text_value else ""
    if command and command.startswith("/"):
        result = {"sent": True, "status": "NO_REPLY"}
        if command in ("/start", "/help"):
            result = _reply(chat_id, "KRYPTOMAN AI подключён. Команды: /status, /ping, /test, /close POSITION_ID, /help. Для /close сначала вручную закрой позицию на бирже; команда только фиксирует твоё подтверждение. Ордеров бот не отправляет.", dedupe_key=reply_key, **reply_fence)
        elif command == "/ping":
            result = _reply(chat_id, "PONG — Telegram connection is active.", dedupe_key=reply_key, **reply_fence)
        elif command == "/test":
            result = _reply(chat_id, "KRYPTOMAN AI Telegram test message queued for delivery.", dedupe_key=reply_key, **reply_fence)
        elif command == "/close":
            parts = text_value.split()
            position_id = parts[1].strip() if len(parts) == 2 else ""
            if not re.fullmatch(r"POS-[A-Za-z0-9_-]{1,48}", position_id):
                result = _reply(chat_id, "Формат: /close POSITION_ID. Сначала вручную закрой сделку на бирже; затем отправь её ID из уведомления.", dedupe_key=reply_key, **reply_fence)
            elif _POSITION_CLOSE_HANDLER is None:
                result = _reply(chat_id, "Фиксация закрытия временно недоступна: MAIN handler не зарегистрирован.", dedupe_key=reply_key, **reply_fence)
            else:
                try:
                    closed = _POSITION_CLOSE_HANDLER(position_id, reason="USER_CONFIRMED_MANUAL_CLOSE_VIA_TELEGRAM")
                    result = _reply(chat_id, f"Закрытие позиции {position_id} зафиксировано по твоему подтверждению. Статус: {closed.get('status', 'CLOSED')}. Бот не отправлял ордер.", dedupe_key=reply_key, **reply_fence)
                except Exception as close_exc:
                    result = _reply(chat_id, f"Не удалось зафиксировать закрытие {position_id}: {type(close_exc).__name__}: {str(close_exc)[:240]}", dedupe_key=reply_key, **reply_fence)
        elif command == "/status":
            status = get_status()
            if _STATUS_PROVIDER:
                try: status["main"] = _STATUS_PROVIDER()
                except Exception as exc: status["main_status_error"] = f"{type(exc).__name__}: {exc}"
            result = _reply(chat_id, json.dumps(status, ensure_ascii=False, indent=2, default=str), dedupe_key=reply_key, **reply_fence)
        return bool(result.get("sent") or result.get("status") in ("ALREADY_SENT","SENT","QUEUED_FOR_DELIVERY","NO_REPLY","UNAUTHORIZED","DELIVERY_UNKNOWN","UNKNOWN"))
    # A plain numeric message is accepted only when this exact authorized user has a pending scenario.
    conn = _db()
    try:
        pending = conn.execute("SELECT scenario_id,source_message_id FROM pending_position_confirmations WHERE chat_id=? AND user_id=? AND status='WAITING_PRICE' ORDER BY updated_at DESC LIMIT 1", (chat_id,str(sender.get("id", "")))).fetchone()
    finally:
        conn.close()
    if not pending:
        return True
    # There is only one WAITING_PRICE prompt per authorized user/chat. Accept
    # the next plain numeric message; requiring Reply to an older signal card
    # made the button flow look unresponsive on mobile clients.
    price = _parse_user_entry_price(text_value)
    if price is None:
        reply_result = _reply(chat_id, "Некорректная цена. Введи положительное число, например 0.1234. Сценарий остаётся ожидающим.", dedupe_key=f"position-price-invalid:{valid_update_id}", **reply_fence)
        return _reply_is_durably_accepted(reply_result)
    handler = _POSITION_CONFIRMATION_HANDLER
    if handler is None:
        reply_result = _reply(chat_id, "Подтверждение временно недоступно: MAIN handler не зарегистрирован. Попробуй позже.", dedupe_key=f"position-price-nohandler:{valid_update_id}", **reply_fence)
        return _reply_is_durably_accepted(reply_result)
    scenario_id = str(pending["scenario_id"])
    # MAIN is responsible for atomic position persistence and validates scenario lifecycle.
    try:
        handler(scenario_id, confirmed_by_user=True, actual_entry_price=price)
    except Exception as exc:
        reply_result = _reply(chat_id, f"Не удалось подтвердить позицию: {type(exc).__name__}: {str(exc)[:300]}. Проверь цену и состояние сценария; мониторинг не запущен.", dedupe_key=f"position-confirmation-error:{valid_update_id}", **reply_fence)
        return _reply_is_durably_accepted(reply_result)
    confirmation_reply = _reply(chat_id, f"Позиция {scenario_id} подтверждена. Фактический вход: {price:g}. Мониторинг запущен; ордер не отправлялся.", dedupe_key=f"position-confirmed:{scenario_id}:{valid_update_id}", **reply_fence)
    if not _reply_is_durably_accepted(confirmation_reply):
        # MAIN's confirmation is idempotent for the same actual price. Leave the
        # pending row waiting so the inbox retry can safely enqueue this receipt.
        return False
    conn = _db()
    try:
        conn.execute("UPDATE pending_position_confirmations SET status='DONE',updated_at=? WHERE scenario_id=? AND chat_id=? AND user_id=? AND status='WAITING_PRICE'", (_utc(),scenario_id,chat_id,str(sender.get("id", ""))))
    finally:
        conn.close()
    return True

def _load_offset() -> int:
    conn = _db()
    try:
        row = conn.execute("SELECT value FROM metadata WHERE key='telegram_update_offset'").fetchone()
        return max(0, int(row[0])) if row else 0
    finally:
        conn.close()


def _save_offset(offset: int) -> None:
    conn = _db()
    try:
        conn.execute("INSERT INTO metadata(key,value) VALUES('telegram_update_offset',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (str(offset),))
    finally:
        conn.close()


def _persist_inbound_update(update: dict, owner: str) -> bool:
    """Atomically persist an update and advance Telegram offset under poll ownership."""
    update_id = update.get("update_id")
    if not isinstance(update_id, int) or isinstance(update_id, bool):
        return False
    payload = json.dumps(update, ensure_ascii=False, separators=(",", ":"))
    conn = _db()
    try:
        conn.execute("BEGIN IMMEDIATE")
        if not _owns_live_lease(conn, "telegram_poll_owner", owner):
            conn.rollback()
            return False
        now = _utc()
        conn.execute("INSERT OR IGNORE INTO inbound_updates(update_id,payload,status,created_at,updated_at) VALUES(?,?,'PENDING',?,?)",
                     (update_id, payload, now, now))
        next_offset = update_id + 1
        row = conn.execute("SELECT value FROM metadata WHERE key='telegram_update_offset'").fetchone()
        previous = max(0, int(row[0])) if row else 0
        if next_offset > previous:
            conn.execute("INSERT INTO metadata(key,value) VALUES('telegram_update_offset',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (str(next_offset),))
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _process_pending_updates(owner: str, limit: int = 100) -> dict:
    """Claim each inbox row atomically so concurrent workers cannot process it twice."""
    done = 0
    deferred = 0
    batch_limit = max(1, min(500, limit))
    for _ in range(batch_limit):
        claim_token = uuid.uuid4().hex
        conn = _db()
        try:
            conn.execute("BEGIN IMMEDIATE")
            if not _owns_live_lease(conn, "telegram_poll_owner", owner):
                conn.rollback()
                break
            now_epoch = time.time()
            row = conn.execute(
                "SELECT update_id,payload FROM inbound_updates "
                "WHERE status='PENDING' OR (status='PROCESSING' AND claim_until<=?) "
                "ORDER BY update_id LIMIT 1", (now_epoch,)
            ).fetchone()
            if row is None:
                conn.commit()
                break
            update_id = int(row["update_id"])
            claim_until = now_epoch + max(300.0, _IN_PROGRESS_TTL)
            changed = conn.execute(
                "UPDATE inbound_updates SET status='PROCESSING',claim_owner=?,claim_until=?,updated_at=? "
                "WHERE update_id=? AND (status='PENDING' OR (status='PROCESSING' AND claim_until<=?))",
                (claim_token, claim_until, _utc(), update_id, now_epoch)
            ).rowcount
            if changed != 1:
                conn.rollback()
                continue
            payload = row["payload"]
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

        try:
            update = json.loads(payload)
            handled = _handle_update(update, poll_owner=owner, claim_token=claim_token)
            conn = _db()
            try:
                conn.execute("BEGIN IMMEDIATE")
                if not _owns_live_lease(conn, "telegram_poll_owner", owner):
                    conn.rollback()
                    deferred += 1
                    break
                owned = conn.execute(
                    "SELECT status FROM inbound_updates WHERE update_id=? AND claim_owner=? AND status='PROCESSING' AND claim_until>?",
                    (update_id, claim_token, time.time())
                ).fetchone()
                if not owned:
                    conn.rollback()
                    deferred += 1
                    break
                if not handled:
                    conn.execute("UPDATE inbound_updates SET status='PENDING',claim_owner=NULL,claim_until=0,attempts=attempts+1,last_error=?,updated_at=? WHERE update_id=? AND claim_owner=?",
                                 ("Handler did not durably accept update; will retry", _utc(), update_id, claim_token))
                    conn.commit()
                    deferred += 1
                    break
                conn.execute("UPDATE inbound_updates SET status='DONE',claim_owner=NULL,claim_until=0,last_error=NULL,updated_at=? WHERE update_id=? AND claim_owner=?",
                             (_utc(), update_id, claim_token))
                conn.execute("INSERT OR IGNORE INTO processed_updates(update_id,processed_at) VALUES(?,?)", (update_id, _utc()))
                conn.commit()
                done += 1
            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()
        except Exception as exc:
            conn = _db()
            try:
                conn.execute("BEGIN IMMEDIATE")
                conn.execute("UPDATE inbound_updates SET status='PENDING',claim_owner=NULL,claim_until=0,attempts=attempts+1,last_error=?,updated_at=? WHERE update_id=? AND status='PROCESSING' AND claim_owner=?",
                             (f"{type(exc).__name__}: {exc}"[:1000], _utc(), update_id, claim_token))
                conn.commit()
            finally:
                conn.close()
            deferred += 1
            break
    return {"done": done, "deferred": deferred}


def _poll_loop() -> None:
    global _OFFSET
    owner = uuid.uuid4().hex
    # A previous listener may have exited without releasing its short-lived
    # SQLite lease (for example after a Codespaces restart). Do not abandon
    # command polling on the first collision: wait and retry until the lease
    # expires or this process is asked to stop. A live owner keeps renewing
    # the lease, so this never steals polling from a healthy listener.
    announced_wait = False
    while not _STOP.is_set():
        try:
            if _poll_lock_acquire(owner):
                break
        except Exception as exc:
            print(f"TELEGRAM polling lease acquisition warning: {type(exc).__name__}: {exc}")
        if not announced_wait:
            print("TELEGRAM polling waiting: another process currently owns the polling lease; will retry")
            announced_wait = True
        _STOP.wait(5.0)
    else:
        return
    try:
        reconcile_state()
        _OFFSET = _load_offset()
        while not _STOP.is_set():
            if not _poll_lock_acquire(owner):
                print("TELEGRAM polling lease lost; stopping this listener")
                return
            try:
                pending = _process_pending_updates(owner)
                if pending.get('deferred'):
                    _STOP.wait(1.0)
                    continue
                updates = get_updates(offset=_OFFSET or None, timeout=20)
                for update in updates:
                    if _STOP.is_set():
                        break
                    if not isinstance(update, dict) or not isinstance(update.get('update_id'), int):
                        continue
                    # Refresh and verify ownership immediately before committing the inbox.
                    if not _poll_lock_acquire(owner):
                        print("TELEGRAM polling lease lost before inbox commit; stopping")
                        return
                    if not _persist_inbound_update(update, owner):
                        print("TELEGRAM polling ownership changed; stopping before acknowledging update")
                        return
                    _OFFSET = max(_OFFSET, int(update['update_id']) + 1)
                if updates:
                    _process_pending_updates(owner)
            except Exception as exc:
                if not _STOP.is_set():
                    print(f"TELEGRAM polling warning: {type(exc).__name__}: {exc}")
                    _STOP.wait(min(60.0, exc.retry_after) if isinstance(exc, TelegramError) and exc.retry_after is not None else 5.0)
    finally:
        try:
            _poll_lock_release(owner)
        except Exception as exc:
            print(f"TELEGRAM polling lock release warning: {type(exc).__name__}: {exc}")


def start_command_listener(status_provider: Optional[Callable[[], Any]] = None) -> dict:
    """Start optional long-poll listener. Does not modify/delete webhooks."""
    global _POLL_THREAD, _STATUS_PROVIDER, _OFFSET
    if _SELFTEST_ACTIVE and threading.get_ident() != _SELFTEST_OWNER_THREAD:
        return {"started": False, "reason": "SELF_TEST_IN_PROGRESS"}
    if status_provider is not None:
        if not callable(status_provider):
            raise TypeError("status_provider must be callable")
        _STATUS_PROVIDER = status_provider
    if not is_configured():
        return {"started": False, "reason": "NOT_CONFIGURED"}
    if not _POLLING_ENABLED:
        return {"started": False, "reason": "POLLING_DISABLED_BY_CONFIGURATION"}
    with _LOCK:
        if _POLL_THREAD is not None and _POLL_THREAD.is_alive():
            return {"started": True, "already_running": True}
        _STOP.clear()
        try:
            _OFFSET = _load_offset()
        except Exception as exc:
            return {"started": False, "reason": f"STATE_DB_ERROR: {type(exc).__name__}: {exc}"}
        _POLL_THREAD = threading.Thread(target=_poll_loop, name="KRYPTOMAN-TELEGRAM-POLL", daemon=True)
        try:
            _POLL_THREAD.start()
        except Exception as exc:
            _POLL_THREAD = None
            return {"started": False, "reason": f"POLL_THREAD_START_FAILED: {type(exc).__name__}: {exc}"}
    return {"started": True, "note": "If Telegram reports 409, disable the existing webhook manually before polling."}


def stop(*, timeout: Optional[float] = None) -> None:
    """Request listener stop; optional timeout bounds the caller's wait."""
    global _POLL_THREAD
    _STOP.set()
    thread = _POLL_THREAD
    if thread and thread.is_alive() and thread is not threading.current_thread():
        wait_for = max(0.1, min(30.0, _TIMEOUT + 7.0 if timeout is None else float(timeout)))
        thread.join(timeout=wait_for)
    if thread is None or not thread.is_alive():
        _POLL_THREAD = None


def shutdown(*, timeout: float = 5.0) -> dict:
    """Stop services and report whether every managed thread actually terminated."""
    global _FUTURE_WATCH_THREAD
    timeout = max(0.1, min(30.0, float(timeout)))
    deadline = time.monotonic() + timeout
    stop(timeout=max(0.1, deadline - time.monotonic()))
    stop_delivery_worker(timeout=max(0.1, deadline - time.monotonic()))
    _FUTURE_WATCH_STOP.set()
    _FUTURE_WATCH_WAKE.set()
    watcher = _FUTURE_WATCH_THREAD
    if watcher and watcher.is_alive() and watcher is not threading.current_thread():
        watcher.join(timeout=max(0.1, deadline - time.monotonic()))
    watcher_alive = bool(watcher and watcher.is_alive())
    queue_alive = bool(_QUEUE_THREAD and _QUEUE_THREAD.is_alive())
    poll_alive = bool(_POLL_THREAD and _POLL_THREAD.is_alive())
    # Resolve local waiters honestly; durable queue rows remain for restart.
    with _FUTURES_LOCK:
        pending = [(qid, f) for qid, group in _FUTURES.items() for f in group]
        _FUTURES.clear()
        for _, future in pending:
            _FUTURE_DEADLINES.pop(id(future), None)
    for queue_id, future in pending:
        _resolve_future_safely(future, {"sent": False, "status": "SHUTDOWN_PENDING", "queue_id": queue_id,
            "reason": "Telegram is stopping; inspect durable queue state before assuming delivery or non-delivery"})
    if not watcher_alive:
        _FUTURE_WATCH_THREAD = None
    return {"stopped": not (watcher_alive or queue_alive or poll_alive),
            "poll_thread_alive": poll_alive, "queue_thread_alive": queue_alive,
            "future_watcher_alive": watcher_alive, "pending_futures_resolved": len(pending),
            "durable_queue_preserved": True}


def notification_queue_statistics() -> dict:
    conn = _db()
    try:
        rows = conn.execute("SELECT status,COUNT(*) AS count FROM notification_queue GROUP BY status").fetchall()
        result = {str(r["status"]): int(r["count"]) for r in rows}
        now = time.time()
        result["expired_processing_leases"] = int(conn.execute("SELECT COUNT(*) FROM notification_queue WHERE status='PROCESSING' AND lease_until<=?", (now,)).fetchone()[0])
        result["due_queued"] = int(conn.execute("SELECT COUNT(*) FROM notification_queue WHERE status='QUEUED' AND next_attempt_at<=?", (now,)).fetchone()[0])
        result["audit_events"] = int(conn.execute("SELECT COUNT(*) FROM gateway_audit").fetchone()[0])
        return result
    finally:
        conn.close()


def delivery_statistics() -> dict:
    conn = _db()
    try:
        rows = conn.execute("SELECT status,COUNT(*) AS count FROM deliveries GROUP BY status").fetchall()
        return {str(r["status"]): int(r["count"]) for r in rows}
    finally:
        conn.close()


def cleanup_delivery_history(*, keep_days: int = 90) -> dict:
    """Prune completed inbox/audit history without deleting dedupe ledgers.

    SENT delivery and queue keys are intentionally retained: deleting them would
    reopen the possibility of a duplicate notification for a reused dedupe key.
    """
    days = max(7, min(3650, int(keep_days)))
    cutoff = datetime.fromtimestamp(time.time() - days * 86400, timezone.utc).isoformat(timespec="seconds")
    conn = _db()
    try:
        conn.execute("BEGIN IMMEDIATE")
        # Remove only completed inbound rows for which a processed marker exists.
        inbox_deleted = conn.execute("DELETE FROM inbound_updates WHERE status='DONE' AND updated_at < ? AND update_id IN (SELECT update_id FROM processed_updates WHERE processed_at < ?)", (cutoff, cutoff)).rowcount
        processed_deleted = conn.execute("DELETE FROM processed_updates WHERE processed_at < ? AND update_id NOT IN (SELECT update_id FROM inbound_updates)", (cutoff,)).rowcount
        # Audit rows are diagnostic only and have no role in delivery deduplication.
        audit_deleted = conn.execute("DELETE FROM gateway_audit WHERE created_at < ?", (cutoff,)).rowcount
        conn.commit()
        return {"inbound_done_deleted": inbox_deleted, "processed_updates_deleted": processed_deleted,
                "audit_deleted": audit_deleted, "delivery_dedupe_records_preserved": True, "keep_days": days}
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _selftest_process_inbox_worker(db_path: str, poll_owner: str, block: bool,
                                   started: Any, release: Any, result_queue: Any) -> None:
    """Child-process helper proving SQLite inbox claims fence separate processes."""
    global _DB_PATH, _TOKEN, _CHAT_ID, _ALLOWED_USER_IDS
    _SELFTEST_INTERNAL.allowed = True
    _DB_PATH = Path(db_path)
    _TOKEN, _CHAT_ID, _ALLOWED_USER_IDS = "123456:SelfTestToken_123", "12345", set()
    calls = [0]
    def handler(update: dict, **kwargs: Any) -> bool:
        calls[0] += 1
        started.set()
        if block:
            release.wait(5)
        return True
    globals()["_handle_update"] = handler
    result = _process_pending_updates(poll_owner, limit=1)
    result_queue.put({"calls": calls[0], "result": result})


def self_test() -> dict:
    """Offline deterministic smoke tests; run only while Telegram is quiescent."""
    global _TOKEN, _CHAT_ID, _DB_PATH, _MAX_RETRIES, _ALLOWED_USER_IDS
    global _SELFTEST_ACTIVE, _SELFTEST_OWNER_THREAD, _FUTURE_WATCH_THREAD
    with _LOCK:
        if _SELFTEST_ACTIVE:
            return {"version": VERSION, "passed": [], "failed": ["self_test already running"], "ok": False}
        active = [t.name for t in (_POLL_THREAD, _QUEUE_THREAD, _FUTURE_WATCH_THREAD)
                  if t is not None and t.is_alive()]
        if _ACTIVE_SENDS:
            active.append(f"active synchronous sends: {_ACTIVE_SENDS}")
        if _ACTIVE_OPERATIONS:
            active.append(f"active Telegram operations: {_ACTIVE_OPERATIONS}")
        if _ACTIVE_DB_CONNECTIONS:
            active.append(f"open SQLite connections: {_ACTIVE_DB_CONNECTIONS}")
        if active:
            return {"version": VERSION, "passed": [],
                    "failed": ["stop active Telegram workers before self_test: " + ", ".join(active)], "ok": False}
        _SELFTEST_ACTIVE = True
        _SELFTEST_OWNER_THREAD = threading.get_ident()
    old = (_TOKEN, _CHAT_ID, _DB_PATH, _MAX_RETRIES, _ALLOWED_USER_IDS)
    try:
        fd, test_db_name = tempfile.mkstemp(prefix="kryptoman_telegram_selftest_", suffix=".sqlite3")
        os.close(fd)
    except BaseException:
        with _LOCK:
            _SELFTEST_OWNER_THREAD = None
            _SELFTEST_ACTIVE = False
        raise
    test_db = Path(test_db_name)
    passed: list[str] = []
    failed: list[str] = []
    skipped: list[str] = []
    original_send = globals()["_send_one"]
    def _internal_test_target(fn):
        def wrapped(*args, **kwargs):
            _SELFTEST_INTERNAL.allowed = True
            try:
                return fn(*args, **kwargs)
            finally:
                _SELFTEST_INTERNAL.allowed = False
        return wrapped
    try:
        _TOKEN, _CHAT_ID, _DB_PATH, _MAX_RETRIES, _ALLOWED_USER_IDS = "123456:SelfTestToken_123", "12345", test_db, 2, set()
        # Schema and explicit connection closure.
        conn = _db(); conn.close(); passed.append("SQLite schema and connection lifecycle")
        # A failed database validation must not leave partially-applied credentials,
        # access lists, provider callbacks, or DB paths in the live module state.
        config_before_failure = (_TOKEN, _CHAT_ID, _DB_PATH, _STATUS_PROVIDER, set(_ALLOWED_USER_IDS))
        try:
            configure(token="123456:RollbackToken_123", chat_id="99999", state_db=str(test_db.parent),
                      allowed_user_ids={"99999"})
            failed.append("configure rolls back after invalid database")
        except (OSError, sqlite3.Error):
            config_after_failure = (_TOKEN, _CHAT_ID, _DB_PATH, _STATUS_PROVIDER, set(_ALLOWED_USER_IDS))
            if config_after_failure == config_before_failure:
                passed.append("configure atomically rolls back invalid database changes")
            else:
                failed.append("configure rolls back after invalid database")
        # Token syntax is checked locally and secrets are never included in errors.
        token_before_validation = _TOKEN
        try:
            configure(token="not-a-valid-token", chat_id="12345")
            failed.append("configure rejects malformed bot token")
        except ValueError as token_exc:
            if "not-a-valid-token" not in str(token_exc) and _TOKEN == token_before_validation:
                passed.append("configure rejects malformed bot token without leaking token")
            else:
                failed.append("configure rejects malformed bot token without leaking token")
        try:
            configure(token="123456:AbCd_123-xYz")
            if _TOKEN == "123456:AbCd_123-xYz":
                passed.append("configure accepts valid bot token shape")
            else:
                failed.append("configure accepts valid bot token shape")
        except Exception:
            failed.append("configure accepts valid bot token shape")
        # Restore the self-test token before continuing.
        _TOKEN = "123456:SelfTestToken_123"
        # getUpdates malformed JSON is retryable and non-ambiguous; sendMessage is not.
        try:
            _decode_api_json(b"{truncated", "getUpdates")
            failed.append("malformed getUpdates JSON is safely retryable")
        except TelegramError as decode_exc:
            if decode_exc.retryable and not decode_exc.ambiguous:
                passed.append("malformed getUpdates JSON is safely retryable")
            else:
                failed.append("malformed getUpdates JSON is safely retryable")
        try:
            _decode_api_json(b"{truncated", "sendMessage")
            failed.append("malformed sendMessage JSON remains ambiguous")
        except TelegramError as decode_exc:
            if not decode_exc.retryable and decode_exc.ambiguous:
                passed.append("malformed sendMessage JSON remains ambiguous")
            else:
                failed.append("malformed sendMessage JSON remains ambiguous")
        try:
            get_updates
            # The shape check itself is exercised through its dedicated helper below.
            _validate_bot_token("123456:AbCd_123-xYz")
            passed.append("token validator accepts canonical token characters")
        except Exception:
            failed.append("token validator accepts canonical token characters")
        isolation_result = []
        def external_db_probe() -> None:
            try:
                probe = _db()
                probe.close()
                isolation_result.append("UNBLOCKED")
            except RuntimeError:
                isolation_result.append("BLOCKED")
        isolation_thread = threading.Thread(target=external_db_probe, name="telegram-selftest-isolation-probe")
        isolation_thread.start(); isolation_thread.join(timeout=2.0)
        if not isolation_thread.is_alive() and isolation_result == ["BLOCKED"]:
            passed.append("self-test blocks external SQLite access")
        else:
            failed.append("self-test blocks external SQLite access")
        service_probe = []
        def external_service_probe() -> None:
            service_probe.append((start_delivery_worker().get("reason"),
                                  start_command_listener().get("reason")))
        service_thread = threading.Thread(target=external_service_probe, name="telegram-selftest-service-probe")
        service_thread.start(); service_thread.join(timeout=2.0)
        if not service_thread.is_alive() and service_probe == [("SELF_TEST_IN_PROGRESS", "SELF_TEST_IN_PROGRESS")]:
            passed.append("self-test blocks external service startup")
        else:
            failed.append("self-test blocks external service startup")
        if len(_split_message("x" * 8000)) == 3: passed.append("message splitting")
        else: failed.append("message splitting")
        emoji_chunks = _split_message("😀" * 2000, limit=3900)
        if all(_utf16_units(x) <= 3900 for x in emoji_chunks) and "".join(emoji_chunks) == "😀" * 2000:
            passed.append("UTF-16-safe emoji splitting")
        else: failed.append("UTF-16-safe emoji splitting")
        denied = send_signal({"signal_approved": True, "final_approved": False})
        if denied.get("status") == "NOT_APPROVED": passed.append("strict signal approval gate")
        else: failed.append("strict signal approval gate")
        bad_geometry = send_signal({"signal_approved": True, "final_approved": True,
            "signal_status": "CANDIDATE", "critic_available": True,
            "financial_scenario_valid": True, "final_status": "APPROVED",
            "symbol": "BTCUSDT", "direction": "LONG", "scenario_id": "x",
            "profitability_scenario": {"scenario_created": True, "approved": True,
                "signal_approved": True, "scenario_status": "APPROVED",
                "entry_price": 100, "stop_loss": 110, "take_profit_1": 120,
                "take_profit_2": 130, "take_profit_3": 140}})
        if bad_geometry.get("status") == "INVALID_SCENARIO": passed.append("scenario price geometry validation")
        else: failed.append("scenario price geometry validation")
        sent_payloads: list[str] = []
        def fake_send(part: str, *, disable_notification: bool = False) -> dict:
            sent_payloads.append(part); return {"ok": True}
        globals()["_send_one"] = fake_send
        first = send_message("hello world", dedupe_key="dedupe-test")
        second = send_message("hello world", dedupe_key="dedupe-test")
        if first.get("sent") and second.get("status") == "ALREADY_SENT" and len(sent_payloads) == 1:
            passed.append("successful-send deduplication")
        else: failed.append("successful-send deduplication")
        # Different body cannot silently reuse the same key.
        conflict = send_message("different body", dedupe_key="dedupe-test")
        if conflict.get("status") == "KEY_CONFLICT": passed.append("dedupe-key content conflict protection")
        else: failed.append("dedupe-key content conflict protection")
        # Partial delivery resumes from unsent part only.
        calls = {"n": 0}
        def fail_second(part: str, *, disable_notification: bool = False) -> dict:
            calls["n"] += 1
            if calls["n"] in (2, 3): raise TelegramError("temporary", retryable=True)
            return {"ok": True}
        globals()["_send_one"] = fail_second
        partial = send_message("A" * 3901, dedupe_key="partial-test")
        globals()["_send_one"] = fake_send
        resumed = send_message("A" * 3901, dedupe_key="partial-test")
        if partial.get("status") == "PARTIAL" and resumed.get("sent"):
            passed.append("partial delivery resume")
        else: failed.append("partial delivery resume")
        owner1, owner2 = uuid.uuid4().hex, uuid.uuid4().hex
        claim1, _ = _claim_delivery("fence-test", hashlib.sha256(b"fence").hexdigest(), ["fence"], owner1)
        stale_write = _set_part("fence-test", 0, "SENT", owner2)
        if claim1 == "CLAIMED" and not stale_write: passed.append("delivery owner fencing")
        else: failed.append("delivery owner fencing")
        if not _authorized_update({"from": {"id": 99}, "chat": {"type": "group"}}, "12345"):
            passed.append("group command deny-by-default")
        else: failed.append("group command deny-by-default")
        # A populated owner allow-list must never authorize group/supergroup chats.
        _ALLOWED_USER_IDS = {"99"}
        group_message = {"from": {"id": 99}, "chat": {"id": 12345, "type": "group"}}
        group_update_denied = not _authorized_update(group_message, "12345")
        group_sender_denied = not _authorized_sender("12345", {"id": 99}, {"type": "group"})
        if group_update_denied and group_sender_denied:
            passed.append("allow-listed owner denied in group chat")
        else:
            failed.append("allow-listed owner denied in group chat")
        private_message = {"from": {"id": 99}, "chat": {"id": 12345, "type": "private"}}
        private_update_allowed = _authorized_update(private_message, "12345")
        private_sender_allowed = _authorized_sender("12345", {"id": 99}, {"type": "private"})
        if private_update_allowed and private_sender_allowed:
            passed.append("allow-listed owner accepted in private chat")
        else:
            failed.append("allow-listed owner accepted in private chat")
        _ALLOWED_USER_IDS = set()
        try:
            _validate_private_chat_id("-1001234567890")
            failed.append("group chat ID rejected by configuration")
        except ValueError:
            passed.append("group chat ID rejected by configuration")
        if _validate_private_chat_id("12345") == "12345":
            passed.append("positive private chat ID accepted")
        else:
            failed.append("positive private chat ID accepted")
        if _load_offset() == 0:
            _save_offset(42)
            if _load_offset() == 42: passed.append("polling offset persistence")
            else: failed.append("polling offset persistence")
        # A permanent Telegram error must terminate, not requeue forever.
        globals()["_send_one"] = lambda *a, **k: (_ for _ in ()).throw(TelegramError("bad request", retryable=False, http_status=400))
        permanent = send_message("permanent failure", dedupe_key="permanent-test")
        if permanent.get("status") == "FAILED": passed.append("permanent API errors become terminal")
        else: failed.append("permanent API errors become terminal")
        # JSON-level 5xx sendMessage errors must be ambiguous, not retryable.
        original_token = _TOKEN
        original_opener = globals()["_OPENER"]
        class FakeResponse:
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def read(self, n=-1): return json.dumps({"ok": False, "error_code": 500, "description": "server error"}).encode()
        class FakeOpener:
            def open(self, *args, **kwargs): return FakeResponse()
        globals()["_OPENER"] = FakeOpener()
        try:
            try: _api("sendMessage", {"chat_id": _CHAT_ID, "text": "x"})
            except TelegramError as e:
                if e.ambiguous and not e.retryable: passed.append("JSON 5xx sendMessage ambiguity")
                else: failed.append("JSON 5xx sendMessage ambiguity")
        finally:
            globals()["_OPENER"] = original_opener
            _TOKEN = original_token
        # Queue terminal classification: permanent failures must never be requeued.
        qid = _queue_put("queue permanent", "queue-permanent-test")["queue_id"]
        qitem = _queue_claim_one()
        if qitem and qitem[0] == qid:
            ok = _queue_finish(qid, qitem[4], {"sent": False, "status": "FAILED", "error": "HTTP 400"})
            conn = _db(); qrow = conn.execute("SELECT status FROM notification_queue WHERE queue_id=?", (qid,)).fetchone(); conn.close()
            if ok and qrow and qrow["status"] == "FAILED": passed.append("queue permanent failure is terminal")
            else: failed.append("queue permanent failure is terminal")
        else: failed.append("queue permanent failure is terminal")
        # A successful duplicate queue submission reports already sent truthfully.
        qid2 = _queue_put("already sent", "queue-already-test")["queue_id"]
        conn = _db(); conn.execute("UPDATE notification_queue SET status='SENT' WHERE queue_id=?", (qid2,)); conn.close()
        dup = _queue_put("already sent", "queue-already-test")
        if dup.get("status") == "SENT" and not dup.get("queued"): passed.append("queue duplicate sent state")
        else: failed.append("queue duplicate sent state")
        # Regression: if the SENT-part commit fails after the HTTP send and an
        # outer error path leaves the parent PARTIAL, a SENDING child must never
        # be replayed. Claiming or startup reconciliation must quarantine it.
        stuck_key = "stuck-sending-parent-partial"
        stuck_hash = hashlib.sha256(b"stuck-body").hexdigest()
        _claim_delivery(stuck_key, stuck_hash, ["stuck-part"], uuid.uuid4().hex)
        conn = _db()
        conn.execute("UPDATE delivery_parts SET status='SENDING' WHERE dedupe_key=? AND part_no=0", (stuck_key,))
        conn.execute("UPDATE deliveries SET status='PARTIAL',owner_token=NULL,lease_until=0 WHERE dedupe_key=?", (stuck_key,))
        conn.close()
        stuck_claim, _ = _claim_delivery(stuck_key, stuck_hash, ["stuck-part"], uuid.uuid4().hex)
        conn = _db()
        stuck_part = conn.execute("SELECT status FROM delivery_parts WHERE dedupe_key=? AND part_no=0", (stuck_key,)).fetchone()[0]
        stuck_parent = conn.execute("SELECT status FROM deliveries WHERE dedupe_key=?", (stuck_key,)).fetchone()[0]
        conn.close()
        if stuck_claim == "DELIVERY_UNKNOWN" and stuck_part == "UNKNOWN" and stuck_parent == "UNKNOWN":
            passed.append("orphaned SENDING part is quarantined even when parent is PARTIAL")
        else:
            failed.append("orphaned SENDING part is quarantined even when parent is PARTIAL")

        # UNKNOWN reconciliation must not mark unsent later parts as delivered.
        key = "unknown-multipart-test"
        _claim_delivery(key, hashlib.sha256(b"multipart").hexdigest(), ["part-1", "part-2", "part-3"], uuid.uuid4().hex)
        conn = _db()
        conn.execute("UPDATE delivery_parts SET status='SENT' WHERE dedupe_key=? AND part_no=0", (key,))
        conn.execute("UPDATE delivery_parts SET status='UNKNOWN' WHERE dedupe_key=? AND part_no=1", (key,))
        conn.execute("UPDATE deliveries SET status='UNKNOWN',owner_token=NULL,lease_until=0 WHERE dedupe_key=?", (key,))
        q = _queue_put("multipart body", "unknown-multipart-test")
        conn.execute("UPDATE notification_queue SET status='UNKNOWN' WHERE queue_id=?", (q["queue_id"],))
        conn.close()
        reconciled = resolve_unknown_notification(key, delivered=True)
        conn = _db(); states = [r[0] for r in conn.execute("SELECT status FROM delivery_parts WHERE dedupe_key=? ORDER BY part_no", (key,)).fetchall()]; qstate = conn.execute("SELECT status FROM notification_queue WHERE dedupe_key=?", (key,)).fetchone()[0]; conn.close()
        if reconciled.get("status") == "QUEUED" and states == ["SENT", "SENT", "PENDING"] and qstate == "QUEUED":
            passed.append("UNKNOWN multipart reconciliation preserves unsent parts")
        else: failed.append("UNKNOWN multipart reconciliation preserves unsent parts")
        # Queue finish is owner-fenced and commits a terminal state.
        q = _queue_put("commit test", "queue-commit-test")
        commit_owner = uuid.uuid4().hex
        conn = _db(); conn.execute("UPDATE notification_queue SET status='PROCESSING',owner_token=?,lease_until=? WHERE queue_id=?", (commit_owner, time.time()+60, q["queue_id"])); conn.close()
        if _queue_finish(q["queue_id"], commit_owner, {"sent": False, "status": "FAILED", "error": "test"}):
            conn = _db(); st = conn.execute("SELECT status FROM notification_queue WHERE queue_id=?", (q["queue_id"],)).fetchone()[0]; conn.close()
            if st == "FAILED": passed.append("queue finish transactional state")
            else: failed.append("queue finish transactional state")
        else: failed.append("queue finish transactional state")
        # Multiple UNKNOWN parts require explicit part number; never mass-resolve.
        key_multi = "unknown-multi-explicit"
        _claim_delivery(key_multi, hashlib.sha256(b"multi").hexdigest(), ["a", "b", "c"], uuid.uuid4().hex)
        conn = _db(); conn.execute("UPDATE delivery_parts SET status='UNKNOWN' WHERE dedupe_key=? AND part_no IN (1,2)", (key_multi,)); conn.execute("UPDATE deliveries SET status='UNKNOWN' WHERE dedupe_key=?", (key_multi,)); qx=_queue_put("multi body", key_multi); conn.execute("UPDATE notification_queue SET status='UNKNOWN' WHERE queue_id=?", (qx['queue_id'],)); conn.close()
        ambiguous_resolve = resolve_unknown_notification(key_multi, delivered=True)
        explicit_resolve = resolve_unknown_notification(key_multi, delivered=True, part_no=1)
        conn = _db(); remaining_unknown = conn.execute("SELECT COUNT(*) FROM delivery_parts WHERE dedupe_key=? AND status='UNKNOWN'", (key_multi,)).fetchone()[0]; qmid = conn.execute("SELECT status FROM notification_queue WHERE dedupe_key=?", (key_multi,)).fetchone()[0]; conn.close()
        second_resolve = resolve_unknown_notification(key_multi, delivered=False, part_no=2)
        conn = _db(); final_unknown = conn.execute("SELECT COUNT(*) FROM delivery_parts WHERE dedupe_key=? AND status='UNKNOWN'", (key_multi,)).fetchone()[0]; qfinal = conn.execute("SELECT status FROM notification_queue WHERE dedupe_key=?", (key_multi,)).fetchone()[0]; conn.close()
        if (ambiguous_resolve.get('status') == 'PART_NO_REQUIRED' and explicit_resolve.get('status') == 'UNKNOWN'
                and remaining_unknown == 1 and qmid == 'UNKNOWN' and second_resolve.get('status') == 'QUEUED'
                and final_unknown == 0 and qfinal == 'QUEUED'):
            passed.append("UNKNOWN parts require explicit per-part reconciliation")
        else: failed.append("UNKNOWN parts require explicit per-part reconciliation")
        # Safe Retry-After normalization.
        if _safe_retry_after("invalid") is None and _safe_retry_after(float('nan')) is None and _safe_retry_after(99999) == 3600.0:
            passed.append("Retry-After malformed and out-of-range safety")
        else: failed.append("Retry-After malformed and out-of-range safety")
        # Contention must not exhaust queue retry budget.
        qx = _queue_put("ownership contention", "ownership-contention-test")
        ownerx = uuid.uuid4().hex
        conn = _db(); conn.execute("UPDATE notification_queue SET status='PROCESSING',owner_token=?,lease_until=?,attempts=? WHERE queue_id=?", (ownerx, time.time()+60, _MAX_QUEUE_ATTEMPTS, qx['queue_id'])); conn.close()
        okx = _queue_finish(qx['queue_id'], ownerx, {"sent": False, "status": "OWNERSHIP_LOST"})
        conn = _db(); rx=conn.execute("SELECT status,attempts FROM notification_queue WHERE queue_id=?", (qx['queue_id'],)).fetchone(); conn.close()
        if okx and rx and rx['status']=='QUEUED' and rx['attempts']==_MAX_QUEUE_ATTEMPTS-1:
            passed.append("ownership contention does not consume retry budget")
        else: failed.append("ownership contention does not consume retry budget")
        # Durable inbox persists payload and offset before command execution; failed handling remains pending.
        inbox_owner = uuid.uuid4().hex
        if _poll_lock_acquire(inbox_owner):
            inbox_update = {"update_id": 91001, "message": {"text": "/ping"}}
            persisted = _persist_inbound_update(inbox_update, inbox_owner)
            original_handler = globals()["_handle_update"]
            try:
                globals()["_handle_update"] = lambda update, **kwargs: False
                deferred = _process_pending_updates(inbox_owner)
                conn = _db(); inbox_row = conn.execute("SELECT status,attempts FROM inbound_updates WHERE update_id=91001").fetchone(); inbox_offset = conn.execute("SELECT value FROM metadata WHERE key='telegram_update_offset'").fetchone(); conn.close()
                globals()["_handle_update"] = lambda update, **kwargs: True
                completed = _process_pending_updates(inbox_owner)
                conn = _db(); final_inbox = conn.execute("SELECT status FROM inbound_updates WHERE update_id=91001").fetchone(); conn.close()
                if persisted and deferred.get('deferred') == 1 and inbox_row and inbox_row['status'] == 'PENDING' and inbox_row['attempts'] == 1 and inbox_offset and int(inbox_offset[0]) == 91002 and completed.get('done') == 1 and final_inbox and final_inbox['status'] == 'DONE':
                    passed.append("durable inbound inbox retry and atomic offset")
                else: failed.append("durable inbound inbox retry and atomic offset")
            finally:
                globals()["_handle_update"] = original_handler
                _poll_lock_release(inbox_owner)
        else: failed.append("durable inbound inbox retry and atomic offset")
        # Two concurrent processors sharing a poll lease must not execute one update twice.
        concurrent_owner = uuid.uuid4().hex
        if _poll_lock_acquire(concurrent_owner):
            _persist_inbound_update({"update_id": 91006, "message": {"text": "/ping"}}, concurrent_owner)
            entered = threading.Event(); release = threading.Event(); call_count = [0]
            def blocking_handler(update, **kwargs):
                call_count[0] += 1
                entered.set()
                release.wait(3)
                return True
            original_concurrent_handler = globals()["_handle_update"]
            results = []
            try:
                globals()["_handle_update"] = blocking_handler
                first_worker = threading.Thread(target=_internal_test_target(lambda: results.append(_process_pending_updates(concurrent_owner, limit=1))))
                second_worker = threading.Thread(target=_internal_test_target(lambda: results.append(_process_pending_updates(concurrent_owner, limit=1))))
                first_worker.start()
                if entered.wait(2):
                    second_worker.start()
                    second_worker.join(2)
                    release.set()
                    first_worker.join(3)
                    conn = _db(); concurrent_row = conn.execute("SELECT status,attempts FROM inbound_updates WHERE update_id=91006").fetchone(); conn.close()
                    if call_count[0] == 1 and concurrent_row and concurrent_row["status"] == "DONE" and sum(x.get("done", 0) for x in results) == 1:
                        passed.append("concurrent processors cannot claim the same inbound update")
                    else: failed.append("concurrent processors cannot claim the same inbound update")
                else:
                    release.set(); first_worker.join(3)
                    failed.append("concurrent processors cannot claim the same inbound update (worker did not enter)")
            finally:
                release.set()
                globals()["_handle_update"] = original_concurrent_handler
                _poll_lock_release(concurrent_owner)
        else: failed.append("concurrent processors cannot claim the same inbound update")
        # Separate OS processes cannot claim the same inbox row simultaneously.
        # The test intentionally uses fork where available because it validates
        # SQLite cross-process locking without relying on a caller's __main__ module.
        # On platforms without fork (notably Windows), report an explicit skip;
        # all thread-level and SQLite durability tests still run normally.
        if "fork" not in multiprocessing.get_all_start_methods():
            skipped.append("separate-process inbox claim test (platform has no fork start method)")
        else:
            mp_owner = uuid.uuid4().hex
            if _poll_lock_acquire(mp_owner):
                _persist_inbound_update({"update_id": 91007, "message": {"text": "/ping"}}, mp_owner)
                ctx = None
                started_a = started_b = release_mp = results_mp = None
                proc_a = proc_b = None
                try:
                    ctx = multiprocessing.get_context("fork")
                    started_a, started_b, release_mp = ctx.Event(), ctx.Event(), ctx.Event()
                    results_mp = ctx.Queue()
                    proc_a = ctx.Process(target=_selftest_process_inbox_worker,
                        args=(str(_DB_PATH), mp_owner, True, started_a, release_mp, results_mp))
                    proc_b = ctx.Process(target=_selftest_process_inbox_worker,
                        args=(str(_DB_PATH), mp_owner, False, started_b, release_mp, results_mp))
                    proc_a.start()
                    if started_a.wait(3):
                        proc_b.start()
                        proc_b.join(3)
                        release_mp.set()
                        proc_a.join(5)
                        if proc_a.is_alive() or proc_b.is_alive():
                            failed.append("separate processes cannot claim the same inbound update (worker timeout)")
                        elif proc_a.exitcode != 0 or proc_b.exitcode != 0:
                            failed.append("separate processes cannot claim the same inbound update (worker exit error)")
                        else:
                            mp_results = [results_mp.get(timeout=2) for _ in range(2)]
                            mp_calls = sum(item["calls"] for item in mp_results)
                            conn = _db(); mp_row = conn.execute("SELECT status FROM inbound_updates WHERE update_id=91007").fetchone(); conn.close()
                            if mp_calls == 1 and mp_row and mp_row["status"] == "DONE":
                                passed.append("separate processes cannot claim the same inbound update")
                            else:
                                failed.append("separate processes cannot claim the same inbound update")
                    else:
                        failed.append("separate processes cannot claim the same inbound update (worker did not enter)")
                except (ValueError, RuntimeError, OSError) as exc:
                    failed.append(f"separate-process inbox claim test failed: {type(exc).__name__}")
                finally:
                    if release_mp is not None:
                        release_mp.set()
                    for proc in (proc_a, proc_b):
                        if proc is not None and proc.pid is not None:
                            proc.join(1)
                            if proc.is_alive():
                                proc.terminate()
                                proc.join(2)
                    if results_mp is not None:
                        results_mp.close()
                        results_mp.join_thread()
                    _poll_lock_release(mp_owner)
            else:
                failed.append("separate processes cannot claim the same inbound update")
        # Reply enqueue must atomically reject a stale polling owner.
        fence_owner = uuid.uuid4().hex
        if _poll_lock_acquire(fence_owner):
            fence_update_id = 91005
            _persist_inbound_update({"update_id": fence_update_id, "message": {"text": "/ping"}}, fence_owner)
            fence_claim = uuid.uuid4().hex
            conn = _db(); conn.execute("UPDATE inbound_updates SET status='PROCESSING',claim_owner=?,claim_until=? WHERE update_id=?", (fence_claim,time.time()+300,fence_update_id)); conn.close()
            replacement_owner = uuid.uuid4().hex
            conn = _db()
            try:
                conn.execute("BEGIN IMMEDIATE")
                conn.execute("INSERT INTO metadata(key,value) VALUES('telegram_poll_owner',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                             (json.dumps({"owner": replacement_owner, "until": time.time()+90}),))
                conn.commit()
            finally:
                conn.close()
            fenced = _queue_put_owned("PONG — Telegram connection is active.",
                                      f"telegram-update:{fence_update_id}", fence_owner, fence_update_id, claim_token=fence_claim)
            conn = _db()
            try:
                absent = conn.execute("SELECT 1 FROM notification_queue WHERE dedupe_key=?", (f"telegram-update:{fence_update_id}",)).fetchone() is None
            finally:
                conn.close()
            if fenced.get("status") == "OWNERSHIP_LOST" and absent:
                passed.append("atomic polling-lease fence prevents stale reply enqueue")
            else:
                failed.append("atomic polling-lease fence prevents stale reply enqueue")
            _poll_lock_release(replacement_owner)
        else:
            failed.append("atomic polling-lease fence prevents stale reply enqueue")
        # A command whose reply was already sent is complete, not perpetually pending.
        sent_reply_key = "telegram-update:91002"
        sent_reply = "PONG — Telegram connection is active."
        queued_reply = _queue_put(sent_reply, sent_reply_key)
        conn = _db(); conn.execute("UPDATE notification_queue SET status='SENT' WHERE queue_id=?", (queued_reply["queue_id"],)); conn.close()
        if _handle_update({"update_id": 91002, "message": {"text": "/ping", "from": {"id": 12345}, "chat": {"id": 12345, "type": "private"}}}):
            passed.append("already-sent command reply completes inbound update")
        else: failed.append("already-sent command reply completes inbound update")
        # Invalid persisted lock expiry is treated as stale and safely replaced.
        conn = _db(); conn.execute("INSERT INTO metadata(key,value) VALUES('telegram_send_lock',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", ('{"owner":"broken","until":"not-a-number"}',)); conn.close()
        repaired_owner = _persistent_send_lock_acquire()
        conn = _db(); repaired = json.loads(conn.execute("SELECT value FROM metadata WHERE key='telegram_send_lock'").fetchone()[0]); conn.close()
        _persistent_send_lock_release(repaired_owner)
        if repaired.get("owner") == repaired_owner:
            passed.append("malformed persistent send lock recovery")
        else: failed.append("malformed persistent send lock recovery")
        # An expired delivery with a durable SENDING marker is quarantined, never replayed.
        crash_key = "crash-mid-send-test"
        crash_owner = uuid.uuid4().hex
        crash_msg = "crash simulation"
        crash_hash = hashlib.sha256(crash_msg.encode("utf-8")).hexdigest()
        conn = _db()
        conn.execute("INSERT INTO deliveries(dedupe_key,status,created_at,updated_at,message_hash,parts_total,lease_until,owner_token) VALUES(?,?,?,?,?,?,?,?)",
                     (crash_key, "IN_PROGRESS", _utc(), _utc(), crash_hash, 1, time.time()-1, "dead-owner"))
        conn.execute("INSERT INTO delivery_parts(dedupe_key,part_no,status,message_hash,updated_at) VALUES(?,0,'SENDING',?,?)",
                     (crash_key, hashlib.sha256(crash_msg.encode("utf-8")).hexdigest(), _utc()))
        conn.close()
        crash_claim, _ = _claim_delivery(crash_key, crash_hash, [crash_msg], crash_owner)
        conn = _db()
        crash_delivery = conn.execute("SELECT status FROM deliveries WHERE dedupe_key=?", (crash_key,)).fetchone()
        crash_part = conn.execute("SELECT status FROM delivery_parts WHERE dedupe_key=? AND part_no=0", (crash_key,)).fetchone()
        conn.close()
        if crash_claim == "DELIVERY_UNKNOWN" and crash_delivery["status"] == "UNKNOWN" and crash_part["status"] == "UNKNOWN":
            passed.append("crash during in-flight send is quarantined instead of replayed")
        else:
            failed.append("crash during in-flight send is quarantined instead of replayed")
        # HTTP 408/425 on sendMessage are ambiguous and must not be retried.
        class _HTTPErrorOpener:
            def __init__(self, code): self.code = code
            def open(self, request, timeout=None):
                raise urllib.error.HTTPError(request.full_url, self.code, "injected", {}, None)
        original_opener = globals()["_OPENER"]
        try:
            classifications = []
            for http_code in (408, 425):
                globals()["_OPENER"] = _HTTPErrorOpener(http_code)
                try:
                    _api("sendMessage", {"chat_id": "12345", "text": "test"})
                except TelegramError as http_exc:
                    classifications.append(http_exc.ambiguous and not http_exc.retryable)
            if classifications == [True, True]:
                passed.append("HTTP 408/425 sendMessage ambiguity classification")
            else:
                failed.append("HTTP 408/425 sendMessage ambiguity classification")
        finally:
            globals()["_OPENER"] = original_opener
        # An HTTPError whose body is truncated must preserve sendMessage ambiguity.
        class _BrokenHTTPErrorBody:
            def read(self, n=-1):
                raise http.client.IncompleteRead(b'{"ok":', 20)
            def close(self):
                return None
        class _BrokenHTTPErrorOpener:
            def open(self, request, timeout=None):
                raise urllib.error.HTTPError(request.full_url, 500, "injected", {}, _BrokenHTTPErrorBody())
        globals()["_OPENER"] = _BrokenHTTPErrorOpener()
        try:
            try:
                _api("sendMessage", {"chat_id": "12345", "text": "truncated error body"})
                failed.append("truncated HTTPError body preserves sendMessage ambiguity")
            except TelegramError as body_exc:
                if body_exc.ambiguous and not body_exc.retryable and body_exc.http_status == 500:
                    passed.append("truncated HTTPError body preserves sendMessage ambiguity")
                else:
                    failed.append("truncated HTTPError body preserves sendMessage ambiguity")
        finally:
            globals()["_OPENER"] = original_opener
        # End-to-end: an unreadable 5xx body must quarantine the delivery and
        # must not consume the retry budget or invoke a second send attempt.
        previous_send_impl = globals()["_send_one"]
        globals()["_send_one"] = original_send
        globals()["_OPENER"] = _BrokenHTTPErrorOpener()
        try:
            ambiguous_result = send_message("ambiguous HTTPError body", dedupe_key="ambiguous-http-error-body-e2e")
            conn = _db()
            ambiguous_delivery = conn.execute("SELECT status FROM deliveries WHERE dedupe_key='ambiguous-http-error-body-e2e'").fetchone()
            ambiguous_part = conn.execute("SELECT status FROM delivery_parts WHERE dedupe_key='ambiguous-http-error-body-e2e' AND part_no=0").fetchone()
            conn.close()
            if (ambiguous_result.get("status") == "DELIVERY_UNKNOWN"
                    and ambiguous_result.get("quarantine_persisted") is True
                    and ambiguous_delivery and ambiguous_delivery["status"] == "UNKNOWN"
                    and ambiguous_part and ambiguous_part["status"] == "UNKNOWN"):
                passed.append("truncated HTTPError body is quarantined end-to-end without retry")
            else:
                failed.append("truncated HTTPError body is quarantined end-to-end without retry")
        finally:
            globals()["_OPENER"] = original_opener
            globals()["_send_one"] = previous_send_impl
        # A heartbeat thread startup failure must release the persistent send mutex and counter.
        original_thread_class = threading.Thread
        class _FailingStartThread:
            def __init__(self, *args, **kwargs): pass
            def start(self): raise RuntimeError("injected heartbeat start failure")
        try:
            threading.Thread = _FailingStartThread
            try:
                _send_one("heartbeat start failure")
            except RuntimeError:
                pass
            conn = _db()
            send_lock_row = conn.execute("SELECT value FROM metadata WHERE key='telegram_send_lock'").fetchone()
            conn.close()
            if send_lock_row is None and _ACTIVE_SENDS == 0:
                passed.append("send heartbeat startup failure releases lock and active counter")
            else:
                failed.append("send heartbeat startup failure releases lock and active counter")
        finally:
            threading.Thread = original_thread_class
        # Worker startup failure is surfaced to the Future while the durable job remains queued.
        original_worker_start = globals()["start_delivery_worker"]
        try:
            globals()["start_delivery_worker"] = lambda: {"started": False, "reason": "injected startup failure"}
            async_future = send_message_async("worker startup failure test", dedupe_key="worker-start-failure-test")
            async_result = async_future.result(timeout=1)
            conn = _db(); async_row = conn.execute("SELECT status FROM notification_queue WHERE dedupe_key='worker-start-failure-test'").fetchone(); conn.close()
            if async_result.get("status") == "QUEUED_WORKER_UNAVAILABLE" and async_result.get("persisted") is True and async_row and async_row["status"] == "QUEUED":
                passed.append("async worker startup failure surfaced with durable queue retained")
            else: failed.append("async worker startup failure surfaced with durable queue retained")
        finally:
            globals()["start_delivery_worker"] = original_worker_start
        # Corrupt polling lease values must be recoverable, not crash the listener.
        conn = _db(); conn.execute("INSERT INTO metadata(key,value) VALUES('telegram_poll_owner',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", ('{"owner":"broken","until":"NaN"}',)); conn.close()
        poll_recovery_owner = uuid.uuid4().hex
        if _poll_lock_acquire(poll_recovery_owner):
            passed.append("malformed polling lease recovery")
            _poll_lock_release(poll_recovery_owner)
        else: failed.append("malformed polling lease recovery")
        # Version metadata and outbound User-Agent must stay synchronized.
        try:
            import ast as _ast
            _tree = _ast.parse(Path(__file__).read_text(encoding="utf-8"))
            _version_node = next(n for n in _tree.body if isinstance(n, _ast.Assign) and any(isinstance(t, _ast.Name) and t.id == "VERSION" for t in n.targets))
            _version_value = _ast.literal_eval(_version_node.value)
            _source_text = Path(__file__).read_text(encoding="utf-8")
            _ua_ok = (f"KRYPTOMAN-Telegram/{_version_value}" in _source_text
                      or 'f"KRYPTOMAN-Telegram/{VERSION}"' in _source_text)
            if _version_value == VERSION and _ua_ok:
                passed.append("module version matches outbound User-Agent")
            else:
                failed.append("module version matches outbound User-Agent")
        except Exception:
            failed.append("module version matches outbound User-Agent")
        # A truncated HTTP response after sendMessage is ambiguous, never retry-safe.
        class TruncatedResponse(FakeResponse):
            def read(self, n=-1):
                raise http.client.IncompleteRead(b'{"ok":', 20)
        class TruncatedOpener:
            def open(self, *args, **kwargs): return TruncatedResponse()
        globals()["_OPENER"] = TruncatedOpener()
        try:
            try:
                _api("sendMessage", {"chat_id": _CHAT_ID, "text": "truncated"})
                failed.append("truncated sendMessage response is quarantined")
            except TelegramError as exc:
                if exc.ambiguous and not exc.retryable:
                    passed.append("truncated sendMessage response is quarantined")
                else:
                    failed.append("truncated sendMessage response is quarantined")
        finally:
            globals()["_OPENER"] = original_opener

        stale_q = _queue_put("stale queue lease", "stale-queue-lease-test")
        stale_owner = uuid.uuid4().hex
        conn = _db()
        conn.execute("UPDATE notification_queue SET status='PROCESSING',owner_token=?,lease_until=? WHERE queue_id=?",
                     (stale_owner, time.time()-1, stale_q["queue_id"]))
        conn.close()
        if (not _queue_renew_lease(stale_q["queue_id"], stale_owner)
                and not _queue_finish(stale_q["queue_id"], stale_owner, {"sent": False, "status": "FAILED"})):
            passed.append("expired queue lease cannot be resurrected by stale owner")
        else:
            failed.append("expired queue lease cannot be resurrected by stale owner")

        expired_poll_owner = uuid.uuid4().hex
        new_poll_owner = uuid.uuid4().hex
        conn = _db()
        conn.execute("INSERT INTO metadata(key,value) VALUES('telegram_poll_owner',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                     (json.dumps({"owner": expired_poll_owner, "until": time.time()-1}),))
        conn.close()
        stale_refused = not _poll_lock_acquire(expired_poll_owner)
        takeover_ok = _poll_lock_acquire(new_poll_owner)
        if stale_refused and takeover_ok:
            passed.append("expired polling lease fences old owner and permits takeover")
            _poll_lock_release(new_poll_owner)
        else:
            failed.append("expired polling lease fences old owner and permits takeover")
            if takeover_ok: _poll_lock_release(new_poll_owner)

        original_reply = globals()["_reply"]
        original_authorized = globals()["_authorized_update"]
        try:
            globals()["_authorized_update"] = lambda message, chat_id: True
            globals()["_reply"] = lambda *a, **k: {"sent": False, "status": "UNKNOWN"}
            handled_unknown = _handle_update({"update_id": 91010, "message": {"chat": {"id": 12345, "type": "private"}, "from": {"id": 12345}, "text": "/ping"}})
            if handled_unknown:
                passed.append("UNKNOWN command reply completes inbox processing")
            else:
                failed.append("UNKNOWN command reply completes inbox processing")
        finally:
            globals()["_reply"] = original_reply
            globals()["_authorized_update"] = original_authorized

        bad_db = Path(str(test_db) + ".corrupt")
        bad_db.write_bytes(b"not a sqlite database")
        previous_path = _DB_PATH
        before_connections = _ACTIVE_DB_CONNECTIONS
        _DB_PATH = bad_db
        try:
            try:
                _db()
                failed.append("SQLite initialization failure closes tracked connection")
            except sqlite3.DatabaseError:
                if _ACTIVE_DB_CONNECTIONS == before_connections:
                    passed.append("SQLite initialization failure closes tracked connection")
                else:
                    failed.append("SQLite initialization failure closes tracked connection")
        finally:
            _DB_PATH = previous_path
            bad_db.unlink(missing_ok=True)

        # A short polling lease and short claim must both be renewed during long /status work.
        heartbeat_owner = uuid.uuid4().hex
        if _poll_lock_acquire(heartbeat_owner):
            heartbeat_update = 91008
            _persist_inbound_update({"update_id": heartbeat_update, "message": {"text": "/status"}}, heartbeat_owner)
            heartbeat_claim = uuid.uuid4().hex
            conn = _db()
            conn.execute("UPDATE inbound_updates SET status='PROCESSING',claim_owner=?,claim_until=? WHERE update_id=?",
                         (heartbeat_claim, time.time()+0.12, heartbeat_update))
            conn.execute("UPDATE metadata SET value=? WHERE key='telegram_poll_owner'",
                         (json.dumps({"owner": heartbeat_owner, "until": time.time()+0.12}),))
            conn.close()
            hb = _start_claim_heartbeat(heartbeat_owner, heartbeat_update, heartbeat_claim, interval=0.03)
            time.sleep(0.22)
            hb[0].set(); hb[1].join(timeout=1.0)
            conn = _db()
            hb_row = conn.execute("SELECT claim_until FROM inbound_updates WHERE update_id=? AND claim_owner=?",
                                  (heartbeat_update, heartbeat_claim)).fetchone()
            poll_row = conn.execute("SELECT value FROM metadata WHERE key='telegram_poll_owner'").fetchone()
            conn.close()
            poll_record = _lock_record(poll_row[0]) if poll_row else {}
            if (hb[2]["owned"] and hb_row and float(hb_row["claim_until"]) > time.time()
                    and poll_record.get("owner") == heartbeat_owner and poll_record.get("until", 0) > time.time()):
                passed.append("long-running status provider renews polling lease and inbox claim")
            else:
                failed.append("long-running status provider renews polling lease and inbox claim")
            _poll_lock_release(heartbeat_owner)
        else:
            failed.append("long-running status provider renews polling lease and inbox claim")
        # A heartbeat must stop if either owner token is lost; it must not resurrect another process's lease.
        lost_owner = uuid.uuid4().hex
        if _poll_lock_acquire(lost_owner):
            lost_update = 91009
            _persist_inbound_update({"update_id": lost_update, "message": {"text": "/status"}}, lost_owner)
            lost_claim = uuid.uuid4().hex
            conn = _db()
            conn.execute("UPDATE inbound_updates SET status='PROCESSING',claim_owner=?,claim_until=? WHERE update_id=?",
                         (lost_claim, time.time()+30, lost_update))
            conn.execute("UPDATE metadata SET value=? WHERE key='telegram_poll_owner'",
                         (json.dumps({"owner": 'replacement-owner', "until": time.time()+90}),))
            conn.close()
            lost_hb = _start_claim_heartbeat(lost_owner, lost_update, lost_claim, interval=0.03)
            time.sleep(0.10)
            lost_hb[0].set(); lost_hb[1].join(timeout=1.0)
            conn = _db()
            lost_row = conn.execute("SELECT claim_until FROM inbound_updates WHERE update_id=? AND claim_owner=?",
                                    (lost_update, lost_claim)).fetchone()
            conn.close()
            if not lost_hb[2]["owned"] and lost_row and float(lost_row["claim_until"]) > time.time()-0.05:
                passed.append("heartbeat stops without resurrecting lost polling ownership")
            else:
                failed.append("heartbeat stops without resurrecting lost polling ownership")
            conn = _db(); conn.execute("DELETE FROM metadata WHERE key='telegram_poll_owner'"); conn.close()
        else:
            failed.append("heartbeat stops without resurrecting lost polling ownership")
        # Poll owner checks reject non-object and malformed lease payloads safely.
        conn = _db(); conn.execute("INSERT INTO metadata(key,value) VALUES('telegram_poll_owner',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", ('[]',)); conn.close()
        if not _persist_inbound_update({"update_id": 91003}, uuid.uuid4().hex):
            passed.append("malformed polling lease safely fences inbox commit")
        else: failed.append("malformed polling lease safely fences inbox commit")
        # Cleanup keeps sent dedupe keys, but removes old DONE inbox rows transactionally.
        conn = _db(); old_date = '2000-01-01T00:00:00+00:00'; conn.execute("INSERT OR REPLACE INTO inbound_updates(update_id,payload,status,created_at,updated_at) VALUES(91004,'{}','DONE',?,?)", (old_date,old_date)); conn.execute("INSERT OR REPLACE INTO processed_updates(update_id,processed_at) VALUES(91004,?)", (old_date,)); conn.execute("INSERT OR REPLACE INTO deliveries(dedupe_key,status,created_at,updated_at,message_hash) VALUES('keep-dedupe','SENT',?,?,?)", (old_date,old_date,'hash')); conn.close()
        cleanup_result = cleanup_delivery_history(keep_days=7)
        conn = _db(); inbox_gone = conn.execute("SELECT 1 FROM inbound_updates WHERE update_id=91004").fetchone() is None; dedupe_kept = conn.execute("SELECT 1 FROM deliveries WHERE dedupe_key='keep-dedupe'").fetchone() is not None; conn.close()
        if inbox_gone and dedupe_kept and cleanup_result.get("delivery_dedupe_records_preserved"):
            passed.append("safe cleanup retains delivery dedupe ledger")
        else: failed.append("safe cleanup retains delivery dedupe ledger")
        # A Future watcher observes a terminal state written by a different process.
        q_remote = _queue_put("remote completion", "remote-future-test")
        conn = _db(); conn.execute("UPDATE notification_queue SET status='SENT' WHERE queue_id=?", (q_remote['queue_id'],)); conn.close()
        remote_future = Future(); _watch_persistent_future(q_remote['queue_id'], remote_future, poll_interval=0.001, timeout=0.1)
        if remote_future.done() and remote_future.result().get("status") == "SENT":
            passed.append("cross-process Future observes durable terminal state")
        else: failed.append("cross-process Future observes durable terminal state")
        # The persistent send mutex is owner-fenced and can be reacquired after release.
        send_owner_test = _persistent_send_lock_acquire()
        _persistent_send_lock_release(send_owner_test)
        send_owner_test2 = _persistent_send_lock_acquire()
        _persistent_send_lock_release(send_owner_test2)
        if send_owner_test != send_owner_test2: passed.append("persistent send mutex release and reacquire")
        else: failed.append("persistent send mutex release and reacquire")
        # Queue priority is durable and high-priority risk events are claimed first.
        conn = _db(); conn.execute("UPDATE notification_queue SET status='SENT',owner_token=NULL,lease_until=0"); conn.close()
        low_q = _queue_put("low priority", "priority-low-test", priority=10)
        high_q = _queue_put("high priority", "priority-high-test", priority=100)
        claimed_priority = _queue_claim_one()
        if claimed_priority and claimed_priority[2] == "priority-high-test":
            passed.append("durable notification queue prioritizes urgent events")
        else:
            failed.append("durable notification queue prioritizes urgent events")
        # Position events must never be emitted from an unconfirmed scanner signal.
        unconfirmed = send_position_event("POSITION_OPENED", {"position_id":"p-test", "symbol":"BTCUSDT", "event_id":"e1"}, asynchronous=False)
        if unconfirmed.get("status") == "POSITION_NOT_CONFIRMED":
            passed.append("position monitor events require explicit user confirmation")
        else:
            failed.append("position monitor events require explicit user confirmation")
        position_button_calls = []
        original_position_send_async = globals()["send_message_async"]
        def capture_position_async(message: str, *, dedupe_key=None, disable_notification=False, priority=50, reply_markup=None):
            position_button_calls.append({"message": message, "reply_markup": reply_markup})
            f = Future(); f.set_result({"sent": False, "status": "TEST_CAPTURE"}); return f
        globals()["send_message_async"] = capture_position_async
        try:
            confirmed_payload = {"position_id": "POS-selftest-position", "symbol": "BTCUSDT",
                "direction": "SHORT", "user_confirmed_open": True, "event_id": "position-open-selftest",
                "entry_price": 100, "stop_loss": 105, "take_profit_1": 95}
            send_position_event("POSITION_OPENED", confirmed_payload, asynchronous=True)
            send_position_event("POSITION_UPDATE", {**confirmed_payload, "event_id": "position-update-selftest",
                "current_price": 99}, asynchronous=True)
        finally:
            globals()["send_message_async"] = original_position_send_async
        position_controls_ok = len(position_button_calls) == 2 and all(
            (((call.get("reply_markup") or {}).get("inline_keyboard") or [[{}]])[0][0].get("callback_data")
             == "kryptoman:monitor_stop:POS-selftest-position")
            and "🔴" in call.get("message", "")
            and "ЗАВЕРШИТЬ ОТСЛЕЖИВАНИЕ" in (((call.get("reply_markup") or {}).get("inline_keyboard") or [[{}]])[0][0].get("text", ""))
            for call in position_button_calls)
        if position_controls_ok:
            passed.append("confirmed position and live updates always carry the red stop-tracking control")
        else:
            failed.append("confirmed position and live updates always carry the red stop-tracking control")
        compact_position_update = _format_operational_event("POSITION MONITOR", "TP1_HIT", {
            "position_id":"POS-compact","symbol":"BTCUSDT","direction":"LONG",
            "entry_price":100,"current_price":105,"stop_loss":95,
            "take_profit_1":105,"take_profit_2":110,"take_profit_3":115,
            "unrealized_pnl_pct":4.2,"r_multiple":1.0,"details":"target reached"})
        if (len(compact_position_update.splitlines()) <= 9 and len(compact_position_update) <= 650
                and "🔴 ОТСЛЕЖИВАНИЕ АКТИВНО" in compact_position_update
                and "ДОСТИГНУТ TP1" in compact_position_update):
            passed.append("all live position event cards are compact and visibly active")
        else:
            failed.append("all live position event cards are compact and visibly active")
        formatted_position = _format_operational_event("POSITION MONITOR", "TP1_HIT",
            {"position_id": "pos-1", "symbol": "BTCUSDT", "take_profit_1": 105,
             "realized_pnl": 2.5, "margin_usdt": 20, "leverage": 5})
        if all(token in formatted_position for token in ("TP: 105 / — / —", "Реализовано 2.5")) and not any(token in formatted_position for token in ("Margin USDT:", "Leverage:", "Quantity:")):
            passed.append("operational events include market targets/PnL but exclude user sizing and leverage")
        else:
            failed.append("operational events include market targets/PnL but exclude user sizing and leverage")
        if "SL_HIT" in _POSITION_EVENT_PRIORITY and _POSITION_EVENT_PRIORITY["SL_HIT"] == 100:
            passed.append("stop-loss hit has a dedicated critical event type")
        else:
            failed.append("stop-loss hit has a dedicated critical event type")
        early_card = _format_operational_event("POSITION MONITOR", "EARLY_REVERSAL_WARNING", {
            "position_id":"POS-early","symbol":"NEARUSDT","direction":"SHORT",
            "entry_price":2.485,"current_price":2.490,"stop_loss":2.502,
            "details":"early momentum shift"})
        profit_card = _format_operational_event("POSITION MONITOR", "PROFIT_MILESTONE", {
            "position_id":"POS-profit","symbol":"NEARUSDT","direction":"SHORT",
            "entry_price":2.485,"current_price":2.470,"stop_loss":2.502,
            "r_multiple":0.5,"details":"consider partial profit"})
        if ("РАННИЕ ПРИЗНАКИ РАЗВОРОТА" in early_card and "ЭТО НЕ TP1" in profit_card
                and _POSITION_EVENT_PRIORITY.get("REVERSAL_WARNING", 0) > _POSITION_EVENT_PRIORITY.get("POSITION_UPDATE", 0)):
            passed.append("early reversal and partial-profit alerts have dedicated high-priority cards")
        else:
            failed.append("early reversal and partial-profit alerts have dedicated high-priority cards")
        compact_scanner = _format_operational_event("SCANNER", "ENTRY_APPROACH", {
            "scenario_id":"scenario-compact","symbol":"BTCUSDT","direction":"LONG",
            "current_price":100,"entry_zone_low":99,"entry_zone_high":101,
            "stop_loss":95,"take_profit_1":105,"take_profit_2":110,"take_profit_3":115,
            "entry_confirmation":"x"*500,"invalidation_condition":"y"*500,"details":"z"*500})
        if (len(compact_scanner.splitlines()) <= 10 and len(compact_scanner) <= 900
                and "BTCUSDT · LONG" in compact_scanner
                and "Scenario ID: scenario-compact" in compact_scanner
                and "Сценарий аналитический" in compact_scanner):
            passed.append("scanner operational alerts use compact actionable cards")
        else:
            failed.append("scanner operational alerts use compact actionable cards")
        # Volatile current-price updates must not create a new signal dedupe identity.
        base_report = {"signal_approved":True,"final_approved":True,
            "signal_status":"CANDIDATE","critic_available":True,
            "financial_scenario_valid":True,"final_status":"APPROVED",
            "scenario_id":"stable-test","symbol":"BTCUSDT","direction":"LONG","timeframe":"5m",
            "profitability_scenario":{"scenario_created":True,"approved":True,
            "signal_approved":True,"scenario_status":"APPROVED",
            "entry_price":100,"stop_loss":95,"take_profit_1":105,
            "take_profit_2":110,"take_profit_3":115,"current_price":101}}
        _, stable_key_a, stable_err_a = _build_signal_message(base_report)
        changed_report = json.loads(json.dumps(base_report)); changed_report["profitability_scenario"]["current_price"] = 103
        _, stable_key_b, stable_err_b = _build_signal_message(changed_report)
        if not stable_err_a and not stable_err_b and stable_key_a == stable_key_b:
            passed.append("signal dedupe identity ignores volatile live price")
        else:
            failed.append("signal dedupe identity ignores volatile live price")
        # MAIN v3.0 uses LONG BIAS/SHORT BIAS, timeframe_minutes, and has no
        # scenario_id field in the current report contract. Telegram must accept it.
        main_v30_report = {"signal_approved": True, "final_approved": True,
            "signal_status": "CANDIDATE", "critic_available": True,
            "financial_scenario_valid": True, "final_status": "APPROVED_WITH_WARNINGS",
            "symbol": "BTCUSDT", "direction": "LONG BIAS", "timeframe_minutes": 5,
            "profitability_scenario": {"scenario_created": True, "approved": True,
                "signal_approved": True, "scenario_status": "APPROVED",
                "entry_price": 100, "entry_zone_low": 99, "entry_zone_high": 101,
                "stop_loss": 95, "take_profit_1": 105, "take_profit_2": 110,
                "take_profit_3": 115, "reward_to_risk": 2.0, "quantity": 0.01,
                "margin_usdt": 2.0, "leverage": 5, "entry_confirmation": "close above zone",
                "invalidation_condition": "close below stop"}}
        main_message, main_key, main_error = _build_signal_message(main_v30_report)
        if (main_error is None and main_key and "🟣 BTCUSDT — ИТОГОВЫЙ СИГНАЛ" in main_message
                and "LONG" in main_message
                and "Зона лимитного входа: 99 – 101" in main_message
                and "SL: 95 | TP1: 105 | TP2: 110 | TP3: 115" in main_message
                and "Scenario ID: MAIN-" in main_message
                and "MTF: —" in main_message
                and "Net R/R (TP2): 2.000" in main_message
                and len(main_message.splitlines()) <= 16 and len(main_message) <= 1100):
            passed.append("MAIN v3.0 approved report contract is accepted and formatted")
        else:
            failed.append("MAIN v3.0 approved report contract is accepted and formatted")
        mtf_report = json.loads(json.dumps(main_v30_report))
        mtf_report["multi_timeframe_alignment"] = {
            "status": "CONFLICT", "frames_analyzed": 7, "frames_expected": 7,
            "agreement": {"long": 4, "short": 2, "neutral": 1},
            "timeframes": {"1m": {"direction": "LONG BIAS"}, "5m": {"direction": "LONG BIAS"},
                           "15m": {"direction": "SHORT BIAS"}},
        }
        mtf_report["profitability_scenario"].update({"net_profit_per_unit": 2.5, "net_loss_per_unit": 1.0})
        mtf_message, _, mtf_error = _build_signal_message(mtf_report)
        if (mtf_error is None and "🟣 BTCUSDT — ИТОГОВЫЙ СИГНАЛ" in mtf_message
                and "MTF: 15m:SHORT 5m:LONG" in mtf_message
                and "Scenario ID: MAIN-" in mtf_message):
            passed.append("unified signal card includes compact MTF direction diagnostics")
        else:
            failed.append("unified signal card includes compact MTF direction diagnostics")
        # Negative approval-gate tests: each nested/validator field is required.
        approval_mutations = [
            ("nested approved false", ("profitability_scenario", "approved"), False),
            ("nested signal_approved false", ("profitability_scenario", "signal_approved"), False),
            ("scenario_created false", ("profitability_scenario", "scenario_created"), False),
            ("nested scenario status rejected", ("profitability_scenario", "scenario_status"), "REJECTED"),
            ("top-level signal status rejected", ("signal_status",), "REJECTED"),
            ("critic unavailable", ("critic_available",), False),
            ("financial validation failed", ("financial_scenario_valid",), False),
            ("final status rejected", ("final_status",), "CRITICAL_ERRORS"),
        ]
        gate_failures = []
        for label, path, value in approval_mutations:
            mutated = json.loads(json.dumps(main_v30_report))
            target = mutated
            for component in path[:-1]:
                target = target[component]
            target[path[-1]] = value
            _, _, gate_error = _build_signal_message(mutated)
            if gate_error is None or gate_error.get("status") not in {"NOT_APPROVED", "INVALID_SCENARIO"}:
                gate_failures.append(label)
        if not gate_failures:
            passed.append("signal approval gate rejects all nested and validator contradictions")
        else:
            failed.append("signal approval gate rejects contradictions: " + ", ".join(gate_failures))
        # Unhashable or non-string final_status values must fail closed with a
        # structured INVALID_REPORT result rather than leaking TypeError.
        malformed_status_failures = []
        for malformed_status in ([], {}, ["APPROVED"], None, 123):
            mutated = json.loads(json.dumps(main_v30_report))
            mutated["final_status"] = malformed_status
            try:
                _, _, malformed_error = _build_signal_message(mutated)
                if not malformed_error or malformed_error.get("status") != "INVALID_REPORT":
                    malformed_status_failures.append(type(malformed_status).__name__)
            except Exception as exc:
                malformed_status_failures.append(type(malformed_status).__name__ + ":" + type(exc).__name__)
        if not malformed_status_failures:
            passed.append("malformed non-string final_status values fail closed without exceptions")
        else:
            failed.append("malformed final_status handling: " + ", ".join(malformed_status_failures))
        # Missing credentials must not start a watcher/worker or strand config changes.
        configured_token = _TOKEN
        _TOKEN = ""
        conn = _db()
        try:
            queue_before_unconfigured = conn.execute("SELECT COUNT(*) FROM notification_queue").fetchone()[0]
        finally:
            conn.close()
        unconfigured_future = send_message_async("must not be queued", dedupe_key="unconfigured-test")
        worker_unconfigured = start_delivery_worker()
        conn = _db()
        try:
            queue_after_unconfigured = conn.execute("SELECT COUNT(*) FROM notification_queue").fetchone()[0]
        finally:
            conn.close()
        _TOKEN = configured_token
        if (unconfigured_future.done() and unconfigured_future.result().get("status") == "NOT_CONFIGURED"
                and worker_unconfigured.get("reason") == "NOT_CONFIGURED"
                and queue_before_unconfigured == queue_after_unconfigured):
            passed.append("unconfigured async sends do not strand queue workers or configuration")
        else:
            failed.append("unconfigured async sends do not strand queue workers or configuration")
        # Blank explicit dedupe keys fail closed rather than disabling persistence.
        invalid_key_result = send_message("test", dedupe_key="   ")
        if invalid_key_result.get("status") == "INVALID_KEY":
            passed.append("blank dedupe keys are rejected")
        else:
            failed.append("blank dedupe keys are rejected")
        if _ACTIVE_DB_CONNECTIONS == 0:
            passed.append("self-test closes every tracked SQLite connection")
        else:
            failed.append(f"self-test leaked SQLite connections: {_ACTIVE_DB_CONNECTIONS}")
        # SIGNAL_NEW must use its configured urgent queue priority, not the
        # generic send_message_async default (50).
        priority_calls = []
        original_send_async = globals()["send_message_async"]
        def capture_async(message: str, *, dedupe_key=None, disable_notification=False, priority=50, reply_markup=None):
            priority_calls.append({"message": message, "dedupe_key": dedupe_key,
                                   "priority": priority, "reply_markup": reply_markup})
            f = Future(); f.set_result({"sent": False, "status": "TEST_CAPTURE"}); return f
        globals()["send_message_async"] = capture_async
        try:
            signal_future = send_scanner_event("SIGNAL_NEW", base_report, asynchronous=True)
            if (isinstance(signal_future, Future) and priority_calls
                    and priority_calls[-1]["priority"] == _SCANNER_EVENT_PRIORITY["SIGNAL_NEW"]):
                passed.append("new scanner signals retain urgent queue priority")
            else:
                failed.append("new scanner signals retain urgent queue priority")
            attached = priority_calls[-1].get("reply_markup") if priority_calls else None
            keyboard_rows = (attached or {}).get("inline_keyboard") or []
            entry_button = keyboard_rows[0][0] if len(keyboard_rows) == 1 and keyboard_rows[0] else {}
            if (entry_button.get("callback_data") == "kryptoman:watch:stable-test"
                    and "Scenario ID: stable-test" in priority_calls[-1].get("message", "")):
                passed.append("approved signal and its single follow-signal button are one Telegram queue item")
            else:
                failed.append("approved signal and its single follow-signal button are one Telegram queue item")
            if entry_button.get("text") == "ОТСЛЕЖИВАТЬ СИГНАЛ":
                passed.append("signal first offers follow-up, then actual-entry confirmation")
            else:
                failed.append("signal first offers follow-up, then actual-entry confirmation")
        finally:
            globals()["send_message_async"] = original_send_async
        # User-entered decimal prices accept a decimal comma but reject locale
        # thousands separators, zero, NaN and non-numeric text.
        if (_parse_user_entry_price("123,45") == 123.45
                and _parse_user_entry_price("0.1234") == 0.1234
                and _parse_user_entry_price("1,234.56") is None
                and _parse_user_entry_price("NaN") is None):
            passed.append("actual entry price parser accepts decimal comma and rejects ambiguous input")
        else:
            failed.append("actual entry price parser accepts decimal comma and rejects ambiguous input")
        # Inline keyboards use the same durable SQLite queue; verify the JSON
        # survives enqueue and that its identity participates in deduplication.
        keyboard = {"inline_keyboard": [[{"text": "ОТКРЫЛ СДЕЛКУ", "callback_data": "kryptoman:enter:SELFTEST"}]]}
        keyboard_queued = _queue_put("confirmation prompt", "confirmation-keyboard-selftest",
                                      priority=84, reply_markup=keyboard)
        conn = _db()
        try:
            keyboard_row = conn.execute("SELECT reply_markup_json FROM notification_queue WHERE dedupe_key=?",
                                         ("confirmation-keyboard-selftest",)).fetchone()
        finally:
            conn.close()
        keyboard_saved = json.loads(keyboard_row["reply_markup_json"]) if keyboard_row and keyboard_row["reply_markup_json"] else None
        keyboard_conflict = _queue_put("confirmation prompt", "confirmation-keyboard-selftest",
                                       priority=84, reply_markup={"inline_keyboard": []})
        if (keyboard_queued.get("queued") is True and keyboard_saved == keyboard
                and keyboard_conflict.get("status") == "KEY_CONFLICT"):
            passed.append("inline keyboard JSON is durable and included in dedupe identity")
        else:
            failed.append("inline keyboard JSON is durable and included in dedupe identity")
        # Plain-message hashes remain byte-compatible with earlier database rows.
        legacy_text = "legacy-compatible-text"
        legacy_digest = hashlib.sha256(legacy_text.encode("utf-8")).hexdigest()
        conn = _db()
        try:
            now = _utc()
            conn.execute("INSERT OR REPLACE INTO notification_queue(dedupe_key,message,message_hash,status,created_at,updated_at) VALUES(?,?,?,'SENT',?,?)",
                         ("legacy-text-selftest", legacy_text, legacy_digest, now, now))
        finally:
            conn.close()
        legacy_result = _queue_put(legacy_text, "legacy-text-selftest")
        if legacy_result.get("status") == "SENT":
            passed.append("plain-text queue dedupe remains backward-compatible")
        else:
            failed.append("plain-text queue dedupe remains backward-compatible")
    except Exception as exc:
        failed.append(f"unexpected: {type(exc).__name__}: {exc}")
    finally:
        globals()["_send_one"] = original_send
        # The worker-startup-failure test deliberately starts the shared Future
        # watcher before injecting a worker failure. Stop that test-owned thread
        # before deleting its temporary database or allowing another self_test.
        _FUTURE_WATCH_STOP.set()
        _FUTURE_WATCH_WAKE.set()
        watcher = _FUTURE_WATCH_THREAD
        if watcher is not None and watcher.is_alive() and watcher is not threading.current_thread():
            watcher.join(timeout=2.0)
        if watcher is not None and watcher.is_alive():
            failed.append("self-test left the Future watcher thread running")
        else:
            _FUTURE_WATCH_THREAD = None
            _FUTURE_WATCH_STOP.clear()
            _FUTURE_WATCH_WAKE.clear()
            passed.append("self-test stops its temporary Future watcher")
        _TOKEN, _CHAT_ID, _DB_PATH, _MAX_RETRIES, _ALLOWED_USER_IDS = old
        for suffix in ("", "-wal", "-shm"):
            try: Path(str(test_db) + suffix).unlink(missing_ok=True)
            except OSError: pass
        with _LOCK:
            _SELFTEST_OWNER_THREAD = None
            _SELFTEST_ACTIVE = False
    return {"version": VERSION, "passed": passed, "failed": failed, "skipped": skipped, "ok": not failed}


if __name__ == "__main__":
    print(json.dumps(self_test(), ensure_ascii=False, indent=2))