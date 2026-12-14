"""KRYPTOMAN AI — WHALES.PY v3.7.1

Deterministic multi-chain whale activity tracker consuming normalized facts from
BLOCKCHAIN.PY. This module does not collect blocks, execute trades, infer wallet
ownership, or claim complete balances.

Python standard library only. SQLite persistence. No LLM dependency.

Wallet APIs: list_tracked_wallets(), get_wallet_profile(), get_wallet_activity(),
get_wallet_behavior(), get_large_transaction_groups(), watch_wallet(), unwatch_wallet(),
scan_wallet_watchlist(), scan_wallet_watchlist_balances(), get_wallet_balance_snapshots(),
get_wallet_balance_history(), get_wallet_watchlist().
All tracked wallets are addresses observed in BLOCKCHAIN.PY events or explicitly
placed on the priority-ordered watchlist. Address-specific polling is supported through an explicit
wallet_event_provider adapter; the current BLOCKCHAIN public API itself has no
address-history query. Balance snapshots require a separate explicit provider.

v3.7.1: requires the complete BLOCKCHAIN event/health/capability/history API contract before binding; updates integration notes for BLOCKCHAIN v26.9. v3.7: unifies unknown-unit transaction counts across incremental/full rebuilds; uses bounded serialization for balance metadata and monitor cursors; audits critical trigger definitions exactly; expands regression and repair diagnostics. Schema v23 performs a one-time rebuild of derived address aggregates so older databases adopt the unified unknown-unit transaction-count semantics. v3.6: hardens trusted-event eligibility, trigger diagnostics, balance metadata and cursor validation, and aggregate audits. v3.5: pre-bounds untrusted RAW payloads before serialization and expands read-only database auditing to verify required triggers, reorg/alert invariants, quarantine references, and address-transaction membership. Schema remains v22. v3.3: schema v22 centralizes trusted-event eligibility across transaction grouping and incremental aggregates, blocks canonical restoration of chain-locked/invalid events at SQLite level, filters snapshot restoration to eligible identity states, and keeps startup backfills on the same trust predicate. v3.2: schema v21 re-audits invalid block hashes on every startup, quarantines NULL/blank hashes, chain-locks them, and rebuilds affected network aggregates even when the schema is already current. Canonical analytics and aggregate rebuilds now independently exclude chain-locked or invalid-identity events.
v3.0: schema v19 quarantines every legacy event missing block_hash, chain-locks it against identity-only restoration, and replaces NULL-unsafe identity triggers with NULL-safe comparisons. Such events remain excluded from trusted analytics until independently re-ingested with verifiable chain identity.
v2.9: schema v18 migration orders legacy quarantine discovery before conservative REVIEW_REQUIRED locking; newly quarantined legacy duplicates are classified before lock policy is applied.
v2.8: schema v17 migration conservatively locks ambiguous legacy REVIEW_REQUIRED events; only explicitly identified legacy identity-only quarantine reasons remain eligible for identity-only resolution.
v2.7: quarantine resolution rejects chain-review states and previously rejected identities; identity selection cannot override chain review, orphaning, or prior operator rejection.
v2.6: identity resolution is separated from chain canonicality with durable chain_reorg_locked state; reorg-locked events cannot be restored by identity-only decisions.
v2.5: operator quarantine decisions survive restart; resolution history uses an explicit monotonic sequence; Bitcoin Testnet balance validation honors configured network; startup aggregate/deduplication rebuilds include explicitly canonical resolved events.
v2.3: EIP-55 is validated before canonicalization; Blockchain L2 aliases are normalized; analytics consistently exclude unresolved quarantine; Bitcoin address network policy is explicit.
v2.2: transaction-group asset keys are normalized consistently; trusted exchange labels require an injected verifier; legacy verification claims are demoted; address validation includes checksum checks where defined.
v2.1: exports quarantine-resolution APIs; transaction-group counts and empty-result metadata are exact; watchlist balance polling is performed once per scan.
v2.0: resolution history is ordered by durable insertion sequence; alert revocation is scoped to the exact quarantined identity group; analytics report both source and result truncation; operator identity is explicitly marked unverified unless an external authorization layer is used.
v1.9: quarantined identities require explicit audited resolution; reconciliation never restores
v1.6: finality is monotonic metadata (not immutable event identity); exact
re-import can restore canonical state; provider-scoped balance manifests preserve
empty complete snapshots; balance sources are not mixed; legacy writes enforce
monotonic timestamps; bounded wallet behavior; improved migration quarantine.
"""
from __future__ import annotations

import importlib
import hashlib
import json
import logging
import math
import os
import re
import sqlite3
import threading
import time
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation, localcontext
from pathlib import Path
from typing import Any, Callable, Iterable, Mapping, Optional

VERSION = "3.7.1"
NETWORKS = ("BTC", "ETH", "BNB", "POL", "ARB", "OP", "BASE", "SOL", "TRX", "XRP")
DEFAULT_DB_PATH = Path(os.environ.get("KRYPTOMAN_WHALES_DB", "data/kryptoman_whales.sqlite3"))
DEFAULT_EVENT_LIMIT = 100000
MAX_EVENT_LIMIT = 100000
MAX_ALERTS = 500
MAX_REPORTED_ERRORS = 1000
MAX_RAW_EVENT_BYTES = 16_384
DEFAULT_BLOCKS_TO_SCAN = 3
MAX_BLOCKS_TO_SCAN = 10
MAX_ALLOWED_TRANSACTIONS = 100_000
MAX_RETURNED_CANDIDATES = 500
# Live balance snapshots older than this are never reported as AVAILABLE.
DEFAULT_MAX_BALANCE_AGE_SECONDS = 24 * 60 * 60
CONFIRMED_AT_DEPTH = 6  # legacy BTC helper metadata only; not used by the multi-chain scanner
BTC_SATOSHIS = 100_000_000
DEFAULT_WHALE_THRESHOLD_BTC = 100.0
TXID_PATTERN = re.compile(r"^[0-9a-fA-F]{64}$")
LEGACY_HISTORY_PATH = Path("data/whale_history.jsonl")
_LEGACY_HISTORY_LOCK = threading.RLock()
DEFAULT_USD_THRESHOLD = Decimal("1000000")
# Native-asset thresholds are independent of USD pricing. They are configurable
# conservative starting points, not claims that every transfer is a whale trade.
DEFAULT_NATIVE_THRESHOLDS = {
    "BTC:BTC": Decimal("50"),
    "ETH:ETH": Decimal("500"), "ARB:ETH": Decimal("500"),
    "OP:ETH": Decimal("500"), "BASE:ETH": Decimal("500"),
    "BNB:BNB": Decimal("5000"), "POL:POL": Decimal("1000000"),
    "SOL:SOL": Decimal("10000"), "TRX:TRX": Decimal("10000000"),
    "XRP:XRP": Decimal("1000000"),
}
LOG = logging.getLogger("KRYPTOMAN.WHALES")


class WhaleError(Exception):
    """Base WHALES error."""


class WhaleConfigurationError(WhaleError):
    """Invalid WHALES configuration."""


class WhaleStorageError(WhaleError):
    """Persistent storage operation failed."""


class WhaleSourceError(WhaleError):
    """BLOCKCHAIN.PY source unavailable or incompatible."""


# Historical exception names retained for callers of WHALES v0.5.
WhaleCollectorError = WhaleError
WhaleAPIError = WhaleSourceError
WhaleDataError = WhaleError


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _validate_positive_number(value: Any, name: str) -> float:
    if isinstance(value, bool):
        raise ValueError(f"{name} must be positive")
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(f"{name} must be positive") from exc
    if not math.isfinite(number) or number <= 0:
        raise ValueError(f"{name} must be positive and finite")
    return number


def _valid_txid(value: Any) -> bool:
    return isinstance(value, str) and TXID_PATTERN.fullmatch(value) is not None


def _strict_int(value: Any, field: str, minimum: int, maximum: Optional[int] = None) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{field} must be an integer")
    if value < minimum or (maximum is not None and value > maximum):
        bound = f"{minimum}..{maximum}" if maximum is not None else f">= {minimum}"
        raise ValueError(f"{field} must be {bound}")
    return value


def _decimal(value: Any, field: str, *, allow_zero: bool = True) -> Decimal:
    if isinstance(value, bool) or value is None:
        raise ValueError(f"{field} must be a finite decimal")
    try:
        result = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError(f"{field} must be a finite decimal") from None
    if not result.is_finite() or (not allow_zero and result <= 0) or (allow_zero and result < 0):
        raise ValueError(f"{field} is outside the allowed range")
    if result != 0 and abs(result.adjusted()) > 200:
        raise ValueError(f"{field} magnitude exceeds the supported precision range")
    if len(result.as_tuple().digits) > 150:
        raise ValueError(f"{field} has too many significant digits")
    return result


def _decimal_precision(*values: Decimal, extra: int = 8) -> int:
    """Return enough context precision for exact bounded Decimal operations.

    For sums, the required coefficient width depends on the distance between
    the largest adjusted exponent and the smallest exponent (e.g. 1e200 +
    1e-200 needs 401 digits), not merely the operand digit counts. For products,
    callers pass both operands and the sum of coefficient widths is sufficient.
    """
    finite = [v for v in values if v.is_finite() and v != 0]
    if not finite:
        return max(32, extra)
    if len(finite) == 1:
        span = len(finite[0].as_tuple().digits)
    else:
        highest = max(v.adjusted() for v in finite)
        lowest_exp = min(v.as_tuple().exponent for v in finite)
        sum_width = highest - lowest_exp + 1
        product_width = sum(len(v.as_tuple().digits) for v in finite)
        span = max(sum_width, product_width)
    return max(32, span + extra)


def _precise_product(left: Decimal, right: Decimal) -> str:
    with localcontext() as ctx:
        ctx.prec = _decimal_precision(left, right)
        return str(left * right)


def _precise_add(left: Decimal, right: Decimal) -> Decimal:
    with localcontext() as ctx:
        ctx.prec = _decimal_precision(left, right, extra=16)
        return left + right


def _json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)


def _compact_raw_json(raw: Mapping[str, Any]) -> str:
    """Bounded deterministic serialization of untrusted provider diagnostics.

    A single global node/item/byte budget is shared by the entire object graph.
    Shared references and cycles are not recursively expanded more than once.
    No arbitrary repr()/str() conversion is performed on provider objects.
    """
    if not isinstance(raw, Mapping):
        return _json({"_raw_truncated": True, "_raw_invalid": True})
    max_depth, max_string, max_key = 5, 512, 96
    state = {"nodes": 0, "items": 0, "bytes": MAX_RAW_EVENT_BYTES // 2,
             "truncated": False, "seen": set()}
    max_nodes, max_items = 256, 256

    def charge(amount: int) -> bool:
        state["bytes"] -= max(1, amount)
        if state["bytes"] < 0:
            state["truncated"] = True
            return False
        return True

    def clean(value: Any, depth: int = 0) -> Any:
        state["nodes"] += 1
        if state["nodes"] > max_nodes or state["items"] >= max_items or state["bytes"] <= 0:
            state["truncated"] = True
            return "[truncated]"
        if value is None or isinstance(value, bool):
            charge(8)
            return value
        if isinstance(value, int):
            if value.bit_length() > 256:
                state["truncated"] = True
                charge(24)
                return "[integer-too-large]"
            charge(40)
            return value
        if isinstance(value, float):
            charge(40)
            return value if math.isfinite(value) else str(value)
        if isinstance(value, str):
            try:
                result = value[:max_string].encode("utf-8", errors="replace").decode("utf-8")
                encoded_len = len(result.encode("utf-8"))
            except Exception:
                result, encoded_len = "[invalid-string]", 16
                state["truncated"] = True
            if len(result) != len(value):
                state["truncated"] = True
            if not charge(encoded_len + 4):
                return "[truncated]"
            return result
        if depth >= max_depth:
            state["truncated"] = True
            return "[max-depth]"
        if isinstance(value, (Mapping, list, tuple, set, frozenset)):
            ident = id(value)
            if ident in state["seen"]:
                state["truncated"] = True
                return "[cycle-or-shared-reference]"
            state["seen"].add(ident)
        if isinstance(value, Mapping):
            out = {}
            try:
                iterator = iter(value.items())
                while state["items"] < max_items and state["nodes"] < max_nodes and state["bytes"] > 0:
                    try:
                        key, item = next(iterator)
                    except StopIteration:
                        break
                    state["items"] += 1
                    if isinstance(key, str):
                        safe_key = key[:max_key]
                    elif isinstance(key, bool):
                        safe_key = str(key)
                    elif isinstance(key, int) and key.bit_length() <= 256:
                        safe_key = str(key)[:max_key]
                    elif isinstance(key, int):
                        safe_key = "[large-integer-key]"
                        state["truncated"] = True
                    else:
                        safe_key = "[non-string-key]"
                        state["truncated"] = True
                    if isinstance(key, str):
                        try:
                            safe_key = safe_key.encode("utf-8", errors="replace").decode("utf-8")
                        except Exception:
                            safe_key = "[invalid-key]"
                            state["truncated"] = True
                    if len(safe_key) != (len(key) if isinstance(key, str) else len(safe_key)):
                        state["truncated"] = True
                    if not charge(len(safe_key.encode("utf-8", errors="replace")) + 8):
                        break
                    out[safe_key] = clean(item, depth + 1)
                else:
                    state["truncated"] = True
                # Detect more entries without traversing them.
                if state["items"] >= max_items or state["nodes"] >= max_nodes or state["bytes"] <= 0:
                    state["truncated"] = True
            except Exception:
                state["truncated"] = True
            return out
        if isinstance(value, (list, tuple, set, frozenset)):
            out = []
            try:
                iterator = iter(value)
                while state["items"] < max_items and state["nodes"] < max_nodes and state["bytes"] > 0:
                    try:
                        item = next(iterator)
                    except StopIteration:
                        break
                    state["items"] += 1
                    out.append(clean(item, depth + 1))
                if state["items"] >= max_items or state["nodes"] >= max_nodes or state["bytes"] <= 0:
                    state["truncated"] = True
            except Exception:
                state["truncated"] = True
            return out
        state["truncated"] = True
        charge(32)
        return "[unsupported:%s]" % type(value).__name__[:48]

    compact = clean(raw)
    if not isinstance(compact, dict):
        compact = {"value": compact}
    if state["truncated"]:
        compact["_raw_truncated"] = True
    encoded = _json(compact)
    if len(encoded.encode("utf-8")) <= MAX_RAW_EVENT_BYTES:
        return encoded
    return _json({"_raw_truncated": True, "_raw_compaction_failed": True})


def _safe_dict(value: Any) -> dict:
    return dict(value) if isinstance(value, Mapping) else {}


def _bounded_json_dumps(value: Any, max_bytes: int, *, strict: bool = False,
                        max_nodes: int = 256, max_items: int = 256,
                        max_depth: int = 5, max_string: int = 512) -> str:
    """Serialize untrusted JSON-like values with a global pre-copy resource budget.

    Traversal is bounded before materializing nested containers. In strict mode
    (used for resumable cursors), unsupported/cyclic/oversized values are rejected
    rather than silently changed. Metadata mode replaces or truncates excess data.
    """
    if isinstance(max_bytes, bool) or not isinstance(max_bytes, int) or max_bytes < 64:
        raise ValueError("max_bytes must be an integer >= 64")
    state = {"nodes": 0, "items": 0, "budget": max(32, max_bytes // 8), "seen": set(),
             "truncated": False}

    def fail(message: str):
        if strict:
            raise ValueError(message)
        state["truncated"] = True
        return "[truncated]"

    def clean(obj: Any, depth: int = 0):
        state["nodes"] += 1
        if state["nodes"] > max_nodes:
            return fail("JSON node budget exceeded")
        if depth > max_depth:
            return fail("JSON nesting depth exceeded")
        if obj is None or isinstance(obj, bool):
            state["budget"] -= 8
            return obj
        if isinstance(obj, int) and not isinstance(obj, bool):
            if obj.bit_length() > 256:
                return fail("JSON integer exceeds 256 bits")
            state["budget"] -= 40
            return obj
        if isinstance(obj, float):
            if not math.isfinite(obj):
                if strict:
                    raise ValueError("non-finite float is not valid JSON")
                state["truncated"] = True
                return str(obj)
            state["budget"] -= 40
            return obj
        if isinstance(obj, str):
            result = obj[:max_string]
            if len(result) != len(obj):
                if strict:
                    raise ValueError("JSON string exceeds bounded length")
                state["truncated"] = True
            try:
                size = len(result.encode("utf-8", errors="replace"))
            except Exception:
                if strict:
                    raise ValueError("invalid JSON string")
                result, size = "[invalid-string]", 16
                state["truncated"] = True
            state["budget"] -= size + 8
            if state["budget"] < 0:
                return fail("JSON byte budget exceeded")
            return result
        if isinstance(obj, (bytes, bytearray, memoryview)):
            if strict:
                raise ValueError("bytes are not JSON-serializable")
            state["truncated"] = True
            return "[binary-data]"
        if isinstance(obj, Mapping):
            ident = id(obj)
            if ident in state["seen"]:
                return fail("cyclic or repeated JSON container")
            state["seen"].add(ident)
            out = {}
            try:
                iterator = iter(obj.items())
                while state["items"] < max_items and state["nodes"] < max_nodes and state["budget"] > 0:
                    try:
                        key, item = next(iterator)
                    except StopIteration:
                        break
                    state["items"] += 1
                    if not isinstance(key, str):
                        if strict:
                            raise ValueError("JSON object keys must be strings")
                        state["truncated"] = True
                        continue
                    safe_key = key[:96]
                    if len(safe_key) != len(key):
                        state["truncated"] = True
                    state["budget"] -= len(safe_key.encode("utf-8", errors="replace")) + 8
                    if state["budget"] < 0:
                        return fail("JSON byte budget exceeded")
                    out[safe_key] = clean(item, depth + 1)
                else:
                    if state["items"] >= max_items or state["nodes"] >= max_nodes or state["budget"] <= 0:
                        state["truncated"] = True
            except Exception:
                if strict:
                    raise
                state["truncated"] = True
            finally:
                state["seen"].discard(ident)
            return out
        if isinstance(obj, (list, tuple)):
            ident = id(obj)
            if ident in state["seen"]:
                return fail("cyclic or repeated JSON container")
            state["seen"].add(ident)
            out = []
            try:
                iterator = iter(obj)
                while state["items"] < max_items and state["nodes"] < max_nodes and state["budget"] > 0:
                    try:
                        item = next(iterator)
                    except StopIteration:
                        break
                    state["items"] += 1
                    out.append(clean(item, depth + 1))
                else:
                    if state["items"] >= max_items or state["nodes"] >= max_nodes or state["budget"] <= 0:
                        state["truncated"] = True
            except Exception:
                if strict:
                    raise
                state["truncated"] = True
            finally:
                state["seen"].discard(ident)
            return out
        if strict:
            raise ValueError("value contains a non-JSON object: " + type(obj).__name__)
        state["truncated"] = True
        return "[unsupported:" + type(obj).__name__[:48] + "]"

    try:
        result = clean(value)
        if state["truncated"] and not strict and isinstance(result, dict):
            result["_truncated"] = True
        encoded = json.dumps(result, ensure_ascii=False, sort_keys=True,
                             separators=(",", ":"), allow_nan=False)
        if len(encoded.encode("utf-8", errors="replace")) > max_bytes:
            if strict:
                raise ValueError("serialized JSON exceeds %d bytes" % max_bytes)
            encoded = '{"_truncated":true}'
        return encoded
    except (TypeError, ValueError, RecursionError) as exc:
        if strict:
            raise ValueError("value is not safely JSON-serializable: " + str(exc)[:160]) from exc
        return '{"_truncated":true}'


def _strict_bool(value: Any, field: str, default: bool = False) -> bool:
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    if isinstance(value, int) and value in (0, 1):
        return bool(value)
    if isinstance(value, str):
        normalized = value.strip().lower()
        if normalized in ("true", "1"):
            return True
        if normalized in ("false", "0", ""):
            return False
    raise ValueError(f"{field} must be boolean (true/false or 1/0)")


_NETWORK_ALIASES = {"ARB_ETH": "ARB", "OP_ETH": "OP", "BASE_ETH": "BASE"}
_BLOCKCHAIN_NETWORK_NAMES = {"ARB": "ARB_ETH", "OP": "OP_ETH", "BASE": "BASE_ETH"}

def _network(value: Any) -> str:
    name = str(value or "").strip().upper()
    name = _NETWORK_ALIASES.get(name, name)
    if name not in NETWORKS:
        raise ValueError(f"unsupported network: {name or '<empty>'}")
    return name

def _blockchain_network_name(value: str) -> str:
    """Return the identifier used by BLOCKCHAIN.PY for canonical WHALES networks."""
    return _BLOCKCHAIN_NETWORK_NAMES.get(_network(value), _network(value))

def _quarantine_eligible_sql(alias: str = "e") -> str:
    """SQL predicate for events eligible for trusted analytics.

    Identity resolution cannot override chain invalidation. A usable event must
    have a non-empty block hash, canonical flag, explicit CANONICAL reorg state,
    and no chain reorg lock. Quarantined identities additionally require the
    latest audited CANONICAL identity decision.
    """
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", alias):
        raise ValueError("invalid SQL alias")
    return f"""({alias}.canonical=1
        AND COALESCE({alias}.reorg_status,'CANONICAL')='CANONICAL'
        AND COALESCE({alias}.chain_reorg_locked,0)=0
        AND {alias}.block_hash IS NOT NULL AND length(trim({alias}.block_hash))>0
        AND ({alias}.event_id NOT IN (SELECT q.event_id FROM whale_identity_quarantine q)
          OR EXISTS (SELECT 1 FROM whale_identity_resolution_log l
            WHERE l.event_id={alias}.event_id
              AND l.resolution_seq=(SELECT MAX(l2.resolution_seq) FROM whale_identity_resolution_log l2 WHERE l2.event_id={alias}.event_id)
              AND l.decision='CANONICAL')))"""


def normalize_address(network: str, address: Optional[str]) -> Optional[str]:
    """Canonicalize only networks with case-insensitive address identity (EVM)."""
    network = _network(network)
    if address is None:
        return None
    if not isinstance(address, str):
        raise ValueError("address must be text or null")
    value = address.strip()
    if not value:
        return None
    if len(value) > 256 or any(ord(ch) < 32 for ch in value):
        raise ValueError("address is malformed")
    if network in {"ETH", "BNB", "POL", "ARB", "OP", "BASE"}:
        if not re.fullmatch(r"0x[0-9a-fA-F]{40}", value):
            raise ValueError("malformed EVM address")
        # EIP-55 must be checked against the caller's original spelling.
        # Lowercasing first would silently turn an invalid mixed-case checksum
        # into an apparently valid all-lowercase address.
        if not _valid_evm_checksum(value):
            raise ValueError("invalid EIP-55 address checksum")
        return value.lower()
    if network == "BTC" and value.lower().startswith(("bc1", "tb1")):
        if value != value.lower() and value != value.upper():
            raise ValueError("mixed-case Bitcoin bech32 address is invalid")
        return value.lower()
    return value


def _base58_decoded_length(value: str) -> Optional[int]:
    alphabet = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
    if not isinstance(value, str) or not value or any(ch not in alphabet for ch in value):
        return None
    number = 0
    for char in value:
        number = number * 58 + alphabet.index(char)
    body_len = (number.bit_length() + 7) // 8 if number else 0
    leading_zeroes = len(value) - len(value.lstrip("1"))
    return leading_zeroes + body_len


def _base58_decode(value: str, alphabet: str = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz") -> Optional[bytes]:
    if not isinstance(value, str) or not value or any(ch not in alphabet for ch in value):
        return None
    lookup = {ch: i for i, ch in enumerate(alphabet)}
    number = 0
    for char in value:
        number = number * 58 + lookup[char]
    body = number.to_bytes((number.bit_length() + 7) // 8, "big") if number else b""
    return b"\x00" * (len(value) - len(value.lstrip(alphabet[0]))) + body


def _base58check_payload(value: str, alphabet: str = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz") -> Optional[bytes]:
    decoded = _base58_decode(value, alphabet)
    if decoded is None or len(decoded) < 5:
        return None
    payload, checksum = decoded[:-4], decoded[-4:]
    if hashlib.sha256(hashlib.sha256(payload).digest()).digest()[:4] != checksum:
        return None
    return payload


def _bech32_polymod(values: list[int]) -> int:
    generators = (0x3b6a57b2, 0x26508e6d, 0x1ea119fa, 0x3d4233dd, 0x2a1462b3)
    chk = 1
    for value in values:
        top = chk >> 25
        chk = ((chk & 0x1ffffff) << 5) ^ value
        for i, generator in enumerate(generators):
            if (top >> i) & 1:
                chk ^= generator
    return chk


def _valid_btc_bech32(value: str) -> bool:
    if not isinstance(value, str) or not (14 <= len(value) <= 90):
        return False
    if value.lower() != value and value.upper() != value:
        return False
    value = value.lower()
    pos = value.rfind("1")
    if pos < 1 or pos + 7 > len(value):
        return False
    hrp = value[:pos]
    if hrp not in ("bc", "tb"):
        return False
    charset = "qpzry9x8gf2tvdw0s3jn54khce6mua7l"
    try:
        data = [charset.index(ch) for ch in value[pos+1:]]
    except ValueError:
        return False
    expanded = [ord(ch) >> 5 for ch in hrp] + [0] + [ord(ch) & 31 for ch in hrp]
    polymod = _bech32_polymod(expanded + data)
    if polymod not in (1, 0x2bc830a3):
        return False
    witness_version = data[0]
    if witness_version > 16:
        return False
    if witness_version == 0 and polymod != 1:
        return False
    if witness_version != 0 and polymod != 0x2bc830a3:
        return False
    # Decode the witness program with strict no-padding rules.
    acc = 0
    bits = 0
    decoded = bytearray()
    for item in data[1:-6]:
        acc = (acc << 5) | item
        bits += 5
        while bits >= 8:
            bits -= 8
            decoded.append((acc >> bits) & 0xff)
    if bits >= 5 or ((acc << (8 - bits)) & 0xff):
        return False
    if not 2 <= len(decoded) <= 40:
        return False
    if witness_version == 0 and len(decoded) not in (20, 32):
        return False
    return True


def _keccak_256(data: bytes) -> bytes:
    """Small pure-Python Keccak-256 implementation (legacy Keccak padding)."""
    mask = (1 << 64) - 1
    rotations = ((0, 36, 3, 41, 18), (1, 44, 10, 45, 2),
                 (62, 6, 43, 15, 61), (28, 55, 25, 21, 56),
                 (27, 20, 39, 8, 14))
    rounds = (0x0000000000000001,0x0000000000008082,0x800000000000808A,
        0x8000000080008000,0x000000000000808B,0x0000000080000001,
        0x8000000080008081,0x8000000000008009,0x000000000000008A,
        0x0000000000000088,0x0000000080008009,0x000000008000000A,
        0x000000008000808B,0x800000000000008B,0x8000000000008089,
        0x8000000000008003,0x8000000000008002,0x8000000000000080,
        0x000000000000800A,0x800000008000000A,0x8000000080008081,
        0x8000000000008080,0x0000000080000001,0x8000000080008008)
    rate = 136
    padded = bytearray(data)
    padded.append(0x01)
    padded.extend(b"\x00" * ((rate - (len(padded) % rate)) % rate))
    padded[-1] ^= 0x80
    state = [0] * 25
    for offset in range(0, len(padded), rate):
        block = padded[offset:offset+rate]
        for i in range(rate // 8):
            state[i] ^= int.from_bytes(block[i*8:(i+1)*8], "little")
        for rc in rounds:
            c = [state[x] ^ state[x+5] ^ state[x+10] ^ state[x+15] ^ state[x+20] for x in range(5)]
            d = [c[(x-1) % 5] ^ (((c[(x+1) % 5] << 1) | (c[(x+1) % 5] >> 63)) & mask) for x in range(5)]
            for y in range(5):
                for x in range(5):
                    state[x+5*y] ^= d[x]
            b = [0] * 25
            for y in range(5):
                for x in range(5):
                    value = state[x+5*y]
                    shift = rotations[x][y]
                    rotated = ((value << shift) | (value >> (64-shift if shift else 64))) & mask if shift else value
                    nx, ny = y, (2*x + 3*y) % 5
                    b[nx+5*ny] = rotated
            for y in range(5):
                for x in range(5):
                    state[x+5*y] = b[x+5*y] ^ ((~b[(x+1)%5+5*y]) & b[(x+2)%5+5*y])
                    state[x+5*y] &= mask
            state[0] ^= rc
    return b"".join(lane.to_bytes(8, "little") for lane in state)[:32]


def _valid_evm_checksum(value: str) -> bool:
    if value == value.lower() or value == value.upper():
        return True
    raw = value[2:]
    digest = _keccak_256(raw.lower().encode("ascii")).hex()
    return all(ch.isdigit() or (ch.islower() if int(digest[i], 16) < 8 else ch.isupper())
               for i, ch in enumerate(raw))


def validate_address_shape(network: str, address: str, *, bitcoin_network: str = "mainnet") -> bool:
    """Check address syntax/checksums and optional Bitcoin chain; never proves ownership."""
    network = _network(network)
    if not isinstance(address, str):
        return False
    value = address.strip()
    if network in {"ETH", "BNB", "POL", "ARB", "OP", "BASE"}:
        return bool(re.fullmatch(r"0x[0-9a-fA-F]{40}", value)) and _valid_evm_checksum(value)
    if network == "BTC":
        btc_net = str(bitcoin_network or "").strip().lower()
        if btc_net not in {"mainnet", "testnet", "any"}:
            raise ValueError("bitcoin_network must be mainnet, testnet, or any")
        if value.lower().startswith(("bc1", "tb1")):
            if btc_net == "mainnet" and not value.lower().startswith("bc1"):
                return False
            if btc_net == "testnet" and not value.lower().startswith("tb1"):
                return False
            return _valid_btc_bech32(value)
        payload = _base58check_payload(value)
        if payload is None or len(payload) != 21:
            return False
        versions = {"mainnet": (0x00, 0x05), "testnet": (0x6f, 0xc4),
                    "any": (0x00, 0x05, 0x6f, 0xc4)}[btc_net]
        return payload[0] in versions
    if network == "SOL":
        return 32 <= len(value) <= 44 and _base58_decoded_length(value) == 32
    if network == "TRX":
        payload = _base58check_payload(value)
        return payload is not None and len(payload) == 21 and payload[0] == 0x41
    if network == "XRP":
        ripple_alphabet = "rpshnaf39wBUDNEGHJKLM4PQRST7VWXYZ2bcdeCg65jkm8oFqi1tuvAxyz"
        payload = _base58check_payload(value, ripple_alphabet)
        return payload is not None and len(payload) == 21 and payload[0] == 0x00
    return False


def _event_amount(event: Mapping[str, Any]) -> Decimal:
    amount_value = _decimal(event["amount"], "event.amount", allow_zero=False) if event.get("amount") is not None else None
    atomic_raw = event.get("atomic_units")
    decimals = event.get("decimals")
    if atomic_raw is None:
        if amount_value is None:
            raise ValueError("event requires amount or atomic_units")
        return amount_value
    atomic = _decimal(atomic_raw, "event.atomic_units", allow_zero=False)
    if atomic != atomic.to_integral_value():
        raise ValueError("event.atomic_units must be an integer count of base units")
    if isinstance(decimals, bool) or not isinstance(decimals, int) or not 0 <= decimals <= 96:
        if amount_value is not None:
            # Unknown token precision: preserve the supplied display amount but
            # never claim that it was reconciled to raw units.
            return amount_value
        raise ValueError("event.decimals must be an integer from 0 to 96")
    with localcontext() as ctx:
        ctx.prec = _decimal_precision(atomic, extra=8)
        derived = atomic / (Decimal(10) ** decimals)
    if amount_value is not None and amount_value != derived:
        raise ValueError("event.amount conflicts with atomic_units / 10**decimals")
    result = amount_value if amount_value is not None else derived
    if result <= 0:
        raise ValueError("event amount must be positive")
    return result


def _event_key(event: Mapping[str, Any]) -> str:
    supplied = event.get("event_id")
    if isinstance(supplied, str) and supplied.strip():
        value = supplied.strip()
        if len(value) > 256 or any(ord(ch) < 32 for ch in value):
            raise ValueError("event_id is malformed")
        return value
    parts = (event.get("network"), event.get("block_hash"), event.get("txid"), event.get("event_index"))
    if not all(isinstance(x, (str, int)) and str(x).strip() for x in parts):
        raise ValueError("event has no stable event_id or composite identity")
    return ":".join(str(x) for x in parts)


def _asset_label(network: str, value: Any) -> str:
    """Normalize symbols while preserving case-sensitive token identifiers."""
    raw = str(value or "").strip()
    if not raw or len(raw) > 256:
        raise ValueError("event.asset is missing or invalid")
    prefix, sep, suffix = raw.partition(":")
    if sep and prefix.upper() in {"ERC20", "TRC20", "SPL", "XRP-IOU"}:
        if prefix.upper() == "ERC20" and network in {"ETH", "BNB", "POL", "ARB", "OP", "BASE"}:
            suffix = suffix.lower()
        return prefix.upper() + ":" + suffix
    return raw.upper()


def _token_identity(event: Mapping[str, Any], event_id: Optional[str] = None) -> tuple[str, Optional[str]]:
    raw_value = event.get("raw")
    raw = raw_value if isinstance(raw_value, Mapping) else {}
    network = _network(event.get("network"))
    asset = _asset_label(network, event.get("asset"))
    contract = None
    for key in ("contract_address", "token_address", "mint", "contract", "token_mint", "issuer"):
        value = raw.get(key)
        if isinstance(value, str) and value.strip():
            contract = value.strip()
            break
    if asset.startswith("XRP-IOU:"):
        parts = asset.split(":", 2)
        if len(parts) == 3 and not contract:
            contract = parts[2]  # issuer is the XRPL issued-asset identity component
    if asset.startswith(("ERC20:", "TRC20:", "SPL:")) and not contract:
        _prefix, _sep, embedded = asset.partition(":")
        if embedded:
            contract = embedded
    if contract and network in {"ETH", "BNB", "POL", "ARB", "OP", "BASE"}:
        if not validate_address_shape(network, contract):
            raise ValueError(f"invalid {network} token contract address")
        contract = contract.lower()
    elif contract and network == "SOL" and _base58_decoded_length(contract) != 32:
        raise ValueError("invalid Solana token mint address")
    elif contract and network == "TRX":
        if not (validate_address_shape("TRX", contract) or re.fullmatch(r"(?:41)?[0-9a-fA-F]{40}", contract)):
            raise ValueError("invalid TRON token contract address")
        if re.fullmatch(r"(?:41)?[0-9a-fA-F]{40}", contract):
            contract = contract.lower()
    elif contract and network == "XRP" and asset.startswith("XRP-IOU:") and not validate_address_shape("XRP", contract):
        raise ValueError("invalid XRPL issued-asset issuer address")
    if contract:
        # Contract/mint/issuer is the primary token identity. Symbols are mutable
        # and may collide, so they are deliberately not part of this key.
        if network in {"ETH", "BNB", "POL", "ARB", "OP", "BASE"}:
            asset_id = f"EVM_CONTRACT:{contract.lower()}"
        elif network == "SOL":
            asset_id = f"SOL_MINT:{contract}"
        elif network == "TRX":
            asset_id = f"TRC20_CONTRACT:{contract}"
        elif network == "XRP" and asset.startswith("XRP-IOU:"):
            asset_id = asset
        else:
            asset_id = f"{network}_TOKEN:{contract}"
    elif str(event.get("event_type") or "").upper() in {"TOKEN_TRANSFER", "ISSUED_CURRENCY_PAYMENT"}:
        # Never merge symbol-only token facts when the contract/issuer is absent.
        # Isolate the identity to this event until metadata can resolve it.
        identity = event_id or _event_key(event)
        asset_id = f"UNRESOLVED:{network}:{asset}:{identity}"
    else:
        asset_id = asset
    return asset_id, contract


@dataclass(frozen=True)
class WhaleConfig:
    db_path: Path = DEFAULT_DB_PATH
    event_limit: int = DEFAULT_EVENT_LIMIT
    finalized_only: bool = False
    usd_threshold: Decimal = DEFAULT_USD_THRESHOLD
    alert_on_native_threshold_without_price: bool = True
    native_thresholds: Optional[Mapping[str, Any]] = None
    price_provider: Optional[Callable[[str, str], Any]] = None
    stale_price_seconds: int = 300
    max_alerts: int = MAX_ALERTS
    current_price_max_event_age_seconds: int = 900
    historical_price_max_delta_seconds: int = 86400
    wallet_event_provider: Any = None
    wallet_balance_provider: Any = None
    wallet_poll_interval_seconds: int = 60
    wallet_balance_poll_interval_seconds: int = 300
    wallet_balance_max_age_seconds: int = DEFAULT_MAX_BALANCE_AGE_SECONDS
    wallet_event_limit: int = 1000
    max_watchlist_per_scan: int = 250
    trusted_label_verifier: Optional[Callable[[str, str, str, Optional[str], str, str], bool]] = None
    bitcoin_network: str = "mainnet"

    def __post_init__(self):
        try:
            _strict_int(self.event_limit, "event_limit", 1, MAX_EVENT_LIMIT)
            _strict_int(self.stale_price_seconds, "stale_price_seconds", 0, 86400 * 30)
            _strict_int(self.max_alerts, "max_alerts", 1, 10000)
            _strict_int(self.current_price_max_event_age_seconds, "current_price_max_event_age_seconds", 0, 86400)
            _strict_int(self.historical_price_max_delta_seconds, "historical_price_max_delta_seconds", 0, 86400 * 30)
            _strict_int(self.wallet_poll_interval_seconds, "wallet_poll_interval_seconds", 1, 86400)
            _strict_int(self.wallet_balance_poll_interval_seconds, "wallet_balance_poll_interval_seconds", 1, 86400)
            _strict_int(self.wallet_balance_max_age_seconds, "wallet_balance_max_age_seconds", 1, 30 * 86400)
            _strict_int(self.wallet_event_limit, "wallet_event_limit", 1, 100000)
            _strict_int(self.max_watchlist_per_scan, "max_watchlist_per_scan", 1, 10000)
            if self.wallet_event_provider is not None and not callable(getattr(self.wallet_event_provider, "get_wallet_events", None)):
                raise ValueError("wallet_event_provider must expose get_wallet_events(network, address, cursor, limit)")
            if self.wallet_balance_provider is not None and not callable(getattr(self.wallet_balance_provider, "get_wallet_balances", None)):
                raise ValueError("wallet_balance_provider must expose get_wallet_balances(network, address)")
            if self.trusted_label_verifier is not None and not callable(self.trusted_label_verifier):
                raise ValueError("trusted_label_verifier must be callable")
            if not isinstance(self.bitcoin_network, str) or self.bitcoin_network.strip().lower() not in {"mainnet", "testnet"}:
                raise ValueError("bitcoin_network must be 'mainnet' or 'testnet'")
            object.__setattr__(self, "bitcoin_network", self.bitcoin_network.strip().lower())
            if not isinstance(self.finalized_only, bool):
                raise ValueError("finalized_only must be bool")
            if not isinstance(self.alert_on_native_threshold_without_price, bool):
                raise ValueError("alert_on_native_threshold_without_price must be bool")
            if self.price_provider is not None and not callable(self.price_provider) and not any(
                callable(getattr(self.price_provider, name, None)) for name in
                ("get_historical_price", "get_historical_token_price", "get_token_price")
            ):
                raise ValueError("price_provider must be callable or expose a supported historical/token price method")
            object.__setattr__(self, "db_path", Path(self.db_path))
            object.__setattr__(self, "usd_threshold", _decimal(self.usd_threshold, "usd_threshold", allow_zero=False))
            if self.native_thresholds is not None and not isinstance(self.native_thresholds, Mapping):
                raise ValueError("native_thresholds must be a mapping")
            thresholds = {}
            for key, value in (self.native_thresholds or {}).items():
                raw_key = str(key).strip()
                n, asset = raw_key.split(":", 1) if ":" in raw_key else ("*", raw_key)
                n = n.upper()
                if n != "*":
                    n = _network(n)
                    asset = _asset_label(n, asset)
                else:
                    asset = asset.upper()
                if not asset or len(asset) > 256:
                    raise ValueError(f"invalid asset in native_thresholds[{key}]")
                thresholds[f"{n}:{asset}"] = _decimal(value, f"native_thresholds[{key}]", allow_zero=False)
            object.__setattr__(self, "native_thresholds", thresholds)
        except (TypeError, ValueError) as exc:
            raise WhaleConfigurationError(str(exc)) from exc


class WhaleDatabase:
    """Thread-safe SQLite store with idempotent ingestion and reversible reorg aggregates."""
    SCHEMA_VERSION = 23

    def __init__(self, path: Path, *, bitcoin_network: str = "mainnet"):
        self.path = Path(path)
        if not isinstance(bitcoin_network, str) or bitcoin_network.strip().lower() not in {"mainnet", "testnet"}:
            raise ValueError("bitcoin_network must be 'mainnet' or 'testnet'")
        self.bitcoin_network = bitcoin_network.strip().lower()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._price_provider_marker = None
        self._init_db()

    def _connect(self):
        conn = sqlite3.connect(str(self.path), timeout=30.0, isolation_level=None)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("PRAGMA busy_timeout=30000")
        conn.execute("PRAGMA synchronous=FULL")
        return conn

    @staticmethod
    def _columns(conn: sqlite3.Connection, table: str) -> set[str]:
        return {row[1] for row in conn.execute(f"PRAGMA table_info({table})")}

    @staticmethod
    def _execute_schema_script(conn: sqlite3.Connection, script: str) -> None:
        """Execute complete SQLite statements without executescript's implicit COMMIT."""
        statement = ""
        for line in script.splitlines(True):
            statement += line
            if sqlite3.complete_statement(statement):
                sql = statement.strip()
                if sql:
                    conn.execute(sql)
                statement = ""
        if statement.strip():
            raise WhaleStorageError("incomplete SQL statement in WHALES schema bootstrap")

    def _init_db(self):
        with self._lock:
            conn = self._connect()
            try:
                conn.execute("PRAGMA journal_mode=WAL")
                conn.execute("PRAGMA synchronous=FULL")
                conn.execute("BEGIN IMMEDIATE")
                self._execute_schema_script(conn, """
                CREATE TABLE IF NOT EXISTS whales_schema_meta(key TEXT PRIMARY KEY,value TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS whale_addresses(
                    network TEXT NOT NULL,address TEXT NOT NULL,first_seen TEXT NOT NULL,last_seen TEXT NOT NULL,
                    tx_count INTEGER NOT NULL DEFAULT 0,total_in TEXT NOT NULL DEFAULT '0',total_out TEXT NOT NULL DEFAULT '0',
                    labels_json TEXT NOT NULL DEFAULT '[]',created_at TEXT NOT NULL DEFAULT '',PRIMARY KEY(network,address));
                CREATE TABLE IF NOT EXISTS whale_labels(
                    network TEXT NOT NULL,address TEXT NOT NULL,label TEXT NOT NULL,entity TEXT,
                    confidence REAL NOT NULL,evidence TEXT NOT NULL,source TEXT NOT NULL,verified INTEGER NOT NULL DEFAULT 0,
                    verification_method TEXT NOT NULL DEFAULT 'UNVERIFIED_LEGACY',
                    created_at TEXT NOT NULL,updated_at TEXT NOT NULL,
                    PRIMARY KEY(network,address,label,source),
                    FOREIGN KEY(network,address) REFERENCES whale_addresses(network,address));
                CREATE TABLE IF NOT EXISTS whale_events(
                    event_id TEXT PRIMARY KEY,network TEXT NOT NULL,asset TEXT NOT NULL,
                    block_height INTEGER,block_hash TEXT,txid TEXT NOT NULL,event_index TEXT NOT NULL,event_type TEXT,
                    from_address TEXT,to_address TEXT,amount TEXT NOT NULL,decimals INTEGER,timestamp INTEGER,
                    finalized INTEGER NOT NULL,canonical INTEGER NOT NULL DEFAULT 1,usd_value TEXT,price_timestamp INTEGER,
                    source_quality TEXT NOT NULL,raw_json TEXT NOT NULL,first_ingested TEXT NOT NULL,last_updated TEXT NOT NULL,
                    asset_id TEXT NOT NULL DEFAULT '',token_contract TEXT,
                    amount_unit_status TEXT NOT NULL DEFAULT 'KNOWN');
                CREATE INDEX IF NOT EXISTS idx_whale_events_network_height ON whale_events(network,block_height);
                CREATE INDEX IF NOT EXISTS idx_whale_events_from ON whale_events(network,from_address);
                CREATE INDEX IF NOT EXISTS idx_whale_events_to ON whale_events(network,to_address);
                CREATE TABLE IF NOT EXISTS whale_address_asset_stats(
                    network TEXT NOT NULL,address TEXT NOT NULL,asset_id TEXT NOT NULL,asset TEXT NOT NULL,
                    token_contract TEXT,event_count INTEGER NOT NULL DEFAULT 0,tx_in_count INTEGER NOT NULL DEFAULT 0,
                    tx_out_count INTEGER NOT NULL DEFAULT 0,total_in TEXT NOT NULL DEFAULT '0',total_out TEXT NOT NULL DEFAULT '0',
                    first_seen TEXT NOT NULL,last_seen TEXT NOT NULL,
                    amount_unit_status TEXT NOT NULL DEFAULT 'KNOWN',self_transfer_count INTEGER NOT NULL DEFAULT 0,
                    PRIMARY KEY(network,address,asset_id));
                CREATE TABLE IF NOT EXISTS whale_alerts(
                    alert_id TEXT PRIMARY KEY,event_id TEXT NOT NULL UNIQUE,network TEXT NOT NULL,asset TEXT NOT NULL,
                    amount TEXT NOT NULL,usd_value TEXT,alert_type TEXT NOT NULL,confidence REAL NOT NULL,
                    explanation TEXT NOT NULL,created_at TEXT NOT NULL,status TEXT NOT NULL DEFAULT 'ACTIVE',
                    revoked_at TEXT,FOREIGN KEY(event_id) REFERENCES whale_events(event_id));
                CREATE TABLE IF NOT EXISTS whale_wallet_watchlist(
                    network TEXT NOT NULL,address TEXT NOT NULL,notes TEXT NOT NULL DEFAULT '',
                    priority INTEGER NOT NULL DEFAULT 50,created_at TEXT NOT NULL,updated_at TEXT NOT NULL,
                    PRIMARY KEY(network,address),
                    FOREIGN KEY(network,address) REFERENCES whale_addresses(network,address));
                CREATE TABLE IF NOT EXISTS whale_scan_runs(
                    run_id TEXT PRIMARY KEY,started_at TEXT NOT NULL,finished_at TEXT,status TEXT NOT NULL,
                    networks_json TEXT NOT NULL,events_seen INTEGER NOT NULL DEFAULT 0,events_inserted INTEGER NOT NULL DEFAULT 0,
                    alerts_created INTEGER NOT NULL DEFAULT 0,errors_json TEXT NOT NULL DEFAULT '[]',health_json TEXT NOT NULL DEFAULT '{}');
                """)
                self._execute_schema_script(conn, """
                CREATE TABLE IF NOT EXISTS whale_wallet_monitor_state(
                    network TEXT NOT NULL,address TEXT NOT NULL,cursor_json TEXT,
                    last_poll_epoch INTEGER,last_poll_at TEXT,status TEXT NOT NULL DEFAULT 'NOT_POLLED',
                    events_seen INTEGER NOT NULL DEFAULT 0,events_ingested INTEGER NOT NULL DEFAULT 0,
                    error TEXT,source TEXT,balance_last_poll_epoch INTEGER,balance_status TEXT,balance_error TEXT,
                    updated_at TEXT NOT NULL,
                    PRIMARY KEY(network,address),
                    FOREIGN KEY(network,address) REFERENCES whale_addresses(network,address));
                CREATE TABLE IF NOT EXISTS whale_wallet_balance_snapshots(
                    snapshot_id TEXT PRIMARY KEY,network TEXT NOT NULL,address TEXT NOT NULL,
                    asset_id TEXT NOT NULL,amount TEXT NOT NULL,unit TEXT NOT NULL DEFAULT 'TOKEN',
                    observed_at INTEGER NOT NULL,source TEXT NOT NULL,complete INTEGER NOT NULL DEFAULT 0,
                    metadata_json TEXT NOT NULL DEFAULT '{}',created_at TEXT NOT NULL,
                    FOREIGN KEY(network,address) REFERENCES whale_addresses(network,address));
                CREATE INDEX IF NOT EXISTS idx_wallet_balance_latest
                    ON whale_wallet_balance_snapshots(network,address,asset_id,observed_at);
                CREATE UNIQUE INDEX IF NOT EXISTS idx_wallet_balance_snapshot_identity
                    ON whale_wallet_balance_snapshots(network,address,asset_id,observed_at,source);
                CREATE TABLE IF NOT EXISTS whale_wallet_balance_manifests(
                    manifest_id TEXT PRIMARY KEY, network TEXT NOT NULL, address TEXT NOT NULL,
                    observed_at INTEGER NOT NULL, source TEXT NOT NULL, complete INTEGER NOT NULL,
                    asset_count INTEGER NOT NULL, status TEXT NOT NULL, metadata_json TEXT NOT NULL DEFAULT '{}',
                    created_at TEXT NOT NULL,
                    UNIQUE(network,address,observed_at,source),
                    FOREIGN KEY(network,address) REFERENCES whale_addresses(network,address));
                CREATE INDEX IF NOT EXISTS idx_wallet_balance_manifest_latest
                    ON whale_wallet_balance_manifests(network,address,source,observed_at);
                CREATE TABLE IF NOT EXISTS whale_address_tx_seen(
                    network TEXT NOT NULL,address TEXT NOT NULL,txid TEXT NOT NULL,
                    PRIMARY KEY(network,address,txid));
                CREATE TABLE IF NOT EXISTS whale_address_asset_tx_seen(
                    network TEXT NOT NULL,address TEXT NOT NULL,asset_id TEXT NOT NULL,
                    txid TEXT NOT NULL,direction TEXT NOT NULL,
                    PRIMARY KEY(network,address,asset_id,txid,direction));
                CREATE INDEX IF NOT EXISTS idx_whale_address_tx_seen
                    ON whale_address_tx_seen(network,address);
                """)
                # All schema evolution and data migration below is one explicit
                # transaction. Bootstrap CREATE TABLE IF NOT EXISTS statements
                # above are idempotent; versioned migration changes are atomic.
                # Safe additive migration across WHALES schema generations.
                cols = self._columns(conn, "whale_events")
                if "asset_id" not in cols:
                    conn.execute("ALTER TABLE whale_events ADD COLUMN asset_id TEXT NOT NULL DEFAULT ''")
                if "token_contract" not in cols:
                    conn.execute("ALTER TABLE whale_events ADD COLUMN token_contract TEXT")
                if "amount_unit_status" not in cols:
                    conn.execute("ALTER TABLE whale_events ADD COLUMN amount_unit_status TEXT NOT NULL DEFAULT 'KNOWN'")
                if "reorg_status" not in cols:
                    conn.execute("ALTER TABLE whale_events ADD COLUMN reorg_status TEXT NOT NULL DEFAULT 'CANONICAL'")
                if "chain_reorg_locked" not in cols:
                    conn.execute("ALTER TABLE whale_events ADD COLUMN chain_reorg_locked INTEGER NOT NULL DEFAULT 0")
                # Conservative migration: an already orphaned event is chain-invalid.
                # A REVIEW_REQUIRED event with a prior CANONICAL identity decision has
                # also passed identity resolution and was subsequently invalidated; do
                # not make it resolvable merely because this schema is being upgraded.
                conn.execute("UPDATE whale_events SET chain_reorg_locked=1 WHERE reorg_status='ORPHANED'")
                if "valuation_status" not in cols:
                    conn.execute("ALTER TABLE whale_events ADD COLUMN valuation_status TEXT NOT NULL DEFAULT 'UNAVAILABLE'")
                if "price_source" not in cols:
                    conn.execute("ALTER TABLE whale_events ADD COLUMN price_source TEXT")
                stat_cols = self._columns(conn, "whale_address_asset_stats")
                if "amount_unit_status" not in stat_cols:
                    conn.execute("ALTER TABLE whale_address_asset_stats ADD COLUMN amount_unit_status TEXT NOT NULL DEFAULT 'KNOWN'")
                if "self_transfer_count" not in stat_cols:
                    conn.execute("ALTER TABLE whale_address_asset_stats ADD COLUMN self_transfer_count INTEGER NOT NULL DEFAULT 0")
                label_cols = self._columns(conn, "whale_labels")
                if "verified" not in label_cols:
                    conn.execute("ALTER TABLE whale_labels ADD COLUMN verified INTEGER NOT NULL DEFAULT 0")
                if "verification_method" not in label_cols:
                    conn.execute("ALTER TABLE whale_labels ADD COLUMN verification_method TEXT NOT NULL DEFAULT 'UNVERIFIED_LEGACY'")
                # Legacy verified flags have no authenticated provenance; demote them.
                conn.execute("UPDATE whale_labels SET verified=0,verification_method='UNVERIFIED_LEGACY' WHERE verified=1 AND verification_method!='TRUSTED_CALLBACK'")
                address_cols = self._columns(conn, "whale_addresses")
                if "created_at" not in address_cols:
                    conn.execute("ALTER TABLE whale_addresses ADD COLUMN created_at TEXT NOT NULL DEFAULT ''")
                conn.execute("UPDATE whale_addresses SET created_at=CASE WHEN created_at='' THEN first_seen ELSE created_at END")
                alert_cols = self._columns(conn, "whale_alerts")
                if "status" not in alert_cols:
                    conn.execute("ALTER TABLE whale_alerts ADD COLUMN status TEXT NOT NULL DEFAULT 'ACTIVE'")
                if "revoked_at" not in alert_cols:
                    conn.execute("ALTER TABLE whale_alerts ADD COLUMN revoked_at TEXT")
                watch_cols = self._columns(conn, "whale_wallet_watchlist")
                if "priority" not in watch_cols:
                    conn.execute("ALTER TABLE whale_wallet_watchlist ADD COLUMN priority INTEGER NOT NULL DEFAULT 50")
                monitor_cols = self._columns(conn, "whale_wallet_monitor_state")
                if "balance_last_poll_epoch" not in monitor_cols:
                    conn.execute("ALTER TABLE whale_wallet_monitor_state ADD COLUMN balance_last_poll_epoch INTEGER")
                if "balance_status" not in monitor_cols:
                    conn.execute("ALTER TABLE whale_wallet_monitor_state ADD COLUMN balance_status TEXT")
                if "balance_error" not in monitor_cols:
                    conn.execute("ALTER TABLE whale_wallet_monitor_state ADD COLUMN balance_error TEXT")
                version_row = conn.execute("SELECT value FROM whales_schema_meta WHERE key='schema_version'").fetchone()
                if version_row is not None and not str(version_row[0]).isdigit():
                    raise WhaleStorageError("WHALES database schema version metadata is invalid")
                previous_version = int(version_row[0]) if version_row else 0
                if previous_version > self.SCHEMA_VERSION:
                    raise WhaleStorageError(
                        f"WHALES database schema {previous_version} is newer than supported {self.SCHEMA_VERSION}; refusing downgrade"
                    )
                conn.execute("UPDATE whale_events SET asset_id=asset WHERE asset_id='' OR asset_id IS NULL")
                if previous_version < self.SCHEMA_VERSION:
                    conn.execute("UPDATE whale_events SET asset_id='EVM_CONTRACT:'||lower(token_contract) WHERE token_contract IS NOT NULL AND network IN ('ETH','BNB','POL','ARB','OP','BASE')")
                    conn.execute("UPDATE whale_events SET asset_id='SOL_MINT:'||token_contract WHERE token_contract IS NOT NULL AND network='SOL'")
                    conn.execute("UPDATE whale_events SET asset_id='TRC20_CONTRACT:'||token_contract WHERE token_contract IS NOT NULL AND network='TRX'")
                # Preserve legacy conflicting rows for operator review, but prevent
                # any new duplicate composite identity from entering the database.
                conn.execute("CREATE TABLE IF NOT EXISTS whale_identity_conflicts(network TEXT NOT NULL,block_hash TEXT NOT NULL,txid TEXT NOT NULL,event_index TEXT NOT NULL,row_count INTEGER NOT NULL,detected_at TEXT NOT NULL,PRIMARY KEY(network,block_hash,txid,event_index))")
                conn.execute("INSERT OR IGNORE INTO whale_identity_conflicts(network,block_hash,txid,event_index,row_count,detected_at) SELECT network,block_hash,txid,event_index,COUNT(*),? FROM whale_events WHERE block_hash IS NOT NULL AND txid IS NOT NULL AND event_index IS NOT NULL GROUP BY network,block_hash,txid,event_index HAVING COUNT(*)>1", (utc_now(),))
                conn.execute("CREATE TABLE IF NOT EXISTS whale_identity_quarantine(event_id TEXT PRIMARY KEY,network TEXT,txid TEXT,event_index TEXT,reason TEXT NOT NULL,detected_at TEXT NOT NULL)")
                # Durable monotonic ordering for operator decisions. SQLite rowid is
                # an implementation detail and is not used as an audit sequence.
                conn.execute("""CREATE TABLE IF NOT EXISTS whale_identity_resolution_log(
                    resolution_id TEXT PRIMARY KEY,event_id TEXT NOT NULL,network TEXT NOT NULL,
                    decision TEXT NOT NULL CHECK(decision IN ('CANONICAL','ORPHANED')),
                    operator TEXT NOT NULL,evidence TEXT NOT NULL,created_at TEXT NOT NULL,
                    identity_verified INTEGER NOT NULL DEFAULT 0 CHECK(identity_verified IN (0,1)),
                    resolution_seq INTEGER NOT NULL DEFAULT 0,
                    FOREIGN KEY(event_id) REFERENCES whale_events(event_id))""")
                conn.execute("""UPDATE whale_events SET chain_reorg_locked=1
                    WHERE canonical=0 AND reorg_status='REVIEW_REQUIRED'
                      AND EXISTS (SELECT 1 FROM whale_identity_resolution_log l
                        WHERE l.event_id=whale_events.event_id AND l.decision='CANONICAL')""")
                resolution_cols = self._columns(conn, "whale_identity_resolution_log")
                if "identity_verified" not in resolution_cols:
                    conn.execute("ALTER TABLE whale_identity_resolution_log ADD COLUMN identity_verified INTEGER NOT NULL DEFAULT 0 CHECK(identity_verified IN (0,1))")
                if "resolution_seq" not in resolution_cols:
                    conn.execute("ALTER TABLE whale_identity_resolution_log ADD COLUMN resolution_seq INTEGER NOT NULL DEFAULT 0")
                    # Preserve historical insertion order during the one-time migration.
                    conn.execute("""WITH ranked AS (
                        SELECT rowid AS old_rowid, ROW_NUMBER() OVER (ORDER BY rowid) AS seq
                        FROM whale_identity_resolution_log
                    ) UPDATE whale_identity_resolution_log
                    SET resolution_seq=(SELECT seq FROM ranked WHERE ranked.old_rowid=whale_identity_resolution_log.rowid)""")
                conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_whale_resolution_seq ON whale_identity_resolution_log(resolution_seq)")
                conn.execute("CREATE INDEX IF NOT EXISTS idx_whale_identity_resolution_event ON whale_identity_resolution_log(event_id,resolution_seq)")
                conn.execute("""INSERT OR IGNORE INTO whale_identity_quarantine(event_id,network,txid,event_index,reason,detected_at)
                    SELECT e.event_id,e.network,e.txid,e.event_index,'legacy_duplicate_identity_with_null_block_hash',?
                    FROM whale_events e WHERE e.block_hash IS NULL AND EXISTS(
                        SELECT 1 FROM whale_events x WHERE x.block_hash IS NULL AND x.network=e.network
                        AND x.txid IS e.txid AND x.event_index IS e.event_index
                        GROUP BY x.network,x.txid,x.event_index HAVING COUNT(*)>1)""",(utc_now(),))
                # Quarantine every member of an ambiguous legacy identity group. Do not
                # leave these rows canonical: otherwise duplicate transfers inflate flows.
                conn.execute("""INSERT OR IGNORE INTO whale_identity_quarantine(event_id,network,txid,event_index,reason,detected_at)
                    SELECT e.event_id,e.network,e.txid,e.event_index,'legacy_duplicate_composite_identity',?
                    FROM whale_events e JOIN (
                        SELECT network,block_hash,txid,event_index FROM whale_events
                        WHERE block_hash IS NOT NULL AND txid IS NOT NULL AND event_index IS NOT NULL
                        GROUP BY network,block_hash,txid,event_index HAVING COUNT(*)>1
                    ) d ON d.network=e.network AND d.block_hash=e.block_hash AND d.txid=e.txid AND d.event_index=e.event_index""",(utc_now(),))
                # Identity resolution and chain canonicality are independent facts.
                # The resolution log records which duplicate identity was selected;
                # it is NOT a source of truth for the current canonical chain.
                # In particular, replaying a historical CANONICAL decision here would
                # resurrect events orphaned by a later chain reorganisation.
                # Preserve persisted canonical/reorg_status for resolved rows. Only
                # unresolved quarantine rows are forced into review on startup.
                conn.execute("""UPDATE whale_events
                    SET canonical=0,reorg_status='REVIEW_REQUIRED'
                    WHERE event_id IN (SELECT event_id FROM whale_identity_quarantine)
                      AND NOT EXISTS (SELECT 1 FROM whale_identity_resolution_log l
                        WHERE l.event_id=whale_events.event_id)""")
                conn.execute("""UPDATE whale_alerts SET status='REVIEW_REQUIRED',revoked_at=NULL
                    WHERE event_id IN (SELECT q.event_id FROM whale_identity_quarantine q
                      WHERE NOT EXISTS (SELECT 1 FROM whale_identity_resolution_log l
                        WHERE l.event_id=q.event_id)) AND status='ACTIVE'""")
                # Schema v18: discover and persist all legacy quarantine groups,
                # move unresolved quarantined rows into REVIEW_REQUIRED, and ONLY
                # THEN apply the conservative lock policy. This ordering matters:
                # otherwise a legacy duplicate with a null block hash could be
                # locked before its identity-only reason is recorded.
                # Existing locks are monotonic and are never cleared here.
                conn.execute("""UPDATE whale_events AS e
                    SET chain_reorg_locked=1
                    WHERE e.canonical=0 AND e.reorg_status='REVIEW_REQUIRED'
                      AND NOT EXISTS (
                        SELECT 1 FROM whale_identity_quarantine q
                        WHERE q.event_id=e.event_id
                          AND q.reason IN (
                            'legacy_duplicate_composite_identity',
                            'legacy_duplicate_identity_with_null_block_hash'
                          )
                      )""")
                # Schema v19: a missing block hash is not proof of canonical chain
                # identity. Quarantine every such legacy event (including singletons),
                # preserve any more-specific duplicate reason, and permanently prevent
                # identity-only resolution from asserting chain canonicality.
                conn.execute("""INSERT OR IGNORE INTO whale_identity_quarantine
                    (event_id,network,txid,event_index,reason,detected_at)
                    SELECT event_id,network,txid,event_index,'legacy_missing_block_hash',?
                    FROM whale_events WHERE block_hash IS NULL""", (utc_now(),))
                conn.execute("""UPDATE whale_events
                    SET canonical=0,
                        reorg_status=CASE WHEN reorg_status='ORPHANED' THEN 'ORPHANED' ELSE 'REVIEW_REQUIRED' END,
                        chain_reorg_locked=1
                    WHERE block_hash IS NULL""")
                conn.execute("""UPDATE whale_alerts SET status='REVIEW_REQUIRED',revoked_at=NULL
                    WHERE event_id IN (SELECT event_id FROM whale_events WHERE block_hash IS NULL)
                      AND status='ACTIVE'""")
                # Recreate triggers: IF NOT EXISTS would leave the v18 NULL-unsafe
                # definitions installed on upgraded databases. IS is NULL-safe in SQLite.
                conn.execute("DROP TRIGGER IF EXISTS trg_whale_identity_unique_insert")
                conn.execute("DROP TRIGGER IF EXISTS trg_whale_identity_unique_update")
                conn.execute("""CREATE TRIGGER trg_whale_identity_unique_insert BEFORE INSERT ON whale_events
                WHEN EXISTS(SELECT 1 FROM whale_events e
                    WHERE e.network IS NEW.network AND e.block_hash IS NEW.block_hash
                      AND e.txid IS NEW.txid AND e.event_index IS NEW.event_index
                      AND e.event_id<>NEW.event_id)
                BEGIN SELECT RAISE(ABORT,'duplicate composite blockchain event identity'); END""")
                conn.execute("""CREATE TRIGGER trg_whale_identity_unique_update BEFORE UPDATE OF network,block_hash,txid,event_index ON whale_events
                WHEN EXISTS(SELECT 1 FROM whale_events e
                    WHERE e.network IS NEW.network AND e.block_hash IS NEW.block_hash
                      AND e.txid IS NEW.txid AND e.event_index IS NEW.event_index
                      AND e.event_id<>OLD.event_id)
                BEGIN SELECT RAISE(ABORT,'duplicate composite blockchain event identity'); END""")
                # Schema v21: remember every network containing an invalid chain
                # identity on EVERY startup, not only during a schema migration.
                # This repairs derived aggregates if an external SQL writer bypassed
                # or removed the storage guards after a previous successful startup.
                invalid_identity_rows = conn.execute("""SELECT event_id,network,block_hash
                    FROM whale_events
                    WHERE block_hash IS NULL OR length(trim(block_hash))=0
                       OR (COALESCE(chain_reorg_locked,0)=1 AND canonical<>0)""").fetchall()
                invalid_identity_networks = {str(row["network"]) for row in invalid_identity_rows}
                # Preserve the most specific existing quarantine reason. New NULL and
                # blank-hash rows receive distinct durable reasons for diagnostics.
                conn.execute("""INSERT OR IGNORE INTO whale_identity_quarantine
                    (event_id,network,txid,event_index,reason,detected_at)
                    SELECT event_id,network,txid,event_index,'legacy_missing_block_hash',?
                    FROM whale_events WHERE block_hash IS NULL""", (utc_now(),))
                conn.execute("""INSERT OR IGNORE INTO whale_identity_quarantine
                    (event_id,network,txid,event_index,reason,detected_at)
                    SELECT event_id,network,txid,event_index,'legacy_empty_block_hash',?
                    FROM whale_events WHERE block_hash IS NOT NULL AND length(trim(block_hash))=0""", (utc_now(),))
                conn.execute("""UPDATE whale_events
                    SET canonical=0,
                        reorg_status=CASE WHEN reorg_status='ORPHANED' THEN 'ORPHANED' ELSE 'REVIEW_REQUIRED' END,
                        chain_reorg_locked=1
                    WHERE block_hash IS NULL OR length(trim(block_hash))=0
                       OR (COALESCE(chain_reorg_locked,0)=1 AND canonical<>0)""")
                conn.execute("""UPDATE whale_alerts SET status='REVIEW_REQUIRED',revoked_at=NULL
                    WHERE event_id IN (SELECT event_id FROM whale_events
                      WHERE block_hash IS NULL OR length(trim(block_hash))=0)
                      AND status='ACTIVE'""")
                # Schema v20: enforce the chain-identity invariant at the storage
                # boundary too. Public ingestion validation is not sufficient because
                # callers may write through SQLite directly or through future adapters.
                conn.execute("DROP TRIGGER IF EXISTS trg_whale_block_hash_required_insert")
                conn.execute("DROP TRIGGER IF EXISTS trg_whale_block_hash_required_update")
                conn.execute("""CREATE TRIGGER trg_whale_block_hash_required_insert
                    BEFORE INSERT ON whale_events
                    WHEN NEW.block_hash IS NULL OR length(trim(NEW.block_hash))=0
                    BEGIN SELECT RAISE(ABORT,'block_hash is required for whale events'); END""")
                conn.execute("""CREATE TRIGGER trg_whale_block_hash_required_update
                    BEFORE UPDATE OF block_hash ON whale_events
                    WHEN NEW.block_hash IS NULL OR length(trim(NEW.block_hash))=0
                    BEGIN SELECT RAISE(ABORT,'block_hash is required for whale events'); END""")
                # Schema v22: normalize legacy contradictory rows before installing
                # storage-level guards; derived aggregates are rebuilt below.
                conn.execute("""UPDATE whale_events SET canonical=0,
                    reorg_status=CASE WHEN reorg_status='ORPHANED' THEN 'ORPHANED' ELSE 'REVIEW_REQUIRED' END
                    WHERE COALESCE(chain_reorg_locked,0)=1 OR block_hash IS NULL OR length(trim(block_hash))=0""")
                conn.execute("UPDATE whale_alerts SET status='REVIEW_REQUIRED',revoked_at=NULL WHERE status='ACTIVE' AND event_id IN (SELECT event_id FROM whale_events WHERE canonical=0)")
                # Schema v22: canonical state cannot contradict the durable chain lock.
                # The guard is deliberately storage-level so direct SQL writers and
                # future adapters cannot resurrect a chain-invalidated event.
                conn.execute("DROP TRIGGER IF EXISTS trg_whale_no_locked_canonical_insert")
                conn.execute("DROP TRIGGER IF EXISTS trg_whale_no_locked_canonical_update")
                conn.execute("""CREATE TRIGGER trg_whale_no_locked_canonical_insert
                    BEFORE INSERT ON whale_events
                    WHEN NEW.canonical=1 AND (COALESCE(NEW.chain_reorg_locked,0)=1
                      OR COALESCE(NEW.reorg_status,'CANONICAL')<>'CANONICAL'
                      OR NEW.block_hash IS NULL OR length(trim(NEW.block_hash))=0)
                    BEGIN SELECT RAISE(ABORT,'chain-invalid or unresolved event cannot be canonical'); END""")
                conn.execute("""CREATE TRIGGER trg_whale_no_locked_canonical_update
                    BEFORE UPDATE OF canonical,chain_reorg_locked,block_hash,reorg_status ON whale_events
                    WHEN NEW.canonical=1 AND (COALESCE(NEW.chain_reorg_locked,0)=1
                      OR COALESCE(NEW.reorg_status,'CANONICAL')<>'CANONICAL'
                      OR NEW.block_hash IS NULL OR length(trim(NEW.block_hash))=0)
                    BEGIN SELECT RAISE(ABORT,'chain-invalid or unresolved event cannot be canonical'); END""")
                conn.execute("DROP TRIGGER IF EXISTS trg_whale_review_alert_on_chain_invalidation")
                conn.execute("""CREATE TRIGGER trg_whale_review_alert_on_chain_invalidation
                    AFTER UPDATE OF canonical,chain_reorg_locked,block_hash,reorg_status ON whale_events
                    WHEN NEW.canonical<>1 OR COALESCE(NEW.chain_reorg_locked,0)=1
                      OR COALESCE(NEW.reorg_status,'CANONICAL')<>'CANONICAL'
                      OR NEW.block_hash IS NULL OR length(trim(NEW.block_hash))=0
                    BEGIN UPDATE whale_alerts SET status='REVIEW_REQUIRED',revoked_at=NULL
                      WHERE event_id=NEW.event_id AND status='ACTIVE'; END""")
                conn.execute("CREATE INDEX IF NOT EXISTS idx_whale_events_asset ON whale_events(network,asset_id)")
                conn.execute("CREATE INDEX IF NOT EXISTS idx_whale_events_asset_time ON whale_events(network,asset_id,timestamp)")
                conn.execute("CREATE INDEX IF NOT EXISTS idx_whale_events_network_time ON whale_events(network,timestamp)")
                conn.execute("CREATE INDEX IF NOT EXISTS idx_whale_alerts_status ON whale_alerts(status,created_at)")
                # Table and sequence migration are performed before quarantine state replay above.
                conn.execute("""INSERT OR IGNORE INTO whale_wallet_balance_manifests(manifest_id,network,address,observed_at,source,complete,asset_count,status,metadata_json,created_at)
                    SELECT lower(hex(randomblob(16))),network,address,observed_at,source,MIN(complete),COUNT(*),
                    CASE WHEN MIN(complete)=1 THEN 'AVAILABLE' ELSE 'PARTIAL' END,'{}',MAX(created_at)
                    FROM whale_wallet_balance_snapshots GROUP BY network,address,observed_at,source""")
                trusted_event_sql = _quarantine_eligible_sql("e")
                conn.execute(f"""INSERT OR IGNORE INTO whale_address_tx_seen(network,address,txid)
                    SELECT e.network,e.from_address,e.txid FROM whale_events e WHERE {trusted_event_sql} AND e.from_address IS NOT NULL
                    UNION SELECT e.network,e.to_address,e.txid FROM whale_events e WHERE {trusted_event_sql} AND e.to_address IS NOT NULL""")
                conn.execute(f"""INSERT OR IGNORE INTO whale_address_asset_tx_seen(network,address,asset_id,txid,direction)
                    SELECT e.network,e.from_address,COALESCE(NULLIF(e.asset_id,''),e.asset),e.txid,'out' FROM whale_events e
                    WHERE {trusted_event_sql} AND e.from_address IS NOT NULL AND (e.to_address IS NULL OR e.to_address<>e.from_address)
                    UNION SELECT e.network,e.to_address,COALESCE(NULLIF(e.asset_id,''),e.asset),e.txid,'in' FROM whale_events e
                    WHERE {trusted_event_sql} AND e.to_address IS NOT NULL AND (e.from_address IS NULL OR e.from_address<>e.to_address)""")
                # Recover unit semantics for older rows whose token decimals were
                # explicitly unknown in the original BLOCKCHAIN raw payload.
                if previous_version < self.SCHEMA_VERSION:
                    legacy_rows = conn.execute("SELECT event_id,raw_json FROM whale_events WHERE amount_unit_status='KNOWN'").fetchall()
                    for legacy in legacy_rows:
                        try:
                            raw_legacy = json.loads(legacy["raw_json"] or "{}")
                        except Exception:
                            raw_legacy = {}
                        if isinstance(raw_legacy, dict) and (raw_legacy.get("decimals_known") is False or raw_legacy.get("raw_amount_units") is True):
                            conn.execute("UPDATE whale_events SET amount_unit_status='UNKNOWN_ATOMIC_UNITS',usd_value=NULL,price_timestamp=NULL WHERE event_id=?", (legacy["event_id"],))
                            conn.execute("UPDATE whale_alerts SET status='REVIEW_REQUIRED' WHERE event_id=? AND status='ACTIVE'", (legacy["event_id"],))
                # Schema v23 changes derived-stat semantics: observed transfer
                # transaction counts are independent of amount-unit certainty.
                # Rebuild every network once so v3.6 databases cannot retain
                # KNOWN-only membership rows or stale in/out counters.
                networks_to_rebuild = set(NETWORKS) if previous_version < self.SCHEMA_VERSION else set()
                networks_to_rebuild.update(invalid_identity_networks)
                for network in sorted(networks_to_rebuild):
                    if network in NETWORKS:
                        self._rebuild_address_aggregates(conn, network)
                conn.execute("INSERT OR REPLACE INTO whales_schema_meta(key,value) VALUES('schema_version',?)", (str(self.SCHEMA_VERSION),))
                # A process crash may leave a run marked RUNNING forever. Close
                # stale runs on startup without pretending they completed.
                conn.execute("UPDATE whale_scan_runs SET status='ABORTED',finished_at=? WHERE status='RUNNING'", (utc_now(),))
                conn.commit()
            except sqlite3.Error as exc:
                raise WhaleStorageError(f"cannot initialize WHALES database: {exc}") from exc
            finally:
                conn.close()

    def begin_run(self, networks: Iterable[str]) -> str:
        run_id = uuid.uuid4().hex
        with self._lock:
            conn = self._connect()
            try:
                conn.execute("INSERT INTO whale_scan_runs(run_id,started_at,status,networks_json) VALUES(?,?,?,?)",
                             (run_id, utc_now(), "RUNNING", _json(list(networks))))
            finally:
                conn.close()
        return run_id

    def _threshold_for(self, network: str, asset: str, thresholds: Mapping[str, Decimal]) -> Optional[Decimal]:
        return thresholds.get(f"{network}:{asset}") or thresholds.get(f"*:{asset}")

    def _make_alert(self, conn, event_id: str, network: str, asset: str, amount: Decimal,
                    price: Optional[tuple[Decimal, int]], event: Mapping[str, Any],
                    usd_threshold: Decimal, native_thresholds: Mapping[str, Decimal],
                    alert_native_without_price: bool) -> tuple[Optional[dict], bool]:
        if price:
            with localcontext() as ctx:
                ctx.prec = 720
                usd_value = amount * price[0]
        else:
            usd_value = None
        native_threshold = self._threshold_for(network, asset, native_thresholds)
        alert_type = None
        reasons = []
        if usd_value is not None and usd_value >= usd_threshold:
            alert_type = "LARGE_TRANSFER_USD"
            reasons.append(f"estimated value {usd_value} USD meets configured threshold")
        elif native_threshold is not None and amount >= native_threshold and (price is not None or alert_native_without_price):
            alert_type = "LARGE_TRANSFER_NATIVE" if price else "LARGE_TRANSFER_NATIVE_UNPRICED"
            reasons.append(f"amount {amount} {asset} meets configured native threshold")
            if price is None:
                reasons.append("USD valuation unavailable")
        if not alert_type:
            # A USD rule is unevaluable without a valid event-time price. A native
            # threshold being configured does not prove that an earlier USD alert
            # is now false. Supersede only when every applicable rule was evaluated.
            usd_rule_evaluated = price is not None
            native_rule_evaluated = native_threshold is not None
            all_rules_evaluated = usd_rule_evaluated and (native_rule_evaluated or native_threshold is None)
            if all_rules_evaluated:
                conn.execute("UPDATE whale_alerts SET status='SUPERSEDED' WHERE event_id=? AND status IN ('ACTIVE','REVIEW_REQUIRED')", (event_id,))
            return None, False
        explanation = "; ".join(reasons) + "; transfer alone does not establish buying, selling, ownership, or net capital flow"
        alert_id = uuid.uuid5(uuid.NAMESPACE_URL, "kryptoman-whale:" + event_id).hex
        # This legacy column is retained for schema/API compatibility. It is a
        # threshold match score, not a probability or confidence in ownership.
        confidence = 1.0
        prior = conn.execute("SELECT status FROM whale_alerts WHERE event_id=?", (event_id,)).fetchone()
        created = prior is None or prior["status"] != "ACTIVE"
        conn.execute("""INSERT INTO whale_alerts(alert_id,event_id,network,asset,amount,usd_value,alert_type,
            confidence,explanation,created_at,status) VALUES(?,?,?,?,?,?,?,?,?,?,'ACTIVE')
            ON CONFLICT(event_id) DO UPDATE SET amount=excluded.amount,usd_value=excluded.usd_value,
            alert_type=excluded.alert_type,explanation=excluded.explanation,status='ACTIVE',revoked_at=NULL""",
            (alert_id,event_id,network,asset,str(amount),str(usd_value) if usd_value is not None else None,
             alert_type,confidence,explanation,utc_now()))
        row = conn.execute("SELECT * FROM whale_alerts WHERE event_id=?", (event_id,)).fetchone()
        result = dict(row) if row else None
        return result, created

    def _ingest_event_conn(self, conn: sqlite3.Connection, event: Mapping[str, Any], source_quality: str,
                           price: Optional[tuple[Decimal, int]], *, usd_threshold: Decimal,
                           native_thresholds: Mapping[str, Decimal], alert_native_without_price: bool) -> tuple[bool, Optional[dict]]:
        network = _network(event.get("network"))
        event_id = _event_key(event)
        asset_id, token_contract = _token_identity(event, event_id)
        asset = _asset_label(network, event.get("asset"))
        amount = _event_amount(event)
        txid = str(event.get("txid") or "").strip()
        if not txid:
            raise ValueError("event.txid is missing")
        if network == "SOL":
            if _base58_decoded_length(txid) != 64:
                raise ValueError("invalid SOL transaction signature")
        elif not re.fullmatch(r"(?:0x)?[0-9a-fA-F]{64}", txid):
            raise ValueError(f"invalid {network} transaction hash")
        else:
            txid = txid.lower().removeprefix("0x")
        from_address = normalize_address(network, event.get("from_address"))
        to_address = normalize_address(network, event.get("to_address"))
        if from_address is not None and not validate_address_shape(network, from_address, bitcoin_network=self.bitcoin_network):
            raise ValueError(f"invalid {network} from_address format/checksum/network")
        if to_address is not None and not validate_address_shape(network, to_address, bitcoin_network=self.bitcoin_network):
            raise ValueError(f"invalid {network} to_address format/checksum/network")
        height = event.get("block_height")
        if height is not None:
            _strict_int(height, "block_height", 0)
        decimals = event.get("decimals")
        if decimals is not None:
            _strict_int(decimals, "decimals", 0, 96)
        timestamp = event.get("timestamp")
        if timestamp is not None:
            _strict_int(timestamp, "timestamp", 1)
            if timestamp >= 100_000_000_000:
                raise ValueError("timestamp appears to be milliseconds; epoch seconds are required")
            if timestamp > int(time.time()) + 300:
                raise ValueError("event timestamp is too far in the future")
        finalized = _strict_bool(event.get("finalized"), "finalized", False)
        canonical = _strict_bool(event.get("canonical"), "canonical", True)
        if not canonical:
            raise ValueError("non-canonical source event must not be ingested as active")
        block_hash = event.get("block_hash")
        if not isinstance(block_hash, str) or not block_hash.strip():
            raise ValueError("block_hash must be non-empty text")
        if network == "SOL":
            if _base58_decoded_length(block_hash) != 32:
                raise ValueError("invalid SOL block hash")
        elif not re.fullmatch(r"(?:0x)?[0-9a-fA-F]{64}", block_hash):
            raise ValueError(f"invalid {network} block hash")
        else:
            block_hash = block_hash.lower().removeprefix("0x")
        if from_address is None and to_address is None:
            raise ValueError("event must contain at least one transfer endpoint")
        event_index = str(event.get("event_index") if event.get("event_index") is not None else "0")
        if not event_index or len(event_index) > 128 or any(ord(ch) < 32 for ch in event_index):
            raise ValueError("event_index is malformed")
        if not isinstance(source_quality,str) or not source_quality.strip() or len(source_quality)>128:
            raise ValueError("source_quality must be non-empty text up to 128 characters")
        event_type = event.get("event_type")
        if event_type is not None and (not isinstance(event_type,str) or len(event_type)>128 or any(ord(ch)<32 for ch in event_type)):
            raise ValueError("event_type is malformed")
        now = utc_now()
        raw_value = event.get("raw")
        raw = raw_value if isinstance(raw_value, Mapping) else {}
        decimals_known = _strict_bool(raw.get("decimals_known"),"raw.decimals_known",True)
        raw_amount_units = _strict_bool(raw.get("raw_amount_units"),"raw.raw_amount_units",False)
        token_event = str(event.get("event_type") or "").upper() in {"TOKEN_TRANSFER","ISSUED_CURRENCY_PAYMENT"}
        unknown_units = (not decimals_known) or raw_amount_units or (token_event and decimals is None and "decimals_known" not in raw)
        amount_unit_status = "UNKNOWN_ATOMIC_UNITS" if unknown_units else "KNOWN"
        effective_price = None if amount_unit_status != "KNOWN" else price
        existing = conn.execute("SELECT network,asset,txid,event_index,block_hash,block_height,event_type,from_address,to_address,amount,decimals,timestamp,finalized,canonical,reorg_status,asset_id,token_contract,amount_unit_status,usd_value,valuation_status,price_source FROM whale_events WHERE event_id=?", (event_id,)).fetchone()
        if existing is not None:
            immutable = {"network":network,"asset":asset,"txid":txid,"event_index":event_index,
                "block_hash":block_hash,"block_height":height,"event_type":event_type,
                "from_address":from_address,"to_address":to_address,"amount":str(amount),
                "decimals":decimals,"timestamp":timestamp,
                "asset_id":asset_id,"token_contract":token_contract,"amount_unit_status":amount_unit_status}
            for field, value in immutable.items():
                stored = existing[field]
                if field == "block_height" and stored is not None:
                    stored = int(stored)
                if field == "decimals" and stored is not None:
                    stored = int(stored)
                if stored != value:
                    raise ValueError(f"immutable event fact conflict for {field}; existing event was not modified")
        # The event identity is immutable. The upsert below may refresh only
        # valuation/source metadata; the identity/fact columns are never rewritten.
        conn.execute("""INSERT INTO whale_events(event_id,network,asset,block_height,block_hash,txid,event_index,
            event_type,from_address,to_address,amount,decimals,timestamp,finalized,canonical,usd_value,
            price_timestamp,source_quality,raw_json,first_ingested,last_updated,asset_id,token_contract,amount_unit_status)
            VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            ON CONFLICT(event_id) DO UPDATE SET
            usd_value=CASE WHEN excluded.amount_unit_status='KNOWN' THEN COALESCE(excluded.usd_value,whale_events.usd_value) ELSE NULL END,
            price_timestamp=CASE WHEN excluded.amount_unit_status='KNOWN' THEN COALESCE(excluded.price_timestamp,whale_events.price_timestamp) ELSE NULL END,
            source_quality=excluded.source_quality,last_updated=excluded.last_updated,
            finalized=MAX(whale_events.finalized,excluded.finalized),
            canonical=CASE WHEN whale_events.canonical=0 OR COALESCE(whale_events.reorg_status,'CANONICAL')<>'CANONICAL' THEN whale_events.canonical ELSE 1 END,
            reorg_status=CASE WHEN whale_events.canonical=0 OR COALESCE(whale_events.reorg_status,'CANONICAL')<>'CANONICAL' THEN whale_events.reorg_status ELSE 'CANONICAL' END""",
            (event_id,network,asset, height,block_hash,txid,event_index,event_type,
             from_address,to_address,str(amount),decimals,timestamp,int(finalized),1,
             _precise_product(amount, effective_price[0]) if effective_price else None,
             effective_price[1] if effective_price else None,
             source_quality,_compact_raw_json(raw),now,now,asset_id,token_contract,amount_unit_status))
        if effective_price:
            provider = self._price_provider_marker
            _aid, _contract = _token_identity(event)
            historical_method = "get_historical_token_price" if _contract else "get_historical_price"
            valuation_status = "HISTORICAL_VALID" if provider is not None and callable(getattr(provider, historical_method, None)) else "CURRENT_ESTIMATE"
            price_source = type(provider).__name__ if provider is not None else "CALLER_SUPPLIED"
        elif amount_unit_status != "KNOWN":
            valuation_status = "UNAVAILABLE_UNKNOWN_UNITS"
            price_source = None
        elif existing is not None and existing["usd_value"] is not None:
            valuation_status = "LAST_KNOWN_NOT_REVALIDATED"
            price_source = existing["price_source"]
        else:
            valuation_status = "UNAVAILABLE"
            price_source = None
        conn.execute("UPDATE whale_events SET valuation_status=?,price_source=? WHERE event_id=?",
                     (valuation_status, price_source, event_id))
        current_state = conn.execute("SELECT canonical,reorg_status FROM whale_events WHERE event_id=?",(event_id,)).fetchone()
        is_canonical = bool(current_state and int(current_state["canonical"]) == 1
                             and current_state["reorg_status"] == "CANONICAL")
        if not is_canonical:
            # A re-import is not evidence that a reorg review has been resolved.
            # Keep any alert suppressed until an explicit operator/source-backed
            # resolution path changes the event state.
            conn.execute("UPDATE whale_alerts SET status='REVIEW_REQUIRED',revoked_at=NULL WHERE event_id=? AND status IN ('ACTIVE','REVIEW_REQUIRED')",(event_id,))
            alert, created = None, False
        elif amount_unit_status != "KNOWN":
            conn.execute("UPDATE whale_alerts SET status='REVIEW_REQUIRED' WHERE event_id=? AND status IN ('ACTIVE','REVIEW_REQUIRED')", (event_id,))
            alert, created = None, False
        else:
            alert, created = self._make_alert(conn,event_id,network,asset,amount,effective_price,event,
                                              usd_threshold,native_thresholds,alert_native_without_price)
        if alert is not None:
            alert["_created"] = created
        # Existing non-canonical/review rows are not new events and must not
        # trigger incremental aggregate deltas on ordinary re-import.
        return existing is None, alert

    def ingest_events_batch(self, items: list[tuple[Mapping[str, Any], Optional[tuple[Decimal, int]]]],
                            source_quality: str, *, usd_threshold: Decimal,
                            native_thresholds: Mapping[str, Decimal],
                            alert_native_without_price: bool) -> list[tuple[bool, Optional[dict], Optional[str]]]:
        """Ingest many events in one SQLite transaction with per-event savepoints."""
        results = []
        with self._lock:
            conn = self._connect()
            try:
                conn.execute("BEGIN IMMEDIATE")
                affected_networks = set()
                accepted_events = []
                new_event_records = []
                accepted_ids = set()
                changed_networks = set()
                affected_addresses = {}
                for event, price in items:
                    conn.execute("SAVEPOINT whale_event")
                    try:
                        new, alert = self._ingest_event_conn(conn,event,source_quality,price,
                            usd_threshold=usd_threshold,native_thresholds=native_thresholds,
                            alert_native_without_price=alert_native_without_price)
                        net = _network(event.get("network"))
                        affected_networks.add(net)
                        accepted_events.append(event)
                        accepted_ids.add(_event_key(event))
                        if new:
                            new_event_records.append(event)
                            changed_networks.add(net)
                            for endpoint in (event.get("from_address"), event.get("to_address")):
                                if endpoint:
                                    normalized = normalize_address(net, endpoint)
                                    if normalized:
                                        affected_addresses.setdefault(net, set()).add(normalized)
                        conn.execute("RELEASE SAVEPOINT whale_event")
                        results.append((new,alert,None))
                    except Exception as exc:
                        conn.execute("ROLLBACK TO SAVEPOINT whale_event")
                        conn.execute("RELEASE SAVEPOINT whale_event")
                        results.append((False,None,str(exc)))
                reorg_results = self._reconcile_observed_reorgs_conn(conn, accepted_events, accepted_ids)
                # New events refresh only affected address profiles. A directly
                # observed reorg changes canonical history globally and triggers
                # the conservative full-network rebuild. Duplicate-only polls do
                # no aggregate work at all.
                if reorg_results.get("conflicting_heights", 0):
                    for network in changed_networks:
                        self._rebuild_address_aggregates(conn, network)
                else:
                    # Apply only the newly inserted event deltas. Duplicate polls
                    # do no work; full history rebuilds are reserved for recovery/reorg.
                    for event in new_event_records:
                        self._apply_incremental_address_event(conn, event)
                conn.commit()
                return results
            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()

    def _reconcile_observed_reorgs_conn(self, conn: sqlite3.Connection, events: list[Mapping[str, Any]], accepted_ids: set[str]) -> dict:
        """Use direct same-height block-hash conflicts as reorg evidence.

        Events at the conflicting height are definitively orphaned. Previously
        stored descendants are moved to REVIEW_REQUIRED, not asserted orphaned,
        because BLOCKCHAIN v26.9 has no complete block-hash/tombstone feed. If a
        batch itself contains contradictory hashes, all accepted events at or
        above the conflicting height are conservatively moved to REVIEW_REQUIRED.
        """
        by_network_height: dict[tuple[str, int], set[str]] = {}
        accepted_at_height: dict[tuple[str, int], set[str]] = {}
        for event in events:
            height = event.get("block_height")
            block_hash = event.get("block_hash")
            if isinstance(height, int) and not isinstance(height, bool) and isinstance(block_hash, str):
                key = (_network(event.get("network")), height)
                by_network_height.setdefault(key, set()).add(block_hash)
                accepted_at_height.setdefault(key, set()).add(_event_key(event))
        now = utc_now()
        result = {"conflicting_heights": 0, "orphaned_events": 0, "descendants_review_required": 0}
        # Process highest conflicting heights first so a later lower-height
        # conflict cannot downgrade a directly evidenced orphan into ambiguity.
        for (network, height), hashes in sorted(by_network_height.items(), key=lambda item: (item[0][0], -item[0][1])):
            if len(hashes) > 1:
                ambiguous = conn.execute("SELECT event_id FROM whale_events WHERE network=? AND block_height=? AND canonical=1",
                                         (network,height)).fetchall()
                ambiguous_ids = [r["event_id"] for r in ambiguous if r["event_id"] not in accepted_ids]
                descendants = conn.execute("SELECT event_id FROM whale_events WHERE network=? AND block_height>? AND canonical=1",(network,height)).fetchall()
                descendant_ids = [r["event_id"] for r in descendants if r["event_id"] not in accepted_ids]
                incoming_ambiguous = []
                for (incoming_network,incoming_height),ids in accepted_at_height.items():
                    if incoming_network==network and incoming_height>=height:
                        incoming_ambiguous.extend(ids)
                review_ids = list(dict.fromkeys(ambiguous_ids + descendant_ids + incoming_ambiguous))
                if review_ids:
                    conn.executemany("UPDATE whale_events SET canonical=0,reorg_status='REVIEW_REQUIRED',chain_reorg_locked=1,last_updated=? WHERE event_id=?",
                                     [(now,eid) for eid in review_ids])
                    conn.executemany("UPDATE whale_alerts SET status='REVIEW_REQUIRED' WHERE event_id=? AND status='ACTIVE'",
                                     [(eid,) for eid in review_ids])
                result["conflicting_heights"] += 1
                result["descendants_review_required"] += len(review_ids)
                continue
            incoming_hash = next(iter(hashes))
            old = conn.execute("SELECT event_id,block_hash FROM whale_events WHERE network=? AND block_height=? AND canonical=1 AND block_hash<>?",
                               (network, height, incoming_hash)).fetchall()
            if not old:
                continue
            result["conflicting_heights"] += 1
            old_ids = [r["event_id"] for r in old if r["event_id"] not in accepted_ids]
            if old_ids:
                conn.executemany("UPDATE whale_events SET canonical=0,reorg_status='ORPHANED',chain_reorg_locked=1,last_updated=? WHERE event_id=?",
                                 [(now, eid) for eid in old_ids])
                conn.executemany("UPDATE whale_alerts SET status='REVOKED',revoked_at=? WHERE event_id=? AND status IN ('ACTIVE','REVIEW_REQUIRED')",
                                 [(now, eid) for eid in old_ids])
                result["orphaned_events"] += len(old_ids)
            descendants = conn.execute("SELECT event_id,block_height FROM whale_events WHERE network=? AND block_height>? AND canonical=1",
                                       (network, height)).fetchall()
            review_ids = [r["event_id"] for r in descendants if r["event_id"] not in accepted_ids]
            if review_ids:
                conn.executemany("UPDATE whale_events SET canonical=0,reorg_status='REVIEW_REQUIRED',chain_reorg_locked=1,last_updated=? WHERE event_id=?",
                                 [(now, eid) for eid in review_ids])
                conn.executemany("UPDATE whale_alerts SET status='REVIEW_REQUIRED' WHERE event_id=? AND status='ACTIVE'",
                                 [(eid,) for eid in review_ids])
                result["descendants_review_required"] += len(review_ids)
        return result

    def ingest_event(self, event: Mapping[str, Any], source_quality: str,
                     price: Optional[tuple[Decimal, int]], *, usd_threshold: Decimal,
                     native_thresholds: Mapping[str, Decimal], alert_native_without_price: bool) -> tuple[bool, Optional[dict]]:
        result = self.ingest_events_batch([(event,price)],source_quality,usd_threshold=usd_threshold,
            native_thresholds=native_thresholds,alert_native_without_price=alert_native_without_price)[0]
        if result[2] is not None:
            raise ValueError(result[2])
        return result[0],result[1]

    def reconcile_network_snapshot(self, network: str, snapshot_ids: set[str], *, complete: bool = False,
                                   finalized_only: bool = False, authoritative: bool = False) -> dict:
        """Revoke events absent from a provably complete BLOCKCHAIN snapshot.

        BLOCKCHAIN.PY has a bounded list API, not a cursor API. If the result hits
        the configured cap, completeness is unknown and deletion is deliberately skipped.
        """
        network = _network(network)
        if not isinstance(snapshot_ids, set) or any(not isinstance(x,str) or not x for x in snapshot_ids):
            raise ValueError("snapshot_ids must be a set of non-empty event-id strings")
        if not isinstance(complete,bool) or not isinstance(authoritative,bool) or not isinstance(finalized_only,bool):
            raise ValueError("complete, authoritative and finalized_only must be bool")
        if not complete or not authoritative:
            return {"complete": False, "revoked_events": 0, "restored_events": 0,
                    "reason": "absence_from_bounded_event_list_is_not_reorg_evidence"}
        now = utc_now()
        with self._lock:
            conn = self._connect()
            try:
                conn.execute("BEGIN IMMEDIATE")
                if snapshot_ids:
                    placeholders = ",".join("?" for _ in snapshot_ids)
                    known_rows = conn.execute(f"SELECT event_id,network FROM whale_events WHERE event_id IN ({placeholders})",tuple(snapshot_ids)).fetchall()
                    known = {r["event_id"]:r["network"] for r in known_rows}
                    unknown = set(snapshot_ids) - set(known)
                    foreign = {eid for eid,net in known.items() if net != network}
                    if unknown or foreign:
                        raise ValueError(f"snapshot contains unknown or cross-network event IDs (unknown={len(unknown)}, foreign={len(foreign)})")
                if finalized_only:
                    rows = conn.execute("SELECT event_id FROM whale_events WHERE network=? AND canonical=1 AND finalized=1", (network,)).fetchall()
                else:
                    rows = conn.execute("SELECT event_id FROM whale_events WHERE network=? AND canonical=1", (network,)).fetchall()
                stale = [r[0] for r in rows if r[0] not in snapshot_ids]
                if stale:
                    conn.executemany("UPDATE whale_events SET canonical=0,reorg_status='ORPHANED',chain_reorg_locked=1,last_updated=? WHERE event_id=?", [(now,eid) for eid in stale])
                    conn.executemany("UPDATE whale_alerts SET status='REVOKED',revoked_at=? WHERE event_id=? AND status IN ('ACTIVE','REVIEW_REQUIRED')", [(now,eid) for eid in stale])
                restore_query = """SELECT e.event_id FROM whale_events e
                    WHERE e.network=? AND e.canonical=0 AND e.reorg_status IN ('REVIEW_REQUIRED','ORPHANED')
                      AND COALESCE(e.chain_reorg_locked,0)=0
                      AND e.block_hash IS NOT NULL AND length(trim(e.block_hash))>0
                      AND (NOT EXISTS (SELECT 1 FROM whale_identity_quarantine q WHERE q.event_id=e.event_id)
                        OR EXISTS (SELECT 1 FROM whale_identity_quarantine q
                          WHERE q.event_id=e.event_id AND q.reason='legacy_duplicate_composite_identity'
                            AND EXISTS (SELECT 1 FROM whale_identity_resolution_log l
                              WHERE l.event_id=e.event_id
                                AND l.resolution_seq=(SELECT MAX(l2.resolution_seq) FROM whale_identity_resolution_log l2 WHERE l2.event_id=e.event_id)
                                AND l.decision='CANONICAL')))"""
                restore_params: list[Any] = [network]
                if finalized_only:
                    restore_query += " AND e.finalized=1"
                review_rows = conn.execute(restore_query,restore_params).fetchall()
                restored = [r[0] for r in review_rows if r[0] in snapshot_ids]
                if restored:
                    conn.executemany("UPDATE whale_events SET canonical=1,reorg_status='CANONICAL',last_updated=? WHERE event_id=?",[(now,eid) for eid in restored])
                    conn.executemany("UPDATE whale_alerts SET status='REVIEW_REQUIRED',revoked_at=NULL WHERE event_id=? AND status='REVOKED'",[(eid,) for eid in restored])
                self._rebuild_address_aggregates(conn, network)
                conn.commit()
                return {"complete": True, "revoked_events": len(stale), "restored_events": len(restored), "reason": None}
            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()

    def _apply_incremental_address_event(self, conn: sqlite3.Connection, event: Mapping[str, Any]) -> None:
        """Apply one newly inserted canonical event to endpoint aggregates in O(1) SQL work."""
        event_id = _event_key(event)
        eligible = _quarantine_eligible_sql("e")
        row = conn.execute(f"SELECT e.* FROM whale_events e WHERE e.event_id=? AND {eligible}", (event_id,)).fetchone()
        if row is None:
            return
        network=row["network"]; txid=row["txid"]; asset=row["asset"]
        asset_id=row["asset_id"] or asset; amount_status=row["amount_unit_status"]
        event_time=row["first_ingested"]
        if row["timestamp"] is not None:
            try: event_time=datetime.fromtimestamp(int(row["timestamp"]),timezone.utc).isoformat(timespec="seconds")
            except (ValueError,TypeError,OverflowError,OSError): pass
        endpoints=[]
        if row["from_address"]: endpoints.append((row["from_address"],"out" if row["to_address"]!=row["from_address"] else "self"))
        if row["to_address"] and row["to_address"]!=row["from_address"]: endpoints.append((row["to_address"],"in"))
        for address,direction in endpoints:
            conn.execute("INSERT OR IGNORE INTO whale_addresses(network,address,first_seen,last_seen,created_at) VALUES(?,?,?,?,?)",
                         (network,address,event_time,event_time,utc_now()))
            tx_new=conn.execute("INSERT OR IGNORE INTO whale_address_tx_seen(network,address,txid) VALUES(?,?,?)",
                                (network,address,txid)).rowcount>0
            conn.execute("""UPDATE whale_addresses SET first_seen=CASE WHEN first_seen='' OR first_seen>? THEN ? ELSE first_seen END,
                last_seen=CASE WHEN last_seen<? THEN ? ELSE last_seen END,tx_count=tx_count+? WHERE network=? AND address=?""",
                (event_time,event_time,event_time,event_time,int(tx_new),network,address))
            stat=conn.execute("SELECT * FROM whale_address_asset_stats WHERE network=? AND address=? AND asset_id=?",
                              (network,address,asset_id)).fetchone()
            if stat is None:
                conn.execute("""INSERT INTO whale_address_asset_stats(network,address,asset_id,asset,token_contract,event_count,tx_in_count,tx_out_count,total_in,total_out,first_seen,last_seen,amount_unit_status,self_transfer_count)
                    VALUES(?,?,?,?,?,0,0,0,'0','0',?,?, 'KNOWN',0)""",
                    (network,address,asset_id,asset,row["token_contract"],event_time,event_time))
            in_new=out_new=False
            # Transaction counts describe observed transfers, not token-unit certainty.
            # Unknown decimals suppress amount sums only; they do not erase the tx.
            if direction in ("in","out"):
                in_new = direction=="in" and conn.execute("INSERT OR IGNORE INTO whale_address_asset_tx_seen(network,address,asset_id,txid,direction) VALUES(?,?,?,?,?)",(network,address,asset_id,txid,"in")).rowcount>0
                out_new = direction=="out" and conn.execute("INSERT OR IGNORE INTO whale_address_asset_tx_seen(network,address,asset_id,txid,direction) VALUES(?,?,?,?,?)",(network,address,asset_id,txid,"out")).rowcount>0
            delta_in=_decimal(row["amount"],"stored amount") if amount_status=="KNOWN" and direction=="in" else Decimal(0)
            delta_out=_decimal(row["amount"],"stored amount") if amount_status=="KNOWN" and direction=="out" else Decimal(0)
            conn.execute("""UPDATE whale_address_asset_stats SET event_count=event_count+1,
                tx_in_count=tx_in_count+?,tx_out_count=tx_out_count+?,
                total_in=?,total_out=?,first_seen=CASE WHEN first_seen>? THEN ? ELSE first_seen END,
                last_seen=CASE WHEN last_seen<? THEN ? ELSE last_seen END,
                amount_unit_status=CASE WHEN ?<>'KNOWN' THEN ? ELSE amount_unit_status END
                WHERE network=? AND address=? AND asset_id=?""",
                (int(in_new),int(out_new),str(_precise_add(_decimal(stat["total_in"] if stat else "0","stored total_in"),delta_in)),
                 str(_precise_add(_decimal(stat["total_out"] if stat else "0","stored total_out"),delta_out)),event_time,event_time,event_time,event_time,
                 amount_status,amount_status,network,address,asset_id))
            if direction=="self":
                conn.execute("UPDATE whale_address_asset_stats SET self_transfer_count=self_transfer_count+1 WHERE network=? AND address=? AND asset_id=?",(network,address,asset_id))
            stat_count=conn.execute("SELECT COUNT(*) FROM whale_address_asset_stats WHERE network=? AND address=?",(network,address)).fetchone()[0]
            if stat_count==1:
                sums=conn.execute("SELECT total_in,total_out FROM whale_address_asset_stats WHERE network=? AND address=? AND asset_id=?",(network,address,asset_id)).fetchone()
                conn.execute("UPDATE whale_addresses SET total_in=?,total_out=? WHERE network=? AND address=?",(sums[0],sums[1],network,address))
            else:
                conn.execute("UPDATE whale_addresses SET total_in='0',total_out='0' WHERE network=? AND address=?",(network,address))

    def _rebuild_single_address_aggregates(self, conn: sqlite3.Connection, network: str, address: str) -> None:
        """Refresh one wallet from its canonical event history, not the whole network."""
        eligible = _quarantine_eligible_sql("e")
        rows=conn.execute(f"SELECT e.* FROM whale_events e WHERE e.network=? AND e.canonical=1 AND {eligible} AND (e.from_address=? OR e.to_address=?) ORDER BY COALESCE(e.timestamp,0),e.event_id",(network,address,address)).fetchall()
        conn.execute("DELETE FROM whale_address_asset_stats WHERE network=? AND address=?",(network,address))
        txids=set(); first=None; last=None; stats={}
        for row in rows:
            txids.add(row["txid"])
            event_time=row["first_ingested"]
            if row["timestamp"] is not None:
                try: event_time=datetime.fromtimestamp(int(row["timestamp"]),timezone.utc).isoformat(timespec="seconds")
                except (ValueError,TypeError,OverflowError,OSError): pass
            first=event_time if first is None else min(first,event_time); last=event_time if last is None else max(last,event_time)
            if row["from_address"]==address and row["to_address"]==address: direction="self"
            elif row["to_address"]==address: direction="in"
            else: direction="out"
            aid=row["asset_id"] or row["asset"]
            st=stats.setdefault(aid,{"asset":row["asset"],"contract":row["token_contract"],"events":set(),"in_txs":set(),"out_txs":set(),"incoming":Decimal(0),"outgoing":Decimal(0),"unit":"KNOWN","self":set(),"first":event_time,"last":event_time})
            st["events"].add(row["event_id"]); st["first"]=min(st["first"],event_time); st["last"]=max(st["last"],event_time)
            if row["amount_unit_status"]!="KNOWN":
                st["unit"]=row["amount_unit_status"]
            if direction=="in":
                st["in_txs"].add(row["txid"])
                if row["amount_unit_status"]=="KNOWN":
                    amount=_decimal(row["amount"],"stored amount")
                    st["incoming"]=_precise_add(st["incoming"],amount)
            elif direction=="out":
                st["out_txs"].add(row["txid"])
                if row["amount_unit_status"]=="KNOWN":
                    amount=_decimal(row["amount"],"stored amount")
                    st["outgoing"]=_precise_add(st["outgoing"],amount)
            else:
                st["self"].add(row["event_id"])
        labels=[r[0] for r in conn.execute("SELECT label FROM whale_labels WHERE network=? AND address=?",(network,address))]
        if rows:
            conn.execute("INSERT INTO whale_addresses(network,address,first_seen,last_seen,tx_count,labels_json,created_at) VALUES(?,?,?,?,?,?,?) ON CONFLICT(network,address) DO UPDATE SET first_seen=excluded.first_seen,last_seen=excluded.last_seen,tx_count=excluded.tx_count,labels_json=excluded.labels_json",(network,address,first,last,len(txids),_json(labels),utc_now()))
        else:
            conn.execute("UPDATE whale_addresses SET first_seen='',last_seen='',tx_count=0,total_in='0',total_out='0' WHERE network=? AND address=?",(network,address))
        for aid,st in stats.items():
            conn.execute("INSERT INTO whale_address_asset_stats(network,address,asset_id,asset,token_contract,event_count,tx_in_count,tx_out_count,total_in,total_out,first_seen,last_seen,amount_unit_status,self_transfer_count) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",(network,address,aid,st["asset"],st["contract"],len(st["events"]),len(st["in_txs"]),len(st["out_txs"]),str(st["incoming"]),str(st["outgoing"]),st["first"],st["last"],st["unit"],len(st["self"])))
        if len(stats)==1:
            st=next(iter(stats.values()))
            conn.execute("UPDATE whale_addresses SET total_in=?,total_out=? WHERE network=? AND address=?",(str(st["incoming"]),str(st["outgoing"]),network,address))
        elif stats:
            conn.execute("UPDATE whale_addresses SET total_in='0',total_out='0' WHERE network=? AND address=?",(network,address))

    def _rebuild_address_aggregates(self, conn: sqlite3.Connection, network: str) -> None:
        """Rebuild exact address aggregates in SQLite without network-sized Python maps."""
        network = _network(network)
        eligible = _quarantine_eligible_sql("e")

        class _RebuildDecimalSum:
            def __init__(self):
                self.total = Decimal(0)
            def step(self, value):
                if value is None:
                    return
                amount = _decimal(value, "stored amount")
                with localcontext() as ctx:
                    ctx.prec = 720
                    self.total += amount
            def finalize(self):
                return str(self.total)

        def _rebuild_event_time(timestamp, first_ingested):
            if timestamp is not None:
                try:
                    return datetime.fromtimestamp(int(timestamp), timezone.utc).isoformat(timespec="seconds")
                except (ValueError, TypeError, OverflowError, OSError):
                    pass
            return first_ingested or ""

        conn.create_aggregate("whale_rebuild_decimal_sum", 1, _RebuildDecimalSum)
        conn.create_function("whale_rebuild_event_time", 2, _rebuild_event_time)

        conn.execute("DELETE FROM whale_address_asset_stats WHERE network=?", (network,))
        conn.execute("DELETE FROM whale_address_tx_seen WHERE network=?", (network,))
        conn.execute("DELETE FROM whale_address_asset_tx_seen WHERE network=?", (network,))
        conn.execute("""UPDATE whale_addresses SET tx_count=0,total_in='0',total_out='0',
            first_seen='',last_seen='' WHERE network=?""", (network,))

        # Address transaction membership is independent of amount-unit certainty.
        conn.execute(f"""INSERT OR IGNORE INTO whale_address_tx_seen(network,address,txid)
            SELECT e.network,e.from_address,e.txid FROM whale_events e
            WHERE e.network=? AND {eligible} AND e.from_address IS NOT NULL
            UNION SELECT e.network,e.to_address,e.txid FROM whale_events e
            WHERE e.network=? AND {eligible} AND e.to_address IS NOT NULL""", (network,network))
        conn.execute(f"""INSERT OR IGNORE INTO whale_address_asset_tx_seen(network,address,asset_id,txid,direction)
            SELECT e.network,e.from_address,COALESCE(NULLIF(e.asset_id,''),e.asset),e.txid,'out'
            FROM whale_events e WHERE e.network=? AND {eligible} AND e.from_address IS NOT NULL
              AND (e.to_address IS NULL OR e.to_address<>e.from_address)
            UNION SELECT e.network,e.to_address,COALESCE(NULLIF(e.asset_id,''),e.asset),e.txid,'in'
            FROM whale_events e WHERE e.network=? AND {eligible} AND e.to_address IS NOT NULL
              AND (e.from_address IS NULL OR e.from_address<>e.to_address)""", (network,network))

        endpoints_cte = f"""WITH endpoints AS (
            SELECT e.network,e.from_address AS address,COALESCE(NULLIF(e.asset_id,''),e.asset) AS asset_id,
                e.event_id,e.txid,e.asset,e.token_contract,e.amount,e.amount_unit_status,
                whale_rebuild_event_time(e.timestamp,e.first_ingested) AS event_time,'out' AS direction
            FROM whale_events e WHERE e.network=? AND {eligible} AND e.from_address IS NOT NULL
              AND (e.to_address IS NULL OR e.to_address<>e.from_address)
            UNION ALL
            SELECT e.network,e.to_address AS address,COALESCE(NULLIF(e.asset_id,''),e.asset) AS asset_id,
                e.event_id,e.txid,e.asset,e.token_contract,e.amount,e.amount_unit_status,
                whale_rebuild_event_time(e.timestamp,e.first_ingested) AS event_time,'in' AS direction
            FROM whale_events e WHERE e.network=? AND {eligible} AND e.to_address IS NOT NULL
              AND (e.from_address IS NULL OR e.from_address<>e.to_address)
            UNION ALL
            SELECT e.network,e.from_address AS address,COALESCE(NULLIF(e.asset_id,''),e.asset) AS asset_id,
                e.event_id,e.txid,e.asset,e.token_contract,e.amount,e.amount_unit_status,
                whale_rebuild_event_time(e.timestamp,e.first_ingested) AS event_time,'self' AS direction
            FROM whale_events e WHERE e.network=? AND {eligible} AND e.from_address IS NOT NULL
              AND e.to_address=e.from_address
        )"""
        conn.execute(endpoints_cte + """ INSERT INTO whale_address_asset_stats(
            network,address,asset_id,asset,token_contract,event_count,tx_in_count,tx_out_count,
            total_in,total_out,first_seen,last_seen,amount_unit_status,self_transfer_count)
            SELECT network,address,asset_id,MAX(asset),MAX(token_contract),COUNT(*),
                COUNT(DISTINCT CASE WHEN direction='in' THEN txid END),
                COUNT(DISTINCT CASE WHEN direction='out' THEN txid END),
                whale_rebuild_decimal_sum(CASE WHEN direction='in' AND amount_unit_status='KNOWN' THEN amount ELSE '0' END),
                whale_rebuild_decimal_sum(CASE WHEN direction='out' AND amount_unit_status='KNOWN' THEN amount ELSE '0' END),
                MIN(event_time),MAX(event_time),
                COALESCE(MAX(CASE WHEN amount_unit_status<>'KNOWN' THEN amount_unit_status END),'KNOWN'),
                SUM(CASE WHEN direction='self' THEN 1 ELSE 0 END)
            FROM endpoints GROUP BY network,address,asset_id""", (network,network,network))

        # Upsert address-level profiles from a second bounded SQL aggregation.
        conn.execute(endpoints_cte + """ INSERT INTO whale_addresses(
            network,address,first_seen,last_seen,tx_count,total_in,total_out,labels_json,created_at)
            SELECT network,address,MIN(event_time),MAX(event_time),COUNT(DISTINCT txid),
                '0','0','[]',? FROM endpoints GROUP BY network,address
            ON CONFLICT(network,address) DO UPDATE SET
                first_seen=excluded.first_seen,last_seen=excluded.last_seen,tx_count=excluded.tx_count""",
            (network,network,network,utc_now()))

        # Legacy address-level totals are meaningful only for a single asset.
        conn.execute("""UPDATE whale_addresses SET
            total_in=CASE WHEN (SELECT COUNT(*) FROM whale_address_asset_stats s
                WHERE s.network=whale_addresses.network AND s.address=whale_addresses.address)=1
                THEN COALESCE((SELECT s.total_in FROM whale_address_asset_stats s
                    WHERE s.network=whale_addresses.network AND s.address=whale_addresses.address LIMIT 1),'0')
                ELSE '0' END,
            total_out=CASE WHEN (SELECT COUNT(*) FROM whale_address_asset_stats s
                WHERE s.network=whale_addresses.network AND s.address=whale_addresses.address)=1
                THEN COALESCE((SELECT s.total_out FROM whale_address_asset_stats s
                    WHERE s.network=whale_addresses.network AND s.address=whale_addresses.address LIMIT 1),'0')
                ELSE '0' END
            WHERE network=?""", (network,))


    def list_wallets(self, network: Optional[str] = None, *, limit: int = 100, offset: int = 0,
                     min_tx_count: int = 1) -> list[dict]:
        _strict_int(limit, "limit", 1, 10000)
        _strict_int(offset, "offset", 0)
        _strict_int(min_tx_count, "min_tx_count", 0)
        where = "WHERE a.tx_count>=?"
        params: list[Any] = [min_tx_count]
        if network is not None:
            where += " AND a.network=?"
            params.append(_network(network))
        params.extend([limit, offset])
        with self._lock:
            conn = self._connect()
            try:
                rows = conn.execute(f"""SELECT a.network,a.address,a.first_seen,a.last_seen,a.tx_count,a.labels_json,
                    EXISTS(SELECT 1 FROM whale_wallet_watchlist w WHERE w.network=a.network AND w.address=a.address) AS watchlisted
                    FROM whale_addresses a {where}
                    ORDER BY a.tx_count DESC,a.last_seen DESC LIMIT ? OFFSET ?""", params).fetchall()
                return [{**dict(r), "labels": json.loads(r["labels_json"] or "[]")} for r in rows]
            finally:
                conn.close()

    def watch_wallet(self, network: str, address: str, notes: str = "", priority: int = 50) -> dict:
        network = _network(network)
        address = normalize_address(network, address)
        if not address or not validate_address_shape(network, address, bitcoin_network=self.bitcoin_network):
            raise ValueError(f"invalid {network} address format/checksum/network")
        if not isinstance(notes, str) or len(notes) > 2000:
            raise ValueError("notes must be text up to 2000 characters")
        _strict_int(priority,"priority",0,100)
        now = utc_now()
        with self._lock:
            conn = self._connect()
            try:
                conn.execute("BEGIN IMMEDIATE")
                conn.execute("INSERT OR IGNORE INTO whale_addresses(network,address,first_seen,last_seen,created_at) VALUES(?,?,?,?,?)",
                             (network,address,"","",now))
                conn.execute("""INSERT INTO whale_wallet_watchlist(network,address,notes,priority,created_at,updated_at)
                    VALUES(?,?,?,?,?,?) ON CONFLICT(network,address) DO UPDATE SET notes=excluded.notes,
                    priority=excluded.priority,updated_at=excluded.updated_at""",
                    (network,address,notes,priority,now,now))
                conn.commit()
            except Exception:
                conn.rollback(); raise
            finally:
                conn.close()
        return {"network": network, "address": address, "notes": notes, "priority": priority, "watchlisted": True}

    def unwatch_wallet(self, network: str, address: str) -> bool:
        network = _network(network); address = normalize_address(network, address)
        with self._lock:
            conn = self._connect()
            try:
                cur = conn.execute("DELETE FROM whale_wallet_watchlist WHERE network=? AND address=?", (network,address))
                return cur.rowcount > 0
            finally:
                conn.close()

    def count_watchlist(self, networks: Optional[Iterable[str]] = None) -> int:
        if isinstance(networks,str): networks=(networks,)
        selected = None if networks is None else tuple(dict.fromkeys(_network(n) for n in networks))
        with self._lock:
            conn = self._connect()
            try:
                if selected is None:
                    return int(conn.execute("SELECT COUNT(*) FROM whale_wallet_watchlist").fetchone()[0])
                if not selected:
                    return 0
                placeholders = ",".join("?" for _ in selected)
                return int(conn.execute(f"SELECT COUNT(*) FROM whale_wallet_watchlist WHERE network IN ({placeholders})",selected).fetchone()[0])
            finally:
                conn.close()

    def list_watchlist(self, limit: int = 1000, networks: Optional[Iterable[str]] = None) -> list[dict]:
        _strict_int(limit, "limit", 1, 10000)
        if isinstance(networks,str): networks=(networks,)
        selected = None if networks is None else tuple(dict.fromkeys(_network(n) for n in networks))
        with self._lock:
            conn = self._connect()
            try:
                if selected is None:
                    rows = conn.execute("SELECT * FROM whale_wallet_watchlist ORDER BY priority DESC,updated_at DESC LIMIT ?", (limit,)).fetchall()
                elif not selected:
                    rows = []
                else:
                    placeholders = ",".join("?" for _ in selected)
                    rows = conn.execute(f"SELECT * FROM whale_wallet_watchlist WHERE network IN ({placeholders}) ORDER BY priority DESC,updated_at DESC LIMIT ?", (*selected,limit)).fetchall()
                return [dict(r) for r in rows]
            finally:
                conn.close()

    def wallet_activity(self, network: str, address: str, *, days: int = 30) -> dict:
        network = _network(network); address = normalize_address(network, address)
        _strict_int(days, "days", 1, 3650)
        cutoff = int(time.time()) - days * 86400
        with self._lock:
            conn = self._connect()
            try:
                eligible = _quarantine_eligible_sql("e")
                matching_rows=int(conn.execute(f"""SELECT COUNT(*) FROM whale_events e WHERE e.network=? AND e.canonical=1
                    AND {eligible} AND (e.from_address=? OR e.to_address=?) AND (e.timestamp IS NULL OR e.timestamp>=?)""",
                    (network,address,address,cutoff)).fetchone()[0])
                rows = conn.execute(f"""SELECT e.* FROM whale_events e WHERE e.network=? AND e.canonical=1
                    AND {eligible} AND (e.from_address=? OR e.to_address=?)
                    AND (e.timestamp IS NULL OR e.timestamp>=?) ORDER BY COALESCE(e.timestamp,0) DESC,e.event_id DESC LIMIT 50001""",
                    (network,address,address,cutoff)).fetchall()
                query_truncated=len(rows)>50000
                rows=rows[:50000]
                per_asset: dict[str, dict] = {}
                counterparties = set(); counterparty_stats: dict[str, dict] = {}
                unique_txids = set(); recent = {"24h": 0, "7d": 0}
                unknown_timestamp_events = 0
                now_ts = int(time.time())
                for row in rows:
                    if row["timestamp"] is None:
                        unknown_timestamp_events += 1
                        continue
                    asset_id = row["asset_id"] or row["asset"]
                    stat = per_asset.setdefault(asset_id, {"asset": row["asset"], "asset_id": asset_id,
                        "incoming": Decimal(0), "outgoing": Decimal(0), "events": 0,
                        "amount_unit_status": "KNOWN", "self_transfer_count": 0})
                    stat["events"] += 1
                    ts = row["timestamp"]
                    unique_txids.add(row["txid"])
                    is_self_transfer = row["from_address"] == address and row["to_address"] == address
                    if is_self_transfer:
                        stat["self_transfer_count"] += 1
                    else:
                        if row["to_address"] == address and row["from_address"]:
                            cp = row["from_address"]
                            counterparties.add(cp)
                            cp_stat = counterparty_stats.setdefault(cp, {"address": cp, "incoming_events": 0, "outgoing_events": 0, "txids": set()})
                            cp_stat["incoming_events"] += 1
                            cp_stat["txids"].add(row["txid"])
                        if row["from_address"] == address and row["to_address"]:
                            cp = row["to_address"]
                            counterparties.add(cp)
                            cp_stat = counterparty_stats.setdefault(cp, {"address": cp, "incoming_events": 0, "outgoing_events": 0, "txids": set()})
                            cp_stat["outgoing_events"] += 1
                            cp_stat["txids"].add(row["txid"])
                    if int(ts) >= now_ts - 86400: recent["24h"] += 1
                    if int(ts) >= now_ts - 7 * 86400: recent["7d"] += 1
                    if row["amount_unit_status"] != "KNOWN":
                        stat["amount_unit_status"] = row["amount_unit_status"]
                        continue
                    amount = _decimal(row["amount"], "stored amount")
                    if not is_self_transfer:
                        with localcontext() as ctx:
                            ctx.prec = 720
                            if row["to_address"] == address:
                                stat["incoming"] += amount
                            if row["from_address"] == address:
                                stat["outgoing"] += amount
                for stat in per_asset.values():
                    with localcontext() as ctx:
                        ctx.prec = 720
                        net_flow = stat["incoming"] - stat["outgoing"]
                        gross_flow = stat["incoming"] + stat["outgoing"]
                    stat["known_unit_incoming"] = str(stat["incoming"])
                    stat["known_unit_outgoing"] = str(stat["outgoing"])
                    stat["known_unit_net_observed_transfer_flow"] = str(net_flow)
                    if stat["amount_unit_status"] != "KNOWN":
                        stat["incoming"] = None
                        stat["outgoing"] = None
                        stat["net_observed_transfer_flow"] = None
                        stat["gross_observed_transfer_flow"] = None
                        stat["transfer_flow_bias"] = "UNKNOWN_UNITS"
                        stat["volume_completeness"] = "PARTIAL_UNKNOWN_UNITS"
                    else:
                        stat["incoming"] = str(stat["incoming"])
                        stat["outgoing"] = str(stat["outgoing"])
                        stat["net_observed_transfer_flow"] = str(net_flow)
                        stat["gross_observed_transfer_flow"] = str(gross_flow)
                        stat["transfer_flow_bias"] = "NET_INBOUND_TRANSFER" if net_flow > 0 else "NET_OUTBOUND_TRANSFER" if net_flow < 0 else "BALANCED_TRANSFER"
                        stat["volume_completeness"] = "KNOWN_UNITS"
                top_counterparties = []
                for cp in counterparty_stats.values():
                    top_counterparties.append({"address": cp["address"],
                        "incoming_events": cp["incoming_events"], "outgoing_events": cp["outgoing_events"],
                        "event_count": cp["incoming_events"] + cp["outgoing_events"],
                        "unique_transactions": len(cp["txids"])})
                top_counterparties.sort(key=lambda x: (x["event_count"], x["unique_transactions"]), reverse=True)
                profile = self.get_address(network,address)
                return {"network":network,"address":address,"profile":profile,"days":days,
                    "events_in_window":sum(x["events"] for x in per_asset.values()),
                    "unique_transactions":len(unique_txids),"unique_counterparties":len(counterparties),
                    "top_counterparties":top_counterparties[:20],
                    "unknown_timestamp_events":unknown_timestamp_events,"query_truncated":query_truncated,
                    "rows_returned":len(rows),"rows_matching":matching_rows,"query_row_limit":50000,
                    "recent_event_counts":recent,"recent_counts_scope_days":days,"assets":list(per_asset.values()),
                    "interpretation":"Net figures describe observed transfer direction only; they do not establish accumulation, buying, selling, beneficial ownership, or net market capital flow."}
            finally:
                conn.close()

    def exchange_flows(self, network: str, *, asset_id: Optional[str] = None, days: int = 30) -> dict:
        """Measure transfers to/from explicitly verified exchange-labelled addresses."""
        network = _network(network)
        _strict_int(days, "days", 1, 3650)
        if asset_id is not None and (not isinstance(asset_id, str) or not asset_id.strip() or len(asset_id) > 512):
            raise ValueError("asset_id must be non-empty text up to 512 characters or null")
        cutoff = int(time.time()) - days * 86400
        exchange_labels = {"exchange", "centralized_exchange", "centralised_exchange",
                           "exchange_wallet", "exchange_hot_wallet", "exchange_cold_wallet", "cex"}
        with self._lock:
            conn = self._connect()
            try:
                label_rows = conn.execute("SELECT address,label FROM whale_labels WHERE network=? AND verified=1 AND verification_method='TRUSTED_CALLBACK'", (network,)).fetchall()
                verified_exchange_addresses = {row["address"] for row in label_rows if str(row["label"]).strip().lower() in exchange_labels}
                eligible = _quarantine_eligible_sql("e")
                query = f"""SELECT e.* FROM whale_events e WHERE e.network=? AND e.canonical=1
                    AND {eligible} AND e.timestamp IS NOT NULL AND e.timestamp>=?"""
                params: list[Any] = [network, cutoff]
                if asset_id is not None:
                    query += " AND asset_id=?"
                    params.append(asset_id)
                query += " ORDER BY timestamp DESC LIMIT 100001"
                rows = conn.execute(query, params).fetchall()
                query_truncated = len(rows) > 100000
                rows = rows[:100000]
                grouped: dict[str, dict] = {}
                unknown_timestamp_events = conn.execute(f"""SELECT COUNT(*) FROM whale_events e
                    WHERE e.network=? AND e.canonical=1 AND {eligible} AND e.timestamp IS NULL""", (network,)).fetchone()[0]
                for row in rows:
                    key = row["asset_id"] or row["asset"]
                    stat = grouped.setdefault(key, {"asset": row["asset"], "asset_id": key,
                        "in_events": 0, "out_events": 0, "internal_events": 0,
                        "unclassified_events": 0, "unknown_unit_events": 0,
                        "inflow": Decimal(0), "outflow": Decimal(0)})
                    sender = row["from_address"]
                    recipient = row["to_address"]
                    sender_exchange = sender in verified_exchange_addresses if sender else False
                    recipient_exchange = recipient in verified_exchange_addresses if recipient else False
                    direction = "unclassified"
                    if sender_exchange and recipient_exchange:
                        direction = "internal"
                        stat["internal_events"] += 1
                    elif recipient_exchange:
                        direction = "in"
                        stat["in_events"] += 1
                    elif sender_exchange:
                        direction = "out"
                        stat["out_events"] += 1
                    else:
                        stat["unclassified_events"] += 1
                    if row["amount_unit_status"] != "KNOWN":
                        if direction in ("in", "out"):
                            stat["unknown_unit_events"] += 1
                        continue
                    amount = _decimal(row["amount"], "stored amount")
                    with localcontext() as ctx:
                        ctx.prec = 720
                        if direction == "in":
                            stat["inflow"] += amount
                        elif direction == "out":
                            stat["outflow"] += amount
                output = []
                for stat in grouped.values():
                    known_in = stat["inflow"]
                    known_out = stat["outflow"]
                    with localcontext() as ctx:
                        ctx.prec = 720
                        known_net = known_in - known_out
                    units_complete = stat["unknown_unit_events"] == 0
                    output.append({"asset": stat["asset"], "asset_id": stat["asset_id"],
                        "observed_inflow": str(known_in) if units_complete else None,
                        "observed_outflow": str(known_out) if units_complete else None,
                        "known_unit_inflow": str(known_in), "known_unit_outflow": str(known_out),
                        "net_observed_transfer_flow": str(known_net) if units_complete else None,
                        "inflow_events": stat["in_events"], "outflow_events": stat["out_events"],
                        "exchange_internal_events": stat["internal_events"],
                        "unclassified_events": stat["unclassified_events"],
                        "unknown_unit_events": stat["unknown_unit_events"],
                        "volume_completeness": "KNOWN_UNITS" if units_complete else "PARTIAL_UNKNOWN_UNITS"})
                output.sort(key=lambda x: x["asset_id"])
                return {"network": network, "days": days, "asset_filter": asset_id,
                    "verified_exchange_addresses": len(verified_exchange_addresses),
                    "events_analyzed": len(rows), "query_truncated": query_truncated, "query_row_limit":100000,
                    "unknown_timestamp_events_total_excluded": unknown_timestamp_events,
                    "assets": output,
                    "interpretation":"Only explicitly verified exchange labels are used. Values are observed transfers to/from labelled addresses, not proven deposits, withdrawals, exchange reserves, buying, selling, or net market capital flow."}
            finally:
                conn.close()

    def top_wallets(self, network: str, asset_id: str, *, days: int = 30, limit: int = 50) -> list[dict]:
        """Rank observed addresses for ONE asset identity; never compare unlike units."""
        network = _network(network)
        if not isinstance(asset_id, str) or not asset_id.strip() or len(asset_id) > 512:
            raise ValueError("asset_id must be non-empty text up to 512 characters")
        _strict_int(days, "days", 1, 3650); _strict_int(limit, "limit", 1, 1000)
        cutoff = int(time.time()) - days * 86400
        with self._lock:
            conn = self._connect()
            try:
                eligible = _quarantine_eligible_sql("e")
                unknown_count = conn.execute(f"""SELECT COUNT(*) FROM whale_events e WHERE e.network=? AND e.asset_id=?
                    AND e.canonical=1 AND {eligible} AND e.timestamp IS NOT NULL AND e.timestamp>=? AND e.amount_unit_status<>'KNOWN'""",
                    (network,asset_id,cutoff)).fetchone()[0]
                rows = conn.execute(f"""SELECT e.* FROM whale_events e WHERE e.network=? AND e.asset_id=? AND e.canonical=1
                    AND {eligible} AND e.timestamp IS NOT NULL AND e.timestamp>=? AND e.amount_unit_status='KNOWN'
                    ORDER BY e.timestamp DESC LIMIT 100001""", (network,asset_id,cutoff)).fetchall()
                query_truncated = len(rows) > 100000
                rows = rows[:100000]
                ranked = {}
                for row in rows:
                    endpoint_rows = (
                        [(row["from_address"], "self", row["to_address"])]
                        if row["from_address"] and row["from_address"] == row["to_address"]
                        else [(row["from_address"], "out", row["to_address"]),
                              (row["to_address"], "in", row["from_address"])]
                    )
                    for address, direction, counterparty in endpoint_rows:
                        if not address:
                            continue
                        item = ranked.setdefault(address, {"network":network,"address":address,"asset_id":asset_id,
                            "asset":row["asset"],"incoming":Decimal(0),"outgoing":Decimal(0),
                            "txids":set(),"counterparties":set(),"events":set(),"self_events":set()})
                        if direction == "self":
                            item["self_events"].add(row["event_id"])
                        else:
                            amount = _decimal(row["amount"], "stored amount")
                            with localcontext() as ctx:
                                ctx.prec = 720
                                item["outgoing" if direction == "out" else "incoming"] += amount
                            if counterparty and counterparty != address: item["counterparties"].add(counterparty)
                        item["txids"].add(row["txid"]); item["events"].add(row["event_id"])
                output = []
                for item in ranked.values():
                    with localcontext() as ctx:
                        ctx.prec = 720
                        gross = item["incoming"] + item["outgoing"]
                    output.append({"network":network,"address":item["address"],"asset_id":asset_id,
                        "asset":item["asset"],"incoming":str(item["incoming"]),"outgoing":str(item["outgoing"]),
                        "observed_gross_flow":str(gross),"unique_transactions":len(item["txids"]),
                        "event_count":len(item["events"]),"self_transfer_count":len(item["self_events"]),
                        "unique_counterparties":len(item["counterparties"]),
                        "excluded_unknown_unit_events":unknown_count,"query_truncated":query_truncated,"query_row_limit":100000,
                        "volume_completeness":"PARTIAL_UNKNOWN_UNITS" if unknown_count else "KNOWN_UNITS",
                        "ranking_basis":"observed gross transfer volume in this asset; not wallet balance or wealth"})
                output.sort(key=lambda x: (Decimal(x["observed_gross_flow"]),x["unique_transactions"]),reverse=True)
                return output[:limit]
            finally:
                conn.close()

    def add_label(self, network: str, address: str, label: str, *, entity: Optional[str] = None,
                  confidence: float = 0.5, evidence: str, source: str = "user", verified: bool = False) -> dict:
        """Store a label; verified claims require an application-owned verifier."""
        network = _network(network)
        address = normalize_address(network, address)
        if not address or not validate_address_shape(network, address, bitcoin_network=self.bitcoin_network):
            raise ValueError(f"invalid {network} address format/checksum/network")
        if not isinstance(label, str) or not label.strip() or len(label.strip()) > 128:
            raise ValueError("label must be non-empty text up to 128 characters")
        if entity is not None and (not isinstance(entity, str) or len(entity.strip()) > 256):
            raise ValueError("entity must be text up to 256 characters or null")
        if isinstance(confidence, bool) or not isinstance(confidence, (int,float)) or not math.isfinite(confidence) or not 0 <= confidence <= 1:
            raise ValueError("confidence must be between 0 and 1")
        if not isinstance(evidence, str) or not evidence.strip() or len(evidence) > 4000:
            raise ValueError("evidence is required and must be <= 4000 characters")
        if not isinstance(source, str) or not source.strip() or len(source) > 128:
            raise ValueError("source must be non-empty text up to 128 characters")
        if not isinstance(verified, bool):
            raise ValueError("verified must be bool")
        is_verified = False
        verification_method = "UNVERIFIED_USER_INPUT"
        if verified:
            verifier = getattr(self, "trusted_label_verifier", None)
            if verifier is None:
                raise ValueError("verified labels require WhaleConfig.trusted_label_verifier; caller-supplied verified=True is not proof")
            try:
                verdict = verifier(network, address, label.strip(), entity, evidence.strip(), source.strip())
            except Exception as exc:
                raise ValueError(f"trusted label verification failed: {exc}") from exc
            if verdict is not True:
                raise ValueError("trusted label verifier did not explicitly authorize this label")
            is_verified = True
            verification_method = "TRUSTED_CALLBACK"
        now = utc_now()
        with self._lock:
            conn = self._connect()
            try:
                conn.execute("BEGIN IMMEDIATE")
                conn.execute("INSERT OR IGNORE INTO whale_addresses(network,address,first_seen,last_seen,created_at) VALUES(?,?,?,?,?)",
                             (network,address,"","",now))
                conn.execute("""INSERT INTO whale_labels(network,address,label,entity,confidence,evidence,source,verified,verification_method,created_at,updated_at)
                    VALUES(?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(network,address,label,source) DO UPDATE SET
                    entity=excluded.entity,confidence=excluded.confidence,evidence=excluded.evidence,
                    verified=excluded.verified,verification_method=excluded.verification_method,updated_at=excluded.updated_at""",
                    (network,address,label.strip(),entity,float(confidence),evidence.strip(),source.strip(),int(is_verified),verification_method,now,now))
                labels = [r[0] for r in conn.execute("SELECT label FROM whale_labels WHERE network=? AND address=?", (network,address))]
                conn.execute("UPDATE whale_addresses SET labels_json=? WHERE network=? AND address=?", (_json(labels),network,address))
                conn.commit()
            except Exception:
                conn.rollback(); raise
            finally:
                conn.close()
        return {"network":network,"address":address,"label":label.strip(),"entity":entity,
                "confidence":float(confidence),"evidence":evidence.strip(),"source":source.strip(),
                "verified":is_verified,"verification_method":verification_method}

    def get_address(self, network: str, address: str) -> Optional[dict]:
        network = _network(network); address = normalize_address(network, address)
        with self._lock:
            conn = self._connect()
            try:
                row = conn.execute("SELECT * FROM whale_addresses WHERE network=? AND address=?", (network,address)).fetchone()
                if not row:
                    return None
                item = dict(row)
                item["label_details"] = [dict(r) for r in conn.execute(
                    "SELECT label,entity,confidence,evidence,source,verified,verification_method,created_at,updated_at FROM whale_labels WHERE network=? AND address=? ORDER BY label",
                    (network,address)).fetchall()]
                item["labels"] = [label["label"] for label in item["label_details"]]
                item["assets"] = [dict(r) for r in conn.execute(
                    "SELECT * FROM whale_address_asset_stats WHERE network=? AND address=? ORDER BY asset_id", (network,address)).fetchall()]
                for asset_stat in item["assets"]:
                    if asset_stat.get("amount_unit_status") != "KNOWN":
                        asset_stat["known_unit_total_in"] = asset_stat["total_in"]
                        asset_stat["known_unit_total_out"] = asset_stat["total_out"]
                        asset_stat["total_in"] = None
                        asset_stat["total_out"] = None
                watch = conn.execute("SELECT notes FROM whale_wallet_watchlist WHERE network=? AND address=?", (network,address)).fetchone()
                item["watchlisted"] = watch is not None
                item["watchlist_notes"] = watch["notes"] if watch else None
                item["attribution_confirmed"] = any(bool(label["verified"]) for label in item["label_details"])
                item["max_label_confidence"] = max((label["confidence"] for label in item["label_details"]), default=0.0)
                item["attribution_confidence_max"] = max((label["confidence"] for label in item["label_details"] if label["verified"]), default=0.0)
                # Aggregate totals across different tokens are dimensionally invalid.
                if len(item["assets"]) == 1 and item["assets"][0].get("amount_unit_status") == "KNOWN":
                    item["total_in"] = item["assets"][0]["total_in"]
                    item["total_out"] = item["assets"][0]["total_out"]
                else:
                    item["total_in"] = None
                    item["total_out"] = None
                monitor = conn.execute("SELECT * FROM whale_wallet_monitor_state WHERE network=? AND address=?", (network,address)).fetchone()
                item["monitoring"] = dict(monitor) if monitor else {"status": "NOT_CONFIGURED"}
                if monitor:
                    try: item["monitoring"]["cursor"] = json.loads(item["monitoring"].pop("cursor_json")) if item["monitoring"].get("cursor_json") else None
                    except Exception: item["monitoring"]["cursor"] = None
                # Return one coherent latest snapshot per provider, never a cross-provider
                # union. Include manifest-only rows for authoritative empty snapshots.
                item["balance_snapshots"] = []
                latest_manifests = conn.execute("""SELECT m.* FROM whale_wallet_balance_manifests m
                    JOIN (SELECT source,MAX(observed_at) observed_at FROM whale_wallet_balance_manifests
                          WHERE network=? AND address=? GROUP BY source) x
                      ON x.source=m.source AND x.observed_at=m.observed_at
                    WHERE m.network=? AND m.address=? ORDER BY m.source""",
                    (network,address,network,address)).fetchall()
                for manifest in latest_manifests:
                    balance_rows = conn.execute("""SELECT * FROM whale_wallet_balance_snapshots
                        WHERE network=? AND address=? AND source=? AND observed_at=? ORDER BY asset_id""",
                        (network,address,manifest["source"],manifest["observed_at"])).fetchall()
                    if balance_rows:
                        item["balance_snapshots"].extend(dict(r) for r in balance_rows)
                    else:
                        item["balance_snapshots"].append({"network":network,"address":address,
                            "asset_id":None,"amount":None,"unit":None,"observed_at":manifest["observed_at"],
                            "source":manifest["source"],"complete":manifest["complete"],
                            "status":manifest["status"],"snapshot_manifest":True,
                            "asset_count":manifest["asset_count"],"metadata_json":manifest["metadata_json"]})
                max_age = int(getattr(self, "wallet_balance_max_age_seconds", DEFAULT_MAX_BALANCE_AGE_SECONDS))
                now_epoch = int(time.time())
                for snapshot in item["balance_snapshots"]:
                    snapshot.update(_v19_freshness(snapshot, max_age))
                item.pop("labels_json", None)
                return item
            finally:
                conn.close()

    def get_alerts(self, limit: int = 100, *, include_inactive: bool = False) -> list[dict]:
        _strict_int(limit, "limit", 1, 10000)
        if not isinstance(include_inactive, bool):
            raise ValueError("include_inactive must be bool")
        with self._lock:
            conn = self._connect()
            try:
                where = "" if include_inactive else "WHERE status IN ('ACTIVE','REVIEW_REQUIRED')"
                results = [dict(r) for r in conn.execute(f"SELECT * FROM whale_alerts {where} ORDER BY created_at DESC LIMIT ?", (limit,)).fetchall()]
                for item in results:
                    item["confidence_kind"] = "THRESHOLD_MATCH_SCORE_NOT_PROBABILITY"
                return results
            finally:
                conn.close()

    def finish_run(self, run_id: str, status: str, seen: int, inserted: int, alerts: int, errors: list, health: dict):
        with self._lock:
            conn = self._connect()
            try:
                conn.execute("UPDATE whale_scan_runs SET finished_at=?,status=?,events_seen=?,events_inserted=?,alerts_created=?,errors_json=?,health_json=? WHERE run_id=?",
                             (utc_now(),status,seen,inserted,alerts,_json(errors),_json(health),run_id))
            finally:
                conn.close()

    def get_status(self) -> dict:
        with self._lock:
            conn = self._connect()
            try:
                eligible = _quarantine_eligible_sql("e")
                counts = {r["network"]:r["n"] for r in conn.execute(f"SELECT e.network,COUNT(*) n FROM whale_events e WHERE e.canonical=1 AND {eligible} GROUP BY e.network")}
                address_counts = {r["network"]:r["n"] for r in conn.execute("SELECT network,COUNT(*) n FROM whale_addresses GROUP BY network")}
                alert_counts = {r["status"]:r["n"] for r in conn.execute("SELECT status,COUNT(*) n FROM whale_alerts GROUP BY status")}
                return {"version":VERSION,"schema_version":self.SCHEMA_VERSION,"database":str(self.path),
                        "canonical_events":sum(counts.values()),"events_by_network":counts,
                        "tracked_addresses":sum(address_counts.values()),"addresses_by_network":address_counts,
                        "watchlist_count":conn.execute("SELECT COUNT(*) FROM whale_wallet_watchlist").fetchone()[0],
                        "wallet_monitor_states":{r["status"]:r["n"] for r in conn.execute("SELECT status,COUNT(*) n FROM whale_wallet_monitor_state GROUP BY status")},
                        "latest_balance_snapshots":conn.execute("SELECT COUNT(*) FROM whale_wallet_balance_snapshots").fetchone()[0],
                        "reorg_review_events":conn.execute("SELECT COUNT(*) FROM whale_events WHERE reorg_status='REVIEW_REQUIRED'").fetchone()[0],
                        "unknown_unit_events":conn.execute(f"SELECT COUNT(*) FROM whale_events e WHERE e.canonical=1 AND {_quarantine_eligible_sql('e')} AND e.amount_unit_status<>'KNOWN'").fetchone()[0],
                        "alerts":sum(alert_counts.values()),
                        "alerts_by_status":alert_counts,
                        "active_alerts":alert_counts.get("ACTIVE",0),
                        "review_required_alerts":alert_counts.get("REVIEW_REQUIRED",0)}
            finally:
                conn.close()

    def integrity_check(self) -> dict:
        """Read-only physical, schema, trigger, identity and aggregate audit."""
        required_trigger_fragments = {
            "trg_whale_identity_unique_insert": ("before insert on whale_events", "when exists(select 1 from whale_events e", "e.network is new.network", "e.block_hash is new.block_hash", "e.txid is new.txid", "e.event_index is new.event_index", "raise(abort"),
            "trg_whale_identity_unique_update": ("before update of network,block_hash,txid,event_index on whale_events", "when exists(select 1 from whale_events e", "e.network is new.network", "e.block_hash is new.block_hash", "e.txid is new.txid", "e.event_index is new.event_index", "raise(abort"),
            "trg_whale_block_hash_required_insert": ("before insert on whale_events", "when new.block_hash is null or length(trim(new.block_hash))=0", "raise(abort"),
            "trg_whale_block_hash_required_update": ("before update of block_hash on whale_events", "when new.block_hash is null or length(trim(new.block_hash))=0", "raise(abort"),
            "trg_whale_no_locked_canonical_insert": ("before insert on whale_events", "chain_reorg_locked", "coalesce(new.reorg_status,'canonical')<>'canonical'", "raise(abort"),
            "trg_whale_no_locked_canonical_update": ("before update of canonical,chain_reorg_locked,block_hash,reorg_status on whale_events", "chain_reorg_locked", "coalesce(new.reorg_status,'canonical')<>'canonical'", "raise(abort"),
            "trg_whale_review_alert_on_chain_invalidation": ("after update of canonical,chain_reorg_locked,block_hash,reorg_status on whale_events", "coalesce(new.reorg_status,'canonical')<>'canonical'", "begin update whale_alerts set status='review_required'", "where event_id=new.event_id", "and status='active'"),
        }
        required_columns = {
            "whales_schema_meta": {"key", "value"},
            "whale_events": {"event_id", "network", "asset", "asset_id", "txid", "event_index", "block_hash", "canonical", "chain_reorg_locked", "reorg_status", "from_address", "to_address", "amount", "amount_unit_status", "timestamp"},
            "whale_addresses": {"network", "address", "tx_count", "total_in", "total_out", "first_seen", "last_seen"},
            "whale_address_asset_stats": {"network", "address", "asset_id", "event_count", "tx_in_count", "tx_out_count", "total_in", "total_out", "first_seen", "last_seen", "amount_unit_status", "self_transfer_count"},
            "whale_address_tx_seen": {"network", "address", "txid"},
            "whale_address_asset_tx_seen": {"network", "address", "asset_id", "txid", "direction"},
            "whale_alerts": {"event_id", "status"},
            "whale_identity_quarantine": {"event_id", "reason", "detected_at"},
            "whale_identity_resolution_log": {"event_id", "decision", "operator", "evidence", "identity_verified", "resolution_seq"},
        }
        required_indexes = {"idx_whale_events_network_height", "idx_whale_events_from", "idx_whale_events_to",
                            "idx_whale_address_tx_seen", "idx_wallet_balance_snapshot_identity"}
        with self._lock:
            conn = self._connect()
            try:
                integrity = [row[0] for row in conn.execute("PRAGMA integrity_check").fetchall()]
                foreign = [dict(row) for row in conn.execute("PRAGMA foreign_key_check").fetchall()]
                schema_errors = []
                tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
                for table, expected in required_columns.items():
                    if table not in tables:
                        schema_errors.append("missing_table:" + table)
                        continue
                    missing = sorted(expected - self._columns(conn, table))
                    if missing:
                        schema_errors.append("missing_columns:%s:%s" % (table, ",".join(missing)))
                version_row = conn.execute("SELECT value FROM whales_schema_meta WHERE key='schema_version'").fetchone() if "whales_schema_meta" in tables else None
                stored_version = None
                if version_row is None:
                    schema_errors.append("missing_schema_version")
                else:
                    try:
                        stored_version = int(version_row[0])
                    except (TypeError, ValueError):
                        schema_errors.append("invalid_schema_version")
                    if stored_version is not None and stored_version != self.SCHEMA_VERSION:
                        schema_errors.append("schema_version_mismatch:%s!=%s" % (stored_version, self.SCHEMA_VERSION))
                index_names = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='index' AND sql IS NOT NULL")}
                missing_indexes = sorted(required_indexes - index_names)
                trigger_rows = {r[0]: (r[1] or "").lower() for r in conn.execute("SELECT name,sql FROM sqlite_master WHERE type='trigger'")}
                trigger_errors = []
                for name, fragments in required_trigger_fragments.items():
                    sql = trigger_rows.get(name)
                    if sql is None:
                        trigger_errors.append("missing:" + name)
                    elif any(fragment not in " ".join(sql.split()) for fragment in fragments):
                        trigger_errors.append("definition_mismatch:" + name)
                # Critical safety triggers are compared against their complete
                # normalized DDL. Fragment checks alone can be bypassed with
                # a no-op predicate such as `AND 0`.
                exact_trigger_sql = {
                    "trg_whale_identity_unique_insert": """CREATE TRIGGER trg_whale_identity_unique_insert BEFORE INSERT ON whale_events WHEN EXISTS(SELECT 1 FROM whale_events e WHERE e.network IS NEW.network AND e.block_hash IS NEW.block_hash AND e.txid IS NEW.txid AND e.event_index IS NEW.event_index AND e.event_id<>NEW.event_id) BEGIN SELECT RAISE(ABORT,'duplicate composite blockchain event identity'); END""",
                    "trg_whale_identity_unique_update": """CREATE TRIGGER trg_whale_identity_unique_update BEFORE UPDATE OF network,block_hash,txid,event_index ON whale_events WHEN EXISTS(SELECT 1 FROM whale_events e WHERE e.network IS NEW.network AND e.block_hash IS NEW.block_hash AND e.txid IS NEW.txid AND e.event_index IS NEW.event_index AND e.event_id<>OLD.event_id) BEGIN SELECT RAISE(ABORT,'duplicate composite blockchain event identity'); END""",
                    "trg_whale_block_hash_required_insert": """CREATE TRIGGER trg_whale_block_hash_required_insert BEFORE INSERT ON whale_events WHEN NEW.block_hash IS NULL OR length(trim(NEW.block_hash))=0 BEGIN SELECT RAISE(ABORT,'block_hash is required for whale events'); END""",
                    "trg_whale_block_hash_required_update": """CREATE TRIGGER trg_whale_block_hash_required_update BEFORE UPDATE OF block_hash ON whale_events WHEN NEW.block_hash IS NULL OR length(trim(NEW.block_hash))=0 BEGIN SELECT RAISE(ABORT,'block_hash is required for whale events'); END""",
                    "trg_whale_no_locked_canonical_insert": """CREATE TRIGGER trg_whale_no_locked_canonical_insert BEFORE INSERT ON whale_events WHEN NEW.canonical=1 AND (COALESCE(NEW.chain_reorg_locked,0)=1 OR COALESCE(NEW.reorg_status,'CANONICAL')<>'CANONICAL' OR NEW.block_hash IS NULL OR length(trim(NEW.block_hash))=0) BEGIN SELECT RAISE(ABORT,'chain-invalid or unresolved event cannot be canonical'); END""",
                    "trg_whale_no_locked_canonical_update": """CREATE TRIGGER trg_whale_no_locked_canonical_update BEFORE UPDATE OF canonical,chain_reorg_locked,block_hash,reorg_status ON whale_events WHEN NEW.canonical=1 AND (COALESCE(NEW.chain_reorg_locked,0)=1 OR COALESCE(NEW.reorg_status,'CANONICAL')<>'CANONICAL' OR NEW.block_hash IS NULL OR length(trim(NEW.block_hash))=0) BEGIN SELECT RAISE(ABORT,'chain-invalid or unresolved event cannot be canonical'); END""",
                    "trg_whale_review_alert_on_chain_invalidation": """CREATE TRIGGER trg_whale_review_alert_on_chain_invalidation AFTER UPDATE OF canonical,chain_reorg_locked,block_hash,reorg_status ON whale_events WHEN NEW.canonical<>1 OR COALESCE(NEW.chain_reorg_locked,0)=1 OR COALESCE(NEW.reorg_status,'CANONICAL')<>'CANONICAL' OR NEW.block_hash IS NULL OR length(trim(NEW.block_hash))=0 BEGIN UPDATE whale_alerts SET status='REVIEW_REQUIRED',revoked_at=NULL WHERE event_id=NEW.event_id AND status='ACTIVE'; END""",
                }
                normalize_sql = lambda value: " ".join(value.lower().split())
                for name, expected_sql in exact_trigger_sql.items():
                    actual_sql = trigger_rows.get(name)
                    if actual_sql is not None and normalize_sql(actual_sql) != normalize_sql(expected_sql):
                        marker = "definition_mismatch_exact:" + name
                        if marker not in trigger_errors:
                            trigger_errors.append(marker)
                # Do not run dependent SQL against a partially missing schema.
                # Return a structured audit failure instead of raising OperationalError.
                if schema_errors:
                    return {"status":"ERROR", "integrity_messages":integrity,
                            "foreign_key_violations":foreign, "schema_errors":schema_errors,
                            "missing_required_indexes":missing_indexes, "trigger_errors":trigger_errors,
                            "logical_checks":{}, "database":str(self.path),
                            "diagnostic_incomplete":True}
                checks = {}
                checks["invalid_canonical_identity"] = int(conn.execute("""SELECT COUNT(*) FROM whale_events
                    WHERE canonical=1 AND (chain_reorg_locked=1 OR block_hash IS NULL OR TRIM(block_hash)=''
                      OR COALESCE(reorg_status,'CANONICAL')<>'CANONICAL')""").fetchone()[0])
                checks["active_alert_on_invalid_event"] = int(conn.execute("""SELECT COUNT(*) FROM whale_alerts a
                    JOIN whale_events e ON e.event_id=a.event_id
                    WHERE a.status='ACTIVE' AND (e.canonical<>1 OR e.chain_reorg_locked=1
                      OR COALESCE(e.reorg_status,'CANONICAL')<>'CANONICAL'
                      OR e.block_hash IS NULL OR TRIM(e.block_hash)='')""").fetchone()[0])
                checks["orphaned_but_canonical"] = int(conn.execute("""SELECT COUNT(*) FROM whale_events
                    WHERE canonical=1 AND COALESCE(reorg_status,'CANONICAL')<>'CANONICAL'""").fetchone()[0])
                checks["quarantine_missing_event"] = int(conn.execute("""SELECT COUNT(*) FROM whale_identity_quarantine q
                    LEFT JOIN whale_events e ON e.event_id=q.event_id WHERE e.event_id IS NULL""").fetchone()[0])
                eligible = _quarantine_eligible_sql("e")
                # Exact bidirectional set comparison catches same-count substitutions.
                checks["address_tx_membership_mismatch"] = int(conn.execute(f"""WITH expected AS (
                    SELECT e.network,e.from_address address,e.txid FROM whale_events e WHERE e.from_address IS NOT NULL AND {eligible}
                    UNION SELECT e.network,e.to_address address,e.txid FROM whale_events e WHERE e.to_address IS NOT NULL AND {eligible}),
                    actual AS (SELECT network,address,txid FROM whale_address_tx_seen)
                    SELECT (SELECT COUNT(*) FROM (SELECT * FROM expected EXCEPT SELECT * FROM actual)) +
                           (SELECT COUNT(*) FROM (SELECT * FROM actual EXCEPT SELECT * FROM expected))""").fetchone()[0])
                expected_asset_sql = f"""SELECT e.network,e.from_address address,COALESCE(NULLIF(e.asset_id,''),e.asset) asset_id,e.txid,'out' direction FROM whale_events e
                    WHERE e.from_address IS NOT NULL AND (e.to_address IS NULL OR e.to_address<>e.from_address) AND {eligible}
                    UNION SELECT e.network,e.to_address address,COALESCE(NULLIF(e.asset_id,''),e.asset) asset_id,e.txid,'in' direction FROM whale_events e
                    WHERE e.to_address IS NOT NULL AND (e.from_address IS NULL OR e.from_address<>e.to_address) AND {eligible}"""
                checks["address_asset_tx_membership_mismatch"] = int(conn.execute(f"""WITH expected AS ({expected_asset_sql}),
                    actual AS (SELECT network,address,asset_id,txid,direction FROM whale_address_asset_tx_seen)
                    SELECT (SELECT COUNT(*) FROM (SELECT * FROM expected EXCEPT SELECT * FROM actual)) +
                           (SELECT COUNT(*) FROM (SELECT * FROM actual EXCEPT SELECT * FROM expected))""").fetchone()[0])
                # Stream exact aggregate expectations through SQLite instead of
                # materializing the full event history and millions of Python sets.
                class _AuditDecimalSum:
                    def __init__(self):
                        self.total = Decimal(0)
                    def step(self, value):
                        if value is None:
                            return
                        amount = _decimal(value, "audit amount")
                        with localcontext() as ctx:
                            ctx.prec = 720
                            self.total += amount
                    def finalize(self):
                        return str(self.total)

                def _audit_event_time(timestamp, first_ingested):
                    if timestamp is not None:
                        try:
                            return datetime.fromtimestamp(int(timestamp), timezone.utc).isoformat(timespec="seconds")
                        except (ValueError, TypeError, OverflowError, OSError):
                            pass
                    return first_ingested or ""

                conn.create_aggregate("whale_audit_decimal_sum", 1, _AuditDecimalSum)
                conn.create_function("whale_audit_event_time", 2, _audit_event_time)
                endpoint_cte = f"""WITH endpoints AS (
                    SELECT e.network,e.from_address AS address,
                        COALESCE(NULLIF(e.asset_id,''),e.asset) AS asset_id,e.event_id,e.txid,
                        e.asset,e.token_contract,e.amount,e.amount_unit_status,
                        whale_audit_event_time(e.timestamp,e.first_ingested) AS event_time,
                        'out' AS direction
                    FROM whale_events e WHERE e.from_address IS NOT NULL
                      AND (e.to_address IS NULL OR e.to_address<>e.from_address) AND {eligible}
                    UNION ALL
                    SELECT e.network,e.to_address AS address,
                        COALESCE(NULLIF(e.asset_id,''),e.asset) AS asset_id,e.event_id,e.txid,
                        e.asset,e.token_contract,e.amount,e.amount_unit_status,
                        whale_audit_event_time(e.timestamp,e.first_ingested) AS event_time,
                        'in' AS direction
                    FROM whale_events e WHERE e.to_address IS NOT NULL
                      AND (e.from_address IS NULL OR e.from_address<>e.to_address) AND {eligible}
                    UNION ALL
                    SELECT e.network,e.from_address AS address,
                        COALESCE(NULLIF(e.asset_id,''),e.asset) AS asset_id,e.event_id,e.txid,
                        e.asset,e.token_contract,e.amount,e.amount_unit_status,
                        whale_audit_event_time(e.timestamp,e.first_ingested) AS event_time,
                        'self' AS direction
                    FROM whale_events e WHERE e.from_address IS NOT NULL
                      AND e.to_address=e.from_address AND {eligible}
                )"""
                expected_stats_core_sql = """SELECT network,address,asset_id,
                    MAX(asset) AS asset,MAX(token_contract) AS token_contract,
                    COUNT(*) AS event_count,
                    COUNT(DISTINCT CASE WHEN direction='in' THEN txid END) AS tx_in_count,
                    COUNT(DISTINCT CASE WHEN direction='out' THEN txid END) AS tx_out_count,
                    whale_audit_decimal_sum(CASE WHEN direction='in' AND amount_unit_status='KNOWN' THEN amount ELSE '0' END) AS total_in,
                    whale_audit_decimal_sum(CASE WHEN direction='out' AND amount_unit_status='KNOWN' THEN amount ELSE '0' END) AS total_out,
                    MIN(event_time) AS first_seen,MAX(event_time) AS last_seen,
                    COALESCE(MAX(CASE WHEN amount_unit_status<>'KNOWN' THEN amount_unit_status END),'KNOWN') AS amount_unit_status,
                    SUM(CASE WHEN direction='self' THEN 1 ELSE 0 END) AS self_transfer_count
                    FROM endpoints GROUP BY network,address,asset_id"""
                expected_stats_sql = endpoint_cte + " " + expected_stats_core_sql + " ORDER BY network,address,asset_id"
                expected_stats = conn.execute(expected_stats_sql)
                actual_stats = conn.execute("""SELECT network,address,asset_id,asset,token_contract,
                    event_count,tx_in_count,tx_out_count,total_in,total_out,first_seen,last_seen,
                    amount_unit_status,self_transfer_count
                    FROM whale_address_asset_stats ORDER BY network,address,asset_id""")
                stats_mismatch = 0
                exp_row, act_row = expected_stats.fetchone(), actual_stats.fetchone()
                while exp_row is not None or act_row is not None:
                    exp_key = tuple(exp_row[k] for k in ("network","address","asset_id")) if exp_row is not None else None
                    act_key = tuple(act_row[k] for k in ("network","address","asset_id")) if act_row is not None else None
                    if exp_row is None or (act_row is not None and act_key < exp_key):
                        stats_mismatch += 1
                        act_row = actual_stats.fetchone()
                        continue
                    if act_row is None or exp_key < act_key:
                        stats_mismatch += 1
                        exp_row = expected_stats.fetchone()
                        continue
                    wanted = tuple(exp_row[k] for k in ("asset","token_contract","event_count","tx_in_count","tx_out_count",
                        "total_in","total_out","first_seen","last_seen","amount_unit_status","self_transfer_count"))
                    got = tuple(act_row[k] for k in ("asset","token_contract","event_count","tx_in_count","tx_out_count",
                        "total_in","total_out","first_seen","last_seen","amount_unit_status","self_transfer_count"))
                    if wanted != got:
                        stats_mismatch += 1
                    exp_row, act_row = expected_stats.fetchone(), actual_stats.fetchone()
                checks["asset_stats_mismatch"] = stats_mismatch

                expected_addresses_sql = endpoint_cte + """,
                    expected_assets AS (
                        SELECT network,address,COUNT(*) AS asset_count,
                            whale_audit_decimal_sum(total_in) AS sum_in,
                            whale_audit_decimal_sum(total_out) AS sum_out
                        FROM (""" + expected_stats_core_sql + """)
                        GROUP BY network,address
                    )
                    SELECT e.network,e.address,COUNT(DISTINCT e.txid) AS tx_count,
                        MIN(e.event_time) AS first_seen,MAX(e.event_time) AS last_seen,
                        CASE WHEN a.asset_count=1 THEN COALESCE(a.sum_in,'0') ELSE '0' END AS total_in,
                        CASE WHEN a.asset_count=1 THEN COALESCE(a.sum_out,'0') ELSE '0' END AS total_out
                    FROM endpoints e LEFT JOIN expected_assets a
                      ON a.network=e.network AND a.address=e.address
                    GROUP BY e.network,e.address,a.asset_count,a.sum_in,a.sum_out
                    ORDER BY e.network,e.address"""
                expected_addresses = conn.execute(expected_addresses_sql)
                actual_addresses = conn.execute("""SELECT network,address,tx_count,first_seen,last_seen,total_in,total_out
                    FROM whale_addresses ORDER BY network,address""")
                address_mismatch = 0
                exp_row, act_row = expected_addresses.fetchone(), actual_addresses.fetchone()
                while exp_row is not None or act_row is not None:
                    exp_key = (exp_row["network"],exp_row["address"]) if exp_row is not None else None
                    act_key = (act_row["network"],act_row["address"]) if act_row is not None else None
                    if exp_row is None or (act_row is not None and act_key < exp_key):
                        if (int(act_row["tx_count"]) != 0 or act_row["first_seen"] or act_row["last_seen"]
                                or act_row["total_in"] != "0" or act_row["total_out"] != "0"):
                            address_mismatch += 1
                        act_row = actual_addresses.fetchone()
                        continue
                    if act_row is None or exp_key < act_key:
                        address_mismatch += 1
                        exp_row = expected_addresses.fetchone()
                        continue
                    wanted = tuple(exp_row[k] for k in ("tx_count","first_seen","last_seen","total_in","total_out"))
                    got = tuple(act_row[k] for k in ("tx_count","first_seen","last_seen","total_in","total_out"))
                    if wanted != got:
                        address_mismatch += 1
                    exp_row, act_row = expected_addresses.fetchone(), actual_addresses.fetchone()
                checks["address_profile_mismatch"] = address_mismatch
                logical_errors={k:v for k,v in checks.items() if v}
                ok=(integrity==["ok"] and not foreign and not schema_errors and not missing_indexes and not trigger_errors and not logical_errors)
                return {"status":"OK" if ok else "ERROR","integrity_messages":integrity,
                        "foreign_key_violations":foreign,"schema_errors":schema_errors,
                        "missing_required_indexes":missing_indexes,"trigger_errors":trigger_errors,
                        "logical_checks":checks,"database":str(self.path)}
            except Exception as exc:
                # Corrupt values or unexpected schema damage must become an audit
                # finding, never an uncaught exception from the diagnostic API.
                return {"status":"ERROR", "integrity_messages":integrity if "integrity" in locals() else [],
                        "foreign_key_violations":foreign if "foreign" in locals() else [],
                        "schema_errors":schema_errors if "schema_errors" in locals() else [],
                        "missing_required_indexes":missing_indexes if "missing_indexes" in locals() else [],
                        "trigger_errors":trigger_errors if "trigger_errors" in locals() else [],
                        "logical_checks":checks if "checks" in locals() else {},
                        "diagnostic_incomplete":True,
                        "audit_exception":"%s: %s" % (type(exc).__name__, str(exc)[:500]),
                        "database":str(self.path)}
            finally:
                conn.close()

    def close(self):
        return None


class WhaleTracker:
    def __init__(self, config: Optional[WhaleConfig] = None, blockchain_api: Any = None):
        self.config = config or WhaleConfig()
        self.db = WhaleDatabase(self.config.db_path, bitcoin_network=self.config.bitcoin_network)
        self.db.trusted_label_verifier = self.config.trusted_label_verifier
        self.db.wallet_balance_max_age_seconds = self.config.wallet_balance_max_age_seconds
        self.blockchain_api = blockchain_api
        self._lock = threading.RLock()

    def _api(self):
        if self.blockchain_api is not None:
            return self.blockchain_api
        errors = []
        required_api = (
            "get_blockchain_events",
            "get_blockchain_network_health",
            "get_blockchain_capabilities",
            "get_blockchain_history_metadata",
        )
        for module_name in ("BLOCKCHAIN", "blockchain"):
            try:
                candidate = importlib.import_module(module_name)
                missing = [name for name in required_api
                           if not callable(getattr(candidate, name, None))]
                if not missing:
                    self.blockchain_api = candidate
                    return self.blockchain_api
                errors.append(f"{module_name}: missing " + ", ".join(missing))
            except Exception as exc:
                errors.append(f"{module_name}: {exc}")
        raise WhaleSourceError("BLOCKCHAIN.PY could not be imported; place it on PYTHONPATH. " + " | ".join(errors))

    def _price(self, network: str, asset: str, event: Mapping[str, Any], cache: dict) -> Optional[tuple[Decimal, int]]:
        """Return event-time valuation; token prices must be contract-aware."""
        provider = self.config.price_provider
        if provider is None:
            return None
        event_ts = event.get("timestamp")
        if isinstance(event_ts, bool) or not isinstance(event_ts, (int, float)) or not math.isfinite(float(event_ts)):
            return None
        event_ts = int(event_ts)
        try:
            _asset_id, token_contract = _token_identity(event)
        except Exception:
            return None
        is_token = bool(token_contract)
        historical = (getattr(provider, "get_historical_token_price", None) if is_token
                      else getattr(provider, "get_historical_price", None))
        current_token = getattr(provider, "get_token_price", None) if is_token else None
        current_callable = callable(provider) and not is_token
        if is_token and not callable(historical) and not callable(current_token):
            # A symbol-only provider must never price an arbitrary contract token.
            return None
        now = int(time.time())
        if callable(historical):
            key = (network, asset, token_contract, event_ts, "historical")
            if key in cache:
                return cache[key]
            try:
                result = historical(network, asset, token_contract, event_ts) if is_token else historical(network, asset, event_ts)
            except Exception as exc:
                LOG.debug("Historical price unavailable for %s/%s: %s", network, asset, exc)
                cache[key] = None
                return None
            try:
                if isinstance(result, Mapping):
                    value = _decimal(result.get("price"), "price", allow_zero=False)
                    ts = result.get("timestamp")
                elif isinstance(result, (tuple, list)) and len(result) >= 2:
                    value = _decimal(result[0], "price", allow_zero=False); ts = result[1]
                else:
                    cache[key] = None; return None
                if isinstance(ts, bool) or not isinstance(ts, (int, float)) or not math.isfinite(float(ts)):
                    cache[key] = None; return None
                ts = int(ts)
                if ts > now + 30 or abs(ts - event_ts) > self.config.historical_price_max_delta_seconds:
                    cache[key] = None; return None
                cache[key] = (value, ts)
                return cache[key]
            except Exception as exc:
                LOG.debug("Invalid historical price for %s/%s: %s", network, asset, exc)
                cache[key] = None
                return None

        # Current quotes are restricted to near-real-time events and validated
        # against each event timestamp, even when the quote is cached.
        if abs(now - event_ts) > self.config.current_price_max_event_age_seconds:
            return None
        key = (network, asset, token_contract, "current")
        if key not in cache:
            try:
                if is_token:
                    result = current_token(network, asset, token_contract)
                elif current_callable:
                    result = provider(network, asset)
                else:
                    cache[key] = None
                    return None
                if isinstance(result, Mapping):
                    value = _decimal(result.get("price"), "price", allow_zero=False)
                    ts = result.get("timestamp")
                elif isinstance(result, (tuple, list)) and len(result) >= 2:
                    value = _decimal(result[0], "price", allow_zero=False); ts = result[1]
                else:
                    cache[key] = None
                    return None
                if isinstance(ts, bool) or not isinstance(ts, (int, float)) or not math.isfinite(float(ts)):
                    cache[key] = None
                    return None
                ts = int(ts)
                if ts > now + 30 or now - ts > self.config.stale_price_seconds:
                    cache[key] = None
                    return None
                cache[key] = (value, ts)
            except Exception as exc:
                LOG.debug("Price unavailable for %s/%s: %s", network, asset, exc)
                cache[key] = None
                return None
        quote = cache[key]
        if quote is None or abs(quote[1] - event_ts) > self.config.stale_price_seconds:
            return None
        return quote

    def scan(self, networks: Optional[Iterable[str]] = None,
             progress_callback: Optional[Callable[[dict],None]] = None,
             *, native_threshold_overrides: Optional[Mapping[str, Decimal]] = None) -> dict:
        with self._lock:
            requested_networks = NETWORKS if networks is None else ((networks,) if isinstance(networks, str) else networks)
            selected = tuple(dict.fromkeys(_network(n) for n in requested_networks))
            if not selected:
                raise WhaleConfigurationError("at least one network must be selected")
            api = self._api()
            get_events = getattr(api,"get_blockchain_events",None)
            get_health = getattr(api,"get_blockchain_network_health",None)
            get_caps = getattr(api,"get_blockchain_capabilities",None)
            get_history = getattr(api,"get_blockchain_history_metadata",None)
            if not callable(get_events):
                raise WhaleSourceError("BLOCKCHAIN API lacks get_blockchain_events")
            health = _safe_dict(get_health()) if callable(get_health) else {}
            capabilities = _safe_dict(get_caps()) if callable(get_caps) else {}
            capability_networks = _safe_dict(capabilities.get("networks"))
            errors = []; errors_omitted = 0
            seen = inserted = alerts = 0; networks_result = {}; price_cache = {}
            started = utc_now()
            thresholds = dict(DEFAULT_NATIVE_THRESHOLDS)
            thresholds.update(self.config.native_thresholds or {})
            try:
                if native_threshold_overrides is not None:
                    if not isinstance(native_threshold_overrides, Mapping):
                        raise WhaleConfigurationError("native_threshold_overrides must be a mapping")
                    for key, value in native_threshold_overrides.items():
                        raw_key = str(key).strip()
                        if ":" in raw_key:
                            threshold_network, threshold_asset = raw_key.split(":", 1)
                            threshold_network = threshold_network.upper()
                            if threshold_network != "*":
                                threshold_network = _network(threshold_network)
                                threshold_asset = _asset_label(threshold_network, threshold_asset)
                            else:
                                threshold_asset = threshold_asset.upper()
                        else:
                            threshold_network, threshold_asset = "*", raw_key.upper()
                        if not threshold_asset or len(threshold_asset) > 256:
                            raise WhaleConfigurationError(f"invalid threshold asset in {key}")
                        thresholds[f"{threshold_network}:{threshold_asset}"] = _decimal(value, f"native_threshold_overrides[{key}]", allow_zero=False)

            except (TypeError, ValueError) as exc:
                if isinstance(exc, WhaleConfigurationError):
                    raise
                raise WhaleConfigurationError(str(exc)) from exc

            run_id = self.db.begin_run(selected)
            self.db._price_provider_marker = self.config.price_provider

            def record_error(message):
                nonlocal errors_omitted
                if len(errors) < MAX_REPORTED_ERRORS:
                    errors.append(str(message)[:2000])
                else:
                    errors_omitted += 1

            def progress(stage, **kwargs):
                if progress_callback:
                    try:
                        progress_callback({"time":utc_now(),"stage":stage,**kwargs})
                    except Exception:
                        LOG.exception("Progress callback failed")

            progress("SCAN_STARTED",networks=list(selected))
            for network in selected:
                source_network = _blockchain_network_name(network)
                h = _safe_dict(health.get(network) or health.get(source_network))
                hstatus = str(h.get("status") or "UNKNOWN").upper()
                history_meta = {}
                try:
                    if callable(get_history):
                        history_meta = _safe_dict(get_history(source_network))
                    cursor_meta = _safe_dict(history_meta.get("cursor"))
                    coverage = str(history_meta.get("coverage") or cursor_meta.get("coverage") or h.get("coverage") or "UNKNOWN").upper()
                except Exception as exc:
                    coverage = str(h.get("coverage") or "UNKNOWN").upper()
                    record_error(f"{network} history metadata unavailable: {exc}")
                cap = _safe_dict(capability_networks.get(network) or capability_networks.get(source_network))
                enabled = cap.get("enabled", True)
                if enabled is False:
                    networks_result[network] = {"status":"DISABLED","source_health":hstatus,"coverage":coverage,"capabilities":cap}
                    continue
                try:
                    events = get_events(network=source_network,limit=self.config.event_limit,finalized_only=self.config.finalized_only)
                    if not isinstance(events,list):
                        raise WhaleSourceError(f"{network}: event API did not return a list")
                    net_seen = net_inserted = net_alerts = rejected = 0
                    batch_items = []
                    for event in events:
                        net_seen += 1; seen += 1
                        try:
                            if not isinstance(event,Mapping):
                                raise ValueError("event is not an object")
                            event_network = _network(event.get("network"))
                            if event_network != network:
                                raise ValueError("event network does not match requested network")
                            _event_key(event)  # validate stable identity before any price lookup
                            asset = _asset_label(network, event.get("asset"))
                            price = self._price(network,asset,event,price_cache)
                            batch_items.append((event,price))
                        except Exception as exc:
                            rejected += 1
                            record_error(f"{network} event rejected: {exc}")
                    batch_results = self.db.ingest_events_batch(batch_items,"VALIDATED_EVENT_FACTS",
                        usd_threshold=self.config.usd_threshold,native_thresholds=thresholds,
                        alert_native_without_price=self.config.alert_on_native_threshold_without_price)
                    for new_event, alert, event_error in batch_results:
                        if event_error is not None:
                            rejected += 1
                            record_error(f"{network} event rejected: {event_error}")
                            continue
                        if new_event:
                            net_inserted += 1; inserted += 1
                        if alert and alert.get("_created"):
                            net_alerts += 1; alerts += 1
                    # BLOCKCHAIN v26.9 exposes a bounded newest-first list, not a
                    # cursor-complete snapshot. Therefore absence is NEVER used as
                    # evidence of reorg. Conflicting block hashes at an observed
                    # height are handled transactionally during event ingestion.
                    if len(events) >= self.config.event_limit:
                        coverage = "TRUNCATED_AT_EVENT_LIMIT"
                    reconcile = {"complete": False, "revoked_events": 0,
                                 "reason": "bounded_api_has_no_authoritative_snapshot_or_tombstone_feed"}
                    source_quality = "VALIDATED_EVENT_FACTS" if not rejected else "PARTIAL_VALIDATION"
                    coverage_partial = (coverage.startswith("PARTIAL") or coverage.startswith("TRUNCATED")
                                        or coverage in {"UNKNOWN", "INCOMPLETE", "STALE"})
                    net_status = "AVAILABLE" if (not rejected and not coverage_partial
                        and len(events) < self.config.event_limit
                        and hstatus in ("AVAILABLE", "OK", "CAUGHT_UP")) else "PARTIAL"
                    networks_result[network] = {"status":net_status,"source_health":hstatus,"coverage":coverage,
                        "source_quality":source_quality,"events_seen":net_seen,"events_inserted":net_inserted,
                        "alerts_created":net_alerts,"rejected_events":rejected,"snapshot_reconciliation":reconcile,
                        "capabilities":cap}
                except Exception as exc:
                    record_error(f"{network}: {exc}")
                    networks_result[network] = {"status":"UNAVAILABLE","source_health":hstatus,"coverage":coverage,"error":str(exc),"capabilities":cap}
                progress("NETWORK_COMPLETED",network=network,**networks_result[network])
            wallet_monitor_result = {"status": "NOT_CONFIGURED", "polled": 0, "events_seen": 0,
                                     "events_ingested": 0, "errors": []}
            if self.config.wallet_event_provider is not None:
                try:
                    wallet_monitor_result = self.scan_watchlist(force=False, networks=selected)
                    if wallet_monitor_result.get("status") not in ("AVAILABLE", "IDLE"):
                        record_error("wallet watchlist monitor reported partial/unavailable status")
                except Exception as exc:
                    wallet_monitor_result = {"status": "UNAVAILABLE", "error": str(exc), "polled": 0,
                                             "events_seen": 0, "events_ingested": 0, "errors": [str(exc)]}
                    record_error(f"wallet monitor: {exc}")
            # scan_watchlist() already runs the balance monitor once and returns its
            # result. Do not poll the same providers a second time in this cycle.
            if self.config.wallet_event_provider is None and self.config.wallet_balance_provider is not None:
                try:
                    wallet_monitor_result["balance_monitor"] = self.scan_watchlist_balances(networks=selected)
                    if wallet_monitor_result["balance_monitor"].get("status") in ("PARTIAL", "UNAVAILABLE", "ERROR"):
                        record_error("wallet balance provider reported partial/unavailable status")
                except Exception as exc:
                    wallet_monitor_result["balance_monitor"] = {"status":"UNAVAILABLE","error":str(exc)}
                    record_error(f"wallet balance monitor: {exc}")
            statuses = [x.get("status") for x in networks_result.values()]
            monitor_statuses = [wallet_monitor_result.get("status")]
            if isinstance(wallet_monitor_result.get("balance_monitor"), Mapping):
                monitor_statuses.append(wallet_monitor_result["balance_monitor"].get("status"))
            monitor_bad = any(x in ("PARTIAL", "UNAVAILABLE", "ERROR", "CURSOR_STALLED", "CURSOR_UNAVAILABLE") for x in monitor_statuses)
            status = "UNAVAILABLE" if not statuses or all(s in ("UNAVAILABLE","DISABLED") for s in statuses) else \
                     "PARTIAL" if errors or monitor_bad or any(s != "AVAILABLE" for s in statuses) else "AVAILABLE"
            self.db.finish_run(run_id,status,seen,inserted,alerts,errors,health)
            result = {"network":"MULTI_CHAIN","collector_version":VERSION,"data_status":status,"run_id":run_id,
                "started_at":started,"finished_at":utc_now(),"networks":networks_result,
                "events_seen":seen,"events_inserted":inserted,"alerts_created":alerts,
                "alerts":self.db.get_alerts(self.config.max_alerts),"errors":errors,"errors_omitted":errors_omitted,
                "blockchain_health":health,"blockchain_capabilities":capabilities,"wallet_monitor":wallet_monitor_result,
                "database_status":self.db.get_status(),
                "limitations":[
                    "WHALES consumes events already collected and persisted by BLOCKCHAIN.PY; it does not independently scan chain history.",
                    "BLOCKCHAIN event API is bounded (maximum 100000 rows); a capped result is treated as truncated and is never used to revoke missing events.",
                    "Wallet discovery is limited to addresses present in BLOCKCHAIN's collected event history and the addresses explicitly added to the watchlist; BLOCKCHAIN v26.9 has no address-specific history query in its public API.",
                    "WHALES never revokes an event merely because it is absent from BLOCKCHAIN's bounded event list; it only revokes same-height conflicting block events when a replacement canonical event is actually observed.",
                    "If a replacement block contains no transfer event, the event-only public API cannot expose that block-hash conflict; full descendant reorg reconciliation requires a BLOCKCHAIN tombstone/reorg feed that v26.9 does not publicly expose.",
                    "When finalized_only is enabled, only finalized events returned by the source are ingested; same-height conflicts among those ingested events are still reconciled conservatively.",
                    "Tracked values are observed transfer aggregates by asset/token identity, not verified current wallet balances.",
                    "Token events flagged with unknown decimals are stored as raw atomic units and excluded from threshold alerts and volume rankings until units are known.",
                    "Address co-occurrence does not prove common ownership; no automatic cross-chain identity clustering is performed.",
                    "Large transfers do not prove buying, selling, exchange deposit, withdrawal, or net capital flow.",
                    "USD valuation is omitted unless a caller supplies a historical-price provider, or a fresh current-price provider for near-real-time events only.",
                    "Every observed endpoint address is tracked; this is not a global discovery of every wallet on any chain.",
                    "Address-specific watchlist polling requires an explicitly injected wallet_event_provider implementing the documented get_wallet_events protocol; without it, watchlist entries are stored but not independently polled.",
                    "Balance snapshots are accepted only from an explicitly injected wallet_balance_provider and are reported as provider observations, never reconstructed as complete balances from partial transfer history.",
                    "Exchange-flow analysis uses only operator-asserted verified exchange labels; these labels are not independently authenticated and unknown addresses are not guessed to be exchanges.",
                    "Attribution is confirmed only when a label is explicitly marked verified; labels alone are not proof of ownership.",
                    "Alert confidence is a deterministic threshold-match score, not a statistical probability."
                ]}
            progress("SCAN_COMPLETED",data_status=status,events_seen=seen,events_inserted=inserted,alerts_created=alerts)
            return result

    def scan_watchlist(self, *, force: bool = False, networks: Optional[Iterable[str]] = None, progress_callback=None) -> dict:
        """Poll explicitly watched addresses through an injected address-history provider.

        Provider contract: get_wallet_events(network, address, cursor, limit) returns
        {events: [...], next_cursor: JSON-safe value, complete: bool, source: str}.
        Every event must use the normalized BLOCKCHAIN event schema and include the
        watched address as from_address or to_address.
        """
        provider = self.config.wallet_event_provider
        self.db._price_provider_marker = self.config.price_provider
        if provider is None:
            return {"status": "NOT_CONFIGURED", "polled": 0, "events_seen": 0,
                    "events_ingested": 0, "errors": ["wallet_event_provider is not configured"]}
        if isinstance(networks,str): networks=(networks,)
        selected_networks = None if networks is None else tuple(dict.fromkeys(_network(n) for n in networks))
        watchlist_total = self.db.count_watchlist(selected_networks)
        watchlist = self.db.list_watchlist(self.config.max_watchlist_per_scan,selected_networks)
        watchlist_truncated = max(0,watchlist_total-len(watchlist))
        if not watchlist:
            return {"status": "IDLE", "polled": 0, "events_seen": 0, "events_ingested": 0,
                    "watchlist_total":watchlist_total,"watchlist_selected":0,"watchlist_truncated":watchlist_truncated,"errors": []}
        now_epoch = int(time.time())
        polled = seen = ingested = failed = skipped = partial_wallets = no_cursor_wallets = 0
        errors = []
        thresholds = dict(DEFAULT_NATIVE_THRESHOLDS)
        thresholds.update(self.config.native_thresholds or {})
        cache = {}
        for wallet in watchlist:
            network, address = wallet["network"], wallet["address"]
            state = self.db.get_wallet_monitor_state(network, address)
            if not force and state and state.get("last_poll_epoch") is not None and now_epoch - int(state["last_poll_epoch"]) < self.config.wallet_poll_interval_seconds:
                skipped += 1
                continue
            cursor = state.get("cursor") if state else None
            try:
                response = provider.get_wallet_events(network, address, cursor, self.config.wallet_event_limit)
                if not isinstance(response, Mapping) or not isinstance(response.get("events"), list):
                    raise WhaleSourceError("wallet provider must return a mapping containing an events list")
                events = response["events"]
                if len(events) > self.config.wallet_event_limit:
                    raise WhaleSourceError("wallet provider returned more events than requested limit")
                source = str(response.get("source") or type(provider).__name__)[:128]
                batch = []
                validation_errors = []
                for event in events:
                    try:
                        if not isinstance(event, Mapping) or _network(event.get("network")) != network:
                            raise ValueError("event network does not match watched wallet")
                        if "canonical" not in event or not _strict_bool(event.get("canonical"),"wallet event canonical",False):
                            raise ValueError("wallet provider must explicitly confirm canonical=true")
                        frm = normalize_address(network, event.get("from_address"))
                        to = normalize_address(network, event.get("to_address"))
                        if address not in (frm, to):
                            raise ValueError("event does not involve the watched address")
                        _event_key(event)
                        asset = _asset_label(network, event.get("asset"))
                        batch.append((event, self._price(network, asset, event, cache)))
                    except Exception as exc:
                        validation_errors.append(str(exc))
                results = self.db.ingest_events_batch(batch, f"WALLET_PROVIDER:{source}",
                    usd_threshold=self.config.usd_threshold, native_thresholds=thresholds,
                    alert_native_without_price=self.config.alert_on_native_threshold_without_price)
                ingestion_errors = [r[2] for r in results if r[2] is not None]
                good = len(results) - len(ingestion_errors)
                seen += len(events); ingested += sum(1 for r in results if r[2] is None and r[0])
                polled += 1
                all_errors = validation_errors + ingestion_errors
                # Never advance the cursor if any returned item failed validation or persistence.
                if all_errors:
                    failed += 1; errors.extend([f"{network}:{address}: {e}" for e in all_errors[:20]])
                    self.db.set_wallet_monitor_state(network,address,cursor,"PARTIAL",len(events),good,
                                                      "; ".join(all_errors[:5]),source,now_epoch)
                    continue
                next_cursor = response.get("next_cursor")
                complete = _strict_bool(response.get("complete"), "wallet_provider.complete", False)
                if next_cursor is None and not complete:
                    failed += 1
                    message = "wallet provider must return next_cursor or complete=true; cursor was not advanced"
                    errors.append(f"{network}:{address}: {message}")
                    self.db.set_wallet_monitor_state(network,address,cursor,"CURSOR_UNAVAILABLE",len(events),good,message,source,now_epoch)
                    continue
                if next_cursor is not None and next_cursor == cursor and not complete:
                    failed += 1
                    message = "wallet provider cursor did not advance on an incomplete page (including an empty page)"
                    errors.append(f"{network}:{address}: {message}")
                    self.db.set_wallet_monitor_state(network,address,cursor,"CURSOR_STALLED",len(events),good,message,source,now_epoch)
                    continue
                monitor_status = "NO_CURSOR_RESCAN" if next_cursor is None and complete else "AVAILABLE" if complete else "PARTIAL"
                if not complete: partial_wallets += 1
                if monitor_status == "NO_CURSOR_RESCAN": no_cursor_wallets += 1
                self.db.set_wallet_monitor_state(network,address,next_cursor,monitor_status,len(events),good,None,source,now_epoch)
                if progress_callback:
                    try: progress_callback({"stage":"WALLET_POLLED","network":network,"address":address,"events":len(events)})
                    except Exception: LOG.exception("Wallet progress callback failed")
            except Exception as exc:
                failed += 1; errors.append(f"{network}:{address}: {exc}")
                self.db.set_wallet_monitor_state(network,address,cursor,"ERROR",0,0,str(exc)[:2000],type(provider).__name__,now_epoch)
        balance_result = self.scan_watchlist_balances(force=force,networks=networks) if self.config.wallet_balance_provider is not None else {"status":"NOT_CONFIGURED","snapshots":0}
        event_status = "UNAVAILABLE" if polled == 0 and failed else "PARTIAL" if failed or partial_wallets else "AVAILABLE" if polled else "IDLE"
        balance_status = balance_result.get("status", "NOT_CONFIGURED")
        status = "PARTIAL" if balance_status in ("PARTIAL", "UNAVAILABLE", "ERROR") else event_status
        return {"status":status,"event_monitor_status":event_status,"polled":polled,"skipped_interval":skipped,"events_seen":seen,
                "events_ingested":ingested,"watchlist_total":watchlist_total,"watchlist_selected":len(watchlist),
                "watchlist_truncated":watchlist_truncated,"failed_wallets":failed,"partial_wallets":partial_wallets,
                "no_cursor_wallets":no_cursor_wallets,"errors":errors[:100],
                "balance_monitor":balance_result}

    def scan_watchlist_balances(self, *, force: bool = False, networks: Optional[Iterable[str]] = None) -> dict:
        provider = self.config.wallet_balance_provider
        if provider is None:
            return {"status":"NOT_CONFIGURED","snapshots":0}
        if isinstance(networks,str): networks=(networks,)
        selected = None if networks is None else tuple(dict.fromkeys(_network(n) for n in networks))
        total = self.db.count_watchlist(selected)
        watchlist = self.db.list_watchlist(self.config.max_watchlist_per_scan,selected)
        truncated = max(0,total-len(watchlist)); snapshots=errors=partial=skipped=0; messages=[]
        now=int(time.time())
        for wallet in watchlist:
            net,address=wallet["network"],wallet["address"]
            try:
                state=self.db.get_wallet_monitor_state(net,address)
                last=state.get("balance_last_poll_epoch") if state else None
                if not force and last is not None and now-int(last)<self.config.wallet_balance_poll_interval_seconds:
                    skipped+=1; continue
                response=provider.get_wallet_balances(net,address)
                if not isinstance(response,Mapping) or not isinstance(response.get("balances"),list):
                    raise ValueError("balance provider must return a balances list")
                if len(response["balances"])>10000: raise ValueError("balance response exceeds 10000 assets")
                observed=response.get("timestamp",now); _strict_int(observed,"balance timestamp",1)
                if observed>=100_000_000_000 or observed>now+300: raise ValueError("invalid balance timestamp; epoch seconds required")
                max_age = getattr(provider, "max_snapshot_age_seconds",
                                  getattr(self.config, "wallet_balance_max_age_seconds", DEFAULT_MAX_BALANCE_AGE_SECONDS))
                _strict_int(max_age, "wallet_balance_max_age_seconds", 1, 30 * 86400)
                if now - int(observed) > max_age:
                    raise ValueError(f"stale balance snapshot: age {now-int(observed)}s exceeds maximum {max_age}s")
                source=str(response.get("source") or type(provider).__name__)
                if not source.strip() or len(source)>128: raise ValueError("invalid balance source")
                complete=_strict_bool(response.get("complete"),"balance complete",False)
                prepared=[]; seen=set()
                for item in response["balances"]:
                    if not isinstance(item,Mapping): raise ValueError("balance entry must be an object")
                    aid=item.get("asset_id")
                    if not isinstance(aid,str) or not aid.strip() or len(aid)>512: raise ValueError("balance asset_id invalid")
                    if aid in seen: raise ValueError(f"duplicate asset_id in balance response: {aid}")
                    seen.add(aid); amount=_decimal(item.get("amount"),"balance amount")
                    unit=str(item.get("unit") or "TOKEN")
                    if len(unit)>32: raise ValueError("balance unit too long")
                    metadata_json=_bounded_json_dumps(item.get("metadata") if isinstance(item.get("metadata"), Mapping) else {},16384)
                    metadata=json.loads(metadata_json)
                    prepared.append((aid,str(amount),unit,metadata))
                # Commit the complete manifest and every asset row atomically.
                self.db.store_wallet_balance_batch(net,address,prepared,observed,source,complete,
                                                   max_age_seconds=max_age)
                self.db.set_wallet_balance_state(net,address,now,"AVAILABLE" if complete else "PARTIAL",None)
                snapshots+=len(prepared)
                if not complete: partial+=1
            except Exception as exc:
                errors+=1; messages.append(f"{net}:{address}: {exc}")
                try: self.db.set_wallet_balance_state(net,address,now,"ERROR",str(exc)[:2000])
                except Exception: LOG.exception("Unable to persist wallet balance monitor error")
        status="PARTIAL" if errors or partial or truncated else "AVAILABLE" if (snapshots or (total>0 and errors==0 and skipped<total)) else "IDLE"
        return {"status":status,"snapshots":snapshots,"watchlist_total":total,"watchlist_selected":len(watchlist),
                "watchlist_truncated":truncated,"failed_wallets":errors,"partial_wallets":partial,
                "skipped_interval":skipped,"errors":messages[:100]}

    def wallet_behavior(self, network: str, address: str, *, window_days: int = 7) -> dict:
        return self.db.wallet_behavior(network,address,window_days=window_days)

    def transaction_groups(self, network: str, *, days: int = 7, limit: int = 100) -> list[dict]:
        return self.db.transaction_groups(network,days=days,limit=limit)

    def list_wallets(self, network: Optional[str] = None, *, limit: int = 100, offset: int = 0,
                     min_tx_count: int = 1) -> list[dict]:
        return self.db.list_wallets(network, limit=limit, offset=offset, min_tx_count=min_tx_count)

    def exchange_flows(self, network: str, *, asset_id: Optional[str] = None, days: int = 30) -> dict:
        return self.db.exchange_flows(network, asset_id=asset_id, days=days)

    def top_wallets(self, network: str, asset_id: str, *, days: int = 30, limit: int = 50) -> list[dict]:
        return self.db.top_wallets(network, asset_id, days=days, limit=limit)

    def watch_wallet(self, network: str, address: str, notes: str = "", priority: int = 50) -> dict:
        return self.db.watch_wallet(network, address, notes, priority)

    def unwatch_wallet(self, network: str, address: str) -> bool:
        return self.db.unwatch_wallet(network, address)

    def list_watchlist(self, limit: int = 1000) -> list[dict]:
        return self.db.list_watchlist(limit)

    def analyze_wallet(self, network: str, address: str, *, days: int = 30) -> dict:
        return self.db.wallet_activity(network, address, days=days)

    def add_wallet_label(self, network: str, address: str, label: str, *, entity: Optional[str]=None,
                         confidence: float=0.5, evidence: str, source: str="user", verified: bool=False) -> dict:
        return self.db.add_label(network,address,label,entity=entity,confidence=confidence,evidence=evidence,source=source,verified=verified)

    def get_wallet(self, network: str, address: str) -> Optional[dict]:
        return self.db.get_address(network,address)

    def get_alerts(self, limit: int=100, *, include_inactive: bool=False) -> list[dict]:
        return self.db.get_alerts(limit,include_inactive=include_inactive)

    def get_status(self) -> dict:
        return self.db.get_status()

    def close(self):
        self.db.close()


_DEFAULT_TRACKER: Optional[WhaleTracker] = None
_DEFAULT_LOCK = threading.RLock()


def configure_whale_tracker(config: Optional[WhaleConfig]=None, blockchain_api: Any=None) -> WhaleTracker:
    global _DEFAULT_TRACKER
    with _DEFAULT_LOCK:
        if _DEFAULT_TRACKER is not None:
            _DEFAULT_TRACKER.close()
        _DEFAULT_TRACKER = WhaleTracker(config,blockchain_api)
        return _DEFAULT_TRACKER


def get_whale_tracker() -> WhaleTracker:
    global _DEFAULT_TRACKER
    with _DEFAULT_LOCK:
        if _DEFAULT_TRACKER is None:
            _DEFAULT_TRACKER = WhaleTracker()
        return _DEFAULT_TRACKER


def run_whale_tracking_scan(networks: Optional[Iterable[str]]=None, progress_callback=None) -> dict:
    return get_whale_tracker().scan(networks,progress_callback)


def run_whale_scan(threshold_btc: float=100.0, blocks_to_scan: int=3,
                   max_transactions: Optional[int]=None, progress_callback=None) -> dict:
    """Legacy BTC wrapper. Legacy block/transaction limits are retained but ignored."""
    threshold = _decimal(threshold_btc,"threshold_btc",allow_zero=False)
    if isinstance(blocks_to_scan,bool) or not isinstance(blocks_to_scan,int) or blocks_to_scan < 1:
        raise ValueError("blocks_to_scan must be a positive integer")
    if max_transactions is not None and (isinstance(max_transactions,bool) or not isinstance(max_transactions,int) or max_transactions < 1):
        raise ValueError("max_transactions must be a positive integer or None")
    result = get_whale_tracker().scan(("BTC",),progress_callback,native_threshold_overrides={"BTC:BTC":threshold})
    btc_alerts = [item for item in result.get("alerts", []) if item.get("network") == "BTC"]
    btc_health = _safe_dict(_safe_dict(result.get("blockchain_health")).get("BTC"))
    result.update({
        "network": "BITCOIN",
        "threshold_btc": str(threshold),
        "blocks_requested": blocks_to_scan,
        "blocks_scanned": 0,
        "blocks": [],
        "tip_height": btc_health.get("tip_height"),
        "btc_price_usd": get_btc_price_usd(),
        "transactions_checked": result.get("events_seen", 0),
        "event_records_checked": result.get("events_seen", 0),
        "large_transactions": btc_alerts,
        "large_transactions_count": len(btc_alerts),
        "new_history_records": result.get("events_inserted", 0),
        "linkage": {"status": "NOT_APPLICABLE_TO_NORMALIZED_EVENTS"},
        "history": {"status": "SQLITE", "database": result.get("database_status", {}).get("database")},
        "blocks_requested_legacy_ignored": blocks_to_scan,
        "max_transactions_legacy_ignored": max_transactions,
    })
    result["limitations"].append("Legacy blocks_to_scan/max_transactions arguments are retained for API compatibility but do not control BLOCKCHAIN.PY collection; blocks_scanned is therefore zero.")
    return result


def collect_large_transactions(threshold_btc: float=100.0, blocks_to_scan: int=3,
                               max_transactions: Optional[int]=None, progress_callback=None) -> dict:
    return run_whale_scan(threshold_btc,blocks_to_scan,max_transactions,progress_callback)


def get_whale_status() -> dict:
    return get_whale_tracker().get_status()


def get_whale_alerts(limit: int=100, *, include_inactive: bool=False) -> list[dict]:
    return get_whale_tracker().get_alerts(limit,include_inactive=include_inactive)


def add_wallet_label(network: str, address: str, label: str, **kwargs) -> dict:
    return get_whale_tracker().add_wallet_label(network,address,label,**kwargs)


def get_wallet_profile(network: str, address: str) -> Optional[dict]:
    return get_whale_tracker().get_wallet(network,address)


def list_tracked_wallets(network: Optional[str] = None, *, limit: int = 100, offset: int = 0,
                         min_tx_count: int = 1) -> list[dict]:
    return get_whale_tracker().list_wallets(network, limit=limit, offset=offset, min_tx_count=min_tx_count)


def get_exchange_flows(network: str, *, asset_id: Optional[str] = None, days: int = 30) -> dict:
    return get_whale_tracker().exchange_flows(network, asset_id=asset_id, days=days)


def get_top_whale_wallets(network: str, asset_id: str, *, days: int = 30, limit: int = 50) -> list[dict]:
    return get_whale_tracker().top_wallets(network, asset_id, days=days, limit=limit)


def watch_wallet(network: str, address: str, notes: str = "", priority: int = 50) -> dict:
    return get_whale_tracker().watch_wallet(network, address, notes, priority)


def unwatch_wallet(network: str, address: str) -> bool:
    return get_whale_tracker().unwatch_wallet(network, address)


def get_wallet_activity(network: str, address: str, *, days: int = 30) -> dict:
    return get_whale_tracker().analyze_wallet(network, address, days=days)


def get_wallet_watchlist(limit: int = 1000) -> list[dict]:
    return get_whale_tracker().list_watchlist(limit)


def close_whale_tracker():
    global _DEFAULT_TRACKER
    with _DEFAULT_LOCK:
        if _DEFAULT_TRACKER is not None:
            _DEFAULT_TRACKER.close()
            _DEFAULT_TRACKER = None


# Legacy BTC helpers retained for compatibility with WHALES v0.5 callers.
def get_btc_price_usd() -> Optional[float]:
    tracker = get_whale_tracker()
    cache = {}
    now = int(time.time())
    value = tracker._price("BTC", "BTC", {"timestamp": now}, cache)
    return float(value[0]) if value else None


def analyze_transaction(
    transaction: dict,
    threshold_btc: float = DEFAULT_WHALE_THRESHOLD_BTC,
    btc_price_usd: Optional[float] = None,
) -> Optional[dict]:
    """
    Analyze transaction values.

    Large volume is a screening signal only.
    It does not establish buying, selling or net capital flow.
    """

    threshold = _validate_positive_number(
        threshold_btc,
        "Whale threshold",
    )

    if (
        not isinstance(transaction, dict)
        or not _valid_txid(transaction.get("txid"))
    ):
        return None

    inputs = transaction.get("vin")
    outputs = transaction.get("vout")

    if (
        not isinstance(inputs, list)
        or not isinstance(outputs, list)
        or not outputs
    ):
        return None

    total_input_sats = 0
    largest_input_sats = 0
    valid_input_count = 0
    input_data_complete = bool(inputs)
    input_outpoints = []

    for item in inputs:
        if not isinstance(item, dict):
            input_data_complete = False
            continue

        if item.get("is_coinbase") is True:
            input_data_complete = False
            continue

        prevout = item.get("prevout")

        if not isinstance(prevout, dict):
            input_data_complete = False
            continue

        value = prevout.get("value")

        if (
            isinstance(value, bool)
            or not isinstance(value, int)
            or value < 0
        ):
            input_data_complete = False
            continue

        total_input_sats += value
        largest_input_sats = max(
            largest_input_sats,
            value,
        )
        valid_input_count += 1

        parent_txid = item.get("txid")
        parent_vout = item.get("vout")

        if (
            _valid_txid(parent_txid)
            and isinstance(parent_vout, int)
            and not isinstance(parent_vout, bool)
            and parent_vout >= 0
        ):
            input_outpoints.append({
                "txid": parent_txid.lower(),
                "vout": parent_vout,
            })
        else:
            input_data_complete = False

    if (
        not inputs
        or valid_input_count != len(inputs)
    ):
        input_data_complete = False

    total_output_sats = 0
    largest_output_sats = 0
    valid_output_count = 0
    output_data_complete = True
    output_addresses = []
    output_values = []

    for index, output in enumerate(outputs):
        if not isinstance(output, dict):
            output_data_complete = False
            continue

        value = output.get("value")

        if (
            isinstance(value, bool)
            or not isinstance(value, int)
            or value < 0
        ):
            output_data_complete = False
            continue

        total_output_sats += value
        largest_output_sats = max(
            largest_output_sats,
            value,
        )
        valid_output_count += 1

        output_values.append({
            "vout": index,
            "value_sats": value,
        })

        address = output.get("scriptpubkey_address")

        output_addresses.append(
            address if isinstance(address, str) else None
        )

    if (
        valid_output_count != len(outputs)
        or valid_output_count == 0
    ):
        output_data_complete = False

    if valid_output_count == 0:
        return None

    total_input_btc = (
        total_input_sats / BTC_SATOSHIS
    )
    largest_input_btc = (
        largest_input_sats / BTC_SATOSHIS
    )
    total_output_btc = (
        total_output_sats / BTC_SATOSHIS
    )
    largest_output_btc = (
        largest_output_sats / BTC_SATOSHIS
    )

    reasons = []

    if largest_output_btc >= threshold:
        reasons.append("LARGE_SINGLE_OUTPUT")

    if (
        input_data_complete
        and largest_input_btc >= threshold
    ):
        reasons.append("LARGE_SINGLE_INPUT")

    # Aggregate volume is not net capital flow.
    if (
        output_data_complete
        and total_output_btc >= threshold
    ):
        reasons.append("LARGE_TOTAL_OUTPUT_VOLUME")

    if (
        input_data_complete
        and total_input_btc >= threshold
    ):
        reasons.append("LARGE_TOTAL_INPUT_VOLUME")

    whale_candidate = bool(reasons)

    price = None

    if btc_price_usd is not None:
        price = _validate_positive_number(
            btc_price_usd,
            "BTC price",
        )

    fee_btc = None

    if input_data_complete:
        fee_sats = (
            total_input_sats - total_output_sats
        )

        if fee_sats >= 0:
            fee_btc = round(
                fee_sats / BTC_SATOSHIS,
                8,
            )

    def usd(value):
        if price is None:
            return None
        return round(value * price, 2)

    return {
        "txid": transaction["txid"].lower(),
        "network": "BITCOIN",

        "total_input_btc": round(total_input_btc, 8),
        "largest_input_btc": round(largest_input_btc, 8),
        "total_output_btc": round(total_output_btc, 8),
        "largest_output_btc": round(largest_output_btc, 8),

        "total_input_usd": usd(total_input_btc),
        "largest_input_usd": usd(largest_input_btc),
        "total_output_usd": usd(total_output_btc),
        "largest_output_usd": usd(largest_output_btc),

        "fee_btc": fee_btc,

        "input_count": valid_input_count,
        "output_count": valid_output_count,

        "input_data_complete": input_data_complete,
        "output_data_complete": output_data_complete,

        "input_outpoints": input_outpoints,
        "output_values": output_values,
        "output_addresses": output_addresses,

        "whale_candidate": whale_candidate,
        "candidate_reasons": reasons,
        "threshold_btc": threshold,

        "classification": "UNKNOWN",
        "direction": "UNKNOWN",
        "wallet_owner": None,

        "included_in_block": False,
        "confirmation_depth": 0,
        "confirmation_status": "UNKNOWN",
        "confirmed": False,

        "data_quality": "PUBLIC_BLOCKCHAIN_DATA",

        "interpretation": (
            "Large individual input/output or aggregate "
            "transaction volume detected. Aggregate volume "
            "is not net capital flow and does not prove buying, "
            "selling, exchange activity or wallet ownership. "
            "Change outputs, coinjoin and internal transfers "
            "may be present."
        ),
    }


def link_scanned_transactions(
    transactions: list,
    analyses: dict,
) -> dict:
    """
    Link spends to outputs only by exact:
    previous transaction ID + output index (vout).
    """

    tx_by_id = {
        tx.get("txid", "").lower(): tx
        for tx in transactions
        if (
            isinstance(tx, dict)
            and _valid_txid(tx.get("txid"))
        )
    }

    links_by_txid = {}
    linked_input_count = 0
    external_input_count = 0
    unresolved_input_count = 0

    for txid, tx in tx_by_id.items():
        links = []
        vin = tx.get("vin")

        if not isinstance(vin, list):
            links_by_txid[txid] = links
            continue

        for input_item in vin:
            if (
                not isinstance(input_item, dict)
                or input_item.get("is_coinbase") is True
            ):
                continue

            parent_id = input_item.get("txid")
            output_index = input_item.get("vout")

            if (
                not _valid_txid(parent_id)
                or not isinstance(output_index, int)
                or isinstance(output_index, bool)
                or output_index < 0
            ):
                unresolved_input_count += 1
                continue

            parent_id = parent_id.lower()
            parent_tx = tx_by_id.get(parent_id)

            if parent_tx is None:
                external_input_count += 1
                continue

            parent_outputs = parent_tx.get("vout")

            if (
                not isinstance(parent_outputs, list)
                or output_index >= len(parent_outputs)
            ):
                unresolved_input_count += 1
                continue

            parent_output = parent_outputs[output_index]

            if not isinstance(parent_output, dict):
                unresolved_input_count += 1
                continue

            value = parent_output.get("value")

            if (
                isinstance(value, bool)
                or not isinstance(value, int)
                or value < 0
            ):
                unresolved_input_count += 1
                continue

            links.append({
                "parent_txid": parent_id,
                "parent_vout": output_index,
                "value_btc": round(
                    value / BTC_SATOSHIS,
                    8,
                ),
            })

            linked_input_count += 1

        links_by_txid[txid] = links

    for txid, analysis in analyses.items():
        if analysis is None:
            continue

        links = links_by_txid.get(txid, [])

        analysis["linked_input_count"] = len(links)

        analysis["linked_parent_txids"] = sorted({
            item["parent_txid"]
            for item in links
        })

        analysis["linked_input_btc"] = round(
            sum(item["value_btc"] for item in links),
            8,
        )

        analysis["same_scan_parent_count"] = len(links)
        analysis["linkage_scope"] = "SCANNED_BLOCKS_ONLY"

    return {
        "transactions_in_scan": len(tx_by_id),
        "linked_inputs": linked_input_count,
        "inputs_from_outside_scan_window": external_input_count,
        "unresolved_inputs": unresolved_input_count,
        "linkage_method": (
            "EXACT_PREVIOUS_TXID_AND_VOUT"
        ),
        "scope": "SCANNED_BLOCKS_ONLY",
    }


def save_whale_history(candidates, history_path=None):
    """Legacy JSONL history writer retained for callers of WHALES v0.5.

    The v1.3 tracker itself uses SQLite. This compatibility helper is isolated
    and never used as the authoritative multi-chain event store.
    """
    path = Path(history_path) if history_path is not None else LEGACY_HISTORY_PATH
    if not isinstance(candidates, list):
        return {"saved": 0, "path": str(path), "status": "UNAVAILABLE", "error": "candidates must be a list"}
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with _LEGACY_HISTORY_LOCK:
            known = set()
            corrupt_lines = 0
            if path.exists():
                with path.open("r", encoding="utf-8") as stream:
                    for line in stream:
                        try:
                            item = json.loads(line)
                        except json.JSONDecodeError:
                            corrupt_lines += 1
                            continue
                        if isinstance(item, dict) and _valid_txid(item.get("txid")):
                            known.add(item["txid"].lower())
            saved = 0
            with path.open("a", encoding="utf-8") as stream:
                for candidate in candidates:
                    if not isinstance(candidate, dict):
                        continue
                    txid = candidate.get("txid")
                    if not _valid_txid(txid) or txid.lower() in known:
                        continue
                    record = dict(candidate)
                    record["history_saved_at"] = int(time.time())
                    stream.write(json.dumps(record, ensure_ascii=False, default=str) + "\n")
                    known.add(txid.lower())
                    saved += 1
                stream.flush()
                os.fsync(stream.fileno())
        return {"saved": saved, "path": str(path), "status": "AVAILABLE", "corrupt_lines_skipped": corrupt_lines}
    except OSError as exc:
        return {"saved": 0, "path": str(path), "status": "UNAVAILABLE", "error": str(exc)}




__all__ = ["VERSION","NETWORKS","DEFAULT_NATIVE_THRESHOLDS","DEFAULT_WHALE_THRESHOLD_BTC",
    "DEFAULT_BLOCKS_TO_SCAN","MAX_BLOCKS_TO_SCAN","MAX_ALLOWED_TRANSACTIONS","MAX_RETURNED_CANDIDATES",
    "WhaleError","WhaleConfigurationError","WhaleStorageError","WhaleSourceError",
    "WhaleCollectorError","WhaleAPIError","WhaleDataError",
    "WhaleConfig","WhaleDatabase","WhaleTracker","configure_whale_tracker","get_whale_tracker",
    "run_whale_tracking_scan","run_whale_scan","collect_large_transactions","get_whale_status",
    "get_whale_alerts","add_wallet_label","get_wallet_profile","close_whale_tracker",
    "normalize_address","get_btc_price_usd","analyze_transaction","link_scanned_transactions","save_whale_history",
    "list_tracked_wallets","watch_wallet","unwatch_wallet","get_wallet_activity","get_wallet_watchlist",
    "get_top_whale_wallets","get_exchange_flows","validate_address_shape",
    "scan_wallet_watchlist","scan_wallet_watchlist_balances","get_wallet_behavior",
    "get_large_transaction_groups","get_wallet_balance_snapshots","get_wallet_balance_history","audit_whale_database"]


# ---------------------------------------------------------------------------
# WHALES v1.3 — address-specific monitoring, provider balances and behavior
# ---------------------------------------------------------------------------
def _db_get_wallet_monitor_state(self, network: str, address: str) -> Optional[dict]:
    network = _network(network); address = normalize_address(network,address)
    with self._lock:
        conn = self._connect()
        try:
            row = conn.execute("SELECT * FROM whale_wallet_monitor_state WHERE network=? AND address=?",(network,address)).fetchone()
            if not row: return None
            item = dict(row)
            try: item["cursor"] = json.loads(item.pop("cursor_json")) if item.get("cursor_json") else None
            except Exception: item["cursor"] = None
            return item
        finally: conn.close()


def _db_set_wallet_monitor_state(self, network: str, address: str, cursor: Any, status: str,
                                 events_seen: int, events_ingested: int, error: Optional[str],
                                 source: Optional[str], poll_epoch: int) -> None:
    network = _network(network); address = normalize_address(network,address)
    if status not in {"AVAILABLE","PARTIAL","ERROR","CURSOR_UNAVAILABLE","CURSOR_STALLED","NO_CURSOR_RESCAN","NOT_POLLED"}: raise ValueError("invalid monitor status")
    _strict_int(events_seen,"events_seen",0); _strict_int(events_ingested,"events_ingested",0); _strict_int(poll_epoch,"poll_epoch",0)
    if cursor is None:
        cursor_json = None
    else:
        try:
            cursor_json = _bounded_json_dumps(cursor,8192,strict=True,max_nodes=256,max_items=256,max_depth=5,max_string=2048)
        except (TypeError,ValueError,RecursionError) as exc:
            raise ValueError("wallet cursor is not safely JSON-serializable within 8192 bytes") from exc
    now=utc_now()
    with self._lock:
        conn=self._connect()
        try:
            conn.execute("BEGIN IMMEDIATE")
            conn.execute("INSERT OR IGNORE INTO whale_addresses(network,address,first_seen,last_seen,created_at) VALUES(?,?,?,?,?)",
                         (network,address,"","",now))
            conn.execute("""INSERT INTO whale_wallet_monitor_state(network,address,cursor_json,last_poll_epoch,last_poll_at,status,
                events_seen,events_ingested,error,source,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?)
                ON CONFLICT(network,address) DO UPDATE SET cursor_json=excluded.cursor_json,last_poll_epoch=excluded.last_poll_epoch,
                last_poll_at=excluded.last_poll_at,status=excluded.status,events_seen=excluded.events_seen,
                events_ingested=excluded.events_ingested,error=excluded.error,source=excluded.source,updated_at=excluded.updated_at""",
                (network,address,cursor_json,poll_epoch,now,status,events_seen,events_ingested,(error or "")[:2000] or None,source,now))
            conn.commit()
        except Exception: conn.rollback(); raise
        finally: conn.close()


def _db_set_wallet_balance_state(self, network: str, address: str, poll_epoch: int, status: str, error: Optional[str]) -> None:
    network=_network(network); address=normalize_address(network,address)
    _strict_int(poll_epoch,"poll_epoch",0)
    if status not in {"AVAILABLE","PARTIAL","ERROR"}: raise ValueError("invalid balance monitor status")
    now=utc_now()
    with self._lock:
        conn=self._connect()
        try:
            conn.execute("BEGIN IMMEDIATE")
            conn.execute("INSERT OR IGNORE INTO whale_wallet_monitor_state(network,address,cursor_json,last_poll_epoch,last_poll_at,status,events_seen,events_ingested,error,source,updated_at) VALUES(?,?,NULL,NULL,NULL,'NOT_POLLED',0,0,NULL,NULL,?)",
                         (network,address,now))
            conn.execute("UPDATE whale_wallet_monitor_state SET balance_last_poll_epoch=?,balance_status=?,balance_error=?,updated_at=? WHERE network=? AND address=?",
                         (poll_epoch,status,(error or "")[:2000] or None,now,network,address))
            conn.commit()
        except Exception: conn.rollback(); raise
        finally: conn.close()


def _db_store_wallet_balance(self, network: str, address: str, asset_id: str, amount: str, unit: str,
                             observed_at: int, source: str, complete: bool, metadata: Mapping[str,Any]) -> None:
    """Store one asset observation. A single-asset call cannot certify a full wallet snapshot."""
    if complete:
        raise ValueError("single-asset store_wallet_balance cannot declare a complete wallet snapshot; use store_wallet_balance_batch")
    if not isinstance(metadata, Mapping):
        raise ValueError("metadata must be a mapping")
    if not isinstance(unit, str) or not unit.strip() or len(unit) > 32:
        raise ValueError("invalid balance unit")
    self.store_wallet_balance_batch(network, address,
        [(asset_id, amount, unit, metadata)], observed_at, source, False)


def _db_wallet_behavior(self, network: str, address: str, *, window_days: int = 7) -> dict:
    """Compare equal time windows independently per asset; never sum unlike tokens."""
    network=_network(network); address=normalize_address(network,address)
    _strict_int(window_days,"window_days",1,365)
    now=int(time.time()); current_cut=now-window_days*86400; previous_cut=now-2*window_days*86400
    with self._lock:
        conn=self._connect()
        try:
            eligible = _quarantine_eligible_sql("e")
            total_rows = int(conn.execute(f"""SELECT COUNT(*) FROM whale_events e WHERE e.network=? AND e.canonical=1 AND {eligible} AND e.timestamp IS NOT NULL
                AND e.timestamp>=? AND (e.from_address=? OR e.to_address=?)""", (network,previous_cut,address,address)).fetchone()[0])
            row_limit = 50000
            rows=conn.execute(f"""SELECT e.* FROM whale_events e WHERE e.network=? AND e.canonical=1 AND {eligible} AND e.timestamp IS NOT NULL
                AND e.timestamp>=? AND (e.from_address=? OR e.to_address=?) ORDER BY e.timestamp DESC,e.event_id DESC LIMIT ?""",
                (network,previous_cut,address,address,row_limit)).fetchall()
            truncated = total_rows > len(rows)
            periods={"current":{},"previous":{}}
            for row in rows:
                period="current" if int(row["timestamp"])>=current_cut else "previous"
                asset_id=row["asset_id"] or row["asset"]
                item=periods[period].setdefault(asset_id,{"asset":row["asset"],"events":0,"txids":set(),
                    "counterparties":set(),"in":Decimal(0),"out":Decimal(0),"unknown_units":0,"days":set()})
                item["events"]+=1; item["txids"].add(row["txid"])
                item["days"].add(datetime.fromtimestamp(int(row["timestamp"]),timezone.utc).date().isoformat())
                if row["from_address"]==address and row["to_address"] and row["to_address"]!=address:
                    item["counterparties"].add(row["to_address"])
                elif row["to_address"]==address and row["from_address"] and row["from_address"]!=address:
                    item["counterparties"].add(row["from_address"])
                if row["amount_unit_status"]!="KNOWN": item["unknown_units"]+=1; continue
                if row["from_address"]==address and row["to_address"]!=address:
                    item["out"]=_precise_add(item["out"],_decimal(row["amount"],"stored amount"))
                elif row["to_address"]==address and row["from_address"]!=address:
                    item["in"]=_precise_add(item["in"],_decimal(row["amount"],"stored amount"))
            def render(source):
                result={}
                for asset_id,item in source.items():
                    known=item["unknown_units"]==0
                    result[asset_id]={"asset":item["asset"],"asset_id":asset_id,"events":item["events"],
                        "unique_transactions":len(item["txids"]),"unique_counterparties":len(item["counterparties"]),
                        "active_days":len(item["days"]),"known_unit_incoming":str(item["in"]),
                        "known_unit_outgoing":str(item["out"]),"incoming":str(item["in"]) if known else None,
                        "outgoing":str(item["out"]) if known else None,"unknown_unit_events":item["unknown_units"],
                        "volume_completeness":"KNOWN_UNITS" if known else "PARTIAL_UNKNOWN_UNITS"}
                return result
            current=render(periods["current"]); previous=render(periods["previous"])
            trends={}
            for asset_id in sorted(set(current)|set(previous)):
                c=periods["current"].get(asset_id,{}); p=periods["previous"].get(asset_id,{})
                if not c or not p: trend="INDETERMINATE_INSUFFICIENT_OBSERVATIONS"
                elif c.get("unknown_units",0) or p.get("unknown_units",0): trend="INDETERMINATE_UNKNOWN_UNITS"
                else:
                    with localcontext() as ctx:
                        ctx.prec=720
                        cg=c.get("in",Decimal(0))+c.get("out",Decimal(0)); pg=p.get("in",Decimal(0))+p.get("out",Decimal(0))
                    trend="INCREASING" if cg>pg else "DECREASING" if cg<pg else "UNCHANGED"
                trends[asset_id]=trend
            return {"network":network,"address":address,"window_days":window_days,"current_by_asset":current,
                "previous_by_asset":previous,"activity_trend_by_asset":trends,
                "overall_trend":"NOT_COMPARABLE_ACROSS_ASSETS" if len(trends)>1 else next(iter(trends.values()),"NO_DATA"),
                "query_truncated":truncated,"rows_returned":len(rows),"rows_matching":total_rows,"query_row_limit":row_limit,
                "interpretation":"Compares observed transfer activity in equal windows independently for each asset. No quantities are added across unlike tokens; trends do not prove accumulation, distribution, buying or selling."}
        finally: conn.close()


def _db_transaction_groups(self, network: str, *, days: int = 7, limit: int = 100) -> list[dict]:
    network=_network(network); _strict_int(days,"days",1,3650); _strict_int(limit,"limit",1,1000)
    cutoff=int(time.time())-days*86400
    with self._lock:
        conn=self._connect()
        try:
            rows=conn.execute("""SELECT e.network,e.txid,e.asset_id,e.asset,e.amount,e.amount_unit_status,
                    e.from_address,e.to_address,e.event_id,e.timestamp
                FROM whale_events e
                WHERE e.network=? AND e.canonical=1 AND e.timestamp IS NOT NULL AND e.timestamp>=?
                  AND NOT EXISTS (SELECT 1 FROM whale_identity_quarantine q WHERE q.event_id=e.event_id
                    AND NOT EXISTS (SELECT 1 FROM whale_identity_resolution_log l WHERE l.event_id=e.event_id
                      AND l.resolution_seq=(SELECT MAX(l2.resolution_seq) FROM whale_identity_resolution_log l2 WHERE l2.event_id=e.event_id)
                      AND l.decision='CANONICAL'))
                ORDER BY e.timestamp DESC,e.event_id LIMIT 50001""",(network,cutoff)).fetchall()
            query_truncated = len(rows) > 50000
            rows = rows[:50000]
            groups={}
            for row in rows:
                key=(row["txid"],row["asset_id"] or row["asset"])
                item=groups.setdefault(key,{"network":network,"txid":row["txid"],"asset":row["asset"],"asset_id":key[1],
                    "event_count":0,"known_unit_event_count":0,"unknown_unit_event_count":0,"amount":Decimal(0),
                    "senders":set(),"recipients":set(),"event_ids":set(),"timestamp":row["timestamp"]})
                item["event_count"]+=1; item["event_ids"].add(row["event_id"])
                if row["from_address"]: item["senders"].add(row["from_address"])
                if row["to_address"]: item["recipients"].add(row["to_address"])
                if row["amount_unit_status"]=="KNOWN":
                    with localcontext() as ctx:
                        ctx.prec=720
                        item["amount"]+=_decimal(row["amount"],"stored amount")
                    item["known_unit_event_count"]+=1
                else: item["unknown_unit_event_count"]+=1
            result=[]
            for item in groups.values():
                complete=item["unknown_unit_event_count"]==0
                result.append({"network":network,"txid":item["txid"],"asset":item["asset"],"asset_id":item["asset_id"],
                    "event_count":item["event_count"],"known_unit_event_count":item["known_unit_event_count"],
                    "unknown_unit_event_count":item["unknown_unit_event_count"],"aggregate_amount":str(item["amount"]) if complete else None,
                    "known_unit_aggregate_amount":str(item["amount"]),"unique_senders":len(item["senders"]),
                    "unique_recipients":len(item["recipients"]),"timestamp":item["timestamp"],
                    "amount_completeness":"KNOWN_UNITS" if complete else "PARTIAL_UNKNOWN_UNITS",
                    "query_truncated":query_truncated,"results_truncated":False,
                    "query_row_limit":50000,
                    "interpretation":"Sum of observed transfer-event amounts in this transaction and asset identity; not net flow and may include internal/change/contract-specific semantics."})
            result.sort(key=lambda x:(x["amount_completeness"]=="KNOWN_UNITS",Decimal(x["known_unit_aggregate_amount"]),x["txid"],x["asset_id"]),reverse=True)
            results_truncated=len(result)>limit
            result=result[:limit]
            for item in result:
                item["results_truncated"]=results_truncated
                item["returned_group_limit"]=limit
                item["matching_groups_before_limit"]=len(groups)
            return result
        finally: conn.close()


WhaleDatabase.get_wallet_monitor_state = _db_get_wallet_monitor_state
WhaleDatabase.set_wallet_monitor_state = _db_set_wallet_monitor_state
WhaleDatabase.set_wallet_balance_state = _db_set_wallet_balance_state
WhaleDatabase.store_wallet_balance = _db_store_wallet_balance
WhaleDatabase.wallet_behavior = _db_wallet_behavior
WhaleDatabase.transaction_groups = _db_transaction_groups


def scan_wallet_watchlist(*, force: bool = False, networks: Optional[Iterable[str]] = None, progress_callback=None) -> dict:
    return get_whale_tracker().scan_watchlist(force=force,networks=networks,progress_callback=progress_callback)


def scan_wallet_watchlist_balances(*, force: bool = False, networks: Optional[Iterable[str]] = None) -> dict:
    return get_whale_tracker().scan_watchlist_balances(force=force,networks=networks)


def get_wallet_behavior(network: str, address: str, *, window_days: int = 7) -> dict:
    return get_whale_tracker().wallet_behavior(network,address,window_days=window_days)


def get_large_transaction_groups(network: str, *, days: int = 7, limit: int = 100) -> list[dict]:
    return get_whale_tracker().transaction_groups(network,days=days,limit=limit)


def get_wallet_balance_snapshots(network: str, address: str) -> list[dict]:
    network=_network(network); address=normalize_address(network,address)
    tracker=get_whale_tracker()
    with tracker.db._lock:
        conn=tracker.db._connect()
        try:
            # A snapshot is a provider-scoped observation. Never merge assets
            # from unrelated providers into a fictitious single wallet state.
            manifests = conn.execute("""SELECT source,MAX(observed_at) AS observed_at FROM whale_wallet_balance_manifests
                WHERE network=? AND address=? GROUP BY source""",(network,address)).fetchall()
            rows_out=[]
            for manifest in manifests:
                source=manifest["source"]; observed=int(manifest["observed_at"])
                rows=conn.execute("""SELECT * FROM whale_wallet_balance_snapshots
                    WHERE network=? AND address=? AND source=? AND observed_at=? ORDER BY asset_id""",
                    (network,address,source,observed)).fetchall()
                if rows:
                    rows_out.extend(dict(r) for r in rows)
                else:
                    detail=conn.execute("SELECT complete,asset_count,status,metadata_json FROM whale_wallet_balance_manifests WHERE network=? AND address=? AND source=? AND observed_at=?",(network,address,source,observed)).fetchone()
                    rows_out.append({"network":network,"address":address,"asset_id":None,"amount":None,
                        "unit":None,"observed_at":observed,"source":source,"complete":int(detail["complete"]),
                        "status":detail["status"],"metadata_json":detail["metadata_json"],
                        "snapshot_manifest":True,"asset_count":int(detail["asset_count"])})
            return rows_out
        finally: conn.close()



def get_wallet_balance_history(network: str, address: str, *, asset_id: Optional[str] = None, limit: int = 1000) -> list[dict]:
    network=_network(network); address=normalize_address(network,address)
    _strict_int(limit,"limit",1,10000)
    if asset_id is not None and (not isinstance(asset_id,str) or not asset_id.strip() or len(asset_id)>512):
        raise ValueError("asset_id must be non-empty text up to 512 characters or null")
    tracker=get_whale_tracker()
    with tracker.db._lock:
        conn=tracker.db._connect()
        try:
            query="SELECT * FROM whale_wallet_balance_snapshots WHERE network=? AND address=?"
            params=[network,address]
            if asset_id is not None:
                query+=" AND asset_id=?"; params.append(asset_id)
            query+=" ORDER BY observed_at DESC,rowid DESC LIMIT ?"; params.append(limit)
            return [dict(r) for r in conn.execute(query,params).fetchall()]
        finally: conn.close()


def audit_whale_database() -> dict:
    return get_whale_tracker().db.integrity_check()


def _db_store_wallet_balance_batch(self, network: str, address: str, balances: list, observed_at: int,
                                   source: str, complete: bool, *,
                                   max_age_seconds: int = DEFAULT_MAX_BALANCE_AGE_SECONDS) -> None:
    network=_network(network); address=normalize_address(network,address)
    if not address or not validate_address_shape(network,address,bitcoin_network=self.bitcoin_network): raise ValueError("invalid wallet address")
    _strict_int(observed_at,"observed_at",1)
    now_epoch = int(time.time())
    _strict_int(max_age_seconds, "max_age_seconds", 1, 30 * 86400)
    if observed_at >= 100_000_000_000 or observed_at > now_epoch + 300:
        raise ValueError("invalid observed_at: epoch seconds required and future timestamps are rejected")
    if now_epoch - observed_at > max_age_seconds:
        raise ValueError(f"stale balance snapshot: observation exceeds maximum age of {max_age_seconds}s")
    if not isinstance(source,str) or not source.strip() or len(source)>128: raise ValueError("invalid balance source")
    if not isinstance(complete,bool): raise ValueError("complete must be bool")
    if not isinstance(balances,list) or len(balances)>10000: raise ValueError("balances must be a list of at most 10000 entries")
    now=utc_now(); prepared=[]; seen=set()
    for item in balances:
        if not isinstance(item,(tuple,list)) or len(item)!=4: raise ValueError("each balance must be (asset_id, amount, unit, metadata)")
        aid,amount,unit,metadata=item
        if not isinstance(aid,str) or not aid.strip() or len(aid)>512: raise ValueError("invalid balance asset_id")
        if aid in seen: raise ValueError("duplicate asset_id in batch")
        if not isinstance(unit,str) or not unit.strip() or len(unit)>32: raise ValueError("invalid balance unit")
        value=_decimal(amount,"balance amount")
        metadata_json=_bounded_json_dumps(metadata if isinstance(metadata, Mapping) else {},16384)
        seen.add(aid); prepared.append((aid,str(value),unit,metadata_json))
    with self._lock:
        conn=self._connect()
        try:
            conn.execute("BEGIN IMMEDIATE")
            latest=conn.execute("SELECT MAX(observed_at) FROM whale_wallet_balance_manifests WHERE network=? AND address=? AND source=?",(network,address,source)).fetchone()[0]
            if latest is not None and observed_at < int(latest):
                raise ValueError("stale balance snapshot: observed_at is older than the latest snapshot from this source")
            conn.execute("INSERT OR IGNORE INTO whale_addresses(network,address,first_seen,last_seen,created_at) VALUES(?,?,?,?,?)",(network,address,"","",now))
            if complete:
                prior=conn.execute("SELECT DISTINCT asset_id,unit FROM whale_wallet_balance_snapshots WHERE network=? AND address=? AND source=?",(network,address,source)).fetchall()
                for row in prior:
                    if row["asset_id"] not in seen:
                        prepared.append((row["asset_id"],"0",row["unit"],_json({"inferred_zero_from_complete_snapshot":True})))
            if latest is not None and observed_at == int(latest):
                manifest=conn.execute("SELECT complete,asset_count FROM whale_wallet_balance_manifests WHERE network=? AND address=? AND observed_at=? AND source=?",(network,address,observed_at,source)).fetchone()
                if manifest is None:
                    raise ValueError("cannot safely replace legacy snapshot at an existing timestamp without a manifest")
                prior_rows=conn.execute("SELECT asset_id,amount,unit,metadata_json FROM whale_wallet_balance_snapshots WHERE network=? AND address=? AND observed_at=? AND source=? ORDER BY asset_id",(network,address,observed_at,source)).fetchall()
                prior_map={r["asset_id"]:(r["amount"],r["unit"],r["metadata_json"]) for r in prior_rows}
                new_map={aid:(amount,unit,metadata_json) for aid,amount,unit,metadata_json in prepared}
                if bool(manifest["complete"])!=complete or prior_map!=new_map:
                    raise ValueError("conflicting balance snapshot for an already recorded source/timestamp")
                conn.commit(); return
            for aid,amount,unit,metadata_json in prepared:
                conn.execute("""INSERT INTO whale_wallet_balance_snapshots(snapshot_id,network,address,asset_id,amount,unit,observed_at,source,complete,metadata_json,created_at)
                    VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
                    (uuid.uuid4().hex,network,address,aid,amount,unit,observed_at,source,int(complete),metadata_json,now))
            conn.execute("""INSERT INTO whale_wallet_balance_manifests(manifest_id,network,address,observed_at,source,complete,asset_count,status,metadata_json,created_at)
                VALUES(?,?,?,?,?,?,?,?,?,?)""",
                (uuid.uuid4().hex,network,address,observed_at,source,int(complete),len(prepared),"AVAILABLE" if complete else "PARTIAL","{}",now))
            conn.commit()
        except Exception:
            conn.rollback(); raise
        finally: conn.close()

WhaleDatabase.store_wallet_balance_batch = _db_store_wallet_balance_batch



# WHALES v1.5 change notes:
# - immutable event facts and composite-identity insert/update guards
# - exact amount/atomic-unit reconciliation and epoch-second timestamp validation
# - atomic complete wallet balance manifests, including zero balances for absent assets
# - coverage-aware source status, duplicate-poll aggregate optimization
# - dynamic Decimal product/add precision, counterparty retention for unknown units
# - behavior trends marked indeterminate when either comparison window has no observations


# WHALES v1.5 hardening notes (retained historical change log):
# - Decimal addition precision accounts for exponent span, not only coefficient size.
# - atomic_units must be an integral base-unit count.
# - repeated event identity also checks token identity, decimals-known unit status and finality.
# - incomplete empty wallet pages with unchanged cursors are marked stalled.
# - balance snapshots reject out-of-order timestamps per wallet/provider.
# - authoritative reconciliation rejects unknown and cross-network event IDs.
# - analytical event reads are bounded in SQL to protect memory on long-running databases.
# - overall health includes balance monitoring even when event monitoring is configured.


# WHALES v1.6 change notes:
# - event finality is monotonic metadata, not immutable identity; duplicate ingestion can finalize events.
# - exact canonical re-import restores canonical flags and incrementally repairs wallet aggregates.
# - balance snapshots are provider-scoped, timestamp-monotonic and persisted with manifests, including empty snapshots.
# - legacy single-balance writes reject stale/conflicting same-timestamp values.
# - wallet behavior/activity and transaction grouping expose bounded query truncation metadata.
# - ordinary ingestion updates address aggregates from event deltas; full rebuild is reserved for reorg/recovery.
# - migration records legacy balance manifests and quarantines duplicate null-block identities.


# WHALES v1.7 hardening notes:
# - fixed legacy single-balance writer NameError and made it idempotent via batch API
# - single-asset writes cannot claim a complete wallet snapshot
# - live balance scans reject observations older than configurable max age (24h default)
# - profile balance snapshots are provider-scoped and preserve empty manifests
# - migration quarantines duplicate composite identities and excludes them from canonical aggregates
# - schema v10


# ============================================================================
# WHALES v1.8 SAFETY OVERRIDES
# ============================================================================

def _v18_freshness(snapshot: dict, max_age_seconds: int) -> dict:
    item = dict(snapshot)
    observed = item.get("observed_at")
    age = max(0, int(time.time()) - int(observed or 0))
    item["age_seconds"] = age
    item["freshness_status"] = "STALE" if age > max_age_seconds else "FRESH"
    if item["freshness_status"] == "STALE":
        item["status"] = "STALE"
    return item


def _v18_get_wallet_balance_snapshots(network: str, address: str) -> list[dict]:
    network = _network(network); address = normalize_address(network, address)
    tracker = get_whale_tracker()
    max_age = int(tracker.config.wallet_balance_max_age_seconds)
    with tracker.db._lock:
        conn = tracker.db._connect()
        try:
            manifests = conn.execute("""SELECT m.* FROM whale_wallet_balance_manifests m
                JOIN (SELECT source,MAX(observed_at) observed_at FROM whale_wallet_balance_manifests
                      WHERE network=? AND address=? GROUP BY source) x
                  ON x.source=m.source AND x.observed_at=m.observed_at
                WHERE m.network=? AND m.address=? ORDER BY m.source""",
                (network,address,network,address)).fetchall()
            output=[]
            for manifest in manifests:
                rows=conn.execute("""SELECT * FROM whale_wallet_balance_snapshots
                    WHERE network=? AND address=? AND source=? AND observed_at=? ORDER BY asset_id""",
                    (network,address,manifest["source"],manifest["observed_at"])).fetchall()
                if rows:
                    output.extend(_v18_freshness(dict(row), max_age) for row in rows)
                else:
                    item={"network":network,"address":address,"asset_id":None,"amount":None,
                        "unit":None,"observed_at":int(manifest["observed_at"]),"source":manifest["source"],
                        "complete":int(manifest["complete"]),"status":manifest["status"],
                        "metadata_json":manifest["metadata_json"],"snapshot_manifest":True,
                        "asset_count":int(manifest["asset_count"])}
                    output.append(_v18_freshness(item,max_age))
            return output
        finally:
            conn.close()


def _v18_get_wallet_balance_history(network: str, address: str, *, asset_id: Optional[str] = None,
                                    limit: int = 1000) -> list[dict]:
    network=_network(network); address=normalize_address(network,address)
    _strict_int(limit,"limit",1,10000)
    if asset_id is not None and (not isinstance(asset_id,str) or not asset_id.strip() or len(asset_id)>512):
        raise ValueError("asset_id must be non-empty text up to 512 characters or null")
    tracker=get_whale_tracker(); max_age=int(tracker.config.wallet_balance_max_age_seconds)
    with tracker.db._lock:
        conn=tracker.db._connect()
        try:
            params=[network,address]
            snapshot_where="s.network=? AND s.address=?"
            manifest_where="m.network=? AND m.address=?"
            if asset_id is not None:
                snapshot_where += " AND s.asset_id=?"; params.append(asset_id)
            # A unified history exposes manifest-only empty snapshots as well as
            # asset rows. The SQL cap applies after chronological ordering.
            query=f"""SELECT * FROM (
                SELECT s.network,s.address,s.asset_id,s.amount,s.unit,s.observed_at,s.source,
                       s.complete,s.metadata_json,s.created_at,0 AS snapshot_manifest,
                       NULL AS manifest_status,NULL AS asset_count
                FROM whale_wallet_balance_snapshots s WHERE {snapshot_where}
                UNION ALL
                SELECT m.network,m.address,NULL,NULL,NULL,m.observed_at,m.source,m.complete,
                       m.metadata_json,m.created_at,1 AS snapshot_manifest,m.status AS manifest_status,m.asset_count
                FROM whale_wallet_balance_manifests m WHERE {manifest_where}
                  AND NOT EXISTS (SELECT 1 FROM whale_wallet_balance_snapshots s
                    WHERE s.network=m.network AND s.address=m.address AND s.source=m.source
                      AND s.observed_at=m.observed_at)
            ) ORDER BY observed_at DESC,source ASC,asset_id ASC LIMIT ?"""
            params.extend([network,address])
            params.append(limit)
            rows=conn.execute(query,params).fetchall()
            output=[]
            for row in rows:
                item=dict(row)
                if item.pop("manifest_status",None) is not None:
                    item["status"]=row["manifest_status"]
                item["snapshot_manifest"]=bool(item["snapshot_manifest"])
                output.append(_v18_freshness(item,max_age))
            return output
        finally:
            conn.close()


# Ordinary re-import must never clear a reorg review/quarantine decision.
_original_ingest_event_conn_v18 = WhaleDatabase._ingest_event_conn

def _v18_ingest_event_conn(self, conn, event, source_quality, price, **kwargs):
    event_id = _event_key(event)
    prior = conn.execute("SELECT canonical,reorg_status FROM whale_events WHERE event_id=?",(event_id,)).fetchone()
    if prior is not None and (int(prior["canonical"]) == 0 or prior["reorg_status"] != "CANONICAL"):
        # Preserve the original facts and allow only monotonic finality/valuation
        # metadata to be refreshed. The original ingestion method's upsert is
        # guarded by the v1.8 SQL CASE clauses above.
        return _original_ingest_event_conn_v18(self,conn,event,source_quality,price,**kwargs)
    return _original_ingest_event_conn_v18(self,conn,event,source_quality,price,**kwargs)

WhaleDatabase._ingest_event_conn = _v18_ingest_event_conn


def _v18_scan_watchlist(self, *, force=False, networks=None, progress_callback=None):
    # Balance and event polling are independent capabilities. A missing event
    # provider must not prevent balance-only monitoring.
    if self.config.wallet_event_provider is None:
        if self.config.wallet_balance_provider is None:
            return {"status":"NOT_CONFIGURED","event_monitor_status":"NOT_CONFIGURED",
                    "balance_monitor":{"status":"NOT_CONFIGURED","snapshots":0},
                    "polled":0,"events_seen":0,"events_ingested":0,
                    "errors":["wallet event and balance providers are not configured"]}
        balance = self.scan_watchlist_balances(force=force,networks=networks)
        status = balance.get("status","IDLE")
        if status == "AVAILABLE": overall="AVAILABLE"
        elif status in ("PARTIAL","STALE"): overall="PARTIAL"
        elif status in ("UNAVAILABLE","ERROR"): overall="UNAVAILABLE"
        else: overall=status
        return {"status":overall,"event_monitor_status":"NOT_CONFIGURED",
                "balance_monitor":balance,"polled":0,"events_seen":0,"events_ingested":0,
                "errors":list(balance.get("errors",[]))}
    result = _original_scan_watchlist_v18(self,force=force,networks=networks,progress_callback=progress_callback)
    balance=result.get("balance_monitor",{})
    event_status=result.get("event_monitor_status",result.get("status","IDLE"))
    balance_status=balance.get("status","NOT_CONFIGURED")
    if balance_status in ("UNAVAILABLE","ERROR"):
        result["status"]="UNAVAILABLE"
    elif balance_status in ("PARTIAL","STALE"):
        result["status"]="PARTIAL"
    elif event_status in ("UNAVAILABLE","ERROR"):
        result["status"]="UNAVAILABLE"
    elif event_status=="PARTIAL":
        result["status"]="PARTIAL"
    elif event_status=="AVAILABLE" or balance_status=="AVAILABLE":
        result["status"]="AVAILABLE"
    return result

_original_scan_watchlist_v18 = WhaleTracker.scan_watchlist
WhaleTracker.scan_watchlist = _v18_scan_watchlist

# Public API functions use the freshness-aware, manifest-inclusive implementations.
get_wallet_balance_snapshots = _v18_get_wallet_balance_snapshots
get_wallet_balance_history = _v18_get_wallet_balance_history


# WHALES v1.8 hardening notes:
# - ordinary event re-import preserves canonical=0 and REVIEW_REQUIRED states
# - persisted balance observations are marked STALE dynamically on reads
# - event and balance watchlist polling can operate independently
# - balance history includes manifest-only empty snapshots
# - versioned schema migration runs in one explicit transaction; trigger creation avoids executescript commits
# - legacy manifest migration uses conservative MIN(complete) semantics


# ============================================================================
# WHALES v1.9 SAFETY / RECONCILIATION OVERRIDES
# ============================================================================

def _v19_freshness(snapshot: dict, max_age_seconds: int) -> dict:
    """Single defensive freshness classifier used by all balance read APIs."""
    item = dict(snapshot)
    if isinstance(max_age_seconds, bool) or not isinstance(max_age_seconds, int) or max_age_seconds < 1:
        raise ValueError("max_age_seconds must be a positive integer")
    observed = item.get("observed_at")
    try:
        if isinstance(observed, bool) or observed is None:
            raise ValueError
        observed_num = float(observed)
        if not math.isfinite(observed_num) or observed_num <= 0:
            raise ValueError
        # Millisecond epochs are not accepted silently as seconds.
        if observed_num >= 100_000_000_000:
            raise ValueError
        observed_epoch = int(observed_num)
    except (TypeError, ValueError, OverflowError):
        item["age_seconds"] = None
        item["freshness_status"] = "DATA_INVALID"
        item["status"] = "DATA_INVALID"
        item["freshness_error"] = "observed_at is missing, invalid, or not an epoch-seconds timestamp"
        return item
    now_epoch = int(time.time())
    age = now_epoch - observed_epoch
    item["age_seconds"] = age
    if age < -300:
        item["freshness_status"] = "FUTURE_TIMESTAMP"
        item["status"] = "DATA_INVALID"
        item["freshness_error"] = "observed_at is more than five minutes in the future"
    elif age < 0:
        item["freshness_status"] = "CLOCK_SKEW"
        item["clock_skew_seconds"] = -age
        if item.get("status") not in ("PARTIAL", "UNAVAILABLE", "ERROR"):
            item["status"] = "CLOCK_SKEW"
    elif age > max_age_seconds:
        item["freshness_status"] = "STALE"
        item["status"] = "STALE"
    else:
        item["freshness_status"] = "FRESH"
        if item.get("status") == "STALE":
            item["status"] = "AVAILABLE" if bool(item.get("complete", 0)) else "PARTIAL"
    return item


# Replace the earlier classifier so snapshots, history, and profile all agree.
_v18_freshness = _v19_freshness


def _v19_reconcile_network_snapshot(self, network: str, snapshot_ids: set[str], *, complete: bool = False,
                                    finalized_only: bool = False, authoritative: bool = False) -> dict:
    """Reconcile only absence. Never auto-resolve ORPHANED/REVIEW_REQUIRED or quarantine records."""
    network = _network(network)
    if not isinstance(snapshot_ids, set) or any(not isinstance(x, str) or not x or len(x) > 256 for x in snapshot_ids):
        raise ValueError("snapshot_ids must be a set of non-empty event-id strings (max 256 chars)")
    if not all(isinstance(v, bool) for v in (complete, finalized_only, authoritative)):
        raise ValueError("complete, finalized_only and authoritative must be bool")
    if not complete or not authoritative:
        return {"complete": False, "revoked_events": 0, "restored_events": 0,
                "restore_blocked_quarantined": 0, "restore_blocked_review": 0,
                "reason": "absence_from_bounded_event_list_is_not_reorg_evidence"}
    now = utc_now()
    with self._lock:
        conn = self._connect()
        try:
            conn.execute("BEGIN IMMEDIATE")
            # Chunk validation to stay below SQLite's bind-variable limit.
            unknown, foreign = set(), set()
            ids = list(snapshot_ids)
            for offset in range(0, len(ids), 500):
                chunk = ids[offset:offset + 500]
                if not chunk:
                    continue
                marks = ",".join("?" for _ in chunk)
                rows = conn.execute(f"SELECT event_id,network FROM whale_events WHERE event_id IN ({marks})", chunk).fetchall()
                found = {r["event_id"]: r["network"] for r in rows}
                unknown.update(set(chunk) - set(found))
                foreign.update(eid for eid, net in found.items() if net != network)
            if unknown or foreign:
                raise ValueError(f"snapshot contains unknown or cross-network event IDs (unknown={len(unknown)}, foreign={len(foreign)})")
            # Only currently canonical, non-quarantined rows may be revoked by absence.
            query = """SELECT e.event_id FROM whale_events e WHERE e.network=? AND e.canonical=1
                AND NOT EXISTS (SELECT 1 FROM whale_identity_quarantine q WHERE q.event_id=e.event_id
                    AND NOT EXISTS (SELECT 1 FROM whale_identity_resolution_log l WHERE l.event_id=e.event_id
                        AND l.resolution_seq=(SELECT MAX(l2.resolution_seq) FROM whale_identity_resolution_log l2 WHERE l2.event_id=e.event_id)
                        AND l.decision='CANONICAL'))"""
            params = [network]
            if finalized_only:
                query += " AND e.finalized=1"
            # Avoid a huge NOT IN list: materialize supplied IDs in a temporary table.
            conn.execute("CREATE TEMP TABLE IF NOT EXISTS _v19_snapshot_ids(event_id TEXT PRIMARY KEY)")
            conn.execute("DELETE FROM _v19_snapshot_ids")
            if ids:
                conn.executemany("INSERT INTO _v19_snapshot_ids(event_id) VALUES(?)", [(x,) for x in ids])
            query += " AND NOT EXISTS (SELECT 1 FROM _v19_snapshot_ids s WHERE s.event_id=e.event_id)"
            stale = [r[0] for r in conn.execute(query, params).fetchall()]
            if stale:
                conn.executemany("UPDATE whale_events SET canonical=0,reorg_status='ORPHANED',chain_reorg_locked=1,last_updated=? WHERE event_id=?", [(now, eid) for eid in stale])
                conn.executemany("UPDATE whale_alerts SET status='REVOKED',revoked_at=? WHERE event_id=? AND status IN ('ACTIVE','REVIEW_REQUIRED')", [(now, eid) for eid in stale])
            # Presence in a snapshot is not sufficient authority to reverse a reorg decision.
            q_count = int(conn.execute("""SELECT COUNT(*) FROM whale_events e JOIN whale_identity_quarantine q ON q.event_id=e.event_id
                WHERE e.network=? AND e.canonical=0 AND NOT EXISTS (SELECT 1 FROM whale_identity_resolution_log l
                  WHERE l.event_id=e.event_id AND l.resolution_seq=(SELECT MAX(l2.resolution_seq) FROM whale_identity_resolution_log l2 WHERE l2.event_id=e.event_id))""", (network,)).fetchone()[0])
            review_count = int(conn.execute("SELECT COUNT(*) FROM whale_events WHERE network=? AND canonical=0 AND reorg_status='REVIEW_REQUIRED'", (network,)).fetchone()[0])
            self._rebuild_address_aggregates(conn, network)
            conn.commit()
            return {"complete": True, "revoked_events": len(stale), "restored_events": 0,
                    "restore_blocked_quarantined": q_count,
                    "restore_blocked_review": max(0, review_count - q_count),
                    "reason": "automatic_restoration_disabled_operator_resolution_required"}
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()


WhaleDatabase.reconcile_network_snapshot = _v19_reconcile_network_snapshot


def _v19_resolve_quarantined_identity(self, network: str, txid: str, event_index: str,
                                      canonical_event_id: str, *, block_hash: Optional[str] = None,
                                      operator: str, evidence: str) -> dict:
    """Explicitly resolve one quarantined identity group; preserve quarantine and append audit log."""
    network = _network(network)
    for name, value, max_len in (("txid", txid, 256), ("event_index", event_index, 128),
                                 ("canonical_event_id", canonical_event_id, 256),
                                 ("operator", operator, 128), ("evidence", evidence, 4000)):
        if not isinstance(value, str) or not value.strip() or len(value) > max_len:
            raise ValueError(f"{name} must be non-empty text up to {max_len} characters")
    if block_hash is not None and (not isinstance(block_hash, str) or not block_hash.strip() or len(block_hash) > 256):
        raise ValueError("block_hash must be non-empty text or None")
    now = utc_now()
    with self._lock:
        conn = self._connect()
        try:
            conn.execute("BEGIN IMMEDIATE")
            if block_hash is None:
                group = conn.execute("""SELECT e.event_id,e.block_hash FROM whale_events e
                    JOIN whale_identity_quarantine q ON q.event_id=e.event_id
                    WHERE e.network=? AND e.txid=? AND e.event_index=? AND e.block_hash IS NULL""",
                    (network, txid, event_index)).fetchall()
            else:
                group = conn.execute("""SELECT e.event_id,e.block_hash FROM whale_events e
                    JOIN whale_identity_quarantine q ON q.event_id=e.event_id
                    WHERE e.network=? AND e.txid=? AND e.event_index=? AND e.block_hash=?""",
                    (network, txid, event_index, block_hash)).fetchall()
            group_ids = {r["event_id"] for r in group}
            if canonical_event_id not in group_ids:
                raise ValueError("canonical_event_id is not a member of the specified quarantined identity group")
            selected_state = conn.execute("""SELECT e.canonical,e.reorg_status,e.chain_reorg_locked,
                    q.reason AS quarantine_reason,
                    (SELECT l.decision FROM whale_identity_resolution_log l
                     WHERE l.event_id=e.event_id ORDER BY l.resolution_seq DESC LIMIT 1) AS last_decision
                FROM whale_events e JOIN whale_identity_quarantine q ON q.event_id=e.event_id
                WHERE e.event_id=?""", (canonical_event_id,)).fetchone()
            if selected_state is None:
                raise ValueError("selected quarantined event no longer exists")
            if int(selected_state["chain_reorg_locked"] or 0) == 1:
                raise ValueError("event was invalidated by chain reconciliation/reorganisation; identity resolution alone cannot restore chain canonicality")
            state = str(selected_state["reorg_status"] or "").upper()
            previous_decision = str(selected_state["last_decision"] or "").upper()
            quarantine_reason = str(selected_state["quarantine_reason"] or "")
            identity_only_reasons = {
                "legacy_duplicate_composite_identity",
            }
            if state == "ORPHANED" or previous_decision == "ORPHANED":
                raise ValueError("event was previously rejected/orphaned; a new identity-only resolution cannot restore it")
            if state == "REVIEW_REQUIRED" and quarantine_reason not in identity_only_reasons:
                raise ValueError("event requires chain review; identity resolution cannot establish chain canonicality")
            if state not in {"CANONICAL", "REVIEW_REQUIRED"}:
                raise ValueError(f"event has unsupported chain state {state!r}; refusing identity resolution")
            # No unresolved competing row may remain canonical.
            conn.execute("UPDATE whale_events SET canonical=0,reorg_status='ORPHANED',last_updated=? WHERE event_id IN (SELECT q.event_id FROM whale_identity_quarantine q JOIN whale_events e ON e.event_id=q.event_id WHERE e.network=? AND e.txid=? AND e.event_index=? AND e.block_hash IS ?)",
                         (now, network, txid, event_index, block_hash))
            conn.execute("UPDATE whale_events SET canonical=1,reorg_status='CANONICAL',last_updated=? WHERE event_id=?", (now, canonical_event_id))
            for event_id in group_ids:
                decision = "CANONICAL" if event_id == canonical_event_id else "ORPHANED"
                next_seq = int(conn.execute("SELECT COALESCE(MAX(resolution_seq),0)+1 FROM whale_identity_resolution_log").fetchone()[0])
                conn.execute("INSERT INTO whale_identity_resolution_log(resolution_id,event_id,network,decision,operator,evidence,created_at,identity_verified,resolution_seq) VALUES(?,?,?,?,?,?,?,0,?)",
                             (uuid.uuid4().hex, event_id, network, decision, operator.strip(), evidence.strip(), now, next_seq))
            conn.execute("UPDATE whale_alerts SET status='REVIEW_REQUIRED',revoked_at=NULL WHERE event_id=?", (canonical_event_id,))
            # Revoke alerts only for members of this exact block-hash-scoped group.
            losing_ids = sorted(group_ids - {canonical_event_id})
            if losing_ids:
                marks = ",".join("?" for _ in losing_ids)
                conn.execute(f"UPDATE whale_alerts SET status='REVOKED',revoked_at=? WHERE event_id IN ({marks}) AND status<>'REVOKED'",
                             [now, *losing_ids])
            self._rebuild_address_aggregates(conn, network)
            conn.commit()
            return {"network": network, "txid": txid, "event_index": event_index,
                    "block_hash": block_hash, "canonical_event_id": canonical_event_id,
                    "resolved_event_count": len(group_ids), "quarantine_records_preserved": True,
                    "operator": operator.strip(), "operator_identity_verified": False,
                    "audit_trust": "OPERATOR_LABEL_AND_EVIDENCE_ARE_UNVERIFIED_INPUTS",
                    "resolved_at": now}
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()


WhaleDatabase.resolve_quarantined_identity = _v19_resolve_quarantined_identity


def _v19_quarantine_status(self, event_id: str) -> dict:
    if not isinstance(event_id, str) or not event_id:
        raise ValueError("event_id must be non-empty text")
    with self._lock:
        conn = self._connect()
        try:
            q = conn.execute("SELECT * FROM whale_identity_quarantine WHERE event_id=?", (event_id,)).fetchone()
            e = conn.execute("SELECT canonical,reorg_status FROM whale_events WHERE event_id=?", (event_id,)).fetchone()
            logs = [dict(r) for r in conn.execute("SELECT decision,operator,evidence,created_at,identity_verified,resolution_seq AS sequence FROM whale_identity_resolution_log WHERE event_id=? ORDER BY resolution_seq", (event_id,)).fetchall()]
            return {"event_id": event_id, "quarantined": q is not None,
                    "quarantine": dict(q) if q else None,
                    "event_state": dict(e) if e else None,
                    "resolution_history": logs}
        finally:
            conn.close()


WhaleDatabase.get_quarantine_status = _v19_quarantine_status

# Publicly expose the explicit operator resolution without changing existing APIs.
def resolve_quarantined_identity(network: str, txid: str, event_index: str,
                                 canonical_event_id: str, *, block_hash: Optional[str] = None,
                                 operator: str, evidence: str) -> dict:
    return get_whale_tracker().db.resolve_quarantined_identity(
        network, txid, event_index, canonical_event_id, block_hash=block_hash,
        operator=operator, evidence=evidence)


def get_quarantine_status(event_id: str) -> dict:
    return get_whale_tracker().db.get_quarantine_status(event_id)


# v1.9: quarantine is a durable safety boundary; only explicit, audited operator
# resolution can restore a selected identity. Reconciliation handles absence only.


# ---------------------------------------------------------------------------
# WHALES v2.1 — exact transaction-group metadata and stable public exports
# ---------------------------------------------------------------------------
class TransactionGroupResults(list):
    """List-compatible transaction groups with metadata available even when empty.

    Existing callers can continue iterating, indexing, and testing truthiness as
    with a normal list. New callers can inspect ``result.metadata``.
    """
    def __init__(self, values=(), *, metadata=None):
        super().__init__(values)
        self.metadata = dict(metadata or {})


def _v21_db_transaction_groups(self, network: str, *, days: int = 7, limit: int = 100) -> list[dict]:
    """Group only events admitted by the shared trusted-analytics predicate."""
    network = _network(network)
    _strict_int(days, "days", 1, 3650)
    _strict_int(limit, "limit", 1, 1000)
    cutoff = int(time.time()) - days * 86400
    eligible = _quarantine_eligible_sql("e")
    where = f"e.network=? AND {eligible} AND e.timestamp IS NOT NULL AND e.timestamp>=?"
    params = (network, cutoff)
    with self._lock:
        conn = self._connect()
        try:
            matching_groups = int(conn.execute(
                f"SELECT COUNT(*) FROM (SELECT e.txid,COALESCE(NULLIF(e.asset_id,''),e.asset) AS asset_key "
                f"FROM whale_events e WHERE {where} GROUP BY e.txid,COALESCE(NULLIF(e.asset_id,''),e.asset))",
                params).fetchone()[0])
            rows = conn.execute(f"""SELECT e.network,e.txid,e.asset_id,e.asset,e.amount,e.amount_unit_status,
                    e.from_address,e.to_address,e.event_id,e.timestamp
                FROM whale_events e WHERE {where}
                ORDER BY e.timestamp DESC,e.event_id LIMIT 50001""", params).fetchall()
            query_truncated = len(rows) > 50000
            rows = rows[:50000]
            groups = {}
            for row in rows:
                key = (row["txid"], row["asset_id"] or row["asset"])
                item = groups.setdefault(key, {"network": network, "txid": row["txid"],
                    "asset": row["asset"], "asset_id": key[1], "event_count": 0,
                    "known_unit_event_count": 0, "unknown_unit_event_count": 0,
                    "amount": Decimal(0), "senders": set(), "recipients": set(),
                    "event_ids": set(), "timestamp": row["timestamp"]})
                item["event_count"] += 1
                item["event_ids"].add(row["event_id"])
                if row["from_address"]: item["senders"].add(row["from_address"])
                if row["to_address"]: item["recipients"].add(row["to_address"])
                if row["amount_unit_status"] == "KNOWN":
                    with localcontext() as ctx:
                        ctx.prec = 720
                        item["amount"] += _decimal(row["amount"], "stored amount")
                    item["known_unit_event_count"] += 1
                else:
                    item["unknown_unit_event_count"] += 1
            result = []
            for item in groups.values():
                complete = item["unknown_unit_event_count"] == 0
                result.append({"network": network, "txid": item["txid"], "asset": item["asset"],
                    "asset_id": item["asset_id"], "event_count": item["event_count"],
                    "known_unit_event_count": item["known_unit_event_count"],
                    "unknown_unit_event_count": item["unknown_unit_event_count"],
                    "aggregate_amount": str(item["amount"]) if complete else None,
                    "known_unit_aggregate_amount": str(item["amount"]),
                    "unique_senders": len(item["senders"]), "unique_recipients": len(item["recipients"]),
                    "timestamp": item["timestamp"],
                    "amount_completeness": "KNOWN_UNITS" if complete else "PARTIAL_UNKNOWN_UNITS",
                    "interpretation": "Sum of observed transfer-event amounts in this transaction and asset identity; not net flow and may include internal/change/contract-specific semantics."})
            result.sort(key=lambda x: (x["amount_completeness"] == "KNOWN_UNITS",
                Decimal(x["known_unit_aggregate_amount"]), x["txid"], x["asset_id"]), reverse=True)
            results_truncated = len(result) > limit
            result = result[:limit]
            metadata = {"query_truncated": query_truncated, "results_truncated": results_truncated,
                "query_row_limit": 50000, "returned_group_limit": limit,
                "matching_groups_before_limit": matching_groups,
                "matching_groups_count_complete": True,
                "rows_returned": len(rows)}
            for item in result:
                item.update(metadata)
            return TransactionGroupResults(result, metadata=metadata)
        finally:
            conn.close()

WhaleDatabase.transaction_groups = _v21_db_transaction_groups

# Public wildcard imports now expose the quarantine APIs introduced in v1.9/v2.0.
for _public_name in ("resolve_quarantined_identity", "get_quarantine_status", "TransactionGroupResults"):
    if _public_name not in __all__:
        __all__.append(_public_name)