"""
KRYPTOMAN AI — BLOCKCHAIN.PY v26.9

Deterministic Python-only public blockchain collector.
Networks: BTC, ETH, BNB, POL, ARB_ETH, OP_ETH, BASE_ETH, SOL, TRX, XRP.

Native transfers plus supported token-transfer events (EVM ERC-20, supported Solana SPL, TRON TRC-20).
BTC token assets do not apply. XRPL issued-currency payments are collected when validated delivered_amount metadata is available. No LLM. No trading.
Exact atomic amounts are stored as TEXT.
EVM internal traces are best-effort: Parity and Geth callTracer.
Trace events require current-block transaction membership and
a successful, identity-verified transaction receipt.
Finality depth is an operational heuristic, not consensus finality.
"""

from __future__ import annotations

import copy
import base64
import hashlib
import json
import logging
import os
import re
import sqlite3
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Any


# ============================================================================
# CONFIGURATION
# ============================================================================

VERSION = "26.9"
USER_AGENT = "KRYPTOMAN-AI-BLOCKCHAIN/26.9"

REQUEST_TIMEOUT = 20
MAX_RETRIES = 3
RETRY_BASE_DELAY = 1.0
MAX_RESPONSE_BYTES = 24_000_000
HTTP_DELAY_SECONDS = 0.10

BOOTSTRAP_BLOCKS = 3
MAX_BLOCKS_PER_NETWORK_PER_CYCLE = 20
MAX_CYCLE_SECONDS_PER_NETWORK = 45.0

REORG_CHECK_DEPTH = 12
MAX_REORG_CHECK_DEPTH = 256
MAX_REORG_SCAN_STEPS_PER_CYCLE = 64

POLL_INTERVAL_SECONDS = 30

SOLANA_GETBLOCKS_RANGE = 400
SOLANA_PARENT_LOOKBACK = 400

EVM_TRACE_ENABLED = True
EVM_TRACE_METHODS = (
    "trace_block",
    "debug_traceBlockByNumber",
)

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"

# Preserve the existing database path and history.
DATABASE_PATH = Path(os.getenv(
    "KRYPTOMAN_BLOCKCHAIN_DB",
    str(DATA_DIR / "blockchain_v21.sqlite3"),
))

NETWORK_ALIASES = {"ARB": "ARB_ETH", "OP": "OP_ETH", "BASE": "BASE_ETH"}


def _canonical_network_name(network):
    name = str(network).strip().upper()
    return NETWORK_ALIASES.get(name, name)


NETWORKS: dict[str, dict[str, Any]] = {
    "BTC": {
        "kind": "bitcoin",
        "endpoint": "https://mempool.space/api",
        "decimals": 8, "symbol": "BTC",
        "finality_depth": 6, "enabled": True,
    },
    "ETH": {
        "kind": "evm",
        "endpoint": "https://eth.api.pocket.network",
        "chain_id": 1, "decimals": 18, "symbol": "ETH",
        "finality_depth": 12, "enabled": True,
    },
    "BNB": {
        "kind": "evm",
        "endpoint": "https://bsc.api.pocket.network",
        "chain_id": 56, "decimals": 18, "symbol": "BNB",
        "finality_depth": 15, "enabled": True,
    },
    "POL": {
        "kind": "evm",
        "endpoint": "https://poly.api.pocket.network",
        "chain_id": 137, "decimals": 18, "symbol": "POL",
        "finality_depth": 128, "enabled": True,
    },
    "ARB_ETH": {
        "kind": "evm",
        "endpoint": "https://arb-one.api.pocket.network",
        "chain_id": 42161, "decimals": 18, "symbol": "ETH",
        "finality_depth": 20, "enabled": True,
    },
    "OP_ETH": {
        "kind": "evm",
        "endpoint": "https://op.api.pocket.network",
        "chain_id": 10, "decimals": 18, "symbol": "ETH",
        "finality_depth": 20, "enabled": True,
    },
    "BASE_ETH": {
        "kind": "evm",
        "endpoint": "https://base.api.pocket.network",
        "chain_id": 8453, "decimals": 18, "symbol": "ETH",
        "finality_depth": 20, "enabled": True,
    },
    "SOL": {
        "kind": "solana",
        "endpoint": "https://solana.api.pocket.network",
        "decimals": 9, "symbol": "SOL",
        "finality_depth": 32, "enabled": True,
    },
    "TRX": {
        "kind": "tron",
        "endpoint": "https://tron.api.pocket.network",
        "decimals": 6, "symbol": "TRX",
        "token_decimals": {},  # Optional verified contract->decimals overrides
        "finality_depth": 20, "enabled": True,
    },
    "XRP": {
        "kind": "xrpl",
        "endpoint": "https://xrplcluster.com/",
        "decimals": 6, "symbol": "XRP",
        "finality_depth": 1, "enabled": True,
    },
}

LOG = logging.getLogger("kryptoman.blockchain")


# ============================================================================
# EXCEPTIONS AND HELPERS
# ============================================================================

class BlockchainError(Exception):
    pass


class BlockchainAPIError(BlockchainError):
    pass


class BlockchainRPCError(BlockchainAPIError):
    def __init__(self, method, code, message, data=None):
        self.method = method
        self.code = code
        self.message = message
        self.data = data
        super().__init__(
            f"RPC {method} failed (code={code}, message={message})"
        )


class BlockchainDataError(BlockchainError):
    pass


class BlockchainMigrationError(BlockchainError):
    pass


class CycleDeadlineExceeded(BlockchainError):
    """Raised when a network cycle time budget expires mid-block."""
    pass


def _utc_now():
    return datetime.now(timezone.utc).isoformat()


def _safe_int(value, name, minimum=0):
    if isinstance(value, bool):
        raise BlockchainDataError(f"Invalid {name}")
    if isinstance(value, int):
        result = value
    elif isinstance(value, str) and re.fullmatch(
        r"[+-]?\d+", value.strip()
    ):
        result = int(value.strip())
    else:
        raise BlockchainDataError(f"Invalid {name}")
    if result < minimum:
        raise BlockchainDataError(f"Invalid {name}")
    return result


def _hex_int(value, name):
    if not isinstance(value, str) or not re.fullmatch(
        r"0x[0-9a-fA-F]+", value
    ):
        raise BlockchainDataError(f"Invalid hexadecimal {name}")
    return int(value, 16)


def _evm_trace_value(value):
    if isinstance(value, bool):
        raise BlockchainDataError("Invalid EVM trace value")
    if isinstance(value, int):
        result = value
    elif isinstance(value, str):
        value = value.strip()
        if re.fullmatch(r"0x[0-9a-fA-F]+", value):
            result = int(value, 16)
        elif re.fullmatch(r"\d+", value):
            result = int(value)
        else:
            raise BlockchainDataError("Invalid EVM trace value")
    else:
        raise BlockchainDataError("Invalid EVM trace value")
    if result < 0:
        raise BlockchainDataError("Negative EVM trace value")
    return result


def _is_hex_hash(value, length=64):
    if not isinstance(value, str):
        return False
    value = value[2:] if value.startswith("0x") else value
    return len(value) == length and bool(
        re.fullmatch(r"[0-9a-fA-F]+", value)
    )


def _base58_decode(value):
    alphabet = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
    if not isinstance(value, str) or not value:
        raise BlockchainDataError("Invalid Base58 value")
    number = 0
    for char in value:
        if char not in alphabet:
            raise BlockchainDataError("Invalid Base58 character")
        number = number * 58 + alphabet.index(char)
    body = (
        number.to_bytes((number.bit_length() + 7) // 8, "big")
        if number else b""
    )
    leading_zeroes = len(value) - len(value.lstrip("1"))
    return b"\0" * leading_zeroes + body


def _decode_solana_instruction_data(value):
    """Decode Solana instruction data (base58, with base64 fallback)."""
    if not isinstance(value, str) or not value:
        raise BlockchainDataError("Missing Solana instruction data")
    try:
        return _base58_decode(value)
    except BlockchainDataError:
        try:
            decoded = base64.b64decode(value, validate=True)
            if decoded:
                return decoded
        except Exception:
            pass
    raise BlockchainDataError("Invalid Solana instruction encoding")


def _is_solana_signature(value):
    try:
        return len(_base58_decode(value)) == 64
    except BlockchainDataError:
        return False


def _is_solana_hash(value):
    try:
        return len(_base58_decode(value)) == 32
    except BlockchainDataError:
        return False


def _decimal_string(atomic, decimals):
    atomic = _safe_int(atomic, "atomic amount")
    decimals = _safe_int(decimals, "decimals")
    digits = str(atomic).rjust(decimals + 1, "0")
    if decimals == 0:
        return digits
    fraction = digits[-decimals:].rstrip("0")
    return digits[:-decimals] + ("." + fraction if fraction else "")


def _event_id(network, block_hash, txid, event_index):
    raw = f"{network}|{block_hash}|{txid}|{event_index}"
    return hashlib.sha256(raw.encode()).hexdigest()


def _progress(callback, payload):
    if callback is not None:
        try:
            callback({"time": _utc_now(), **payload})
        except Exception:
            LOG.exception("Progress callback failed")


def _valid_address(value):
    return value.strip() if isinstance(value, str) and value.strip() else None


def _require_dict(value, name):
    if not isinstance(value, dict):
        raise BlockchainDataError(f"Invalid {name}")
    return value


def _base58_encode(raw):
    alphabet = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
    number = int.from_bytes(raw, "big")
    result = ""
    while number:
        number, rem = divmod(number, 58)
        result = alphabet[rem] + result
    return "1" * (len(raw) - len(raw.lstrip(b"\0"))) + result


def _tron_address(value):
    if not isinstance(value, str):
        return None
    value = value.strip()
    raw = value[2:] if value.startswith("0x") else value

    if re.fullmatch(r"41[0-9a-fA-F]{40}", raw):
        payload = bytes.fromhex(raw)
        checksum = hashlib.sha256(
            hashlib.sha256(payload).digest()
        ).digest()[:4]
        return _base58_encode(payload + checksum)

    alphabet = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
    if not 30 <= len(value) <= 36 or any(c not in alphabet for c in value):
        return None

    try:
        decoded = _base58_decode(value)
    except BlockchainDataError:
        return None

    if len(decoded) != 25:
        return None

    payload, checksum = decoded[:-4], decoded[-4:]
    expected = hashlib.sha256(
        hashlib.sha256(payload).digest()
    ).digest()[:4]

    return (
        value
        if payload[:1] == b"\x41" and checksum == expected
        else None
    )


def _endpoints(config):
    value = config.get("endpoints", config.get("endpoint"))
    if isinstance(value, str):
        values = [value]
    elif isinstance(value, (list, tuple)):
        values = list(value)
    else:
        raise BlockchainDataError("Invalid RPC endpoint configuration")

    result = []
    for endpoint in values:
        if (
            not isinstance(endpoint, str)
            or not endpoint.startswith("https://")
        ):
            raise BlockchainDataError("Only HTTPS endpoints are allowed")
        if endpoint not in result:
            result.append(endpoint)

    if not result:
        raise BlockchainDataError("No RPC endpoints configured")
    return result


# ============================================================================
# HTTP / JSON-RPC
# ============================================================================

class _HTTPSOnlyRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Reject redirect targets that downgrade transport or contain credentials."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        parsed = urllib.parse.urlsplit(newurl)
        if (
            parsed.scheme.lower() != "https"
            or not parsed.hostname
            or parsed.username is not None
            or parsed.password is not None
        ):
            raise BlockchainAPIError(
                "Rejected unsafe HTTP redirect target"
            )
        return super().redirect_request(
            req, fp, code, msg, headers, newurl
        )


_HTTPS_OPENER = urllib.request.build_opener(
    _HTTPSOnlyRedirectHandler()
)


class HTTPClient:
    def __init__(self, timeout=REQUEST_TIMEOUT):
        self.timeout = timeout
        self._request_id = 0
        self._lock = threading.Lock()
        self._throttle_lock = threading.Lock()
        self._last_request_at = 0.0

    def _throttle(self, deadline=None):
        with self._throttle_lock:
            wait = max(
                0.0,
                HTTP_DELAY_SECONDS - (
                    time.monotonic() - self._last_request_at
                ),
            )
            if wait > 0:
                if deadline is not None:
                    remaining = deadline - time.monotonic()
                    if remaining <= wait:
                        if remaining > 0:
                            time.sleep(remaining)
                        raise CycleDeadlineExceeded(
                            "Network cycle time budget exhausted during request throttling"
                        )
                time.sleep(wait)
            self._last_request_at = time.monotonic()

    @staticmethod
    def _retry_delay(value, attempt):
        if value:
            try:
                return min(max(float(value), 0.5), 30.0)
            except (TypeError, ValueError):
                try:
                    dt = parsedate_to_datetime(value)
                    if dt.tzinfo is None:
                        dt = dt.replace(tzinfo=timezone.utc)
                    return min(max(
                        (dt - datetime.now(timezone.utc)).total_seconds(),
                        0.5,
                    ), 30.0)
                except Exception:
                    pass
        return min(RETRY_BASE_DELAY * (2 ** attempt), 20.0)

    def request(self, url, payload=None, max_bytes=MAX_RESPONSE_BYTES,
                response_format="auto", deadline=None):
        if not isinstance(url, str):
            raise ValueError("Only valid HTTPS endpoints are allowed")
        parsed_url = urllib.parse.urlsplit(url)
        if (
            parsed_url.scheme.lower() != "https"
            or not parsed_url.hostname
            or parsed_url.username is not None
            or parsed_url.password is not None
        ):
            raise ValueError("Only credential-free HTTPS endpoints are allowed")
        if response_format not in ("auto", "json", "text"):
            raise ValueError("Invalid response format")

        body = None if payload is None else json.dumps(
            payload, separators=(",", ":"), ensure_ascii=False
        ).encode("utf-8")

        request = urllib.request.Request(
            url,
            data=body,
            headers={
                "User-Agent": USER_AGENT,
                "Accept": "application/json, text/plain",
                "Content-Type": "application/json",
            },
            method="GET" if body is None else "POST",
        )

        for attempt in range(MAX_RETRIES + 1):
            try:
                if deadline is not None and time.monotonic() >= deadline:
                    raise CycleDeadlineExceeded("Network cycle time budget exhausted")
                self._throttle(deadline)
                remaining = None if deadline is None else deadline - time.monotonic()
                if remaining is not None and remaining <= 0:
                    raise CycleDeadlineExceeded("Network cycle time budget exhausted")
                request_timeout = (
                    self.timeout if remaining is None
                    else max(0.001, min(self.timeout, remaining))
                )
                with _HTTPS_OPENER.open(
                    request, timeout=request_timeout
                ) as response:
                    raw = response.read(max_bytes + 1)
                    if deadline is not None and time.monotonic() >= deadline:
                        raise CycleDeadlineExceeded(
                            "Network cycle time budget exhausted while reading response"
                        )
                    if len(raw) > max_bytes:
                        raise BlockchainDataError("Response too large")

                    text = raw.decode("utf-8").strip()
                    if not text:
                        raise BlockchainDataError("Empty HTTP response")
                    if response_format == "text":
                        return text

                    try:
                        return json.loads(text)
                    except json.JSONDecodeError:
                        if response_format == "json":
                            raise BlockchainDataError(
                                "Invalid JSON response"
                            )
                        return text

            except urllib.error.HTTPError as exc:
                if (
                    exc.code in (429, 500, 502, 503, 504)
                    and attempt < MAX_RETRIES
                ):
                    delay = self._retry_delay(
                        (exc.headers or {}).get("Retry-After"), attempt
                    )
                    if deadline is not None:
                        remaining = deadline - time.monotonic()
                        if remaining <= delay:
                            raise CycleDeadlineExceeded("Network cycle time budget exhausted")
                    time.sleep(delay)
                    continue
                raise BlockchainAPIError(f"HTTP {exc.code}") from exc

            except BlockchainDataError:
                raise

            except (urllib.error.URLError, TimeoutError, OSError) as exc:
                if deadline is not None and time.monotonic() >= deadline:
                    raise CycleDeadlineExceeded("Network cycle time budget exhausted") from exc
                if attempt < MAX_RETRIES:
                    delay = min(RETRY_BASE_DELAY * (2 ** attempt), 20)
                    if deadline is not None:
                        remaining = deadline - time.monotonic()
                        if remaining <= delay:
                            raise CycleDeadlineExceeded("Network cycle time budget exhausted") from exc
                    time.sleep(delay)
                    continue
                raise BlockchainAPIError(
                    f"Connection failed: {exc}"
                ) from exc

        raise BlockchainAPIError("HTTP request failed")

    def rpc_batch(self, url, calls, deadline=None):
        """Execute a JSON-RPC batch and return results in request order."""
        if not isinstance(calls, list) or not calls:
            return []
        with self._lock:
            ids = []
            payload = []
            for method, params in calls:
                self._request_id += 1
                request_id = self._request_id
                ids.append(request_id)
                payload.append({
                    "jsonrpc": "2.0", "id": request_id,
                    "method": method, "params": params,
                })

        response = self.request(
            url, payload, response_format="json", deadline=deadline
        )
        if not isinstance(response, list):
            raise BlockchainDataError("Invalid JSON-RPC batch response")
        by_id = {}
        expected_ids = set(ids)
        for item in response:
            if not isinstance(item, dict) or item.get("jsonrpc") != "2.0":
                raise BlockchainDataError("Malformed JSON-RPC batch item")
            item_id = item.get("id")
            if type(item_id) is not int or item_id not in expected_ids:
                raise BlockchainDataError("Unexpected JSON-RPC batch response ID")
            if item_id in by_id:
                raise BlockchainDataError("Duplicate JSON-RPC batch response ID")
            by_id[item_id] = item

        results = []
        for request_id, (method, _params) in zip(ids, calls):
            item = by_id.get(request_id)
            if item is None:
                raise BlockchainDataError(
                    f"Missing JSON-RPC batch response for {method}"
                )
            error = item.get("error")
            if error is not None:
                if isinstance(error, dict):
                    raise BlockchainRPCError(
                        method, error.get("code"),
                        str(error.get("message", "Unknown RPC error")),
                        error.get("data"),
                    )
                raise BlockchainRPCError(method, None, str(error))
            if "result" not in item:
                raise BlockchainDataError(
                    f"Missing JSON-RPC batch result for {method}"
                )
            results.append(item["result"])
        return results

    def rpc(self, url, method, params, deadline=None):
        with self._lock:
            self._request_id += 1
            request_id = self._request_id

        response = self.request(
            url,
            {
                "jsonrpc": "2.0",
                "id": request_id,
                "method": method,
                "params": params,
            },
            response_format="json",
            deadline=deadline,
        )

        if not isinstance(response, dict):
            raise BlockchainDataError(f"Invalid RPC response: {method}")
        if (
            response.get("jsonrpc") != "2.0"
            or type(response.get("id")) is not int
            or response.get("id") != request_id
        ):
            raise BlockchainDataError(f"RPC envelope mismatch: {method}")

        error = response.get("error")
        if error is not None:
            if isinstance(error, dict):
                raise BlockchainRPCError(
                    method,
                    error.get("code"),
                    str(error.get("message", "Unknown RPC error")),
                    error.get("data"),
                )
            raise BlockchainRPCError(method, None, str(error))

        if "result" not in response:
            raise BlockchainDataError(f"Missing RPC result: {method}")

        return response["result"]


_HTTP = HTTPClient()


# ============================================================================
# SQLITE DATABASE
# ============================================================================

class BlockchainDatabase:
    SCHEMA_VERSION = 5

    REQUIRED = {
        "blockchain_blocks": {
            "network": "TEXT",
            "height": "INTEGER",
            "block_hash": "TEXT",
            "parent_hash": "TEXT",
            "block_time": "INTEGER",
            "tx_count": "INTEGER NOT NULL DEFAULT 0",
            "canonical": "INTEGER NOT NULL DEFAULT 1",
            "finalized": "INTEGER NOT NULL DEFAULT 0",
            "collected_at": "TEXT NOT NULL DEFAULT ''",
        },
        "blockchain_events": {
            "event_id": "TEXT",
            "network": "TEXT",
            "asset": "TEXT",
            "block_height": "INTEGER",
            "block_hash": "TEXT",
            "txid": "TEXT",
            "event_index": "TEXT",
            "event_type": "TEXT",
            "from_address": "TEXT",
            "to_address": "TEXT",
            "atomic_units": "TEXT",
            "decimals": "INTEGER NOT NULL DEFAULT 0",
            "amount": "TEXT",
            "timestamp": "INTEGER",
            "canonical": "INTEGER NOT NULL DEFAULT 1",
            "finalized": "INTEGER NOT NULL DEFAULT 0",
            "raw_json": "TEXT NOT NULL DEFAULT '{}'",
            "collected_at": "TEXT NOT NULL DEFAULT ''",
        },
        "blockchain_cursors": {
            "network": "TEXT",
            "last_height": "INTEGER NOT NULL DEFAULT 0",
            "last_hash": "TEXT",
            "bootstrap_start": "INTEGER",
            "coverage": "TEXT NOT NULL DEFAULT 'UNKNOWN'",
            "updated_at": "TEXT NOT NULL DEFAULT ''",
        },
        "blockchain_network_health": {
            "network": "TEXT",
            "status": "TEXT NOT NULL DEFAULT 'UNKNOWN'",
            "last_success_at": "TEXT",
            "last_error": "TEXT",
            "tip_height": "INTEGER",
            "cursor_height": "INTEGER",
            "events_last_cycle": "INTEGER NOT NULL DEFAULT 0",
            "updated_at": "TEXT NOT NULL DEFAULT ''",
        },
        "blockchain_skipped_slots": {
            "network": "TEXT",
            "height": "INTEGER",
            "observed_at": "TEXT NOT NULL DEFAULT ''",
        },
    }

    def __init__(self, path=DATABASE_PATH):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._initialize()

    def _connect(self):
        conn = sqlite3.connect(
            str(self.path), timeout=30, isolation_level=None
        )
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("PRAGMA busy_timeout=30000")
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA synchronous=FULL")
        return conn

    @staticmethod
    def _columns(conn, table):
        return {
            row["name"]
            for row in conn.execute(
                f"PRAGMA table_info({table})"
            ).fetchall()
        }

    @staticmethod
    def _table_exists(conn, table):
        return conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
            (table,),
        ).fetchone() is not None

    @staticmethod
    def _unique_column_sets(conn, table):
        result = set()
        for index in conn.execute(
            f"PRAGMA index_list({table})"
        ).fetchall():
            if not index["unique"]:
                continue
            columns = tuple(
                row["name"]
                for row in conn.execute(
                    f"PRAGMA index_info({index['name']})"
                ).fetchall()
            )
            result.add(columns)
        return result

    def _validate_constraints(self, conn):
        required_unique = {
            "blockchain_blocks": {
                ("network", "height", "block_hash"),
            },
            "blockchain_events": {
                ("event_id",),
                ("network", "block_hash", "txid", "event_index"),
            },
            "blockchain_cursors": {("network",)},
            "blockchain_network_health": {("network",)},
            "blockchain_skipped_slots": {
                ("network", "height"),
            },
        }

        for table, constraints in required_unique.items():
            actual = self._unique_column_sets(conn, table)
            missing = constraints - actual
            if missing:
                raise BlockchainMigrationError(
                    f"{table} is missing required UNIQUE/PRIMARY KEY "
                    f"constraint(s): {sorted(missing)}. "
                    "No history was modified; migrate this database "
                    "with a reviewed backup before restarting."
                )

    def _migrate_table(self, conn, table, definitions):
        if not self._table_exists(conn, table):
            return
        columns = self._columns(conn, table)
        if not columns:
            raise BlockchainMigrationError(f"Cannot inspect {table}")

        for column, definition in definitions.items():
            if column not in columns:
                try:
                    conn.execute(
                        f"ALTER TABLE {table} ADD COLUMN "
                        f"{column} {definition}"
                    )
                except sqlite3.DatabaseError as exc:
                    raise BlockchainMigrationError(
                        f"Migration failed for {table}.{column}: {exc}"
                    ) from exc

    def _initialize(self):
        with self._lock:
            conn = self._connect()
            try:
                conn.execute("BEGIN IMMEDIATE")

                conn.execute("""
                    CREATE TABLE IF NOT EXISTS schema_meta(
                        key TEXT PRIMARY KEY,
                        value TEXT NOT NULL
                    )
                """)

                existing_schema = conn.execute(
                    "SELECT value FROM schema_meta WHERE key='schema_version'"
                ).fetchone()
                if existing_schema:
                    try:
                        existing_version = int(existing_schema["value"])
                    except (TypeError, ValueError) as exc:
                        raise BlockchainMigrationError(
                            "Invalid database schema_version metadata"
                        ) from exc
                    if existing_version > self.SCHEMA_VERSION:
                        raise BlockchainMigrationError(
                            f"Database schema {existing_version} is newer than "
                            f"this code supports ({self.SCHEMA_VERSION}); "
                            "refusing unsafe downgrade"
                        )

                conn.execute("""
                    CREATE TABLE IF NOT EXISTS blockchain_blocks(
                        network TEXT NOT NULL,
                        height INTEGER NOT NULL,
                        block_hash TEXT NOT NULL,
                        parent_hash TEXT,
                        block_time INTEGER,
                        tx_count INTEGER NOT NULL DEFAULT 0,
                        canonical INTEGER NOT NULL DEFAULT 1,
                        finalized INTEGER NOT NULL DEFAULT 0,
                        collected_at TEXT NOT NULL,
                        PRIMARY KEY(network,height,block_hash)
                    )
                """)

                conn.execute("""
                    CREATE TABLE IF NOT EXISTS blockchain_events(
                        event_id TEXT PRIMARY KEY,
                        network TEXT NOT NULL,
                        asset TEXT NOT NULL,
                        block_height INTEGER NOT NULL,
                        block_hash TEXT NOT NULL,
                        txid TEXT NOT NULL,
                        event_index TEXT NOT NULL,
                        event_type TEXT NOT NULL,
                        from_address TEXT,
                        to_address TEXT,
                        atomic_units TEXT NOT NULL,
                        decimals INTEGER NOT NULL,
                        amount TEXT NOT NULL,
                        timestamp INTEGER,
                        canonical INTEGER NOT NULL DEFAULT 1,
                        finalized INTEGER NOT NULL DEFAULT 0,
                        raw_json TEXT NOT NULL,
                        collected_at TEXT NOT NULL,
                        UNIQUE(network,block_hash,txid,event_index)
                    )
                """)

                conn.execute("""
                    CREATE TABLE IF NOT EXISTS blockchain_cursors(
                        network TEXT PRIMARY KEY,
                        last_height INTEGER NOT NULL DEFAULT 0,
                        last_hash TEXT,
                        bootstrap_start INTEGER,
                        coverage TEXT NOT NULL DEFAULT 'UNKNOWN',
                        updated_at TEXT NOT NULL
                    )
                """)

                conn.execute("""
                    CREATE TABLE IF NOT EXISTS blockchain_network_health(
                        network TEXT PRIMARY KEY,
                        status TEXT NOT NULL,
                        last_success_at TEXT,
                        last_error TEXT,
                        tip_height INTEGER,
                        cursor_height INTEGER,
                        events_last_cycle INTEGER NOT NULL DEFAULT 0,
                        updated_at TEXT NOT NULL
                    )
                """)

                conn.execute("""
                    CREATE TABLE IF NOT EXISTS blockchain_skipped_slots(
                        network TEXT NOT NULL,
                        height INTEGER NOT NULL,
                        observed_at TEXT NOT NULL,
                        PRIMARY KEY(network,height)
                    )
                """)

                for table, definitions in self.REQUIRED.items():
                    self._migrate_table(conn, table, definitions)

                # v26.5 used ARB/OP/BASE as database network identifiers.
                # v26.6 uses ARB_ETH/OP_ETH/BASE_ETH. Migrate the existing
                # persisted history atomically so cursors/events are not
                # silently abandoned and the collector does not bootstrap
                # duplicate histories under new names.
                for old_name, new_name in NETWORK_ALIASES.items():
                    for table in self.REQUIRED:
                        old_exists = conn.execute(
                            f"SELECT 1 FROM {table} WHERE network=? LIMIT 1",
                            (old_name,),
                        ).fetchone()
                        if not old_exists:
                            continue
                        new_exists = conn.execute(
                            f"SELECT 1 FROM {table} WHERE network=? LIMIT 1",
                            (new_name,),
                        ).fetchone()
                        if new_exists:
                            raise BlockchainMigrationError(
                                f"Cannot safely migrate {old_name} to {new_name}: "
                                f"both identifiers already contain rows in {table}. "
                                "No migration was committed; preserve a backup and "
                                "reconcile the duplicate histories manually."
                            )
                    # Event IDs include the network identifier, so recompute
                    # them together with the network rename in this transaction.
                    event_rows = conn.execute(
                        "SELECT event_id,block_hash,txid,event_index "
                        "FROM blockchain_events WHERE network=?",
                        (old_name,),
                    ).fetchall()
                    for row in event_rows:
                        new_event_id = _event_id(
                            new_name, row["block_hash"], row["txid"],
                            str(row["event_index"]),
                        )
                        conn.execute(
                            "UPDATE blockchain_events SET network=?,event_id=? "
                            "WHERE event_id=?",
                            (new_name, new_event_id, row["event_id"]),
                        )
                    for table in (
                        "blockchain_blocks", "blockchain_cursors",
                        "blockchain_network_health", "blockchain_skipped_slots",
                    ):
                        conn.execute(
                            f"UPDATE {table} SET network=? WHERE network=?",
                            (new_name, old_name),
                        )

                self._validate_constraints(conn)

                conn.execute("""
                    CREATE INDEX IF NOT EXISTS idx_blocks_canonical
                    ON blockchain_blocks(network,canonical,height)
                """)
                conn.execute("""                    CREATE INDEX IF NOT EXISTS idx_events_network_height
                    ON blockchain_events(network,block_height,canonical)
                """)
                conn.execute("""
                    CREATE INDEX IF NOT EXISTS idx_events_txid
                    ON blockchain_events(network,txid)
                """)

                conn.execute("""
                    INSERT OR REPLACE INTO schema_meta(key,value)
                    VALUES('schema_version',?)
                """, (str(self.SCHEMA_VERSION),))

                conn.commit()

            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()

    def get_cursor(self, network):
        with self._lock:
            conn = self._connect()
            try:
                row = conn.execute(
                    "SELECT * FROM blockchain_cursors WHERE network=?",
                    (network,),
                ).fetchone()
                return dict(row) if row else {
                    "network": network,
                    "last_height": 0,
                    "last_hash": None,
                    "bootstrap_start": None,
                    "coverage": "UNKNOWN",
                }
            finally:
                conn.close()

    def get_block_hash(self, network, height):
        with self._lock:
            conn = self._connect()
            try:
                rows = conn.execute("""
                    SELECT block_hash FROM blockchain_blocks
                    WHERE network=? AND height=? AND canonical=1
                    ORDER BY collected_at DESC
                """, (network, height)).fetchall()

                if len(rows) > 1:
                    raise BlockchainDataError(
                        f"Multiple canonical hashes for {network}:{height}"
                    )
                return rows[0]["block_hash"] if rows else None
            finally:
                conn.close()

    def get_nearest_block_before(self, network, height):
        with self._lock:
            conn = self._connect()
            try:
                row = conn.execute("""
                    SELECT height,block_hash,parent_hash
                    FROM blockchain_blocks
                    WHERE network=? AND height<? AND canonical=1
                    ORDER BY height DESC LIMIT 1
                """, (network, height)).fetchone()
                return dict(row) if row else None
            finally:
                conn.close()

    def has_skipped_slot(self, network, height):
        with self._lock:
            conn = self._connect()
            try:
                return conn.execute("""
                    SELECT 1 FROM blockchain_skipped_slots
                    WHERE network=? AND height=?
                """, (network, height)).fetchone() is not None
            finally:
                conn.close()

    @staticmethod
    def _write_cursor(conn, network, height, block_hash,
                      bootstrap_start, coverage):
        conn.execute("""
            INSERT INTO blockchain_cursors(
                network,last_height,last_hash,bootstrap_start,coverage,updated_at
            ) VALUES(?,?,?,?,?,?)
            ON CONFLICT(network) DO UPDATE SET
                last_height=excluded.last_height,
                last_hash=excluded.last_hash,
                bootstrap_start=excluded.bootstrap_start,
                coverage=excluded.coverage,
                updated_at=excluded.updated_at
        """, (
            network, height, block_hash,
            bootstrap_start, coverage, _utc_now(),
        ))

    def save_block_bundle(self, network, block, events,
                          bootstrap_start, coverage):
        height = _safe_int(block.get("height"), "block height")
        block_hash = block.get("hash")

        if not isinstance(block_hash, str) or not block_hash:
            raise BlockchainDataError("Missing block hash")

        seen = set()
        for event in events:
            if event.get("network") != network:
                raise BlockchainDataError("Event network mismatch")
            if event.get("block_height") != height:
                raise BlockchainDataError("Event height mismatch")
            if event.get("block_hash") != block_hash:
                raise BlockchainDataError("Event block hash mismatch")
            expected_id = _event_id(
                network, block_hash, event.get("txid"),
                str(event.get("event_index")),
            )
            if event.get("event_id") != expected_id:
                raise BlockchainDataError("Event ID mismatch")
            _safe_int(event.get("atomic_units"), "event atomic units", 1)
            _safe_int(event.get("decimals"), "event decimals")
            if not isinstance(event.get("amount"), str):
                raise BlockchainDataError("Invalid event amount")

            identity = (
                event.get("txid"),
                str(event.get("event_index")),
            )
            if identity in seen:
                raise BlockchainDataError("Duplicate event in block")
            seen.add(identity)

        now = _utc_now()
        saved = 0

        with self._lock:
            conn = self._connect()
            try:
                conn.execute("BEGIN IMMEDIATE")

                # A newly accepted canonical block replaces any competing
                # canonical hash at the same height, including its events.
                conn.execute("""
                    UPDATE blockchain_blocks
                    SET canonical=0, finalized=0
                    WHERE network=? AND height=? AND block_hash<>?
                      AND canonical=1
                """, (network, height, block_hash))
                conn.execute("""
                    UPDATE blockchain_events
                    SET canonical=0, finalized=0
                    WHERE network=? AND block_height=? AND block_hash<>?
                      AND canonical=1
                """, (network, height, block_hash))

                conn.execute("""
                    INSERT INTO blockchain_blocks(
                        network,height,block_hash,parent_hash,block_time,
                        tx_count,canonical,finalized,collected_at
                    ) VALUES(?,?,?,?,?,?,1,?,?)
                    ON CONFLICT(network,height,block_hash) DO UPDATE SET
                        parent_hash=excluded.parent_hash,
                        block_time=excluded.block_time,
                        tx_count=excluded.tx_count,
                        canonical=1,
                        finalized=excluded.finalized,
                        collected_at=excluded.collected_at
                """, (
                    network, height, block_hash,
                    block.get("parent_hash"),
                    block.get("timestamp"),
                    block.get("tx_count", 0),
                    int(bool(block.get("finalized"))),
                    now,
                ))

                for event in events:
                    event_id = event["event_id"]

                    identity_row = conn.execute("""
                        SELECT event_id FROM blockchain_events
                        WHERE network=? AND block_hash=? AND txid=?
                        AND event_index=?
                    """, (
                        network, block_hash, event["txid"],
                        str(event["event_index"]),
                    )).fetchone()

                    id_row = conn.execute("""
                        SELECT network,block_hash,txid,event_index
                        FROM blockchain_events WHERE event_id=?
                    """, (event_id,)).fetchone()

                    if id_row and (
                        id_row["network"] != network
                        or id_row["block_hash"] != block_hash
                        or id_row["txid"] != event["txid"]
                        or str(id_row["event_index"])
                        != str(event["event_index"])
                    ):
                        raise BlockchainDataError("event_id collision")

                    if (
                        identity_row
                        and identity_row["event_id"] != event_id
                    ):
                        raise BlockchainDataError("Event identity conflict")

                    raw_json = json.dumps(
                        event.get("raw", {}),
                        ensure_ascii=False,
                        separators=(",", ":"),
                    )

                    is_new = identity_row is None

                    conn.execute("""
                        INSERT INTO blockchain_events(
                            event_id,network,asset,block_height,block_hash,
                            txid,event_index,event_type,from_address,to_address,
                            atomic_units,decimals,amount,timestamp,canonical,
                            finalized,raw_json,collected_at
                        ) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,1,?,?,?)
                        ON CONFLICT(event_id) DO UPDATE SET
                            asset=excluded.asset,
                            block_height=excluded.block_height,
                            event_type=excluded.event_type,
                            from_address=excluded.from_address,
                            to_address=excluded.to_address,
                            atomic_units=excluded.atomic_units,
                            decimals=excluded.decimals,
                            amount=excluded.amount,
                            timestamp=excluded.timestamp,
                            canonical=1,
                            finalized=excluded.finalized,
                            raw_json=excluded.raw_json,
                            collected_at=excluded.collected_at
                    """, (
                        event_id, network, event["asset"], height,
                        block_hash, event["txid"],
                        str(event["event_index"]), event["event_type"],
                        event.get("from_address"), event.get("to_address"),
                        str(event["atomic_units"]), event["decimals"],
                        event["amount"], event.get("timestamp"),
                        int(bool(event.get("finalized"))),
                        raw_json, now,
                    ))

                    if is_new:
                        saved += 1

                conn.execute("""
                    DELETE FROM blockchain_skipped_slots
                    WHERE network=? AND height=?
                """, (network, height))

                self._write_cursor(
                    conn, network, height, block_hash,
                    bootstrap_start, coverage,
                )
                conn.commit()
                return saved

            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()

    def save_skipped_slot(self, network, height, bootstrap_start, coverage):
        with self._lock:
            conn = self._connect()
            try:
                conn.execute("BEGIN IMMEDIATE")
                conn.execute("""
                    INSERT INTO blockchain_skipped_slots(
                        network,height,observed_at
                    ) VALUES(?,?,?)
                    ON CONFLICT(network,height) DO UPDATE SET
                        observed_at=excluded.observed_at
                """, (network, height, _utc_now()))

                self._write_cursor(
                    conn, network, height, None,
                    bootstrap_start, coverage,
                )
                conn.commit()

            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()

    def reconcile_reorg(self, network, height, new_cursor_height,
                        new_cursor_hash, bootstrap_start, coverage):
        new_cursor_height = _safe_int(
            new_cursor_height, "reorg cursor height"
        )

        with self._lock:
            conn = self._connect()
            try:
                conn.execute("BEGIN IMMEDIATE")

                conn.execute("""
                    UPDATE blockchain_blocks
                    SET canonical=0,finalized=0
                    WHERE network=? AND height>=? AND canonical=1
                """, (network, height))

                conn.execute("""
                    UPDATE blockchain_events
                    SET canonical=0,finalized=0
                    WHERE network=? AND block_height>=? AND canonical=1
                """, (network, height))

                conn.execute("""
                    DELETE FROM blockchain_skipped_slots
                    WHERE network=? AND height>=?
                """, (network, height))

                if new_cursor_height > 0:
                    row = conn.execute("""
                        SELECT block_hash FROM blockchain_blocks
                        WHERE network=? AND height=? AND canonical=1
                        ORDER BY collected_at DESC LIMIT 1
                    """, (network, new_cursor_height)).fetchone()

                    if not row or row["block_hash"] != new_cursor_hash:
                        raise BlockchainDataError(
                            "Reorg cursor must reference a canonical block"
                        )
                else:
                    new_cursor_hash = None

                self._write_cursor(
                    conn, network, new_cursor_height, new_cursor_hash,
                    bootstrap_start, coverage,
                )
                conn.commit()

            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()

    def reset_cursor(self, network, height, block_hash,
                     bootstrap_start, coverage):
        with self._lock:
            conn = self._connect()
            try:
                conn.execute("BEGIN IMMEDIATE")
                self._write_cursor(
                    conn, network, height, block_hash,
                    bootstrap_start, coverage,
                )
                conn.commit()
            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()

    def update_finality(self, network, tip_height, finality_depth):
        finalized_height = max(
            0, tip_height - max(1, finality_depth) + 1
        )

        with self._lock:
            conn = self._connect()
            try:
                conn.execute("BEGIN IMMEDIATE")

                conn.execute("""
                    UPDATE blockchain_blocks SET finalized=CASE
                        WHEN canonical=1 AND height<=? THEN 1 ELSE 0 END
                    WHERE network=?
                """, (finalized_height, network))

                conn.execute("""
                    UPDATE blockchain_events SET finalized=CASE
                        WHEN canonical=1 AND block_height<=? THEN 1 ELSE 0 END
                    WHERE network=?
                """, (finalized_height, network))

                conn.commit()
            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()

    def update_health(self, network, status, tip, cursor, events, error=None):
        with self._lock:
            conn = self._connect()
            try:
                conn.execute("""
                    INSERT INTO blockchain_network_health(
                        network,status,last_success_at,last_error,tip_height,
                        cursor_height,events_last_cycle,updated_at
                    ) VALUES(?,?,?,?,?,?,?,?)
                    ON CONFLICT(network) DO UPDATE SET
                        status=excluded.status,
                        last_success_at=COALESCE(
                            excluded.last_success_at,
                            blockchain_network_health.last_success_at
                        ),
                        last_error=excluded.last_error,
                        tip_height=excluded.tip_height,
                        cursor_height=excluded.cursor_height,
                        events_last_cycle=excluded.events_last_cycle,
                        updated_at=excluded.updated_at
                """, (
                    network, status,
                    _utc_now() if status in ("AVAILABLE", "PARTIAL") else None,
                    error, tip, cursor, events, _utc_now(),
                ))
            finally:
                conn.close()

    def get_health(self):
        with self._lock:
            conn = self._connect()
            try:
                return {
                    row["network"]: dict(row)
                    for row in conn.execute(
                        "SELECT * FROM blockchain_network_health"
                    ).fetchall()
                }
            finally:
                conn.close()

    def get_events(self, network=None, limit=1000, finalized_only=False):
        limit = min(_safe_int(limit, "event limit", 1), 100000)

        query = "SELECT * FROM blockchain_events WHERE canonical=1"
        args = []

        if network:
            query += " AND network=?"
            args.append(_canonical_network_name(network))

        if finalized_only:
            query += " AND finalized=1"

        query += """
            ORDER BY block_height DESC,txid DESC,event_index DESC LIMIT ?
        """
        args.append(limit)

        with self._lock:
            conn = self._connect()
            try:
                result = []
                for row in conn.execute(query, args).fetchall():
                    item = dict(row)
                    try:
                        item["raw"] = json.loads(item.pop("raw_json"))
                    except Exception:
                        item["raw"] = {}
                    result.append(item)
                return result
            finally:
                conn.close()

    def close(self):
        return None


# ============================================================================
# EVENT FACTORY
# ============================================================================

def _make_event(network, asset, block, txid, event_index,
                event_type, from_address, to_address,
                atomic_units, decimals, raw=None):

    if isinstance(atomic_units, bool):
        raise BlockchainDataError("Atomic amount must be integer")

    atomic_units = _safe_int(atomic_units, "atomic units", 1)

    if network == "SOL":
        if not _is_solana_signature(txid):
            raise BlockchainDataError("Invalid Solana signature")
    elif not _is_hex_hash(txid, 64):
        raise BlockchainDataError("Invalid transaction hash")

    if not isinstance(block.get("hash"), str):
        raise BlockchainDataError("Missing block hash")

    decimals = _safe_int(decimals, "decimals")

    return {
        "event_id": _event_id(
            network, block["hash"], txid, str(event_index)
        ),
        "network": network,
        "asset": asset,
        "block_height": _safe_int(
            block.get("height"), "event height"
        ),
        "block_hash": block["hash"],
        "txid": txid,
        "event_index": str(event_index),
        "event_type": event_type,
        "from_address": _valid_address(from_address),
        "to_address": _valid_address(to_address),
        "atomic_units": str(atomic_units),
        "decimals": decimals,
        "amount": _decimal_string(atomic_units, decimals),
        "timestamp": block.get("timestamp"),
        "finalized": bool(block.get("finalized")),
        "raw": raw or {},
    }


# ============================================================================
# NETWORK COLLECTOR
# ============================================================================

class NetworkCollector:
    def __init__(self, network, config, http=_HTTP):
        self.network = network
        self.config = config
        self.http = http
        self.kind = config["kind"]

        self._verified_endpoints = set()
        self._endpoint_index = 0

        self.trace_method = None
        self.trace_warning = None
        self.trace_incomplete = False
        self.trace_coverage_known = False
        self._trace_unsupported = set()
        self._token_decimals_cache = {}
        self._token_decimals_unknown = set()
        self._tron_token_decimals_cache = {}
        self.token_warnings = []
        self.token_incomplete = False
        self.deadline = None

    def _rpc_direct(self, endpoint, method, params):
        return self.http.rpc(endpoint, method, params, deadline=self.deadline)

    def _rpc(self, method, params):
        endpoints = _endpoints(self.config)
        errors = []

        start = self._endpoint_index % len(endpoints)
        ordered = endpoints[start:] + endpoints[:start]

        for endpoint in ordered:
            try:
                if self.kind == "evm" and method != "eth_chainId":
                    if endpoint not in self._verified_endpoints:
                        actual = _hex_int(
                            self._rpc_direct(endpoint, "eth_chainId", []),
                            "chain ID",
                        )
                        expected = _safe_int(
                            self.config["chain_id"],
                            "configured chain ID", 1,
                        )
                        if actual != expected:
                            raise BlockchainDataError(
                                f"Chain ID mismatch on {endpoint}: "
                                f"expected {expected}, got {actual}"
                            )
                        self._verified_endpoints.add(endpoint)

                result = self._rpc_direct(endpoint, method, params)
                self._endpoint_index = endpoints.index(endpoint)
                return result

            except BlockchainRPCError as exc:
                errors.append(exc)
                # Provider-specific transient errors must not pin the
                # collector to one endpoint. -32005 is commonly used for
                # rate limiting; -32002/-32004 are transient server failures.
                if exc.code in (-32601, -32602, -32000, -32002, -32004, -32005):
                    LOG.warning(
                        "%s RPC endpoint failed over for %s (code=%s): %s",
                        endpoint, method, exc.code, exc.message,
                    )
                    continue
                raise

            except BlockchainDataError as exc:
                errors.append(exc)
                LOG.warning(
                    "%s endpoint rejected for %s: %s",
                    endpoint, method, exc,
                )
                continue

            except (BlockchainAPIError, TimeoutError, OSError) as exc:
                errors.append(exc)
                continue

        if errors:
            raise errors[-1]

        raise BlockchainAPIError(f"No working endpoint for {method}")

    def _rpc_batch(self, calls):
        """Batch RPC calls with the same endpoint verification/failover policy."""
        endpoints = _endpoints(self.config)
        errors = []
        start = self._endpoint_index % len(endpoints)
        ordered = endpoints[start:] + endpoints[:start]
        for endpoint in ordered:
            try:
                if self.kind == "evm" and endpoint not in self._verified_endpoints:
                    actual = _hex_int(
                        self._rpc_direct(endpoint, "eth_chainId", []),
                        "chain ID",
                    )
                    expected = _safe_int(
                        self.config["chain_id"], "configured chain ID", 1
                    )
                    if actual != expected:
                        raise BlockchainDataError(
                            f"Chain ID mismatch on {endpoint}: expected {expected}, got {actual}"
                        )
                    self._verified_endpoints.add(endpoint)
                results = self.http.rpc_batch(
                    endpoint, calls, deadline=self.deadline
                )
                self._endpoint_index = endpoints.index(endpoint)
                return results
            except BlockchainRPCError as exc:
                errors.append(exc)
                if exc.code in (-32601, -32602, -32000, -32002, -32004, -32005):
                    LOG.warning(
                        "%s RPC batch endpoint failed over (code=%s): %s",
                        endpoint, exc.code, exc.message,
                    )
                    continue
                raise
            except (BlockchainDataError, BlockchainAPIError, TimeoutError, OSError) as exc:
                errors.append(exc)
                LOG.warning("%s endpoint rejected for RPC batch: %s", endpoint, exc)
                continue
        if errors:
            raise errors[-1]
        raise BlockchainAPIError("No working endpoint for RPC batch")

    def _request(self, path, payload=None, response_format="auto"):
        endpoints = _endpoints(self.config)
        errors = []

        start = self._endpoint_index % len(endpoints)
        ordered = endpoints[start:] + endpoints[:start]

        for endpoint in ordered:
            url = endpoint.rstrip("/") + path
            try:
                result = self.http.request(
                    url, payload, response_format=response_format,
                    deadline=self.deadline,
                )
                self._endpoint_index = endpoints.index(endpoint)
                return result
            except (BlockchainDataError, BlockchainAPIError, TimeoutError, OSError) as exc:
                errors.append(exc)
                LOG.warning(
                    "%s endpoint rejected for HTTP request %s: %s",
                    endpoint, path, str(exc)[:200],
                )

        if errors:
            raise errors[-1]
        raise BlockchainAPIError("No working HTTP endpoint")

    def _rest(self, path, payload=None, response_format="auto"):
        return self._request(path, payload, response_format)

    def get_tip(self):
        if self.kind == "bitcoin":
            return _safe_int(
                self._rest(
                    "/blocks/tip/height", response_format="text"
                ),
                "BTC tip", 1,
            )

        if self.kind == "evm":
            return _hex_int(
                self._rpc("eth_blockNumber", []), "EVM tip"
            )

        if self.kind == "solana":
            return _safe_int(
                self._rpc(
                    "getSlot", [{"commitment": "confirmed"}]
                ),
                "Solana tip", 1,
            )

        if self.kind == "tron":
            data = _require_dict(
                self._rest("/wallet/getnowblock", {}, "json"),
                "TRON tip",
            )
            try:
                return _safe_int(
                    data["block_header"]["raw_data"]["number"],
                    "TRON height", 1,
                )
            except (KeyError, TypeError) as exc:
                raise BlockchainDataError("Invalid TRON tip") from exc

        if self.kind == "xrpl":
            data = _require_dict(
                self._request(
                    "",
                    {"method": "ledger", "params": [{
                        "ledger_index": "validated",
                        "transactions": False,
                        "expand": False,
                    }]},
                    "json",
                ),
                "XRPL tip",
            )
            result = _require_dict(data.get("result"), "XRPL result")
            if result.get("validated") is not True:
                raise BlockchainDataError("XRPL tip not validated")
            return _safe_int(
                result.get("ledger_index"), "XRPL tip", 1
            )

        raise BlockchainDataError(f"Unsupported kind: {self.kind}")

    def get_block(self, height):
        method = {
            "bitcoin": self._get_btc_block,
            "evm": self._get_evm_block,
            "solana": self._get_solana_block,
            "tron": self._get_tron_block,
            "xrpl": self._get_xrpl_ledger,
        }.get(self.kind)

        if method is None:
            raise BlockchainDataError(f"Unsupported kind: {self.kind}")
        return method(height)

    # ------------------------------------------------------------------------
    # SOLANA SLOT DISCOVERY
    # ------------------------------------------------------------------------

    def _solana_get_blocks(self, start, end):
        if start < 0 or end < start:
            raise BlockchainDataError("Invalid Solana slot range")

        result = []
        current = start

        while current <= end:
            chunk_end = min(
                end, current + SOLANA_GETBLOCKS_RANGE - 1
            )

            chunk = self._rpc(
                "getBlocks",
                [current, chunk_end, {"commitment": "confirmed"}],
            )

            if not isinstance(chunk, list):
                raise BlockchainDataError(
                    "Invalid Solana getBlocks response"
                )

            values = [
                _safe_int(x, "Solana produced slot") for x in chunk
            ]

            if values != sorted(set(values)):
                raise BlockchainDataError(
                    "Unordered Solana getBlocks result"
                )

            if any(x < current or x > chunk_end for x in values):
                raise BlockchainDataError(
                    "Solana slot outside requested range"
                )

            result.extend(values)
            current = chunk_end + 1

        return result

    def _solana_slot_is_skipped(self, slot):
        before_start = max(0, slot - SOLANA_PARENT_LOOKBACK)
        after_end = slot + SOLANA_PARENT_LOOKBACK

        before = self._solana_get_blocks(before_start, slot)
        after = self._solana_get_blocks(slot, after_end)

        if slot in before or slot in after:
            return False

        lower = [x for x in before if x < slot]
        upper = [x for x in after if x > slot]

        if not lower or not upper:
            raise BlockchainAPIError(
                "Solana skipped slot cannot be positively verified"
            )

        return True

    def _solana_get_block(self, slot, transaction_details="none"):
        configs = [
            {
                "encoding": "jsonParsed",
                "transactionDetails": transaction_details,
                "rewards": False,
                "commitment": "confirmed",
                # maxSupportedTransactionVersion=1 accepts legacy, v0 and
                # v1 transactions. A v0-only fallback is retained for older
                # RPC nodes, but must never be mistaken for v1 support.
                "maxSupportedTransactionVersion": 1,
            },
            {
                "encoding": "jsonParsed",
                "transactionDetails": transaction_details,
                "rewards": False,
                "commitment": "confirmed",
                "maxSupportedTransactionVersion": 0,
            },
            {
                "encoding": "jsonParsed",
                "transactionDetails": transaction_details,
                "rewards": False,
                "commitment": "confirmed",
            },
            {
                "encoding": "jsonParsed",
                "transactionDetails": transaction_details,
                "rewards": False,
            },
        ]

        last_error = None

        for config in configs:
            try:
                return self._rpc("getBlock", [slot, config])
            except BlockchainRPCError as exc:
                last_error = exc
                if exc.code not in (-32602, -32007):
                    raise

        if last_error:
            raise last_error

        raise BlockchainAPIError("Solana getBlock failed")

    # ------------------------------------------------------------------------
    # HASH LOOKUP
    # ------------------------------------------------------------------------

    def get_hash_at_height(self, height):
        if self.kind == "bitcoin":
            value = self._rest(
                f"/block-height/{height}", response_format="text"
            )
            if not _is_hex_hash(value):
                raise BlockchainDataError("Invalid BTC hash")
            return value.lower()

        if self.kind == "evm":
            raw = self._rpc(
                "eth_getBlockByNumber", [hex(height), False]
            )
            if (
                not isinstance(raw, dict)
                or not _is_hex_hash(raw.get("hash"))
                or _hex_int(raw.get("number"), "EVM block number") != height
            ):
                raise BlockchainDataError(
                    "EVM block identity/hash mismatch"
                )
            return raw["hash"].lower()

        if self.kind == "solana":
            try:
                raw = self._solana_get_block(height, "none")
            except BlockchainRPCError as exc:
                if (
                    exc.code == -32007
                    and self._solana_slot_is_skipped(height)
                ):
                    return None
                raise

            if raw is None:
                if self._solana_slot_is_skipped(height):
                    return None
                raise BlockchainAPIError(
                    "Solana null block not verified skipped"
                )

            raw = _require_dict(raw, "Solana block")
            # Solana's blockHeight is a count of produced blocks, not a slot.
            # Slots can be skipped, so comparing blockHeight to the requested
            # slot incorrectly rejects valid blocks. Validate the field only
            # as an independent non-negative integer when the provider returns it.
            if raw.get("blockHeight") is not None:
                _safe_int(raw.get("blockHeight"), "Solana block height")
            if not _is_solana_hash(raw.get("blockhash")):
                raise BlockchainDataError("Invalid Solana blockhash")

            return raw["blockhash"]

        if self.kind == "tron":
            raw = _require_dict(
                self._rest(
                    "/wallet/getblockbynum", {"num": height}, "json"
                ),
                "TRON block",
            )
            header = _require_dict(
                raw.get("block_header"), "TRON header"
            )
            header_data = _require_dict(
                header.get("raw_data"), "TRON header data"
            )
            if _safe_int(
                header_data.get("number"), "TRON height", 1
            ) != height:
                raise BlockchainDataError("TRON block height mismatch")
            value = raw.get("blockID")
            if not _is_hex_hash(value):
                raise BlockchainDataError("Invalid TRON block hash")
            return value.lower()

        if self.kind == "xrpl":
            raw = _require_dict(
                self._request(
                    "",
                    {"method": "ledger", "params": [{
                        "ledger_index": height,
                        "transactions": False,
                        "expand": False,
                    }]},
                    "json",
                ),
                "XRPL ledger",
            )
            result = _require_dict(raw.get("result"), "XRPL result")

            if result.get("validated") is not True:
                raise BlockchainDataError("XRPL ledger not validated")
            actual_index = _safe_int(
                result.get("ledger_index"), "XRPL ledger index", 1
            )
            if actual_index != height:
                raise BlockchainDataError("XRPL ledger index mismatch")

            ledger = _require_dict(
                result.get("ledger"), "XRPL ledger"
            )
            value = (
                ledger.get("ledger_hash")
                or result.get("ledger_hash")
            )

            if not _is_hex_hash(value):
                raise BlockchainDataError("Invalid XRPL ledger hash")

            return value.lower()

        raise BlockchainDataError("Unsupported network")

    # ------------------------------------------------------------------------
    # BTC
    # ------------------------------------------------------------------------

    def _get_btc_block(self, height):
        block_hash = self._rest(
            f"/block-height/{height}", response_format="text"
        )

        if not _is_hex_hash(block_hash):
            raise BlockchainDataError("Invalid BTC block hash")
        block_hash = block_hash.lower()

        info = _require_dict(
            self._rest(f"/block/{block_hash}", response_format="json"),
            "BTC block info",        )

        if (
            str(info.get("id", "")).lower() != block_hash
            or _safe_int(info.get("height"), "BTC height") != height
        ):
            raise BlockchainDataError("BTC block identity mismatch")

        tx_count = _safe_int(
            info.get("tx_count"), "BTC tx count", 1
        )

        parent = info.get("previousblockhash")
        if height > 0 and not _is_hex_hash(parent):
            raise BlockchainDataError("Invalid BTC parent hash")

        block = {
            "height": height,
            "hash": block_hash,
            "parent_hash": parent.lower() if parent else None,
            "timestamp": _safe_int(
                info.get("timestamp"), "BTC timestamp"
            ),
            "tx_count": tx_count,
        }

        events = []
        seen = set()

        for start in range(0, tx_count, 25):
            batch = self._rest(
                f"/block/{block_hash}/txs/{start}",
                response_format="json",
            )
            expected = min(25, tx_count - start)

            if not isinstance(batch, list) or len(batch) != expected:
                raise BlockchainDataError(
                    "Incomplete BTC transaction page"
                )

            for tx in batch:
                tx = _require_dict(tx, "BTC transaction")
                txid = tx.get("txid")

                if not _is_hex_hash(txid):
                    raise BlockchainDataError("Invalid BTC txid")
                txid = txid.lower()

                if txid in seen:
                    raise BlockchainDataError(
                        "Duplicate BTC transaction"
                    )
                seen.add(txid)

                inputs = tx.get("vin")
                if not isinstance(inputs, list):
                    raise BlockchainDataError("Invalid BTC inputs")

                for input_index, tx_input in enumerate(inputs):
                    tx_input = _require_dict(tx_input, "BTC input")
                    # Coinbase inputs do not represent a spend from a wallet.
                    if "coinbase" in tx_input:
                        continue
                    prevout = tx_input.get("prevout")
                    if prevout is None:
                        # Some API responses omit prevout details. Do not
                        # invent the sender or amount; mark the block incomplete.
                        raise BlockchainDataError(
                            f"BTC input prevout unavailable for {txid}:{input_index}"
                        )
                    prevout = _require_dict(prevout, "BTC prevout")
                    spent_sats = _safe_int(
                        prevout.get("value"), "BTC spent satoshis", 1
                    )
                    spent_address = prevout.get("scriptpubkey_address")
                    events.append(_make_event(
                        "BTC", "BTC", block, txid,
                        f"vin:{input_index}", "UTXO_SPEND",
                        spent_address, None, spent_sats, 8,
                        {
                            "vin": input_index,
                            "prev_txid": tx_input.get("txid"),
                            "prev_vout": tx_input.get("vout"),
                            "script_type": prevout.get("scriptpubkey_type"),
                        },
                    ))

                outputs = tx.get("vout")
                if not isinstance(outputs, list):
                    raise BlockchainDataError("Invalid BTC outputs")

                for index, output in enumerate(outputs):
                    output = _require_dict(output, "BTC output")
                    sats = _safe_int(
                        output.get("value"), "BTC satoshis"
                    )
                    if not sats:
                        continue

                    events.append(_make_event(
                        "BTC", "BTC", block, txid,
                        f"vout:{index}", "UTXO_OUTPUT",
                        None,
                        output.get("scriptpubkey_address"),
                        sats, 8,
                        {
                            "vout": index,
                            "script_type": output.get(
                                "scriptpubkey_type"
                            ),
                        },
                    ))

        return block, events

    # ------------------------------------------------------------------------
    # EVM
    # ------------------------------------------------------------------------

    def _get_evm_block(self, height):
        raw = _require_dict(
            self._rpc(
                "eth_getBlockByNumber", [hex(height), True]
            ),
            "EVM block",
        )

        if not _is_hex_hash(raw.get("hash")):
            raise BlockchainDataError("Invalid EVM block hash")

        if _hex_int(raw.get("number"), "EVM block number") != height:
            raise BlockchainDataError("EVM block height mismatch")

        parent = raw.get("parentHash")
        if not _is_hex_hash(parent):
            raise BlockchainDataError("Invalid EVM parent hash")

        txs = raw.get("transactions")
        if not isinstance(txs, list):
            raise BlockchainDataError("Invalid EVM transaction list")

        block = {
            "height": height,
            "hash": raw["hash"].lower(),
            "parent_hash": parent.lower(),
            "timestamp": _hex_int(
                raw.get("timestamp"), "EVM timestamp"
            ),
            "tx_count": len(txs),
        }

        events = []
        successful_tx_hashes = set()
        successful_receipts = {}
        seen_tx_hashes = set()

        # Validate transaction identities first, then fetch receipts in batches.
        # This avoids one HTTP round-trip per transaction on busy EVM blocks.
        tx_hashes = []
        for tx_index, tx in enumerate(txs):
            tx = _require_dict(tx, "EVM transaction")
            tx_hash = tx.get("hash")
            if not _is_hex_hash(tx_hash):
                raise BlockchainDataError("Invalid EVM tx hash")
            tx_hash = tx_hash.lower()
            if tx_hash in seen_tx_hashes:
                raise BlockchainDataError("Duplicate EVM transaction hash")
            seen_tx_hashes.add(tx_hash)
            if (
                str(tx.get("blockHash", "")).lower() != block["hash"]
                or _hex_int(tx.get("blockNumber"), "tx block number") != height
                or _hex_int(tx.get("transactionIndex"), "tx transaction index") != tx_index
            ):
                raise BlockchainDataError("EVM transaction block/index mismatch")
            tx_hashes.append(tx_hash)

        receipts_by_hash = {}
        receipt_batch_size = 100
        for offset in range(0, len(tx_hashes), receipt_batch_size):
            batch_hashes = tx_hashes[offset:offset + receipt_batch_size]
            batch_calls = [
                ("eth_getTransactionReceipt", [tx_hash])
                for tx_hash in batch_hashes
            ]
            try:
                batch_receipts = self._rpc_batch(batch_calls)
                if len(batch_receipts) != len(batch_hashes):
                    raise BlockchainDataError("Incomplete EVM receipt batch")
            except (BlockchainAPIError, BlockchainDataError, BlockchainRPCError) as exc:
                # Some public RPC gateways disable JSON-RPC batching. Fall back
                # to single calls for compatibility; the same deadline still
                # applies, so an incomplete block is never committed.
                LOG.warning(
                    "%s receipt batch unavailable at block %s; using individual calls: %s",
                    self.network, height, str(exc)[:200],
                )
                batch_receipts = [
                    self._rpc("eth_getTransactionReceipt", [tx_hash])
                    for tx_hash in batch_hashes
                ]
            receipts_by_hash.update(zip(batch_hashes, batch_receipts))

        for tx_index, tx in enumerate(txs):
            tx = _require_dict(tx, "EVM transaction")
            tx_hash = tx.get("hash")

            if not _is_hex_hash(tx_hash):
                raise BlockchainDataError("Invalid EVM tx hash")
            tx_hash = tx_hash.lower()

            if (
                str(tx.get("blockHash", "")).lower() != block["hash"]
                or _hex_int(tx.get("blockNumber"), "tx block number") != height
                or _hex_int(tx.get("transactionIndex"), "tx transaction index") != tx_index
            ):
                raise BlockchainDataError(
                    "EVM transaction block mismatch"
                )

            sender = tx.get("from")
            recipient = tx.get("to")

            if not isinstance(sender, str) or not re.fullmatch(
                r"0x[0-9a-fA-F]{40}", sender
            ):
                raise BlockchainDataError("Invalid EVM sender")

            if recipient is not None and (
                not isinstance(recipient, str)
                or not re.fullmatch(
                    r"0x[0-9a-fA-F]{40}", recipient
                )
            ):
                raise BlockchainDataError("Invalid EVM recipient")

            value = _hex_int(tx.get("value"), "EVM value")

            # A receipt is mandatory for every transaction. If it is
            # unavailable, malformed, or mismatched, abort this block:
            # never advance the cursor while silently dropping its facts.
            receipt = receipts_by_hash.get(tx_hash)
            if not isinstance(receipt, dict):
                raise BlockchainDataError(
                    f"Missing or malformed receipt for {tx_hash}"
                )

            receipt_tx_hash = receipt.get("transactionHash")
            receipt_block_hash = receipt.get("blockHash")
            receipt_block_number = _hex_int(
                receipt.get("blockNumber"), "receipt block"
            )
            receipt_status = receipt.get("status")

            if not (
                _is_hex_hash(receipt_tx_hash)
                and receipt_tx_hash.lower() == tx_hash
                and _is_hex_hash(receipt_block_hash)
                and receipt_block_hash.lower() == block["hash"]
                and receipt_block_number == height
            ):
                raise BlockchainDataError(
                    f"Receipt identity mismatch for {tx_hash}"
                )

            if receipt_status == "0x0":
                continue
            if receipt_status != "0x1":
                raise BlockchainDataError(
                    f"Unknown receipt status for {tx_hash}"
                )

            successful_tx_hashes.add(tx_hash)
            successful_receipts[tx_hash] = receipt

            if value == 0:
                continue

            if recipient is None:
                recipient = receipt.get("contractAddress")
                if not isinstance(recipient, str) or not re.fullmatch(
                    r"0x[0-9a-fA-F]{40}", recipient
                ):
                    raise BlockchainDataError(
                        f"Invalid contract creation address for {tx_hash}"
                    )

            events.append(_make_event(
                self.network,
                self.config["symbol"],
                block,
                tx_hash,
                "tx:0",
                "NATIVE_TRANSFER",
                sender,
                recipient,
                value,
                self.config["decimals"],
                {
                    "transaction_type": "top_level_value",
                    "chain_id": self.config["chain_id"],
                },
            ))

        if EVM_TRACE_ENABLED:
            events.extend(
                self._get_evm_internal_events(
                    height, block, successful_tx_hashes, seen_tx_hashes
                )
            )

        # Receipt logs are authoritative for this block's transaction set.
        # Avoid a second eth_getLogs query whose response can disagree with
        # transaction receipts or be incomplete at a provider.
        events.extend(self._get_evm_token_events(
            height, block, successful_receipts
        ))

        return block, events

    def _get_evm_token_decimals(self, contract, height):
        # ERC-20 metadata is read at the event's block height, not `latest`.
        # This avoids applying today's token metadata to historical transfers.
        cache_key = (contract.lower(), int(height))
        if cache_key in self._token_decimals_cache:
            return self._token_decimals_cache[cache_key]
        decimals = 0
        decimals_known = False
        try:
            result = self._rpc("eth_call", [
                {"to": contract, "data": "0x313ce567"}, hex(height)
            ])
            if isinstance(result, str) and re.fullmatch(r"0x[0-9a-fA-F]{64}", result):
                candidate = int(result, 16)
                if 0 <= candidate <= 255:
                    decimals = candidate
                    decimals_known = True
                else:
                    self.token_warnings.append(
                        f"ERC-20 decimals out of range for {contract}; raw units stored"
                    )
            else:
                self.token_warnings.append(
                    f"ERC-20 decimals unavailable for {contract}; raw units stored"
                )
        except CycleDeadlineExceeded:
            raise
        except Exception as exc:
            self.token_warnings.append(
                f"ERC-20 decimals unavailable for {contract}: {str(exc)[:160]}; raw units stored"
            )
        if not decimals_known:
            self._token_decimals_unknown.add(cache_key)
        self._token_decimals_cache[cache_key] = decimals
        return decimals

    def _get_evm_token_events(self, height, block, successful_receipts):
        """Extract ERC-20 Transfer events only from verified successful receipts."""
        transfer_topic = (
            "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"
        )
        events = []
        seen_log_indices = set()
        for tx_hash, receipt in successful_receipts.items():
            if not isinstance(receipt, dict):
                raise BlockchainDataError("Malformed successful EVM receipt")
            logs = receipt.get("logs")
            if not isinstance(logs, list):
                raise BlockchainDataError(
                    f"Receipt logs missing or malformed for {tx_hash}"
                )
            receipt_tx_index = _hex_int(
                receipt.get("transactionIndex"), "receipt transaction index"
            )
            for log in logs:
                log = _require_dict(log, "ERC-20 receipt log")
                # Every receipt log must belong to the verified receipt and
                # canonical block before it can be considered for extraction.
                if str(log.get("transactionHash", "")).lower() != tx_hash:
                    raise BlockchainDataError("Receipt log transaction hash mismatch")
                if str(log.get("blockHash", "")).lower() != block["hash"]:
                    raise BlockchainDataError("Receipt log block hash mismatch")
                if _hex_int(log.get("blockNumber"), "receipt log block") != height:
                    raise BlockchainDataError("Receipt log block number mismatch")
                if _hex_int(log.get("transactionIndex"), "receipt log transaction index") != receipt_tx_index:
                    raise BlockchainDataError("Receipt log transaction index mismatch")

                topics = log.get("topics")
                if not isinstance(topics, list):
                    raise BlockchainDataError("Malformed EVM receipt log topics")
                # LOG0 is a valid EVM opcode: it emits a log with no topics.
                # It cannot be an ERC-20 Transfer, so ignore it safely.
                if not topics:
                    continue
                if not isinstance(topics[0], str) or topics[0].lower() != transfer_topic:
                    continue

                # ERC-721 Transfer has four topics and no ERC-20 data amount.
                if len(topics) == 4:
                    continue
                if len(topics) != 3:
                    raise BlockchainDataError("Malformed ERC-20 Transfer topics")
                contract = log.get("address")
                if not isinstance(contract, str) or not re.fullmatch(r"0x[0-9a-fA-F]{40}", contract):
                    raise BlockchainDataError("Invalid ERC-20 contract address")
                if not all(
                    isinstance(topic, str)
                    and re.fullmatch(r"0x0{24}[0-9a-fA-F]{40}", topic)
                    for topic in topics[1:]
                ):
                    raise BlockchainDataError(
                        "Invalid ERC-20 indexed address padding"
                    )
                data = log.get("data")
                if not isinstance(data, str) or not re.fullmatch(r"0x[0-9a-fA-F]{64}", data):
                    raise BlockchainDataError("Invalid ERC-20 transfer amount")
                log_index = _hex_int(log.get("logIndex"), "ERC-20 log index")
                if log_index in seen_log_indices:
                    raise BlockchainDataError("Duplicate ERC-20 receipt log index")
                seen_log_indices.add(log_index)
                amount = int(data, 16)
                if amount == 0:
                    continue
                sender = "0x" + topics[1][-40:]
                recipient = "0x" + topics[2][-40:]
                contract_key = contract.lower()
                decimals = self._get_evm_token_decimals(contract_key, height)
                events.append(_make_event(
                    self.network, f"ERC20:{contract_key}", block,
                    tx_hash, f"erc20:log:{log_index}",
                    "TOKEN_TRANSFER", sender, recipient, amount, decimals,
                    {"token_standard": "ERC-20", "contract": contract_key,
                     "log_index": log_index,
                     "decimals_known": (contract_key, height) not in self._token_decimals_unknown},
                ))
        return events

    def _mark_trace_incomplete(self, message):
        self.trace_incomplete = True
        if not self.trace_warning:
            self.trace_warning = str(message)[:500]

    def _get_evm_internal_events(
        self, height, block, successful_tx_hashes, block_tx_hashes
    ):
        successful_tx_hashes = {
            str(tx_hash).lower()
            for tx_hash in successful_tx_hashes
            if _is_hex_hash(tx_hash)
        }
        block_tx_hashes = {
            str(tx_hash).lower()
            for tx_hash in block_tx_hashes
            if _is_hex_hash(tx_hash)
        }

        methods = tuple(
            method for method in EVM_TRACE_METHODS
            if method not in self._trace_unsupported
        )

        if not methods:
            self._mark_trace_incomplete(
                "No supported EVM trace RPC method"
            )
            return []

        result = None
        selected_method = None
        unsupported_messages = []

        for method in methods:
            params = (
                [hex(height)]
                if method == "trace_block"
                else [hex(height), {"tracer": "callTracer"}]
            )

            try:
                candidate = self._rpc(method, params)
                if not isinstance(candidate, list):
                    self._mark_trace_incomplete(
                        f"{method} returned malformed trace structure"
                    )
                    return []
                if not candidate:
                    unsupported_messages.append(
                        f"{method}: empty result; coverage not established"
                    )
                    continue
                result = candidate
                selected_method = method
                self.trace_method = method
                break

            except BlockchainRPCError as exc:
                if exc.code in (-32601, -32602, -32000, -32004):
                    self._trace_unsupported.add(method)
                    unsupported_messages.append(
                        f"{method}: {exc.message}"
                    )
                    continue
                self._mark_trace_incomplete(
                    f"Trace RPC error: {exc.message}"
                )
                return []

            except CycleDeadlineExceeded:
                raise
            except Exception as exc:
                self._mark_trace_incomplete(
                    f"Trace unavailable: {exc}"
                )
                return []

        if result is None:
            self._mark_trace_incomplete(
                "No supported EVM trace RPC method: "
                + "; ".join(unsupported_messages)
            )
            return []

        events = []
        seen = set()
        observed_tx_hashes = set()
        structurally_valid = True

        def add_trace(
            tx_hash, path, trace_type, sender, recipient,
            value_raw, failed=False, raw_trace=None,
        ):
            nonlocal structurally_valid

            if failed:
                return

            if not _is_hex_hash(tx_hash):
                structurally_valid = False
                self._mark_trace_incomplete(
                    "Trace entry has invalid transaction hash"
                )
                return

            tx_hash = tx_hash.lower()
            observed_tx_hashes.add(tx_hash)

            if tx_hash not in block_tx_hashes:
                structurally_valid = False
                self._mark_trace_incomplete(
                    f"Trace transaction not in current block: {tx_hash}"
                )
                return

            if tx_hash not in successful_tx_hashes:
                self._mark_trace_incomplete(
                    f"Trace belongs to reverted/unverified transaction: "
                    f"{tx_hash}"
                )
                return

            trace_type = str(trace_type).lower()
            if trace_type not in (
                "call", "create", "create2", "suicide",
                "selfdestruct",
            ):
                return

            if not isinstance(sender, str) or not re.fullmatch(
                r"0x[0-9a-fA-F]{40}", sender
            ):
                structurally_valid = False
                self._mark_trace_incomplete(
                    "Trace has invalid sender address"
                )
                return

            if not isinstance(recipient, str) or not re.fullmatch(
                r"0x[0-9a-fA-F]{40}", recipient
            ):
                structurally_valid = False
                self._mark_trace_incomplete(
                    "Trace has invalid recipient address"
                )
                return

            try:
                value = _evm_trace_value(value_raw)
            except BlockchainDataError:
                structurally_valid = False
                self._mark_trace_incomplete(
                    "Trace has invalid native amount"
                )
                return

            if value <= 0:
                return

            path_text = ".".join(str(x) for x in path)
            event_index = (
                f"internal:{tx_hash}:{trace_type}:{path_text}"
            )

            identity = (tx_hash, event_index)
            if identity in seen:
                structurally_valid = False
                self._mark_trace_incomplete("Duplicate EVM trace path")
                return
            seen.add(identity)

            events.append(_make_event(
                self.network,
                self.config["symbol"],
                block,
                tx_hash,
                event_index,
                "INTERNAL_NATIVE_TRANSFER",
                sender,
                recipient,
                value,
                self.config["decimals"],
                {
                    "trace_method": selected_method,
                    "trace_type": trace_type,
                    "trace_address": list(path),
                    "internal": True,
                    "raw_trace": raw_trace or {},
                },
            ))

        if selected_method == "trace_block":
            # Parity may return a child trace without its own error even when
            # an ancestor reverted. Exclude the entire reverted subtree.
            failed_trace_paths = {}
            for candidate in result:
                if not isinstance(candidate, dict) or not candidate.get("error"):
                    continue
                candidate_hash = candidate.get("transactionHash")
                candidate_path = candidate.get("traceAddress")
                if _is_hex_hash(candidate_hash) and isinstance(candidate_path, list):
                    try:
                        normalized_path = tuple(
                            _safe_int(x, "trace path") for x in candidate_path
                        )
                    except BlockchainDataError:
                        continue
                    failed_trace_paths.setdefault(candidate_hash.lower(), set()).add(normalized_path)

            for trace in result:
                if not isinstance(trace, dict):
                    structurally_valid = False
                    self._mark_trace_incomplete(
                        "Malformed Parity trace entry"
                    )
                    continue

                path = trace.get("traceAddress")
                tx_hash = trace.get("transactionHash")
                if not isinstance(path, list):
                    structurally_valid = False
                    self._mark_trace_incomplete(
                        "Parity trace missing traceAddress"
                    )
                    continue

                try:
                    path = [
                        _safe_int(x, "trace path") for x in path
                    ]
                except BlockchainDataError:
                    structurally_valid = False
                    self._mark_trace_incomplete(
                        "Invalid Parity trace path"
                    )
                    continue

                # Root trace is the top-level transaction, stored separately.
                if not path:
                    if not _is_hex_hash(tx_hash) or (
                        tx_hash.lower() not in block_tx_hashes
                    ):
                        structurally_valid = False
                        self._mark_trace_incomplete(
                            "Parity root trace has unknown transaction"
                        )
                    else:
                        observed_tx_hashes.add(tx_hash.lower())
                    continue

                action = trace.get("action")
                if not isinstance(action, dict):
                    structurally_valid = False
                    self._mark_trace_incomplete(
                        "Parity trace missing action"
                    )
                    continue

                trace_type = str(trace.get("type", "")).lower()
                if trace.get("error"):
                    continue
                if _is_hex_hash(tx_hash):
                    failed_paths = failed_trace_paths.get(tx_hash.lower(), set())
                    if any(tuple(path[:depth]) in failed_paths
                           for depth in range(1, len(path) + 1)):
                        continue

                if trace_type in ("call", "create", "create2"):
                    result_data = trace.get("result")
                    if not isinstance(result_data, dict):
                        structurally_valid = False
                        self._mark_trace_incomplete(
                            "Parity successful trace missing result"
                        )
                        continue

                    sender = action.get("from")
                    if trace_type == "call":
                        recipient = action.get("to")
                        value = action.get("value", "0x0")
                    else:
                        recipient = (
                            result_data.get("address")
                            or result_data.get("createdAddress")
                        )
                        value = action.get("value", "0x0")

                    add_trace(
                        tx_hash, path, trace_type, sender,
                        recipient, value, raw_trace=trace,
                    )

                elif trace_type in ("suicide", "selfdestruct"):
                    add_trace(
                        tx_hash, path, trace_type,
                        action.get("address"),
                        action.get("refundAddress"),
                        action.get("balance", "0x0"),
                        raw_trace=trace,
                    )

        elif selected_method == "debug_traceBlockByNumber":
            def walk_call(tx_hash, node, path, is_root=False):
                nonlocal structurally_valid
                if not isinstance(node, dict):
                    structurally_valid = False
                    self._mark_trace_incomplete(
                        "Malformed Geth callTracer node"
                    )
                    return

                node_type = str(node.get("type", "")).lower()
                failed = (
                    bool(node.get("error"))
                    or bool(node.get("revertReason"))
                )
                if failed:
                    return

                if not is_root:
                    if node_type in ("selfdestruct", "suicide"):
                        sender = node.get("from") or node.get("address")
                        recipient = node.get("to") or node.get("refundAddress")
                    else:
                        sender = node.get("from")
                        recipient = node.get("to") or node.get("createdAddress")

                    add_trace(
                        tx_hash, path, node_type, sender, recipient,
                        node.get("value", "0x0"), raw_trace=node,
                    )

                children = node.get("calls", [])
                if not isinstance(children, list):
                    structurally_valid = False
                    self._mark_trace_incomplete(
                        "Invalid Geth callTracer children"
                    )
                    return

                for index, child in enumerate(children):
                    walk_call(tx_hash, child, path + [index], False)

            for trace in result:
                if not isinstance(trace, dict):
                    structurally_valid = False
                    self._mark_trace_incomplete(
                        "Malformed Geth trace entry"
                    )
                    continue

                tx_hash = trace.get("txHash") or trace.get("transactionHash")
                root = trace.get("result")
                if not _is_hex_hash(tx_hash):
                    structurally_valid = False
                    self._mark_trace_incomplete(
                        "Geth trace entry missing transaction hash"
                    )
                    continue
                tx_hash = tx_hash.lower()
                if tx_hash not in block_tx_hashes:
                    structurally_valid = False
                    self._mark_trace_incomplete(
                        "Geth trace references transaction outside block"
                    )
                    continue
                observed_tx_hashes.add(tx_hash)

                if not isinstance(root, dict):
                    structurally_valid = False
                    self._mark_trace_incomplete(
                        "Geth trace missing result"
                    )
                    continue
                walk_call(tx_hash, root, [], True)

        # Providers vary: an empty array is not proof that all transactions
        # were traced. A non-empty list also cannot establish coverage for
        # transactions with no trace records. Report only best-effort status.
        if not structurally_valid:
            self._mark_trace_incomplete("Trace structure/identity incomplete")
        else:
            self._mark_trace_incomplete(
                "Trace RPC returned data, but provider completeness cannot "
                "be independently established; traces are best-effort"
            )

        return events

    # ------------------------------------------------------------------------
    # SOLANA
    # ------------------------------------------------------------------------

    def _get_solana_block(self, slot):
        try:
            raw = self._solana_get_block(slot, "full")
        except BlockchainRPCError as exc:
            if (
                exc.code == -32007
                and self._solana_slot_is_skipped(slot)
            ):
                return None
            raise

        if raw is None:
            if self._solana_slot_is_skipped(slot):
                return None
            raise BlockchainAPIError(
                "Solana null block not verified skipped"
            )

        raw = _require_dict(raw, "Solana block")

        # blockHeight and slot are different Solana counters. A skipped slot
        # means blockHeight is generally lower than slot; never compare them.
        if raw.get("blockHeight") is not None:
            _safe_int(raw.get("blockHeight"), "Solana block height")

        blockhash = raw.get("blockhash")
        parent = raw.get("previousBlockhash")

        if not _is_solana_hash(blockhash):
            raise BlockchainDataError("Invalid Solana blockhash")

        if not _is_solana_hash(parent):
            raise BlockchainDataError(
                "Invalid Solana previousBlockhash"
            )

        timestamp = raw.get("blockTime")
        timestamp = (
            _safe_int(timestamp, "Solana block time")
            if timestamp is not None else None
        )

        txs = raw.get("transactions")
        if not isinstance(txs, list):
            raise BlockchainDataError(
                "Invalid Solana transactions"
            )

        block = {
            "height": slot,
            "hash": blockhash,
            "parent_hash": parent,
            "timestamp": timestamp,
            "tx_count": len(txs),
        }

        events = []

        for item in txs:
            item = _require_dict(item, "Solana transaction")
            meta = _require_dict(
                item.get("meta"), "Solana metadata"
            )

            if meta.get("err") is not None:
                continue

            transaction = _require_dict(
                item.get("transaction"),
                "Solana transaction body",
            )

            signatures = transaction.get("signatures")

            if (
                not isinstance(signatures, list)
                or not signatures
                or not _is_solana_signature(signatures[0])
            ):
                raise BlockchainDataError(
                    "Invalid Solana signature"
                )

            signature = signatures[0]

            message = _require_dict(
                transaction.get("message"), "Solana message"
            )

            instructions = message.get("instructions")
            if not isinstance(instructions, list):
                raise BlockchainDataError(
                    "Invalid Solana instructions"
                )

            for ix, instruction in enumerate(instructions):
                self._solana_instruction_event(
                    events, block, signature,
                    f"outer:{ix}", instruction, message, meta,
                )
                self._solana_token_instruction_event(
                    events, block, signature, f"outer:{ix}",
                    instruction, message, meta,
                )

            groups = meta.get("innerInstructions")
            if groups is None:
                # Solana returns null when inner-instruction recording is
                # unavailable. CPI token transfers may therefore be missing;
                # fail closed and let BlockchainEngine keep the block cursor
                # at this slot until a complete RPC response is available.
                self.token_incomplete = True
                self.token_warnings.append(
                    f"Solana innerInstructions unavailable for {signature}; "
                    "CPI transfers cannot be verified"
                )
                continue
            if not isinstance(groups, list):
                raise BlockchainDataError(
                    "Invalid Solana inner instructions"
                )

            for group in groups:
                if not isinstance(group, dict):
                    raise BlockchainDataError(
                        "Invalid Solana inner instruction group"
                    )

                outer = _safe_int(
                    group.get("index"), "inner group index"
                )
                inner_list = group.get("instructions")

                if not isinstance(inner_list, list):
                    raise BlockchainDataError(
                        "Invalid Solana inner instruction list"
                    )

                for ix, instruction in enumerate(inner_list):
                    self._solana_instruction_event(
                        events, block, signature,
                        f"inner:{outer}:{ix}", instruction, message, meta,
                    )
                    self._solana_token_instruction_event(
                        events, block, signature,
                        f"inner:{outer}:{ix}", instruction, message, meta,
                    )

        return block, events

    def _solana_token_instruction_event(
        self, events, block, signature, index, instruction, message, meta
    ):
        if not isinstance(instruction, dict):
            return
        program = instruction.get("program")
        program_id = instruction.get("programId")
        token_programs = {
            "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA",
            "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb",
        }
        token_2022_program = "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
        is_token_2022 = (
            program == "spl-token-2022" or program_id == token_2022_program
        )
        if program not in ("spl-token", "spl-token-2022") and program_id not in token_programs:
            return

        parsed = instruction.get("parsed")
        kind = None
        info = None
        if isinstance(parsed, dict):
            kind = parsed.get("type")
            info = parsed.get("info")
        else:
            # Compiled SPL Token instructions: Transfer=3, TransferChecked=12.
            try:
                raw_data = _decode_solana_instruction_data(instruction.get("data"))
                accounts = instruction.get("accounts")
                if not isinstance(accounts, list):
                    raise BlockchainDataError("Missing compiled SPL accounts")
                keys = message.get("accountKeys", [])
                loaded = meta.get("loadedAddresses") or {}
                if isinstance(keys, list):
                    key_list = [x.get("pubkey") if isinstance(x, dict) else x for x in keys]
                else:
                    key_list = []
                if isinstance(loaded, dict):
                    key_list += list(loaded.get("writable") or []) + list(loaded.get("readonly") or [])
                def resolve_account(value):
                    if isinstance(value, int) and not isinstance(value, bool):
                        return key_list[value] if 0 <= value < len(key_list) else None
                    return value if isinstance(value, str) else None
                resolved = [resolve_account(x) for x in accounts]
                if raw_data and raw_data[0] == 3 and len(raw_data) >= 9 and len(resolved) >= 2:
                    kind = "transfer"
                    info = {"source": resolved[0], "destination": resolved[1],
                            "amount": str(int.from_bytes(raw_data[1:9], "little"))}
                elif raw_data and raw_data[0] == 12 and len(raw_data) >= 10 and len(resolved) >= 3:
                    kind = "transferChecked"
                    info = {"source": resolved[0], "mint": resolved[1],
                            "destination": resolved[2],
                            "tokenAmount": {"amount": str(int.from_bytes(raw_data[1:9], "little")),
                                            "decimals": raw_data[9]}}
                elif raw_data and raw_data[0] == 27 and is_token_2022:
                    # ConfidentialTransferExtension sub-instruction 7 is a
                    # confidential transfer. Other known setup/account
                    # instructions do not represent an inter-wallet transfer.
                    if len(raw_data) < 2:
                        self.token_incomplete = True
                        self.token_warnings.append(
                            f"Malformed Token-2022 confidential-transfer instruction at {signature}:{index}"
                        )
                    elif raw_data[1] == 7:
                        self.token_incomplete = True
                        self.token_warnings.append(
                            f"Confidential Token-2022 transfer requires specialized decoding at {signature}:{index}"
                        )
                    elif raw_data[1] not in {0, 1, 2, 3, 4, 5, 6, 8, 9, 10, 11, 12}:
                        self.token_incomplete = True
                        self.token_warnings.append(
                            f"Unknown Token-2022 confidential extension instruction at {signature}:{index}"
                        )
                    return
                elif raw_data and raw_data[0] == 26 and is_token_2022:
                    # Token-2022 TransferFeeExtension:
                    # sub-instruction 1 is TransferCheckedWithFee:
                    # [26, 1, amount:u64 LE, decimals:u8, fee:u64 LE].
                    # Other extension sub-instructions do not themselves
                    # represent token transfers and are safely ignored.
                    if len(raw_data) >= 19 and raw_data[1] == 1 and len(resolved) >= 4:
                        kind = "transferCheckedWithFee"
                        info = {
                            "source": resolved[0],
                            "mint": resolved[1],
                            "destination": resolved[2],
                            "tokenAmount": {
                                "amount": str(int.from_bytes(raw_data[2:10], "little")),
                                "decimals": raw_data[10],
                            },
                            "feeAmount": str(int.from_bytes(raw_data[11:19], "little")),
                        }
                    elif len(raw_data) >= 2 and raw_data[1] != 1:
                        return
                    else:
                        self.token_incomplete = True
                        self.token_warnings.append(
                            f"Malformed Token-2022 TransferCheckedWithFee instruction at {signature}:{index}"
                        )
                        return
                else:
                    # Other SPL opcodes are not transfer instructions.
                    return
            except BlockchainDataError as exc:
                self.token_incomplete = True
                self.token_warnings.append(
                    f"Undecoded compiled SPL instruction at {signature}:{index}: {exc}"
                )
                return

        original_kind = kind
        if kind == "transferCheckedWithFee":
            kind = "transferChecked"
        elif (
            isinstance(kind, str)
            and (
                "confidential" in kind.lower()
                or (
                    kind.lower().startswith("transfer")
                    and "extension" not in kind.lower()
                )
            )
            and kind not in ("transfer", "transferChecked")
        ):
            self.token_incomplete = True
            self.token_warnings.append(
                f"Unsupported parsed SPL transfer variant {kind} at {signature}:{index}"
            )
            return
        if kind not in ("transfer", "transferChecked"):
            return
        if not isinstance(info, dict):
            raise BlockchainDataError("Malformed SPL transfer instruction")
        source = info.get("source")
        destination = info.get("destination")
        if not isinstance(source, str) or not isinstance(destination, str):
            raise BlockchainDataError("Invalid SPL token accounts")

        token_amount = info.get("tokenAmount")
        decimals_known = False
        if kind == "transferChecked":
            if not isinstance(token_amount, dict):
                raise BlockchainDataError("Missing SPL checked token amount")
            amount = _safe_int(token_amount.get("amount"), "SPL amount", 1)
            decimals = _safe_int(token_amount.get("decimals"), "SPL decimals")
            decimals_known = True
            mint = info.get("mint")
        else:
            amount = _safe_int(info.get("amount"), "SPL amount", 1)
            decimals = 0
            mint = None
            account_keys = message.get("accountKeys", [])
            if not isinstance(account_keys, list):
                account_keys = []
            account_names = [key.get("pubkey") if isinstance(key, dict) else key for key in account_keys]
            loaded = meta.get("loadedAddresses") or {}
            if isinstance(loaded, dict):
                account_names += list(loaded.get("writable") or []) + list(loaded.get("readonly") or [])
            for balance_set in (meta.get("preTokenBalances", []), meta.get("postTokenBalances", [])):
                if not isinstance(balance_set, list):
                    continue
                for entry in balance_set:
                    if not isinstance(entry, dict):
                        continue
                    account_index = entry.get("accountIndex")
                    if isinstance(account_index, int) and 0 <= account_index < len(account_names):
                        if account_names[account_index] in (source, destination):
                            mint = entry.get("mint")
                            ui = entry.get("uiTokenAmount") or {}
                            if isinstance(ui, dict) and ui.get("decimals") is not None:
                                decimals = _safe_int(ui.get("decimals"), "SPL decimals")
                                decimals_known = True
                                break
                if mint:
                    break
        if not isinstance(mint, str) or not mint:
            self.token_incomplete = True
            self.token_warnings.append(
                f"Unable to resolve SPL mint for {signature}:{index}"
            )
            return
        events.append(_make_event(
            "SOL", f"SPL:{mint}", block, signature,
            f"spl:{index}", "TOKEN_TRANSFER", source, destination,
            amount, decimals,
            {"token_standard": "SPL", "mint": mint,
             "instruction_type": original_kind or kind,
             "decimals_known": decimals_known,
             "fee_amount": (info.get("feeAmount") if original_kind == "transferCheckedWithFee" else None)},
        ))

    @staticmethod
    def _solana_instruction_event(
        events, block, signature, index, instruction, message=None, meta=None
    ):
        if not isinstance(instruction, dict):
            raise BlockchainDataError("Malformed Solana instruction")
        program = instruction.get("program")
        program_id = instruction.get("programId")
        if program != "system" and program_id != "11111111111111111111111111111111":
            return
        parsed = instruction.get("parsed")
        if isinstance(parsed, dict):
            kind = parsed.get("type")
            if kind not in ("transfer", "transferWithSeed"):
                return
            info = parsed.get("info")
            if not isinstance(info, dict):
                raise BlockchainDataError("Malformed parsed Solana System transfer")
            lamports = _safe_int(info.get("lamports"), "lamports", 1)
            source = info.get("source") or info.get("from")
            destination = info.get("destination") or info.get("to")
        else:
            # System Program Transfer instruction: u32 LE discriminator 2 + u64 LE lamports.
            raw_data = _decode_solana_instruction_data(instruction.get("data"))
            if len(raw_data) < 4:
                raise BlockchainDataError("Truncated compiled Solana System instruction")
            discriminator = int.from_bytes(raw_data[:4], "little")
            if discriminator != 2:
                return
            if len(raw_data) != 12:
                raise BlockchainDataError("Malformed compiled Solana System transfer data")
            accounts = instruction.get("accounts")
            if not isinstance(accounts, list) or len(accounts) < 2:
                raise BlockchainDataError("Missing compiled System transfer accounts")
            keys = (message or {}).get("accountKeys", [])
            loaded = (meta or {}).get("loadedAddresses") or (message or {}).get("loadedAddresses") or {}
            key_list = [x.get("pubkey") if isinstance(x, dict) else x for x in keys] if isinstance(keys, list) else []
            if isinstance(loaded, dict):
                key_list += list(loaded.get("writable") or []) + list(loaded.get("readonly") or [])
            def resolve(value):
                if isinstance(value, int) and not isinstance(value, bool):
                    return key_list[value] if 0 <= value < len(key_list) else None
                return value if isinstance(value, str) else None
            source, destination = resolve(accounts[0]), resolve(accounts[1])
            lamports = int.from_bytes(raw_data[4:12], "little")
        if not isinstance(source, str) or not isinstance(destination, str) or lamports <= 0:
            raise BlockchainDataError("Invalid compiled Solana System transfer")
        events.append(_make_event(
            "SOL", "SOL", block, signature, index,
            "NATIVE_TRANSFER", source, destination, lamports, 9,
            {"program": "system", "instruction_type": "transfer",
             "encoding": "parsed" if isinstance(parsed, dict) else "compiled"},
        ))

    # ------------------------------------------------------------------------
    # TRON
    # ------------------------------------------------------------------------

    def _get_trc20_decimals(self, contract):
        """Return only explicitly configured decimals; never apply today's metadata to old blocks."""
        contract_key = str(contract).lower()
        if contract_key in self._tron_token_decimals_cache:
            return self._tron_token_decimals_cache[contract_key]
        configured = self.config.get("token_decimals", {})
        decimals = None
        if isinstance(configured, dict):
            for key, value in configured.items():
                if str(key).lower() == contract_key:
                    candidate = _safe_int(value, "TRC-20 decimals")
                    if candidate > 36:
                        raise BlockchainDataError("TRC-20 decimals out of range")
                    decimals = candidate
                    break
        self._tron_token_decimals_cache[contract_key] = decimals
        return decimals

    def _get_tron_block(self, height):
        raw = _require_dict(
            self._rest(
                "/wallet/getblockbynum", {"num": height}, "json"
            ),
            "TRON block",
        )

        block_id = raw.get("blockID")
        if not _is_hex_hash(block_id):
            raise BlockchainDataError("Invalid TRON block ID")

        header = _require_dict(
            raw.get("block_header"), "TRON header"
        )
        header_data = _require_dict(
            header.get("raw_data"), "TRON header data"
        )

        if _safe_int(
            header_data.get("number"), "TRON height", 1
        ) != height:
            raise BlockchainDataError("TRON height mismatch")

        parent = header_data.get("parentHash")
        if not _is_hex_hash(parent):
            raise BlockchainDataError("Invalid TRON parent hash")

        txs = raw.get("transactions", [])
        # Empty TRON blocks may omit the repeated transactions field in some
        # node JSON encoders; explicit null is likewise treated as empty.
        if txs is None:
            txs = []
        if not isinstance(txs, list):
            raise BlockchainDataError("Invalid TRON transactions")

        block = {
            "height": height,
            "hash": block_id.lower(),
            "parent_hash": parent.lower(),
            "timestamp": _safe_int(
                header_data.get("timestamp"), "TRON timestamp"
            ) // 1000,
            "tx_count": len(txs),
        }

        events = []
        seen_txids = set()

        for tx in txs:
            tx = _require_dict(tx, "TRON transaction")
            txid = tx.get("txID")

            if not _is_hex_hash(txid):
                raise BlockchainDataError("Invalid TRON txid")
            txid = txid.lower()
            if txid in seen_txids:
                raise BlockchainDataError("Duplicate TRON transaction")
            seen_txids.add(txid)

            ret = tx.get("ret")
            if not isinstance(ret, list) or not ret:
                raise BlockchainDataError(
                    "TRON transaction missing execution result"
                )

            if not all(
                isinstance(x, dict)
                and x.get("contractRet") == "SUCCESS"
                for x in ret
            ):
                continue

            raw_data = _require_dict(
                tx.get("raw_data"), "TRON raw data"
            )
            contracts = raw_data.get("contract")

            if not isinstance(contracts, list):
                raise BlockchainDataError("Invalid TRON contracts")

            for index, contract in enumerate(contracts):
                contract = _require_dict(
                    contract, "TRON contract"
                )

                if contract.get("type") != "TransferContract":
                    continue

                parameter = _require_dict(
                    contract.get("parameter"), "TRON parameter"
                )
                value = _require_dict(
                    parameter.get("value"), "TRON value"
                )

                amount = _safe_int(
                    value.get("amount"), "TRON SUN", 1
                )
                owner = _tron_address(
                    value.get("owner_address")
                )
                recipient = _tron_address(
                    value.get("to_address")
                )

                if not owner or not recipient:
                    raise BlockchainDataError(
                        "Invalid TRON address"
                    )

                events.append(_make_event(
                    "TRX", "TRX", block, txid,
                    f"contract:{index}", "NATIVE_TRANSFER",
                    owner, recipient, amount, 6,
                    {"contract_type": "TransferContract"},
                ))

            # Only smart-contract calls can emit TRC-20 logs. Avoid an extra
            # transaction-info RPC for ordinary native transfers.
            has_trigger_call = any(
                isinstance(item, dict)
                and item.get("type") == "TriggerSmartContract"
                for item in contracts
            )
            if not has_trigger_call:
                continue

            # TRC-20 transfers are emitted as standard EVM-style Transfer logs.
            tx_info = self._rest(
                "/wallet/gettransactioninfobyid", {"value": txid}, "json"
            )
            if not isinstance(tx_info, dict) or not tx_info:
                self.token_incomplete = True
                self.token_warnings.append(
                    f"TRC-20 transaction info unavailable for {txid}"
                )
                continue
            info_id = tx_info.get("id")
            info_height = tx_info.get("blockNumber")
            receipt = tx_info.get("receipt")
            if (
                not isinstance(info_id, str)
                or info_id.lower() != txid
                or info_height is None
                or _safe_int(info_height, "TRON transaction-info block") != height
                or not isinstance(receipt, dict)
                or receipt.get("result") != "SUCCESS"
            ):
                self.token_incomplete = True
                self.token_warnings.append(
                    f"TRC-20 transaction info identity/status mismatch for {txid}"
                )
                continue
            logs = tx_info.get("log") or []
            if not isinstance(logs, list):
                raise BlockchainDataError("Invalid TRON transaction logs")
            transfer_topic = "ddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"
            for log_index, log in enumerate(logs):
                log = _require_dict(log, "TRC-20 log")
                topics = log.get("topics")
                data = log.get("data")
                if not isinstance(topics, list) or not topics:
                    continue
                if str(topics[0]).lower().removeprefix("0x") != transfer_topic:
                    continue
                if len(topics) == 4:
                    # Standard ERC-721 Transfer has four indexed topics.
                    # NFT collection is not part of this TRC-20 collector.
                    continue
                if len(topics) != 3:
                    self.token_incomplete = True
                    self.token_warnings.append(
                        f"Malformed TRC-20 Transfer topic count in {txid} "
                        f"at log {log_index}: expected 3, got {len(topics)}"
                    )
                    continue
                if not all(
                    isinstance(x, str)
                    and re.fullmatch(r"0{24}[0-9a-fA-F]{40}", x.removeprefix("0x"))
                    for x in topics[1:]
                ):
                    raise BlockchainDataError("Malformed TRC-20 indexed address padding")
                if not isinstance(data, str) or not re.fullmatch(r"(?:0x)?[0-9a-fA-F]{64}", data):
                    raise BlockchainDataError("Malformed TRC-20 amount")
                contract_hex = str(log.get("address", "")).removeprefix("0x")
                if contract_hex.startswith("41") and len(contract_hex) == 42:
                    contract_hex = contract_hex[2:]
                if not re.fullmatch(r"[0-9a-fA-F]{40}", contract_hex):
                    raise BlockchainDataError("Invalid TRC-20 contract address")
                contract = _tron_address("41" + contract_hex)
                sender = _tron_address("41" + topics[1].removeprefix("0x")[-40:])
                recipient = _tron_address("41" + topics[2].removeprefix("0x")[-40:])
                amount = int(data.removeprefix("0x"), 16)
                if amount <= 0:
                    continue
                if not contract or not sender or not recipient:
                    raise BlockchainDataError("Invalid TRC-20 address")
                decimals = self._get_trc20_decimals(contract)
                if decimals is None:
                    decimals = 0
                    decimals_known = False
                else:
                    decimals_known = True
                events.append(_make_event(
                    "TRX", f"TRC20:{contract}", block, txid,
                    f"trc20:{log_index}", "TOKEN_TRANSFER",
                    sender, recipient, amount, decimals,
                    {"token_standard": "TRC-20", "contract": contract,
                     "decimals_known": decimals_known,
                     "raw_amount_units": not decimals_known},
                ))

        return block, events

    # ------------------------------------------------------------------------
    # XRP
    # ------------------------------------------------------------------------

    def _get_xrpl_ledger(self, ledger_index):
        response = _require_dict(
            self._request(
                "",
                {"method": "ledger", "params": [{
                    "ledger_index": ledger_index,
                    "transactions": True,
                    "expand": True,
                }]},
                "json",
            ),
            "XRPL response",
        )

        result = _require_dict(
            response.get("result"), "XRPL result"
        )

        if result.get("validated") is not True:
            raise BlockchainDataError(
                "XRPL ledger not validated"
            )

        ledger = _require_dict(
            result.get("ledger"), "XRPL ledger"
        )

        actual = _safe_int(
            ledger.get(
                "ledger_index", result.get("ledger_index")
            ),
            "XRPL index", 1,
        )

        if actual != ledger_index:
            raise BlockchainDataError(
                "XRPL ledger index mismatch"
            )

        ledger_hash = (
            ledger.get("ledger_hash")
            or result.get("ledger_hash")
        )

        if not _is_hex_hash(ledger_hash):
            raise BlockchainDataError(
                "Invalid XRPL ledger hash"
            )

        parent = ledger.get("parent_hash")
        if ledger_index > 1 and not _is_hex_hash(parent):
            raise BlockchainDataError(
                "Missing or invalid XRPL parent hash"
            )

        close_time = ledger.get("close_time")
        timestamp = (
            946684800 + _safe_int(
                close_time, "XRPL close time"
            )
            if close_time is not None else None
        )

        txs = ledger.get("transactions")
        if not isinstance(txs, list):
            raise BlockchainDataError(
                "Invalid XRPL transactions"
            )

        block = {
            "height": ledger_index,
            "hash": ledger_hash.lower(),
            "parent_hash": parent.lower() if parent else None,
            "timestamp": timestamp,
            "tx_count": len(txs),
        }

        events = []

        for index, wrapper in enumerate(txs):
            wrapper = _require_dict(
                wrapper, "XRPL transaction wrapper"
            )

            tx = wrapper.get("tx")
            if not isinstance(tx, dict):
                tx = wrapper.get("tx_json")
            if not isinstance(tx, dict):
                tx = wrapper

            meta = (
                wrapper.get("meta")
                or wrapper.get("metaData")
                or wrapper.get("meta_data")
            )

            if tx.get("TransactionType") != "Payment":
                continue

            if not isinstance(meta, dict):
                self.token_incomplete = True
                self.token_warnings.append(
                    f"XRPL Payment metadata unavailable at ledger {ledger_index}, transaction {index}"
                )
                continue

            if meta.get("TransactionResult") != "tesSUCCESS":
                # A missing result is not equivalent to a failed payment: it
                # means the provider response is incomplete or malformed.
                if not meta.get("TransactionResult"):
                    self.token_incomplete = True
                    self.token_warnings.append(
                        f"XRPL Payment result missing at ledger {ledger_index}, transaction {index}"
                    )
                continue

            txid = tx.get("hash")
            if not _is_hex_hash(txid):
                raise BlockchainDataError(
                    "Invalid XRP transaction hash"
                )

            delivered = meta.get("delivered_amount")
            if delivered == "unavailable" or delivered is None:
                self.token_incomplete = True
                self.token_warnings.append(
                    f"XRPL delivered_amount unavailable at ledger {ledger_index}, transaction {txid}"
                )
                continue

            account = tx.get("Account")
            destination = tx.get("Destination")
            if not isinstance(account, str) or not isinstance(destination, str):
                raise BlockchainDataError("Invalid XRP Payment addresses")
            flags = _safe_int(tx.get("Flags", 0), "XRP flags")
            common_raw = {
                "transaction_type": "Payment",
                "partial_payment": bool(flags & 0x00020000),
                "delivered_amount_source": "meta.delivered_amount",
            }

            if isinstance(delivered, str):
                drops = _safe_int(delivered, "XRP drops", 1)
                events.append(_make_event(
                    "XRP", "XRP", block, txid.lower(),
                    f"payment:{index}", "NATIVE_PAYMENT",
                    account, destination, drops, 6, common_raw,
                ))
            elif isinstance(delivered, dict):
                # XRPL issued-currency amount: {currency, issuer, value}.
                currency = delivered.get("currency")
                issuer = delivered.get("issuer")
                value = delivered.get("value")
                if not isinstance(currency, str) or not currency or not isinstance(issuer, str) or not issuer:
                    raise BlockchainDataError("Malformed XRPL issued-currency amount")
                try:
                    amount_decimal = Decimal(str(value))
                except (InvalidOperation, ValueError, TypeError) as exc:
                    raise BlockchainDataError("Invalid XRPL issued-currency value") from exc
                if not amount_decimal.is_finite() or amount_decimal <= 0:
                    continue
                exponent = amount_decimal.as_tuple().exponent
                decimals = max(0, min(96, -exponent))
                scaled = amount_decimal * (Decimal(10) ** decimals)
                if scaled != scaled.to_integral_value():
                    raise BlockchainDataError("XRPL issued amount precision overflow")
                atomic = int(scaled)
                asset = f"XRP-IOU:{currency}:{issuer}"
                events.append(_make_event(
                    "XRP", asset, block, txid.lower(),
                    f"payment:{index}:iou", "ISSUED_CURRENCY_PAYMENT",
                    account, destination, atomic, decimals,
                    {**common_raw, "currency": currency, "issuer": issuer,
                     "delivered_value": str(amount_decimal)},
                ))
            else:
                raise BlockchainDataError("Unsupported XRPL delivered_amount format")

        return block, events


# ============================================================================
# ENGINE — REORG, CURSOR, COVERAGE, FINALITY
# ============================================================================

class BlockchainEngine:
    def __init__(self, database=None, networks=None):
        self.db = database or BlockchainDatabase()
        self.networks = copy.deepcopy(
            networks if networks is not None else NETWORKS
        )

        self._collect_lock = threading.Lock()
        self._lifecycle_lock = threading.RLock()
        self._stop_event = threading.Event()
        self._thread = None
        self._last_cycle = None
        # In-memory continuation state prevents a deep reorg scan from
        # repeatedly restarting at the tip or invalidating history on timeout.
        self._reorg_scan_state = {}

    def configure_network(self, network, enabled):
        name = _canonical_network_name(network)

        if name not in self.networks:
            raise ValueError(f"Unsupported network: {name}")
        if not isinstance(enabled, bool):
            raise ValueError("enabled must be bool")

        self.networks[name]["enabled"] = enabled

        return {"network": name, "enabled": enabled}

    def _previous_canonical(self, network, collector, height):
        if height <= 1:
            return 0, None

        previous = self.db.get_nearest_block_before(
            network, height
        )

        if previous:
            return previous["height"], previous["block_hash"]

        return 0, None

    def _find_common_ancestor(self, network, collector, from_height):
        """Resume a deep ancestor scan across cycles; reset only after genesis."""
        from_height = _safe_int(from_height, "reorg search height")
        state = self._reorg_scan_state.get(network)
        if not isinstance(state, dict) or state.get("from_height") != from_height:
            state = {"from_height": from_height, "next_height": from_height}
            self._reorg_scan_state[network] = state

        steps = 0
        while state["next_height"] >= 1:
            if steps >= MAX_REORG_SCAN_STEPS_PER_CYCLE:
                raise CycleDeadlineExceeded(
                    f"{network} deep reorg scan yielded after "
                    f"{MAX_REORG_SCAN_STEPS_PER_CYCLE} heights"
                )
            if self._stop_event.is_set():
                raise CycleDeadlineExceeded(
                    f"{network} reorg scan interrupted by stop request"
                )
            candidate_height = state["next_height"]
            steps += 1
            stored_hash = self.db.get_block_hash(network, candidate_height)
            if stored_hash is not None:
                current_hash = collector.get_hash_at_height(candidate_height)
                if current_hash and current_hash.lower() == stored_hash.lower():
                    self._reorg_scan_state.pop(network, None)
                    return candidate_height, stored_hash
            state["next_height"] = candidate_height - 1

        # We have now checked every historical height down to genesis. Only
        # this condition justifies declaring that no common ancestor exists.
        self._reorg_scan_state.pop(network, None)
        return 0, None

    def _reconcile_recent_chain(
        self, network, collector, cursor, tip
    ):
        last_height = _safe_int(
            cursor.get("last_height", 0), "cursor height"
        )
        bootstrap_start = cursor.get("bootstrap_start")

        if last_height <= 0:
            return 0

        if last_height > tip:
            previous_height, previous_hash = (
                self._previous_canonical(
                    network, collector, tip + 1
                )
            )

            self.db.reconcile_reorg(
                network, tip + 1,
                previous_height, previous_hash,
                bootstrap_start, "REORG_RECOVERY",
            )
            last_height = previous_height

        finality_depth = _safe_int(
            self.networks[network].get("finality_depth", 1),
            "finality depth", 1,
        )

        check_depth = min(
            MAX_REORG_CHECK_DEPTH,
            max(REORG_CHECK_DEPTH, finality_depth),
        )

        check_from = max(
            1,
            min(last_height, tip) - check_depth + 1,
        )
        # A recent bootstrap intentionally has no canonical records below its
        # persisted start height. Do not interpret that known partial-history
        # boundary as a database gap during the rolling reorg audit.
        if bootstrap_start is not None:
            check_from = max(
                check_from,
                _safe_int(bootstrap_start, "bootstrap start", 1),
            )

        for height in range(
            check_from, min(last_height, tip) + 1
        ):
            if self._stop_event.is_set():
                return last_height
            stored_hash = self.db.get_block_hash(
                network, height
            )
            was_skipped = self.db.has_skipped_slot(
                network, height
            )

            if stored_hash is None and not was_skipped:
                LOG.error(
                    "%s history gap at %s", network, height
                )

                previous_height, previous_hash = (
                    self._previous_canonical(
                        network, collector, height
                    )
                )

                self.db.reconcile_reorg(
                    network, height,
                    previous_height, previous_hash,
                    bootstrap_start, "GAP_RECOVERY",
                )
                return previous_height

            current_hash = collector.get_hash_at_height(height)

            if was_skipped:
                if current_hash is not None:
                    previous_height, previous_hash = (
                        self._previous_canonical(
                            network, collector, height
                        )
                    )

                    self.db.reconcile_reorg(
                        network, height,
                        previous_height, previous_hash,
                        bootstrap_start, "REORG_RECOVERY",
                    )

                    LOG.warning(
                        "%s skipped slot %s now contains a block",
                        network, height,
                    )
                    return previous_height

                continue

            if (
                current_hash is None
                or current_hash.lower() != stored_hash.lower()
            ):
                # The mismatch may be older than the normal rolling audit
                # window. Search backwards until the actual common ancestor.
                try:
                    previous_height, previous_hash = self._find_common_ancestor(
                        network, collector, height - 1
                    )
                except CycleDeadlineExceeded:
                    # Preserve the existing database and cursor. A normal
                    # deadline yields to the next cycle; shutdown returns to
                    # the caller so it can report STOPPING without mutating
                    # canonical history.
                    if self._stop_event.is_set():
                        LOG.info(
                            "%s deep reorg scan interrupted for shutdown; "
                            "canonical history and cursor are preserved",
                            network,
                        )
                        return last_height
                    LOG.warning(
                        "%s deep reorg ancestor scan yielded; canonical history "
                        "and cursor are preserved for the next cycle",
                        network,
                    )
                    raise

                # No common ancestor was found after checking every stored
                # height down to genesis; the old canonical branch is untrusted.
                # Invalidate all history rather than retain a possibly stale
                # canonical branch.
                invalidate_from = previous_height + 1
                self.db.reconcile_reorg(
                    network, invalidate_from,
                    previous_height, previous_hash,
                    bootstrap_start, "REORG_RECOVERY",
                )

                LOG.warning(
                    "%s reorg detected at %s; common ancestor %s",
                    network, height, previous_height,
                )
                return previous_height

        cursor_hash = self.db.get_block_hash(
            network, last_height
        )
        skipped = self.db.has_skipped_slot(
            network, last_height
        )

        if cursor_hash is None and not skipped:
            previous_height, previous_hash = (
                self._previous_canonical(
                    network, collector, last_height
                )
            )

            self.db.reconcile_reorg(
                network, last_height,
                previous_height, previous_hash,
                bootstrap_start, "GAP_RECOVERY",
            )
            return previous_height

        self._reorg_scan_state.pop(network, None)
        return last_height

    def _check_parent(self, network, collector, block, height):
        parent_hash = block.get("parent_hash")
        if height > 1 and not parent_hash:
            raise BlockchainDataError(
                f"{network} parent hash missing at height {height}"
            )
        if height <= 1:
            return

        if collector.kind == "solana":
            previous = self.db.get_nearest_block_before(
                network, height
            )

            start = max(0, height - SOLANA_PARENT_LOOKBACK)
            produced = collector._solana_get_blocks(
                start, height - 1
            )
            earlier = [x for x in produced if x < height]

            if not earlier:
                raise BlockchainDataError(
                    "Cannot verify Solana previousBlockhash"
                )

            nearest_slot = max(earlier)
            parent_block = collector._solana_get_block(
                nearest_slot, "none"
            )

            if not isinstance(parent_block, dict):
                raise BlockchainDataError(
                    "Solana parent block unavailable"
                )

            if (
                not _is_solana_hash(parent_block.get("blockhash"))
                or parent_block["blockhash"].lower() != parent_hash.lower()
            ):
                raise BlockchainDataError(
                    "Solana previousBlockhash mismatch"
                )

            if previous and previous["height"] == nearest_slot and (
                previous["block_hash"].lower() != parent_hash.lower()
            ):
                raise BlockchainDataError(
                    "Solana stored parent hash mismatch"
                )
            return

        stored_parent = self.db.get_block_hash(
            network, height - 1
        )

        if stored_parent is None:
            nearest = self.db.get_nearest_block_before(
                network, height
            )
            if nearest and nearest["height"] == height - 1:
                stored_parent = nearest["block_hash"]
            else:
                # First-run bootstrap: validate against the node's actual
                # predecessor instead of requiring a block already in SQLite.
                stored_parent = collector.get_hash_at_height(height - 1)
                if not stored_parent or not _is_hex_hash(stored_parent):
                    raise BlockchainDataError(
                        f"{network} cannot verify bootstrap parent at "
                        f"{height - 1}"
                    )

        if parent_hash.lower() != stored_parent.lower():
            raise BlockchainDataError(
                f"{network} parent hash mismatch at {height}"
            )

    def collect_network(self, network, progress_callback=None):
        name = _canonical_network_name(network)
        config = self.networks.get(name)

        if config is None:
            return {
                "network": name,
                "status": "UNSUPPORTED",
                "blocks_collected": 0,
                "events_saved": 0,
                "error": f"Unsupported network: {name}",
            }

        if not config.get("enabled", True):
            return {
                "network": name,
                "status": "DISABLED",
                "blocks_collected": 0,
                "events_saved": 0,
                "error": None,
            }

        if self._stop_event.is_set():
            return {
                "network": name,                "status": "STOPPING",
                "blocks_collected": 0,
                "events_saved": 0,
                "error": "Stop requested before network collection",
            }

        collector = NetworkCollector(name, config)

        tip = None
        events_saved = 0
        blocks_collected = 0

        try:
            # The budget covers tip lookup, reorg reconciliation, block fetches,
            # receipts, traces, and metadata RPCs—not just the final block loop.
            deadline = time.monotonic() + MAX_CYCLE_SECONDS_PER_NETWORK
            collector.deadline = deadline
            tip = collector.get_tip()
            cursor = self.db.get_cursor(name)
            if self._stop_event.is_set():
                return {
                    "network": name,
                    "status": "STOPPING",
                    "tip_height": tip,
                    "cursor_height": cursor.get("last_height", 0),
                    "blocks_collected": 0,
                    "events_saved": 0,
                    "error": "Stop requested after tip lookup",
                }

            cursor_height = self._reconcile_recent_chain(
                name, collector, cursor, tip
            )
            if self._stop_event.is_set():
                current_cursor = self.db.get_cursor(name)
                return {
                    "network": name,
                    "status": "STOPPING",
                    "tip_height": tip,
                    "cursor_height": current_cursor.get("last_height", 0),
                    "blocks_collected": 0,
                    "events_saved": 0,
                    "error": "Stop requested during reorg reconciliation",
                }

            cursor = self.db.get_cursor(name)
            bootstrap_start = cursor.get("bootstrap_start")
            coverage = cursor.get("coverage") or "UNKNOWN"

            if cursor_height <= 0:
                start = max(
                    1, tip - BOOTSTRAP_BLOCKS + 1
                )
                bootstrap_start = start
                coverage = "PARTIAL_RECENT_BOOTSTRAP"
            else:
                start = cursor_height + 1
                if coverage == "UNKNOWN":
                    coverage = "INCREMENTAL"

            if start > tip:
                if self._stop_event.is_set():
                    return {
                        "network": name,
                        "status": "STOPPING",
                        "tip_height": tip,
                        "cursor_height": cursor_height,
                        "blocks_collected": 0,
                        "events_saved": 0,
                        "error": "Stop requested before finality update",
                    }
                self.db.update_finality(
                    name, tip, config["finality_depth"]
                )

                # No trace RPC was run this cycle. Historical trace
                # completeness cannot be inferred from an empty cycle.
                trace_complete = False if collector.kind == "evm" else None
                trace_warning = (
                    "No trace audit performed in this cycle; "
                    "historical trace completeness is unknown"
                    if collector.kind == "evm" else None
                )
                # A healthy RPC connection is not proof of complete history.
                # Keep status PARTIAL while only recent bootstrap coverage is
                # available, or while EVM trace coverage has not been audited.
                status = (
                    "PARTIAL"
                    if coverage.startswith("PARTIAL") or collector.kind == "evm"
                    else "AVAILABLE"
                )

                self.db.update_health(
                    name, status, tip, cursor_height, 0,
                    trace_warning,
                )

                return {
                    "network": name,
                    "status": status,
                    "tip_height": tip,
                    "cursor_height": cursor_height,
                    "blocks_collected": 0,
                    "events_saved": 0,
                    "coverage": coverage,
                    "trace_method": collector.trace_method,
                    "trace_complete": trace_complete,
                    "trace_warning": trace_warning,
                    "error": None,
                }

            end = min(
                tip,
                start + MAX_BLOCKS_PER_NETWORK_PER_CYCLE - 1,
            )

            for height in range(start, end + 1):
                if self._stop_event.is_set():
                    break
                if time.monotonic() >= deadline:
                    break

                # Completeness is evaluated per block.  A failure in one
                # block must not be hidden by flags left over from another.
                collector.token_incomplete = False
                collector.token_warnings = []
                try:
                    result = collector.get_block(height)
                except CycleDeadlineExceeded:
                    # Do not advance the cursor for an incomplete block.
                    break

                if collector.token_incomplete:
                    # Fail closed: never move the durable cursor past a block
                    # when the collector knows that token/payment events were
                    # omitted.  A later cycle retries this same height.
                    LOG.warning(
                        "%s block %s has incomplete token data; cursor remains at %s: %s",
                        name, height, cursor_height,
                        "; ".join(collector.token_warnings[:5]),
                    )
                    break

                if result is None:
                    if collector.kind != "solana":
                        raise BlockchainDataError(
                            "Unexpected missing block"
                        )

                    self.db.save_skipped_slot(
                        name, height, bootstrap_start, coverage
                    )

                    cursor_height = height

                    _progress(progress_callback, {
                        "network": name,
                        "stage": "SKIPPED_SLOT",
                        "height": height,
                        "tip": tip,
                    })
                    continue

                block, events = result
                block = _require_dict(
                    block, "normalized block"
                )

                if block.get("height") != height:
                    raise BlockchainDataError(
                        "Block height mismatch"
                    )

                if not isinstance(events, list):
                    raise BlockchainDataError(
                        "Invalid event list"
                    )

                self._check_parent(
                    name, collector, block, height
                )

                block["finalized"] = (
                    tip - height + 1
                ) >= config["finality_depth"]

                seen = set()

                for event in events:
                    if not isinstance(event, dict):
                        raise BlockchainDataError(
                            "Invalid event"
                        )

                    identity = (
                        event.get("txid"),
                        str(event.get("event_index")),
                    )

                    if identity in seen:
                        raise BlockchainDataError(
                            "Duplicate event identity"
                        )

                    seen.add(identity)
                    event["finalized"] = block["finalized"]

                saved = self.db.save_block_bundle(
                    name, block, events,
                    bootstrap_start, coverage,
                )

                events_saved += saved
                blocks_collected += 1
                cursor_height = height

                _progress(progress_callback, {
                    "network": name,
                    "stage": "BLOCK_COLLECTED",
                    "height": height,
                    "tip": tip,
                    "events": len(events),
                    "new_events_saved": saved,
                })

            self.db.update_finality(
                name, tip, config["finality_depth"]
            )

            catch_up_pending = cursor_height < tip
            trace_incomplete = collector.trace_incomplete

            if collector.kind == "evm" and not collector.trace_warning:
                collector.trace_warning = (
                    "EVM trace coverage is provider-dependent; "
                    "complete coverage is not independently proven"
                )

            stop_requested = self._stop_event.is_set()
            status = (
                "STOPPING" if stop_requested else (
                    "PARTIAL"
                    if (
                        catch_up_pending
                        or trace_incomplete
                        or collector.token_incomplete
                        or coverage.startswith("PARTIAL")
                        or collector.kind == "evm"
                    )
                    else "AVAILABLE"
                )
            )

            token_warning = "; ".join(collector.token_warnings[:5]) or None
            health_error = collector.trace_warning or token_warning

            if not stop_requested:
                self.db.update_health(
                    name, status, tip, cursor_height,
                    events_saved, health_error,
                )

            return {
                "network": name,
                "status": status,
                "tip_height": tip,
                "cursor_height": cursor_height,
                "blocks_collected": blocks_collected,
                "events_saved": events_saved,
                "catch_up_pending": catch_up_pending,
                "coverage": coverage,
                "trace_method": collector.trace_method,
                "trace_complete": (
                    False if collector.kind == "evm"
                    else None
                ),
                "trace_warning": collector.trace_warning,
                "token_warning": "; ".join(collector.token_warnings[:5]) or None,
                "token_incomplete": collector.token_incomplete,
                "stop_requested": stop_requested,
                "error": "Stop requested; collection paused safely" if stop_requested else None,
            }

        except Exception as exc:
            message = f"{type(exc).__name__}: {exc}"[:1000]
            try:
                current = self.db.get_cursor(name)
                current_height = current.get("last_height", 0)
                status = (
                    "PARTIAL" if current_height > 0
                    else "UNAVAILABLE"
                )
                self.db.update_health(
                    name, status, tip, current_height,
                    events_saved, message,
                )
            except Exception:
                LOG.exception(
                    "Health update failed for %s", name
                )

            LOG.exception(
                "Blockchain collection failed for %s", name
            )

            try:
                persisted_height = self.db.get_cursor(name).get(
                    "last_height", 0
                )
            except Exception:
                persisted_height = 0

            return {
                "network": name,
                "status": (
                    "PARTIAL"
                    if blocks_collected or persisted_height
                    else "UNAVAILABLE"
                ),
                "tip_height": tip,
                "cursor_height": persisted_height,
                "blocks_collected": blocks_collected,
                "events_saved": events_saved,
                "errors": [message],
                "trace_method": collector.trace_method,
                "trace_complete": False if collector.kind == "evm" else None,
                "trace_warning": collector.trace_warning,
                "token_warning": "; ".join(collector.token_warnings[:5]) or None,
                "token_incomplete": collector.token_incomplete,
            }

    def run_cycle(self, networks=None, progress_callback=None):
        if not self._collect_lock.acquire(blocking=False):
            now = _utc_now()
            return {
                "status": "SKIPPED_ALREADY_RUNNING",
                "networks": {},
                "started_at": now,
                "finished_at": now,
            }

        started = _utc_now()

        try:
            if networks is None:
                selected = list(self.networks)
            else:
                requested = [networks] if isinstance(networks, str) else networks
                if not isinstance(requested, (list, tuple, set)):
                    raise ValueError("networks must be a network name or a list/tuple/set of names")
                selected = []
                for item in requested:
                    name = _canonical_network_name(item)
                    if name not in selected:
                        selected.append(name)

            results = {}
            for name in selected:
                if self._stop_event.is_set():
                    results[name] = {
                        "network": name,
                        "status": "STOPPING",
                        "blocks_collected": 0,
                        "events_saved": 0,
                        "error": "Stop requested before network collection",
                    }
                    continue
                results[name] = self.collect_network(
                    name, progress_callback
                )

            statuses = [
                item.get("status")
                for item in results.values()
            ]

            if self._stop_event.is_set() or "STOPPING" in statuses:
                overall = "STOPPING"
            elif statuses and all(
                status in ("AVAILABLE", "DISABLED")
                for status in statuses
            ):
                overall = "AVAILABLE"
            elif statuses and all(
                status in ("UNAVAILABLE", "DISABLED")
                for status in statuses
            ):
                overall = "UNAVAILABLE"
            else:
                overall = "PARTIAL"

            result = {
                "version": VERSION,
                "status": overall,
                "started_at": started,
                "finished_at": _utc_now(),
                "networks": results,
            }

            self._last_cycle = result
            return result

        finally:
            self._collect_lock.release()

    def get_status(self):
        with self._lifecycle_lock:
            running = bool(
                self._thread and self._thread.is_alive()
            )

        return {
            "version": VERSION,
            "database": str(self.db.path),
            "running": running,
            "last_cycle": self._last_cycle,
            "network_health": self.db.get_health(),
        }

    def get_capabilities(self):
        return {
            "version": VERSION,
            "networks": {
                name: {
                    "kind": cfg["kind"],
                    "enabled": bool(cfg.get("enabled", True)),
                    "asset": cfg["symbol"],
                    "decimals": cfg["decimals"],
                    "finality_depth_heuristic": cfg["finality_depth"],
                }
                for name, cfg in self.networks.items()
            },
            "features": [
                "public_block_data",
                "native_transfer_facts",
                "sqlite_persistence",
                "atomic_block_event_cursor_transactions",
                "atomic_reorganization_reconciliation",
                "exact_atomic_amounts",
                "per_network_health",
                "partial_coverage_reporting",
                "bounded_solana_getBlocks_requests",
                "verified_solana_skipped_slots",
                "solana_parent_hash_validation",
                "solana_v1_transaction_support",
                "solana_inner_instruction_completeness_guard",
                "tron_malformed_trc20_transfer_guard",
                "rpc_rate_limit_endpoint_failover",
                "strict_solana_base58_hash_validation",
                "best_effort_evm_internal_traces",
                "evm_erc20_transfer_log_collection",
                "solana_parsed_and_compiled_spl_transfer_collection",
                "solana_token2022_transfer_checked_with_fee_collection",
                "solana_confidential_token2022_transfers_flagged_incomplete",
                "bounded_reorg_ancestor_search_with_safe_full_reset",
                "http_endpoint_failover_on_malformed_responses",
                "strict_jsonrpc_batch_response_id_validation",
                "deadline_aware_http_throttling_and_response_reads",
                "solana_compiled_system_transfer_collection",
                "xrpl_issued_currency_payment_collection",
                "tron_trc20_explicit_decimals_override_with_raw_fallback",
                "tron_trc20_transfer_log_collection",
                "parity_trace_block_support",
                "geth_call_tracer_support",
                "evm_create2_and_selfdestruct_trace_attempts",
                "per_endpoint_evm_chain_id_verification",
                "rpc_endpoint_failover",
                "per_network_cycle_time_budget_enforced_inside_http_requests",
                "evm_batch_receipt_retrieval",
                "evm_transaction_index_identity_validation",
                "parity_reverted_trace_subtree_exclusion",
                "network_cycle_deadline_includes_tip_and_reorg_checks",
                "additive_schema_migrations_with_constraint_validation",
                "tron_base58check_address_normalization",
                "canonical_event_identity_validation",
                "recomputed_finality_after_collection",
                "reorg_check_window_scales_with_finality_depth",
                "evm_trace_completeness_never_claimed_without_proof",
                "evm_trace_current_block_transaction_verification",
                "evm_trace_successful_receipt_verification",
                "geth_reverted_subtree_exclusion",
                "evm_trace_rpc_fallback_without_false_incompleteness",
                "erc20_decimals_queried_at_transfer_block_height",
                "erc20_logs_restricted_to_verified_successful_transactions",
                "partial_bootstrap_never_reported_as_complete_availability",
            ],
            "limitations": [
                "ERC-20/SPL/TRC-20 coverage depends on RPC logs and parsed instruction availability",
                "TRC-20 decimals are used only from explicit per-contract configuration; otherwise raw units are preserved to avoid applying current metadata to historical blocks",
                "XRPL issued-currency payment collection is limited to successful Payment transactions with validated delivered_amount metadata",
                "Common compiled Solana SPL Transfer and TransferChecked instructions plus Token-2022 TransferCheckedWithFee are decoded; confidential and other unsupported Token-2022 transfer variants are reported as incomplete",
                "EVM internal traces depend on provider RPC support",
                "EVM trace results are best-effort; complete coverage is not proven",
                "Some providers do not expose complete selfdestruct traces",
                "BTC outputs are UTXO facts, not proven wallet transfers",
                "No wallet ownership or exchange attribution",
                "No whale classification or market-impact analysis",
                "Bootstrap history is limited and remains partial",
                "Solana skipped-slot verification requires produced slots on both sides",
                "Only the common compiled System Program Transfer opcode is decoded; other System Program variants are not decoded",
                "Finality depth is a heuristic, not consensus finality",
                "Provider availability and rate limits may change",
            ],
        }

    def start(
        self,
        interval_seconds=POLL_INTERVAL_SECONDS,
        progress_callback=None,
    ):
        interval = _safe_int(
            interval_seconds, "poll interval", 5
        )

        with self._lifecycle_lock:
            if self._thread and self._thread.is_alive():
                return {"status": "ALREADY_RUNNING"}

            self._stop_event.clear()

            def worker():
                while not self._stop_event.is_set():
                    try:
                        self.run_cycle(
                            progress_callback=progress_callback
                        )
                    except Exception:
                        LOG.exception(
                            "Unhandled blockchain cycle error"
                        )

                    self._stop_event.wait(interval)

            self._thread = threading.Thread(
                target=worker,
                name="KRYPTOMAN-BLOCKCHAIN",
                daemon=True,
            )
            self._thread.start()

        return {
            "status": "STARTED",
            "interval_seconds": interval,
        }

    def stop(self, timeout=10.0):
        self._stop_event.set()

        with self._lifecycle_lock:
            thread = self._thread

        try:
            timeout_value = max(0.1, float(timeout))
        except (TypeError, ValueError, OverflowError):
            timeout_value = 10.0

        if (
            thread
            and thread.is_alive()
            and thread is not threading.current_thread()
        ):
            thread.join(timeout_value)

        alive = bool(thread and thread.is_alive())

        if not alive:
            with self._lifecycle_lock:
                if self._thread is thread:
                    self._thread = None

        return {
            "status": "STOPPING" if alive else "STOPPED"
        }

    def close(self):
        result = self.stop()

        if result["status"] == "STOPPING":
            LOG.warning("Blockchain worker is still stopping")

        self.db.close()


# ============================================================================
# PUBLIC API — PRESERVED
# ============================================================================

_ENGINE = None
_ENGINE_LOCK = threading.RLock()


def get_engine():
    global _ENGINE

    with _ENGINE_LOCK:
        if _ENGINE is None:
            _ENGINE = BlockchainEngine()
        return _ENGINE


def collect_network(network, progress_callback=None):
    return get_engine().collect_network(
        network, progress_callback
    )


def collect_blockchain_data(networks=None, progress_callback=None):
    return get_engine().run_cycle(
        networks, progress_callback
    )


def run_cycle(networks=None, progress_callback=None):
    return collect_blockchain_data(
        networks, progress_callback
    )


def get_blockchain_events(
    network=None, limit=1000, finalized_only=False
):
    return get_engine().db.get_events(
        network, limit, finalized_only
    )


def get_blockchain_network_health():
    return get_engine().db.get_health()


def get_blockchain_status():
    return get_engine().get_status()


def get_blockchain_capabilities():
    return get_engine().get_capabilities()


def start_blockchain_collector(
    interval_seconds=POLL_INTERVAL_SECONDS,
    progress_callback=None,
):
    return get_engine().start(
        interval_seconds, progress_callback
    )


def stop_blockchain_collector(timeout=10.0):
    return get_engine().stop(timeout)


def close_blockchain_collector():
    global _ENGINE

    with _ENGINE_LOCK:
        engine = _ENGINE

    if engine is not None:
        engine.close()

        with _ENGINE_LOCK:
            if _ENGINE is engine:
                thread = engine._thread
                if not (thread and thread.is_alive()):
                    _ENGINE = None


def configure_network(network, enabled):
    return get_engine().configure_network(
        network, enabled
    )


def get_blockchain_history_metadata(network=None):
    engine = get_engine()
    health = engine.db.get_health()

    if network:
        name = _canonical_network_name(network)
        cursor = engine.db.get_cursor(name)

        return {
            "network": name,
            "cursor": cursor,
            "health": health.get(name),
            "coverage": cursor.get("coverage"),
        }

    return {
        name: {
            "cursor": engine.db.get_cursor(name),
            "health": health.get(name),
        }
        for name in engine.networks
    }


def analyze_blockchain_state():
    """Return a read-only operational audit of local collector state.

    This does not contact RPC providers and does not claim live chain health;
    it summarizes persisted cursors, coverage labels, and last-known health.
    """
    engine = get_engine()
    health = engine.db.get_health()
    networks = {}
    status_counts = {}
    coverage_counts = {}

    for name, config in engine.networks.items():
        cursor = engine.db.get_cursor(name)
        network_health = health.get(name)
        state = (
            str(network_health.get("status", "UNKNOWN"))
            if isinstance(network_health, dict) else "UNKNOWN"
        )
        coverage = str(cursor.get("coverage") or "UNKNOWN")
        status_counts[state] = status_counts.get(state, 0) + 1
        coverage_counts[coverage] = coverage_counts.get(coverage, 0) + 1
        networks[name] = {
            "enabled": bool(config.get("enabled", True)),
            "kind": config.get("kind"),
            "cursor_height": int(cursor.get("last_height") or 0),
            "cursor_hash": cursor.get("last_hash"),
            "coverage": coverage,
            "health": network_health,
        }

    return {
        "version": VERSION,
        "schema_version": BlockchainDatabase.SCHEMA_VERSION,
        "database": str(engine.db.path),
        "analysis_type": "LOCAL_STATE_ONLY_NO_RPC_PROBES",
        "network_count": len(networks),
        "status_counts": status_counts,
        "coverage_counts": coverage_counts,
        "networks": networks,
        "last_cycle": engine._last_cycle,
    }


def get_historical_blockchain_flow(
    network,
    limit=5000,
    finalized_only=True,
):
    name = _canonical_network_name(network)

    if name not in get_engine().networks:
        raise ValueError(f"Unsupported network: {name}")

    events = get_blockchain_events(
        name, limit, finalized_only
    )

    return {
        "network": name,
        "events": events,
        "event_count": len(events),
        "interpretation": (
            "RAW_TRANSFER_EVENT_FACTS_ONLY; NOT NET BUY/SELL FLOW"
        ),
    }


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format=(
            "%(asctime)s %(levelname)s %(name)s: %(message)s"
        ),
    )

    print(json.dumps(
        collect_blockchain_data(),
        ensure_ascii=False,
        indent=2,
    ))