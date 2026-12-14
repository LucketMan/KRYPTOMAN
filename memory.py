"""
KRYPTOMAN AI — MEMORY
Deterministic Python memory layer.

Features:
- Supabase PostgreSQL storage with durable local SQLite storage.
- Local-first writes and a retryable synchronization queue.
- Backward-compatible public functions:
    get_connection()
    save_market_observation(symbol, timeframe, price, observation)
    save_knowledge(category, title, content, source_url=None,
                   source_name=None, confidence=None, metadata=None)
    get_recent_knowledge(limit=10)
- Deduplication, structured retrieval, memory health, safe archive/cleanup.
- Cleanup supports preview mode; expired low-value data is purged and critical events are losslessly compressed into local cold storage.
- No LLM/Ollama dependency and no trading/order functionality.

Environment:
    KRYPTOMAN_SUPABASE_DB_URL  PostgreSQL/Supabase connection string (optional)
    KRYPTOMAN_MEMORY_DIR  optional local data directory
    KRYPTOMAN_MEMORY_DB   optional full SQLite database path
    KRYPTOMAN_MEMORY_SYNC_ON_WRITE=1|0 (default 1)
    KRYPTOMAN_MEMORY_MAX_MB (default 512, minimum 16)
    KRYPTOMAN_MEMORY_MAX_SYNC_QUEUE (default 10000)
    KRYPTOMAN_MEMORY_CRITICAL_RESERVE_MB (default 64)
    KRYPTOMAN_MEMORY_MIN_FREE_DISK_MB (default 32)
    KRYPTOMAN_MEMORY_ARCHIVE_RETENTION_DAYS (default 180)
    KRYPTOMAN_MEMORY_OBSERVATION_RETENTION_DAYS (default 30)
    KRYPTOMAN_MEMORY_EVENT_RETENTION_DAYS (default 30)

The existing Supabase tables are expected to retain the columns used by the
original memory.py:
    market_observations(symbol, timeframe, price, observation)
    knowledge_memory(category, title, content, source_url, source_name,
                     confidence, metadata, collected_at)

This module does not create, alter, or delete Supabase tables.
"""

from __future__ import annotations

import hashlib
import zlib
import json
import logging
import math
import os
import re
import shutil
import sqlite3
import threading
import time
import contextlib
from contextlib import contextmanager
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

try:
    import psycopg
except Exception:  # psycopg is optional; local memory remains available.
    psycopg = None


LOGGER = logging.getLogger("kryptoman.memory")
MODULE_VERSION = "3.8.0"

DEFAULT_RECENT_LIMIT = 10
MAX_RECENT_LIMIT = 500
MAX_TEXT_LENGTH = 200_000
MAX_JSON_LENGTH = 2_000_000
# Hard limits for compressed cold-storage records. These protect readers from
# oversized payloads and decompression bombs without changing the DB schema.
MAX_ARCHIVE_COMPRESSED_BYTES = 16 * 1024 * 1024
MAX_ARCHIVE_UNCOMPRESSED_BYTES = 64 * 1024 * 1024
MAX_ARCHIVE_DIAGNOSTIC_ITEMS = 50  # General health/event diagnostics; migration returns up to its 1,000-row batch.
DEFAULT_MAX_ARCHIVE_SCAN = 10000
DEFAULT_STALE_DAYS = 90
DEFAULT_MAX_LOCAL_RECORDS = 100_000
# Storage lifecycle policy. Values are configurable without changing code.
DEFAULT_MAX_STORAGE_MB = 512
DEFAULT_STORAGE_WARNING_RATIO = 0.80
DEFAULT_STORAGE_CRITICAL_RATIO = 0.95
DEFAULT_ARCHIVE_RETENTION_DAYS = 180
DEFAULT_OBSERVATION_ARCHIVE_RETENTION_DAYS = 30
DEFAULT_EVENT_RETENTION_DAYS = 30
DEFAULT_MAX_EVENT_RECORDS = 20_000
DEFAULT_MAX_SYNC_QUEUE_RECORDS = 10_000
DEFAULT_CRITICAL_RESERVE_MB = 64
DEFAULT_MIN_FREE_SPACE_MB_FOR_VACUUM = 64
_SYNC_LOCK = threading.RLock()

def _bounded_archive_decompress(payload: Any, max_output: int = MAX_ARCHIVE_UNCOMPRESSED_BYTES) -> bytes:
    """Decompress one archive with strict compressed and expanded size limits."""
    if payload is None:
        raise ValueError("archive payload is empty")
    try:
        compressed_size = len(payload)
    except TypeError as exc:
        raise ValueError("archive payload has invalid type") from exc
    if compressed_size <= 0 or compressed_size > MAX_ARCHIVE_COMPRESSED_BYTES:
        raise ValueError("archive compressed payload exceeds size limit")
    limit = max(1, int(max_output))
    decoder = zlib.decompressobj()
    raw = decoder.decompress(payload, limit + 1)
    if len(raw) > limit or decoder.unconsumed_tail:
        raise ValueError("archive expanded payload exceeds size limit")
    if not decoder.eof:
        raise ValueError("archive compressed stream is incomplete")
    if decoder.unused_data:
        raise ValueError("archive contains trailing compressed data")
    remaining = limit + 1 - len(raw)
    if remaining > 0:
        tail = decoder.flush(remaining)
        raw += tail
    if len(raw) > limit:
        raise ValueError("archive expanded payload exceeds size limit")
    return raw

@contextmanager
def _cross_process_sync_lock(timeout: float = 60.0):
    """Serialize sync workers across processes without changing the DB schema."""
    _PROCESS_SYNC_LOCK_PATH.parent.mkdir(parents=True, exist_ok=True)
    handle = open(_PROCESS_SYNC_LOCK_PATH, "a+b")
    deadline = time.monotonic() + max(1.0, float(timeout))
    acquired = False
    try:
        while not acquired:
            try:
                if os.name == "nt":
                    import msvcrt
                    handle.seek(0, os.SEEK_END)
                    if handle.tell() == 0:
                        handle.write(b"0")
                        handle.flush()
                    handle.seek(0)
                    msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                acquired = True
            except (OSError, BlockingIOError):
                if time.monotonic() >= deadline:
                    raise TimeoutError("Timed out waiting for the MEMORY inter-process sync lock")
                time.sleep(0.05)
        yield
    finally:
        if acquired:
            try:
                if os.name == "nt":
                    import msvcrt
                    handle.seek(0)
                    msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
            except OSError:
                LOGGER.exception("Could not release MEMORY inter-process sync lock")
        handle.close()
_MAINTENANCE_LOCK = threading.RLock()
# Serializes local SQLite transactions and coordinates storage maintenance.
_DB_LOCK = threading.RLock()

_MEMORY_DIR = Path(
    os.getenv(
        "KRYPTOMAN_MEMORY_DIR",
        str(Path(__file__).resolve().parent / "data"),
    )
).expanduser()

_DB_PATH = Path(
    os.getenv(
        "KRYPTOMAN_MEMORY_DB",
        str(_MEMORY_DIR / "kryptoman_memory.sqlite3"),
    )
).expanduser()
_PROCESS_SYNC_LOCK_PATH = Path(str(_DB_PATH) + ".sync.lock")

_SYNC_ON_WRITE = os.getenv("KRYPTOMAN_MEMORY_SYNC_ON_WRITE", "1").strip().lower() not in {
    "0", "false", "no", "off"
}


# ---------------------------------------------------------------------------
# Common helpers
# ---------------------------------------------------------------------------

def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _json_dumps(value: Any) -> str:
    try:
        result = json.dumps(
            value,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            default=str,
            allow_nan=False,
        )
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Value cannot be serialized to JSON: {exc}") from exc

    if len(result) > MAX_JSON_LENGTH:
        raise ValueError("Serialized JSON exceeds the memory size limit")
    return result


def _normalize_text(value: Any, field: str, required: bool = False) -> Optional[str]:
    if value is None:
        if required:
            raise ValueError(f"{field} is required")
        return None

    result = str(value).strip()
    if required and not result:
        raise ValueError(f"{field} cannot be empty")
    if len(result) > MAX_TEXT_LENGTH:
        raise ValueError(f"{field} exceeds the maximum length")
    return result or None


def _stable_hash(*parts: Any) -> str:
    payload = _json_dumps(parts).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _safe_confidence(value: Any) -> Optional[float]:
    if value is None:
        return None
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError("confidence must be a number between 0 and 1") from exc
    if not 0.0 <= number <= 1.0:
        raise ValueError("confidence must be between 0 and 1")
    return number


def _ensure_parent() -> None:
    _DB_PATH.parent.mkdir(parents=True, exist_ok=True)


@contextmanager
def _local_connection():
    # A process-wide re-entrant lock makes the check/write/maintenance sequence
    # deterministic for threads. SQLite still provides cross-process locking.
    with _DB_LOCK:
        _ensure_parent()
        connection = sqlite3.connect(str(_DB_PATH), timeout=30)
        connection.row_factory = sqlite3.Row
        try:
            connection.execute("PRAGMA busy_timeout=30000")
            connection.execute("PRAGMA journal_mode=WAL")
            connection.execute("PRAGMA synchronous=FULL")
            connection.execute("PRAGMA foreign_keys=ON")
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()


def _init_local_db() -> None:
    with _local_connection() as connection:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS memory_knowledge (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                fingerprint TEXT NOT NULL UNIQUE,
                category TEXT NOT NULL,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                source_url TEXT,
                source_name TEXT,
                confidence REAL,
                utility REAL NOT NULL DEFAULT 0.5,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'active',
                metadata TEXT NOT NULL DEFAULT '{}',
                remote_synced INTEGER NOT NULL DEFAULT 0
            );

            CREATE INDEX IF NOT EXISTS idx_memory_knowledge_created
                ON memory_knowledge(created_at);
            CREATE INDEX IF NOT EXISTS idx_memory_knowledge_category
                ON memory_knowledge(category);
            CREATE INDEX IF NOT EXISTS idx_memory_knowledge_status
                ON memory_knowledge(status);

            CREATE TABLE IF NOT EXISTS memory_observations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                fingerprint TEXT NOT NULL UNIQUE,
                symbol TEXT NOT NULL,
                timeframe TEXT NOT NULL,
                price REAL,
                observation TEXT NOT NULL,
                created_at TEXT NOT NULL,
                remote_synced INTEGER NOT NULL DEFAULT 0
            );

            CREATE INDEX IF NOT EXISTS idx_memory_observations_symbol_time
                ON memory_observations(symbol, timeframe, created_at);

            CREATE TABLE IF NOT EXISTS memory_observations_archive (
                id INTEGER PRIMARY KEY,
                fingerprint TEXT NOT NULL UNIQUE,
                symbol TEXT NOT NULL,
                timeframe TEXT NOT NULL,
                price REAL,
                observation TEXT NOT NULL,
                created_at TEXT NOT NULL,
                remote_synced INTEGER NOT NULL DEFAULT 0,
                archived_at TEXT NOT NULL,
                archive_reason TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_memory_obs_archive_symbol_time
                ON memory_observations_archive(symbol, timeframe, created_at);

            CREATE TABLE IF NOT EXISTS memory_sync_queue (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                record_type TEXT NOT NULL,
                fingerprint TEXT NOT NULL,
                attempts INTEGER NOT NULL DEFAULT 0,
                last_error TEXT,
                next_attempt_at REAL NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                UNIQUE(record_type, fingerprint)
            );

            CREATE TABLE IF NOT EXISTS memory_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_time TEXT NOT NULL,
                action TEXT NOT NULL,
                details TEXT NOT NULL DEFAULT '{}'
            );

            -- Lossless, compressed cold storage for old critical events.
            -- This is a local-only table; the existing Supabase schema is untouched.
            CREATE TABLE IF NOT EXISTS memory_events_archive (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                first_event_id INTEGER NOT NULL,
                last_event_id INTEGER NOT NULL,
                event_count INTEGER NOT NULL,
                payload BLOB NOT NULL,
                payload_sha256 TEXT,
                created_at TEXT NOT NULL
            );
            """
        )
        archive_columns = {row["name"] for row in connection.execute("PRAGMA table_info(memory_events_archive)")}
        if "payload_sha256" not in archive_columns:
            connection.execute("ALTER TABLE memory_events_archive ADD COLUMN payload_sha256 TEXT")


_init_local_db()


# ---------------------------------------------------------------------------
# PostgreSQL / Supabase connection
# ---------------------------------------------------------------------------

def get_connection():
    """
    Backward-compatible PostgreSQL connection helper.
    Raises a clear error if Supabase or psycopg is unavailable.
    Local storage does not depend on this function.
    """
    database_url = (os.getenv("KRYPTOMAN_SUPABASE_DB_URL") or os.getenv("SUPABASE_DB_URL"))
    if not database_url:
        raise RuntimeError("KRYPTOMAN_SUPABASE_DB_URL is not configured")
    if psycopg is None:
        raise RuntimeError("psycopg is not installed; local memory is still available")
    return psycopg.connect(database_url, connect_timeout=10)


def _remote_available() -> bool:
    return bool(((os.getenv("KRYPTOMAN_SUPABASE_DB_URL") or os.getenv("SUPABASE_DB_URL")) or "").strip()) and psycopg is not None


def _log_event(connection: sqlite3.Connection, action: str, details: Dict[str, Any]) -> None:
    """Append an event; coalesce identical critical repeats within a short window.

    Distinct critical events are never discarded. Exact repeats are represented by
    one record with first_seen/last_seen/repeat_count to prevent log amplification.
    """
    now = _utc_now()
    serialized = _json_dumps(details)
    try:
        critical = _is_critical_event(action, details)
    except NameError:
        critical = False
    if critical:
        cutoff = (datetime.now(timezone.utc) - timedelta(minutes=5)).isoformat()
        candidates = connection.execute(
            "SELECT id,event_time,details FROM memory_events WHERE action=? AND event_time>=? ORDER BY id DESC LIMIT 100",
            (str(action), cutoff),
        ).fetchall()
        previous = None
        aggregate = None
        for candidate in candidates:
            try:
                parsed = json.loads(candidate["details"] or "{}")
            except (TypeError, ValueError):
                continue
            if not isinstance(parsed, dict):
                continue
            comparable = {key: value for key, value in parsed.items()
                          if key not in {"first_seen", "last_seen", "repeat_count"}}
            if _json_dumps(comparable) == serialized:
                previous = candidate
                aggregate = parsed
                break
        if previous is not None and aggregate is not None:
            first_seen = aggregate.get("first_seen", previous["event_time"])
            repeat_count = max(1, int(aggregate.get("repeat_count", 1))) + 1
            aggregate.update({"first_seen": first_seen, "last_seen": now, "repeat_count": repeat_count})
            connection.execute(
                "UPDATE memory_events SET event_time=?, details=? WHERE id=?",
                (now, _json_dumps(aggregate), int(previous["id"])),
            )
            return
    connection.execute(
        "INSERT INTO memory_events(event_time, action, details) VALUES (?, ?, ?)",
        (now, action, serialized),
    )


def _queue_sync(
    connection: sqlite3.Connection,
    record_type: str,
    fingerprint: str,
    error: Optional[str] = None,
) -> None:
    # No remote endpoint configured means there is nothing to synchronize.
    # If a URL is configured but the service/driver is temporarily unavailable,
    # keep the durable queue for later recovery.
    if not ((os.getenv("KRYPTOMAN_SUPABASE_DB_URL") or os.getenv("SUPABASE_DB_URL")) or "").strip():
        return
    queue_cap = _env_int("KRYPTOMAN_MEMORY_MAX_SYNC_QUEUE", DEFAULT_MAX_SYNC_QUEUE_RECORDS)
    existing = connection.execute(
        "SELECT 1 FROM memory_sync_queue WHERE record_type=? AND fingerprint=?",
        (record_type, fingerprint),
    ).fetchone()
    if existing is None:
        queued = int(connection.execute("SELECT COUNT(*) FROM memory_sync_queue").fetchone()[0])
        if queued >= queue_cap:
            # Do not lose the synchronization obligation: sync_pending() scans
            # unsynced local rows and refills available queue slots.
            LOGGER.warning("Memory sync queue is full (%s); record remains locally unsynced", queue_cap)
            return
    connection.execute(
        """
        INSERT INTO memory_sync_queue
            (
                record_type,
                fingerprint,
                attempts,
                last_error,
                next_attempt_at,
                created_at
            )
        VALUES (?, ?, 0, ?, 0, ?)
        ON CONFLICT(record_type, fingerprint) DO NOTHING
        """,
        (record_type, fingerprint, error, _utc_now()),
    )

def _jsonb(value: Any):
    """Adapt Python data to PostgreSQL JSONB."""
    try:
        from psycopg.types.json import Jsonb
        return Jsonb(value)
    except Exception:
        return json.dumps(value, ensure_ascii=False, default=str)


def _sync_one_unlocked(record_type: str, fingerprint: str) -> bool:
    """Idempotently sync one local record to the legacy Supabase schema."""
    if not _remote_available():
        return False
    if record_type not in {"knowledge", "market_observation"}:
        raise ValueError(f"Unsupported memory record type: {record_type}")

    local_version = None
    with _local_connection() as local:
        if record_type == "knowledge":
            row = local.execute(
                "SELECT * FROM memory_knowledge WHERE fingerprint=?", (fingerprint,)
            ).fetchone()
            if row is None:
                return False
            local_version = row["updated_at"]
            metadata = json.loads(row["metadata"] or "{}")
            metadata["_memory_fingerprint"] = fingerprint
            metadata["_memory_status"] = row["status"]
            payload = (row["category"], row["title"], row["content"],
                       row["source_url"], row["source_name"], row["confidence"],
                       _jsonb(metadata), row["created_at"])
        else:
            row = local.execute(
                "SELECT * FROM memory_observations WHERE fingerprint=?", (fingerprint,)
            ).fetchone()
            if row is None:
                row = local.execute(
                    "SELECT * FROM memory_observations_archive WHERE fingerprint=?",
                    (fingerprint,),
                ).fetchone()
            if row is None:
                return False
            observation = json.loads(row["observation"] or "{}")
            observation["_memory_fingerprint"] = fingerprint
            payload = (row["symbol"], row["timeframe"], row["price"],
                       _jsonb(observation))

    # The remote transaction commits before local queue acknowledgement.
    with get_connection() as remote:
        if record_type == "knowledge":
            found = remote.execute(
                """SELECT 1 FROM public.knowledge_memory
                   WHERE metadata->>'_memory_fingerprint'=%s LIMIT 1""",
                (fingerprint,),
            ).fetchone()
            if found:
                remote.execute(
                    """UPDATE public.knowledge_memory
                       SET category=%s,title=%s,content=%s,source_url=%s,
                           source_name=%s,confidence=%s,metadata=%s,collected_at=%s
                       WHERE metadata->>'_memory_fingerprint'=%s""",
                    (*payload, fingerprint),
                )
            else:
                remote.execute(
                    """INSERT INTO public.knowledge_memory
                       (category,title,content,source_url,source_name,confidence,metadata,collected_at)
                       VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""",
                    payload,
                )
        else:
            found = remote.execute(
                """SELECT 1 FROM public.market_observations
                   WHERE observation->>'_memory_fingerprint'=%s LIMIT 1""",
                (fingerprint,),
            ).fetchone()
            if not found:
                remote.execute(
                    """INSERT INTO public.market_observations
                       (symbol,timeframe,price,observation) VALUES (%s,%s,%s,%s)""",
                    payload,
                )

    with _local_connection() as local:
        if record_type == "knowledge":
            acknowledged = local.execute(
                """UPDATE memory_knowledge SET remote_synced=1
                   WHERE fingerprint=? AND updated_at=?""",
                (fingerprint, local_version),
            ).rowcount
            if not acknowledged:
                # Newer local evidence arrived during the network operation.
                # Do not count the stale payload as synchronized; keep the queue
                # obligation so sync_pending can retry the latest local version.
                local.execute(
                    "UPDATE memory_sync_queue SET next_attempt_at=0, last_error=? "
                    "WHERE record_type=? AND fingerprint=?",
                    ("local_version_changed_during_sync", record_type, fingerprint),
                )
                return False
        else:
            local.execute(
                "UPDATE memory_observations SET remote_synced=1 WHERE fingerprint=?",
                (fingerprint,),
            )
            local.execute(
                "UPDATE memory_observations_archive SET remote_synced=1 WHERE fingerprint=?",
                (fingerprint,),
            )
        local.execute(
            "DELETE FROM memory_sync_queue WHERE record_type=? AND fingerprint=?",
            (record_type, fingerprint),
        )
    return True


def _sync_one(record_type: str, fingerprint: str) -> bool:
    # Thread lock plus OS-level advisory lock protects multiple workers/processes.
    with _SYNC_LOCK, _cross_process_sync_lock():
        return _sync_one_unlocked(record_type, fingerprint)


# ---------------------------------------------------------------------------
# Local-first save operations
# ---------------------------------------------------------------------------

def save_market_observation(
    symbol,
    timeframe,
    price,
    observation,
):
    symbol = _normalize_text(symbol, "symbol", required=True).upper()
    timeframe = _normalize_text(timeframe, "timeframe", required=True)
    if not isinstance(observation, dict):
        raise ValueError("observation must be a dictionary")

    try:
        numeric_price = float(price) if price is not None else None
    except (TypeError, ValueError) as exc:
        raise ValueError("price must be numeric or None") from exc
    if numeric_price is not None:
        if not math.isfinite(numeric_price):
            raise ValueError("price must be finite")
        if numeric_price <= 0:
            raise ValueError("price must be greater than zero")

    created_at = _utc_now()
    fingerprint = _stable_hash(
        "market_observation", symbol, timeframe, numeric_price, observation
    )
    if _storage_pressure():
        try:
            enforce_storage_policy(compact=True)
        except Exception as exc:
            LOGGER.error("Automatic storage maintenance failed: %s", exc)
    if not _disk_space_safe_for_write():
        LOGGER.error("Insufficient or unknown free disk space; market observation was deferred")
        return {
            "saved": False, "inserted": False, "duplicate": False,
            "remote_synced": False, "fingerprint": fingerprint,
            "skipped": True, "reason": "insufficient_free_disk_space",
        }
    if _storage_pressure():
        LOGGER.error("Memory storage is at its critical limit; optional market observation was deferred")
        return {
            "saved": False, "inserted": False, "duplicate": False,
            "remote_synced": False, "fingerprint": fingerprint,
            "skipped": True, "reason": "local_storage_critical",
        }
    stored_observation = dict(observation)
    stored_observation.setdefault("_memory_fingerprint", fingerprint)
    stored_observation.setdefault("_memory_created_at", created_at)
    observation_json = _json_dumps(stored_observation)

    inserted = False
    with _local_connection() as connection:
        archived = connection.execute(
            "SELECT remote_synced FROM memory_observations_archive WHERE fingerprint=?",
            (fingerprint,),
        ).fetchone()
        if archived is not None:
            restored = connection.execute(
                """INSERT OR IGNORE INTO memory_observations
                   (id,fingerprint,symbol,timeframe,price,observation,created_at,remote_synced)
                   SELECT id,fingerprint,symbol,timeframe,price,observation,created_at,remote_synced
                   FROM memory_observations_archive WHERE fingerprint=?""",
                (fingerprint,),
            )
            connection.execute(
                "DELETE FROM memory_observations_archive WHERE fingerprint=?",
                (fingerprint,),
            )
            inserted = restored.rowcount > 0
            if not bool(archived["remote_synced"]):
                _queue_sync(connection, "market_observation", fingerprint)
            _log_event(
                connection, "market_observation_restored",
                {"symbol": symbol, "timeframe": timeframe, "fingerprint": fingerprint},
            )
        else:
            cursor = connection.execute(
            """
            INSERT OR IGNORE INTO memory_observations
                (fingerprint, symbol, timeframe, price, observation, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                fingerprint, symbol, timeframe, numeric_price,
                observation_json, created_at,
            ),
            )
            inserted = cursor.rowcount > 0
            if inserted:
                _queue_sync(connection, "market_observation", fingerprint)
                _log_event(
                    connection,
                    "market_observation_saved",
                    {"symbol": symbol, "timeframe": timeframe, "fingerprint": fingerprint},
                )

    remote_synced = False
    if _SYNC_ON_WRITE and _remote_available():
        try:
            remote_synced = _sync_one("market_observation", fingerprint)
        except Exception as exc:
            LOGGER.warning("Supabase observation sync deferred: %s", exc)

    return {
        "saved": True,
        "inserted": inserted,
        "duplicate": not inserted,
        "remote_synced": remote_synced,
        "fingerprint": fingerprint,
    }


def save_knowledge(
    category,
    title,
    content,
    source_url=None,
    source_name=None,
    confidence=None,
    metadata=None,
):
    category = _normalize_text(category, "category", required=True).lower()
    title = _normalize_text(title, "title", required=True)
    content = _normalize_text(content, "content", required=True)
    source_url = _normalize_text(source_url, "source_url")
    source_name = _normalize_text(source_name, "source_name")
    confidence = _safe_confidence(confidence)

    if metadata is None:
        metadata = {}
    if not isinstance(metadata, dict):
        raise ValueError("metadata must be a dictionary")

    incoming_metadata = dict(metadata)
    if any(not isinstance(key, str) for key in incoming_metadata):
        raise ValueError("metadata keys must be strings")

    utility = incoming_metadata.get("utility", 0.5)
    try:
        utility = float(utility)
    except (TypeError, ValueError) as exc:
        raise ValueError(
            "metadata.utility must be between 0 and 1"
        ) from exc

    if not math.isfinite(utility) or not 0.0 <= utility <= 1.0:
        raise ValueError("metadata.utility must be a finite number between 0 and 1")

    created_at = _utc_now()

    fingerprint = _stable_hash(
        "knowledge",
        category,
        title.casefold(),
        content.casefold(),
        source_url,
    )

    if _storage_pressure():
        try:
            enforce_storage_policy(compact=True)
        except Exception as exc:
            LOGGER.error("Automatic storage maintenance failed: %s", exc)
    is_critical = _is_critical_knowledge(category, incoming_metadata)
    inserted = False

    with _local_connection() as connection:
        # Serialize the duplicate lookup, reserve check and insert across processes.
        connection.execute("BEGIN IMMEDIATE")
        existing_fingerprint = connection.execute(
            "SELECT 1 FROM memory_knowledge WHERE fingerprint=?",
            (fingerprint,),
        ).fetchone()
        if existing_fingerprint is None:
            if not _disk_space_safe_for_write():
                LOGGER.error("Insufficient or unknown free disk space; knowledge write was deferred")
                return {"saved": False, "inserted": False, "duplicate": False,
                        "remote_synced": False, "fingerprint": fingerprint,
                        "skipped": True, "reason": "insufficient_free_disk_space"}
            if _storage_pressure() and not is_critical:
                LOGGER.error("Memory storage is at its critical limit; optional knowledge was deferred")
                return {"saved": False, "inserted": False, "duplicate": False,
                        "remote_synced": False, "fingerprint": fingerprint,
                        "skipped": True, "reason": "local_storage_critical"}
            estimated_bytes = len(category.encode("utf-8")) + len(title.encode("utf-8")) + len(content.encode("utf-8")) + len(_json_dumps(incoming_metadata).encode("utf-8")) + 4096
            if _storage_pressure() and is_critical and not _critical_reserve_available(estimated_bytes):
                LOGGER.critical("Critical memory reserve exhausted; protected record was not written")
                return {"saved": False, "inserted": False, "duplicate": False,
                        "remote_synced": False, "fingerprint": fingerprint,
                        "skipped": True, "reason": "critical_reserve_exhausted"}
        cursor = connection.execute(
            """
            INSERT OR IGNORE INTO memory_knowledge
                (
                    fingerprint,
                    category,
                    title,
                    content,
                    source_url,
                    source_name,
                    confidence,
                    utility,
                    created_at,
                    updated_at,
                    status,
                    metadata
                )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'active', '{}')
            """,
            (
                fingerprint,
                category,
                title,
                content,
                source_url,
                source_name,
                confidence,
                utility,
                created_at,
                created_at,
            ),
        )

        inserted = cursor.rowcount > 0

        if inserted:
            stored_metadata = {
                key: value
                for key, value in incoming_metadata.items()
                if not key.startswith("_memory_") and key != "utility"
            }

            stored_metadata["_memory_fingerprint"] = fingerprint
            stored_metadata["_memory_created_at"] = created_at
            stored_metadata["_memory_status"] = "active"
            stored_metadata["utility"] = utility

            connection.execute(
                """
                UPDATE memory_knowledge
                SET metadata=?
                WHERE fingerprint=?
                """,
                (_json_dumps(stored_metadata), fingerprint),
            )

            _log_event(
                connection,
                "knowledge_saved",
                {
                    "category": category,
                    "title": title,
                    "fingerprint": fingerprint,
                },
            )

        else:
            existing = connection.execute(
                """
                SELECT metadata, confidence, utility, created_at, status
                FROM memory_knowledge
                WHERE fingerprint=?
                """,
                (fingerprint,),
            ).fetchone()

            if existing is None:
                raise RuntimeError(
                    "Knowledge record disappeared during duplicate handling"
                )

            try:
                stored_metadata = json.loads(existing["metadata"] or "{}")
            except (TypeError, ValueError):
                stored_metadata = {}

            if not isinstance(stored_metadata, dict):
                stored_metadata = {}

            # Preserve protection recursively; weak duplicate metadata cannot downgrade it.
            stored_metadata = _merge_metadata_preserving_critical(
                stored_metadata, incoming_metadata
            )

            effective_utility = max(
                float(existing["utility"]),
                utility,
            )

            old_confidence = existing["confidence"]

            if old_confidence is None:
                effective_confidence = confidence
            elif confidence is None:
                effective_confidence = old_confidence
            else:
                effective_confidence = max(
                    float(old_confidence),
                    confidence,
                )

            current_status = "active"  # fresh evidence revives an archived item
            stored_metadata["_memory_fingerprint"] = fingerprint
            stored_metadata["_memory_created_at"] = existing["created_at"]
            stored_metadata["_memory_status"] = current_status
            stored_metadata["utility"] = effective_utility
            stored_metadata.pop("_memory_archived_at", None)
            stored_metadata.pop("_memory_archive_reasons", None)

            connection.execute(
                """
                UPDATE memory_knowledge
                SET updated_at=?,
                    confidence=?,
                    utility=?,
                    status='active',
                    metadata=?,
                    remote_synced=0
                WHERE fingerprint=?
                """,
                (
                    created_at,
                    effective_confidence,
                    effective_utility,
                    _json_dumps(stored_metadata),
                    fingerprint,
                ),
            )

            _log_event(
                connection,
                "knowledge_reinforced",
                {
                    "category": category,
                    "title": title,
                    "fingerprint": fingerprint,
                    "utility": effective_utility,
                },
            )

        # Both new and reinforced records must be synchronized.
        _queue_sync(connection, "knowledge", fingerprint)

    remote_synced = False

    if _SYNC_ON_WRITE and _remote_available():
        try:
            remote_synced = _sync_one("knowledge", fingerprint)
        except Exception as exc:
            LOGGER.warning(
                "Supabase knowledge sync deferred: %s",
                exc,
            )

    return {
        "saved": True,
        "inserted": inserted,
        "duplicate": not inserted,
        "remote_synced": remote_synced,
        "fingerprint": fingerprint,
    }

# ---------------------------------------------------------------------------
# Synchronization queue
# ---------------------------------------------------------------------------

def sync_pending(limit: int = 100) -> Dict[str, int]:
    """Retry pending local-to-Supabase synchronization with exponential backoff."""
    try:
        limit = max(1, min(int(limit), 1000))
    except (TypeError, ValueError) as exc:
        raise ValueError("limit must be an integer") from exc
    if not _remote_available():
        return {"attempted": 0, "synced": 0, "failed": 0}

    attempted = synced = failed = 0
    with _SYNC_LOCK:
        with _local_connection() as connection:
            queue_cap = _env_int("KRYPTOMAN_MEMORY_MAX_SYNC_QUEUE", DEFAULT_MAX_SYNC_QUEUE_RECORDS)
            queued = int(connection.execute("SELECT COUNT(*) FROM memory_sync_queue").fetchone()[0])
            slots = max(0, queue_cap - queued)
            if slots:
                missing_knowledge = connection.execute(
                    """SELECT fingerprint FROM memory_knowledge WHERE remote_synced=0
                       ORDER BY updated_at LIMIT ?""", (slots,)
                ).fetchall()
                for item in missing_knowledge:
                    _queue_sync(connection, "knowledge", item["fingerprint"])
                queued = int(connection.execute("SELECT COUNT(*) FROM memory_sync_queue").fetchone()[0])
                slots = max(0, queue_cap - queued)
            if slots:
                missing_observations = connection.execute(
                    """SELECT fingerprint FROM memory_observations WHERE remote_synced=0
                       UNION ALL
                       SELECT fingerprint FROM memory_observations_archive WHERE remote_synced=0
                       LIMIT ?""", (slots,)
                ).fetchall()
                for item in missing_observations:
                    _queue_sync(connection, "market_observation", item["fingerprint"])
            rows = connection.execute(
                """SELECT record_type,fingerprint,attempts FROM memory_sync_queue
                   WHERE next_attempt_at<=? ORDER BY id LIMIT ?""",
                (time.time(), limit),
            ).fetchall()
        for item in rows:
            attempted += 1
            record_type, fingerprint = item["record_type"], item["fingerprint"]
            attempts = int(item["attempts"]) + 1
            immediate_retry = False
            try:
                if _sync_one(record_type, fingerprint):
                    synced += 1
                    continue
                with _local_connection() as probe:
                    queued_row = probe.execute(
                        "SELECT last_error FROM memory_sync_queue WHERE record_type=? AND fingerprint=?",
                        (record_type, fingerprint),
                    ).fetchone()
                immediate_retry = bool(queued_row and queued_row["last_error"] == "local_version_changed_during_sync")
                error_message = ("local_version_changed_during_sync" if immediate_retry
                                 else "Local record not found or synchronization incomplete")
            except Exception as exc:
                error_message = f"{type(exc).__name__}: {exc}"[:2000]
                LOGGER.warning("Memory sync failed for %s: %s", fingerprint, error_message)
            failed += 1
            delay = 0 if immediate_retry else min(3600, 30 * (2 ** min(attempts - 1, 7)))
            with _local_connection() as connection:
                connection.execute(
                    """UPDATE memory_sync_queue SET attempts=?,last_error=?,next_attempt_at=?
                       WHERE record_type=? AND fingerprint=?""",
                    (attempts, error_message, time.time() + delay, record_type, fingerprint),
                )
    return {"attempted": attempted, "synced": synced, "failed": failed}


# Retrieval
# ---------------------------------------------------------------------------

def _knowledge_row_to_dict(row: sqlite3.Row) -> Dict[str, Any]:
    try:
        metadata = json.loads(row["metadata"] or "{}")
    except (TypeError, ValueError):
        metadata = {}

    return {
        "id": row["id"],
        "category": row["category"],
        "title": row["title"],
        "content": row["content"],
        "source_url": row["source_url"],
        "source_name": row["source_name"],
        "confidence": (
            float(row["confidence"]) if row["confidence"] is not None else None
        ),
        "utility": float(row["utility"]),
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
        "status": row["status"],
        "metadata": metadata,
        "remote_synced": bool(row["remote_synced"]),
    }


def get_recent_knowledge(limit=10):
    """Retrieve recent active knowledge, keeping local SQLite authoritative."""
    try:
        limit = int(limit)
    except (TypeError, ValueError):
        limit = DEFAULT_RECENT_LIMIT

    limit = max(1, min(limit, MAX_RECENT_LIMIT))

    with _local_connection() as connection:
        rows = connection.execute(
            """
            SELECT *
            FROM memory_knowledge
            WHERE status='active'
            ORDER BY created_at DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()

    results = [_knowledge_row_to_dict(row) for row in rows]

    # Check only each bounded remote candidate against local authority; never
    # load the entire local fingerprint index into process memory. Archived
    # local rows remain authoritative and suppress matching remote rows.
    known = set()

    # Supabase is only a fallback/additional source.
    # Local SQLite remains authoritative.
    if _remote_available() and len(results) < limit:
        try:
            remote_limit = min(limit * 10, 5000)

            with get_connection() as remote:
                remote_rows = remote.execute(
                    """
                    SELECT category, title, content, confidence,
                           source_url, source_name, metadata, collected_at
                    FROM public.knowledge_memory
                    ORDER BY collected_at DESC
                    LIMIT %s
                    """,
                    (remote_limit,),
                ).fetchall()

            for row in remote_rows:
                metadata = row[6]

                if isinstance(metadata, str):
                    try:
                        metadata = json.loads(metadata)
                    except (TypeError, ValueError):
                        metadata = {}

                if not isinstance(metadata, dict):
                    metadata = {}

                fingerprint = metadata.get("_memory_fingerprint")
                if not fingerprint:
                    fingerprint = _stable_hash(
                        "knowledge", str(row[0]).lower(),
                        str(row[1]).casefold(), str(row[2]).casefold(), row[4],
                    )
                remote_status = metadata.get("_memory_status", "active")

                # Never expose archived remote records.
                if remote_status != "active":
                    continue

                # Query local authority for this remote fingerprint. The remote
                # result set is capped, so memory use remains bounded.
                if fingerprint:
                    with _local_connection() as local_check:
                        exists = local_check.execute(
                            "SELECT 1 FROM memory_knowledge WHERE fingerprint=? LIMIT 1",
                            (fingerprint,),
                        ).fetchone()
                    if exists:
                        continue
                if fingerprint and fingerprint in known:
                    continue
                if fingerprint:
                    known.add(fingerprint)

                confidence = None
                if row[3] is not None:
                    try:
                        confidence = float(row[3])
                    except (TypeError, ValueError):
                        confidence = None

                try:
                    utility = float(metadata.get("utility", 0.5))
                except (TypeError, ValueError):
                    utility = 0.5

                utility = max(0.0, min(1.0, utility))

                results.append(
                    {
                        "category": row[0],
                        "title": row[1],
                        "content": row[2],
                        "confidence": confidence,
                        "source_url": row[4],
                        "source_name": row[5],
                        "metadata": metadata,
                        "created_at": (
                            str(row[7]) if row[7] is not None else None
                        ),
                        "status": "active",
                        "utility": utility,
                        "remote_synced": True,
                    }
                )

                if fingerprint:
                    known.add(fingerprint)

                if len(results) >= limit:
                    break

        except Exception as exc:
            LOGGER.warning(
                "Could not read remote knowledge; using local memory: %s",
                exc,
            )

    results.sort(
        key=lambda item: item.get("created_at") or "",
        reverse=True,
    )

    return results[:limit]

def search_knowledge(
    query: Optional[str] = None,
    category: Optional[str] = None,
    symbol: Optional[str] = None,
    limit: int = 20,
    include_archived: bool = False,
) -> List[Dict[str, Any]]:
    """Simple deterministic local search over title, content and metadata."""
    limit = max(1, min(int(limit), MAX_RECENT_LIMIT))
    clauses = []
    params: List[Any] = []

    if not include_archived:
        clauses.append("status='active'")
    if category:
        clauses.append("category=?")
        params.append(str(category).strip().lower())
    if symbol:
        clauses.append("(upper(title) LIKE ? OR upper(content) LIKE ? OR upper(metadata) LIKE ?)")
        needle = f"%{str(symbol).strip().upper()}%"
        params.extend([needle, needle, needle])
    if query:
        terms = [term.strip().lower() for term in str(query).split() if term.strip()]
        for term in terms[:12]:
            clauses.append("(lower(title) LIKE ? OR lower(content) LIKE ? OR lower(metadata) LIKE ?)")
            needle = f"%{term}%"
            params.extend([needle, needle, needle])

    sql = "SELECT * FROM memory_knowledge"
    if clauses:
        sql += " WHERE " + " AND ".join(clauses)
    sql += " ORDER BY utility DESC, created_at DESC LIMIT ?"
    params.append(limit)

    with _local_connection() as connection:
        rows = connection.execute(sql, params).fetchall()
    return [_knowledge_row_to_dict(row) for row in rows]


def get_market_observations(
    symbol: Optional[str] = None,
    timeframe: Optional[str] = None,
    limit: int = 100,
    include_archived: bool = False,
) -> List[Dict[str, Any]]:
    limit = max(1, min(int(limit), 1000))
    clauses = []
    params: List[Any] = []
    if symbol:
        clauses.append("symbol=?")
        params.append(str(symbol).strip().upper())
    if timeframe:
        clauses.append("timeframe=?")
        params.append(str(timeframe).strip())

    selected_columns = (
        "id,fingerprint,symbol,timeframe,price,observation,created_at,remote_synced"
    )
    sql = f"SELECT {selected_columns} FROM memory_observations"
    if clauses:
        sql += " WHERE " + " AND ".join(clauses)
    if include_archived:
        archive_clauses = list(clauses)
        archive_sql = f"SELECT {selected_columns} FROM memory_observations_archive"
        if archive_clauses:
            archive_sql += " WHERE " + " AND ".join(archive_clauses)
        sql = f"SELECT * FROM ({sql} UNION ALL {archive_sql})"
    sql += " ORDER BY created_at DESC LIMIT ?"
    params.append(limit)

    with _local_connection() as connection:
        rows = connection.execute(sql, params).fetchall()

    results = []
    for row in rows:
        try:
            observation = json.loads(row["observation"] or "{}")
        except (TypeError, ValueError):
            observation = {}
        results.append({
            "symbol": row["symbol"],
            "timeframe": row["timeframe"],
            "price": row["price"],
            "observation": observation,
            "created_at": row["created_at"],
            "remote_synced": bool(row["remote_synced"]),
        })
    return results


# ---------------------------------------------------------------------------
# Utility scoring and safe lifecycle management
# ---------------------------------------------------------------------------

def update_knowledge_utility(fingerprint: str, utility: float) -> bool:
    utility = float(utility)
    if not math.isfinite(utility) or not 0.0 <= utility <= 1.0:
        raise ValueError("utility must be a finite number between 0 and 1")

    with _local_connection() as connection:
        cursor = connection.execute(
            """
            UPDATE memory_knowledge
            SET utility=?, updated_at=?
            WHERE fingerprint=? AND status='active'
            """,
            (utility, _utc_now(), str(fingerprint)),
        )
        if cursor.rowcount:
            _log_event(
                connection,
                "knowledge_utility_updated",
                {"fingerprint": fingerprint, "utility": utility},
            )
        return cursor.rowcount > 0


_CRITICAL_KNOWLEDGE_CATEGORIES = {
    "signal", "signals", "signal_outcome", "signal_history", "scenario", "scenarios",
    "scenario_result", "completed_scenario", "trade", "trades", "trade_history",
    "confirmed_trade", "position", "positions", "confirmed_position",
    "forecast_error", "forecast_errors", "system_critical", "critical_event",
    "important_news", "critical_news", "whale_pattern", "important_pattern",
}


def _normalized_token(value: Any) -> str:
    token = str(value or "").strip().lower()
    token = re.sub(r"[^a-z0-9]+", "_", token).strip("_")
    return token


def _metadata_payloads(metadata: Any) -> List[Dict[str, Any]]:
    """Flatten nested metadata payloads safely (bounded depth and cycle-safe)."""
    result: List[Dict[str, Any]] = []
    seen: set = set()
    stack: List[Tuple[Any, int]] = [(metadata, 0)]
    nested_keys = ("details", "payload", "event", "metadata", "context", "data", "record")
    while stack:
        value, depth = stack.pop()
        if depth > 12:
            continue
        if isinstance(value, str):
            stripped = value.strip()
            if stripped.startswith(("{", "[")):
                try:
                    value = json.loads(stripped)
                except (TypeError, ValueError, json.JSONDecodeError):
                    continue
            else:
                continue
        if isinstance(value, list):
            marker = id(value)
            if marker in seen:
                continue
            seen.add(marker)
            for child in value:
                stack.append((child, depth + 1))
            continue
        if not isinstance(value, dict):
            continue
        marker = id(value)
        if marker in seen:
            continue
        seen.add(marker)
        result.append(value)
        for key in nested_keys:
            if key in value:
                stack.append((value[key], depth + 1))
    return result


def _severity_rank(value: Any) -> int:
    token = _normalized_token(value)
    # P0 is the highest operational priority and must be treated consistently
    # by both knowledge and event protection paths.
    return {"info": 0, "low": 0, "normal": 0, "warning": 1, "medium": 1,
            "high": 2, "important": 2, "critical": 3, "alert": 3,
            "blocker": 4, "emergency": 4, "fatal": 5,
            "p0": 5, "sev0": 5, "sev_0": 5}.get(token.replace("_", ""), -1)


def _value_contains_critical(value: Any) -> bool:
    """Return True when a nested metadata value carries a protection marker."""
    for payload in _metadata_payloads(value):
        for key in ("severity", "level", "priority", "importance"):
            if _severity_rank(payload.get(key)) >= 3:
                return True
        if any(payload.get(key) is True for key in (
            "protected", "permanent", "confirmed", "critical", "important",
            "signal_history", "trade_history", "completed_scenario",
            "forecast_error", "confirmed_trade", "confirmed_position",
            "active_position", "data_loss", "integrity_failure",
        )):
            return True
        for key in ("event_type", "action", "type", "category", "name", "code"):
            token = _normalized_token(payload.get(key))
            if token and (token in _CRITICAL_EVENT_ACTIONS or any(
                marker in token for marker in (
                    "critical", "fatal", "emergency", "recovery", "integrity_failure",
                    "data_loss", "confirmed_trade", "confirmed_position",
                    "signal_outcome", "scenario_result", "forecast_error",
                )
            )):
                return True
    return False


def _merge_metadata_preserving_critical(old: Dict[str, Any], new: Dict[str, Any]) -> Dict[str, Any]:
    """Merge metadata without allowing type changes to erase critical protection."""
    merged = dict(old)
    protected_flags = {"protected", "permanent", "confirmed", "critical", "important",
                       "signal_history", "trade_history", "completed_scenario",
                       "forecast_error", "confirmed_trade", "confirmed_position",
                       "active_position", "data_loss", "integrity_failure"}
    severity_fields = {"severity", "level", "priority", "importance"}
    discriminator_fields = {"event_type", "action", "type", "category", "name", "code"}
    for key, value in new.items():
        if not isinstance(key, str) or key.startswith("_memory_") or key == "utility":
            continue
        previous = merged.get(key)
        if key in protected_flags and previous is True:
            merged[key] = True
            continue
        if key in severity_fields and _severity_rank(previous) > _severity_rank(value):
            merged[key] = previous
            continue
        if key in discriminator_fields and previous is not None:
            if _value_contains_critical(previous) and not _value_contains_critical(value):
                merged[key] = previous
                continue
            if _is_critical_event(previous, {}) and not _is_critical_event(value, {}):
                merged[key] = previous
                continue
        if isinstance(previous, dict) and isinstance(value, dict):
            merged[key] = _merge_metadata_preserving_critical(previous, value)
            continue
        # A dict/list/string replacement can otherwise erase nested critical
        # flags. Preserve the old subtree whenever it carries protection and
        # the replacement does not carry an equally explicit protected payload.
        if previous is not None and _value_contains_critical(previous):
            if not _value_contains_critical(value):
                merged[key] = previous
                continue
            if type(previous) is not type(value):
                merged[key] = previous
                continue
        if isinstance(previous, list) and isinstance(value, list):
            combined = list(previous)
            for item in value:
                if item not in combined:
                    combined.append(item)
            merged[key] = combined
        else:
            merged[key] = value
    return merged


def _is_critical_knowledge(category: str, metadata: Dict[str, Any]) -> bool:
    """Conservatively protect trading, recovery and critical operational knowledge."""
    category_key = _normalized_token(category)
    category_tokens = set(category_key.split("_"))
    protected_tokens = {
        "signal", "signals", "scenario", "scenarios", "trade", "trades",
        "position", "positions", "forecast_error", "critical", "important",
        "system_critical", "critical_event", "important_news", "critical_news",
        "confirmed_trade", "confirmed_position", "trade_history", "signal_history",
    }
    if category_key in _CRITICAL_KNOWLEDGE_CATEGORIES or category_tokens.intersection(protected_tokens):
        return True

    for payload in _metadata_payloads(metadata):
        for severity_key in ("severity", "level", "priority", "importance"):
            if _severity_rank(payload.get(severity_key)) >= 3:
                return True
        event_types = {_normalized_token(payload.get(key)) for key in (
            "event_type", "action", "type", "category", "name", "code"
        ) if payload.get(key) is not None}
        for event_type in event_types:
            if event_type in _CRITICAL_EVENT_ACTIONS or any(
                marker in event_type for marker in (
                    "critical", "fatal", "emergency", "recovery", "integrity",
                    "data_loss", "confirmed_trade", "confirmed_position",
                    "signal_outcome", "scenario_result", "forecast_error",
                    "trade_execution", "position_open", "completed_scenario",
                )
            ):
                return True
        if any(payload.get(key) is True for key in (
            "protected", "permanent", "confirmed", "critical", "important",
            "signal_history", "trade_history", "completed_scenario", "forecast_error",
            "confirmed_trade", "confirmed_position", "active_position",
            "emergency", "trade_execution", "position_open",
        )):
            return True
        state = _normalized_token(payload.get("status", payload.get("state")))
        if state in {"open", "active", "pending", "unclosed", "confirmed_open"} and any(
            payload.get(key) for key in ("position_id", "scenario_id", "trade_id")
        ):
            return True
    return False


def _is_protected(
    metadata: Dict[str, Any],
    confidence: Optional[float],
    utility: float,
    category: Optional[str] = None,
) -> bool:
    if _is_critical_knowledge(category or "", metadata):
        return True
    if metadata.get("protected") is True or metadata.get("permanent") is True:
        return True
    if metadata.get("confirmed") is True:
        return True
    # High-confidence/high-utility knowledge is retained as long-term knowledge.
    return confidence is not None and confidence >= 0.9 and utility >= 0.8


def cleanup_memory(
    stale_days: int = DEFAULT_STALE_DAYS,
    min_utility: float = 0.15,
    max_records: int = DEFAULT_MAX_LOCAL_RECORDS,
    dry_run: bool = True,
    stale_observation_days: int = 30,
    max_observations: int = 250_000,
) -> Dict[str, Any]:
    """Archive stale records using bounded keyset-paginated batches."""
    stale_days = max(1, int(stale_days))
    min_utility = float(min_utility)
    if not math.isfinite(min_utility) or not 0.0 <= min_utility <= 1.0:
        raise ValueError("min_utility must be a finite number between 0 and 1")
    max_records = max(100, int(max_records))
    stale_observation_days = max(1, int(stale_observation_days))
    max_observations = max(1000, int(max_observations))
    cutoff = (datetime.now(timezone.utc) - timedelta(days=stale_days)).isoformat()
    observation_cutoff = (datetime.now(timezone.utc) - timedelta(days=stale_observation_days)).isoformat()
    batch_size = 250
    candidates_count = observation_candidates_count = 0
    active_count = observation_active_count = 0
    preview_items = []
    now = _utc_now()

    with _local_connection() as connection:
        active_count = int(connection.execute("SELECT COUNT(*) FROM memory_knowledge WHERE status='active'").fetchone()[0])
        observation_active_count = int(connection.execute("SELECT COUNT(*) FROM memory_observations").fetchone()[0])
        knowledge_excess = max(0, active_count - max_records)
        last_id = 0
        while True:
            rows = connection.execute(
                "SELECT id,fingerprint,category,metadata,confidence,utility,updated_at FROM memory_knowledge "
                "WHERE status='active' AND id>? ORDER BY id LIMIT ?", (last_id, batch_size)
            ).fetchall()
            if not rows:
                break
            last_id = int(rows[-1]["id"])
            selected = []
            for row in rows:
                try:
                    metadata = json.loads(row["metadata"] or "{}")
                except (TypeError, ValueError):
                    metadata = {}
                utility = float(row["utility"] or 0.0)
                confidence = row["confidence"]
                stale = row["updated_at"] < cutoff
                low_value = utility < min_utility and (confidence is None or float(confidence) < 0.75)
                if _is_protected(metadata, confidence, utility, row["category"]):
                    continue
                reasons = []
                if stale: reasons.append("stale")
                if low_value: reasons.append("low_utility")
                if reasons and knowledge_excess > 0:
                    knowledge_excess -= 1
                elif not reasons and knowledge_excess > 0:
                    reasons.append("capacity_limit")
                    knowledge_excess -= 1
                if reasons:
                    selected.append((row["fingerprint"], reasons))
            if selected:
                candidates_count += len(selected)
                for fingerprint, reasons in selected:
                    if len(preview_items) < 200:
                        preview_items.append({"record_type":"knowledge","fingerprint":fingerprint,"reasons":reasons})
                    if not dry_run:
                        row = connection.execute("SELECT metadata FROM memory_knowledge WHERE fingerprint=? AND status='active'", (fingerprint,)).fetchone()
                        if row is None: continue
                        try: metadata = json.loads(row["metadata"] or "{}")
                        except (TypeError, ValueError): metadata = {}
                        metadata["_memory_status"] = "archived"
                        metadata["_memory_archived_at"] = now
                        metadata["_memory_archive_reasons"] = reasons
                        connection.execute("UPDATE memory_knowledge SET status='archived',metadata=?,updated_at=? WHERE fingerprint=? AND status='active'", (_json_dumps(metadata),now,fingerprint))
                        _queue_sync(connection,"knowledge",fingerprint)

        observation_excess = max(0, observation_active_count - max_observations)
        last_id = 0
        while True:
            rows = connection.execute(
                "SELECT id,fingerprint,created_at FROM memory_observations WHERE id>? ORDER BY id LIMIT ?",
                (last_id,batch_size)
            ).fetchall()
            if not rows: break
            last_id = int(rows[-1]["id"])
            selected=[]
            for row in rows:
                reasons=[]
                if row["created_at"] < observation_cutoff: reasons.append("stale_observation")
                if reasons and observation_excess > 0:
                    observation_excess -= 1
                elif not reasons and observation_excess > 0:
                    reasons.append("observation_capacity"); observation_excess -= 1
                if reasons: selected.append((row["fingerprint"],reasons))
            for fingerprint,reasons in selected:
                observation_candidates_count += 1
                if len(preview_items)<200: preview_items.append({"record_type":"market_observation","fingerprint":fingerprint,"reasons":reasons})
                if not dry_run:
                    connection.execute(
                        "INSERT OR IGNORE INTO memory_observations_archive "
                        "(id,fingerprint,symbol,timeframe,price,observation,created_at,remote_synced,archived_at,archive_reason) "
                        "SELECT id,fingerprint,symbol,timeframe,price,observation,created_at,remote_synced,?,? FROM memory_observations WHERE fingerprint=?",
                        (now,",".join(reasons),fingerprint)
                    )
                    connection.execute("DELETE FROM memory_observations WHERE fingerprint=?",(fingerprint,))
        if not dry_run and (candidates_count or observation_candidates_count):
            _log_event(connection,"memory_cleanup_archived",{"count":candidates_count+observation_candidates_count,"stale_days":stale_days,"min_utility":min_utility,"max_records":max_records})

    return {"dry_run":bool(dry_run),"active_records":active_count,"active_observations":observation_active_count,
            "candidates":candidates_count+observation_candidates_count,
            "archived":0 if dry_run else candidates_count+observation_candidates_count,
            "items":preview_items,"items_truncated":candidates_count+observation_candidates_count>len(preview_items),
            "batch_size":batch_size,
            "note":"Processed with bounded keyset pagination; records are archived locally, not physically deleted."}


def restore_archived_knowledge(fingerprint: str) -> bool:
    with _local_connection() as connection:
        row = connection.execute(
            "SELECT metadata FROM memory_knowledge WHERE fingerprint=? AND status='archived'",
            (str(fingerprint),),
        ).fetchone()
        if row is None:
            return False

        try:
            metadata = json.loads(row["metadata"] or "{}")
        except (TypeError, ValueError):
            metadata = {}
        metadata["_memory_status"] = "active"
        metadata.pop("_memory_archived_at", None)
        metadata.pop("_memory_archive_reasons", None)

        connection.execute(
            """
            UPDATE memory_knowledge
            SET status='active', metadata=?, updated_at=?
            WHERE fingerprint=?
            """,
            (_json_dumps(metadata), _utc_now(), str(fingerprint)),
        )
        _queue_sync(connection, "knowledge", str(fingerprint))
        _log_event(connection, "knowledge_restored", {"fingerprint": fingerprint})
        return True


# ---------------------------------------------------------------------------
# Diagnostics and maintenance
# ---------------------------------------------------------------------------

def memory_health() -> Dict[str, Any]:
    with _local_connection() as connection:
        knowledge = connection.execute(
            "SELECT COUNT(*) FROM memory_knowledge WHERE status='active'"
        ).fetchone()[0]
        archived = connection.execute(
            "SELECT COUNT(*) FROM memory_knowledge WHERE status='archived'"
        ).fetchone()[0]
        observations = connection.execute(
            "SELECT COUNT(*) FROM memory_observations"
        ).fetchone()[0]
        archived_observations = connection.execute(
            "SELECT COUNT(*) FROM memory_observations_archive"
        ).fetchone()[0]
        pending = connection.execute(
            "SELECT COUNT(*) FROM memory_sync_queue"
        ).fetchone()[0]
        db_bytes = sum(
            candidate.stat().st_size
            for candidate in (
                _DB_PATH,
                Path(str(_DB_PATH) + "-wal"),
                Path(str(_DB_PATH) + "-shm"),
            )
            if candidate.exists()
        )
        oldest_pending = connection.execute(
            "SELECT MIN(created_at) FROM memory_sync_queue"
        ).fetchone()[0]
        event_count = connection.execute("SELECT COUNT(*) FROM memory_events").fetchone()[0]
        event_archive = connection.execute(
            "SELECT COUNT(*),COALESCE(SUM(event_count),0),COALESCE(SUM(length(payload)),0),MAX(created_at),COALESCE(SUM(CASE WHEN payload_sha256 IS NOT NULL THEN 1 ELSE 0 END),0) FROM memory_events_archive"
        ).fetchone()
        page_count = int(connection.execute("PRAGMA page_count").fetchone()[0])
        page_size = int(connection.execute("PRAGMA page_size").fetchone()[0])
        freelist_count = int(connection.execute("PRAGMA freelist_count").fetchone()[0])

    storage_files = _storage_file_bytes()
    max_storage_bytes = _max_storage_bytes()
    try:
        disk_free_bytes = shutil.disk_usage(str(_DB_PATH.parent)).free
    except OSError:
        disk_free_bytes = None

    return {
        "module_version": MODULE_VERSION,
        "local_database": str(_DB_PATH),
        "local_database_bytes": db_bytes,
        "supabase_configured": bool(((os.getenv("KRYPTOMAN_SUPABASE_DB_URL") or os.getenv("SUPABASE_DB_URL")) or "").strip()),
        "psycopg_available": psycopg is not None,
        "sync_on_write": _SYNC_ON_WRITE,
        "active_knowledge": knowledge,
        "archived_knowledge": archived,
        "market_observations": observations,
        "archived_market_observations": archived_observations,
        "pending_sync": pending,
        "oldest_pending_sync": oldest_pending,
        "database_includes_wal_shm": True,
        "max_storage_bytes": max_storage_bytes,
        "storage_usage_ratio": (storage_files["total"] / max_storage_bytes) if max_storage_bytes else None,
        "managed_backup_bytes": storage_files["backup_total"],
        "managed_backup_count": storage_files["backup_files"],
        "storage_total_bytes": storage_files["total"],
        "disk_free_bytes": disk_free_bytes,
        "event_records": event_count,
        "critical_event_archive_batches": int(event_archive[0]),
        "critical_event_archive_records": int(event_archive[1]),
        "critical_event_archive_payload_bytes": int(event_archive[2]),
        "critical_event_archive_latest_batch": event_archive[3],
        "critical_event_archive_checksum_batches": int(event_archive[4]),
        "critical_event_archive_checksum_coverage": (int(event_archive[4]) / int(event_archive[0])) if int(event_archive[0]) else 1.0,
        "critical_event_archive_average_payload_bytes": (int(event_archive[2]) / int(event_archive[0])) if int(event_archive[0]) else 0,
        "critical_event_archive_unverified_batches": max(0, int(event_archive[0]) - int(event_archive[4])),
        "sqlite_page_count": page_count,
        "sqlite_page_size": page_size,
        "sqlite_freelist_pages": freelist_count,
    }



def _env_int(name: str, default: int, minimum: int = 1) -> int:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    try:
        return max(minimum, int(raw))
    except (TypeError, ValueError):
        LOGGER.warning("Invalid %s=%r; using default %s", name, raw, default)
        return default


def _env_float(name: str, default: float, minimum: float, maximum: float) -> float:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    try:
        value = float(raw)
    except (TypeError, ValueError):
        LOGGER.warning("Invalid %s=%r; using default %s", name, raw, default)
        return default
    if not math.isfinite(value) or not minimum <= value <= maximum:
        LOGGER.warning("Out-of-range %s=%r; using default %s", name, raw, default)
        return default
    return value


def _max_storage_bytes() -> int:
    # Keep the same minimum in diagnostics, write checks and maintenance.
    return _env_int("KRYPTOMAN_MEMORY_MAX_MB", DEFAULT_MAX_STORAGE_MB, minimum=16) * 1024 * 1024


def _storage_pressure() -> bool:
    cap = _max_storage_bytes()
    critical = _env_float(
        "KRYPTOMAN_MEMORY_CRITICAL_RATIO", DEFAULT_STORAGE_CRITICAL_RATIO, 0.50, 1.0
    )
    return _storage_file_bytes()["total"] >= cap * critical


def _critical_reserve_bytes() -> int:
    return _env_int(
        "KRYPTOMAN_MEMORY_CRITICAL_RESERVE_MB",
        DEFAULT_CRITICAL_RESERVE_MB,
        minimum=1,
    ) * 1024 * 1024


def _critical_reserve_available(required_bytes: int = 0) -> bool:
    """Check projected size against cap plus reserve; caller holds write transaction."""
    cap = _max_storage_bytes()
    required = max(0, int(required_bytes))
    current = _storage_file_bytes()["total"]
    return current + required <= cap + _critical_reserve_bytes()


def _disk_space_safe_for_write() -> bool:
    try:
        minimum = _env_int("KRYPTOMAN_MEMORY_MIN_FREE_DISK_MB", 32) * 1024 * 1024
        return shutil.disk_usage(str(_DB_PATH.parent)).free >= minimum
    except OSError:
        # Unknown free-space state: fail closed for writes that may exhaust disk.
        return False


def _managed_backup_files() -> List[Path]:
    # Only rotate backups created by backup_memory()'s own default naming
    # convention. Explicit user-selected backup paths are never touched.
    pattern = f"{_DB_PATH.stem}.backup-*.sqlite3"
    try:
        return sorted(_DB_PATH.parent.glob(pattern), key=lambda item: item.stat().st_mtime)
    except OSError:
        return []


def _storage_file_bytes() -> Dict[str, int]:
    paths = {
        "database": _DB_PATH,
        "wal": Path(str(_DB_PATH) + "-wal"),
        "shm": Path(str(_DB_PATH) + "-shm"),
    }
    result = {}
    for key, path in paths.items():
        try:
            result[key] = path.stat().st_size if path.exists() else 0
        except OSError:
            result[key] = 0
    backup_files = _managed_backup_files()
    result["backup_files"] = len(backup_files)
    result["backup_total"] = 0
    for path in backup_files:
        try:
            result["backup_total"] += path.stat().st_size
        except OSError:
            pass
    result["total"] = result["database"] + result["wal"] + result["shm"] + result["backup_total"]
    return result


def _rotate_managed_backups(retention_days: int = 14, max_backups: int = 3) -> int:
    files = _managed_backup_files()
    cutoff = time.time() - max(1, int(retention_days)) * 86400
    deleted = 0
    # Expired managed backups first; then enforce a count cap.
    for path in files:
        try:
            if path.stat().st_mtime < cutoff:
                path.unlink()
                deleted += 1
        except OSError as exc:
            LOGGER.warning("Could not rotate managed memory backup %s: %s", path, exc)
    remaining = _managed_backup_files()
    for path in remaining[:max(0, len(remaining) - max(1, int(max_backups)))]:
        try:
            path.unlink()
            deleted += 1
        except OSError as exc:
            LOGGER.warning("Could not rotate managed memory backup %s: %s", path, exc)
    return deleted


def _parse_iso_timestamp(value: Optional[str]) -> Optional[datetime]:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc)
    except (TypeError, ValueError):
        return None


_CRITICAL_EVENT_ACTIONS = {
    "critical_system_failure", "system_failure", "fatal_error",
    "memory_recovery", "recovery_completed", "database_recovered",
    "integrity_failure", "integrity_check_failed", "data_loss_detected",
    "position_state_corruption", "trade_state_corruption",
}


def _is_critical_event(action: Any, details: Any) -> bool:
    """Protect critical events regardless of nested field placement."""
    payloads = _metadata_payloads(details)
    action_key = _normalized_token(action)
    event_types = {action_key} if action_key else set()
    for item in payloads:
        for key in ("event_type", "action", "type", "category", "name", "code", "event"):
            value = item.get(key)
            if isinstance(value, (str, int, float)):
                token = _normalized_token(value)
                if token:
                    event_types.add(token)
        for key in ("severity", "level", "priority", "importance"):
            severity = _normalized_token(item.get(key))
            if _severity_rank(severity) >= 3 or severity == "p0":
                return True
        if any(item.get(key) is True for key in (
            "protected", "permanent", "critical", "confirmed_trade",
            "confirmed_position", "data_loss", "integrity_failure",
            "signal_history", "trade_history", "completed_scenario",
        )):
            return True
    exact_types = {
        "critical", "system_critical", "trading_critical", "position", "positions",
        "trade", "trades", "confirmed_trade", "confirmed_position", "signal",
        "signals", "scenario", "scenarios", "recovery", "recovery_completed",
        "database_recovered", "signal_outcome", "scenario_result", "forecast_error",
    }
    markers = (
        "critical", "fatal", "emergency", "recovery", "integrity", "data_loss",
        "position_state_corruption", "trade_state_corruption", "confirmed_position",
        "confirmed_trade", "signal_outcome", "scenario_result", "forecast_error",
    )
    for token in event_types:
        if token in _CRITICAL_EVENT_ACTIONS or token in exact_types:
            return True
        if any(marker in token for marker in markers):
            return True
    return False


def _purge_expired_local_data(
    *,
    archive_retention_days: int,
    observation_retention_days: int,
    event_retention_days: int,
    max_event_records: int,
) -> Dict[str, int]:
    """Stream through local tables and purge only expired, unprotected data.

    Critical events are never discarded: expired critical rows are moved in
    bounded batches to a lossless zlib-compressed local archive before removal
    from the hot event table. Pending/unsynced records are retained.
    """
    now = datetime.now(timezone.utc)
    knowledge_cutoff = now - timedelta(days=max(1, int(archive_retention_days)))
    observation_cutoff = now - timedelta(days=max(1, int(observation_retention_days)))
    event_cutoff = now - timedelta(days=max(1, int(event_retention_days)))
    counts = {"knowledge_deleted": 0, "observations_deleted": 0,
              "events_deleted": 0, "critical_events_archived": 0, "queue_deleted": 0}
    batch_size = 250
    remote_configured = bool(((os.getenv("KRYPTOMAN_SUPABASE_DB_URL") or os.getenv("SUPABASE_DB_URL")) or "").strip())

    with _local_connection() as connection:
        # Keyset pagination avoids materializing entire archive tables in RAM.
        last_fp = ""
        while True:
            rows = connection.execute(
                """SELECT fingerprint,category,metadata,confidence,utility,updated_at,remote_synced
                   FROM memory_knowledge WHERE status='archived' AND fingerprint>? 
                   ORDER BY fingerprint LIMIT ?""", (last_fp, batch_size)
            ).fetchall()
            if not rows:
                break
            last_fp = rows[-1]["fingerprint"]
            for row in rows:
                stamp = _parse_iso_timestamp(row["updated_at"])
                if stamp is None or stamp >= knowledge_cutoff:
                    continue
                try:
                    metadata = json.loads(row["metadata"] or "{}")
                except (TypeError, ValueError):
                    metadata = {}
                if not isinstance(metadata, dict) or _is_protected(
                    metadata, row["confidence"], float(row["utility"] or 0.0), row["category"]
                ):
                    continue
                pending = connection.execute(
                    "SELECT 1 FROM memory_sync_queue WHERE record_type='knowledge' AND fingerprint=?",
                    (row["fingerprint"],),
                ).fetchone()
                if pending or (remote_configured and not bool(row["remote_synced"])):
                    continue
                counts["knowledge_deleted"] += connection.execute(
                    "DELETE FROM memory_knowledge WHERE fingerprint=? AND status='archived'",
                    (row["fingerprint"],),
                ).rowcount

        last_fp = ""
        while True:
            rows = connection.execute(
                """SELECT fingerprint,archived_at,remote_synced FROM memory_observations_archive
                   WHERE fingerprint>? ORDER BY fingerprint LIMIT ?""", (last_fp, batch_size)
            ).fetchall()
            if not rows:
                break
            last_fp = rows[-1]["fingerprint"]
            for row in rows:
                stamp = _parse_iso_timestamp(row["archived_at"])
                if stamp is None or stamp >= observation_cutoff:
                    continue
                pending = connection.execute(
                    "SELECT 1 FROM memory_sync_queue WHERE record_type='market_observation' AND fingerprint=?",
                    (row["fingerprint"],),
                ).fetchone()
                if pending or (remote_configured and not bool(row["remote_synced"])):
                    continue
                counts["observations_deleted"] += connection.execute(
                    "DELETE FROM memory_observations_archive WHERE fingerprint=?",
                    (row["fingerprint"],),
                ).rowcount

        # Expired critical events are compressed losslessly into cold storage.
        # Non-critical expired events are physically deleted. Each pass is bounded.
        last_id = 0
        while True:
            rows = connection.execute(
                "SELECT id,event_time,action,details FROM memory_events WHERE id>? ORDER BY id LIMIT ?",
                (last_id, batch_size),
            ).fetchall()
            if not rows:
                break
            last_id = int(rows[-1]["id"])
            delete_ids = []
            archive_rows = []
            for event in rows:
                stamp = _parse_iso_timestamp(event["event_time"])
                if stamp is None or stamp >= event_cutoff:
                    continue
                if _is_critical_event(event["action"], event["details"]):
                    archive_rows.append({"id": int(event["id"]), "event_time": event["event_time"],
                                         "action": event["action"], "details": event["details"]})
                else:
                    delete_ids.append(int(event["id"]))
            if archive_rows:
                # Store small bounded batches rather than one SQLite row per
                # event. Both raw and compressed payload limits are enforced;
                # event IDs remain individually verifiable inside each block.
                archive_batch = []
                archive_batch_bytes = 0
                def flush_archive_batch(batch):
                    if not batch:
                        return
                    raw = _json_dumps(batch).encode("utf-8")
                    if len(raw) > 512 * 1024:
                        raise ValueError("critical archive batch exceeds 512 KiB")
                    compressed = zlib.compress(raw, level=6)
                    if len(compressed) > MAX_ARCHIVE_COMPRESSED_BYTES:
                        raise ValueError("critical archive compressed batch exceeds configured limit")
                    ids = [int(item["id"]) for item in batch]
                    connection.execute(
                        """INSERT INTO memory_events_archive
                           (first_event_id,last_event_id,event_count,payload,payload_sha256,created_at)
                           VALUES (?,?,?,?,?,?)""",
                        (min(ids), max(ids), len(batch), sqlite3.Binary(compressed),
                         hashlib.sha256(raw).hexdigest(), _utc_now()),
                    )
                for archived_event in archive_rows:
                    encoded_size = len(_json_dumps(archived_event).encode("utf-8"))
                    if archive_batch and (len(archive_batch) >= 50 or
                                          archive_batch_bytes + encoded_size > 512 * 1024):
                        flush_archive_batch(archive_batch)
                        archive_batch = []
                        archive_batch_bytes = 0
                    if encoded_size > 512 * 1024:
                        raise ValueError("single critical event exceeds 512 KiB archive batch limit")
                    archive_batch.append(archived_event)
                    archive_batch_bytes += encoded_size
                    delete_ids.append(int(archived_event["id"]))
                flush_archive_batch(archive_batch)
                counts["critical_events_archived"] += len(archive_rows)
            for offset in range(0, len(delete_ids), 500):
                part = delete_ids[offset:offset + 500]
                marks = ",".join("?" for _ in part)
                counts["events_deleted"] += connection.execute(
                    f"DELETE FROM memory_events WHERE id IN ({marks})", part
                ).rowcount

        # Apply hot-table cap to oldest non-critical rows without loading the table.
        active_count = int(connection.execute("SELECT COUNT(*) FROM memory_events").fetchone()[0])
        excess = max(0, active_count - max(100, int(max_event_records)))
        scan_after_id = 0
        while excess > 0:
            rows = connection.execute(
                "SELECT id,action,details FROM memory_events WHERE id>? ORDER BY id LIMIT ?",
                (scan_after_id, batch_size),
            ).fetchall()
            if not rows:
                break
            scan_after_id = int(rows[-1]["id"])
            removable = [int(row["id"]) for row in rows
                         if not _is_critical_event(row["action"], row["details"])][:excess]
            for offset in range(0, len(removable), 500):
                part = removable[offset:offset + 500]
                marks = ",".join("?" for _ in part)
                deleted = connection.execute(
                    f"DELETE FROM memory_events WHERE id IN ({marks})", part
                ).rowcount
                counts["events_deleted"] += deleted
                excess -= deleted

        # A missing remote configuration is not proof that queued work is
        # obsolete. Keep durable sync obligations across offline periods and
        # configuration changes; only _sync_one_unlocked may acknowledge them.
        # Orphaned queue rows are deliberately retained for explicit repair.
        if any(counts.values()):
            _log_event(connection, "memory_storage_purge", counts)
    return counts


def enforce_storage_policy(
    *,
    max_storage_mb: Optional[int] = None,
    warning_ratio: float = DEFAULT_STORAGE_WARNING_RATIO,
    critical_ratio: float = DEFAULT_STORAGE_CRITICAL_RATIO,
    archive_retention_days: Optional[int] = None,
    observation_retention_days: Optional[int] = None,
    event_retention_days: Optional[int] = None,
    max_event_records: Optional[int] = None,
    compact: bool = True,
) -> Dict[str, Any]:
    """Bound local storage with safe retention, physical deletion and compaction.

    Protected knowledge and unsynchronized records are never sacrificed merely
    to meet a byte cap. If only protected data remains, the cap becomes a soft
    limit and the result explicitly reports storage_pressure.
    """
    if not (0.0 < warning_ratio < critical_ratio <= 1.0):
        raise ValueError("Require 0 < warning_ratio < critical_ratio <= 1")
    cap_mb = (max_storage_mb if max_storage_mb is not None else
              _env_int("KRYPTOMAN_MEMORY_MAX_MB", DEFAULT_MAX_STORAGE_MB, minimum=16))
    cap = max(16, int(cap_mb)) * 1024 * 1024
    archive_days = max(1, int(archive_retention_days or _env_int(
        "KRYPTOMAN_MEMORY_ARCHIVE_RETENTION_DAYS", DEFAULT_ARCHIVE_RETENTION_DAYS)))
    obs_days = max(1, int(observation_retention_days or _env_int(
        "KRYPTOMAN_MEMORY_OBSERVATION_RETENTION_DAYS", DEFAULT_OBSERVATION_ARCHIVE_RETENTION_DAYS)))
    event_days = max(1, int(event_retention_days or _env_int(
        "KRYPTOMAN_MEMORY_EVENT_RETENTION_DAYS", DEFAULT_EVENT_RETENTION_DAYS)))
    event_cap = max(100, int(max_event_records or _env_int(
        "KRYPTOMAN_MEMORY_MAX_EVENTS", DEFAULT_MAX_EVENT_RECORDS)))

    with _MAINTENANCE_LOCK, _DB_LOCK:
        before = _storage_file_bytes()
        ratio_before = before["total"] / cap
        # First move stale/low-value active records into the managed archive.
        # The purge phase below then applies the archive retention policy.
        archive_result = cleanup_memory(dry_run=False)
        backups_deleted = _rotate_managed_backups(
            retention_days=_env_int("KRYPTOMAN_MEMORY_BACKUP_RETENTION_DAYS", 14),
            max_backups=_env_int("KRYPTOMAN_MEMORY_MAX_BACKUPS", 3),
        )
        purge = _purge_expired_local_data(
            archive_retention_days=archive_days,
            observation_retention_days=obs_days,
            event_retention_days=event_days,
            max_event_records=event_cap,
        )
        # Compact only when useful and when enough free disk is available for
        # SQLite's temporary VACUUM copy. Otherwise leave reusable free pages.
        compact_result = {"performed": False, "bytes_reclaimed": 0,
                          "reason": "not_needed_or_disabled"}
        current = _storage_file_bytes()
        force_archive_trim = ratio_before >= critical_ratio
        should_compact = compact and (sum(purge.values()) > 0 or current["total"] >= cap * warning_ratio or force_archive_trim)
        if should_compact and _DB_PATH.exists():
            try:
                free = shutil.disk_usage(str(_DB_PATH.parent)).free
            except OSError:
                free = 0
            min_free = _env_int("KRYPTOMAN_MEMORY_VACUUM_MIN_FREE_MB", DEFAULT_MIN_FREE_SPACE_MB_FOR_VACUUM) * 1024 * 1024
            # VACUUM can need approximately one extra database-sized copy.
            required = max(min_free, current.get("database", 0) + min_free)
            if free >= required:
                try:
                    compact_result = {"performed": True, **compact_memory()}
                    compact_result["reason"] = "completed"
                except Exception as exc:
                    compact_result = {"performed": False, "reason": f"failed: {type(exc).__name__}: {exc}"}
            else:
                compact_result["reason"] = "skipped_insufficient_free_space"
        after = _storage_file_bytes()
        ratio_after = after["total"] / cap
        status = "ok"
        if ratio_after >= critical_ratio:
            status = "critical"
            LOGGER.error("KRYPTOMAN MEMORY storage critical: %.1f%% of configured cap used", ratio_after * 100)
        elif ratio_after >= warning_ratio:
            status = "warning"
            LOGGER.warning("KRYPTOMAN MEMORY storage warning: %.1f%% of configured cap used", ratio_after * 100)
        return {
            "status": status,
            "max_storage_bytes": cap,
            "bytes_before": before["total"],
            "bytes_after": after["total"],
            "usage_ratio_before": ratio_before,
            "usage_ratio_after": ratio_after,
            "files_before": before,
            "files_after": after,
            "archiving": {
                "archived": archive_result.get("archived", 0),
                "candidates": archive_result.get("candidates", 0),
            },
            "purged": purge,
            "managed_backups_deleted": backups_deleted,
            "compaction": compact_result,
            "storage_pressure": status == "critical",
            "protected_data_preserved": True,
            "sync_queue_limit": _env_int("KRYPTOMAN_MEMORY_MAX_SYNC_QUEUE", DEFAULT_MAX_SYNC_QUEUE_RECORDS),
            "critical_reserve_bytes": _critical_reserve_bytes(),
            "critical_reserve_available": _critical_reserve_available(),
            "critical_overage_limit_bytes": cap + _critical_reserve_bytes(),
            "pending_sync_rebuild_enabled": True,
            "supabase_modified": False,
            "message": ("Storage cap reached; protected or pending-sync records were retained. "
                        "Optional writes should be deferred until space is available.")
                       if status == "critical" else "Storage within configured policy.",
        }

def compact_memory() -> Dict[str, int]:
    """
    Reclaim SQLite free pages after archiving.

    This operation is explicit because VACUUM can be I/O intensive and needs
    an exclusive database lock. It never deletes logical memory records.
    """
    with _MAINTENANCE_LOCK, _DB_LOCK:
        before = sum(
            item.stat().st_size
            for item in (_DB_PATH, Path(str(_DB_PATH) + "-wal"))
            if item.exists()
        )
        connection = sqlite3.connect(str(_DB_PATH), timeout=20)
        try:
            connection.execute("PRAGMA busy_timeout=20000")
            connection.execute("PRAGMA wal_checkpoint(TRUNCATE)")
            connection.execute("VACUUM")
        finally:
            connection.close()
        after = sum(
            item.stat().st_size
            for item in (_DB_PATH, Path(str(_DB_PATH) + "-wal"))
            if item.exists()
        )
    return {"bytes_before": before, "bytes_after": after,
            "bytes_reclaimed": max(0, before - after)}


def get_memory_events_with_status(limit: int = 100) -> Dict[str, Any]:
    """Return recent events with bounded archive reads and explicit completeness."""
    limit = max(1, min(int(limit), 1000))
    decoded: Dict[int, Dict[str, Any]] = {}
    errors: List[Dict[str, Any]] = []
    errors_count = 0
    legacy_errors_count = 0
    scan_truncated = False
    archives_scanned = 0
    max_archive_scan = max(1, min(_env_int("KRYPTOMAN_MEMORY_MAX_ARCHIVE_SCAN", DEFAULT_MAX_ARCHIVE_SCAN), 100000))

    def add_error(item: Dict[str, Any], legacy: bool = False) -> None:
        nonlocal errors_count, legacy_errors_count
        errors_count += 1
        if legacy:
            legacy_errors_count += 1
        if len(errors) < MAX_ARCHIVE_DIAGNOSTIC_ITEMS:
            errors.append(item)

    with _local_connection() as connection:
        for row in connection.execute(
            "SELECT id,event_time,action,details FROM memory_events ORDER BY id DESC LIMIT ?", (limit,)
        ):
            item = dict(row)
            decoded[int(item["id"])] = item
        archives = connection.execute(
            "SELECT id,first_event_id,last_event_id,event_count,payload,payload_sha256 "
            "FROM memory_events_archive ORDER BY last_event_id DESC,id DESC"
        )
        for archive in archives:
            if archives_scanned >= max_archive_scan:
                scan_truncated = True
                break
            archives_scanned += 1
            archive_id = int(archive["id"])
            try:
                raw = _bounded_archive_decompress(archive["payload"])
                expected_digest = archive["payload_sha256"]
                if not expected_digest:
                    raise ValueError("legacy archive has no SHA-256 baseline")
                if hashlib.sha256(raw).hexdigest() != expected_digest:
                    raise ValueError("archive payload SHA-256 mismatch")
                batch = json.loads(raw.decode("utf-8"))
                if not isinstance(batch, list) or not batch:
                    raise ValueError("archive payload must be a non-empty list")
                batch_seen = set()
                batch_ids = []
                staged: Dict[int, Dict[str, Any]] = {}
                duplicate_across_storage = []
                for item in batch:
                    if not isinstance(item, dict) or not {"id", "event_time", "action", "details"}.issubset(item):
                        raise ValueError("archive event schema mismatch")
                    event_id = int(item["id"])
                    if event_id <= 0 or not _is_critical_event(str(item["action"]), item["details"]):
                        raise ValueError("invalid or non-critical event in archive")
                    if event_id in batch_seen:
                        raise ValueError(f"duplicate event id {event_id} within archive")
                    batch_seen.add(event_id)
                    batch_ids.append(event_id)
                    if event_id in decoded:
                        duplicate_across_storage.append(event_id)
                    else:
                        staged[event_id] = item
                if (len(batch_ids) != int(archive["event_count"])
                        or min(batch_ids) != int(archive["first_event_id"])
                        or max(batch_ids) != int(archive["last_event_id"])):
                    raise ValueError("archive metadata/range mismatch")
                if duplicate_across_storage:
                    for event_id in duplicate_across_storage:
                        add_error({"archive_id": archive_id, "error": f"duplicate event id {event_id} across storage"})
                else:
                    decoded.update(staged)
            except Exception as exc:
                message = f"{type(exc).__name__}: {exc}"[:300]
                add_error({"archive_id": archive_id, "error": message}, legacy="legacy archive" in message.lower())
            if len(decoded) >= limit * 2:
                scan_truncated = True
                break

    ordered = [decoded[key] for key in sorted(decoded, reverse=True)[:limit]]
    results = []
    for row in ordered:
        try:
            details = json.loads(row["details"] or "{}") if isinstance(row["details"], str) else row["details"]
        except (TypeError, ValueError):
            details = {}
            add_error({"event_id": int(row["id"]), "error": "invalid event details JSON"})
        results.append({"event_time": row["event_time"], "action": row["action"], "details": details})

    if errors_count > legacy_errors_count:
        status = "corrupted"
    elif legacy_errors_count:
        status = "unverified"
    elif scan_truncated:
        status = "partial"
    else:
        status = "complete"
    return {"events": results, "status": status, "complete": status == "complete",
            "scan_truncated": scan_truncated, "archives_scanned": archives_scanned,
            "archive_errors": errors, "archive_errors_count": errors_count,
            "archive_errors_omitted": max(0, errors_count - len(errors)),
            "archive_scan_limit": max_archive_scan}


def get_memory_events(limit: int = 100) -> List[Dict[str, Any]]:
    """Backward-compatible list API; use get_memory_events_with_status for completeness."""
    result = get_memory_events_with_status(limit)
    if not result["complete"]:
        LOGGER.error("Memory event history is incomplete: %s archive issue(s)", result["archive_errors_count"])
    return result["events"]


def upgrade_legacy_archive_checksums(
    limit: int = 1000,
    after_id: int = 0,
    retry_ids: Optional[Iterable[int]] = None,
) -> Dict[str, Any]:
    """Migrate legacy archive checksums in bounded, resumable batches.

    Run backup_memory() before the first call. Sequential migration uses
    ``after_id``. Failed archives are returned in ``failed_archive_ids`` and
    can be retried explicitly with ``retry_ids=[...]``; this avoids rescanning
    all archives merely to revisit a small set of failed records. The first
    sequential page performs a global integrity preflight. Retry pages validate
    the requested rows and their collisions locally. Keep the DB unchanged
    between sequential pages.
    """
    limit = max(1, min(int(limit), 1000))
    after_id = max(0, int(after_id))
    retry_mode = retry_ids is not None
    if retry_mode and after_id:
        raise ValueError("after_id must be 0 when retry_ids are supplied")

    requested_retry_ids: List[int] = []
    if retry_mode:
        seen_retry_ids = set()
        for value in retry_ids or []:
            try:
                archive_id = int(value)
            except (TypeError, ValueError):
                continue
            if archive_id > 0 and archive_id not in seen_retry_ids:
                seen_retry_ids.add(archive_id)
                requested_retry_ids.append(archive_id)
            if len(requested_retry_ids) >= 1000:
                break
        requested_retry_ids = requested_retry_ids[:limit]

    upgraded = failed = checked = 0
    diagnostics: List[Dict[str, Any]] = []
    failed_archive_ids: List[int] = []
    last_id = after_id

    with _MAINTENANCE_LOCK, _DB_LOCK, _local_connection() as connection:
        # Full global preflight once, at the start of a sequential session.
        # Explicit retry pages avoid rescanning unrelated archive history.
        if after_id == 0 and not retry_mode:
            precheck = verify_memory_integrity()
            # Never infer global integrity from the capped diagnostic sample.
            # The verifier scans every archive and returns an uncapped numeric
            # count for checksum-bearing archive failures. The human-readable
            # error list may remain capped without weakening this safety gate.
            bad_hashed_archive_count = int(
                precheck.get("critical_archive_hashed_errors", 0) or 0
            )
            if (precheck.get("duplicate_event_ids", 0) or bad_hashed_archive_count
                    or precheck.get("integrity_errors", 0)
                    or precheck.get("foreign_key_errors", 0)):
                remaining = int(connection.execute(
                    "SELECT COUNT(*) FROM memory_events_archive WHERE payload_sha256 IS NULL"
                ).fetchone()[0])
                return {
                    "upgraded": 0, "failed": 0, "checked": 0,
                    "remaining": remaining, "remaining_after_cursor": remaining,
                    "has_more": remaining > 0, "next_after_id": after_id,
                    "status": "blocked", "diagnostics": [],
                    "failed_archive_ids": [], "diagnostics_omitted": 0,
                    "error": "resolve existing integrity errors and create a backup before checksum migration",
                }

        remaining_before = int(connection.execute(
            "SELECT COUNT(*) FROM memory_events_archive WHERE payload_sha256 IS NULL"
        ).fetchone()[0])
        if retry_mode:
            if requested_retry_ids:
                placeholders = ",".join("?" for _ in requested_retry_ids)
                cursor = connection.execute(
                    "SELECT id,first_event_id,last_event_id,event_count,payload "
                    f"FROM memory_events_archive WHERE payload_sha256 IS NULL AND id IN ({placeholders}) ORDER BY id",
                    requested_retry_ids,
                )
            else:
                cursor = iter(())
        else:
            cursor = connection.execute(
                "SELECT id,first_event_id,last_event_id,event_count,payload FROM memory_events_archive "
                "WHERE payload_sha256 IS NULL AND id>? ORDER BY id LIMIT ?",
                (after_id, limit),
            )

        while True:
            batch = cursor.fetchmany(min(50, limit - checked)) if hasattr(cursor, "fetchmany") else []
            if not batch:
                break
            for row in batch:
                archive_id = int(row["id"])
                last_id = max(last_id, archive_id)
                checked += 1
                try:
                    raw = _bounded_archive_decompress(row["payload"])
                    decoded = json.loads(raw.decode("utf-8"))
                    if not isinstance(decoded, list) or len(decoded) != int(row["event_count"]):
                        raise ValueError("legacy archive event_count mismatch")
                    ids = []
                    for event in decoded:
                        if (not isinstance(event, dict) or
                                not {"id", "event_time", "action", "details"}.issubset(event)):
                            raise ValueError("legacy archive event schema mismatch")
                        event_id = int(event["id"])
                        if event_id <= 0 or not _is_critical_event(str(event["action"]), event["details"]):
                            raise ValueError("legacy archive contains invalid/non-critical event")
                        ids.append(event_id)
                    if (not ids or min(ids) != int(row["first_event_id"])
                            or max(ids) != int(row["last_event_id"])):
                        raise ValueError("legacy archive ID range mismatch")
                    if len(ids) != len(set(ids)):
                        raise ValueError("legacy archive contains duplicate IDs")
                    placeholders = ",".join("?" for _ in ids)
                    active_collision = connection.execute(
                        f"SELECT id FROM memory_events WHERE id IN ({placeholders}) LIMIT 1", ids
                    ).fetchone()
                    if active_collision:
                        raise ValueError(f"event ID {int(active_collision[0])} also exists in active history")

                    # Inspect every overlapping archive block, not just the
                    # first one: overlapping metadata ranges can otherwise
                    # hide a duplicate ID in a later block.
                    collisions = connection.execute(
                        "SELECT id,payload FROM memory_events_archive WHERE id<>? "
                        "AND first_event_id<=? AND last_event_id>=? ORDER BY id",
                        (archive_id, max(ids), min(ids)),
                    )
                    id_set = set(ids)
                    for collision in collisions:
                        other_raw = _bounded_archive_decompress(collision["payload"])
                        other = json.loads(other_raw.decode("utf-8"))
                        if not isinstance(other, list):
                            raise ValueError(f"overlapping archive {int(collision['id'])} has invalid payload")
                        other_ids = {int(item["id"]) for item in other
                                     if isinstance(item, dict) and "id" in item}
                        duplicate = next(iter(id_set.intersection(other_ids)), None)
                        if duplicate is not None:
                            raise ValueError(f"event ID {duplicate} also exists in archive {int(collision['id'])}")

                    cur = connection.execute(
                        "UPDATE memory_events_archive SET payload_sha256=? WHERE id=? AND payload_sha256 IS NULL",
                        (hashlib.sha256(raw).hexdigest(), archive_id),
                    )
                    upgraded += max(0, int(cur.rowcount))
                except Exception as exc:
                    failed += 1
                    failed_archive_ids.append(archive_id)
                    diagnostics.append({"archive_id": archive_id,
                                        "error_type": type(exc).__name__,
                                        "error": str(exc)[:300]})
                    LOGGER.error("Legacy archive %s was not upgraded: %s", archive_id, exc)

        remaining = int(connection.execute(
            "SELECT COUNT(*) FROM memory_events_archive WHERE payload_sha256 IS NULL"
        ).fetchone()[0])
        remaining_after_cursor = (0 if retry_mode else int(connection.execute(
            "SELECT COUNT(*) FROM memory_events_archive WHERE payload_sha256 IS NULL AND id>?",
            (last_id,),
        ).fetchone()[0]))
        has_more = (remaining_after_cursor > 0) if not retry_mode else False

    if remaining == 0 and failed == 0:
        status = "complete"
    elif failed:
        status = "needs_attention"
    elif has_more:
        status = "partial"
    elif retry_mode and remaining:
        status = "partial"
    else:
        status = "partial"
    return {
        "upgraded": upgraded, "failed": failed, "checked": checked,
        "remaining": remaining, "remaining_after_cursor": remaining_after_cursor,
        "has_more": has_more, "next_after_id": last_id,
        "remaining_before": remaining_before,
        "diagnostics": diagnostics,
        "diagnostics_omitted": 0,
        "failed_archive_ids": failed_archive_ids,
        "retry_ids_supported": True,
        "retry_ids_requested": requested_retry_ids if retry_mode else [],
        "status": status, "batch_limit": limit,
        "preflight_performed": (after_id == 0 and not retry_mode),
        "continuation_requires_unchanged_database": after_id > 0 and not retry_mode,
    }


def maintain_memory(sync_limit: int = 100) -> Dict[str, Any]:
    """Run synchronization and bounded local-storage lifecycle maintenance."""
    lifecycle = enforce_storage_policy()
    sync_result = sync_pending(sync_limit)
    health = memory_health()
    return {"sync": sync_result, "lifecycle": lifecycle, "health": health}


def verify_memory_integrity() -> Dict[str, Any]:
    """Verify SQLite plus global event-ID uniqueness and every archive payload."""
    archive_batches = archive_records = archive_errors = 0
    hashed_archive_errors = 0
    legacy_unverified = duplicate_event_ids = 0
    archive_error_items = []
    integrity_errors = []
    foreign_key_error_count = 0
    with _local_connection() as connection:
        for row in connection.execute("PRAGMA integrity_check"):
            if str(row[0]).lower() != "ok":
                integrity_errors.append(str(row[0])[:500])
        for _ in connection.execute("PRAGMA foreign_key_check"):
            foreign_key_error_count += 1
        page_count = int(connection.execute("PRAGMA page_count").fetchone()[0])
        page_size = int(connection.execute("PRAGMA page_size").fetchone()[0])
        # Disk-backed temporary set prevents an unbounded Python set for large histories.
        connection.execute("CREATE TEMP TABLE IF NOT EXISTS _memory_seen_event_ids (event_id INTEGER PRIMARY KEY, source TEXT NOT NULL)")
        connection.execute("DELETE FROM _memory_seen_event_ids")
        for active in connection.execute("SELECT id FROM memory_events ORDER BY id"):
            cur = connection.execute("INSERT OR IGNORE INTO _memory_seen_event_ids(event_id,source) VALUES (?, 'active')", (int(active[0]),))
            if cur.rowcount == 0:
                duplicate_event_ids += 1
        cursor = connection.execute(
            "SELECT id,first_event_id,last_event_id,event_count,payload,payload_sha256 FROM memory_events_archive ORDER BY id"
        )
        for row in cursor:
            archive_batches += 1
            try:
                raw = _bounded_archive_decompress(row["payload"])
                digest = row["payload_sha256"]
                decoded = json.loads(raw.decode("utf-8"))
                expected_count = int(row["event_count"])
                if (not isinstance(decoded, list) or not decoded or expected_count <= 0
                        or len(decoded) != expected_count):
                    raise ValueError("archive must contain a non-empty event list matching positive event_count")
                ids = []
                for event in decoded:
                    if not isinstance(event, dict) or not {"id", "event_time", "action", "details"}.issubset(event):
                        raise ValueError("archive event schema mismatch")
                    event_id = int(event["id"])
                    if event_id <= 0:
                        raise ValueError("invalid archived event id")
                    if not _is_critical_event(str(event["action"]), event["details"]):
                        raise ValueError("non-critical event found in protected archive")
                    ids.append(event_id)
                    cur = connection.execute(
                        "INSERT OR IGNORE INTO _memory_seen_event_ids(event_id,source) VALUES (?, ?)",
                        (event_id, f"archive:{int(row['id'])}"),
                    )
                    if cur.rowcount == 0:
                        duplicate_event_ids += 1
                        raise ValueError(f"duplicate event id {event_id} across active/archive storage")
                if (not ids or min(ids) != int(row["first_event_id"])
                        or max(ids) != int(row["last_event_id"])):
                    raise ValueError("archive id range mismatch or empty archive")
                if len(ids) != len(set(ids)):
                    raise ValueError("duplicate event ids inside archive batch")
                if not digest:
                    legacy_unverified += 1
                    raise ValueError("legacy archive has no SHA-256 checksum; run upgrade_legacy_archive_checksums() after backup")
                if hashlib.sha256(raw).hexdigest() != digest:
                    raise ValueError("archive payload SHA-256 mismatch")
                archive_records += len(ids)
            except Exception as exc:
                archive_errors += 1
                # Count checksum-bearing failures independently of the capped
                # diagnostics list. Migration preflight relies on this complete
                # counter, never on the first N displayed error records.
                if row["payload_sha256"]:
                    hashed_archive_errors += 1
                if len(archive_error_items) < 50:
                    archive_error_items.append({"archive_id": int(row["id"]), "error": f"{type(exc).__name__}: {exc}"[:300]})
    integrity = "ok" if not integrity_errors else "; ".join(integrity_errors[:10])
    ok = (not integrity_errors and foreign_key_error_count == 0 and archive_errors == 0
          and duplicate_event_ids == 0 and legacy_unverified == 0)
    return {"ok": ok, "integrity_check": integrity, "integrity_errors": len(integrity_errors),
            "foreign_key_errors": foreign_key_error_count, "page_count": page_count, "page_size": page_size,
            "database_bytes": page_count * page_size, "critical_archive_batches_checked": archive_batches,
            "critical_archive_records_checked": archive_records, "critical_archive_errors": archive_errors,
            "critical_archive_hashed_errors": hashed_archive_errors,
            "critical_archive_error_items": archive_error_items, "legacy_unverified_archives": legacy_unverified,
            "duplicate_event_ids": duplicate_event_ids}


def backup_memory(destination: Optional[str] = None) -> str:
    """Create a consistent SQLite backup using SQLite's online backup API."""
    managed = destination is None
    target = Path(destination).expanduser() if destination else _DB_PATH.with_name(
        f"{_DB_PATH.stem}.backup-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}.sqlite3"
    )
    if target.resolve() == _DB_PATH.resolve():
        raise ValueError("Backup destination must differ from the active database")
    if target.exists():
        raise FileExistsError(f"Backup destination already exists: {target}")
    target.parent.mkdir(parents=True, exist_ok=True)
    with _MAINTENANCE_LOCK, _DB_LOCK:
        if managed:
            _rotate_managed_backups(
                retention_days=_env_int("KRYPTOMAN_MEMORY_BACKUP_RETENTION_DAYS", 14),
                max_backups=_env_int("KRYPTOMAN_MEMORY_MAX_BACKUPS", 3),
            )
        try:
            required = (_DB_PATH.stat().st_size if _DB_PATH.exists() else 0) + \
                _env_int("KRYPTOMAN_MEMORY_MIN_FREE_DISK_MB", 32) * 1024 * 1024
            free = shutil.disk_usage(str(target.parent)).free
        except OSError as exc:
            raise OSError("Cannot verify free disk space for memory backup") from exc
        if free < required:
            raise OSError("Insufficient free disk space for a safe memory backup")
        with _local_connection() as source:
            with sqlite3.connect(str(target)) as backup:
                source.backup(backup)
        if managed:
            _rotate_managed_backups(
                retention_days=_env_int("KRYPTOMAN_MEMORY_BACKUP_RETENTION_DAYS", 14),
                max_backups=_env_int("KRYPTOMAN_MEMORY_MAX_BACKUPS", 3),
            )
    return str(target)


# Compatibility aliases for likely call styles in other project modules.
def get_knowledge_by_category(category: str, limit: int = 50) -> List[Dict[str, Any]]:
    return search_knowledge(category=category, limit=limit)


def archive_old_knowledge(
    stale_days: int = DEFAULT_STALE_DAYS,
    dry_run: bool = True,
) -> Dict[str, Any]:
    return cleanup_memory(
        stale_days=stale_days,
        dry_run=dry_run,
        stale_observation_days=365_000,
        max_observations=2_147_483_647,
    )


def run_self_tests() -> Dict[str, Any]:
    """Run non-destructive deterministic unit checks; no network or user DB writes."""
    tests = []
    def check(name: str, condition: bool) -> None:
        tests.append({"name": name, "passed": bool(condition)})
    check("critical severity precedence", _is_critical_knowledge("general", {"severity": "info", "level": "critical"}))
    check("nested critical severity", _is_critical_knowledge("general", {"details": {"payload": {"severity": "fatal"}}}))
    check("critical event nested", _is_critical_event("ordinary", {"details": {"payload": {"event_type": "recovery_completed"}}}))
    merged = _merge_metadata_preserving_critical(
        {"details": {"severity": "critical", "protected": True}},
        {"details": {"severity": "info", "protected": False}},
    )
    check("duplicate merge preserves nested protection", _is_critical_knowledge("general", merged))
    check("duplicate merge preserves severity", merged["details"]["severity"] == "critical")
    check("duplicate merge preserves flags", merged["details"]["protected"] is True)
    type_downgrade = _merge_metadata_preserving_critical(
        {"details": {"severity": "critical", "protected": True,
                      "event_type": "critical_system_failure"}},
        {"details": "ordinary"},
    )
    check("type-changing duplicate cannot erase critical subtree",
          isinstance(type_downgrade.get("details"), dict)
          and type_downgrade["details"].get("protected") is True
          and _is_critical_knowledge("general", type_downgrade))
    check("P0 knowledge is protected", _is_critical_knowledge("general", {"severity": "P0"}))
    check("P0 event is protected", _is_critical_event("ordinary", {"severity": "P0"}))
    check("SEV-0 knowledge is protected", _is_critical_knowledge("general", {"severity": "SEV-0"}))
    check("SEV-0 event is protected", _is_critical_event("ordinary", {"severity": "SEV-0"}))
    for event_name in ("emergency_shutdown", "confirmed_trade_execution",
                       "confirmed_position_open", "signal_outcome_final",
                       "scenario_result_final", "forecast_error_record"):
        check("knowledge protects " + event_name,
              _is_critical_knowledge("general", {"event_type": event_name}))
    list_downgrade = _merge_metadata_preserving_critical(
        {"details": [{"severity": "fatal", "protected": True}]},
        {"details": [{"severity": "info"}]},
    )
    check("list replacement cannot erase critical history",
          _is_critical_knowledge("general", list_downgrade))
    check("timestamp timezone normalization", _parse_iso_timestamp("2020-01-01T01:00:00+01:00") == _parse_iso_timestamp("2020-01-01T00:00:00Z"))
    check("invalid timestamp rejected", _parse_iso_timestamp("not-a-date") is None)
    check("compressed event archive round-trip", json.loads(_bounded_archive_decompress(zlib.compress(b'{"ok":true}')).decode("utf-8"))["ok"] is True)
    oversized = zlib.compress(b"x" * 1024)
    try:
        _bounded_archive_decompress(oversized, max_output=100)
        bounded_rejected = False
    except ValueError:
        bounded_rejected = True
    check("archive decompression output limit", bounded_rejected)
    try:
        _bounded_archive_decompress(zlib.compress(b"{}") + b"trailing")
        trailing_rejected = False
    except ValueError:
        trailing_rejected = True
    check("archive trailing compressed data rejected", trailing_rejected)
    failed = [item for item in tests if not item["passed"]]
    return {"ok": not failed, "passed": len(tests) - len(failed), "failed": len(failed), "tests": tests}


__all__ = [
    "get_connection",
    "save_market_observation",
    "save_knowledge",
    "get_recent_knowledge",
    "search_knowledge",
    "get_knowledge_by_category",
    "get_market_observations",
    "update_knowledge_utility",
    "cleanup_memory",
    "archive_old_knowledge",
    "restore_archived_knowledge",
    "sync_pending",
    "memory_health",
    "get_memory_events",
    "get_memory_events_with_status",
    "upgrade_legacy_archive_checksums",
    "maintain_memory",
    "verify_memory_integrity",
    "backup_memory",
    "compact_memory",
    "enforce_storage_policy",
]