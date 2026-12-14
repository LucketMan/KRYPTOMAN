"""
KRYPTOMAN AI — NEWS INTELLIGENCE
Version 5.3.3

Multi-source crypto news collection, article extraction,
Deterministic Python news analysis and local research archive

Python-only runtime: no LLM or model service is required.
Social collection is public and unauthenticated only; credentialed APIs and
Nostr WebSocket collection are disabled by policy. Core RSS/news collection
remains independent.
No trading orders are placed.
"""

from __future__ import annotations

import json
import ast
import copy
import codecs
import inspect
import re
import time
import hashlib
import sys
import os
import math
import threading
from contextlib import contextmanager
import urllib.parse
import urllib.error
import xml.etree.ElementTree as ET

from pathlib import Path
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime
from html import unescape
from html.parser import HTMLParser
from email.message import Message

# ============================================================
# SHARED HTTP COLLECTOR TRANSPORT
# ============================================================

HTTP_COLLECTOR_MODULE = "http_collector"
_HTTP_COLLECTOR = None
_HTTP_COLLECTOR_LOCK = threading.RLock()
_HTTP_COLLECTOR_OWNED = False
HTTP_ERROR_DIAGNOSTICS = {}
_NEWS_RUN_LOCK = threading.Lock()
_ARCHIVE_WRITE_LOCK = threading.RLock()
_SOURCE_STATUS_LOCK = threading.RLock()


def _record_http_error(url, status_code=0, error_kind="unknown", error=""):
    try:
        host = (urllib.parse.urlsplit(str(url)).hostname or "unknown").lower()
    except Exception:
        host = "unknown"
    key = f"{host}:{int(status_code or 0)}:{str(error_kind or 'unknown')[:80]}"
    with _HTTP_COLLECTOR_LOCK:
        item = HTTP_ERROR_DIAGNOSTICS.setdefault(
            key, {"host": host, "status_code": int(status_code or 0),
                  "error_kind": str(error_kind or "unknown"), "count": 0,
                  "last_error": ""}
        )
        item["count"] += 1
        item["last_error"] = str(error or "")[:240]


def _set_source_status(name, value):
    """Update one source diagnostic atomically."""
    with _SOURCE_STATUS_LOCK:
        LAST_SOURCE_STATUS[name] = value


def _source_status_snapshot():
    """Return a consistent defensive snapshot of source diagnostics."""
    with _SOURCE_STATUS_LOCK:
        return copy.deepcopy(LAST_SOURCE_STATUS)


class CollectorTransportError(urllib.error.URLError):
    """Transport failure returned by the shared HTTPCollector."""


class CollectorHTTPError(urllib.error.HTTPError):
    """HTTP status failure adapted to urllib's existing NEWS error contract."""


def configure_http_collector(collector=None):
    """Inject one shared HTTPCollector instance, or reset lazy construction.

    main.py can keep its existing run_news_intelligence(active_symbols=...)
    contract. The NEWS module owns one lazy singleton unless an instance is
    explicitly injected by the application.
    """
    global _HTTP_COLLECTOR, _HTTP_COLLECTOR_OWNED
    if collector is not None:
        required_methods = ("fetch_data", "get_statistics", "get_source_health", "close")
        missing_methods = [
            name for name in required_methods
            if not callable(getattr(collector, name, None))
        ]
        if missing_methods:
            raise TypeError(
                "Incompatible HTTPCollector; missing callable methods: "
                + ", ".join(missing_methods)
            )
        try:
            fetch_signature = inspect.signature(collector.fetch_data)
            fetch_signature.bind(
                "https://example.invalid/", max_retries=1,
                initial_delay=0.0, headers={}
            )
            inspect.signature(collector.get_statistics).bind()
            inspect.signature(collector.get_source_health).bind()
            inspect.signature(collector.close).bind()
        except (TypeError, ValueError) as error:
            raise TypeError(
                "Incompatible HTTPCollector method signature: " + str(error)
            ) from error
    with _HTTP_COLLECTOR_LOCK:
        old = _HTTP_COLLECTOR
        old_owned = _HTTP_COLLECTOR_OWNED
        _HTTP_COLLECTOR = collector
        _HTTP_COLLECTOR_OWNED = False
    if old is not None and old is not collector and old_owned:
        try:
            old.close()
        except Exception:
            pass
    return collector


def get_http_collector():
    """Return the single Collector used by every NEWS network source."""
    global _HTTP_COLLECTOR, _HTTP_COLLECTOR_OWNED
    with _HTTP_COLLECTOR_LOCK:
        if _HTTP_COLLECTOR is not None:
            return _HTTP_COLLECTOR
        # HTTPCollector is embedded below in this same physical module.
        _HTTP_COLLECTOR = HTTPCollector(
            timeout=15,
            total_timeout=90,
            max_response_bytes=MAX_RESPONSE_BYTES,
            request_interval=0.75,
            cache_ttl=60.0,
            stale_if_error=False,
            state_path=None,
        )
        _HTTP_COLLECTOR_OWNED = True
        return _HTTP_COLLECTOR


def close_http_collector():
    """Close the NEWS-owned transport; injected application instances remain owned by caller."""
    global _HTTP_COLLECTOR, _HTTP_COLLECTOR_OWNED
    with _HTTP_COLLECTOR_LOCK:
        collector = _HTTP_COLLECTOR
        owned = _HTTP_COLLECTOR_OWNED
        _HTTP_COLLECTOR = None
        _HTTP_COLLECTOR_OWNED = False
    if collector is None:
        return True
    if not owned:
        return True
    return bool(collector.close())


def _decode_response_text(body, content_type=""):
    """Decode an HTTP text body once, preserving declared encodings and BOMs."""
    if body is None:
        return ""
    if isinstance(body, str):
        return body
    if isinstance(body, memoryview):
        body = body.tobytes()
    if isinstance(body, bytearray):
        body = bytes(body)
    if not isinstance(body, bytes):
        return str(body)
    if not body:
        return ""

    # A BOM is authoritative and must be checked before HTTP charset hints.
    bom_encodings = (
        (codecs.BOM_UTF32_LE, "utf-32"),
        (codecs.BOM_UTF32_BE, "utf-32"),
        (codecs.BOM_UTF8, "utf-8-sig"),
        (codecs.BOM_UTF16_LE, "utf-16"),
        (codecs.BOM_UTF16_BE, "utf-16"),
    )
    for marker, encoding in bom_encodings:
        if body.startswith(marker):
            try:
                return body.decode(encoding, errors="replace")
            except (LookupError, UnicodeError):
                break

    candidates = []
    if content_type:
        message = Message()
        try:
            message["content-type"] = str(content_type)
            declared = message.get_content_charset()
            if declared:
                candidates.append(declared.strip())
        except (TypeError, ValueError):
            pass

    # Respect XML declarations when the server omits a charset.
    prefix = body[:512]
    xml_match = re.search(
        br"<\?xml[^>]*encoding\s*=\s*['\"]([A-Za-z0-9._-]+)['\"]",
        prefix,
        flags=re.IGNORECASE,
    )
    if xml_match:
        try:
            candidates.append(xml_match.group(1).decode("ascii"))
        except UnicodeError:
            pass

    # HTML pages frequently declare their charset in a meta tag.
    html_match = re.search(
        br"<meta[^>]+charset\s*=\s*['\"]?\s*([A-Za-z0-9._-]+)",
        prefix,
        flags=re.IGNORECASE,
    )
    if html_match:
        try:
            candidates.append(html_match.group(1).decode("ascii"))
        except UnicodeError:
            pass

    candidates.extend(("utf-8", "windows-1252", "latin-1"))
    tried = set()
    for encoding in candidates:
        key = str(encoding).lower()
        if key in tried:
            continue
        tried.add(key)
        try:
            codecs.lookup(encoding)
            return body.decode(encoding, errors="strict")
        except (LookupError, UnicodeError):
            continue

    return body.decode("utf-8", errors="replace")


def _validate_collector_result(result):
    """Validate the minimum FetchResult contract before NEWS consumes it."""
    required = ("success", "status_code", "content")
    missing = [name for name in required if not hasattr(result, name)]
    if missing:
        raise TypeError(
            "HTTPCollector.fetch_data returned an incompatible result; missing: "
            + ", ".join(missing)
        )
    if not isinstance(result.success, bool):
        raise TypeError("HTTPCollector result.success must be bool")
    status_code = result.status_code
    if isinstance(status_code, bool) or not isinstance(status_code, int):
        raise TypeError("HTTPCollector result.status_code must be an integer")
    if status_code < 0 or status_code > 599:
        raise TypeError("HTTPCollector result.status_code is outside 0..599")
    content = result.content
    if content is not None and not isinstance(content, (str, bytes)):
        raise TypeError("HTTPCollector result.content must be str, bytes, or None")
    if hasattr(result, "is_stale") and not isinstance(result.is_stale, bool):
        raise TypeError("HTTPCollector result.is_stale must be bool")
    return result


def _collector_fetch(url, headers=None, max_retries=3, timeout=None):
    """Perform a bounded request and normalize FetchResult/error semantics."""
    collector = get_http_collector()
    fetch_kwargs = {
        "max_retries": max_retries,
        "initial_delay": 1.5,
        "headers": headers,
    }
    # Embedded 5.3.3 supports per-call timeout overrides. Pass the override
    # when the installed collector exposes it; otherwise retain its configured
    # socket timeout rather than failing every NEWS request with TypeError.
    try:
        parameters = inspect.signature(collector.fetch_data).parameters
    except (TypeError, ValueError):
        parameters = {}
    if timeout is not None and "timeout" in parameters:
        fetch_kwargs["timeout"] = timeout
    result = collector.fetch_data(url, **fetch_kwargs)
    try:
        result = _validate_collector_result(result)
    except TypeError as error:
        _record_http_error(url, status_code=0, error_kind="invalid_collector_result", error=error)
        raise CollectorTransportError(str(error)) from error
    if result.success and not bool(getattr(result, "is_stale", False)) and result.content is not None:
        return result
    status = int(getattr(result, "status_code", 0) or 0)
    reason = getattr(result, "error", None) or getattr(result, "error_kind", None) or "HTTP fetch failed"
    if status:
        response_headers = Message()
        retry_after = getattr(result, "retry_after", None)
        if retry_after is not None:
            response_headers["Retry-After"] = str(retry_after)
        _record_http_error(
            getattr(result, "final_url", None) or url,
            status_code=status,
            error_kind=getattr(result, "error_kind", None) or "http_status",
            error=reason,
        )
        raise CollectorHTTPError(
            getattr(result, "final_url", None) or url,
            status,
            str(reason),
            response_headers,
            None,
        )
    _record_http_error(
        getattr(result, "final_url", None) or url,
        status_code=0,
        error_kind=getattr(result, "error_kind", None) or "transport_error",
        error=reason,
    )
    raise CollectorTransportError(str(reason))


def _fetch_text(url, headers=None, max_retries=3, timeout=None):
    result = _collector_fetch(url, headers=headers, max_retries=max_retries, timeout=timeout)
    content_type = result.content_type or ""
    body = _decode_response_text(result.content, content_type)
    return (
        body,
        result.final_url or url,
        content_type,
    )


def _decode_json_payload(body, expected_types=(dict,)):
    """Decode JSON and enforce the endpoint's documented top-level schema."""
    body = _decode_response_text(body)
    try:
        payload = json.loads(body)
    except (TypeError, ValueError) as error:
        raise RuntimeError(f"Invalid JSON response: {error}") from error
    if not isinstance(payload, expected_types):
        expected = ", ".join(item.__name__ for item in expected_types)
        raise RuntimeError(
            f"Unexpected JSON response type: expected {expected}, "
            f"received {type(payload).__name__}"
        )
    return payload


def _fetch_json(url, headers=None, max_retries=3, expected_types=(dict,), timeout=None):
    body, _, _ = _fetch_text(url, headers=headers, max_retries=max_retries, timeout=timeout)
    try:
        return _decode_json_payload(body, expected_types=expected_types)
    except RuntimeError as error:
        raise RuntimeError(f"{error} from {url}") from error


# Stable public compatibility API. Keep these wrappers thin so all callers use
# the same embedded HTTPCollector instance, retry policy, diagnostics and
# response validation.
def collectorfetch(url, headers=None, max_retries=3, timeout=None):
    """Fetch a URL and return the normalized FetchResult object."""
    return _collector_fetch(url, headers=headers, max_retries=max_retries, timeout=timeout)


def fetchtext(url, headers=None, max_retries=3, timeout=None):
    """Fetch and decode a text response; returns (text, final_url, content_type)."""
    return _fetch_text(url, headers=headers, max_retries=max_retries, timeout=timeout)


def fetchjson(url, headers=None, max_retries=3, expected_types=(dict,), timeout=None):
    """Fetch JSON and validate its top-level type."""
    return _fetch_json(
        url, headers=headers, max_retries=max_retries,
        expected_types=expected_types, timeout=timeout,
    )


def collectordiagnostics():
    """Return diagnostics for the embedded Collector and recent HTTP errors."""
    return _collector_diagnostics()

# ============================================================
# CONFIGURATION
# ============================================================

APP_NAME = "KRYPTOMAN AI — NEWS INTELLIGENCE"
# Semantic analysis uses deterministic Python rules.

REQUEST_TIMEOUT = 25
FEED_TIMEOUT = 12
ARTICLE_TIMEOUT = 15
MAX_FEED_ITEMS = 30
MAX_ARTICLES_PER_RUN = 40
MAX_SOCIAL_POSTS_PER_RUN = 80
SOCIAL_POST_SNAPSHOTS = {}  # Runtime-only engagement history; no post text is persisted.
SOCIAL_REQUEST_TIMEOUT = 12  # Timeout for public unauthenticated JSON endpoints.
FEED_DIAGNOSTICS = {}
FEED_FAILURES = {}  # Runtime-only retry backoff for persistently failing RSS endpoints.
FEED_DIAGNOSTICS_LOCK = threading.Lock()

# Per-domain article-fetch policy. It prevents concurrent workers from
# hammering publishers that return 403/429/5xx and permits a controlled retry.
ARTICLE_DOMAIN_STATE = {}
ARTICLE_DOMAIN_LOCKS = {}
ARTICLE_DOMAIN_GUARD = threading.Lock()
ARTICLE_DOMAIN_MIN_INTERVAL = 0.75
# Google News consent redirects are not publisher pages. One failed resolver
# attempt opens a process-local circuit breaker so dozens of wrappers cannot
# repeat the same doomed redirect chain during one collection cycle.
GOOGLE_NEWS_RESOLVER_LOCK = threading.RLock()
GOOGLE_NEWS_RESOLVER_COOLDOWN_UNTIL = 0.0
GOOGLE_NEWS_RESOLVER_COOLDOWN_SECONDS = 900.0
GOOGLE_NEWS_RESOLVER_CACHE = {}


class ArticleSourceCooldownError(Exception):
    """Raised when a publisher is temporarily cooling down after HTTP errors."""


def _article_domain_lock(host):
    with ARTICLE_DOMAIN_GUARD:
        lock = ARTICLE_DOMAIN_LOCKS.get(host)
        if lock is None:
            lock = threading.Lock()
            ARTICLE_DOMAIN_LOCKS[host] = lock
        return lock


def download_article_url(url, timeout=ARTICLE_TIMEOUT):
    """Fetch an article through the shared secure HTTPCollector.

    Retry limits, host pacing, 403/429 cooldown and transport security are
    centralized in HTTPCollector; NEWS does not run a second retry layer.
    """
    host = domain_of(url).lower()
    if not host:
        raise ArticleSourceCooldownError("invalid_publisher_host")
    try:
        return download_url(url, timeout=timeout)
    except urllib.error.HTTPError as error:
        if error.code in (403, 429):
            raise ArticleSourceCooldownError(
                f"publisher_http_{error.code}:{host}"
            ) from error
        raise

LAST_SOURCE_STATUS = {"rss": {}, "reddit": "not_checked", "x": "not_checked", "bluesky": "not_checked", "mastodon": "not_checked", "lemmy": "not_checked", "nostr": "policy_disabled_unsafe_websocket_transport", "hackernews": "not_checked", "stackexchange": "not_checked", "youtube": "not_checked", "discord": "not_checked", "social_diagnostics": {}, "social_rss": "not_checked"}
SOCIAL_SEEN_POSTS = {}  # Bounded process-local deduplication; no social content is persisted.
SOCIAL_MEMORY_LAST_SAVED = {}  # Per-asset hourly throttle for aggregate-only memory writes.
SOCIAL_SOURCE_CACHE = {}  # Runtime-only platform response cache; never persisted.
YOUTUBE_BATCH_CURSOR = 0
MODULE_VERSION = "4.1.3"
LAST_RUN_REPORT = {
    "module_version": MODULE_VERSION,
    "status": "not_run",
    "active_symbols": [],
    "symbol_source": None,
    "source_status": {},
    "counts": {},
    "memory": {},
    "last_run": None,
}


def get_last_run_report():
    """Return a defensive copy of the latest full collection/analysis report."""
    return json.loads(json.dumps(LAST_RUN_REPORT, ensure_ascii=False, default=str))


def _collector_diagnostics():
    with _HTTP_COLLECTOR_LOCK:
        collector = _HTTP_COLLECTOR
    if collector is None:
        return {"state": "not_initialized", "module": HTTP_COLLECTOR_MODULE}
    try:
        return {
            "state": "active",
            "sources": collector.get_source_health(),
            "statistics": collector.get_statistics(),
        }
    except Exception as error:
        return {"state": "diagnostic_error", "error": f"{type(error).__name__}: {error}"}


def get_news_source_status():
    """Return a consistent defensive copy of source and HTTP diagnostics."""
    source_snapshot = _source_status_snapshot()
    with _HTTP_COLLECTOR_LOCK:
        http_errors = copy.deepcopy(HTTP_ERROR_DIAGNOSTICS)
    return {
        "rss": source_snapshot.get("rss", {}),
        "reddit": source_snapshot.get("reddit", "not_checked"),
        "x": source_snapshot.get("x", "not_checked"),
        "bluesky": source_snapshot.get("bluesky", "not_checked"),
        "mastodon": source_snapshot.get("mastodon", "not_checked"),
        "lemmy": source_snapshot.get("lemmy", "not_checked"),
        "nostr": source_snapshot.get("nostr", "not_checked"),
        "hackernews": source_snapshot.get("hackernews", "not_checked"),
        "stackexchange": source_snapshot.get("stackexchange", "not_checked"),
        "youtube": source_snapshot.get("youtube", "not_checked"),
        "discord": source_snapshot.get("discord", "not_checked"),
        "social_diagnostics": source_snapshot.get("social_diagnostics", {}),
        "social_rss": source_snapshot.get("social_rss", "not_checked"),
        "http_collector": _collector_diagnostics(),
        "http_errors": http_errors,
    }


MAX_RESPONSE_BYTES = 8_000_000
ARTICLE_CHUNK_SIZE = 12000
FEED_WORKERS = 8
ARTICLE_WORKERS = 4
SOCIAL_QUERY_BATCH_SIZE = 5


# The running main.py remains authoritative. Standalone runs discover the
# live Bybit USDT perpetual universe and rank it by 24h turnover.
BYBIT_PUBLIC_BASE = "https://api.bybit.com"
MAX_ACTIVE_SYMBOLS = 30
ACTIVE_UNIVERSE_CACHE = {"symbols": [], "updated_at": 0.0, "source": "not_loaded"}
ACTIVE_UNIVERSE_CACHE_TTL = 300


def normalize_active_symbols(symbols):
    """Normalize Bybit USDT perpetual symbols, preserving input order."""
    if not isinstance(symbols, (list, tuple, set)):
        return []

    normalized = []
    seen = set()

    for value in symbols:
        if not isinstance(value, str):
            continue

        symbol = value.strip().upper()

        if not re.fullmatch(r"[A-Z0-9]{2,20}USDT", symbol):
            continue

        if symbol not in seen:
            seen.add(symbol)
            normalized.append(symbol)

        if len(normalized) >= 30:
            break

    return normalized


def fetch_bybit_active_symbols(limit=MAX_ACTIVE_SYMBOLS, force_refresh=False):
    """Discover live USDT linear perpetuals and rank by 24h turnover."""
    now = time.time()
    cached = ACTIVE_UNIVERSE_CACHE
    if (not force_refresh and now - float(cached.get("updated_at", 0)) < ACTIVE_UNIVERSE_CACHE_TTL):
        if cached.get("symbols"):
            return list(cached["symbols"][:limit]), "bybit_cached"
        if cached.get("last_error"):
            return [], "bybit_unavailable_cached"

    instruments = []
    cursor = ""
    try:
        for _ in range(10):
            params = {"category": "linear", "limit": 1000}
            if cursor:
                params["cursor"] = cursor
            url = BYBIT_PUBLIC_BASE + "/v5/market/instruments-info?" + urllib.parse.urlencode(params)
            payload = _fetch_json(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
            if payload.get("retCode") != 0:
                raise RuntimeError("Bybit instruments API: " + str(payload.get("retMsg", "unknown error")))
            result = payload.get("result") or {}
            instruments.extend(result.get("list") or [])
            cursor = result.get("nextPageCursor") or ""
            if not cursor:
                break

        tickers_url = BYBIT_PUBLIC_BASE + "/v5/market/tickers?category=linear"
        ticker_payload = _fetch_json(tickers_url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
        if ticker_payload.get("retCode") != 0:
            raise RuntimeError("Bybit tickers API: " + str(ticker_payload.get("retMsg", "unknown error")))
        turnover = {}
        for ticker in (ticker_payload.get("result") or {}).get("list") or []:
            try:
                turnover[str(ticker.get("symbol", "")).upper()] = float(ticker.get("turnover24h") or 0)
            except (TypeError, ValueError):
                turnover[str(ticker.get("symbol", "")).upper()] = 0.0

        eligible = []
        for item in instruments:
            symbol = str(item.get("symbol", "")).upper()
            if (item.get("status") == "Trading"
                    and item.get("contractType") == "LinearPerpetual"
                    and item.get("quoteCoin") == "USDT"
                    and item.get("settleCoin") == "USDT"
                    and str(item.get("deliveryTime", "0")) in {"", "0"}
                    and symbol.endswith("USDT")
                    and len(symbol) > 4):
                eligible.append((symbol, turnover.get(symbol, 0.0)))
        eligible.sort(key=lambda pair: pair[1], reverse=True)
        symbols = [symbol for symbol, _ in eligible[:max(1, min(int(limit), MAX_ACTIVE_SYMBOLS))]]
        if not symbols:
            raise RuntimeError("Bybit returned no eligible USDT perpetual symbols")
        ACTIVE_UNIVERSE_CACHE.update({
            "symbols": symbols,
            "updated_at": now,
            "source": "bybit_live",
            "last_error": None,
        })
        return symbols, "bybit_live_turnover_ranked"
    except Exception as error:
        ACTIVE_UNIVERSE_CACHE.update({
            "updated_at": now,
            "last_error": f"{type(error).__name__}: {error}",
        })
        if cached.get("symbols"):
            return list(cached["symbols"][:limit]), "bybit_stale_cache"
        return [], "bybit_unavailable"


def resolve_active_symbols(active_symbols=None):
    """Use main.py's live universe; otherwise discover it from public Bybit API."""
    if active_symbols is not None:
        normalized = normalize_active_symbols(active_symbols)
        if normalized:
            return normalized, "explicit_argument"
        if isinstance(active_symbols, (list, tuple, set)):
            return [], "explicit_empty_universe"

    for module_name in ("__main__", "main"):
        module = sys.modules.get(module_name)
        if module is not None:
            normalized = normalize_active_symbols(getattr(module, "SYMBOLS", None))
            if normalized:
                return normalized, f"runtime_{module_name}.SYMBOLS"

    return fetch_bybit_active_symbols()

# ============================================================
# NEWS RETENTION POLICY — INITIAL RULES
# ============================================================

NEWS_RETENTION_DAYS = {
    "breaking_news": 3,
    "market_events": 14,
    "general_news": 14,
    "regulation": 90,
    "security_incidents": 90,
    "fundamental_research": 180,
}

DEFAULT_NEWS_RETENTION_DAYS = 14

# Automatic deletion remains disabled until validation.
NEWS_AUTO_DELETE_ENABLED = False

BASE_DIR = Path(__file__).resolve().parent
ARCHIVE_PATH = BASE_DIR / "news_archive.jsonl"

USER_AGENT = (
    "KRYPTOMAN-AI-NewsResearch/3.2 "
    "(public news research; contact: research-bot)"
)


# ============================================================
# DISCOVERY SOURCES
# ============================================================

DIRECT_FEEDS = [
    "https://www.coindesk.com/arc/outboundfeeds/rss/",
    "https://cointelegraph.com/rss",
    "https://decrypt.co/feed",
    "https://cryptoslate.com/feed/",
    "https://www.theblock.co/rss.xml",
    "https://bitcoinmagazine.com/.rss/full/",
    "https://blog.ethereum.org/feed.xml",
    "https://zippfeed.com/en-US/rss.xml",
    "https://app.chaingpt.org/rssfeeds.xml",
    # Primary macro/regulatory sources (official feeds).
    "https://www.sec.gov/rss/news/press.xml",
    "https://www.federalreserve.gov/feeds/press_monetary.xml",
 ]

# Public community/forum RSS endpoints. These are treated as social context,
# not editorial verification. Reddit may rate-limit unauthenticated RSS; the
# official OAuth collector remains separately available when configured.
SOCIAL_RSS_FEEDS = [
    "https://bitcointalk.org/index.php?type=rss;action=.xml",
    "https://www.reddit.com/r/Bitcoin/.rss",
    "https://www.reddit.com/r/ethereum/.rss",
    "https://www.reddit.com/r/solana/.rss",
    "https://www.reddit.com/r/BitcoinMarkets/.rss",
    "https://www.reddit.com/r/CryptoCurrency/.rss",
    "https://www.reddit.com/r/defi/.rss",
]

# Google News RSS provides additional discovery.
# The resulting article still needs source and content checks.

DISCOVERY_QUERIES = [
    "cryptocurrency OR crypto OR blockchain",
    "Bitcoin OR BTC OR Ethereum OR ETH",
    "Solana OR XRP OR BNB OR Cardano OR TON",
    "altcoin OR token unlock OR crypto listing",
    "DeFi OR stablecoin OR tokenization OR RWA",
    "crypto regulation OR SEC OR MiCA",
    "crypto ETF OR institutional crypto investment",
    "crypto exchange hack OR exploit OR vulnerability",
    "crypto whale OR on-chain flows OR large transfer",
    "crypto derivatives OR funding rate OR liquidation",
    "Federal Reserve OR inflation OR dollar liquidity crypto",
    "crypto governance OR protocol upgrade OR hard fork",
    "crypto bankruptcy OR insolvency OR exchange risk",
    "Bitcoin mining OR Ethereum staking OR validator",
    "crypto treasury OR venture capital OR token launch",
    "memecoin OR meme coin OR meme token",
    "crypto trending tokens OR viral crypto token",
    "crypto social sentiment OR retail trader sentiment",
    "crypto influencer token promotion OR community hype",
    "crypto token unlock OR vesting cliff OR circulating supply",
    "crypto exchange listing OR delisting announcement",
    "crypto airdrop OR token generation event OR TGE",
    "crypto bridge exploit OR oracle attack OR governance attack",
    "crypto ETF flows OR spot ETF inflows OR outflows",
]

GOOGLE_NEWS_BASE = "https://news.google.com/rss/search"

# Domains are classified by provenance, not by popularity or search ranking.
# Official sources can directly substantiate statements about their own actions;
# media outlets still require independent corroboration for consequential claims.
PRIMARY_SOURCE_DOMAINS = {
    "sec.gov", "cftc.gov", "federalreserve.gov", "treasury.gov",
    "justice.gov", "occ.gov", "congress.gov", "europa.eu",
    "esma.europa.eu", "eba.europa.eu", "bis.org", "imf.org",
    "worldbank.org", "bybit.com", "binance.com", "coinbase.com",
    "kraken.com", "okx.com", "kucoin.com", "bitget.com", "gate.io",
    "circle.com", "tether.to", "ethereum.org", "blog.ethereum.org",
    "bitcoin.org", "solana.com", "ripple.com", "cardano.org",
    "chain.link", "uniswap.org", "aave.com", "avax.network",
    "arbitrum.io", "optimism.io", "near.org", "aptosfoundation.org",
    "sui.io", "cosmos.network", "polygon.technology",
}
TIER1_MEDIA_DOMAINS = {
    "reuters.com", "apnews.com", "bloomberg.com", "ft.com",
    "wsj.com", "cnbc.com", "bbc.com", "theguardian.com",
    "coindesk.com", "theblock.co", "dlnews.com", "cointelegraph.com",
    "decrypt.co", "bitcoinmagazine.com", "fortune.com", "forbes.com",
    "nytimes.com", "axios.com", "economist.com", "marketwatch.com",
    "businessinsider.com", "theinformation.com",
}
TIER2_CRYPTO_MEDIA_DOMAINS = {
    "cryptoslate.com", "crypto.news", "beincrypto.com", "blockworks.co",
    "cryptopotato.com", "newsbtc.com", "ambcrypto.com", "cryptonews.com",
    "bravenewcoin.com", "fxstreet.com", "benzinga.com", "thedefiant.io",
}


# Common full-name aliases. Ticker matching remains dynamic and is always
# restricted to the current Bybit USDT perpetual universe.
ASSET_NAME_ALIASES = {
    "BTC": ("bitcoin", "xbt"),
    "ETH": ("ethereum", "ether"),
    "SOL": ("solana",),
    "XRP": ("ripple",),
    "BNB": ("binance coin", "bnb chain"),
    "DOGE": ("dogecoin",),
    "ADA": ("cardano",),
    "AVAX": ("avalanche", "avalanche c-chain"),
    "LINK": ("chainlink",),
    "DOT": ("polkadot",),
    "STX": ("stacks",),
    "ENS": ("ethereum name service",),
    "TRX": ("tron",),
    "TON": ("toncoin", "the open network"),
    "SHIB": ("shiba inu",),
    "PEPE": ("pepe coin", "pepe token"),
    "BONK": ("bonk",),
    "WIF": ("dogwifhat", "dog wif hat"),
    "FLOKI": ("floki inu",),
    "BCH": ("bitcoin cash",),
    "LTC": ("litecoin",),
    "ETC": ("ethereum classic",),
    "ATOM": ("cosmos hub",),
    "NEAR": ("near protocol",),
    "APT": ("aptos",),
    "SUI": ("sui network",),
    "ARB": ("arbitrum",),
    "OP": ("optimism",),
    "INJ": ("injective",),
    "SEI": ("sei network",),
    "FIL": ("filecoin",),
    "ICP": ("internet computer",),
    "AAVE": ("aave protocol",),
    "UNI": ("uniswap",),
    "MKR": ("makerdao", "maker dao"),
    "CRV": ("curve finance",),
    "GRT": ("the graph",),
    "RENDER": ("render network",),
    "FET": ("fetch.ai", "fetch ai"),
    "TAO": ("bittensor",),
    "JUP": ("jupiter exchange",),
    "PYTH": ("pyth network",),
    "PENDLE": ("pendle finance",),
    "ONDO": ("ondo finance",),
    "RUNE": ("thorchain",),
    "JTO": ("jito",),
    "TIA": ("celestia",),
    "ORDI": ("ordinals",),
    "NOT": ("notcoin",),
    "HMSTR": ("hamster kombat",),
    "POPCAT": ("popcat",),
    "BOME": ("book of meme",),
    "MEW": ("cat in a dogs world",),
    "TURBO": ("turbo token",),
    "MOG": ("mog coin",),
}

AMBIGUOUS_TICKERS = {
    "ONE", "OP", "IN", "ON", "MOVE", "NEAR", "ATOM",
    "LINK", "DOT", "ARB", "APT", "SEI", "GAS", "MASK",
    "FIL", "ETC", "CAT", "HOME", "TIME", "HIGH", "LOW",
    "NOT", "SUI", "JUP", "UNI", "ACE", "ID", "API",
}


def parse_published_datetime(value):
    """Parse common RSS/Atom/ISO timestamps into timezone-aware UTC."""
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(
            str(value).strip().replace("Z", "+00:00")
        )
    except (ValueError, TypeError):
        try:
            parsed = parsedate_to_datetime(str(value).strip())
        except (ValueError, TypeError, OverflowError):
            return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    parsed = parsed.astimezone(timezone.utc)
    if parsed > datetime.now(timezone.utc) + timedelta(minutes=5):
        return None
    return parsed


def build_symbol_discovery_queries(active_symbols):
    """Build one targeted discovery query per currently selected Bybit asset."""
    queries = []
    for pair_symbol in normalize_active_symbols(active_symbols):
        ticker = pair_symbol[:-4]
        aliases = ASSET_NAME_ALIASES.get(ticker, ())
        terms = [f'"{ticker}"', f'"{pair_symbol}"']
        terms.extend(f'"{name}"' for name in aliases[:2])
        unique_terms = list(dict.fromkeys(terms))
        queries.append(
            "(" + " OR ".join(unique_terms) + ") "
            "(crypto OR cryptocurrency OR token OR blockchain OR trading)"
        )
    return queries


def _chunks(values, size):
    values = list(values)
    for index in range(0, len(values), size):
        yield values[index:index + size]


def collect_reddit_posts(active_symbols):
    """Disabled by KRYPTOMAN v3.0 source policy; no authenticated API calls."""
    return [], "policy_disabled_authenticated_or_paid_api"

def collect_x_posts(active_symbols):
    """Disabled by KRYPTOMAN v3.0 source policy; no authenticated API calls."""
    return [], "policy_disabled_authenticated_or_paid_api"

def _social_query_batches(active_symbols):
    batches = list(_chunks(normalize_active_symbols(active_symbols), SOCIAL_QUERY_BATCH_SIZE))
    return batches[:6]


def _social_terms_for_batch(batch, include_pair=True):
    terms = []
    for pair_symbol in batch:
        ticker = pair_symbol[:-4]
        terms.append(f'"{ticker}"' if len(ticker) <= 4 else ticker)
        if include_pair:
            terms.append(pair_symbol)
        aliases = ASSET_NAME_ALIASES.get(ticker, ())
        terms.extend(aliases[:1])
    return list(dict.fromkeys(term for term in terms if term))


def _public_json_request(
    url, timeout=SOCIAL_REQUEST_TIMEOUT, headers=None, expected_types=(dict,), max_retries=3
):
    request_headers = {
        "User-Agent": USER_AGENT,
        "Accept": "application/json",
    }
    if headers:
        request_headers.update(headers)
    return _fetch_json(
        url, headers=request_headers, expected_types=expected_types,
        timeout=timeout, max_retries=max_retries,
    )


def _social_post_record(platform, post_id, title, body, url, published, author="", community="", metrics=None, source=None):
    text_value = normalize_text(body or title)
    if not text_value or len(text_value) < 35 or not url:
        return None
    return {
        "title": normalize_text(title or text_value[:180])[:300],
        "url": normalize_url(url),
        "published_at": str(published or ""),
        "source": source or platform,
        "publisher_name": platform.title(),
        "description": text_value[:5000],
        "full_text": text_value[:12000],
        "content_type": "social_post",
        "social_media_type": "text",
        "social_platform": platform,
        "social_post_id": str(post_id or ""),
        "social_author": str(author or "")[:120],
        "social_community": str(community or "")[:120],
        "social_metrics": metrics if isinstance(metrics, dict) else {},
        "collected_at": utc_now(),
    }


def collect_bluesky_posts(active_symbols):
    """Public Bluesky search API; no account or token is required for reads."""
    posts, errors = [], 0
    for batch in _social_query_batches(active_symbols):
        terms = _social_terms_for_batch(batch)
        query = " OR ".join(terms[:12])
        params = urllib.parse.urlencode({"q": query, "limit": 100, "sort": "latest"})
        # Bluesky documents both public AppView hosts. Some network edges
        # Prefer the stable AppView hostname. The public.api alias can be
        # blocked or time out on some network edges; use it only as fallback.
        payload = None
        last_error = None
        for host in ("https://api.bsky.app", "https://public.api.bsky.app"):
            url = host + "/xrpc/app.bsky.feed.searchPosts?" + params
            try:
                payload = _public_json_request(url, timeout=8)
                break
            except Exception as error:
                last_error = error
        if payload is None:
            errors += 1
            print(f"[BLUESKY API WARNING] {type(last_error).__name__}: {last_error}")
            continue
        try:
            for item in payload.get("posts", []) or []:
                if not isinstance(item, dict):
                    continue
                record = item.get("record", {}) if isinstance(item.get("record"), dict) else {}
                author = item.get("author", {}) if isinstance(item.get("author"), dict) else {}
                uri = str(item.get("uri", ""))
                rkey = uri.rsplit("/", 1)[-1]
                handle = str(author.get("handle", ""))
                post_url = f"https://bsky.app/profile/{handle}/post/{rkey}" if handle and rkey else ""
                metrics = {
                    "likes": item.get("likeCount", 0),
                    "reposts": item.get("repostCount", 0),
                    "replies": item.get("replyCount", 0),
                    "quotes": item.get("quoteCount", 0),
                }
                post = _social_post_record(
                    "bluesky", uri, str(record.get("text", ""))[:220],
                    record.get("text", ""), post_url,
                    item.get("indexedAt") or record.get("createdAt"),
                    handle, "", metrics, "bsky.app",
                )
                if post:
                    posts.append(post)
        except Exception as error:
            errors += 1
            print(f"[BLUESKY RESPONSE WARNING] {type(error).__name__}: {error}")
    return posts, "available" if posts else ("api_error" if errors else "no_results")


def collect_mastodon_posts(active_symbols):
    """Search public statuses on configured Mastodon instances."""
    raw_instances = os.getenv(
        "MASTODON_INSTANCES",
        "https://mastodon.social,https://mastodon.online,https://fosstodon.org",
    )
    instances = [item.strip().rstrip("/") for item in raw_instances.split(",") if item.strip()][:4]
    posts, errors = [], 0
    # Public unauthenticated endpoint only. Never read or transmit tokens.
    headers = None
    for instance in instances:
        for batch in _social_query_batches(active_symbols):
            terms = _social_terms_for_batch(batch)
            query = " ".join(terms[:4])
            params = urllib.parse.urlencode({"q": query, "type": "statuses", "limit": 40})
            try:
                payload = _public_json_request(f"{instance}/api/v2/search?{params}", timeout=7, headers=headers)
                for item in payload.get("statuses", []) or []:
                    if not isinstance(item, dict):
                        continue
                    account = item.get("account", {}) if isinstance(item.get("account"), dict) else {}
                    content = normalize_text(item.get("content", ""))
                    metrics = {
                        "favourites": item.get("favourites_count", 0),
                        "reblogs": item.get("reblogs_count", 0),
                        "replies": item.get("replies_count", 0),
                    }
                    post = _social_post_record(
                        "mastodon", item.get("id"), content[:220], content,
                        item.get("url") or item.get("uri"), item.get("created_at"),
                        account.get("acct", ""), instance, metrics,
                        domain_of(instance),
                    )
                    if post:
                        posts.append(post)
            except Exception as error:
                errors += 1
                # Search is not enabled for full-text on every instance.
                print(f"[MASTODON WARNING] {instance}: {type(error).__name__}: {error}")
    return posts, "available" if posts else (
        "api_error_or_search_disabled" if errors else "no_results"
    )


def collect_lemmy_posts(active_symbols):
    """Public Lemmy federation search; instances are configurable."""
    raw_instances = os.getenv("LEMMY_INSTANCES", "https://lemmy.world,https://lemmy.ml")
    instances = [item.strip().rstrip("/") for item in raw_instances.split(",") if item.strip()][:4]
    posts, errors = [], 0
    for instance in instances:
        for batch in _social_query_batches(active_symbols):
            terms = _social_terms_for_batch(batch)
            query = " ".join(terms[:5])
            params = urllib.parse.urlencode({"q": query, "type_": "Posts", "sort": "New", "limit": 25})
            try:
                payload = _public_json_request(
                    f"{instance}/api/v3/search?{params}", timeout=7,
                    headers={"Accept": "application/json"},
                )
                for item in payload.get("posts", []) or []:
                    if not isinstance(item, dict):
                        continue
                    post_data = item.get("post", {}) if isinstance(item.get("post"), dict) else {}
                    creator = item.get("creator", {}) if isinstance(item.get("creator"), dict) else {}
                    community = item.get("community", {}) if isinstance(item.get("community"), dict) else {}
                    body = "\n".join(part for part in (post_data.get("name", ""), post_data.get("body", "")) if part)
                    post_id = post_data.get("id")
                    post_url = post_data.get("ap_id") or f"{instance}/post/{post_id}" if post_id else ""
                    metrics = {"score": post_data.get("score", 0), "comments": item.get("counts", {}).get("comments", 0)}
                    post = _social_post_record(
                        "lemmy", post_id, post_data.get("name", ""), body,
                        post_url, post_data.get("published"), creator.get("name", ""),
                        community.get("name", ""), metrics, domain_of(instance),
                    )
                    if post:
                        posts.append(post)
            except Exception as error:
                errors += 1
                print(f"[LEMMY WARNING] {instance}: {type(error).__name__}: {error}")
    return posts, "available" if posts else ("api_error" if errors else "no_results")


def collect_hackernews_posts(active_symbols):
    """Official Hacker News Firebase API; fetch recent/top stories and filter locally."""
    try:
        ids = []
        for endpoint, limit in (("newstories", 40), ("topstories", 20)):
            values = _public_json_request(
                f"https://hacker-news.firebaseio.com/v0/{endpoint}.json",
                timeout=6,
                expected_types=(list,),
            )
            ids.extend(
                item_id for item_id in values[:limit]
                if isinstance(item_id, int) and not isinstance(item_id, bool)
            )
        ids = list(dict.fromkeys(ids))[:60]
        from concurrent.futures import ThreadPoolExecutor
        def get_item(item_id):
            return _public_json_request(f"https://hacker-news.firebaseio.com/v0/item/{item_id}.json", timeout=6)
        with ThreadPoolExecutor(max_workers=8) as executor:
            items = list(executor.map(get_item, ids))
        terms = []
        for pair in normalize_active_symbols(active_symbols):
            ticker = pair[:-4]
            terms.extend([ticker.lower(), pair.lower()])
            terms.extend(alias.lower() for alias in ASSET_NAME_ALIASES.get(ticker, ())[:2])
        posts = []
        for item in items:
            if not isinstance(item, dict) or item.get("type") != "story" or item.get("deleted") or item.get("dead"):
                continue
            title = normalize_text(item.get("title", ""))
            body = normalize_text(item.get("text", ""))
            combined = f"{title} {body}".lower()
            if not any(re.search(r"(?<![a-z0-9])" + re.escape(term) + r"(?![a-z0-9])", combined) for term in terms if term):
                continue
            item_id = item.get("id")
            post = _social_post_record(
                "hackernews", item_id, title, f"{title}. {body}".strip(),
                item.get("url") or f"https://news.ycombinator.com/item?id={item_id}",
                datetime.fromtimestamp(item.get("time", 0), timezone.utc).isoformat() if item.get("time") else "",
                item.get("by", ""), "Hacker News",
                {"score": item.get("score", 0), "comments": item.get("descendants", 0)},
                "news.ycombinator.com",
            )
            if post:
                posts.append(post)
        return posts, "available" if posts else "no_results"
    except Exception as error:
        print(f"[HACKER NEWS WARNING] {type(error).__name__}: {error}")
        return [], "api_error"


def collect_stackexchange_posts(active_symbols):
    """Collect recent security/network incidents with one bounded query per site.

    Search results are filtered locally against incident and active-asset terms.
    This avoids the previous 15 sequential API calls while retaining the same
    public, unauthenticated source and the same conservative acceptance rules.
    """
    posts, errors = [], 0
    sites = ("bitcoin", "ethereum", "crypto")
    incident_pattern = re.compile(
        r"\b(?:exploit(?:ed)?|hack(?:ed)?|vulnerabilit(?:y|ies)|attack(?:ed)?|"
        r"drain(?:ed)?|stolen|compromis(?:ed|e)|outage|halt(?:ed)?|"
        r"chain split|reorg(?:anization)?|double[- ]spend|critical bug|"
        r"consensus failure|bridge exploit|protocol failure)\b",
        re.IGNORECASE,
    )
    active_pairs = normalize_active_symbols(active_symbols)
    active_patterns = []
    for pair in active_pairs:
        ticker = pair[:-4]
        active_patterns.append(re.compile(r"(?<![a-z0-9])" + re.escape(ticker.lower()) + r"(?![a-z0-9])"))
        for alias in ASSET_NAME_ALIASES.get(ticker, ()):
            if len(alias) >= 4:
                active_patterns.append(re.compile(r"(?<![a-z0-9])" + re.escape(alias.lower()) + r"(?![a-z0-9])"))

    cutoff = datetime.now(timezone.utc) - timedelta(days=7)
    seen_ids = set()
    for site in sites:
        params = urllib.parse.urlencode({
            "site": site, "sort": "creation", "order": "desc",
            "pagesize": 100, "filter": "withbody",
            "fromdate": int(cutoff.timestamp()),
        })
        try:
            payload = _public_json_request(
                "https://api.stackexchange.com/2.3/search/advanced?" + params,
                timeout=8, max_retries=1,
            )
            for item in payload.get("items", []) or []:
                if not isinstance(item, dict):
                    continue
                question_id = str(item.get("question_id") or "")
                if not question_id or question_id in seen_ids:
                    continue
                title = normalize_text(item.get("title", ""))
                body = normalize_text(item.get("body", ""))
                text_value = f"{title} {body}"
                if not incident_pattern.search(text_value):
                    continue
                if not any(pattern.search(text_value.lower()) for pattern in active_patterns):
                    continue
                created = item.get("creation_date")
                if not created:
                    continue
                published_dt = datetime.fromtimestamp(int(created), timezone.utc)
                if published_dt < cutoff:
                    continue
                score = int(item.get("score", 0) or 0)
                answers = int(item.get("answer_count", 0) or 0)
                severe = bool(re.search(r"\b(?:exploit|hacked|drained|stolen|attack|compromised)\b", text_value, re.I))
                if not (score >= (1 if severe else 3) or answers >= (1 if severe else 3)):
                    continue
                seen_ids.add(question_id)
                owner = item.get("owner", {}) if isinstance(item.get("owner"), dict) else {}
                post = _social_post_record(
                    "stackexchange", question_id, title, body,
                    item.get("link"), published_dt.isoformat(),
                    owner.get("display_name", ""), site,
                    {"score": score, "answers": answers, "views": item.get("view_count", 0)},
                    f"{site}.stackexchange.com",
                )
                if post:
                    post["social_class"] = "technical_security_intelligence"
                    post["market_sentiment_eligible"] = False
                    post["requires_independent_confirmation"] = True
                    posts.append(post)
        except Exception as error:
            errors += 1
            print(f"[STACKEXCHANGE WARNING] {site}: {type(error).__name__}: {error}")
    posts.sort(key=lambda item: parse_published_datetime(item.get("published_at")) or cutoff, reverse=True)
    return posts[:20], "available" if posts else ("api_error" if errors else "no_relevant_incidents")


def collect_discord_posts(active_symbols):
    """Disabled by KRYPTOMAN v3.0 source policy; no authenticated API calls."""
    return [], "policy_disabled_authenticated_or_paid_api"

def collect_nostr_posts(active_symbols):
    """Disabled until the relay transport has audited SSRF/IP pinning controls."""
    return [], "policy_disabled_unsafe_websocket_transport"


def collect_youtube_posts(active_symbols):
    """Disabled by KRYPTOMAN v3.0 source policy; no authenticated API calls."""
    return [], "policy_disabled_authenticated_or_paid_api"

SOCIAL_SOURCE_TTLS = {
    "bluesky": 180, "mastodon": 300, "lemmy": 300, "nostr": 600,
    "hackernews": 900, "stackexchange": 1800,
}

# Runtime allow-list: unauthenticated public collection only.
ACTIVE_SOCIAL_COLLECTORS = (
    "bluesky", "mastodon", "lemmy", "hackernews", "stackexchange",
)
DISABLED_SOCIAL_COLLECTORS = (
    "reddit_oauth", "x", "youtube", "discord", "nostr",
)


def _collect_social_cached(name, collector, active_symbols):
    now = time.time()
    for stale_key, stale_value in list(SOCIAL_SOURCE_CACHE.items()):
        if now - stale_value.get("fetched_at", 0) > max(3600, stale_value.get("ttl", 300) * 2):
            SOCIAL_SOURCE_CACHE.pop(stale_key, None)
    normalized_symbols = normalize_active_symbols(active_symbols)
    symbols_key = hashlib.sha256(",".join(normalized_symbols).encode("utf-8")).hexdigest()[:12]
    cache_key = f"{name}:{symbols_key}"
    cached = SOCIAL_SOURCE_CACHE.get(cache_key)
    ttl = SOCIAL_SOURCE_TTLS.get(name, 300)
    if isinstance(cached, dict) and now - cached.get("fetched_at", 0) < cached.get("ttl", ttl):
        return list(cached.get("posts", [])), "cached_" + str(cached.get("status", "unknown"))
    try:
        posts, status = collector(active_symbols)
    except Exception as error:
        print(f"[{name.upper()} COLLECTOR ERROR] {type(error).__name__}: {error}")
        return [], f"collector_error:{type(error).__name__}"
    # Cache even empty successful results briefly to avoid hammering APIs.
    cache_ttl = ttl if status not in {"api_error", "api_error_or_search_disabled", "api_error_or_nip50_unsupported"} else 60
    SOCIAL_SOURCE_CACHE[cache_key] = {
        "fetched_at": now,
        "posts": list(posts or [])[:500],
        "status": status,
        "ttl": cache_ttl,
    }
    return posts, status



def _social_platform_from_feed(feed_url):
    """Map a forum RSS endpoint to its actual platform, not its transport route."""
    host = (domain_of(feed_url) or "").lower().removeprefix("www.")
    if host == "reddit.com" or host.endswith(".reddit.com"):
        return "reddit"
    if host == "bitcointalk.org" or host.endswith(".bitcointalk.org"):
        return "bitcointalk"
    if host == "news.ycombinator.com":
        return "hackernews"
    return "forum_rss"

def collect_social_rss_posts(active_symbols):
    """Collect seven public forum/community RSS feeds as volatile context."""
    from concurrent.futures import ThreadPoolExecutor
    def fetch(feed_url):
        try:
            return feed_url, parse_feed(feed_url), None
        except Exception as error:
            return feed_url, [], f"{type(error).__name__}: {error}"
    posts = []
    results = []
    with ThreadPoolExecutor(max_workers=min(7, len(SOCIAL_RSS_FEEDS))) as executor:
        for feed_url, items, error in executor.map(fetch, SOCIAL_RSS_FEEDS):
            results.append({
                "feed": urllib.parse.urlsplit(feed_url).netloc,
                "status": "error" if error else "ok",
                "items": len(items),
                "error": error,
            })
            for item in items:
                item["content_type"] = "social_post"
                item["social_platform"] = _social_platform_from_feed(feed_url)
                item["social_collection_route"] = "social_rss"
                item["social_feed_domain"] = domain_of(feed_url)
                item["social_class"] = "community_discussion"
                item["social_post_id"] = article_id(item)
                item["full_text"] = str(item.get("description") or item.get("summary") or item.get("title") or "")
                item["social_author"] = str(item.get("author") or "")
                posts.append(item)
    _set_source_status("social_rss", {
        "feeds_configured": len(SOCIAL_RSS_FEEDS),
        "feeds_ok": sum(1 for x in results if x["status"] == "ok"),
        "feeds_failed": sum(1 for x in results if x["status"] != "ok"),
        "items_received": len(posts),
        "feed_results": results,
    })
    return posts, _source_status_snapshot().get("social_rss", {})


def _social_source_state(status, post_count=0):
    """Normalize source outcomes without conflating empty, disabled and failed."""
    if isinstance(status, dict):
        requested = int(status.get("feeds_configured", 0) or 0)
        ok = int(status.get("feeds_ok", 0) or 0)
        failed = int(status.get("feeds_failed", 0) or 0)
        if requested and ok == 0:
            return "unavailable"
        if failed:
            return "partial_success" if ok else "unavailable"
        return "success_with_data" if post_count else "success_no_matching_posts"
    raw = str(status or "unknown").strip().lower()
    if raw.startswith("cached_"):
        raw = raw[7:]
    if raw in {"policy_disabled_authenticated_or_paid_api", "policy_disabled_unsafe_websocket_transport"}:
        return "disabled_by_policy"
    if raw == "not_configured" or "not_configured" in raw:
        return "not_configured"
    if "dependency_missing" in raw:
        return "dependency_missing"
    if "429" in raw or "rate_limit" in raw or "rate_limited" in raw:
        return "rate_limited"
    if "403" in raw or "forbidden" in raw or "permission" in raw:
        return "access_denied"
    if "timeout" in raw:
        return "timeout"
    if raw in {"available", "ok", "success"}:
        return "success_with_data" if post_count else "success_empty"
    if raw in {"no_results", "no_relevant_incidents"}:
        return "success_no_matching_posts"
    if raw == "no_active_symbols":
        return "skipped_no_active_symbols"
    if "api_error" in raw or "collector_error" in raw or raw.endswith("_error"):
        return "unavailable"
    return "unknown"


def collect_social_posts(active_symbols):
    """Collect from accessible official/public APIs; never scrape private pages."""
    from concurrent.futures import ThreadPoolExecutor
    # Only public, unauthenticated collection methods are active here.
    # Reddit is collected through the public RSS feeds configured above;
    # X, YouTube, Discord and Reddit OAuth are deliberately not invoked.
    collectors = {
        "bluesky": collect_bluesky_posts,
        "mastodon": collect_mastodon_posts,
        "lemmy": collect_lemmy_posts,
        "hackernews": collect_hackernews_posts,
        "stackexchange": collect_stackexchange_posts,
    }
    if tuple(collectors) != ACTIVE_SOCIAL_COLLECTORS:
        raise RuntimeError("Active social collector registry violates source policy")
    results = {
        name: ([], "policy_disabled_unsafe_websocket_transport" if name == "nostr" else "policy_disabled_authenticated_or_paid_api")
        for name in DISABLED_SOCIAL_COLLECTORS
    }
    rss_posts, rss_status = collect_social_rss_posts(active_symbols)
    results["social_rss"] = (rss_posts, rss_status)
    with ThreadPoolExecutor(max_workers=min(10, len(collectors))) as executor:
        futures = {name: executor.submit(_collect_social_cached, name, func, active_symbols) for name, func in collectors.items()}
        for name, future in futures.items():
            try:
                posts, status = future.result()
            except Exception as error:
                posts, status = [], f"collector_error:{type(error).__name__}"
                print(f"[{name.upper()} COLLECTOR ERROR] {error}")
            results[name] = (posts, status)
            _set_source_status(name, status)

    combined = []
    seen_urls = set()
    seen_text_hashes = set()
    platform_post_counts = {name: 0 for name in results}
    now_utc = datetime.now(timezone.utc)
    for name, (items, _) in results.items():
        for post in items:
            url = normalize_url(post.get("url", ""))
            if not url or url in seen_urls:
                continue
            published_dt = parse_published_datetime(post.get("published_at"))
            if published_dt is None:
                continue
            max_age = timedelta(days=7) if post.get("social_class") == "technical_security_intelligence" else timedelta(hours=72)
            age = now_utc - published_dt
            if age < timedelta(minutes=-5) or age > max_age:
                continue
            body = normalize_text(post.get("full_text", ""))
            quality = assess_social_post_quality(
                body, post.get("social_platform") or name
            )
            if not quality.get("accepted"):
                continue
            post["collection_quality_score"] = quality["score"]
            post["collection_quality_flags"] = quality["flags"]
            text_hash = hashlib.sha256(body.casefold().encode("utf-8")).hexdigest()
            if text_hash in seen_text_hashes:
                continue
            seen_urls.add(url)
            seen_text_hashes.add(text_hash)
            combined.append(post)
            actual_platform = str(post.get("social_platform") or name).strip().lower()
            platform_post_counts.setdefault(actual_platform, 0)
            platform_post_counts[actual_platform] += 1
    combined.sort(
        key=lambda item: parse_published_datetime(item.get("published_at")) or datetime.min.replace(tzinfo=timezone.utc),
        reverse=True,
    )
    status = {name: value[1] for name, value in results.items()}
    for disabled_name in ("x", "youtube", "discord"):
        _set_source_status(disabled_name, "policy_disabled_authenticated_or_paid_api")
    # Keep every disabled source explicit in diagnostics. In particular,
    # Nostr must not appear as not_checked after being deliberately disabled.
    _set_source_status("nostr", "policy_disabled_unsafe_websocket_transport")
    _set_source_status("reddit", "public_rss_only_oauth_disabled")
    source_states = {}
    for name, value in results.items():
        if name == "social_rss":
            accepted_count = sum(
                1 for post in combined
                if post.get("social_collection_route") == "social_rss"
            )
        else:
            accepted_count = sum(
                1 for post in combined
                if str(post.get("social_platform") or "").lower() == name
                and not post.get("social_collection_route")
            )
        source_states[name] = {
            "state": _social_source_state(value[1], len(value[0])),
            "posts_before_filter": len(value[0]),
            "posts_after_filter": accepted_count,
            "raw_status": value[1],
        }
    status["posts_collected"] = len(combined)
    status["platforms_with_results"] = sum(1 for count in platform_post_counts.values() if count)
    status["platform_post_counts"] = platform_post_counts
    status["rejected_as_stale_or_low_quality"] = sum(len(value[0]) for value in results.values()) - len(combined)
    _set_source_status("social_diagnostics", {
        "posts_collected": status["posts_collected"],
        "platforms_with_results": status["platforms_with_results"],
        "platform_post_counts": dict(platform_post_counts),
        "source_states": source_states,
        "collection_routes": {
            name: {
                "status": value[1],
                "items_before_filter": len(value[0]),
            }
            for name, value in results.items()
        },
        "rss_feed_results": _source_status_snapshot().get("social_rss", {}).get("feed_results", []),
        "rejected_as_stale_or_low_quality": status["rejected_as_stale_or_low_quality"],
    })
    return combined[:MAX_SOCIAL_POSTS_PER_RUN], status


# ============================================================
# BASIC UTILITIES
# ============================================================

def utc_now():
    return datetime.now(timezone.utc).isoformat()


def normalize_text(value):
    value = _decode_response_text(value)
    value = re.sub(r"<[^>]+>", " ", value)
    value = re.sub(r"\s+", " ", value)
    return value.strip()


def normalize_url(url):
    if not isinstance(url, str) or not url.strip():
        return ""

    try:
        parsed = urllib.parse.urlsplit(url.strip())

        scheme = parsed.scheme.lower()

        if scheme not in ("http", "https"):
            return ""

        # Reject credentials embedded in URLs.
        if parsed.username is not None or parsed.password is not None:
            return ""

        hostname = parsed.hostname

        if not hostname:
            return ""

        hostname = hostname.rstrip(".").lower()
        hostname = re.sub(r"^www\.", "", hostname)

        # Reject localhost and local-only hostnames.
        if (
            hostname == "localhost"
            or hostname.endswith(".localhost")
            or hostname.endswith(".local")
        ):
            return ""

        # Validate explicit ports.
        port = parsed.port

        if port is not None and not 1 <= port <= 65535:
            return ""

        # Reject non-public IP addresses.
        try:
            import ipaddress

            ip = ipaddress.ip_address(hostname)

            if not ip.is_global:
                return ""

        except ValueError:
            pass

        # Remove common tracking parameters.
        tracking_prefixes = (
            "utm_", "fbclid", "gclid", "mc_cid", "mc_eid"
        )

        query = urllib.parse.parse_qsl(
            parsed.query,
            keep_blank_values=True
        )

        query = [
            (key, value)
            for key, value in query
            if not key.lower().startswith(tracking_prefixes)
        ]

        canonical_host = f"[{hostname}]" if ":" in hostname and not hostname.startswith("[") else hostname
        if port is not None:
            canonical_host = f"{canonical_host}:{port}"

        return urllib.parse.urlunsplit((
            scheme,
            canonical_host,
            parsed.path.rstrip("/"),
            urllib.parse.urlencode(query),
            "",
        ))

    except (ValueError, TypeError):
        return ""

def article_id(article):
    url = normalize_url(article.get("url", ""))

    # Prefer a stable original URL when available.
    original_url = normalize_url(
        article.get("original_url", "")
    )

    identity = original_url or url

    if not identity:
        title = str(article.get("title", "")).lower().strip()
        identity = title

    return hashlib.sha256(
        identity.encode("utf-8")
    ).hexdigest()

# ============================================================
# NEWS RETENTION CLASSIFICATION
# ============================================================

def classify_news_retention(article):
    analysis = article.get("analysis", {})
    if not isinstance(analysis, dict):
        analysis = {}

    title = str(article.get("title", "")).lower()

    text = " ".join([
        title,
        str(article.get("description", "")),
        str(article.get("full_text", "")),
        str(analysis.get("summary", "")),
    ]).lower()

    # Check genuinely urgent events first.
    urgent_markers = (
        "breaking",
        "just announced",
        "just approved",
        "urgent",
        "developing",
    )

    urgent_events = (
        "trading halted",
        "withdrawals suspended",
        "exchange suspended withdrawals",
        "emergency pause",
        "emergency upgrade",
        "liquidation cascade",
        "major exploit",
        "major outage",
    )

    if (
        any(marker in title for marker in urgent_markers)
        and any(event in text for event in urgent_events)
    ):
        return {
            "category": "breaking_news",
            "retention_days": NEWS_RETENTION_DAYS["breaking_news"],
        }

    categories = [
        (
            "security_incidents",
            (
                "hack", "hacked", "exploit", "vulnerability",
                "security breach", "stolen funds",
                "stolen recovery phrases", "seed phrase",
                "private key", "wallet drain",
            ),
        ),
        (
            "regulation",
            (
                "regulation", "regulatory", "mica",
                "court ruling", "legislation",
                "sec ", "lawsuit", "legal battle",
            ),
        ),
        (
            "fundamental_research",
            (
                "protocol upgrade", "hard fork",
                "mainnet launch", "institutional adoption",
                "etf approval", "dao approval",
            ),
        ),
        (
            "market_events",
            (
                "liquidation", "funding rate",
                "whale transfer", "exchange outflow",
                "exchange inflow", "convertible bonds",
                "share buyback",
            ),
        ),
    ]

    for category, keywords in categories:
        if any(keyword in text for keyword in keywords):
            return {
                "category": category,
                "retention_days": NEWS_RETENTION_DAYS[category],
            }

    return {
        "category": "general_news",
        "retention_days": NEWS_RETENTION_DAYS["general_news"],
    }

# ============================================================
# NEWS RETENTION — DRY RUN, NO DELETION
# ============================================================

def preview_news_retention():
    from collections import Counter
    from datetime import timedelta
    from email.utils import parsedate_to_datetime

    now = datetime.now(timezone.utc)
    future_tolerance = timedelta(minutes=5)

    checked = 0
    skipped = 0
    records_with_url = 0
    url_counts = Counter()
    unique_articles = {}

    print("\n" + "=" * 70)
    print("KRYPTOMAN AI — NEWS RETENTION DRY RUN")
    print("READ ONLY — NO RECORDS WILL BE DELETED")
    print("=" * 70)

    try:
        with ARCHIVE_PATH.open("r", encoding="utf-8") as archive:
            for line_number, line in enumerate(archive, start=1):
                if not line.strip():
                    continue

                try:
                    article = json.loads(line)

                    if not isinstance(article, dict):
                        skipped += 1
                        continue

                except (json.JSONDecodeError, TypeError):
                    skipped += 1
                    continue

                checked += 1

                raw_url = (
                    article.get("original_url")
                    or article.get("url")
                    or article.get("link")
                    or article.get("article_url")
                    or article.get("source_url")
                )

                normalized_url = normalize_url(raw_url)

                if normalized_url:
                    records_with_url += 1
                    url_counts[normalized_url] += 1
                    identity = normalized_url
                else:
                    identity = article_id(article)

                date_candidates = [
                    article.get("published_at"),
                    article.get("page_published_at"),
                    article.get("collected_at"),
                    article.get("processed_at"),
                ]

                article_date = None
                date_source = None

                for date_value in date_candidates:
                    if not date_value:
                        continue

                    try:
                        date_text = str(date_value).strip()

                        try:
                            parsed_date = datetime.fromisoformat(
                                date_text.replace("Z", "+00:00")
                            )
                        except ValueError:
                            parsed_date = parsedate_to_datetime(
                                date_text
                            )

                        if parsed_date.tzinfo is None:
                            parsed_date = parsed_date.replace(
                                tzinfo=timezone.utc
                            )
                        else:
                            parsed_date = parsed_date.astimezone(
                                timezone.utc
                            )

                        if parsed_date > now + future_tolerance:
                            continue

                        article_date = parsed_date
                        date_source = date_value
                        break

                    except (
                        ValueError,
                        TypeError,
                        OverflowError,
                    ):
                        continue

                if article_date is None:
                    skipped += 1

                existing = unique_articles.get(identity)

                if existing is None or (
                    article_date is not None
                    and (
                        existing["date"] is None
                        or article_date > existing["date"]
                    )
                ):
                    unique_articles[identity] = {
                        "article": article,
                        "date": article_date,
                        "line": line_number,
                        "date_source": date_source,
                    }

    except (OSError, UnicodeError) as error:
        print(
            "\n[ARCHIVE READ ERROR] "
            f"{type(error).__name__}: {error}"
        )
        print("Retention preview aborted. No archive changes made.")
        print("=" * 70)
        return

    category_counts = Counter()
    expired_unique = 0
    candidate_examples = []

    for item in unique_articles.values():
        article = item["article"]
        article_date = item["date"]

        if article_date is None:
            continue

        retention = classify_news_retention(article)

        age_days = (
            now - article_date
        ).total_seconds() / 86400

        if age_days > retention["retention_days"]:
            expired_unique += 1
            category_counts[retention["category"]] += 1

            if len(candidate_examples) < 10:
                candidate_examples.append(
                    (
                        item["line"],
                        retention["category"],
                        age_days,
                        retention["retention_days"],
                        str(article.get("title", "Untitled")),
                    )
                )

    print(f"Records checked: {checked}")
    print(f"Records with URL: {records_with_url}")
    print(f"Unique article identities: {len(unique_articles)}")

    duplicate_count = sum(
        count - 1
        for count in url_counts.values()
        if count > 1
    )

    print(f"Duplicate records by normalized URL: {duplicate_count}")
    print(f"Unique articles past retention limit: {expired_unique}")
    print(f"Records skipped / missing valid date: {skipped}")

    if category_counts:
        print("\nExpired candidates by category:")

        for category, count in sorted(category_counts.items()):
            print(f"  {category}: {count}")

    if candidate_examples:
        print("\nSample candidates (maximum 10):")

        for line, category, age, limit, title in candidate_examples:
            print(
                f"  Line {line} | {category} | "
                f"{age:.1f} days old | limit {limit} days"
            )
            print(f"    {title[:150]}")

    print("-" * 70)
    print("READ ONLY: archive unchanged; nothing was deleted.")
    print("=" * 70)

def domain_of(url):
    try:
        return urllib.parse.urlsplit(url).hostname or ""
    except ValueError:
        return ""


def _domain_matches(host, domain):
    host = str(host or "").lower().strip().rstrip(".")
    domain = str(domain or "").lower().strip().rstrip(".")
    host = re.sub(r"^www\.", "", host)
    return bool(host and domain and (host == domain or host.endswith("." + domain)))


def classify_source_domain(value):
    """Classify provenance conservatively; this is not a truth guarantee."""
    host = domain_of(value) if "://" in str(value or "") else str(value or "")
    host = re.sub(r"^www\.", "", host.lower().strip().rstrip("."))
    if not host:
        return {"tier": "unknown", "score": 0.20, "primary": False}
    if any(_domain_matches(host, item) for item in PRIMARY_SOURCE_DOMAINS):
        return {"tier": "primary_source", "score": 0.95, "primary": True}
    if any(_domain_matches(host, item) for item in TIER1_MEDIA_DOMAINS):
        return {"tier": "tier1_media", "score": 0.82, "primary": False}
    if any(_domain_matches(host, item) for item in TIER2_CRYPTO_MEDIA_DOMAINS):
        return {"tier": "tier2_crypto_media", "score": 0.68, "primary": False}
    if host in {"reddit.com", "x.com", "twitter.com", "bsky.app", "mastodon.social", "lemmy.world", "nostr.band", "news.ycombinator.com", "discord.com"}:
        return {"tier": "social_or_community", "score": 0.30, "primary": False}
    return {"tier": "unclassified", "score": 0.35, "primary": False}

def resolve_google_news_url(url, expected_domain=""):
    """
    Resolve Google News wrappers to a verified public publisher URL.
    Return an empty string when the publisher cannot be verified.
    """

    original_url = normalize_url(url)

    if not original_url:
        return ""

    if domain_of(original_url).lower() != "news.google.com":
        return original_url

    expected = str(expected_domain or "").strip().lower()
    expected = re.sub(r"^www\.", "", expected)
    cache_key = (original_url, expected)
    global GOOGLE_NEWS_RESOLVER_COOLDOWN_UNTIL
    with GOOGLE_NEWS_RESOLVER_LOCK:
        cached_resolution = GOOGLE_NEWS_RESOLVER_CACHE.get(cache_key)
        if cached_resolution is not None:
            return cached_resolution

    def is_google_domain(hostname):
        hostname = hostname.lower().rstrip(".")
        hostname = re.sub(r"^www\.", "", hostname)

        return (
            hostname == "google.com"
            or hostname.endswith(".google.com")
            or re.search(r"(?:^|\.)google\.[a-z.]+$", hostname)
            is not None
            or hostname == "googleusercontent.com"
            or hostname.endswith(".googleusercontent.com")
            or hostname == "gstatic.com"
            or hostname.endswith(".gstatic.com")
            or hostname == "googleapis.com"
            or hostname.endswith(".googleapis.com")
        )

    def is_expected_publisher(candidate):
        candidate_domain = domain_of(candidate).lower()
        candidate_domain = re.sub(
            r"^www\.",
            "",
            candidate_domain,
        )

        if not candidate_domain or is_google_domain(candidate_domain):
            return False

        if expected:
            return (
                candidate_domain == expected
                or candidate_domain.endswith("." + expected)
            )

        return True

    def validate_candidate(candidate):
        candidate = urllib.parse.urljoin(
            original_url,
            unescape(str(candidate).strip()),
        )

        candidate = normalize_url(candidate)

        if not candidate:
            return ""

        if not is_safe_public_url(candidate):
            return ""

        if not is_expected_publisher(candidate):
            return ""

        return candidate

    # Newer Google News RSS links encode the publisher URL in a base64url
    # article token. Decode locally first; still validate host and expected
    # publisher before allowing extraction.
    try:
        parsed_google = urllib.parse.urlsplit(original_url)
        token = parsed_google.path.rstrip("/").split("/")[-1]
        if token and token not in {"rss", "articles"}:
            import base64
            padded = token + ("=" * (-len(token) % 4))
            decoded = base64.urlsafe_b64decode(padded.encode("ascii"))
            decoded_text = decoded.decode("utf-8", errors="ignore")
            for encoded_candidate in re.findall(r"https?://[^\s\x00\"'<>]+", decoded_text):
                resolved_candidate = validate_candidate(encoded_candidate.rstrip(".,);]"))
                if resolved_candidate:
                    with GOOGLE_NEWS_RESOLVER_LOCK:
                        GOOGLE_NEWS_RESOLVER_CACHE[cache_key] = resolved_candidate
                    print(f"[GOOGLE NEWS RESOLVED FROM TOKEN] {resolved_candidate}")
                    return resolved_candidate
    except Exception:
        pass

    # Serialize only the wrapper fallback. If Google sends the first request
    # into its consent redirect chain, all other wrappers are skipped until
    # cooldown expiry instead of repeating dozens of identical failures.
    with GOOGLE_NEWS_RESOLVER_LOCK:
        cached_resolution = GOOGLE_NEWS_RESOLVER_CACHE.get(cache_key)
        if cached_resolution is not None:
            return cached_resolution
        if time.monotonic() < GOOGLE_NEWS_RESOLVER_COOLDOWN_UNTIL:
            GOOGLE_NEWS_RESOLVER_CACHE[cache_key] = ""
            return ""
        try:
            page_html, final_url, _ = download_url(
                original_url,
                timeout=FEED_TIMEOUT,
                max_retries=1,
            )
        except Exception as error:
            error_text = f"{type(error).__name__}: {error}"
            if any(marker in error_text.lower() for marker in ("302", "redirect", "consent")):
                GOOGLE_NEWS_RESOLVER_COOLDOWN_UNTIL = time.monotonic() + GOOGLE_NEWS_RESOLVER_COOLDOWN_SECONDS
            GOOGLE_NEWS_RESOLVER_CACHE[cache_key] = ""
            print("[GOOGLE NEWS RESOLVE WARNING] " + error_text)
            return ""

    # First check the final URL after HTTP redirects.
    resolved_final_url = validate_candidate(final_url)

    if resolved_final_url:
        with GOOGLE_NEWS_RESOLVER_LOCK:
            GOOGLE_NEWS_RESOLVER_CACHE[cache_key] = resolved_final_url
        print(f"[GOOGLE NEWS RESOLVED] {resolved_final_url}")
        return resolved_final_url

    candidates = []

    # Extract Google's explicit publisher destination.
    data_pattern = re.compile(
        r"""data-n-au\s*=\s*(["'])(.*?)\1""",
        re.IGNORECASE | re.DOTALL,
    )

    for match in data_pattern.finditer(page_html):
        candidates.append(match.group(2))

    # Inspect canonical and Open Graph metadata.
    tag_pattern = re.compile(
        r"<(?:link|meta)\b[^>]*>",
        re.IGNORECASE | re.DOTALL,
    )

    attribute_pattern = re.compile(
        r"""([:\w-]+)\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+))""",
        re.IGNORECASE | re.DOTALL,
    )

    for tag_match in tag_pattern.finditer(page_html):
        tag = tag_match.group(0)
        attributes = {}

        for attribute_match in attribute_pattern.finditer(tag):
            name = attribute_match.group(1).lower()

            value = next(
                (
                    item
                    for item in attribute_match.groups()[1:]
                    if item is not None
                ),
                "",
            )

            attributes[name] = unescape(value.strip())

        tag_name = re.match(
            r"<\s*(link|meta)\b",
            tag,
            re.IGNORECASE,
        )

        if not tag_name:
            continue

        element_type = tag_name.group(1).lower()

        if element_type == "link":
            if attributes.get("rel", "").lower() == "canonical":
                href = attributes.get("href", "")

                if href:
                    candidates.append(href)

        elif element_type == "meta":
            property_name = (
                attributes.get("property")
                or attributes.get("name")
                or ""
            ).lower()

            if property_name == "og:url":
                content = attributes.get("content", "")

                if content:
                    candidates.append(content)

    # Accept only a public URL matching the expected publisher.
    for candidate in candidates:
        resolved_candidate = validate_candidate(candidate)

        if resolved_candidate:
            with GOOGLE_NEWS_RESOLVER_LOCK:
                GOOGLE_NEWS_RESOLVER_CACHE[cache_key] = resolved_candidate
            print(
                f"[GOOGLE NEWS RESOLVED] "
                f"{resolved_candidate}"
            )
            return resolved_candidate

    print(
        "[GOOGLE NEWS UNRESOLVED] "
        "Publisher URL could not be verified; article will be skipped."
    )

    return ""

# ============================================================
# HTML TEXT EXTRACTION FALLBACK
# ============================================================

class SimpleHTMLTextExtractor(HTMLParser):
    """Dependency-free fallback that excludes common navigation and ad blocks."""

    BLOCK_TAGS = {
        "p", "div", "article", "main", "section", "br",
        "h1", "h2", "h3", "h4", "li", "blockquote", "tr",
    }
    IGNORED_TAGS = {
        "script", "style", "noscript", "svg", "nav", "footer",
        "header", "form", "aside", "button", "iframe", "template",
    }
    VOID_TAGS = {
        "area", "base", "br", "col", "embed", "hr", "img", "input",
        "link", "meta", "param", "source", "track", "wbr",
    }
    NOISE_MARKERS = (
        "advert", "ad-container", "ad-slot", "sidebar", "related",
        "recommend", "comment", "social-share", "share-tools",
        "newsletter", "cookie", "consent", "breadcrumb", "paywall",
        "promo", "popup", "modal", "navigation", "menu", "footer",
        "header", "sponsored-content",
    )

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        # While inside an ignored subtree, track every nested tag so a nested
        # same-name element cannot prematurely end the ignored region.
        self.ignored_tags_stack = []

    def handle_starttag(self, tag, attrs):
        attrs_dict = {str(key).lower(): str(value or "") for key, value in attrs}
        class_id = " ".join((attrs_dict.get("class", ""), attrs_dict.get("id", ""))).lower()
        noise_block = any(marker in class_id for marker in self.NOISE_MARKERS)
        noise_block = noise_block or attrs_dict.get("aria-hidden", "").lower() == "true"
        noise_block = noise_block or attrs_dict.get("role", "").lower() in {"navigation", "complementary"}

        if self.ignored_tags_stack:
            if tag not in self.VOID_TAGS:
                self.ignored_tags_stack.append(tag)
            return

        if tag in self.IGNORED_TAGS or noise_block:
            if tag not in self.VOID_TAGS:
                self.ignored_tags_stack.append(tag)
            return

        if tag in self.BLOCK_TAGS:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if self.ignored_tags_stack:
            if tag in self.ignored_tags_stack:
                index = len(self.ignored_tags_stack) - 1 - self.ignored_tags_stack[::-1].index(tag)
                del self.ignored_tags_stack[index:]
            return
        if tag in self.BLOCK_TAGS:
            self.parts.append("\n")

    def handle_data(self, data):
        if not self.ignored_tags_stack:
            cleaned = data.strip()
            if cleaned:
                self.parts.append(cleaned)

    def get_text(self):
        return re.sub(r"\n{3,}", "\n\n", "\n".join(self.parts)).strip()

# ============================================================
# HTTP ACCESS
# ============================================================

def is_safe_public_url(url):
    """Cheap structural check only; Collector performs DNS pinning at connect time.

    This function deliberately does not resolve DNS itself, avoiding a separate
    check-then-connect DNS lookup. The actual request is always validated and
    pinned by HTTPCollector.
    """
    if not isinstance(url, str) or not url.strip():
        return False
    try:
        parsed = urllib.parse.urlsplit(url.strip())
        if parsed.scheme.lower() not in ("http", "https"):
            return False
        if not parsed.hostname or parsed.username is not None or parsed.password is not None:
            return False
        host = parsed.hostname.rstrip(".").lower()
        if host in {"localhost", "localhost.localdomain"} or host.endswith((".localhost", ".local")):
            return False
        if parsed.port is not None and not 1 <= parsed.port <= 65535:
            return False
        return True
    except (ValueError, TypeError, UnicodeError):
        return False


def download_url(url, timeout=REQUEST_TIMEOUT, max_retries=3):
    """Download text through the shared pinned-IP HTTPCollector."""
    if not is_safe_public_url(url):
        raise ValueError("Unsafe or invalid URL rejected")
    return _fetch_text(url, timeout=timeout, max_retries=max_retries)
    with GOOGLE_NEWS_RESOLVER_LOCK:
        GOOGLE_NEWS_RESOLVER_CACHE[original_url] = ""
    return ""


# ============================================================
# RSS / ATOM DISCOVERY
# ============================================================

def local_name(tag):
    return tag.rsplit("}", 1)[-1].lower()


def child_text(element, names):
    for child in element:
        if local_name(child.tag) not in names:
            continue

        value = "".join(child.itertext()).strip()

        if value:
            return value

    return ""


def parse_feed(feed_url):
    articles = []
    previous_failure = FEED_FAILURES.get(feed_url)
    if isinstance(previous_failure, dict):
        cooldown = float(previous_failure.get("cooldown", 300))
        elapsed = time.time() - float(previous_failure.get("failed_at", 0))
        if elapsed < cooldown:
            with FEED_DIAGNOSTICS_LOCK:
                FEED_DIAGNOSTICS[feed_url] = {
                    "status": "cooldown",
                    "error": previous_failure.get("error", "previous request failed"),
                    "articles": 0,
                    "retry_in_seconds": int(cooldown - elapsed),
                }
            return articles

    try:
        xml_text, final_url, _ = download_url(
            feed_url,
            timeout=FEED_TIMEOUT,
        )
        # The shared HTTP boundary has already decoded the XML bytes using
        # the declared charset. ElementTree rejects a Unicode string that
        # still contains an XML encoding declaration, so remove only that
        # declaration before parsing the decoded document.
        xml_text = re.sub(
            r"^\s*<\?xml[^?]*\?>",
            "",
            xml_text,
            count=1,
            flags=re.IGNORECASE,
        )
        root = ET.fromstring(xml_text)

    except Exception as error:
        code = getattr(error, "code", None)
        cooldown = 3600 if code == 403 else 900 if code == 429 else 300
        error_text = f"{type(error).__name__}: {error}"[:300]
        FEED_FAILURES[feed_url] = {
            "failed_at": time.time(),
            "cooldown": cooldown,
            "error": error_text,
        }
        with FEED_DIAGNOSTICS_LOCK:
            FEED_DIAGNOSTICS[feed_url] = {
                "status": "error",
                "error": error_text,
                "articles": 0,
                "retry_after_seconds": cooldown,
            }
        print(f"[FEED ERROR] {feed_url}: {error}")
        return articles

    FEED_FAILURES.pop(feed_url, None)
    for element in root.iter():
        tag = local_name(element.tag)

        if tag not in ("item", "entry"):
            continue

        title = child_text(element, {"title"})
        published = child_text(
            element,
            {"pubdate", "published", "updated", "date"}
        )

        description = ""

        for field_name in (
            "description",
            "summary",
            "encoded",
            "content",
        ):
            description = child_text(
                element,
                {field_name}
            )

            if description:
                break

        link = ""
        fallback_link = ""

        for child in element:
            if local_name(child.tag) != "link":
                continue

            href = child.attrib.get("href", "").strip()

            if href:
                rel = child.attrib.get(
                    "rel",
                    "alternate"
                ).strip().lower()

                if rel == "alternate":
                    link = href
                    break

                if not fallback_link and rel not in (
                    "self",
                    "enclosure"
                ):
                    fallback_link = href

            elif child.text and child.text.strip():
                if not fallback_link:
                    fallback_link = child.text.strip()

        if not link:
            link = fallback_link

        if link:
            link = urllib.parse.urljoin(final_url, link)

        publisher_name = ""
        publisher_url = ""

        for child in element:
            if local_name(child.tag) != "source":
                continue

            publisher_name = normalize_text(
                unescape("".join(child.itertext()))
            )

            source_url = child.attrib.get("url", "").strip()

            if not source_url:
                for source_child in child:
                    if local_name(source_child.tag) != "link":
                        continue

                    rel = source_child.attrib.get(
                        "rel",
                        "alternate"
                    ).strip().lower()

                    href = source_child.attrib.get(
                        "href",
                        ""
                    ).strip()

                    if href and rel == "alternate":
                        source_url = href
                        break

            if source_url:
                publisher_url = normalize_url(
                    urllib.parse.urljoin(
                        final_url,
                        source_url
                    )
                )

            break
        
        link = normalize_url(link)

        if not title or not link:
            continue

        title = normalize_text(unescape(title))
        description = normalize_text(
            unescape(description)
        )

        source_domain = (
            domain_of(publisher_url)
            or domain_of(link)
            or domain_of(final_url)
        )

        articles.append({
            "title": title,
            "url": link,
            "published_at": published,
            "source": source_domain,
            "publisher_name": publisher_name,
            "feed_url": feed_url,
            "description": description,
            "collected_at": utc_now(),
        })

        if len(articles) >= MAX_FEED_ITEMS:
            break

    with FEED_DIAGNOSTICS_LOCK:
        FEED_DIAGNOSTICS[feed_url] = {
            "status": "ok",
            "articles": len(articles),
        }
    return articles

def discovery_feed_url(query):
    params = urllib.parse.urlencode({
        "q": query,
        "hl": "en-US",
        "gl": "US",
        "ceid": "US:en",
    })

    return f"{GOOGLE_NEWS_BASE}?{params}"


def collect_articles(active_symbols=None):
    from concurrent.futures import ThreadPoolExecutor

    feeds = list(DIRECT_FEEDS)
    # Optional public RSS feeds let the operator add specialist forums,
    # project announcements, or a compliant Telegram/RSS bridge without
    # editing Python source. Keep this bounded and deduplicated.
    extra_feeds = [
        normalize_url(item.strip())
        for item in os.getenv("KRYPTOMAN_EXTRA_RSS_FEEDS", "").split(",")
        if item.strip()
    ]
    feeds.extend(item for item in extra_feeds if item and item not in feeds)
    feeds = feeds[:40]
    with FEED_DIAGNOSTICS_LOCK:
        FEED_DIAGNOSTICS.clear()

    queries = list(DISCOVERY_QUERIES)
    queries.extend(build_symbol_discovery_queries(active_symbols or []))
    feeds.extend(discovery_feed_url(query) for query in queries)

    found = []

    # Fetch feeds concurrently while preserving feed order.
    max_workers = FEED_WORKERS

    def safe_parse_feed(feed_url):
        try:
            return parse_feed(feed_url)
        except Exception as error:
            print(
                f"[FEED PROCESSING ERROR] "
                f"{feed_url}: {type(error).__name__}: {error}"
            )
            return []

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        for articles in executor.map(safe_parse_feed, feeds):
            found.extend(articles)

    unique = []
    seen_ids = set()
    seen_urls = set()
    seen_source_titles = set()

    for article in found:
        url = normalize_url(article.get("url", ""))

        if not url:
            continue

        identifier = article_id(article)

        source = str(
            article.get("source") or ""
        ).strip().lower()

        title = normalize_text(
            article.get("title", "")
        ).casefold()

        title = re.sub(r"\s+", " ", title).strip()
        title = re.sub(r"[^\w\s]", "", title)
        title = re.sub(r"\s+", " ", title).strip()

        source_title = (source, title)

        # Skip identical URLs and URL variants.
        if identifier in seen_ids or url in seen_urls:
            continue

        # Skip an exact normalized title from the same publisher.
        # Different publishers remain separate.
        if source and title and source_title in seen_source_titles:
            continue

        seen_ids.add(identifier)
        seen_urls.add(url)

        if source and title:
            seen_source_titles.add(source_title)

        unique.append(article)

    with FEED_DIAGNOSTICS_LOCK:
        diagnostics = dict(FEED_DIAGNOSTICS)
    failed_feeds = [
        {"feed": feed, "error": value.get("error", "unknown error")}
        for feed, value in diagnostics.items()
        if value.get("status") != "ok"
    ]
    _set_source_status("rss", {
        "feeds_requested": len(feeds),
        "feeds_ok": sum(1 for value in diagnostics.values() if value.get("status") == "ok"),
        "feeds_failed": len(failed_feeds),
        "feeds_cooling_down": sum(1 for value in diagnostics.values() if value.get("status") == "cooldown"),
        "failed_feeds": failed_feeds[:10],
        "articles_received": len(found),
        "unique_articles": len(unique),
    })
    return unique

# ============================================================
# FULL ARTICLE EXTRACTION
# ============================================================

class _MetaDescriptionParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.descriptions = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() != "meta":
            return
        values = {str(key).lower(): str(value or "") for key, value in attrs}
        name = (values.get("name") or values.get("property") or "").lower()
        if name in {"description", "og:description", "twitter:description"}:
            content = normalize_text(values.get("content", ""))
            if content:
                self.descriptions.append(content)


def _extract_meta_description(html):
    html = _decode_response_text(html)
    parser = _MetaDescriptionParser()
    try:
        parser.feed(html or "")
    except Exception:
        return ""
    return max(parser.descriptions, key=len) if parser.descriptions else ""


def _extract_structured_article_data(html):
    """Extract Article/NewsArticle JSON-LD without executing page scripts."""
    html = _decode_response_text(html)
    scripts = re.findall(
        r"<script\b[^>]*type=[\"']application/ld\+json[\"'][^>]*>(.*?)</script\s*>",
        html or "", flags=re.IGNORECASE | re.DOTALL,
    )
    candidates = []

    def walk(value):
        if isinstance(value, dict):
            kind = value.get("@type", "")
            kinds = kind if isinstance(kind, list) else [kind]
            if any(str(item).lower() in {"article", "newsarticle", "reportageNewsArticle".lower(), "blogposting"} for item in kinds):
                candidates.append(value)
            for child in value.values():
                walk(child)
        elif isinstance(value, list):
            for child in value:
                walk(child)

    for script in scripts[:20]:
        try:
            walk(json.loads(unescape(script.strip())))
        except (ValueError, TypeError):
            continue

    best_description = ""
    for item in candidates:
        body = item.get("articleBody") or item.get("text") or ""
        description = normalize_text(item.get("description") or "")
        if len(description) > len(best_description):
            best_description = description
        if isinstance(body, str):
            body = normalize_text(unescape(body))
            if len(body) >= 500:
                author = item.get("author") or ""
                if isinstance(author, dict):
                    author = author.get("name", "")
                elif isinstance(author, list):
                    author = ", ".join(str(x.get("name", "")) if isinstance(x, dict) else str(x) for x in author)
                return {
                    "text": body[:200000],
                    "title": normalize_text(item.get("headline") or item.get("name") or ""),
                    "author": normalize_text(author),
                    "published_at": str(item.get("datePublished") or item.get("dateCreated") or ""),
                    "description": description,
                }
    return {"description": best_description} if best_description else {}


def extract_article_text(url):
    try:
        html, final_url, content_type = download_article_url(
            url,
            timeout=ARTICLE_TIMEOUT,
        )

    except ArticleSourceCooldownError as error:
        return {
            "text": "",
            "final_url": url,
            "status": "source_cooldown",
            "extraction_method": "none",
            "error": str(error),
        }

    except urllib.error.HTTPError as error:
        status = f"http_error_{error.code}"

        print(f"[HTTP ERROR] {url}: HTTP {error.code}")

        return {
            "text": "",
            "final_url": url,
            "status": status,
            "extraction_method": "none",
            "error": f"HTTP {error.code}: {error.reason}",
        }

    except (urllib.error.URLError, TimeoutError, OSError) as error:
        print(f"[NETWORK ERROR] {url}: {error}")

        return {
            "text": "",
            "final_url": url,
            "status": "network_error",
            "extraction_method": "none",
            "error": str(error),
        }

    html = _decode_response_text(html, content_type)

    if "html" not in content_type.lower():
        return {
            "text": "",
            "final_url": final_url,
            "status": "not_html",
            "extraction_method": "none",
        }

    # Preferred extraction library.
    try:
        import trafilatura

        extracted = trafilatura.extract(
            html,
            output_format="json",
            with_metadata=True,
            include_comments=False,
            include_tables=True,
        )

        if extracted:
            document = json.loads(extracted)
            text = (document.get("text") or "").strip()

            if len(text) >= 500:
                return {
                    "text": text,
                    "final_url": final_url,
                    "status": "full_text_extracted",
                    "extraction_method": "trafilatura",
                    "title": document.get("title"),
                    "author": document.get("author"),
                    "published_at": document.get("date"),
                }

    except ImportError:
        pass

    except Exception as error:
        print(f"[EXTRACT WARNING] {url}: {error}")

    # Structured Article JSON-LD is often present even when generic HTML
    # extraction misses the main article body.
    try:
        structured = _extract_structured_article_data(html)
        if structured.get("text"):
            return {
                **structured,
                "final_url": final_url,
                "status": "full_text_extracted",
                "extraction_method": "json_ld_article_body",
            }
        if structured.get("description"):
            return {
                "text": "",
                "description": structured["description"],
                "final_url": final_url,
                "status": "metadata_snippet",
                "extraction_method": "json_ld_description",
            }
    except Exception as error:
        print(f"[JSON-LD EXTRACT WARNING] {url}: {error}")

    meta_description = _extract_meta_description(html)
    if len(meta_description) >= 50:
        return {
            "text": "",
            "description": meta_description[:2000],
            "final_url": final_url,
            "status": "metadata_snippet",
            "extraction_method": "meta_description",
        }

    # Optional Readability fallback can recover article containers on pages
    # where Trafilatura/JSON-LD did not return a sufficiently long body.
    try:
        from readability import Document
        from bs4 import BeautifulSoup

        readable_html = Document(html).summary(html_partial=True)
        readable_soup = BeautifulSoup(readable_html, "html.parser")
        readable_text = normalize_text(readable_soup.get_text(" ", strip=True))
        if len(readable_text) >= 500:
            return {
                "text": readable_text[:200000],
                "final_url": final_url,
                "status": "full_text_extracted",
                "extraction_method": "readability_article_fallback",
            }
    except ImportError:
        pass
    except Exception as error:
        print(f"[READABILITY EXTRACT WARNING] {url}: {type(error).__name__}: {error}")

    # Optional BeautifulSoup fallback. It is not required: when unavailable,
    # the dependency-free HTMLParser below remains the final fallback.
    try:
        from bs4 import BeautifulSoup

        soup = BeautifulSoup(html, "html.parser")
        for node in soup(["script", "style", "noscript", "svg", "nav", "footer",
                          "header", "form", "aside", "button", "iframe", "template"]):
            node.decompose()

        candidates = []
        for selector in ("article", "main", '[itemprop="articleBody"]',
                         ".article-body", ".article-content", ".post-content",
                         ".entry-content", ".story-body"):
            for node in soup.select(selector)[:4]:
                text_value = normalize_text(node.get_text(" ", strip=True))
                if len(text_value) >= 500:
                    candidates.append(text_value)

        if not candidates:
            paragraphs = [
                normalize_text(node.get_text(" ", strip=True))
                for node in soup.find_all("p")
            ]
            paragraph_text = normalize_text(" ".join(x for x in paragraphs if len(x) > 35))
            if len(paragraph_text) >= 500:
                candidates.append(paragraph_text)

        if candidates:
            best = max(candidates, key=len)
            if len(best) >= 500:
                return {
                    "text": best[:200000],
                    "final_url": final_url,
                    "status": "full_text_extracted",
                    "extraction_method": "beautifulsoup_article_fallback",
                }
    except ImportError:
        pass
    except Exception as error:
        print(f"[BS4 EXTRACT WARNING] {url}: {type(error).__name__}: {error}")

    # Final dependency-free fallback: less reliable than article-aware extraction.
    try:
        parser = SimpleHTMLTextExtractor()
        parser.feed(html)
        text = parser.get_text()

    except Exception as error:
        print(f"[FALLBACK EXTRACT ERROR] {url}: {error}")

        return {
            "text": "",
            "final_url": final_url,
            "status": "extraction_error",
            "extraction_method": "stdlib_html_parser",
            "error": str(error),
        }

    if len(text) >= 500:
        return {
            "text": text,
            "final_url": final_url,
            "status": "fallback_text_extracted",
            "extraction_method": "stdlib_html_parser",
        }

    return {
        "text": text,
        "final_url": final_url,
        "status": "incomplete_or_paywalled",
        "extraction_method": "fallback",
    }

# ============================================================
# DETERMINISTIC PYTHON NEWS ANALYSIS
# ============================================================

def split_article(text, chunk_size=ARTICLE_CHUNK_SIZE):
    text = _decode_response_text(text).strip()

    if not text:
        return []

    # Prefer splitting at paragraph boundaries.
    paragraphs = text.split("\n")
    chunks = []
    current = ""

    for paragraph in paragraphs:
        paragraph = paragraph.strip()

        if not paragraph:
            continue

        while len(paragraph) > chunk_size:
            if current:
                chunks.append(current)
                current = ""

            chunks.append(paragraph[:chunk_size])
            paragraph = paragraph[chunk_size:]

        if len(current) + len(paragraph) + 1 > chunk_size:
            if current:
                chunks.append(current)

            current = paragraph
        else:
            current = (
                current + "\n" + paragraph
                if current else paragraph
            )

    if current:
        chunks.append(current)

    return chunks


def clean_article_text(title, full_text):
    text = _decode_response_text(full_text)
    text = text.replace("\xa0", " ")
    text = re.sub(r"[\t\r ]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text).strip()

    if not text:
        return ""

    # Remove repeated page title.
    if title and title.strip():
        text = re.sub(
            re.escape(title.strip()),
            " ",
            text,
            count=3,
            flags=re.IGNORECASE,
        )

    # Remove common website interface text.
    boilerplate_patterns = [
        r"\bSubscribe to our newsletter\b",
        r"\bSign up for our newsletter\b",
        r"\bSubscribe now\b",
        r"\bAll rights reserved\b",
        r"\bCookie Policy\b",
        r"\bPrivacy Policy\b",
        r"\bTerms of Service\b",
        r"\bLatest News\b",
        r"\bBreaking News\b",
        r"\bFollow us on\b",
        r"\bJoin our community\b",
        r"\bDownload App\b",
        r"\bCopy URL\b",
        r"\bCopy link\b",
        r"\bShare this article\b",
        r"\bRead more\b",
        r"\bAdvertis(?:e|ement|ing)\b",
        r"\bSign in\b",
        r"\bLog in\b",
        r"\bPrefer us on Google\b",
        r"\bMake preferred on\b",
        r"\bShare Facebook X LinkedIn Reddit Email Telegram\b",
        r"\bFacebook X LinkedIn Reddit Email Telegram\b",
        r"\bSkip to content\b",
        r"(?m)^\s*Search\s*$",
        r"\bBy\s+[A-Z][A-Za-z.'’-]+(?:\s+[A-Z][A-Za-z.'’-]+){1,3}\s+Updated\s+[A-Z][a-z]+\s+\d{1,2},?\s+\d{4},?\s+\d{1,2}:\d{2}\s*[ap]\.?m\.?",
        r"\b(?:EDT|EST|UTC|GMT)\s+\d+\s+min(?:ute)?s?\s+read\b",
        r"\bEthereum Foundation Blog\b",
        r"\bEF Blog\b",
        r"\bThis post is available in \d+ languages?\s*:\s*English\b",
        r"\bPosted by\s+.{1,100}?\s+on\s+(?:Organizational|Events|Research\s*&\s*Development|Ecosystem Development)\b",
    ]
    for pattern in boilerplate_patterns:
        text = re.sub(
            pattern,
            " ",
            text,
            flags=re.IGNORECASE,
        )

     # Remove CoinDesk-style author and editor metadata.

    text = re.sub(
        r"\bBy\s+[A-Z][A-Za-z.'’-]+"
        r"(?:\s+[A-Z][A-Za-z.'’-]+){1,4}"
        r"\s*,?\s*AI Boost\s*\|\s*Edited by\s+"
        r"[A-Z][A-Za-z.'’-]+"
        r"(?:\s+[A-Z][A-Za-z.'’-]+){0,4}",
        " ",
        text,
        flags=re.IGNORECASE,
    )

    # Remove publication timestamps left after the byline.
    text = re.sub(
        r"\b(?:Published|Updated)\s+"
        r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|"
        r"May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|"
        r"Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)"
        r"\s+\d{1,2},?\s+\d{4}"
        r"(?:,\s*\d{1,2}:\d{2}\s*[ap]\.?m\.?)?",
        " ",
        text,
        flags=re.IGNORECASE,
    )

    # Remove author bylines only when followed by a date or separator.
    byline_pattern = (
        r"\bBy\s+"
        r"[A-Z][a-z]+(?:[-'][A-Z]?[a-z]+)?"
        r"(?:\s+[A-Z][a-z]+(?:[-'][A-Z]?[a-z]+)?){1,3}"
        r"(?=\s+(?:(?:January|February|March|April|May|June|July|"
        r"August|September|October|November|December)\s+\d{1,2}\b"
        r"|\d{1,2}\s+(?:January|February|March|April|May|June|July|"
        r"August|September|October|November|December)\b)"
        r"|\s*\|)"
    )

    text = re.sub(byline_pattern, " ", text)

    # Remove standalone English publication dates.
    month_date_pattern = (
        r"\b(?:January|February|March|April|May|June|July|"
        r"August|September|October|November|December)"
        r"\s+\d{1,2},?\s+\d{4}\b"
    )
    text = re.sub(month_date_pattern, " ", text)

    day_month_date_pattern = (
        r"\b\d{1,2}\s+(?:January|February|March|April|May|June|"
        r"July|August|September|October|November|December)"
        r"\s+\d{4}\b"
    )
    text = re.sub(day_month_date_pattern, " ", text)

    # Remove common embedded CSS and JavaScript fragments.
    text = re.sub(
        r"<style\b[^>]*>.*?</style>",
        " ",
        text,
        flags=re.IGNORECASE | re.DOTALL,
    )
    text = re.sub(
        r"<script\b[^>]*>.*?</script>",
        " ",
        text,
        flags=re.IGNORECASE | re.DOTALL,
    )
    text = re.sub(
        r"\b@media\s*\([^)]*\)\s*\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}",
        " ",
        text,
        flags=re.IGNORECASE,
    )

    # Remove obvious navigation-only fragments and common CSS declarations.
    navigation_terms = (
        "portfolio tracker",
        "editorial policy",
        "terms of use",
        "contact us",
        "magazines store",
        "download app",
        "facebook instagram",
        "youtube linkedin",
        "advertise editorial",
        "jobs terms",
        "hover effect for all buttons",
        "prefer-google-btn",
        "box-shadow:",
        "display: inline-block",
        "transform: translateY",
    )

    # Normalize whitespace before sentence processing.
    text = re.sub(r"\s+", " ", text).strip()

    if not text:
        return ""

    # Split into candidate sentences, preserving short meaningful sentences.
    sentences = re.split(
        r"(?<!Jan)(?<!Feb)(?<!Mar)(?<!Apr)"
        r"(?<!Jun)(?<!Jul)(?<!Aug)(?<!Sep)"
        r"(?<!Oct)(?<!Nov)(?<!Dec)"
        r"(?<=[.!?])\s+",
        text,
    )

    cleaned_sentences = []
    seen = set()

    # Identify repeated market-ticker widgets.
    price_pattern = re.compile(
        r"\b[A-Z]{2,10}\s+\$?\d+(?:,\d{3})*(?:\.\d+)?"
        r"\s*(?:%|[+-]\d+(?:\.\d+)?%)?",
        re.IGNORECASE,
    )

    for sentence in sentences:
        sentence = sentence.strip(" \t\n-–|•")
        sentence = re.sub(r"\s+", " ", sentence).strip()

        if not sentence:
            continue

        lowered = sentence.casefold()

        # Remove short navigation-only fragments.
        # Preserve longer sentences that may contain useful
        # market information alongside navigation wording.
        if (
            len(sentence.split()) <= 6
            and any(term in lowered for term in navigation_terms)
        ):
            continue

        if (
            "{" in sentence
            and "}" in sentence
            and any(
                marker in lowered
                for marker in (
                    "display:",
                    "padding:",
                    "margin:",
                    "box-shadow:",
                    "font-size:",
                    "border:",
                    "transform:",
                    "background:",
                )
            )
        ):
            continue

        # Remove ticker widgets containing many price entries.
        if len(price_pattern.findall(sentence)) >= 3:
            continue

        # Remove exact repeated sentences.
        normalized = lowered
        if normalized in seen:
            continue

        seen.add(normalized)
        cleaned_sentences.append(sentence)

    return " ".join(cleaned_sentences).strip()

def detect_flow_directions(text):
    """Extract explicitly reported flow direction without inferring price impact."""
    value = str(text or "").casefold()
    sentences = re.split(r"(?<=[.!?])\s+", value)
    phrase_groups = {
        "exchange_inflow": (
            "exchange inflow", "exchange inflows", "moved to an exchange",
            "moved to exchanges", "deposited to an exchange", "exchange deposits",
            "transferred to exchange", "transferred to exchanges",
        ),
        "exchange_outflow": (
            "exchange outflow", "exchange outflows", "moved from an exchange",
            "moved from exchanges", "withdrawn from an exchange", "exchange withdrawals",
            "transferred from exchange", "transferred from exchanges",
        ),
        "etf_inflow": ("etf inflow", "etf inflows", "spot etf inflows", "fund inflows"),
        "etf_outflow": ("etf outflow", "etf outflows", "spot etf outflows", "fund outflows"),
        "stablecoin_inflow": ("stablecoin inflow", "stablecoin inflows", "stablecoin deposits"),
        "stablecoin_outflow": ("stablecoin outflow", "stablecoin outflows", "stablecoin withdrawals"),
    }
    detected = []
    uncertain = []
    negation = re.compile(r"\b(?:not|no|never|denied|false|debunked|without evidence|no evidence of)\b")
    uncertainty = re.compile(r"\b(?:may|might|could|possibly|allegedly|reportedly|unconfirmed|unverified|rumou?r|speculation|suspected)\b")
    for key, phrases in phrase_groups.items():
        found = False
        maybe = False
        for sentence in sentences:
            for phrase in phrases:
                match = re.search(r"(?<!\w)" + re.escape(phrase) + r"(?!\w)", sentence)
                if not match:
                    continue
                context = sentence[max(0, match.start()-90):min(len(sentence), match.end()+90)]
                if negation.search(context):
                    maybe = True
                    continue
                if uncertainty.search(context):
                    maybe = True
                    continue
                found = True
                break
            if found:
                break
        if found:
            detected.append(key)
        elif maybe:
            uncertain.append(key)
    directions = {}
    for name, inflow, outflow in (
        ("exchange", "exchange_inflow", "exchange_outflow"),
        ("etf", "etf_inflow", "etf_outflow"),
        ("stablecoin", "stablecoin_inflow", "stablecoin_outflow"),
    ):
        has_in = inflow in detected
        has_out = outflow in detected
        directions[name] = "both" if has_in and has_out else "inflow" if has_in else "outflow" if has_out else "uncertain" if inflow in uncertain or outflow in uncertain else "not_detected"
    return {"detected": detected, "uncertain": uncertain, "directions": directions}


def analyze_article_offline(article, full_text, active_symbols=None):
    active_symbols, _ = resolve_active_symbols(active_symbols)
    title = str(article.get("title", "") or "")
    url = str(article.get("url", "") or "")
    source = str(article.get("source", "") or "")

    text = clean_article_text(title, full_text)

    if len(text) < 12:
        return {
            "status": "no_usable_article_text",
            "analysis_method": "offline_rule_based",
            "summary": "",
            "sentiment": "unknown",
            "sentiment_interpretation": (
                "article_language_only_not_market_direction"
            ),
            "sentiment_is_market_signal": False,
            "positive_keyword_count": 0,
            "negative_keyword_count": 0,
            "potential_market_impact": "unknown",
            "detected_impact_events": [],
            "unverified_impact_events": [],
            "event_detection_method": "phrase_matching_only",
            "event_verification_status": (
                "not_independently_verified"
            ),
            "mentioned_assets": [],
            "mentioned_symbols": [],
            "active_symbols": active_symbols,
            "reported_claims_unverified": [],
            "opinions_and_forecasts": [],
            "rumors_and_unverified_language": [],
            "rumor_language_detected": False,
            "opinion_language_detected": False,
            "source_domain": domain_of(url) or source,
            "source_heuristic_score": None,
            "source_tier_heuristic": "unclassified",
            "verification_status": "insufficient_text",
            "analyzed_at": utc_now(),
            "limitations": (
                "Insufficient readable article text after cleaning. "
                "No reliable content analysis was produced."
            ),
        }

    lowered = f"{title}. {text}".lower()

    def count_terms(terms, value):
        total = 0

        for term in terms:
            pattern = (
                r"(?<!\w)"
                + re.escape(term)
                + r"(?!\w)"
            )

            total += len(re.findall(pattern, value))

        return total

    # Lexical sentiment only.
    # This does not represent market direction or a trading signal.

    positive_terms = [
        "surged", "rally", "rose", "rises", "gain", "gains",
        "approved", "approval", "adoption", "bullish",
        "partnership", "launched", "record high", "growth",
        "recovery", "buyback", "investment",
    ]

    negative_terms = [
        "crashed", "fell", "falls", "drop", "drops", "decline",
        "hack", "hacked", "exploit", "fraud", "lawsuit",
        "ban", "banned", "bankruptcy", "bearish",
        "investigation", "breach", "losses", "sell-off",
        "rejected", "rejection",
    ]

    opinion_terms = [
        "may", "might", "could", "possibly", "likely",
        "unlikely", "expects", "expect", "predicts", "forecast",
        "believes", "analysts say", "price target", "outlook",
    ]

    rumor_terms = [
        "rumor", "rumour", "unconfirmed", "allegedly",
        "speculation", "reportedly", "sources say",
        "unverified", "it is rumored",
    ]

    positive_count = count_terms(positive_terms, lowered)
    negative_count = count_terms(negative_terms, lowered)
    opinion_count = count_terms(opinion_terms, lowered)
    rumor_count = count_terms(rumor_terms, lowered)

    if positive_count > negative_count * 1.5:
        sentiment = "positive"
    elif negative_count > positive_count * 1.5:
        sentiment = "negative"
    else:
        sentiment = "mixed_or_neutral"

    # Event detection is based on phrase matching.
    # A matched phrase is NOT proof that the event happened.
    # Independent source verification is not performed here.

    impact_event_groups = {
        "exchange_disruption": (
            "withdrawals suspended",
            "deposits suspended",
            "trading halted",
            "exchange outage",
            "exchange halted withdrawals",
            "exchange suspends withdrawals",
        ),
        "major_security_incident": (
            "major exploit",
            "security breach",
            "private keys compromised",
            "millions stolen",
            "funds drained",
            "protocol hacked",
            "exchange hacked",
        ),
        "solvency_event": (
            "filed for bankruptcy",
            "declared bankruptcy",
            "insolvency proceedings",
            "unable to meet withdrawals",
            "creditors filed",
        ),
        "stablecoin_depeg": (
            "stablecoin depegged",
            "stablecoin loses its peg",
            "lost its dollar peg",
            "depegging event",
        ),
        "regulatory_decision": (
            "court ruled",
            "court rejected",
            "sec approved",
            "sec rejected",
            "regulator approved",
            "regulator rejected",
            "regulatory ban takes effect",
        ),
        "etf_decision": (
            "spot etf approved",
            "spot etf rejected",
            "etf application approved",
            "etf application rejected",
            "etf launch approved",
        ),
        "monetary_policy": (
            "fed raises interest rates",
            "fed cuts interest rates",
            "fed holds interest rates",
            "federal reserve rate decision",
            "fomc rate decision",
        ),
        "protocol_disruption": (
            "mainnet halted",
            "network outage",
            "consensus failure",
            "block production halted",
            "emergency network shutdown",
        ),
        "liquidation_event": (
            "liquidation cascade",
            "mass liquidations",
            "record liquidations",
            "large scale liquidations",
        ),
        "token_listing_or_delisting": (
            "listed on bybit", "listed on binance", "token listing",
            "exchange listing", "will be delisted", "delisting announcement",
            "trading pairs will be removed",
        ),
        "token_unlock_or_supply_event": (
            "token unlock", "tokens unlocked", "vesting cliff",
            "unlock schedule", "circulating supply increased",
            "large token unlock",
        ),
        "token_launch_or_airdrop": (
            "token generation event", "token launch", "airdrop claim",
            "airdrop distribution", "mainnet token launch",
        ),
        "protocol_governance_or_upgrade": (
            "governance proposal passed", "protocol upgrade",
            "hard fork activated", "network upgrade activated",
            "validator upgrade",
        ),
        "institutional_or_fund_flow": (
            "etf inflows", "etf outflows", "institutional inflows",
            "institutional investment", "treasury purchased bitcoin",
            "large fund allocation",
        ),
        "macro_economic_data": (
            "consumer price index", "cpi inflation", "pce inflation",
            "personal consumption expenditures", "nonfarm payrolls",
            "unemployment rate", "gross domestic product", "gdp growth",
            "producer price index", "ppi inflation",
        ),
        "on_chain_or_whale_flow": (
            "whale accumulation", "whale distribution", "exchange inflows",
            "exchange outflows", "large bitcoin transfer", "large ethereum transfer",
            "moved to an exchange", "moved from an exchange", "exchange reserves",
            "dormant wallet moved", "on-chain data shows",
        ),
        "derivatives_market_structure": (
            "open interest surged", "open interest drops", "funding rate spikes",
            "negative funding rate", "positive funding rate", "options expiry",
            "futures liquidations", "long liquidations", "short liquidations",
            "futures basis widened", "perpetual funding",
        ),
        "stablecoin_supply_or_flow": (
            "usdt minted", "usdc minted", "stablecoin supply increased",
            "stablecoin supply decreased", "stablecoin inflows",
            "stablecoin outflows", "stablecoin market capitalization",
        ),
    }

    detected_impact_events = []
    unverified_impact_events = []

    impact_sentences = re.split(
        r"(?<!Jan)(?<!Feb)(?<!Mar)(?<!Apr)"
        r"(?<!Jun)(?<!Jul)(?<!Aug)(?<!Sep)"
        r"(?<!Oct)(?<!Nov)(?<!Dec)"
        r"(?<=[.!?])\s+",
        lowered,
    )

    negation_pattern = re.compile(
        r"\b(?:not|never|no|denied|false|debunked|"
        r"did not|does not|do not|has not|have not|"
        r"was not|were not|is not|are not|"
        r"without evidence|no evidence of)\b",
        re.IGNORECASE,
    )

    uncertainty_pattern = re.compile(
        r"\b(?:if|could|might|may|would|possibly|"
        r"potentially|allegedly|reportedly|"
        r"unconfirmed|unverified|rumou?r|speculation|"
        r"claims?|claiming|suspected|investigating|"
        r"whether|not yet confirmed)\b",
        re.IGNORECASE,
    )

    historical_pattern = re.compile(
        r"\b(?:previously|formerly|historically|"
        r"last year|last month|last week|"
        r"in \d{4}|back in \d{4}|"
        r"years ago|months ago|weeks ago|"
        r"had been|was previously|were previously)\b",
        re.IGNORECASE,
    )

    for event_name, phrases in impact_event_groups.items():
        event_phrase_matched = False
        event_uncertain = False

        for sentence in impact_sentences:
            for phrase in phrases:
                match = re.search(
                    r"(?<!\w)" + re.escape(phrase) + r"(?!\w)",
                    sentence,
                )

                if not match:
                    continue

                preceding_text = sentence[:match.start()]
                following_text = sentence[match.end():]

                # Examine only nearby words to avoid unrelated
                # negations or uncertainty elsewhere in the sentence.
                preceding_words = re.findall(
                    r"\b[\w'-]+\b",
                    preceding_text,
                )[-7:]

                following_words = re.findall(
                    r"\b[\w'-]+\b",
                    following_text,
                )[:7]

                local_context = (
                    " ".join(preceding_words)
                    + " "
                    + phrase
                    + " "
                    + " ".join(following_words)
                )

                # Negation must be close to the matched event.
                negated_before = bool(
                    re.search(
                        r"\b(?:not|never|no|denied|false|debunked|"
                        r"without|did not|does not|do not|has not|"
                        r"have not|was not|were not|is not|are not)\b"
                        r"(?:\W+\w+){0,5}\W*$",
                        " ".join(preceding_words),
                        re.IGNORECASE,
                    )
                )

                negated_after = bool(
                    re.search(
                        r"^\W*(?:(?:\w+)\W+){0,4}"
                        r"(?:not|false|denied|debunked|unconfirmed)\b",
                        " ".join(following_words),
                        re.IGNORECASE,
                    )
                )

                if negated_before or negated_after:
                    event_uncertain = True
                    continue

                # Historical references must be close to the event.
                if historical_pattern.search(local_context):
                    event_uncertain = True
                    continue

                # Conditional, alleged or unconfirmed events
                # remain unverified.
                if uncertainty_pattern.search(local_context):
                    event_uncertain = True
                    continue

                event_phrase_matched = True
                break

            if event_phrase_matched:
                break

        if event_phrase_matched:
            detected_impact_events.append(event_name)
        elif event_uncertain:
            unverified_impact_events.append(event_name)

    critical_impact_events = {
        "exchange_disruption",
        "major_security_incident",
        "solvency_event",
        "stablecoin_depeg",
        "protocol_disruption",
        "liquidation_event",
    }

    has_critical_event = any(
        event in critical_impact_events
        for event in detected_impact_events
    )

    if has_critical_event or len(detected_impact_events) >= 2:
        market_impact = "heuristic_high_unverified"
    elif detected_impact_events:
        market_impact = "heuristic_medium_unverified"
    else:
        market_impact = "heuristic_low_or_uncertain"

    sentences = [
        sentence.strip()
        for sentence in re.split(
            r"(?<!Jan)(?<!Feb)(?<!Mar)(?<!Apr)"
            r"(?<!Jun)(?<!Jul)(?<!Aug)(?<!Sep)"
            r"(?<!Oct)(?<!Nov)(?<!Dec)"
            r"(?<=[.!?])\s+",
            text,
        )
        if len(sentence.strip()) >= 35
    ]

    # Extract factual-sounding statements for later verification.
    # These are reported claims, not verified facts.

    claim_terms = [
        "announced", "approved", "filed", "launched",
        "raised", "invested", "reported", "according to",
        "said", "secured", "issued", "data shows",
    ]

    reported_claims = []

    for sentence in sentences:
        if any(
            term in sentence.lower()
            for term in claim_terms
        ):
            reported_claims.append(sentence[:500])

        if len(reported_claims) >= 5:
            break

    opinions = [
        sentence[:500]
        for sentence in sentences
        if count_terms(
            opinion_terms,
            sentence.lower(),
        ) > 0
    ][:5]

    rumors = [
        sentence[:500]
        for sentence in sentences
        if count_terms(
            rumor_terms,
            sentence.lower(),
        ) > 0
    ][:5]

    # Asset detection is restricted to the active Bybit universe.
    # Known names are aliases; the tradable universe itself is dynamic.
    asset_names = ASSET_NAME_ALIASES
    ambiguous_tickers = AMBIGUOUS_TICKERS

    crypto_context_terms = (
        "token", "coin", "crypto", "cryptocurrency", "blockchain",
        "price", "trading", "network", "protocol",
        "exchange", "usdt", "usd", "perpetual",
    )

    assets = []
    mentioned_symbols = []
    original_text = f"{title} {full_text}"
    original_text_upper = original_text.upper()

    for pair_symbol in active_symbols:
        symbol = pair_symbol[:-4]

        names = asset_names.get(symbol, [])
        name_found = any(
            re.search(
                r"(?<!\w)" + re.escape(name) + r"(?!\w)",
                lowered,
            )
            for name in names
        )

        # Bare uppercase tickers are accepted for clear symbols.
        # Ambiguous/short tickers need an explicit $ prefix, a quote pair,
        # or nearby crypto context to reduce ordinary-word false positives.
        ticker_pattern = re.compile(
            r"(?<![A-Z0-9])" + re.escape(symbol) + r"(?![A-Z0-9])"
        )
        ticker_found = bool(ticker_pattern.search(original_text))

        explicit_ticker = bool(re.search(
            r"(?<![A-Z0-9])\$" + re.escape(symbol) + r"(?![A-Z0-9])",
            original_text,
            re.IGNORECASE,
        ))

        quote_pair = bool(re.search(
            r"(?<![A-Z0-9])" + re.escape(symbol)
            + r"\s*[/_-]\s*(?:USDT|USD|BTC)(?![A-Z0-9])",
            original_text_upper,
        )) or bool(re.search(
            r"(?<![A-Z0-9])" + re.escape(pair_symbol)
            + r"(?![A-Z0-9])",
            original_text_upper,
        ))

        context_pattern = (
            r"(?<![A-Z0-9])" + re.escape(symbol)
            + r"(?![A-Z0-9]).{0,40}\b(?:"
            + "|".join(re.escape(term.upper()) for term in crypto_context_terms)
            + r")\b|\b(?:"
            + "|".join(re.escape(term.upper()) for term in crypto_context_terms)
            + r")\b.{0,40}(?<![A-Z0-9])"
            + re.escape(symbol) + r"(?![A-Z0-9])"
        )
        contextual_ticker = bool(re.search(
            context_pattern,
            original_text_upper,
            re.DOTALL,
        ))

        if len(symbol) <= 3 or symbol in ambiguous_tickers:
            ticker_found = (
                explicit_ticker
                or quote_pair
                or (ticker_found and contextual_ticker)
            )
        else:
            ticker_found = ticker_found or contextual_ticker

        if name_found or ticker_found:
            assets.append(symbol)
            mentioned_symbols.append(pair_symbol)

    # Provenance classification is deterministic and conservative.
    # It never proves a claim; independent corroboration is evaluated later.
    domain = domain_of(url).lower() or source.lower()
    source_classification = classify_source_domain(domain)
    source_tier = source_classification["tier"]
    source_score = source_classification["score"]

    # Summary extraction.
    # Prefer article sentences and exclude common page boilerplate.

    summary_exclusions = (
        "share x ",
        "share facebook",
        "linkedin facebook",
        "copy link",
        "link kopieren",
        "teilen diesen beitrag",
        "the analysis and opinions expressed",
        "do not necessarily reflect",
        "daily newsletter written by",
        "sign up for",
        "subscribe to",
        "all rights reserved",
        "privacy policy",
        "terms of service",
        "summary show",
        "decrypt in brief",
        "edited by ",
        "written by ",
        "read more",
        "latest news",
        "breaking news",
    )

    section_labels = (
        "markets",
        "policy",
        "business",
        "finance",
        "videos",
        "technology",
        "regulation",
        "key points",
        "news",
    )

    summary_candidates = []
    seen_summary_candidates = set()

    for sentence in sentences:
        candidate = sentence.strip()

        if title and title.strip():
            candidate = re.sub(
                re.escape(title.strip()),
                " ",
                candidate,
                count=1,
                flags=re.IGNORECASE,
            )

        candidate = re.sub(
            r"\s+",
            " ",
            candidate,
        ).strip(" \t\n-–|•:;")

        for label in section_labels:
            candidate = re.sub(
                r"^" + re.escape(label) + r"\b[\s:|–—-]*",
                "",
                candidate,
                count=1,
                flags=re.IGNORECASE,
            )

        candidate = candidate.strip(" \t\n-–|•:;")
        lowered_candidate = candidate.casefold()

        if len(candidate) < 45:
            continue

        if any(
            phrase in lowered_candidate
            for phrase in summary_exclusions
        ):
            continue

        if re.fullmatch(r"[\W\d_]+", candidate):
            continue

        if re.match(
            r"^(?:published|updated|edited by|written by|"
            r"by\s+[A-Z])\b",
            candidate,
            flags=re.IGNORECASE,
        ):
            continue

        if lowered_candidate in seen_summary_candidates:
            continue

        seen_summary_candidates.add(lowered_candidate)
        summary_candidates.append(candidate)

        if len(summary_candidates) >= 15:
            break

    # Rank useful sentences instead of blindly taking the article opening.
    # Prefer concrete actions, figures, dates, event terms and active assets.
    summary_event_terms = (
        "announced", "approved", "rejected", "launched", "listed",
        "delisted", "hack", "exploit", "funding", "investment",
        "inflow", "outflow", "unlock", "airdrop", "governance",
        "lawsuit", "etf", "whale", "liquidation", "depeg",
        "suspended", "halted", "upgrade", "partnership", "acquired",
        "burn", "buyback", "revenue", "volume", "open interest",
        "funding rate", "record high", "record low", "cpi", "pce",
        "inflation", "payrolls", "open interest", "exchange inflow",
        "exchange outflow", "stablecoin supply",
    )
    active_asset_terms = [
        pair_symbol[:-4].lower()
        for pair_symbol in active_symbols
    ]
    ranked_summary = []
    for position, sentence in enumerate(summary_candidates):
        sentence_lower = sentence.lower()
        score = sum(
            2 for term in summary_event_terms
            if re.search(r"(?<!\w)" + re.escape(term) + r"(?!\w)", sentence_lower)
        )
        if any(
            re.search(r"(?<!\w)" + re.escape(asset) + r"(?!\w)", sentence_lower)
            for asset in active_asset_terms
            if len(asset) >= 3
        ):
            score += 4
        if re.search(r"(?:\$|\b\d+(?:\.\d+)?%|\b\d{1,3}(?:,\d{3})+\b)", sentence):
            score += 2
        if any(term in sentence_lower for term in claim_terms):
            score += 1
        ranked_summary.append((score, position, sentence))

    ranked_summary.sort(key=lambda item: (-item[0], item[1]))
    selected_summary = [item[2] for item in ranked_summary[:4]]
    summary = " ".join(sentence[:500] for sentence in selected_summary)[:1800]

    if not summary:
        summary = (
            title
            or "No readable article text was available."
        )

    flow_analysis = detect_flow_directions(text)

    return {
        "status": "analyzed",
        "analysis_method": "offline_rule_based",
        "summary": summary,
        "sentiment": sentiment,
        "sentiment_interpretation": (
            "article_language_only_not_market_direction"
        ),
        "sentiment_is_market_signal": False,
        "positive_keyword_count": positive_count,
        "negative_keyword_count": negative_count,
        "potential_market_impact": market_impact,
        "detected_impact_events": detected_impact_events,
        "unverified_impact_events": unverified_impact_events,
        "flow_analysis": flow_analysis,
        "event_detection_method": "phrase_matching_only",
        "event_verification_status": (
            "not_independently_verified"
        ),
        "mentioned_assets": assets,
        "mentioned_symbols": mentioned_symbols,
        "active_symbols": active_symbols,
        "reported_claims_unverified": reported_claims,
        "opinions_and_forecasts": opinions,
        "rumors_and_unverified_language": rumors,
        "rumor_language_detected": rumor_count > 0,
        "opinion_language_detected": opinion_count > 0,
        "source_domain": domain or source,
        "source_heuristic_score": source_score,
        "source_tier_heuristic": source_tier,
        "source_classification": source_classification,
        "source_is_primary": source_classification["primary"],
        "evidence_confidence": round(min(0.89, source_classification["score"] * (0.72 if rumor_count else 0.90) * (0.82 if opinion_count else 1.0)), 3),
        "verification_status": (
            "rumor_language_detected"
            if rumor_count > 0
            else "not_independently_verified"
        ),
        "analyzed_at": utc_now(),
        "limitations": (
            "Rule-based analysis only. Sentiment describes article "
            "language and is not market direction. Event detection "
            "uses phrase matching and does not confirm that an event "
            "occurred. Source classification is descriptive and is "
            "not a credibility score. Claims are not independently "
            "verified. Asset matching is restricted to the active Bybit "
            "universe; ambiguous tickers require stronger context. "
            "Keyword counts do not predict future prices."
        ),
    }


def analyze_article(article, full_text, active_symbols=None):
    """
    Run deterministic Python news analysis.
    No external language model is used.
    """
    return analyze_article_offline(
        article, full_text, active_symbols=active_symbols
    )

def publisher_identity(record):
    analysis = record.get("analysis", {})
    if not isinstance(analysis, dict):
        analysis = {}

    domain = (
        analysis.get("source_domain")
        or domain_of(record.get("url", ""))
        or record.get("source", "")
    )

    domain = str(domain).lower().strip().rstrip(".")
    domain = re.sub(r"^www\.", "", domain)

    parts = domain.split(".")

    if len(parts) >= 3 and ".".join(parts[-2:]) in {
        "co.uk", "com.au", "co.jp", "com.br",
        "co.nz", "com.sg", "co.kr",
    }:
        return ".".join(parts[-3:])

    return ".".join(parts[-2:]) if len(parts) >= 2 else domain


def build_news_conclusion(analysis):
    """Create a concise deterministic market-relevance conclusion, not a trade signal."""
    events = list(analysis.get("detected_impact_events", []) or [])
    uncertain = list(analysis.get("unverified_impact_events", []) or [])
    assets = list(analysis.get("mentioned_assets", []) or [])
    critical = {
        "exchange_disruption", "major_security_incident", "solvency_event",
        "stablecoin_depeg", "protocol_disruption", "liquidation_event",
    }
    if not events:
        if uncertain:
            return {
                "conclusion": "Обнаружены признаки возможного события, но формулировки источника указывают на неопределённость. Не считать подтверждённым фактом.",
                "risk_level": "uncertain",
                "market_direction": "not_determined",
            }
        return {
            "conclusion": "В материале не выделено конкретное подтверждаемое рыночное событие. Это общий новостной фон или мнение.",
            "risk_level": "low_or_uncertain",
            "market_direction": "not_determined",
        }
    if any(event in critical for event in events):
        implication = "Событие потенциально повышает риск резкой волатильности и/или ухудшения ликвидности. Направление цены определяется реакцией рынка и подтверждением on-chain/биржевыми данными."
        risk = "high"
    elif "token_unlock_or_supply_event" in events:
        implication = "Событие связано с изменением предложения токена. Возможное давление зависит от размера разблокировки, получателей и фактических продаж; сам unlock не означает автоматическую продажу."
        risk = "medium"
    elif "token_listing_or_delisting" in events or "token_launch_or_airdrop" in events:
        implication = "Возможен краткосрочный всплеск ликвидности и волатильности. Само событие не задаёт направление движения цены."
        risk = "medium"
    elif "institutional_or_fund_flow" in events or "on_chain_or_whale_flow" in events:
        implication = "Потоки капитала или крупные перемещения могут быть значимы, но перевод средств сам по себе не доказывает покупку или продажу. Нужна проверка направления потоков и реакции рынка."
        risk = "medium"
    elif "macro_economic_data" in events or "monetary_policy" in events:
        implication = "Макроэкономическое событие может изменить общий аппетит к риску и условия ликвидности. Направление для крипторынка нужно подтверждать фактической реакцией BTC, доллара, доходностей и деривативов."
        risk = "medium"
    elif "derivatives_market_structure" in events:
        implication = "Данные деривативов могут указывать на перегруженность позиционирования и риск ликвидаций; без цены, объёма и order book это не самостоятельный направленный сигнал."
        risk = "medium"
    elif "stablecoin_supply_or_flow" in events:
        implication = "Изменение предложения или потоков стейблкоинов может влиять на доступную ликвидность, но mint/burn не равен немедленной покупке криптоактивов."
        risk = "medium"
    else:
        implication = "Событие может повлиять на фундаментальный фон указанных активов. Для оценки направления требуется подтверждение рыночными данными."
        risk = "medium"
    evidence = analysis.get("evidence_conclusion", "Недостаточно независимых подтверждений.")
    return {
        "conclusion": implication,
        "risk_level": risk,
        "market_direction": "not_determined_from_news_alone",
        "verification": evidence,
        "events": events,
        "assets": assets,
    }


def _syndication_text(record):
    """Return normalized editorial text with common publisher boilerplate removed."""
    analysis = record.get("analysis", {}) if isinstance(record, dict) else {}
    title = str(record.get("title") or "")
    body = str(record.get("full_text") or record.get("description") or "")
    summary = str(analysis.get("summary") or "") if isinstance(analysis, dict) else ""
    value = normalize_text(" ".join((title, body, summary))).casefold()
    value = re.sub(r"https?://\S+|www\.\S+", " ", value)
    value = re.sub(r"\b(?:read more|subscribe now|sign up for our newsletter|all rights reserved|copyright \d{4})\b", " ", value)
    value = re.sub(r"\b(?:reuters|associated press|the associated press)\s+(?:contributed|reported|published)\b", " ", value)
    return re.sub(r"\s+", " ", value).strip()


def detect_syndicated_copy(first, second):
    """Detect near-identical republished copy, not merely two reports of one event.

    A shared asset, exchange, event label, or headline topic is never enough.
    The decision requires strong overlap across substantial editorial text.
    """
    a = _syndication_text(first)
    b = _syndication_text(second)
    if len(a) < 350 or len(b) < 350:
        return False
    if a == b:
        return True
    wa = set(re.findall(r"[a-z0-9]{3,}", a))
    wb = set(re.findall(r"[a-z0-9]{3,}", b))
    if min(len(wa), len(wb)) < 12:
        return False
    token_jaccard = len(wa & wb) / max(1, len(wa | wb))
    containment = len(wa & wb) / max(1, min(len(wa), len(wb)))
    # Syndicated copy commonly changes headline/intro but retains most body.
    return token_jaccard >= 0.72 or containment >= 0.88


def corroborate_news_events(records):
    """
    Compare analyzed articles and mark events reported by
    at least two independent publisher domains.
    This is cross-source corroboration, not proof of truth.
    """
    stop_words = {
        "the", "and", "for", "with", "from", "that", "this",
        "was", "were", "has", "have", "had", "are", "is",
        "will", "its", "into", "after", "before", "over",
        "under", "about", "says", "said", "according",
        "crypto", "bitcoin", "ethereum",
    }

    def title_tokens(record):
        analysis = record.get("analysis", {})
        title = str(record.get("title", ""))
        summary = str(analysis.get("summary", ""))
        words = set(
            re.findall(
                r"[a-z0-9]{3,}",
                (title + " " + summary).lower(),
            )
        )
        return words - stop_words

    def titles_match(first, second):
        a = title_tokens(first)
        b = title_tokens(second)

        if len(a) < 3 or len(b) < 3:
            return False

        similarity = len(a & b) / len(a | b)
        return similarity >= 0.35

    event_groups = {}

    for index, record in enumerate(records):
        analysis = record.get("analysis", {})

        if (
            record.get("content_type") == "social_post"
            or not isinstance(analysis, dict)
            or analysis.get("status") != "analyzed"
        ):
            continue

        events = analysis.get("detected_impact_events", [])
        assets = set(analysis.get("mentioned_assets", []))

        for event in events:
            event_groups.setdefault(event, []).append(
                (index, assets)
            )

    verified_events = {
        index: {}
        for index in range(len(records))
    }

    for event, entries in event_groups.items():
        if len(entries) < 2:
            continue

        parent = {index: index for index, _ in entries}

        def find(index):
            while parent[index] != index:
                parent[index] = parent[parent[index]]
                index = parent[index]
            return index

        def union(first, second):
            root_a = find(first)
            root_b = find(second)

            if root_a != root_b:
                parent[root_b] = root_a

        for position, (first_index, first_assets) in enumerate(entries):
            for second_index, second_assets in entries[position + 1:]:
                first = records[first_index]
                second = records[second_index]

                first_publisher = publisher_identity(first)
                second_publisher = publisher_identity(second)

                if (
                    not first_publisher
                    or not second_publisher
                    or first_publisher == second_publisher
                ):
                    continue

                # Require both publishers to be in a recognized media/primary
                # tier. Two anonymous aggregators or social reposts are not
                # independent verification.
                first_info = first.get("analysis", {}).get("source_classification", {})
                second_info = second.get("analysis", {}).get("source_classification", {})
                first_score = float(first_info.get("score", 0.0)) if isinstance(first_info, dict) else 0.0
                second_score = float(second_info.get("score", 0.0)) if isinstance(second_info, dict) else 0.0
                if first_score < 0.65 or second_score < 0.65:
                    continue

                # Independent reports must refer to the same time-bounded event.
                # Unknown publication times are insufficient for automatic
                # corroboration; a 72-hour window avoids merging old/new events.
                first_time = parse_published_datetime(
                    first.get("published_at") or first.get("page_published_at")
                )
                second_time = parse_published_datetime(
                    second.get("published_at") or second.get("page_published_at")
                )
                if first_time is None or second_time is None:
                    continue
                if abs((first_time - second_time).total_seconds()) > 72 * 3600:
                    continue

                # Same event must have event-specific title/summary overlap.
                # Near-identical editorial copy is syndication, not independent
                # confirmation, even when published on different domains.
                related = titles_match(first, second)
                if detect_syndicated_copy(first, second):
                    related = False

                if first_assets and second_assets:
                    related = related and bool(
                        first_assets & second_assets
                    )

                if related:
                    union(first_index, second_index)

        components = {}

        for index, _ in entries:
            components.setdefault(find(index), []).append(index)

        for component in components.values():
            publishers = {
                publisher_identity(records[index])
                for index in component
            }
            publishers.discard("")

            if len(publishers) < 2:
                continue

            source_names = sorted(publishers)

            for index in component:
                verified_events[index][event] = source_names

    for index, record in enumerate(records):
        analysis = record.get("analysis", {})

        if not isinstance(analysis, dict):
            continue

        details = [
            {
                "event": event,
                "independent_publishers": publishers,
                "publisher_count": len(publishers),
            }
            for event, publishers in sorted(
                verified_events[index].items()
            )
        ]

        analysis["event_verification_details"] = details

        if details:
            analysis["event_verification_status"] = (
                "corroborated_by_independent_sources"
            )
        else:
            analysis["event_verification_status"] = (
                "not_independently_verified"
            )

        source_info = analysis.get("source_classification", {})
        source_score = float(source_info.get("score", 0.35)) if isinstance(source_info, dict) else 0.35
        is_primary = bool(source_info.get("primary")) if isinstance(source_info, dict) else False
        corroborated = bool(details)
        full_text = str(record.get("full_text") or "")
        text_quality = str(analysis.get("text_quality") or "full_text_python")
        quality_factor = 1.0 if len(full_text) >= 1000 and text_quality == "full_text_python" else 0.75
        rumor_factor = 0.65 if analysis.get("rumor_language_detected") else 1.0
        confidence = source_score * quality_factor * rumor_factor
        if corroborated:
            confidence = max(confidence, 0.82 if len(details) else confidence)
        if is_primary:
            confidence = max(confidence, 0.88)
        analysis["evidence_confidence"] = round(min(0.89, confidence), 3)
        analysis["evidence_is_confirmed"] = bool(is_primary or corroborated)
        analysis["evidence_conclusion"] = (
            "Подтверждено первичным официальным источником."
            if is_primary else
            "Событие независимо освещено несколькими издателями; это сильное подтверждение, но не абсолютная гарантия истинности."
            if corroborated else
            "Недостаточно независимых подтверждений. Рассматривать только как неподтверждённое сообщение."
        )
        analysis["verification_status"] = (
            "primary_source" if is_primary else
            "cross_publisher_corroborated" if corroborated else
            "not_independently_verified"
        )
        if record.get("content_type") != "social_post":
            analysis["market_conclusion"] = build_news_conclusion(analysis)
            conclusion = analysis["market_conclusion"]
            analysis["possible_market_mechanism"] = (
                str(conclusion.get("conclusion", ""))
                + f" Уровень риска: {conclusion.get('risk_level', 'unknown')}."
                + f" Оценка доказательств: {analysis['evidence_confidence']:.2f}."
                + " Направление цены не определяется одной новостью."
            )
            analysis["evidence_limitations"] = [
                "Анализ выполнен детерминированными правилами Python; формулировки событий не являются доказательством сами по себе.",
                "Класс источника описывает происхождение публикации, а не гарантирует истинность каждого утверждения.",
                "Новостной вывод не заменяет проверку цены, объёма, order book, open interest и ликвидаций.",
            ]
            analysis["independent_confirmation_needed"] = (
                [] if (is_primary or corroborated) else [
                    "Нужен первичный официальный документ или подтверждение минимум от двух независимых признанных издателей."
                ]
            )

    return records

# ============================================================
# ARCHIVE AND DEDUPLICATION
# ============================================================

@contextmanager
def _windows_file_lock(lock_file, timeout_seconds=120.0, poll_interval=0.1):
    """Wait for a Windows byte-range lock without msvcrt's short retry limit."""
    import errno
    import msvcrt

    lock_file.seek(0, os.SEEK_END)
    if lock_file.tell() == 0:
        lock_file.write(b"0")
        lock_file.flush()
    deadline = time.monotonic() + max(0.0, float(timeout_seconds))
    while True:
        lock_file.seek(0)
        try:
            msvcrt.locking(lock_file.fileno(), msvcrt.LK_NBLCK, 1)
            break
        except OSError as error:
            retryable = (
                error.errno in (errno.EACCES, errno.EAGAIN, errno.EDEADLK)
                or getattr(error, "winerror", None) in (33, 36)
            )
            if not retryable:
                raise
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError(
                    f"Timed out after {timeout_seconds}s waiting for Windows file lock"
                ) from error
            time.sleep(min(poll_interval, remaining))
    try:
        yield
    finally:
        lock_file.seek(0)
        msvcrt.locking(lock_file.fileno(), msvcrt.LK_UNLCK, 1)


@contextmanager
def _os_file_lock(lock_path, timeout_seconds=120.0):
    """Acquire an OS-managed exclusive lock; the OS releases it on process exit."""
    lock_path = Path(lock_path)
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    with lock_path.open("a+b") as lock_file:
        if os.name == "nt":
            with _windows_file_lock(lock_file, timeout_seconds=timeout_seconds):
                yield
        else:
            import errno
            import fcntl

            timeout = max(0.0, float(timeout_seconds))
            poll_interval = 0.1
            deadline = time.monotonic() + timeout
            while True:
                try:
                    fcntl.flock(
                        lock_file.fileno(),
                        fcntl.LOCK_EX | fcntl.LOCK_NB,
                    )
                    break
                except OSError as error:
                    retryable_errnos = {
                        errno.EACCES,
                        errno.EAGAIN,
                        getattr(errno, "EWOULDBLOCK", errno.EAGAIN),
                    }
                    if error.errno not in retryable_errnos:
                        raise
                    remaining = deadline - time.monotonic()
                    if remaining <= 0:
                        raise TimeoutError(
                            f"Timed out after {timeout_seconds}s waiting for Unix file lock"
                        ) from error
                    time.sleep(min(poll_interval, remaining))
            try:
                yield
            finally:
                fcntl.flock(lock_file.fileno(), fcntl.LOCK_UN)


@contextmanager
def _archive_file_lock():
    """Cross-process lock for archive reads/writes."""
    with _os_file_lock(Path(str(ARCHIVE_PATH) + ".lock")):
        yield


@contextmanager
def _news_cycle_file_lock():
    """Serialize complete NEWS cycles across independent OS processes."""
    with _os_file_lock(Path(str(ARCHIVE_PATH) + ".cycle.lock")):
        yield


def load_archive_ids(active_symbols=None):
    from datetime import timedelta

    current_symbol_set = set(normalize_active_symbols(active_symbols)) if active_symbols is not None else set()
    known = set()
    records = []

    # Incomplete fetches are retried after a bounded delay. Longer source
    # cooldowns are recorded per item below; successful records remain known.
    now = datetime.now(timezone.utc)

    retryable_text_statuses = {
        "not_html",
        "incomplete_or_paywalled",
        "unavailable",
        "snippet_only_or_incomplete",
        "network_error",
        "extraction_error",
        "google_news_unresolved",
        "source_cooldown",
    }

    def is_retryable_text_status(status):
        normalized_status = str(
            status or ""
        ).strip().lower()

        return (
            normalized_status in retryable_text_statuses
            or normalized_status.startswith("http_error_")
        )

    def parse_datetime(value):
        if not value:
            return None

        try:
            result = datetime.fromisoformat(
                str(value).strip().replace("Z", "+00:00")
            )

            if result.tzinfo is None:
                result = result.replace(tzinfo=timezone.utc)
            else:
                result = result.astimezone(timezone.utc)

            if result > now + timedelta(minutes=5):
                return None

            return result

        except (ValueError, TypeError, OverflowError):
            return None

    def get_identity_tokens(item):
        tokens = set()
        url_fields = (
            "original_url",
            "url",
            "link",
            "article_url",
            "source_url",
        )

        for field in url_fields:
            normalized_url = normalize_url(
                item.get(field, "")
            )

            if normalized_url:
                tokens.add("url:" + normalized_url)

        # Use the title only when no usable URL exists.
        # Different publishers may legitimately publish
        # separate articles with identical headlines.
        if not tokens:
            title = str(
                item.get("title", "") or ""
            ).strip()

            if title:
                tokens.add(
                    "title:" + article_id({"title": title})
                )

        return tokens

    try:
        # Writers and readers share the same OS-level lock, preventing a reader
        # from observing a partially appended JSONL record across processes.
        with _ARCHIVE_WRITE_LOCK, _archive_file_lock():
            # Check existence only after acquiring the same lock used by writers.
            # A first-run reader must not miss a record created concurrently.
            if not ARCHIVE_PATH.exists():
                return known
            with ARCHIVE_PATH.open("r", encoding="utf-8") as archive:
                for line_number, line in enumerate(archive, start=1):
                    if not line.strip():
                        continue
                    try:
                        item = json.loads(line)
                        if not isinstance(item, dict):
                            continue
                    except (json.JSONDecodeError, TypeError):
                        continue

                    tokens = get_identity_tokens(item)
                    if not tokens:
                        continue
                    analysis = item.get("analysis", {})
                    if not isinstance(analysis, dict):
                        analysis = {}
                    status = str(analysis.get("status", "")).strip().lower()
                    text_status = str(item.get("text_status", "")).strip().lower()
                    analysis_method = str(analysis.get("analysis_method", "")).strip().lower()
                    has_error = bool(
                        item.get("processing_error")
                        or item.get("extraction_error")
                        or analysis.get("error")
                    )
                    attempt_time = (
                        parse_datetime(item.get("processed_at"))
                        or parse_datetime(item.get("analyzed_at"))
                        or parse_datetime(analysis.get("analyzed_at"))
                    )
                    is_successful = (
                        status == "analyzed"
                        and analysis_method == "offline_rule_based"
                        and not has_error
                        and not is_retryable_text_status(text_status)
                    )
                    processed_symbols = item.get("active_symbols") or analysis.get("active_symbols") or []
                    raw_retry_after = item.get("retry_after_seconds", 1800)
                    try:
                        retry_after_seconds = int(raw_retry_after or 1800)
                    except (TypeError, ValueError, OverflowError):
                        retry_after_seconds = 1800
                    retry_after_seconds = max(60, min(86400, retry_after_seconds))
                    records.append({
                        "tokens": tokens,
                        "successful": is_successful,
                        "attempt_time": attempt_time,
                        "line_number": line_number,
                        "processed_symbols": set(normalize_active_symbols(processed_symbols)),
                        "retry_after_seconds": retry_after_seconds,
                    })

    except (OSError, UnicodeError) as error:
        raise RuntimeError(
            "Cannot read news archive. "
            "News processing stopped to prevent duplicate records."
        ) from error

    # Connect original URLs, publisher URLs and final URLs
    # belonging to the same archived article.
    parent = {}

    def find(token):
        if token not in parent:
            parent[token] = token
            return token

        if parent[token] != token:
            parent[token] = find(parent[token])

        return parent[token]

    def union(first, second):
        root_first = find(first)
        root_second = find(second)

        if root_first != root_second:
            parent[root_second] = root_first

    for record in records:
        tokens = list(record["tokens"])

        for token in tokens:
            find(token)

        if len(tokens) > 1:
            first = tokens[0]

            for token in tokens[1:]:
                union(first, token)

    # Use the latest archive record for each connected article.
    # Archive line order is authoritative because records are appended.
    components = {}

    for record in records:
        root = find(next(iter(record["tokens"])))

        state = components.setdefault(
            root,
            {
                "latest_record": None,
                "identities": set(),
            },
        )

        latest_record = state["latest_record"]

        if (
            latest_record is None
            or record["line_number"] > latest_record["line_number"]
        ):
            state["latest_record"] = record

        for token in record["tokens"]:
            if token.startswith("url:"):
                normalized_url = token[4:]

                state["identities"].add(
                    article_id({"url": normalized_url})
                )

            elif token.startswith("title:"):
                state["identities"].add(token[6:])

    # Only the latest attempt determines whether an article
    # remains blocked from processing.
    for state in components.values():
        latest_record = state["latest_record"]

        if latest_record is None:
            continue

        processed_symbols = latest_record.get("processed_symbols", set())
        universe_covered = (
            not current_symbol_set
            or current_symbol_set.issubset(processed_symbols)
        )
        if latest_record["successful"]:
            should_remain_known = universe_covered
        else:
            # The latest failed attempt controls retry timing. Old archive
            # rows without this field use a conservative 30-minute default.
            retry_seconds = int(latest_record.get("retry_after_seconds", 1800))
            should_remain_known = (
                latest_record["attempt_time"] is not None
                and latest_record["attempt_time"] > now - timedelta(seconds=retry_seconds)
            )

        if should_remain_known:
            known.update(state["identities"])

    return known

def save_archive_record(record):
    """Append one JSONL record atomically with respect to this process."""
    if not isinstance(record, dict):
        raise TypeError("archive record must be a dict")
    payload = json.dumps(record, ensure_ascii=False, allow_nan=False)
    ARCHIVE_PATH.parent.mkdir(parents=True, exist_ok=True)
    with _ARCHIVE_WRITE_LOCK, _archive_file_lock():
        with ARCHIVE_PATH.open("a", encoding="utf-8") as file:
            file.write(payload + "\n")
            file.flush()
            os.fsync(file.fileno())


# ============================================================
# PIPELINE
# ============================================================
def assess_social_post_quality(text, platform="unknown"):
    """Reject obvious spam and low-information chatter without scoring popularity."""
    value = normalize_text(text or "")
    words = re.findall(r"[A-Za-z0-9$#']+", value)
    if len(value) < 60 or len(words) < 10:
        return {"score": 0.15, "accepted": False, "flags": ["too_short_or_low_information"]}
    unique_ratio = len({word.casefold() for word in words}) / max(1, len(words))
    score = 0.55 + min(0.25, unique_ratio * 0.25)
    flags = []
    lowered = value.casefold()
    spam_patterns = (
        r"\bguaranteed\s+(?:profit|returns?)\b",
        r"\b100x\b|\b1000x\b|\bmoonshot\b",
        r"\bjoin\s+(?:my|our)\s+(?:vip|signal|telegram|discord)\b",
        r"\bdm\s+me\b|\bprivate\s+signals?\b",
        r"\bfree\s+giveaway\b|\bclaim\s+now\b",
        r"\breferral\s+link\b|\buse\s+my\s+code\b",
    )
    if any(re.search(pattern, lowered) for pattern in spam_patterns):
        score -= 0.45
        flags.append("promotional_or_scam_language")
    if unique_ratio < 0.35:
        score -= 0.20
        flags.append("repetitive_text")
    if len(re.findall(r"https?://", value, flags=re.IGNORECASE)) > 2:
        score -= 0.15
        flags.append("excessive_links")
    letters = [char for char in value if char.isalpha()]
    if letters and sum(char.isupper() for char in letters) / len(letters) > 0.55:
        score -= 0.10
        flags.append("excessive_caps")
    score = max(0.0, min(1.0, score))
    return {"score": round(score, 3), "accepted": score >= 0.40, "flags": flags}


def process_article(article, active_symbols=None):
    active_symbols, _ = resolve_active_symbols(active_symbols)
    result = dict(article)
    result["original_url"] = normalize_url(
        article.get("url", "")
    )

    # Social posts already contain their source text. Do not fetch the
    # permalink as an article page or mistake a platform shell for content.
    if article.get("content_type") == "social_post":
        social_text = _decode_response_text(
            article.get("full_text")
            or article.get("description")
            or article.get("title")
            or ""
        ).strip()
        result["full_text"] = social_text
        result["text_status"] = "social_post_full_text"
        result["extraction_status"] = "not_applicable_social_post"
        result["extraction_method"] = "public_social_api"
        quality = assess_social_post_quality(social_text, result.get("social_platform", "unknown"))
        result["social_quality"] = quality
        # Low-quality posts are retained as context with warning flags.
        # They are not treated as facts or signals, but are not silently dropped.
        # Keep only numeric engagement snapshots in memory. This allows the
        # next scan to measure per-post engagement changes without retaining
        # social post text in the append-only editorial archive.
        platform = str(result.get("social_platform", "unknown")).lower()
        post_id = str(result.get("social_post_id", ""))
        snapshot_key = platform + ":" + post_id if post_id else ""
        raw_metrics = result.get("social_metrics", {})
        if not isinstance(raw_metrics, dict):
            raw_metrics = {}
        current_metrics = {
            str(key): float(value)
            for key, value in raw_metrics.items()
            if isinstance(value, (int, float))
            and not isinstance(value, bool)
            and math.isfinite(float(value))
        }
        observed_at = time.time()
        previous_snapshot = SOCIAL_POST_SNAPSHOTS.get(snapshot_key) if snapshot_key else None
        metric_delta = {}
        metric_velocity = {}
        interval_seconds = None
        if isinstance(previous_snapshot, dict):
            interval_seconds = max(0.0, observed_at - previous_snapshot.get("observed_at", observed_at))
            previous_metrics = previous_snapshot.get("metrics", {})
            if interval_seconds >= 5 and isinstance(previous_metrics, dict):
                for metric_name, current_value in current_metrics.items():
                    if metric_name in previous_metrics:
                        delta = current_value - float(previous_metrics[metric_name])
                        metric_delta[metric_name] = delta
                        metric_velocity[metric_name] = delta / (interval_seconds / 3600.0)
        if snapshot_key:
            SOCIAL_POST_SNAPSHOTS[snapshot_key] = {
                "observed_at": observed_at,
                "metrics": current_metrics,
            }
            if len(SOCIAL_POST_SNAPSHOTS) > 5000:
                SOCIAL_POST_SNAPSHOTS.pop(next(iter(SOCIAL_POST_SNAPSHOTS)))

        result["social_metrics_delta"] = metric_delta
        result["social_metrics_velocity_per_hour"] = metric_velocity
        result["social_observed_interval_seconds"] = interval_seconds
        result["social_snapshot_status"] = (
            "velocity_observed" if metric_velocity else "awaiting_second_snapshot"
        )
        # Social post titles often repeat the full post text. The article
        # cleaner removes the title from the body, so analyze a title-free
        # copy while preserving the original title in the returned record.
        social_analysis_input = dict(result)
        social_analysis_input["title"] = ""
        result["analysis"] = analyze_article(
            social_analysis_input,
            social_text,
            active_symbols=active_symbols,
        )
        result["analysis"]["text_quality"] = (
            "video_title_description_only"
            if result.get("social_media_type") == "video"
            else "social_post_text"
        )
        result["analysis"]["social_quality_score"] = quality["score"]
        result["analysis"]["social_noise_flags"] = quality["flags"]
        result["analysis"]["social_platform"] = result.get("social_platform")
        result["analysis"]["social_metrics"] = result.get("social_metrics", {})
        result["analysis"]["social_metrics_delta"] = result.get("social_metrics_delta", {})
        result["analysis"]["social_metrics_velocity_per_hour"] = result.get("social_metrics_velocity_per_hour", {})
        result["analysis"]["social_observed_interval_seconds"] = result.get("social_observed_interval_seconds")
        result["analysis"]["social_snapshot_status"] = result.get("social_snapshot_status")
        result["analysis"]["social_author"] = result.get("social_author", "")
        result["analysis"]["social_community"] = result.get("social_community", "")
        result["analysis"]["social_data_is_not_market_signal"] = True
        if not result["analysis"].get("mentioned_assets"):
            result["analysis"]["status"] = "context_only"
            result["analysis"]["social_noise_flags"] = list(result["analysis"].get("social_noise_flags", [])) + ["no_active_asset_match"]
        if not quality["accepted"]:
            result["analysis"]["status"] = "context_only"
            result["analysis"]["limitations"] = "Low-information or promotional social content retained for review; not treated as verified evidence."
        result["processed_at"] = utc_now()
        return result

    try:
        original_article_url = normalize_url(
            article.get("url", "")
        )

        source_value = str(
            article.get("source") or ""
        ).strip().lower()

        if "://" in source_value:
            expected_domain = domain_of(source_value).lower()
        else:
            expected_domain = source_value.split("/")[0]

        expected_domain = re.sub(
            r"^www\.",
            "",
            expected_domain,
        )

        if (
            not expected_domain
            or "." not in expected_domain
            or expected_domain == "news.google.com"
            or expected_domain == "google.com"
            or expected_domain.endswith(".google.com")
        ):
            expected_domain = ""

        article_url_for_extraction = resolve_google_news_url(
            original_article_url,
            expected_domain=expected_domain,
        )

        if article_url_for_extraction:
            extracted = extract_article_text(
                article_url_for_extraction
            )
        else:
            extracted = {
                "text": "",
                "final_url": original_article_url,
                "status": "google_news_unresolved",
                "extraction_method": "none",
                "error": "Google News wrapper could not be resolved to a publisher URL.",
            }

        resolved_url = normalize_url(
            extracted.get("final_url")
            or article_url_for_extraction
            or original_article_url
        )



        result["url"] = resolved_url

        full_text = str(
            extracted.get("text") or ""
        ).strip()

        result["full_text"] = full_text
        result["text_status"] = extracted.get("status")
        result["source_fetch_status"] = extracted.get("status")
        result["extraction_status"] = extracted.get("status")
        result["extraction_method"] = extracted.get(
            "extraction_method"
        )

        if extracted.get("error"):
            result["extraction_error"] = extracted["error"]

        if extracted.get("title"):
            result["page_title"] = extracted["title"]

        if extracted.get("description"):
            result["page_description"] = extracted["description"]
            if len(str(result.get("description") or "")) < len(str(extracted["description"])):
                result["description"] = extracted["description"]

        if extracted.get("author"):
            result["author"] = extracted["author"]

        if extracted.get("published_at"):
            result["page_published_at"] = extracted[
                "published_at"
            ]
        
        title = str(
            result.get("page_title")
            or result.get("title")
            or ""
        ).strip()

        cleaned_text = clean_article_text(
            title,
            full_text,
        )

        if len(full_text) >= 500 and len(cleaned_text) >= 250:
            result["analysis"] = analyze_article(
                result,
                full_text,
                active_symbols=active_symbols,
            )

            analysis = result["analysis"]

            if analysis.get("status") == "analyzed":
                analysis["text_quality"] = "full_text_python"
                analysis["text_length"] = len(cleaned_text)
                analysis["extraction_method"] = result.get("extraction_method", "unknown")
            else:
                analysis["text_quality"] = "unavailable"

        else:
            description = str(
                result.get("description") or ""
            ).strip()
            # If an extractor returned a short body fragment, use the best
            # available text for triage, but explicitly keep it snippet-only.
            if len(full_text) > len(description):
                description = full_text

            # Decode common HTML entities and remove markup.
            snippet = re.sub(
                r"<[^>]*>",
                " ",
                description,
            )

            snippet = re.sub(
                r"&nbsp;|&#160;|&#xA0;",
                " ",
                snippet,
                flags=re.IGNORECASE,
            )

            snippet = re.sub(
                r"&amp;",
                "&",
                snippet,
                flags=re.IGNORECASE,
            )

            snippet = re.sub(
                r"&quot;|&#34;",
                '"',
                snippet,
                flags=re.IGNORECASE,
            )

            snippet = re.sub(
                r"&#39;|&apos;",
                "'",
                snippet,
                flags=re.IGNORECASE,
            )

            snippet = normalize_text(snippet)
            substance = snippet

            if title:
                substance = re.sub(
                    re.escape(title),
                    " ",
                    substance,
                    flags=re.IGNORECASE,
                )

            publisher = str(
                result.get("source") or ""
            ).strip()

            if publisher:
                publisher_name = re.sub(
                    r"^www\.",
                    "",
                    publisher,
                    flags=re.IGNORECASE,
                )

                substance = re.sub(
                    re.escape(publisher_name),
                    " ",
                    substance,
                    flags=re.IGNORECASE,
                )

            substance = re.sub(
                r"[\s|,;:.\-–—&]+",
                " ",
                substance,
            ).strip()

            headline_words = set(
                re.findall(
                    r"\b[a-z0-9]{2,}\b",
                    title.lower(),
                )
            )

            snippet_words = set(
                re.findall(
                    r"\b[a-z0-9]{2,}\b",
                    snippet.lower(),
                )
            )

            headline_overlap = (
                len(headline_words & snippet_words)
                / len(headline_words)
                if headline_words
                else 0.0
            )

            if (
                len(snippet) >= 25
                and len(substance) >= 12
                and len(substance.split()) >= 3
            ):
                result["analysis"] = analyze_article(
                    result,
                    snippet,
                    active_symbols=active_symbols,
                )

                if result["analysis"].get("status") == "analyzed":
                    result["analysis"]["status"] = (
                        "analyzed_snippet_only"
                    )

                    result["analysis"]["text_quality"] = (
                        "snippet_only"
                    )

                    result["analysis"]["limitations"] = (
                        "Analysis used an RSS snippet rather than "
                        "a sufficiently long extracted article. "
                        "Claims are not independently verified."
                    )

                    result["text_status"] = (
                        "snippet_only_or_incomplete"
                    )
                else:
                    result["text_status"] = (
                        "snippet_only_or_incomplete"
                    )
            else:
                # Headline-only triage: retain and classify the candidate with
                # explicit low confidence instead of rejecting it for missing body text.
                headline = str(result.get("page_title") or result.get("title") or "").strip()
                headline_input = dict(result)
                headline_input["title"] = ""
                headline_analysis = analyze_article(
                    headline_input,
                    headline,
                    active_symbols=active_symbols,
                ) if len(headline) >= 12 else {
                    "status": "candidate_unreadable",
                    "summary": "",
                    "mentioned_assets": [],
                    "detected_impact_events": [],
                    "sentiment": "unknown",
                }
                headline_analysis["status"] = (
                    "headline_only" if headline_analysis.get("status") == "analyzed"
                    else headline_analysis.get("status", "candidate_unreadable")
                )
                headline_analysis["text_quality"] = "headline_only_low_confidence"
                headline_analysis["confidence"] = "low"
                headline_analysis["limitations"] = "Publisher body text was unavailable; classification is based on the headline only."
                result["analysis"] = headline_analysis
                result["text_status"] = "headline_only_or_incomplete"

    except Exception as error:
        result["processing_error"] = (
            f"{type(error).__name__}: {error}"
        )

        print(
            f"[ANALYSIS ERROR] {result['processing_error']}"
        )

        result["analysis"] = {
            "status": "processing_failed",
            "text_quality": "unavailable",
            "error": result["processing_error"],
        }

    result["processed_at"] = utc_now()

    return result

def article_relevance_score(article, active_symbols):
    """Rank candidates by active-asset relevance and publication freshness."""
    title = str(article.get("title", ""))
    description = str(article.get("description", ""))
    text = f"{title} {description}".upper()
    score = 0.0
    matched = 0
    for pair_symbol in normalize_active_symbols(active_symbols):
        ticker = pair_symbol[:-4]
        aliases = ASSET_NAME_ALIASES.get(ticker, ())
        direct = bool(re.search(
            r"(?<![A-Z0-9])" + re.escape(pair_symbol) + r"(?![A-Z0-9])",
            text,
        ))
        explicit = bool(re.search(
            r"(?<![A-Z0-9])\$" + re.escape(ticker) + r"(?![A-Z0-9])",
            text,
        ))
        named = any(re.search(
            r"(?<!\w)" + re.escape(alias.upper()) + r"(?!\w)", text
        ) for alias in aliases)
        ticker_match = direct or explicit or named
        if len(ticker) >= 4 and not ticker_match:
            ticker_match = bool(re.search(
                r"(?<![A-Z0-9])" + re.escape(ticker) + r"(?![A-Z0-9])",
                text,
            ))
        if ticker_match:
            matched += 1
    score += min(matched, 5) * 12.0

    published = parse_published_datetime(
        article.get("published_at") or article.get("page_published_at")
    )
    if published:
        age_hours = max(0.0, (datetime.now(timezone.utc) - published).total_seconds() / 3600)
        if age_hours <= 2:
            score += 12
        elif age_hours <= 6:
            score += 9
        elif age_hours <= 24:
            score += 6
        elif age_hours <= 72:
            score += 3
        elif age_hours > 24 * 14:
            score -= 5
    else:
        score -= 1

    title_lower = title.lower()
    event_terms = (
        "hack", "exploit", "listing", "delisting", "etf", "approval",
        "lawsuit", "sec", "fed", "rate decision", "token unlock",
        "airdrop", "mainnet", "outage", "liquidation", "depeg",
        "bankruptcy", "memecoin", "meme coin", "whale", "federal reserve",
        "fed", "fomc", "inflation", "interest rate", "treasury yields",
        "dollar liquidity", "jobs report", "nonfarm payrolls",
    )
    if any(term in title_lower for term in event_terms):
        score += 5 if any(term in title_lower for term in ("federal reserve", "fomc", "inflation", "interest rate", "treasury yields", "dollar liquidity", "jobs report", "nonfarm payrolls")) else 3
    if article.get("content_type") == "social_post":
        score += 1
    return score


def select_articles_for_processing(articles, active_symbols, limit):
    """Choose a recent, symbol-relevant and publisher-diverse article set."""
    ranked = sorted(
        articles,
        key=lambda item: article_relevance_score(item, active_symbols),
        reverse=True,
    )
    selected = []
    deferred = []
    publisher_counts = {}
    max_per_publisher = 4
    for article in ranked:
        publisher = (
            article.get("source")
            or domain_of(article.get("url", ""))
            or "unknown"
        ).lower()
        if publisher_counts.get(publisher, 0) >= max_per_publisher:
            deferred.append(article)
            continue
        selected.append(article)
        publisher_counts[publisher] = publisher_counts.get(publisher, 0) + 1
        if len(selected) >= limit:
            break
    if len(selected) < limit:
        for article in deferred:
            selected.append(article)
            if len(selected) >= limit:
                break
    return selected


def aggregate_social_evidence(records, active_symbols):
    """Aggregate community chatter without treating posts as verified facts."""
    aggregates = {}
    for record in records:
        if record.get("content_type") != "social_post":
            continue
        if record.get("social_class") == "technical_security_intelligence" or record.get("market_sentiment_eligible") is False:
            continue
        analysis = record.get("analysis", {})
        if not isinstance(analysis, dict) or analysis.get("status") != "analyzed":
            continue
        if float(analysis.get("social_quality_score", 0.5) or 0.0) < 0.40:
            continue
        platform = str(record.get("social_platform") or "unknown")
        author = str(record.get("social_author") or "")
        author_hash = hashlib.sha256(author.casefold().encode("utf-8")).hexdigest()[:16] if author else ""
        sentiment = str(analysis.get("sentiment") or "unknown")
        for asset in analysis.get("mentioned_assets", []) or []:
            if asset not in aggregates:
                aggregates[asset] = {
                    "posts": 0, "platforms": set(), "authors": set(),
                    "sentiment": {"positive": 0, "negative": 0, "mixed_or_neutral": 0, "unknown": 0},
                    "engagement": 0,
                }
            item = aggregates[asset]
            item["posts"] += 1
            item["platforms"].add(platform)
            if author_hash:
                item["authors"].add(author_hash)
            item["sentiment"][sentiment if sentiment in item["sentiment"] else "unknown"] += 1
            metrics = record.get("social_metrics", {})
            if isinstance(metrics, dict):
                item["engagement"] += sum(
                    max(0, int(value)) for value in metrics.values()
                    if isinstance(value, (int, float)) and not isinstance(value, bool)
                )
    result = {}
    for asset, item in aggregates.items():
        authors = len(item["authors"])
        platforms = len(item["platforms"])
        # A meaningful sample requires breadth, not just a high like count.
        sufficiently_broad = authors >= 8 and platforms >= 2 and item["posts"] >= 10
        result[asset] = {
            "posts": item["posts"],
            "unique_authors": authors,
            "platforms": sorted(item["platforms"]),
            "platform_count": platforms,
            "sentiment_counts": item["sentiment"],
            "engagement_total": item["engagement"],
            "sample_quality": "broad_multi_platform_sample" if sufficiently_broad else "limited_or_unrepresentative_sample",
            "is_verified_fact": False,
            "is_market_signal": False,
            "interpretation": "Community attention only; not evidence that the underlying claim is true or that price must move in this direction.",
        }
    return result


def save_verified_news_to_memory(records):
    """Persist only readable, high-confidence, verified editorial evidence.

    Snippets, social posts, rumours and single-source unverified reports are
    intentionally excluded. The returned counters explain every exclusion.
    """
    try:
        import memory as memory_module
    except Exception as error:
        print(f"[MEMORY WARNING] memory.py unavailable: {type(error).__name__}: {error}")
        return {
            "status": "unavailable", "saved": 0, "inserted": 0,
            "duplicates": 0, "skipped": len(records), "failed": 0,
            "skip_reasons": {"memory_module_unavailable": len(records)},
        }

    inserted = duplicates = skipped = failed = 0
    skip_reasons = {}
    expected_readback = set()
    remote_synced = 0

    def skip(reason):
        nonlocal skipped
        skipped += 1
        skip_reasons[reason] = skip_reasons.get(reason, 0) + 1

    for record in records:
        if record.get("content_type") == "social_post":
            skip("social_posts_not_stored_as_verified_news")
            continue
        analysis = record.get("analysis", {})
        if not isinstance(analysis, dict) or analysis.get("status") != "analyzed":
            skip("article_not_fully_analyzed")
            continue
        full_text = str(record.get("full_text") or "").strip()
        if len(full_text) < 500 or analysis.get("text_quality") != "full_text_python":
            skip("full_article_text_unavailable")
            continue
        source_info = analysis.get("source_classification", {})
        is_primary = bool(source_info.get("primary")) if isinstance(source_info, dict) else False
        corroborated = analysis.get("event_verification_status") == "corroborated_by_independent_sources"
        if not (is_primary or corroborated):
            skip("no_primary_source_or_independent_corroboration")
            continue
        if analysis.get("rumor_language_detected"):
            skip("rumour_or_unverified_language")
            continue
        confidence = float(analysis.get("evidence_confidence", 0.0) or 0.0)
        if confidence < 0.78:
            skip("evidence_confidence_below_0_78")
            continue
        source_url = normalize_url(record.get("url") or record.get("original_url") or "")
        if not source_url:
            skip("missing_source_url")
            continue
        summary = str(analysis.get("summary") or record.get("title") or "").strip()
        claims = analysis.get("reported_claims_unverified", [])
        events = analysis.get("detected_impact_events", [])
        assets = analysis.get("mentioned_assets", [])
        sources = sorted(set(
            source for detail in analysis.get("event_verification_details", [])
            for source in detail.get("independent_publishers", [])
        ))
        market_conclusion = analysis.get("market_conclusion", {})
        content_lines = [
            f"Сводка: {summary}",
            f"Активы: {', '.join(assets) if assets else 'не определены'}",
            f"События: {', '.join(events) if events else 'не классифицированы'}",
            f"Проверка: {analysis.get('evidence_conclusion', 'подтверждение источника')}",
            f"Рыночный вывод: {market_conclusion.get('conclusion', 'Направление не определяется только по новости.') if isinstance(market_conclusion, dict) else 'Направление не определяется только по новости.'}",
        ]
        if claims:
            content_lines.append("Заявления из материала (пересказ источника): " + " | ".join(str(item)[:350] for item in claims[:3]))
        if sources:
            content_lines.append("Независимые издатели: " + ", ".join(sources))
        retention = classify_news_retention(record)
        published_dt = parse_published_datetime(
            record.get("published_at") or record.get("page_published_at")
        ) or datetime.now(timezone.utc)
        expires_dt = published_dt + timedelta(days=retention.get("retention_days", DEFAULT_NEWS_RETENTION_DAYS))
        if expires_dt <= datetime.now(timezone.utc):
            skip("retention_period_already_expired")
            continue
        metadata = {
            "knowledge_type": "verified_news_evidence",
            "verification_status": "primary_source" if is_primary else "cross_publisher_corroborated",
            "source_tier": source_info.get("tier", "unknown") if isinstance(source_info, dict) else "unknown",
            "source_domains": sorted(set([domain_of(source_url)] + sources)),
            "event_types": events,
            "assets": assets,
            "published_at": record.get("published_at") or record.get("page_published_at"),
            "retention_days": retention.get("retention_days", DEFAULT_NEWS_RETENTION_DAYS),
            "expires_at": expires_dt.isoformat(),
            "utility": 0.72 if corroborated else 0.70,
            "protected": False,
            "permanent": False,
            "confirmed": bool(is_primary or corroborated),
            "is_verified_fact": True,
            "social_content_stored": False,
        }
        category = "news_security" if "major_security_incident" in events else "news_regulation" if "regulatory_decision" in events or "etf_decision" in events else "news_market_event"
        try:
            memory_title = str(record.get("title") or "Verified crypto news")[:500]
            content_payload = "\n".join(content_lines)[:12000]
            readback_identity = (
                memory_title.casefold(),
                hashlib.sha256(content_payload.encode("utf-8")).hexdigest(),
            )
            result = memory_module.save_knowledge(
                category=category,
                title=memory_title,
                content=content_payload,
                source_url=source_url,
                source_name=str(record.get("source") or "publisher")[:200],
                confidence=min(0.89, confidence),
                metadata=metadata,
            )
            if isinstance(result, dict) and result.get("saved") is False:
                failed += 1
            elif isinstance(result, dict) and result.get("inserted") is False:
                duplicates += 1
                expected_readback.add(readback_identity)
                if result.get("remote_synced") is True:
                    remote_synced += 1
            else:
                inserted += 1
                expected_readback.add(readback_identity)
                if isinstance(result, dict) and result.get("remote_synced") is True:
                    remote_synced += 1
        except Exception as error:
            failed += 1
            print(f"[MEMORY SAVE ERROR] {type(error).__name__}: {error}")

    readback_status = "not_tested_no_eligible_records"
    readback_verified = 0
    readback_missing = 0
    if expected_readback:
        try:
            recent_reader = getattr(memory_module, "get_recent_knowledge", None)
            if not callable(recent_reader):
                raise RuntimeError("memory.get_recent_knowledge is unavailable")
            recent_records = recent_reader(limit=min(1000, max(20, len(expected_readback) * 3)))
            observed = set()
            for item in recent_records or []:
                if not isinstance(item, dict):
                    continue
                title_value = str(item.get("title") or "").casefold()
                content_value = str(item.get("content") or "")
                if not title_value or not content_value:
                    continue
                observed.add((
                    title_value,
                    hashlib.sha256(content_value.encode("utf-8")).hexdigest(),
                ))
            readback_verified = len(expected_readback & observed)
            readback_missing = len(expected_readback - observed)
            readback_status = (
                "verified_title_and_content_source_url_not_exposed"
                if readback_missing == 0
                else "partial_title_and_content_readback"
            )
        except Exception as error:
            readback_status = f"readback_error:{type(error).__name__}"
            readback_missing = len(expected_readback)
            print(f"[MEMORY READBACK ERROR] {type(error).__name__}: {error}")

    # MEMORY 3.8 uses local-first SQLite writes plus a durable retry queue.
    # MAIN owns periodic sync_pending() retries so NEWS never blocks a scan
    # waiting on Supabase; this report reflects the real health/queue state.
    health_function = getattr(memory_module, "memory_health", None)
    sync_function = getattr(memory_module, "sync_pending", None)
    health = {
        "status": "health_unavailable",
        "supabase_configured": bool(os.getenv("KRYPTOMAN_KRYPTOMAN_SUPABASE_DB_URL", "").strip()),
        "health_api_available": callable(health_function),
        "sync_api_available": callable(sync_function),
    }
    if callable(health_function):
        try:
            candidate_health = health_function()
            if isinstance(candidate_health, dict):
                health.update(candidate_health)
                health["status"] = "available"
        except Exception as error:
            health["health_error"] = f"{type(error).__name__}: {error}"
    sync_result = None  # MAIN's background worker performs bounded queue retries.
    if not health.get("supabase_configured"):
        remote_sync_status = "local_only_supabase_not_configured"
    elif health.get("psycopg_available") is False:
        remote_sync_status = "pending_driver_unavailable"
    elif not callable(sync_function):
        remote_sync_status = "pending_sync_api_unavailable"
    else:
        try:
            pending_sync_count = max(0, int(health.get("pending_sync", 0) or 0))
        except (TypeError, ValueError, OverflowError):
            pending_sync_count = 0
            health["pending_sync_value_invalid"] = True
        if pending_sync_count > 0:
            remote_sync_status = "queued_for_main_background_sync"
        else:
            remote_sync_status = "no_pending_sync_records"
    status = "saved" if inserted else "duplicates_only" if duplicates else "available_no_eligible_records" if not failed else "partial_failure"
    return {
        "status": status,
        "memory_module_loaded": True,
        "saved": inserted + duplicates,
        "inserted": inserted,
        "duplicates": duplicates,
        "skipped": skipped,
        "failed": failed,
        "eligible": inserted + duplicates + failed,
        "readback_status": readback_status,
        "readback_verified": readback_verified,
        "readback_missing": readback_missing,
        "remote_synced": remote_synced,
        "remote_sync_status": remote_sync_status,
        "remote_sync_result": sync_result,
        "skip_reasons": skip_reasons,
        "memory_health": health,
    }

def save_social_context_to_memory(social_evidence):
    """Keep community aggregates in the current analysis only, not durable memory.

    Social discussion is volatile and cannot verify the underlying claim. It is
    returned to main.py as runtime context, while MemoryPy receives only
    qualifying primary-source or independently corroborated editorial events.
    """
    return {
        "saved": 0,
        "skipped": len(social_evidence or {}),
        "failed": 0,
        "reason": "volatile_social_context_not_persisted",
    }


def evaluate_news_quality(counts, source_status, memory_result=None):
    """Evaluate evidence quality separately from successful cycle execution."""
    counts = counts if isinstance(counts, dict) else {}
    source_status = source_status if isinstance(source_status, dict) else {}
    memory_result = memory_result if isinstance(memory_result, dict) else {}

    selected_news = int(counts.get("publisher_articles_selected", 0) or 0)
    processed_news = int(counts.get("fully_analyzed", 0) or 0)
    partial_news = int(counts.get("snippet_or_partial", 0) or 0)
    no_text = int(counts.get("no_usable_text", 0) or 0)
    failed_news = int(counts.get("processing_failed", 0) or 0)
    rejected_news = int(counts.get("rejected_editorial", 0) or 0)
    other_status_news = int(counts.get("other_status", 0) or 0)
    successful_analysis_count = processed_news + partial_news
    analysis_attempt_coverage = (
        processed_news + partial_news + no_text + failed_news
        + rejected_news + other_status_news
    ) / selected_news if selected_news else None
    full_text_rate = processed_news / selected_news if selected_news else None
    analysis_success_rate = successful_analysis_count / selected_news if selected_news else None

    rss = source_status.get("rss", {}) if isinstance(source_status.get("rss"), dict) else {}
    feeds_requested = int(rss.get("feeds_requested", 0) or 0)
    feeds_ok = int(rss.get("feeds_ok", 0) or 0)
    feed_availability = feeds_ok / feeds_requested if feeds_requested else None

    social_diag = source_status.get("social_diagnostics", {})
    platform_counts = social_diag.get("platform_post_counts", {}) if isinstance(social_diag, dict) else {}
    platforms_with_results = sum(1 for value in platform_counts.values() if int(value or 0) > 0)
    source_states = social_diag.get("source_states", {}) if isinstance(social_diag, dict) else {}
    social_routes_configured = len(source_states)
    social_routes_available = sum(
        1 for item in source_states.values()
        if isinstance(item, dict) and item.get("state") in {"success_with_data", "success_empty", "success_no_matching_posts", "partial_success"}
    )

    memory_inserted = int(memory_result.get("inserted", 0) or 0)
    memory_duplicates = int(memory_result.get("duplicates", 0) or 0)
    memory_failed = int(memory_result.get("failed", 0) or 0)
    memory_eligible = int(memory_result.get("eligible", 0) or 0)
    readback_status = str(memory_result.get("readback_status") or "not_tested_no_eligible_records")
    readback_ok = readback_status in {
        "verified",
        "verified_title_and_content_source_url_not_exposed",
    }
    if memory_failed:
        memory_verification = "write_failed"
    elif readback_ok:
        memory_verification = "write_and_readback_verified"
    elif memory_eligible == 0:
        memory_verification = "not_tested_no_eligible_records"
    else:
        memory_verification = readback_status

    gates = {
        "full_text_rate_at_least_50_percent": full_text_rate is None or full_text_rate >= 0.50,
        "analysis_success_rate_at_least_80_percent": analysis_success_rate is None or analysis_success_rate >= 0.80,
        "rss_availability_at_least_80_percent": feed_availability is None or feed_availability >= 0.80,
        "memory_write_not_failed": memory_failed == 0,
        "memory_write_and_readback_verified": memory_verification == "write_and_readback_verified",
    }
    hard_failure = (
        (feeds_requested > 0 and feeds_ok == 0 and int(counts.get("social_posts_collected", 0) or 0) == 0)
        or (selected_news > 0 and failed_news == selected_news)
        or memory_failed > 0
        or (memory_eligible > 0 and not readback_ok)
    )
    if hard_failure:
        quality_status = "FAIL"
    elif all(gates.values()):
        quality_status = "PASS"
    else:
        quality_status = "PARTIAL PASS"

    return {
        "quality_status": quality_status,
        "gates": gates,
        "metrics": {
            "full_text_rate": round(full_text_rate, 4) if full_text_rate is not None else None,
            "analysis_success_rate": round(analysis_success_rate, 4) if analysis_success_rate is not None else None,
            "analysis_attempt_coverage_rate": round(analysis_attempt_coverage, 4) if analysis_attempt_coverage is not None else None,
            "rss_feed_availability_rate": round(feed_availability, 4) if feed_availability is not None else None,
            "platforms_with_results": platforms_with_results,
            "social_routes_configured": social_routes_configured,
            "social_routes_available": social_routes_available,
            "memory_inserted": memory_inserted,
            "memory_duplicates": memory_duplicates,
            "memory_failed": memory_failed,
            "memory_eligible": memory_eligible,
            "memory_readback_verified": int(memory_result.get("readback_verified", 0) or 0),
            "memory_readback_missing": int(memory_result.get("readback_missing", 0) or 0),
            "memory_remote_synced": int(memory_result.get("remote_synced", 0) or 0),
            "memory_remote_sync_status": memory_result.get("remote_sync_status", "unknown"),
            "memory_verification": memory_verification,
        },
        "thresholds": {
            "full_text_rate_minimum": 0.50,
            "analysis_success_rate_minimum": 0.80,
            "rss_feed_availability_minimum": 0.80,
        },
    }


def _run_news_intelligence_unlocked(active_symbols=None):
    """Run deterministic collection, filtering, analysis and evidence persistence.

    Returns the list contract expected by main.py. Full operational statistics
    are available through get_last_run_report(). Social posts are runtime-only;
    they are never archived as editorial facts.
    """
    global LAST_RUN_REPORT
    active_symbols, symbol_source = resolve_active_symbols(active_symbols)
    active_universe_error = (
        ACTIVE_UNIVERSE_CACHE.get("last_error")
        if str(symbol_source).startswith("bybit_unavailable")
        else None
    )
    started_at = datetime.now(timezone.utc)
    with _HTTP_COLLECTOR_LOCK:
        HTTP_ERROR_DIAGNOSTICS.clear()
    counts = {
        "publisher_articles_discovered": 0,
        "social_posts_collected": 0,
        "archive_known_ids": 0,
        "already_seen_or_duplicate": 0,
        "publisher_articles_selected": 0,
        "social_posts_selected": 0,
        "total_selected": 0,
        "processed": 0,
        "fully_analyzed": 0,
        "snippet_or_partial": 0,
        "no_usable_text": 0,
        "processing_failed": 0,
        "rejected_editorial": 0,
        "other_status": 0,
        "rejected_or_failed": 0,
        "social_analyzed": 0,
        "social_rejected": 0,
        "editorial_archived": 0,
        "important_events_detected": 0,
        "corroborated_articles": 0,
    }
    memory_result = {"status": "not_run", "inserted": 0, "duplicates": 0, "skipped": 0, "failed": 0}
    social_memory_result = {"saved": 0, "skipped": 0, "failed": 0}
    print("=" * 76)
    print(f"{APP_NAME} | v{MODULE_VERSION}")
    print("Режим: детерминированный Python; LLM/Ollama не используются")
    print(f"Активные Bybit USDT perpetual: {len(active_symbols)} | источник: {symbol_source}")
    if active_universe_error:
        print(f"[BYBIT UNIVERSE ERROR] {active_universe_error}")
    print("Сбор: редакционные RSS/поиск + доступные публичные API сообществ")

    try:
        known_ids = load_archive_ids(active_symbols=active_symbols)
        counts["archive_known_ids"] = len(known_ids)
        discovered = collect_articles(active_symbols=active_symbols)
        social_posts, social_status = collect_social_posts(active_symbols)
        counts["publisher_articles_discovered"] = len(discovered)
        counts["social_posts_collected"] = len(social_posts)
        print(f"Редакционных материалов обнаружено: {len(discovered)}")
        print(f"Публичных социальных публикаций собрано: {len(social_posts)}")

        candidates = list(discovered) + list(social_posts)
        new_candidates = []
        universe_key = hashlib.sha256(",".join(active_symbols).encode("utf-8")).hexdigest()[:12]
        now_epoch = time.time()
        for seen_key, seen_time in list(SOCIAL_SEEN_POSTS.items()):
            if now_epoch - seen_time > 300:
                SOCIAL_SEEN_POSTS.pop(seen_key, None)

        run_seen_identities = set()
        for item in candidates:
            if not isinstance(item, dict):
                counts["already_seen_or_duplicate"] += 1
                continue
            if item.get("content_type") == "social_post":
                platform = str(item.get("social_platform") or "unknown")
                post_id = str(item.get("social_post_id") or "")
                social_key = f"{universe_key}:{platform}:{post_id}" if post_id else f"{universe_key}:{normalize_url(item.get('url', ''))}"
                if social_key and social_key in SOCIAL_SEEN_POSTS:
                    counts["already_seen_or_duplicate"] += 1
                    continue
            identities = {article_id(item)}
            url = normalize_url(item.get("url", ""))
            if url:
                identities.add(article_id({"url": url, "title": item.get("title", "")}))
            if not identities.isdisjoint(known_ids) or not identities.isdisjoint(run_seen_identities):
                counts["already_seen_or_duplicate"] += 1
                continue
            run_seen_identities.update(identities)
            new_candidates.append(item)

        news_candidates = [x for x in new_candidates if x.get("content_type") != "social_post"]
        social_candidates = [x for x in new_candidates if x.get("content_type") == "social_post"]
        selected_news = select_articles_for_processing(news_candidates, active_symbols, MAX_ARTICLES_PER_RUN)
        selected_social = select_articles_for_processing(social_candidates, active_symbols, MAX_SOCIAL_POSTS_PER_RUN)
        selected = selected_news + selected_social
        counts.update({
            "publisher_articles_selected": len(selected_news),
            "social_posts_selected": len(selected_social),
            "total_selected": len(selected),
        })
        print(f"Повторные/дублирующие материалы пропущены: {counts['already_seen_or_duplicate']}")
        print(f"Выбрано для анализа: новости={len(selected_news)}, сообщества={len(selected_social)}")

        if not selected:
            source_status = get_news_source_status()
            rss_state = source_status.get("rss", {}) if isinstance(source_status.get("rss"), dict) else {}
            all_rss_failed = bool(rss_state.get("feeds_requested")) and int(rss_state.get("feeds_ok", 0) or 0) == 0
            no_social_results = int(counts.get("social_posts_collected", 0) or 0) == 0
            cycle_status = "failed_no_data_sources" if all_rss_failed and no_social_results else "completed_no_new_materials"
            quality = evaluate_news_quality(counts, source_status, memory_result)
            if cycle_status == "failed_no_data_sources":
                quality["quality_status"] = "FAIL"
            LAST_RUN_REPORT = {
                "module_version": MODULE_VERSION, "status": cycle_status,
                "quality": quality,
                "active_symbols": active_symbols, "symbol_source": symbol_source,
                "active_universe_error": active_universe_error,
                "source_status": source_status, "counts": counts,
                "memory": {"news": memory_result, "social_aggregates": social_memory_result},
                "last_run": {"started_at": started_at.isoformat(), "finished_at": utc_now(), "duration_seconds": round((datetime.now(timezone.utc)-started_at).total_seconds(), 2)},
            }
            print("Новых материалов для анализа нет. Архив не изменялся.")
            print_news_run_report(LAST_RUN_REPORT)
            return []

        from concurrent.futures import ThreadPoolExecutor
        def safe_process(item):
            try:
                return process_article(item, active_symbols=active_symbols)
            except Exception as error:
                failed = dict(item)
                failed["analysis"] = {"status": "processing_failed", "error": f"{type(error).__name__}: {error}", "mentioned_assets": [], "detected_impact_events": []}
                failed["text_status"] = "processing_error"
                failed["processed_at"] = utc_now()
                return failed

        with ThreadPoolExecutor(max_workers=ARTICLE_WORKERS) as executor:
            processed = list(executor.map(safe_process, selected))
        counts["processed"] = len(processed)
        for index, record in enumerate(processed, start=1):
            analysis = record.get("analysis", {}) if isinstance(record.get("analysis"), dict) else {}
            status = str(analysis.get("status", "unknown"))
            is_social = record.get("content_type") == "social_post"
            if is_social:
                if status in {"analyzed", "context_only", "headline_only"}:
                    counts["social_analyzed"] += 1
                else:
                    counts["social_rejected"] += 1
            elif status == "analyzed":
                counts["fully_analyzed"] += 1
            elif status in {"analyzed_snippet_only", "snippet_only", "partial", "headline_only"}:
                counts["snippet_or_partial"] += 1
            elif status == "no_usable_article_text":
                counts["no_usable_text"] += 1
                counts["rejected_or_failed"] += 1
            elif status == "processing_failed" or status == "failed":
                counts["processing_failed"] += 1
                counts["rejected_or_failed"] += 1
            elif status == "rejected":
                counts["rejected_editorial"] += 1
                counts["rejected_or_failed"] += 1
            elif status in {"unavailable", "error"}:
                counts["other_status"] += 1
                counts["rejected_or_failed"] += 1
            else:
                counts["other_status"] += 1
                counts["rejected_or_failed"] += 1

            # Social discussion can mention an event but is not counted as
            # editorial event evidence or independent corroboration.
            if not is_social and analysis.get("detected_impact_events"):
                counts["important_events_detected"] += len(analysis.get("detected_impact_events") or [])
            title = str(record.get("title", "Без заголовка"))[:145]
            published = record.get("published_at") or record.get("page_published_at") or "дата не указана"
            print(f"   Дата: {published} | Ссылка: {record.get('url', '')}")
            if record.get("description"):
                print("   Фрагмент:", normalize_text(str(record.get("description")))[:280])
            assets = analysis.get("mentioned_assets", []) or []
            events = analysis.get("detected_impact_events", []) or []
            print(f"[{index}/{len(processed)}] {status} | {record.get('source','unknown')} | {title}")
            if assets:
                print("   Активы:", ", ".join(str(x) for x in assets[:12]))
            if events:
                print("   События:", ", ".join(str(x) for x in events[:8]))
            if analysis.get("summary"):
                print("   Суть:", str(analysis.get("summary"))[:360])

        corroborate_news_events(processed)
        counts["corroborated_articles"] = sum(
            1 for r in processed
            if isinstance(r.get("analysis"), dict)
            and r["analysis"].get("event_verification_status") == "corroborated_by_independent_sources"
        )
        social_evidence = aggregate_social_evidence(processed, active_symbols)
        memory_result = save_verified_news_to_memory(processed)
        social_memory_result = save_social_context_to_memory(social_evidence)

        for record in processed:
            if record.get("content_type") == "social_post":
                platform = str(record.get("social_platform") or "unknown")
                post_id = str(record.get("social_post_id") or "")
                social_key = f"{universe_key}:{platform}:{post_id}" if post_id else f"{universe_key}:{normalize_url(record.get('url', ''))}"
                if social_key:
                    SOCIAL_SEEN_POSTS[social_key] = time.time()
                    if len(SOCIAL_SEEN_POSTS) > 10000:
                        oldest_key = min(SOCIAL_SEEN_POSTS, key=SOCIAL_SEEN_POSTS.get)
                        SOCIAL_SEEN_POSTS.pop(oldest_key, None)
                continue
            record["active_symbols"] = list(active_symbols)
            record["symbol_source"] = symbol_source
            record["archive_processing_state"] = (
                "completed_full_text"
                if record.get("analysis", {}).get("status") == "analyzed"
                and record.get("text_status") not in {"snippet_only_or_incomplete", "google_news_unresolved"}
                else "retryable_incomplete"
            )
            if record["archive_processing_state"] == "retryable_incomplete":
                text_status = str(
                    record.get("source_fetch_status")
                    or record.get("text_status")
                    or ""
                )
                if text_status == "http_error_403":
                    record["retry_after_seconds"] = 3600
                elif text_status == "http_error_429":
                    record["retry_after_seconds"] = 900
                elif text_status.startswith("http_error_5"):
                    record["retry_after_seconds"] = 300
                elif text_status in {"source_cooldown", "google_news_unresolved"}:
                    record["retry_after_seconds"] = 900
                else:
                    record["retry_after_seconds"] = 1800
            save_archive_record(record)
            counts["editorial_archived"] += 1

        source_status = get_news_source_status()
        quality = evaluate_news_quality(counts, source_status, memory_result)
        LAST_RUN_REPORT = {
            "module_version": MODULE_VERSION, "status": "completed",
            "quality": quality,
            "active_symbols": active_symbols, "symbol_source": symbol_source,
            "active_universe_error": active_universe_error,
            "source_status": source_status, "counts": counts,
            "candidates": [{
                "title": r.get("title", ""), "source": r.get("source", ""),
                "published_at": r.get("published_at") or r.get("page_published_at"),
                "url": r.get("url", ""), "description": r.get("description", ""),
                "text_status": r.get("text_status", ""),
                "analysis_status": (r.get("analysis") or {}).get("status", "unknown"),
                "mentioned_assets": (r.get("analysis") or {}).get("mentioned_assets", []),
                "summary": (r.get("analysis") or {}).get("summary", ""),
                "confidence": (r.get("analysis") or {}).get("confidence", "normal"),
            } for r in processed],
            "memory": {"news": memory_result, "social_aggregates": social_memory_result},
            "last_run": {"started_at": started_at.isoformat(), "finished_at": utc_now(), "duration_seconds": round((datetime.now(timezone.utc)-started_at).total_seconds(), 2)},
        }
        print_news_run_report(LAST_RUN_REPORT)
        # MAIN 16 accepts full_text_candidate. Keep NEWS's internal
        # full_text_python label for analysis, memory and archive; expose the
        # compatibility label only on the returned MAIN-facing copy.
        for _record in processed:
            _analysis = _record.get("analysis")
            if isinstance(_analysis, dict) and _analysis.get("text_quality") == "full_text_python":
                _analysis["text_quality_internal"] = "full_text_python"
                _analysis["text_quality"] = "full_text_candidate"
        return processed
    except Exception as error:
        LAST_RUN_REPORT = {
            "module_version": MODULE_VERSION, "status": "failed",
            "error": f"{type(error).__name__}: {error}",
            "active_symbols": active_symbols, "symbol_source": symbol_source,
            "source_status": get_news_source_status(), "counts": counts,
            "memory": {"news": memory_result, "social_aggregates": social_memory_result},
            "last_run": {"started_at": started_at.isoformat(), "finished_at": utc_now(), "duration_seconds": round((datetime.now(timezone.utc)-started_at).total_seconds(), 2)},
        }
        print_news_run_report(LAST_RUN_REPORT)
        raise



def run_news_intelligence(active_symbols=None):
    """Serialize complete NEWS cycles within and across OS processes."""
    with _NEWS_RUN_LOCK, _news_cycle_file_lock():
        return _run_news_intelligence_unlocked(active_symbols=active_symbols)


def print_news_run_report(report):
    """Human-readable operational report; details also remain machine-readable."""
    counts = report.get("counts", {})
    memory = report.get("memory", {})
    print("-" * 76)
    print(f"NEWS {MODULE_VERSION} — ИТОГ ЦИКЛА")
    print("Статус цикла:", report.get("status"))
    quality = report.get("quality", {})
    if quality:
        print("Оценка качества:", quality.get("quality_status", "NOT_EVALUATED"))
        print("Метрики качества:", quality.get("metrics", {}))
        print("Контрольные пороги:", quality.get("thresholds", {}))
        print("Проверки:", quality.get("gates", {}))
    print("Активные символы:", len(report.get("active_symbols", [])))
    for key in (
        "publisher_articles_discovered", "social_posts_collected",
        "already_seen_or_duplicate", "publisher_articles_selected",
        "social_posts_selected", "processed", "fully_analyzed",
        "snippet_or_partial", "no_usable_text", "processing_failed",
        "rejected_editorial", "rejected_or_failed", "social_analyzed",
        "social_rejected", "important_events_detected",
        "corroborated_articles", "editorial_archived",
    ):
        print(f"{key}: {counts.get(key, 0)}")
    print("Примечание: исходы редакционных материалов взаимоисключающие; социальные публикации считаются отдельно.")
    print("Memory news:", memory.get("news", {}))
    print("Memory social aggregates:", memory.get("social_aggregates", {}))
    source = report.get("source_status", {})
    print("RSS status:", source.get("rss", {}))
    print("Social platform status:", {k: v for k, v in source.items() if k not in {"rss", "social_diagnostics"}})
    print("Social diagnostics:", source.get("social_diagnostics", {}))
    last_run = report.get("last_run", {})
    duration = last_run.get("duration_seconds") if isinstance(last_run, dict) else None
    try:
        duration_text = f"{float(duration):.2f}s" if duration is not None else "unavailable"
    except (TypeError, ValueError):
        duration_text = "invalid"
    print(
        "NEWS run duration:", duration_text,
        "| started:", last_run.get("started_at", "n/a") if isinstance(last_run, dict) else "n/a",
        "| finished:", last_run.get("finished_at", "n/a") if isinstance(last_run, dict) else "n/a",
    )
    print("Архив: только append-only редакционные материалы; social posts не архивируются.")
    print("NEWS не формирует торговый сигнал и не размещает ордера.")
    print("-" * 76)


def run_self_tests():
    """Offline deterministic smoke tests. No network and no archive writes."""
    tests = {}
    tests["symbol_normalization"] = normalize_active_symbols(["BTCUSDT", "ethusdt", "bad", "BTCUSDT"]) == ["BTCUSDT", "ETHUSDT"]
    tests["symbol_limit_30"] = len(normalize_active_symbols([f"X{i}USDT" for i in range(40)])) == 30
    tests["url_normalization"] = normalize_url("https://www.example.com/a/?utm_source=x#frag") == normalize_url("https://example.com/a")
    tests["publisher_domains_differ"] = publisher_identity({"url":"https://reuters.com/a"}) != publisher_identity({"url":"https://coindesk.com/a"})
    tests["short_text_not_syndication"] = not detect_syndicated_copy({"title":"BTC outflow","full_text":"short"}, {"title":"BTC outflow","full_text":"short"})
    body = ("The exchange reported a major operational update after reviewing reserve movements and custody balances. " * 12)
    tests["same_copy_detected_as_syndication"] = detect_syndicated_copy({"title":"Exchange reports reserve update","full_text":body}, {"title":"Exchange reserve update reported","full_text":body})
    other_body = ("A separate exchange announced a different wallet maintenance schedule with distinct timing, affected products, and customer withdrawal procedures. " * 12)
    tests["different_story_not_syndication"] = not detect_syndicated_copy({"title":"BTC exchange outflow rises","full_text":body}, {"title":"BTC exchange outflow rises","full_text":other_body})
    tests["exchange_inflow_detected"] = detect_flow_directions("Large BTC exchange inflows were recorded today.")["directions"]["exchange"] == "inflow"
    tests["exchange_outflow_detected"] = detect_flow_directions("Large BTC exchange outflows were recorded today.")["directions"]["exchange"] == "outflow"
    tests["inflow_outflow_distinguished"] = detect_flow_directions("Exchange inflows rose while exchange outflows fell.")["directions"]["exchange"] == "both"
    tests["social_rss_sources_configured"] = len(SOCIAL_RSS_FEEDS) == 7
    tests["hackernews_list_json_schema"] = _decode_json_payload("[1, 2, 3]", expected_types=(list,)) == [1, 2, 3]
    tests["hackernews_rejects_wrong_json_schema"] = False
    try:
        _decode_json_payload('{"unexpected": true}', expected_types=(list,))
    except RuntimeError:
        tests["hackernews_rejects_wrong_json_schema"] = True
    tests["reddit_rss_platform_mapping"] = _social_platform_from_feed("https://www.reddit.com/r/Bitcoin/.rss") == "reddit"
    tests["bitcointalk_rss_platform_mapping"] = _social_platform_from_feed("https://bitcointalk.org/index.php?type=rss") == "bitcointalk"
    tests["social_source_not_configured_is_distinct"] = _social_source_state("not_configured", 0) == "not_configured"
    tests["social_source_empty_is_successful_poll"] = _social_source_state("no_results", 0) == "success_no_matching_posts"
    quality_probe = evaluate_news_quality(
        {"publisher_articles_selected": 10, "fully_analyzed": 8, "snippet_or_partial": 2,
         "processing_failed": 0, "no_usable_text": 0, "social_posts_collected": 1},
        {"rss": {"feeds_requested": 10, "feeds_ok": 9}, "social_diagnostics": {"platform_post_counts": {"reddit": 1}}},
        {"inserted": 1, "duplicates": 0, "failed": 0, "eligible": 1, "readback_status": "verified", "readback_verified": 1},
    )
    tests["quality_gate_reports_pass_only_when_thresholds_met"] = quality_probe["quality_status"] == "PASS"
    tests["collector_api_contract"] = (
        AntiBlockParser is HTTPCollector
        and all(callable(getattr(HTTPCollector, method, None)) for method in (
            "fetch_data", "get_statistics", "get_source_health",
            "save_state", "close",
        ))
    )
    tests["fetch_result_contract"] = all(
        field_name in getattr(FetchResult, "__dataclass_fields__", {})
        for field_name in (
            "content", "status_code", "success", "source", "attempts",
            "elapsed_seconds", "error", "final_url", "error_kind",
        )
    )
    tests["memory_readback_gate_accepts_exact_content_verification"] = (
        evaluate_news_quality(
            {"publisher_articles_selected": 1, "fully_analyzed": 1},
            {"rss": {"feeds_requested": 1, "feeds_ok": 1}},
            {
                "inserted": 1, "duplicates": 0, "failed": 0, "eligible": 1,
                "readback_status": "verified_title_and_content_source_url_not_exposed",
                "readback_verified": 1, "readback_missing": 0,
            },
        )["quality_status"] == "PASS"
    )
    tests["archive_append_api_exists"] = callable(save_archive_record)
    tests["archive_reader_exists"] = callable(load_archive_ids)
    tests["article_fetch_policy_exists"] = callable(download_article_url) and callable(_article_domain_lock)
    # NEWS is deployed with the canonical lowercase memory.py filename.
    news_directory = Path(__file__).resolve().parent
    memory_path = news_directory / "memory.py"
    memory_integration_status = "not_tested_dependency_absent"
    tests["memory_api_signature"] = None  # None is reported as SKIP, never PASS.
    tests["memory_health_and_sync_api"] = None
    if memory_path.is_file():
        memory_integration_status = "present_signature_checked"
        tests["memory_api_signature"] = False
        try:
            memory_tree = ast.parse(memory_path.read_text(encoding="utf-8"))
            save_function = next(
                node for node in memory_tree.body
                if isinstance(node, ast.FunctionDef) and node.name == "save_knowledge"
            )
            params = {arg.arg for arg in save_function.args.args}
            tests["memory_api_signature"] = all(
                name in params for name in (
                    "category", "title", "content", "source_url",
                    "source_name", "confidence", "metadata",
                )
            )
            top_level_functions = {
                node.name for node in memory_tree.body
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
            }
            tests["memory_health_and_sync_api"] = {
                "memory_health", "sync_pending", "get_recent_knowledge"
            }.issubset(top_level_functions)
        except Exception:
            tests["memory_api_signature"] = False
            tests["memory_health_and_sync_api"] = False
    tests["authenticated_social_apis_disabled"] = all(
        collector([])[1] == "policy_disabled_authenticated_or_paid_api"
        for collector in (collect_reddit_posts, collect_x_posts, collect_discord_posts, collect_youtube_posts)
    )
    tests["public_social_registry_excludes_credentialed_apis"] = (
        ACTIVE_SOCIAL_COLLECTORS == ("bluesky", "mastodon", "lemmy", "hackernews", "stackexchange")
        and all(name not in ACTIVE_SOCIAL_COLLECTORS for name in DISABLED_SOCIAL_COLLECTORS)
    )
    tests["policy_disabled_source_state_is_explicit"] = (
        _social_source_state("policy_disabled_authenticated_or_paid_api") == "disabled_by_policy"
    )
    tests["nostr_disabled_until_websocket_ssrf_controls"] = "nostr" in DISABLED_SOCIAL_COLLECTORS and "nostr" not in ACTIVE_SOCIAL_COLLECTORS
    tests["mastodon_never_reads_bearer_token"] = "MASTODON_ACCESS_TOKEN" not in inspect.getsource(collect_mastodon_posts)
    tests["news_cycle_serialization_lock"] = isinstance(_NEWS_RUN_LOCK, type(threading.Lock()))
    tests["news_cycle_os_lock"] = callable(_news_cycle_file_lock)
    tests["archive_write_lock"] = isinstance(_ARCHIVE_WRITE_LOCK, type(threading.RLock()))
    tests["collector_injection_contract_validation"] = callable(configure_http_collector)
    tests["collector_result_contract_validation"] = callable(_validate_collector_result)
    tests["windows_lock_wait_helper"] = callable(_windows_file_lock)
    tests["source_status_deep_copy"] = callable(copy.deepcopy)
    tests["source_status_lock"] = isinstance(_SOURCE_STATUS_LOCK, type(threading.RLock()))
    tests["reddit_public_rss_remains_enabled"] = (
        _social_platform_from_feed("https://www.reddit.com/r/Bitcoin/.rss") == "reddit"
        and bool(SOCIAL_RSS_FEEDS)
    )
    imported_roots = set()
    for node in ast.walk(ast.parse(Path(__file__).read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            imported_roots.update(alias.name.split(".")[0].lower() for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported_roots.add(node.module.split(".")[0].lower())
    tests["no_llm_dependency"] = not bool(
        imported_roots.intersection({"ollama", "openai", "anthropic", "langchain"})
    )
    passed = sum(value is True for value in tests.values())
    failed = sum(value is False for value in tests.values())
    skipped_names = [name for name, value in tests.items() if value is None]
    return {
        "passed": passed,
        "failed": failed,
        "skipped": len(skipped_names),
        "skipped_tests": skipped_names,
        "total": len(tests),
        "tests": tests,
        "external_integrations": {"memory": memory_integration_status},
    }



# ============================================================
# EMBEDDED HTTP COLLECTOR 5.3.3 — single-file deployment
# ============================================================

"""
KRYPTOMAN AI — HTTP COLLECTOR
Version: 5.3.3

Python-only. No LLM / Ollama.
No trading decisions or order execution.

Compatible API:
- HTTPCollector
- FetchResult
- fetch_data()
- get_statistics()
- get_source_health()
- save_state()
- close()
- AntiBlockParser

Security:
- HTTP / HTTPS only
- Public DNS validation
- Pinned-IP connections
- TLS verification and SNI
- HTTPS-to-HTTP redirects forbidden
- Sensitive headers removed cross-origin
- Strict response framing validation
- Bounded response and decompression
- Bounded cache and persistent state
- Bounded retries
- No proxy support
- No CAPTCHA / Cloudflare bypass

Retry semantics:
max_retries is the maximum number of initiated HTTP
requests, including redirect hops and the initial request.
DNS and connection failures do not consume HTTP attempts.

The total deadline is best-effort. Python's standard
getaddrinfo() cannot be forcibly interrupted.

5.3.3 single-file NEWS integration:
- Exposes stable NEWS compatibility wrappers for fetch, text, JSON and diagnostics.
- Per-request timeout is passed through the embedded Collector API.
- Archive persistence is separately protected by an OS-level lock.
"""


import codecs
import email.utils
import http.client
import ipaddress
import json
import logging
import math
import os
import random
import re
import socket
import ssl
import tempfile
import threading
import time
import zlib

from collections import OrderedDict
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit, urljoin, quote


# ============================================================
# CONFIGURATION
# ============================================================

VERSION = "5.3.3"

DEFAULT_TIMEOUT = 15
DEFAULT_TOTAL_TIMEOUT = 90

DEFAULT_RETRIES = 3
DEFAULT_DELAY = 1.5

MAX_RETRIES = 8
MAX_DELAY = 30.0
MAX_TRANSPORT_FAILURES = 5

HTTP_MAX_RESPONSE_BYTES = 5 * 1024 * 1024
MAX_ALLOWED_RESPONSE_BYTES = 32 * 1024 * 1024
READ_CHUNK_BYTES = 64 * 1024

MAX_CACHE_ENTRIES = 300
MAX_ALLOWED_CACHE_ENTRIES = 2000
MAX_CACHE_BYTES = 32 * 1024 * 1024
MAX_ALLOWED_CACHE_BYTES = 256 * 1024 * 1024

DEFAULT_CACHE_TTL = 900.0
CACHE_METADATA_TTL = 7 * 86400.0

DEFAULT_REQUEST_INTERVAL = 1.0

DEFAULT_403_COOLDOWN = 300.0
DEFAULT_429_COOLDOWN = 60.0
MAX_COOLDOWN_SECONDS = 21600.0

MAX_STATE_FILE_BYTES = 40 * 1024 * 1024
MAX_TRACKED_HOSTS = 1000
MAX_REDIRECTS = 8

MAX_ERROR_LENGTH = 1000
MAX_HEADER_LENGTH = 8192
MAX_URL_LENGTH = 8192
MAX_INTERNAL_LOCKS = 10000
MAX_RESPONSE_HEADERS = 100
MAX_RESPONSE_HEADER_BYTES = 65536

MAX_TIMEOUT = 120
MAX_TOTAL_TIMEOUT = 600

STATE_PATH = None

HTTP_USER_AGENT = "KRYPTOMAN-AI-NewsCollector/5.3.3"

DEFAULT_HEADERS = {
    "User-Agent": HTTP_USER_AGENT,
    "Accept": (
        "text/html,application/xhtml+xml,"
        "application/xml,text/xml,"
        "application/rss+xml,application/atom+xml,"
        "application/json;q=0.9,*/*;q=0.5"
    ),
    "Accept-Language": "en-US,en;q=0.8",
    "Accept-Encoding": "gzip, deflate",
    "Connection": "close",
}

RETRYABLE_STATUS = {
    408, 425, 429, 500, 502, 503, 504
}

TEXT_CONTENT_TYPES = (
    "text/",
    "application/json",
    "application/xml",
    "application/rss+xml",
    "application/atom+xml",
    "application/xhtml+xml",
    "application/javascript",
    "application/feed+json",
    "application/problem+json",
    "application/ld+json",
    "application/x-ndjson",
)

BLOCK_MARKERS = (
    "cf-chl-",
    "challenge-platform",
    "just a moment...",
    "attention required! | cloudflare",
    "checking your browser before accessing",
    "verify you are human",
    "access denied by security policy",
    "captcha-delivery.com",
    "incapsula incident id",
    "akamai bot manager",
)

SENSITIVE_HEADERS = {
    "authorization",
    "cookie",
    "proxy-authorization",
}

CONDITIONAL_HEADERS = {
    "if-none-match",
    "if-modified-since",
}

HOP_BY_HOP_HEADERS = {
    "connection",
    "keep-alive",
    "proxy-connection",
    "transfer-encoding",
    "te",
    "trailer",
    "upgrade",
    "host",
    "content-length",
    "expect",
    "proxy-authorization",
    "proxy-authenticate",
}

REDIRECT_STATUSES = {301, 302, 303, 307, 308}


# ============================================================
# LOGGING
# ============================================================

logger = logging.getLogger("KRYPTOMAN_AI.HTTP_COLLECTOR")

if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    ))
    logger.addHandler(handler)

logger.setLevel(logging.INFO)
logger.propagate = False


# ============================================================
# EXCEPTIONS / HELPERS
# ============================================================

class _SecurityError(ValueError):
    pass


class _ContentError(ValueError):
    pass


class _BlockedContentError(_ContentError):
    pass


class _DNSResolutionError(OSError):
    pass


class _StopRetry(Exception):

    def __init__(self, message, error_kind):
        super().__init__(message)
        self.error_kind = error_kind


def http_utc_now():
    return datetime.now(timezone.utc).isoformat()


def _safe_int(value, default=0):
    try:
        return int(value)
    except (ValueError, TypeError, OverflowError):
        return default


def _safe_float(value, default=0.0):
    try:
        result = float(value)
        return result if math.isfinite(result) else default
    except (ValueError, TypeError, OverflowError):
        return default


def _remaining(deadline):
    return max(0.0, deadline - time.monotonic())


def _safe_text(value, limit=MAX_ERROR_LENGTH):
    if value is None:
        return None
    try:
        return str(value)[:limit]
    except Exception:
        return "Unknown error"


def _bounded_int(value, minimum, maximum, name):
    if isinstance(value, bool):
        raise ValueError(f"Invalid {name}")

    try:
        result = int(value)
    except (ValueError, TypeError, OverflowError) as exc:
        raise ValueError(f"Invalid {name}") from exc

    if isinstance(value, float) and value != result:
        raise ValueError(f"Invalid {name}")

    if result < minimum or result > maximum:
        raise ValueError(
            f"{name} must be between {minimum} and {maximum}"
        )

    return result


def _positive_float(value, name, allow_zero=False):
    if isinstance(value, bool):
        raise ValueError(f"Invalid {name}")

    try:
        result = float(value)
    except (ValueError, TypeError, OverflowError) as exc:
        raise ValueError(f"Invalid {name}") from exc

    if not math.isfinite(result):
        raise ValueError(f"Invalid {name}")

    if allow_zero:
        if result < 0:
            raise ValueError(f"{name} cannot be negative")
    elif result <= 0:
        raise ValueError(f"{name} must be positive")

    return result


def _valid_optional_string(value, max_length):
    return (
        value is None
        or (
            isinstance(value, str)
            and len(value) <= max_length
            and not any(
                ord(char) < 32 or ord(char) == 127
                for char in value
            )
        )
    )


# ============================================================
# URL NORMALIZATION
# ============================================================

def _normalize_host(host):
    if not isinstance(host, str) or not host:
        raise ValueError("Invalid hostname")

    host = host.rstrip(".")

    if not host or "%" in host:
        raise ValueError("Invalid hostname")

    try:
        try:
            return ipaddress.ip_address(host).compressed
        except ValueError:
            pass

        normalized = host.encode("idna").decode("ascii").lower()

        if len(normalized) > 253:
            raise ValueError("Hostname too long")

        for label in normalized.split("."):
            if (
                not label
                or len(label) > 63
                or label.startswith("-")
                or label.endswith("-")
                or not re.fullmatch(r"[a-z0-9-]+", label)
            ):
                raise ValueError("Invalid hostname label")

        return normalized

    except (UnicodeError, AttributeError) as exc:
        raise ValueError("Invalid hostname") from exc


def _normalize_url(url):
    if not isinstance(url, str):
        raise ValueError("URL must be a string")

    if not url or len(url) > MAX_URL_LENGTH:
        raise ValueError("Invalid URL length")

    if url != url.strip():
        raise ValueError("Leading or trailing URL whitespace")

    if "\\" in url:
        raise ValueError("Backslashes are forbidden in URLs")

    if any(ord(c) < 32 or ord(c) == 127 for c in url):
        raise ValueError("Control characters in URL")

    try:
        parsed = urlsplit(url)
        scheme = parsed.scheme.lower()

        if scheme not in ("http", "https"):
            raise ValueError("Only HTTP and HTTPS are supported")

        if not parsed.hostname:
            raise ValueError("URL has no hostname")

        if parsed.username is not None or parsed.password is not None:
            raise ValueError("URL credentials are forbidden")

        host = _normalize_host(parsed.hostname)
        port = parsed.port

        if port is not None and not 1 <= port <= 65535:
            raise ValueError("Invalid URL port")

        default_port = (
            (scheme == "http" and port in (None, 80))
            or (scheme == "https" and port in (None, 443))
        )

        try:
            is_ipv6 = ipaddress.ip_address(host).version == 6
        except ValueError:
            is_ipv6 = False

        netloc = f"[{host}]" if is_ipv6 else host

        if port is not None and not default_port:
            netloc += f":{port}"

        path = quote(
            parsed.path or "/",
            safe="/%:@!$&'()*+,;=-._~",
        )

        query = quote(
            parsed.query,
            safe="/%?:@!$&'()*+,;=-._~",
        )

        normalized = urlunsplit((
            scheme, netloc, path, query, ""
        ))

        if len(normalized) > MAX_URL_LENGTH:
            raise ValueError("Normalized URL is too long")

        return normalized, scheme, host, port

    except ValueError:
        raise
    except Exception as exc:
        raise ValueError("Malformed URL") from exc


def _origin(url):
    _, scheme, host, port = _normalize_url(url)
    return (
        scheme,
        host,
        port or (443 if scheme == "https" else 80),
    )


# ============================================================
# DNS VALIDATION
# ============================================================

def _resolve_addresses(host, port, require_public=True):
    try:
        literal = ipaddress.ip_address(host)

        if require_public and not literal.is_global:
            raise _SecurityError("Non-public IP address")

        return [literal.compressed]

    except _SecurityError:
        raise
    except ValueError:
        pass

    if host.lower() in ("localhost", "localhost.localdomain"):
        raise _SecurityError("Localhost is forbidden")

    try:
        records = socket.getaddrinfo(
            host,
            port,
            type=socket.SOCK_STREAM,
        )
    except socket.gaierror as exc:
        raise _DNSResolutionError(
            f"DNS resolution failed: {exc}"
        ) from exc
    except OSError as exc:
        raise _DNSResolutionError(
            f"DNS resolution failed: {exc}"
        ) from exc

    addresses = []

    for record in records:
        family = record[0]

        if family not in (socket.AF_INET, socket.AF_INET6):
            continue

        raw_address = record[4][0].split("%", 1)[0]

        try:
            ip = ipaddress.ip_address(raw_address)
        except ValueError as exc:
            raise _SecurityError("Invalid DNS address") from exc

        if require_public and not ip.is_global:
            raise _SecurityError(
                "DNS returned a non-public IP address"
            )

        normalized = ip.compressed

        if normalized not in addresses:
            addresses.append(normalized)

    if not addresses:
        raise _DNSResolutionError("DNS returned no addresses")

    return addresses


# ============================================================
# FETCH RESULT
# ============================================================

@dataclass
class FetchResult:
    content: str | None
    status_code: int
    success: bool
    source: str
    attempts: int
    elapsed_seconds: float

    error: str | None = None
    retry_after: float | None = None
    fetched_at: str = ""
    content_type: str | None = None

    from_cache: bool = False
    not_modified: bool = False

    final_url: str | None = None
    error_kind: str | None = None

    warnings: list = field(default_factory=list)

    is_stale: bool = False
    cache_age_seconds: float | None = None
    validated_at: str | None = None


# ============================================================
# STATISTICS
# ============================================================

class SourceStatistics:

    def __init__(self, max_hosts=MAX_TRACKED_HOSTS):
        self.max_hosts = max(1, int(max_hosts))
        self._lock = threading.Lock()
        self.data = OrderedDict()

    @staticmethod
    def _new_item():
        return {
            "requests": 0,
            "success": 0,
            "errors": 0,
            "redirects": 0,
            "transport_failures": 0,
            "blocked": 0,
            "rate_limited": 0,
            "timeouts": 0,
            "dns_errors": 0,
            "network_errors": 0,
            "security_errors": 0,
            "http_5xx": 0,
            "invalid_content": 0,
            "unexpected_errors": 0,
            "bytes_received": 0,
            "consecutive_failures": 0,
            "last_success": None,
            "last_error": None,
            "last_status": None,
            "last_error_kind": None,
            "last_attempt": None,
            "recent_results": [],
        }

    def _get_item_locked(self, host):
        item = self.data.get(host)

        if item is None:
            item = self._new_item()
            self.data[host] = item

        self.data.move_to_end(host)

        while len(self.data) > self.max_hosts:
            self.data.popitem(last=False)

        return item

    @staticmethod
    def _append_recent(item, success):
        recent = item["recent_results"]
        recent.append(bool(success))

        if len(recent) > 20:
            del recent[:-20]

    def record_redirect(self, host, status, error=None):
        if not host:
            return

        with self._lock:
            item = self._get_item_locked(host)
            item["requests"] += 1
            item["redirects"] += 1
            item["last_status"] = status
            item["last_attempt"] = http_utc_now()

            if error:
                item["errors"] += 1
                item["consecutive_failures"] += 1
                item["last_error"] = _safe_text(error)
                item["last_error_kind"] = "invalid_redirect"
                self._append_recent(item, False)
            else:
                self._append_recent(item, True)

    def record_transport(
        self, host, error, error_kind, request_sent=False
    ):
        if not host:
            return

        with self._lock:
            item = self._get_item_locked(host)

            if request_sent:
                item["requests"] += 1

            item["transport_failures"] += 1
            item["errors"] += 1
            item["consecutive_failures"] += 1
            item["last_error"] = _safe_text(error)
            item["last_error_kind"] = error_kind
            item["last_attempt"] = http_utc_now()

            self._append_recent(item, False)

            counters = {
                "timeout": "timeouts",
                "dns_error": "dns_errors",
                "network": "network_errors",
                "security": "security_errors",
                "tls_error": "security_errors",
                "unexpected": "unexpected_errors",
            }

            counter = counters.get(error_kind)

            if counter:
                item[counter] += 1

    def record(
        self,
        host,
        status,
        success,
        size=0,
        error=None,
        error_kind=None,
        count_request=True,
    ):
        if not host:
            return

        with self._lock:
            item = self._get_item_locked(host)

            if count_request:
                item["requests"] += 1

            item["last_status"] = status
            item["last_attempt"] = http_utc_now()
            item["bytes_received"] += max(0, _safe_int(size))

            self._append_recent(item, success)

            if success:
                item["success"] += 1
                item["consecutive_failures"] = 0
                item["last_success"] = http_utc_now()
                return

            item["errors"] += 1
            item["consecutive_failures"] += 1
            item["last_error"] = _safe_text(error)
            item["last_error_kind"] = error_kind

            if error_kind == "blocked" or status == 403:
                item["blocked"] += 1

            if error_kind == "rate_limited" or status == 429:
                item["rate_limited"] += 1

            if isinstance(status, int) and 500 <= status <= 599:
                item["http_5xx"] += 1

            counters = {
                "timeout": "timeouts",
                "dns_error": "dns_errors",
                "network": "network_errors",
                "security": "security_errors",
                "tls_error": "security_errors",
                "invalid_content": "invalid_content",
                "unexpected": "unexpected_errors",
            }

            counter = counters.get(error_kind)

            if counter:
                item[counter] += 1

    def snapshot(self):
        with self._lock:
            return {
                host: {
                    **values,
                    "recent_results": list(values["recent_results"]),
                }
                for host, values in self.data.items()
            }


# ============================================================
# PINNED CONNECTIONS
# ============================================================

class _PinnedHTTPConnection(http.client.HTTPConnection):

    def __init__(self, host, port, pinned_ip, timeout):
        super().__init__(host, port=port, timeout=timeout)
        self.pinned_ip = pinned_ip

    def connect(self):
        self.sock = socket.create_connection(
            (self.pinned_ip, self.port),
            self.timeout,
        )


class _PinnedHTTPSConnection(http.client.HTTPSConnection):

    def __init__(self, host, port, pinned_ip, timeout, context):
        super().__init__(
            host,
            port=port,
            timeout=timeout,
            context=context,
        )
        self.pinned_ip = pinned_ip

    def connect(self):
        raw_socket = socket.create_connection(
            (self.pinned_ip, self.port),
            self.timeout,
        )

        try:
            self.sock = self._context.wrap_socket(
                raw_socket,
                server_hostname=self.host,
            )
        except Exception:
            raw_socket.close()
            raise


# ============================================================
# RATE LIMITER
# ============================================================

class RateLimiter:

    def __init__(
        self,
        interval=DEFAULT_REQUEST_INTERVAL,
        max_hosts=MAX_TRACKED_HOSTS,
    ):
        self.interval = _positive_float(
            interval, "request_interval", allow_zero=True
        )
        self.max_hosts = max(1, int(max_hosts))
        self._lock = threading.Lock()
        self._next_request = OrderedDict()

    def wait(self, host, deadline=None):
        with self._lock:
            now = time.monotonic()

            expired = [
                key for key, value in self._next_request.items()
                if value <= now
            ]

            for key in expired:
                self._next_request.pop(key, None)

            if host not in self._next_request:
                if len(self._next_request) >= self.max_hosts:
                    raise RuntimeError(
                        "RateLimiter host capacity reached"
                    )
                scheduled = now
            else:
                scheduled = max(
                    now,
                    self._next_request[host],
                )

            self._next_request[host] = scheduled + self.interval
            self._next_request.move_to_end(host)

        delay = max(0.0, scheduled - now)

        if deadline is not None and delay >= _remaining(deadline):
            raise TimeoutError(
                "Rate limiter exceeded request deadline"
            )

        if delay:
            time.sleep(delay)

        if deadline is not None and _remaining(deadline) <= 0:
            raise TimeoutError(
                "Overall request deadline exceeded"
            )


# ============================================================
# HTTP COLLECTOR
# ============================================================

class HTTPCollector:

    def __init__(
        self,
        proxy_dict=None,
        timeout=DEFAULT_TIMEOUT,
        total_timeout=DEFAULT_TOTAL_TIMEOUT,
        max_response_bytes=HTTP_MAX_RESPONSE_BYTES,
        request_interval=DEFAULT_REQUEST_INTERVAL,
        max_cache_entries=MAX_CACHE_ENTRIES,
        max_cache_bytes=MAX_CACHE_BYTES,
        cache_ttl=DEFAULT_CACHE_TTL,
        cooldown_403=DEFAULT_403_COOLDOWN,
        cooldown_429=DEFAULT_429_COOLDOWN,
        state_path=STATE_PATH,
        require_public_addresses=True,
        stale_if_error=True,
    ):
        if proxy_dict:
            raise ValueError(
                "Proxy support is disabled in secure pinned-IP mode"
            )

        if not require_public_addresses:
            raise ValueError(
                "Public-address validation cannot be disabled"
            )

        self.proxy_dict = {}

        self.timeout = _bounded_int(
            timeout, 1, MAX_TIMEOUT, "timeout"
        )

        self.total_timeout = _positive_float(
            total_timeout, "total_timeout"
        )

        if self.total_timeout > MAX_TOTAL_TIMEOUT:
            raise ValueError(
                "total_timeout exceeds maximum allowed value"
            )

        self.max_response_bytes = _bounded_int(
            max_response_bytes,
            1024,
            MAX_ALLOWED_RESPONSE_BYTES,
            "max_response_bytes",
        )

        self.max_cache_entries = _bounded_int(
            max_cache_entries,
            1,
            MAX_ALLOWED_CACHE_ENTRIES,
            "max_cache_entries",
        )

        self.max_cache_bytes = _bounded_int(
            max_cache_bytes,
            1024,
            MAX_ALLOWED_CACHE_BYTES,
            "max_cache_bytes",
        )

        self.cache_ttl = _positive_float(
            cache_ttl, "cache_ttl", allow_zero=True
        )

        self.cooldown_403 = min(
            MAX_COOLDOWN_SECONDS,
            _positive_float(
                cooldown_403, "cooldown_403", allow_zero=True
            ),
        )

        self.cooldown_429 = min(
            MAX_COOLDOWN_SECONDS,
            _positive_float(
                cooldown_429, "cooldown_429", allow_zero=True
            ),
        )

        self.state_path = Path(state_path) if state_path else None
        self.require_public_addresses = True
        self.stale_if_error = bool(stale_if_error)

        self.statistics = SourceStatistics()
        self.rate_limiter = RateLimiter(request_interval)

        self._cache_lock = threading.RLock()
        self._cache = OrderedDict()
        self._cache_bytes = 0

        self._cooldown_lock = threading.Lock()
        self._host_cooldowns = OrderedDict()
        self._global_cooldown_until = 0.0

        self._url_locks_lock = threading.Lock()
        self._url_locks = {}

        self._state_lock = threading.Lock()

        self._lifecycle = threading.Condition()
        self._active_fetches = 0
        self._closing = False
        self._closed = False
        self._close_in_progress = False
        self._close_result = True

        self._ssl_context = ssl.create_default_context()

        self._load_state()

    # ========================================================
    # LIFECYCLE
    # ========================================================

    def _begin_fetch(self):
        with self._lifecycle:
            if self._closing or self._closed:
                return False
            self._active_fetches += 1
            return True

    def _end_fetch(self):
        with self._lifecycle:
            self._active_fetches -= 1

            if self._active_fetches <= 0:
                self._active_fetches = 0
                self._lifecycle.notify_all()

    # ========================================================
    # URL LOCKS
    # ========================================================

    @contextmanager
    def _url_lock(self, url, deadline):
        with self._url_locks_lock:
            entry = self._url_locks.get(url)

            if entry is None:
                if len(self._url_locks) >= MAX_INTERNAL_LOCKS:
                    raise RuntimeError(
                        "Maximum concurrent URL locks reached"
                    )

                entry = {
                    "lock": threading.Lock(),
                    "users": 0,
                }
                self._url_locks[url] = entry

            entry["users"] += 1
            lock = entry["lock"]

        acquired = False

        try:
            acquired = lock.acquire(
                timeout=max(0.0, _remaining(deadline))
            )

            if not acquired:
                raise TimeoutError(
                    "URL lock acquisition exceeded deadline"
                )

            yield

        finally:
            if acquired:
                lock.release()

            with self._url_locks_lock:
                entry["users"] -= 1

                if (
                    entry["users"] <= 0
                    and self._url_locks.get(url) is entry
                ):
                    self._url_locks.pop(url, None)

    # ========================================================
    # COOLDOWN
    # ========================================================

    def _set_cooldown(self, host, seconds):
        seconds = min(
            MAX_COOLDOWN_SECONDS,
            max(0.0, _safe_float(seconds)),
        )

        with self._cooldown_lock:
            now = time.monotonic()

            expired = [
                key for key, value in self._host_cooldowns.items()
                if value <= now
            ]

            for key in expired:
                self._host_cooldowns.pop(key, None)

            if seconds <= 0:
                self._host_cooldowns.pop(host, None)
                return

            until = now + seconds

            if host in self._host_cooldowns:
                self._host_cooldowns[host] = max(
                    until,
                    self._host_cooldowns[host],
                )
                self._host_cooldowns.move_to_end(host)

            elif len(self._host_cooldowns) < MAX_TRACKED_HOSTS:
                self._host_cooldowns[host] = until

            else:
                self._global_cooldown_until = max(
                    self._global_cooldown_until,
                    until,
                )

    def _get_cooldown_remaining(self, host):
        with self._cooldown_lock:
            now = time.monotonic()

            global_remaining = max(
                0.0,
                self._global_cooldown_until - now,
            )

            until = self._host_cooldowns.get(host, 0.0)
            remaining = max(0.0, until - now)

            if until and remaining <= 0:
                self._host_cooldowns.pop(host, None)

            return max(global_remaining, remaining)

    def _wait_for_request_slot(self, host, deadline):
        while True:
            remaining = _remaining(deadline)

            if remaining <= 0:
                raise TimeoutError(
                    "Overall request deadline exceeded"
                )

            cooldown = self._get_cooldown_remaining(host)

            if cooldown > 0:
                if cooldown >= remaining:
                    raise TimeoutError(
                        "Host cooldown exceeds request deadline"
                    )
                time.sleep(min(cooldown, remaining))
                continue

            self.rate_limiter.wait(host, deadline)

            if self._get_cooldown_remaining(host) <= 0:
                return

    # ========================================================
    # CACHE
    # ========================================================

    @staticmethod
    def _entry_size(entry):
        content = entry.get("content", "")

        try:
            content_size = len(content.encode("utf-8"))
            metadata = {
                key: value
                for key, value in entry.items()
                if key != "content"
            }
            metadata_size = len(json.dumps(
                metadata,
                ensure_ascii=False,
                separators=(",", ":"),
            ).encode("utf-8"))
            return content_size + metadata_size
        except (TypeError, ValueError, UnicodeError):
            return MAX_ALLOWED_CACHE_BYTES + 1

    def _evict_cache_locked(self):
        while (
            len(self._cache) > self.max_cache_entries
            or self._cache_bytes > self.max_cache_bytes
        ):
            _, removed = self._cache.popitem(last=False)
            self._cache_bytes -= self._entry_size(removed)

        self._cache_bytes = max(0, self._cache_bytes)

    def _get_cached(self, url, allow_stale=False):
        with self._cache_lock:
            entry = self._cache.get(url)

            if entry is None:
                return None

            now = time.time()
            stored_at = _safe_float(entry.get("stored_at"), 0.0)
            age = now - stored_at

            if (
                stored_at <= 0
                or age < -300
                or age > CACHE_METADATA_TTL
            ):
                self._cache_bytes -= self._entry_size(entry)
                self._cache.pop(url, None)
                self._cache_bytes = max(0, self._cache_bytes)
                return None

            fresh = (
                self.cache_ttl > 0
                and age <= self.cache_ttl
            )

            if not fresh and not allow_stale:
                return None

            self._cache.move_to_end(url)

            result = dict(entry)
            result["_fresh"] = fresh
            result["_age_seconds"] = max(0.0, age)
            return result

    def _get_cache_headers(self, url):
        cached = self._get_cached(url, allow_stale=True)

        if not cached or cached.get("final_url") != url:
            return {}

        result = {}

        if cached.get("etag"):
            result["If-None-Match"] = cached["etag"]

        if cached.get("last_modified"):
            result["If-Modified-Since"] = cached["last_modified"]

        return result

    def _update_cache(
        self,
        url,
        content,
        etag,
        last_modified,
        content_type,
        final_url,
    ):
        entry = {
            "content": content,
            "etag": etag,
            "last_modified": last_modified,
            "content_type": content_type,
            "final_url": final_url,
            "fetched_at": http_utc_now(),
            "validated_at": http_utc_now(),
            "stored_at": time.time(),
        }

        size = self._entry_size(entry)

        if size > self.max_cache_bytes:
            return

        with self._cache_lock:
            old = self._cache.pop(url, None)

            if old:
                self._cache_bytes -= self._entry_size(old)

            self._cache[url] = entry
            self._cache_bytes += size
            self._evict_cache_locked()

    def _refresh_cache_metadata(self, url, cached, headers):
        entry = {
            key: value
            for key, value in cached.items()
            if not key.startswith("_")
        }

        entry["stored_at"] = time.time()
        entry["validated_at"] = http_utc_now()

        if headers.get("ETag"):
            entry["etag"] = headers["ETag"]

        if headers.get("Last-Modified"):
            entry["last_modified"] = headers["Last-Modified"]

        with self._cache_lock:
            old = self._cache.pop(url, None)

            if old:
                self._cache_bytes -= self._entry_size(old)

            self._cache[url] = entry
            self._cache_bytes += self._entry_size(entry)
            self._evict_cache_locked()

        return entry

    # ========================================================
    # PERSISTENT STATE
    # ========================================================

    def _load_state(self):
        if not self.state_path:
            return

        try:
            if not self.state_path.exists():
                return

            with self.state_path.open("rb") as file:
                raw_bytes = file.read(MAX_STATE_FILE_BYTES + 1)

            if len(raw_bytes) > MAX_STATE_FILE_BYTES:
                logger.warning("State file exceeds maximum size")
                return

            raw = json.loads(raw_bytes.decode("utf-8"))

            if not isinstance(raw, dict):
                return

            version = raw.get("version")

            if (
                not isinstance(version, str)
                or not version.startswith("5.3.")
            ):
                logger.warning("Unsupported state file version")
                return

            items = raw.get("cache", [])

            if not isinstance(items, list):
                return

            now = time.time()

            with self._cache_lock:
                for item in items:
                    try:
                        if not isinstance(item, dict):
                            continue

                        url = item.get("url")
                        content = item.get("content")

                        if (
                            not isinstance(url, str)
                            or not isinstance(content, str)
                        ):
                            continue

                        normalized, _, _, _ = _normalize_url(url)

                        if normalized != url:
                            continue

                        if len(content.encode("utf-8")) > self.max_cache_bytes:
                            continue

                        final_url = item.get("final_url")

                        if final_url is not None:
                            if not isinstance(final_url, str):
                                continue

                            normalized_final, _, _, _ = (
                                _normalize_url(final_url)
                            )

                            if normalized_final != final_url:
                                continue

                        etag = item.get("etag")
                        last_modified = item.get("last_modified")
                        content_type = item.get("content_type")
                        fetched_at = item.get("fetched_at")
                        validated_at = item.get("validated_at")

                        if not _valid_optional_string(etag, 4096):
                            continue

                        if not _valid_optional_string(
                            last_modified, 4096
                        ):
                            continue

                        if not _valid_optional_string(
                            content_type, 1024
                        ):
                            continue

                        if not _valid_optional_string(
                            fetched_at, 128
                        ):
                            continue

                        if not _valid_optional_string(
                            validated_at, 128
                        ):
                            continue

                        stored_value = item.get("stored_at")

                        if isinstance(stored_value, bool):
                            continue

                        stored_at = float(stored_value)
                        age = now - stored_at

                        if (
                            not math.isfinite(stored_at)
                            or stored_at <= 0
                            or age < -300
                            or age > CACHE_METADATA_TTL
                        ):
                            continue

                        entry = {
                            "content": content,
                            "etag": etag,
                            "last_modified": last_modified,
                            "content_type": content_type,
                            "final_url": final_url,
                            "fetched_at": fetched_at,
                            "validated_at": validated_at,
                            "stored_at": stored_at,
                        }

                        size = self._entry_size(entry)

                        if size > self.max_cache_bytes:
                            continue

                        old = self._cache.pop(url, None)

                        if old:
                            self._cache_bytes -= self._entry_size(old)

                        self._cache[url] = entry
                        self._cache_bytes += size

                    except (
                        ValueError,
                        TypeError,
                        OverflowError,
                        UnicodeError,
                    ):
                        continue

                self._evict_cache_locked()

        except Exception as exc:
            logger.warning(
                "Could not load state: %s",
                _safe_text(exc),
            )

    def save_state(self):
        if not self.state_path:
            return False

        with self._state_lock:
            temporary_path = None

            try:
                self.state_path.parent.mkdir(
                    parents=True,
                    exist_ok=True,
                )

                fd, temporary_name = tempfile.mkstemp(
                    prefix=self.state_path.name + ".",
                    suffix=".tmp",
                    dir=str(self.state_path.parent),
                )

                temporary_path = Path(temporary_name)

                encoder = json.JSONEncoder(
                    ensure_ascii=False,
                    separators=(",", ":"),
                )

                written = 0

                with os.fdopen(fd, "wb") as file:
                    file.write(b'{"version":')
                    prefix = json.dumps(VERSION).encode("utf-8")
                    file.write(prefix)
                    file.write(b',"saved_at":')
                    file.write(json.dumps(http_utc_now()).encode("utf-8"))
                    file.write(b',"cache":[')

                    first = True

                    # Serialize entries one at a time. Do not create
                    # a second full cache snapshot in memory.
                    with self._cache_lock:
                        for url, entry in self._cache.items():
                            if not first:
                                file.write(b",")

                            first = False

                            item = {"url": url, **entry}

                            for chunk in encoder.iterencode(item):
                                encoded = chunk.encode("utf-8")
                                written += len(encoded)

                                if written > MAX_STATE_FILE_BYTES:
                                    raise ValueError(
                                        "State exceeds maximum size"
                                    )

                                file.write(encoded)

                    file.write(b"]}")
                    file.flush()
                    os.fsync(file.fileno())

                os.replace(temporary_path, self.state_path)
                temporary_path = None

                try:
                    directory_fd = os.open(
                        str(self.state_path.parent),
                        os.O_RDONLY,
                    )
                    try:
                        os.fsync(directory_fd)
                    finally:
                        os.close(directory_fd)
                except OSError:
                    pass

                return True

            except Exception as exc:
                logger.warning(
                    "Could not save state: %s",
                    _safe_text(exc),
                )
                return False

            finally:
                if temporary_path is not None:
                    try:
                        temporary_path.unlink(missing_ok=True)
                    except OSError:
                        pass

    # ========================================================
    # RETRY-AFTER
    # ========================================================

    @staticmethod
    def _parse_retry_after(value):
        if not value:
            return None

        try:
            result = float(value)

            if math.isfinite(result) and result >= 0:
                return min(MAX_COOLDOWN_SECONDS, result)

        except (ValueError, TypeError, OverflowError):
            pass

        try:
            date = email.utils.parsedate_to_datetime(value)

            if date.tzinfo is None:
                date = date.replace(tzinfo=timezone.utc)

            seconds = (
                date - datetime.now(timezone.utc)
            ).total_seconds()

            return min(
                MAX_COOLDOWN_SECONDS,
                max(0.0, seconds),
            )

        except (ValueError, TypeError, OverflowError):
            return None

    # ========================================================
    # REQUEST HEADERS
    # ========================================================

    @staticmethod
    def _validate_headers(headers):
        if headers is None:
            return {}

        if not isinstance(headers, dict):
            raise ValueError("headers must be a dictionary")

        token_pattern = re.compile(
            r"^[!#$%&'*+\-.^_`|~0-9A-Za-z]+$"
        )

        if len(headers) > 100:
            raise ValueError("Too many custom headers")

        total_size = 0
        result = {}
        seen = set()

        for key, value in headers.items():
            if (
                not isinstance(key, str)
                or not isinstance(value, str)
                or len(key) > MAX_HEADER_LENGTH
                or len(value) > MAX_HEADER_LENGTH
                or not token_pattern.fullmatch(key)
            ):
                raise ValueError("Invalid HTTP header")

            lowered = key.lower()

            if lowered in HOP_BY_HOP_HEADERS:
                raise ValueError(f"Reserved HTTP header: {key}")

            if lowered in seen:
                raise ValueError(f"Duplicate HTTP header: {key}")

            seen.add(lowered)

            try:
                value.encode("latin-1")
            except UnicodeEncodeError as exc:
                raise ValueError(
                    "HTTP header contains non-Latin-1 characters"
                ) from exc

            if any(
                (ord(c) < 32 and c != "\t") or ord(c) == 127
                for c in value
            ):
                raise ValueError(
                    "Control characters in HTTP header"
                )

            total_size += len(key) + len(value)
            result[key] = value

        if total_size > 65536:
            raise ValueError("Total HTTP headers exceed limit")

        return result

    @staticmethod
    def _merge_headers(base, extra):
        result = {
            key.lower(): (key, value)
            for key, value in base.items()
        }

        for key, value in extra.items():
            result[key.lower()] = (key, value)

        return {
            original: value
            for original, value in result.values()
        }

    @staticmethod
    def _remove_headers(headers, names):
        names = {name.lower() for name in names}

        return {
            key: value
            for key, value in headers.items()
            if key.lower() not in names
        }

    # ========================================================
    # RESPONSE FRAMING
    # ========================================================

    @staticmethod
    def _validate_response_framing(response):
        headers = response.headers

        # raw_items() returns an iterator, not a list.
        # Count and validate headers without unbounded materialization.
        header_count = 0
        header_bytes = 0

        for key, value in headers.raw_items():
            header_count += 1

            if header_count > MAX_RESPONSE_HEADERS:
                raise _ContentError(
                    "Too many response headers"
                )

            if not isinstance(key, str) or not isinstance(value, str):
                raise _ContentError(
                    "Invalid response header type"
                )

            if (
                len(key) > MAX_HEADER_LENGTH
                or len(value) > MAX_HEADER_LENGTH
            ):
                raise _ContentError(
                    "Response header too large"
                )

            if any(
                (ord(c) < 32 and c != "\t") or ord(c) == 127
                for c in key + value
            ):
                raise _ContentError(
                    "Control character in response header"
                )

            header_bytes += len(key) + len(value) + 4

            if header_bytes > MAX_RESPONSE_HEADER_BYTES:
                raise _ContentError(
                    "Response headers exceed maximum size"
                )

        content_lengths = headers.get_all(
            "Content-Length"
        ) or []

        transfer_encodings = headers.get_all(
            "Transfer-Encoding"
        ) or []

        if len(content_lengths) > 1:
            raise _ContentError(
                "Multiple Content-Length headers"
            )

        if len(transfer_encodings) > 1:
            raise _ContentError(
                "Multiple Transfer-Encoding headers"
            )

        if content_lengths and transfer_encodings:
            raise _ContentError(
                "Conflicting Content-Length and Transfer-Encoding"
            )

        if content_lengths:
            value = content_lengths[0].strip()

            if not re.fullmatch(r"[0-9]+", value):
                raise _ContentError(
                    "Invalid Content-Length"
                )

            try:
                length = int(value)
            except (ValueError, OverflowError) as exc:
                raise _ContentError(
                    "Invalid Content-Length"
                ) from exc

            if length > MAX_ALLOWED_RESPONSE_BYTES:
                raise _ContentError(
                    "Declared response length exceeds hard limit"
                )

        if transfer_encodings:
            tokens = [
                token.strip().lower()
                for token in transfer_encodings[0].split(",")
            ]

            if tokens != ["chunked"]:
                raise _ContentError(
                    "Unsupported Transfer-Encoding"
                )

        content_encodings = headers.get_all(
            "Content-Encoding"
        ) or []

        if len(content_encodings) > 1:
            raise _ContentError(
                "Multiple Content-Encoding headers"
            )

        if content_encodings:
            tokens = [
                token.strip().lower()
                for token in content_encodings[0].split(",")
            ]

            if len(tokens) != 1:
                raise _ContentError(
                    "Multiple content encodings are unsupported"
                )

        return headers.get("Content-Type")

    # ========================================================
    # DEADLINE / DECOMPRESSION
    # ========================================================

    @staticmethod
    def _check_deadline(deadline):
        if deadline is not None and _remaining(deadline) <= 0:
            raise TimeoutError(
                "Overall request deadline exceeded"
            )

    def _decompress_one(self, body, window, deadline=None):
        output = bytearray()
        pending = body
        first_member = True

        while pending or first_member:
            self._check_deadline(deadline)

            first_member = False
            decompressor = zlib.decompressobj(window)

            while pending:
                self._check_deadline(deadline)

                remaining = (
                    self.max_response_bytes + 1 - len(output)
                )

                if remaining <= 0:
                    raise _ContentError(
                        "Decompressed response exceeds maximum size"
                    )

                before = pending

                try:
                    piece = decompressor.decompress(
                        pending,
                        remaining,
                    )
                except zlib.error:
                    raise

                output.extend(piece)

                if len(output) > self.max_response_bytes:
                    raise _ContentError(
                        "Decompressed response exceeds maximum size"
                    )

                pending = decompressor.unconsumed_tail

                if decompressor.eof:
                    pending = decompressor.unused_data
                    break

                if pending == before and not piece:
                    raise _ContentError(
                        "Decompression made no progress"
                    )

            if not decompressor.eof:
                raise _ContentError(
                    "Incomplete compressed response"
                )

            if not pending:
                break

            if window != 16 + zlib.MAX_WBITS:
                raise _ContentError(
                    "Unexpected trailing compressed data"
                )

        self._check_deadline(deadline)
        return bytes(output)

    def _decompress(self, body, encoding, deadline=None):
        self._check_deadline(deadline)

        encoding = (encoding or "identity").lower().strip()

        if encoding in ("", "identity"):
            result = body

        elif encoding in ("gzip", "x-gzip"):
            result = self._decompress_one(
                body,
                16 + zlib.MAX_WBITS,
                deadline,
            )

        elif encoding == "deflate":
            try:
                result = self._decompress_one(
                    body,
                    zlib.MAX_WBITS,
                    deadline,
                )
            except zlib.error:
                result = self._decompress_one(
                    body,
                    -zlib.MAX_WBITS,
                    deadline,
                )

        else:
            raise _ContentError(
                "Unsupported Content-Encoding: " + encoding
            )

        self._check_deadline(deadline)

        if len(result) > self.max_response_bytes:
            raise _ContentError("Response exceeds maximum size")

        return result

    # ========================================================
    # CHARACTER ENCODING
    # ========================================================

    @staticmethod
    def _decode_response(body, content_type):
        if body.startswith((
            codecs.BOM_UTF32_LE,
            codecs.BOM_UTF32_BE,
        )):
            return body.decode("utf-32")

        if body.startswith(codecs.BOM_UTF8):
            return body.decode("utf-8-sig")

        if body.startswith((
            codecs.BOM_UTF16_LE,
            codecs.BOM_UTF16_BE,
        )):
            return body.decode("utf-16")

        candidates = []

        if content_type:
            match = re.search(
                r"charset\s*=\s*[\"']?([^;\"'\s]+)",
                content_type,
                flags=re.IGNORECASE,
            )

            if match:
                candidates.append(match.group(1).strip())

        sample = body[:16384].decode("ascii", errors="ignore")

        patterns = (
            r"<meta[^>]+charset\s*=\s*[\"']?([^\"'\s/>;]+)",
            r"<\?xml[^>]+encoding\s*=\s*[\"']([^\"']+)",
        )

        for pattern in patterns:
            match = re.search(
                pattern,
                sample,
                flags=re.IGNORECASE,
            )

            if match:
                candidates.append(match.group(1))

        seen = set()

        for encoding in candidates:
            if encoding.lower() in seen:
                continue

            seen.add(encoding.lower())

            try:
                codecs.lookup(encoding)
                return body.decode(encoding)
            except (LookupError, UnicodeDecodeError):
                logger.warning(
                    "Charset decoding failed: %s",
                    encoding,
                )

        try:
            return body.decode("utf-8")
        except UnicodeDecodeError:
            return body.decode("utf-8", errors="replace")

    # ========================================================
    # CONTENT VALIDATION
    # ========================================================

    @staticmethod
    def _validate_content(content, content_type):
        if not content or not content.strip():
            raise _ContentError("Empty response body")

        lowered = content[:50000].lower()

        for marker in BLOCK_MARKERS:
            if marker in lowered:
                raise _BlockedContentError(
                    "Possible anti-bot or access-block page"
                )

        if content_type:
            normalized = (
                content_type.split(";", 1)[0].strip().lower()
            )

            if not any(
                normalized.startswith(item)
                for item in TEXT_CONTENT_TYPES
            ):
                raise _ContentError(
                    "Unsupported content type: " + content_type
                )

    # ========================================================
    # CONNECTION / RESPONSE
    # ========================================================

    def _open_connection(
        self,
        scheme,
        host,
        port,
        deadline,
        request_timeout=None,
    ):
        effective_port = port or (
            443 if scheme == "https" else 80
        )

        addresses = _resolve_addresses(
            host,
            effective_port,
            self.require_public_addresses,
        )

        last_error = None

        effective_timeout = (
            self.timeout
            if request_timeout is None
            else request_timeout
        )

        for address in addresses:
            remaining = _remaining(deadline)

            if remaining <= 0:
                raise TimeoutError("Connection deadline exceeded")

            timeout = min(effective_timeout, remaining)

            if scheme == "https":
                connection = _PinnedHTTPSConnection(
                    host,
                    effective_port,
                    address,
                    timeout,
                    self._ssl_context,
                )
            else:
                connection = _PinnedHTTPConnection(
                    host,
                    effective_port,
                    address,
                    timeout,
                )

            try:
                connection.connect()
                return connection

            except ssl.SSLCertVerificationError:
                connection.close()
                raise

            except ssl.SSLError:
                connection.close()
                raise

            except (socket.timeout, TimeoutError):
                connection.close()
                raise

            except OSError as exc:
                last_error = exc
                connection.close()

                if _remaining(deadline) <= 0:
                    raise TimeoutError(
                        "Connection deadline exceeded"
                    )

        raise OSError(
            "Could not connect to resolved IPs: "
            + str(last_error)
        )

    def _read_response(
        self,
        response,
        connection,
        deadline,
        request_timeout=None,
    ):
        chunks = []
        total = 0

        effective_timeout = (
            self.timeout
            if request_timeout is None
            else request_timeout
        )

        while True:
            remaining_time = _remaining(deadline)

            if remaining_time <= 0:
                raise TimeoutError(
                    "Overall request deadline exceeded"
                )

            if connection.sock:
                connection.sock.settimeout(
                    min(effective_timeout, remaining_time)
                )

            remaining_bytes = (
                self.max_response_bytes + 1 - total
            )

            if remaining_bytes <= 0:
                raise _ContentError(
                    "Compressed response exceeds maximum size"
                )

            reader = getattr(response, "read1", response.read)

            chunk = reader(min(
                READ_CHUNK_BYTES,
                remaining_bytes,
            ))

            if not chunk:
                break

            chunks.append(chunk)
            total += len(chunk)

            if total > self.max_response_bytes:
                raise _ContentError(
                    "Compressed response exceeds maximum size"
                )

        self._check_deadline(deadline)
        return b"".join(chunks)

    def _single_request(
        self,
        url,
        headers,
        deadline,
        attempt_counter,
        request_sent_flag,
        request_timeout=None,
    ):
        normalized, scheme, host, port = _normalize_url(url)

        connection = self._open_connection(
            scheme,
            host,
            port,
            deadline,
            request_timeout=request_timeout,
        )

        try:
            parsed = urlsplit(normalized)
            path = parsed.path or "/"

            if parsed.query:
                path += "?" + parsed.query

            effective_timeout = (
                self.timeout
                if request_timeout is None
                else request_timeout
            )

            timeout = min(
                effective_timeout,
                _remaining(deadline),
            )

            if timeout <= 0:
                raise TimeoutError("Request deadline exceeded")

            if connection.sock:
                connection.sock.settimeout(timeout)

            # An HTTP attempt begins immediately before request().
            attempt_counter[0] += 1
            request_sent_flag[0] = True

            connection.request(
                "GET",
                path,
                headers=headers,
            )

            response = connection.getresponse()

            return connection, response, host

        except Exception:
            connection.close()
            raise

    # ========================================================
    # RESULT HELPERS
    # ========================================================

    @staticmethod
    def _make_result(
        *,
        content,
        status,
        success,
        host,
        attempts,
        started,
        error=None,
        retry_after=None,
        content_type=None,
        from_cache=False,
        not_modified=False,
        final_url=None,
        error_kind=None,
        warnings=None,
        fetched_at=None,
        validated_at=None,
        is_stale=False,
        cache_age_seconds=None,
    ):
        return FetchResult(
            content=content,
            status_code=status,
            success=success,
            source=host,
            attempts=attempts,
            elapsed_seconds=max(
                0.0,
                time.monotonic() - started,
            ),
            error=_safe_text(error),
            retry_after=retry_after,
            fetched_at=fetched_at or http_utc_now(),
            content_type=content_type,
            from_cache=from_cache,
            not_modified=not_modified,
            final_url=final_url,
            error_kind=error_kind,
            warnings=list(warnings or []),
            is_stale=is_stale,
            cache_age_seconds=cache_age_seconds,
            validated_at=validated_at,
        )

    def _stale_result(
        self,
        url,
        host,
        started,
        attempts,
        status,
        error,
        error_kind,
        retry_after=None,
    ):
        if not self.stale_if_error:
            return None

        if error_kind in (
            "security",
            "tls_error",
            "invalid_url",
            "invalid_config",
        ):
            return None

        cached = self._get_cached(url, allow_stale=True)

        if not cached:
            return None

        age = cached.get("_age_seconds", 0.0)

        return self._make_result(
            content=cached.get("content"),
            status=status,
            success=False,
            host=host,
            attempts=attempts,
            started=started,
            error=error,
            retry_after=retry_after,
            content_type=cached.get("content_type"),
            from_cache=True,
            final_url=cached.get("final_url"),
            error_kind=error_kind,
            warnings=[
                (
                    "STALE CACHE: previous response served after "
                    "fetch failure. "
                    f"Age: {age:.0f}s. "
                    "This is not a newly fetched publication."
                )
            ],
            fetched_at=cached.get("fetched_at"),
            validated_at=cached.get("validated_at"),
            is_stale=True,
            cache_age_seconds=age,
        )

    # ========================================================
    # BACKOFF
    # ========================================================

    @staticmethod
    def _sleep_backoff(delay, deadline):
        wait = min(MAX_DELAY, delay) + random.uniform(0.05, 0.35)

        if wait >= _remaining(deadline):
            raise TimeoutError(
                "Retry delay exceeds request deadline"
            )

        time.sleep(wait)

        if _remaining(deadline) <= 0:
            raise TimeoutError(
                "Overall request deadline exceeded"
            )

    # ========================================================
    # FETCH ENGINE
    # ========================================================

    def _fetch_locked(
        self,
        url,
        host,
        started,
        deadline,
        max_retries,
        initial_delay,
        headers,
        cache_enabled,
        request_timeout=None,
    ):
        if cache_enabled:
            fresh = self._get_cached(url, allow_stale=False)

            if fresh:
                return self._make_result(
                    content=fresh["content"],
                    status=200,
                    success=True,
                    host=host,
                    attempts=0,
                    started=started,
                    content_type=fresh.get("content_type"),
                    from_cache=True,
                    final_url=fresh.get("final_url"),
                    fetched_at=fresh.get("fetched_at"),
                    validated_at=fresh.get("validated_at"),
                    cache_age_seconds=fresh.get("_age_seconds"),
                    warnings=["Fresh cache hit; HTTP request skipped"],
                )

        cache_headers = (
            self._get_cache_headers(url)
            if cache_enabled
            else {}
        )

        conditional_enabled = bool(cache_headers)
        force_unconditional = False
        unconditional_retry_used = False

        delay = initial_delay
        attempts = [0]
        transport_failures = 0

        last_status = 0
        last_error = None
        last_kind = None
        last_retry_after = None
        last_error_host = host

        while attempts[0] < max_retries:
            if _remaining(deadline) <= 0:
                last_error = "Overall request deadline exceeded"
                last_kind = "timeout"
                break

            # Reset for every outer retry. A timeout before the next
            # request must not inherit the previous request's flag.
            request_sent_flag = [False]

            current_url = url
            current_host = host
            redirect_count = 0
            visited = set()
            redirected = False
            redirect_hosts = []

            retryable_http = False
            retry_unconditional = False
            cooldown_applied = False

            request_headers = self._merge_headers(
                DEFAULT_HEADERS,
                headers,
            )

            if conditional_enabled and not force_unconditional:
                request_headers = self._merge_headers(
                    request_headers,
                    cache_headers,
                )

            try:
                while True:
                    self._check_deadline(deadline)

                    if current_url in visited:
                        raise _StopRetry(
                            "Redirect loop detected",
                            "invalid_redirect",
                        )

                    visited.add(current_url)
                    last_error_host = current_host

                    request_sent_flag = [False]

                    self._wait_for_request_slot(
                        current_host,
                        deadline,
                    )

                    (
                        connection,
                        response,
                        response_host,
                    ) = self._single_request(
                        current_url,
                        request_headers,
                        deadline,
                        attempts,
                        request_sent_flag,
                        request_timeout=request_timeout,
                    )

                    try:
                        status = response.status
                        response_headers = response.headers

                        last_status = status
                        last_error_host = response_host

                        # ------------------------------------
                        # REDIRECT
                        # ------------------------------------

                        if status in REDIRECT_STATUSES:
                            location = response_headers.get("Location")

                            if not location:
                                self.statistics.record_redirect(
                                    response_host,
                                    status,
                                    error="Redirect response has no Location",
                                )
                                raise _StopRetry(
                                    "Redirect response has no Location",
                                    "invalid_redirect",
                                )

                            redirect_count += 1

                            if redirect_count > MAX_REDIRECTS:
                                self.statistics.record_redirect(
                                    response_host,
                                    status,
                                    error="Maximum redirects exceeded",
                                )
                                raise _StopRetry(
                                    "Maximum redirects exceeded",
                                    "invalid_redirect",
                                )

                            try:
                                next_url = urljoin(
                                    current_url,
                                    location,
                                )

                                (
                                    next_url,
                                    next_scheme,
                                    next_host,
                                    _,
                                ) = _normalize_url(next_url)

                            except (ValueError, TypeError) as exc:
                                self.statistics.record_redirect(
                                    response_host,
                                    status,
                                    error=str(exc),
                                )
                                raise _StopRetry(
                                    f"Invalid redirect target: {exc}",
                                    "invalid_redirect",
                                ) from exc

                            old_scheme = urlsplit(
                                current_url
                            ).scheme.lower()

                            if (
                                old_scheme == "https"
                                and next_scheme != "https"
                            ):
                                self.statistics.record_redirect(
                                    response_host,
                                    status,
                                    error="HTTPS to HTTP redirect forbidden",
                                )
                                raise _StopRetry(
                                    "HTTPS to HTTP redirect forbidden",
                                    "security",
                                )

                            old_origin = _origin(current_url)
                            new_origin = _origin(next_url)

                            if old_origin != new_origin:
                                request_headers = self._remove_headers(
                                    request_headers,
                                    SENSITIVE_HEADERS
                                    | CONDITIONAL_HEADERS,
                                )
                            else:
                                request_headers = self._remove_headers(
                                    request_headers,
                                    CONDITIONAL_HEADERS,
                                )

                            self.statistics.record_redirect(
                                response_host,
                                status,
                            )

                            if next_host != current_host:
                                redirect_hosts.append(next_host)

                            current_url = next_url
                            current_host = next_host
                            redirected = True

                            if attempts[0] >= max_retries:
                                last_error = (
                                    "HTTP attempt limit reached "
                                    "during redirect chain"
                                )
                                last_kind = "attempt_limit"
                                break

                            continue

                        # ------------------------------------
                        # RESPONSE FRAMING
                        # ------------------------------------

                        content_type = self._validate_response_framing(
                            response
                        )

                        # ------------------------------------
                        # HTTP 304
                        # ------------------------------------

                        if status == 304:
                            cached_now = (
                                self._get_cached(
                                    url,
                                    allow_stale=True,
                                )
                                if cache_enabled
                                else None
                            )

                            if cached_now and not redirected:
                                self.statistics.record(
                                    response_host,
                                    304,
                                    True,
                                )

                                refreshed = self._refresh_cache_metadata(
                                    url,
                                    cached_now,
                                    response_headers,
                                )

                                return self._make_result(
                                    content=refreshed["content"],
                                    status=304,
                                    success=True,
                                    host=host,
                                    attempts=attempts[0],
                                    started=started,
                                    content_type=refreshed.get(
                                        "content_type"
                                    ),
                                    from_cache=True,
                                    not_modified=True,
                                    final_url=(
                                        refreshed.get("final_url")
                                        or url
                                    ),
                                    fetched_at=refreshed.get("fetched_at"),
                                    validated_at=refreshed.get(
                                        "validated_at"
                                    ),
                                    cache_age_seconds=0.0,
                                    warnings=[
                                        (
                                            "HTTP 304: cached content "
                                            "validated; body was not "
                                            "downloaded again"
                                        )
                                    ],
                                )

                            if (
                                conditional_enabled
                                and not unconditional_retry_used
                            ):
                                unconditional_retry_used = True
                                force_unconditional = True
                                retry_unconditional = True
                                break

                            self.statistics.record(
                                response_host,
                                304,
                                False,
                                error="304 without usable cached content",
                                error_kind="invalid_content",
                            )

                            raise _StopRetry(
                                "Received 304 without usable cached content",
                                "invalid_content",
                            )

                        # ------------------------------------
                        # HTTP ERRORS
                        # ------------------------------------

                        if status != 200:
                            last_error = (
                                f"HTTP {status}: {response.reason}"
                            )

                            retry_after = self._parse_retry_after(
                                response_headers.get("Retry-After")
                            )

                            last_retry_after = retry_after

                            if status == 403:
                                last_kind = "blocked"
                                self._set_cooldown(
                                    current_host,
                                    self.cooldown_403,
                                )
                                cooldown_applied = (
                                    self.cooldown_403 > 0
                                )

                            elif status == 429:
                                last_kind = "rate_limited"

                                cooldown_value = (
                                    retry_after
                                    if retry_after is not None
                                    else self.cooldown_429
                                )

                                self._set_cooldown(
                                    current_host,
                                    cooldown_value,
                                )
                                cooldown_applied = cooldown_value > 0

                            else:
                                last_kind = "http"

                            if (
                                retry_after is not None
                                and status in RETRYABLE_STATUS
                            ):
                                self._set_cooldown(
                                    current_host,
                                    retry_after,
                                )
                                cooldown_applied = retry_after > 0

                            self.statistics.record(
                                current_host,
                                status,
                                False,
                                error=last_error,
                                error_kind=last_kind,
                            )

                            if status not in RETRYABLE_STATUS:
                                raise _StopRetry(
                                    last_error,
                                    last_kind,
                                )

                            retryable_http = True
                            break

                        # ------------------------------------
                        # CONTENT LENGTH
                        # ------------------------------------

                        declared_length = response_headers.get(
                            "Content-Length"
                        )

                        if declared_length is not None:
                            try:
                                declared_length_int = int(
                                    declared_length
                                )
                            except (TypeError, ValueError) as exc:
                                raise _ContentError(
                                    "Invalid Content-Length"
                                ) from exc

                            if (
                                declared_length_int
                                > self.max_response_bytes
                            ):
                                raise _ContentError(
                                    "Response exceeds maximum size"
                                )

                        # ------------------------------------
                        # READ / DECOMPRESS / DECODE
                        # ------------------------------------

                        raw_body = self._read_response(
                            response,
                            connection,
                            deadline,
                            request_timeout=request_timeout,
                        )

                        body = self._decompress(
                            raw_body,
                            response_headers.get("Content-Encoding"),
                            deadline,
                        )

                        content = self._decode_response(
                            body,
                            content_type,
                        )

                        self._check_deadline(deadline)

                        self._validate_content(
                            content,
                            content_type,
                        )

                        final_url = current_url

                        # ------------------------------------
                        # CACHE
                        # ------------------------------------

                        cache_control = (
                            response_headers.get("Cache-Control", "")
                            .lower()
                        )
                        vary = (
                            response_headers.get("Vary", "")
                            .strip()
                        )

                        cache_forbidden = (
                            "no-store" in cache_control
                            or "private" in cache_control
                            or vary == "*"
                        )

                        if cache_enabled and not cache_forbidden:
                            self._update_cache(
                                url,
                                content,
                                (
                                    None
                                    if redirected
                                    else response_headers.get("ETag")
                                ),
                                (
                                    None
                                    if redirected
                                    else response_headers.get(
                                        "Last-Modified"
                                    )
                                ),
                                content_type,
                                final_url,
                            )

                        elif cache_enabled:
                            with self._cache_lock:
                                old = self._cache.pop(url, None)
                                if old:
                                    self._cache_bytes -= (
                                        self._entry_size(old)
                                    )
                                self._cache_bytes = max(
                                    0, self._cache_bytes
                                )

                        # ------------------------------------
                        # STATISTICS
                        # ------------------------------------

                        self.statistics.record(
                            response_host,
                            status,
                            True,
                            size=len(body),
                        )

                        warnings = []

                        if not content_type:
                            warnings.append(
                                "Server did not provide Content-Type"
                            )

                        if redirected:
                            warnings.append(
                                "Redirected to host: " + current_host
                            )

                            if redirect_hosts:
                                warnings.append(
                                    "Redirect chain hosts: "
                                    + ", ".join(
                                        dict.fromkeys(redirect_hosts)
                                    )
                                )

                        now = http_utc_now()

                        return self._make_result(
                            content=content,
                            status=status,
                            success=True,
                            host=host,
                            attempts=attempts[0],
                            started=started,
                            content_type=content_type,
                            final_url=final_url,
                            fetched_at=now,
                            validated_at=now,
                            warnings=warnings,
                        )

                    finally:
                        connection.close()

                # --------------------------------------------
                # END REQUEST / REDIRECT LOOP
                # --------------------------------------------

                if retry_unconditional:
                    continue

                if last_kind in (
                    "attempt_limit",
                    "invalid_redirect",
                    "security",
                ):
                    break

                if retryable_http:
                    if attempts[0] >= max_retries:
                        break

                    if not cooldown_applied:
                        self._sleep_backoff(
                            (
                                last_retry_after
                                if last_retry_after is not None
                                else delay
                            ),
                            deadline,
                        )

                    delay = min(MAX_DELAY, delay * 2)
                    continue

                if attempts[0] >= max_retries:
                    break

            # -----------------------------------------------
            # EXCEPTION HANDLING
            # -----------------------------------------------

            except _StopRetry as exc:
                last_error = str(exc)
                last_kind = exc.error_kind
                break

            except ssl.SSLCertVerificationError as exc:
                last_error = (
                    f"TLS certificate verification failed: {exc}"
                )
                last_kind = "tls_error"
                last_status = 0

                self.statistics.record_transport(
                    last_error_host,
                    last_error,
                    last_kind,
                    request_sent=request_sent_flag[0],
                )
                break

            except ssl.SSLError as exc:
                last_error = f"TLS error: {exc}"
                last_kind = "tls_error"
                last_status = 0

                self.statistics.record_transport(
                    last_error_host,
                    last_error,
                    last_kind,
                    request_sent=request_sent_flag[0],
                )
                break

            except _SecurityError as exc:
                last_error = str(exc)
                last_kind = "security"
                last_status = 0

                self.statistics.record_transport(
                    last_error_host,
                    last_error,
                    last_kind,
                    request_sent=request_sent_flag[0],
                )
                break

            except _BlockedContentError as exc:
                last_error = str(exc)
                last_kind = "blocked"

                self._set_cooldown(
                    last_error_host,
                    self.cooldown_403,
                )

                self.statistics.record(
                    last_error_host,
                    last_status,
                    False,
                    error=last_error,
                    error_kind=last_kind,
                )
                break

            except _DNSResolutionError as exc:
                last_error = str(exc)
                last_kind = "dns_error"
                last_status = 0
                transport_failures += 1

                self.statistics.record_transport(
                    last_error_host,
                    last_error,
                    last_kind,
                    request_sent=False,
                )

                if transport_failures >= MAX_TRANSPORT_FAILURES:
                    break

                try:
                    self._sleep_backoff(delay, deadline)
                except TimeoutError as backoff_exc:
                    last_error = str(backoff_exc)
                    last_kind = "timeout"
                    break

                delay = min(MAX_DELAY, delay * 2)

            except (socket.timeout, TimeoutError) as exc:
                last_error = f"Timeout: {exc}"
                last_kind = "timeout"
                transport_failures += 1

                self.statistics.record_transport(
                    last_error_host,
                    last_error,
                    last_kind,
                    request_sent=request_sent_flag[0],
                )

                if transport_failures >= MAX_TRANSPORT_FAILURES:
                    break

                try:
                    self._sleep_backoff(delay, deadline)
                except TimeoutError as backoff_exc:
                    last_error = str(backoff_exc)
                    last_kind = "timeout"
                    break

                delay = min(MAX_DELAY, delay * 2)

            except (
                OSError,
                http.client.HTTPException,
            ) as exc:
                last_status = 0
                last_error = str(exc)
                last_kind = "network"
                transport_failures += 1

                self.statistics.record_transport(
                    last_error_host,
                    last_error,
                    last_kind,
                    request_sent=request_sent_flag[0],
                )

                if transport_failures >= MAX_TRANSPORT_FAILURES:
                    break

                try:
                    self._sleep_backoff(delay, deadline)
                except TimeoutError as backoff_exc:
                    last_error = str(backoff_exc)
                    last_kind = "timeout"
                    break

                delay = min(MAX_DELAY, delay * 2)

            except _ContentError as exc:
                last_error = str(exc)
                last_kind = "invalid_content"

                self.statistics.record(
                    last_error_host,
                    last_status,
                    False,
                    error=last_error,
                    error_kind=last_kind,
                )
                break

            except ValueError as exc:
                last_error = str(exc)
                last_kind = "invalid_content"

                self.statistics.record(
                    last_error_host,
                    last_status,
                    False,
                    error=last_error,
                    error_kind=last_kind,
                )
                break

            except zlib.error as exc:
                last_error = str(exc)
                last_kind = "invalid_content"

                self.statistics.record(
                    last_error_host,
                    last_status,
                    False,
                    error=last_error,
                    error_kind=last_kind,
                )
                break

            except Exception as exc:
                last_error = f"{type(exc).__name__}: {exc}"
                last_kind = "unexpected"

                self.statistics.record_transport(
                    last_error_host,
                    last_error,
                    last_kind,
                    request_sent=request_sent_flag[0],
                )

                logger.exception(
                    "Unexpected fetch error: %s",
                    last_error_host,
                )
                break

        # -----------------------------------------------
        # STALE CACHE FALLBACK
        # -----------------------------------------------

        stale = (
            self._stale_result(
                url,
                host,
                started,
                attempts[0],
                last_status,
                last_error,
                last_kind,
                last_retry_after,
            )
            if cache_enabled
            else None
        )

        if stale:
            return stale

        return self._make_result(
            content=None,
            status=last_status,
            success=False,
            host=host,
            attempts=attempts[0],
            started=started,
            error=last_error or "Request failed",
            retry_after=last_retry_after,
            error_kind=last_kind or "unknown",
        )

    # ========================================================
    # PUBLIC FETCH API
    # ========================================================

    def fetch_data(
        self,
        url,
        max_retries=DEFAULT_RETRIES,
        initial_delay=DEFAULT_DELAY,
        headers=None,
        timeout=None,
    ):
        started = time.monotonic()

        if not self._begin_fetch():
            return self._make_result(
                content=None,
                status=0,
                success=False,
                host="",
                attempts=0,
                started=started,
                error="HTTPCollector is closing or closed",
                error_kind="closed",
            )

        try:
            return self._fetch_data_impl(
                url=url,
                max_retries=max_retries,
                initial_delay=initial_delay,
                headers=headers,
                timeout=timeout,
                started=started,
            )
        finally:
            self._end_fetch()

    def _fetch_data_impl(
        self,
        url,
        max_retries,
        initial_delay,
        headers,
        timeout,
        started,
    ):
        deadline = started + self.total_timeout

        try:
            normalized, _, host, _ = _normalize_url(url)
        except (ValueError, TypeError) as exc:
            return self._make_result(
                content=None,
                status=0,
                success=False,
                host="",
                attempts=0,
                started=started,
                error=str(exc),
                error_kind="invalid_url",
            )

        try:
            max_retries = _bounded_int(
                max_retries,
                1,
                MAX_RETRIES,
                "max_retries",
            )

            initial_delay = _positive_float(
                initial_delay,
                "initial_delay",
                allow_zero=True,
            )

            initial_delay = min(MAX_DELAY, initial_delay)
            headers = self._validate_headers(headers)

            if timeout is not None:
                timeout = _bounded_int(
                    timeout,
                    1,
                    MAX_TIMEOUT,
                    "timeout",
                )

            request_timeout = (
                self.timeout
                if timeout is None
                else timeout
            )

        except (
            ValueError,
            TypeError,
            OverflowError,
        ) as exc:
            return self._make_result(
                content=None,
                status=0,
                success=False,
                host=host,
                attempts=0,
                started=started,
                error=str(exc),
                error_kind="invalid_config",
            )

        # Custom headers may alter the representation.
        cache_enabled = not bool(headers)

        try:
            with self._url_lock(normalized, deadline):
                if _remaining(deadline) <= 0:
                    raise TimeoutError(
                        "Overall request deadline exceeded"
                    )

                return self._fetch_locked(
                    url=normalized,
                    host=host,
                    started=started,
                    deadline=deadline,
                    max_retries=max_retries,
                    initial_delay=initial_delay,
                    headers=headers,
                    cache_enabled=cache_enabled,
                    request_timeout=request_timeout,
                )

        except TimeoutError as exc:
            return self._make_result(
                content=None,
                status=0,
                success=False,
                host=host,
                attempts=0,
                started=started,
                error=str(exc),
                error_kind="timeout",
            )

        except Exception as exc:
            logger.exception(
                "Fetch coordination error: %s",
                host,
            )

            return self._make_result(
                content=None,
                status=0,
                success=False,
                host=host,
                attempts=0,
                started=started,
                error=f"{type(exc).__name__}: {exc}",
                error_kind="unexpected",
            )

    # ========================================================
    # STATISTICS API
    # ========================================================

    def get_statistics(self):
        return self.statistics.snapshot()

    def get_source_health(self):
        now = time.monotonic()

        with self._cooldown_lock:
            cooldowns = dict(self._host_cooldowns)
            global_remaining = max(
                0.0,
                self._global_cooldown_until - now,
            )

        statistics = self.get_statistics()
        result = {}

        for host in set(cooldowns) | set(statistics):
            remaining = max(
                global_remaining,
                max(0.0, cooldowns.get(host, 0.0) - now),
            )

            stats = statistics.get(host, {})
            recent = stats.get("recent_results", [])

            if remaining > 0:
                state = "COOLDOWN"
            elif not recent:
                state = "UNKNOWN"
            elif recent[-1]:
                state = "AVAILABLE"
            elif any(recent):
                state = "DEGRADED"
            else:
                state = "UNAVAILABLE"

            result[host] = {
                "state": state,
                "cooldown_remaining": round(remaining, 2),
                "requests": stats.get("requests", 0),
                "success": stats.get("success", 0),
                "errors": stats.get("errors", 0),
                "redirects": stats.get("redirects", 0),
                "transport_failures": stats.get(
                    "transport_failures", 0
                ),
                "blocked": stats.get("blocked", 0),
                "rate_limited": stats.get("rate_limited", 0),
                "timeouts": stats.get("timeouts", 0),
                "dns_errors": stats.get("dns_errors", 0),
                "security_errors": stats.get(
                    "security_errors", 0
                ),
                "consecutive_failures": stats.get(
                    "consecutive_failures", 0
                ),
                "last_success": stats.get("last_success"),
                "last_error": stats.get("last_error"),
                "last_error_kind": stats.get("last_error_kind"),
                "last_attempt": stats.get("last_attempt"),
            }

        return result

    # ========================================================
    # CACHE MANAGEMENT
    # ========================================================

    def clear_cache(self):
        with self._cache_lock:
            self._cache.clear()
            self._cache_bytes = 0

    def get_cache_size(self):
        with self._cache_lock:
            return len(self._cache)

    def get_cache_bytes(self):
        with self._cache_lock:
            return self._cache_bytes

    # ========================================================
    # CLOSE
    # ========================================================

    def close(self):
        wait_limit = self.total_timeout + self.timeout + 10.0
        deadline = time.monotonic() + wait_limit

        with self._lifecycle:
            if self._closed:
                return self._close_result

            self._closing = True

            while self._close_in_progress:
                remaining = deadline - time.monotonic()

                if remaining <= 0:
                    return False

                self._lifecycle.wait(timeout=remaining)

                if self._closed:
                    return self._close_result

            while self._active_fetches > 0:
                remaining = deadline - time.monotonic()

                if remaining <= 0:
                    logger.warning(
                        "Close timed out waiting for active fetches"
                    )
                    return False

                self._lifecycle.wait(timeout=remaining)

            self._close_in_progress = True

        result = True

        try:
            if self.state_path:
                result = self.save_state()
        except Exception:
            logger.exception("Unexpected error during close")
            result = False

        with self._lifecycle:
            self._close_result = result
            self._closed = True
            self._close_in_progress = False
            self._lifecycle.notify_all()

        return result


# ============================================================
# BACKWARD COMPATIBILITY
# ============================================================

AntiBlockParser = HTTPCollector


if __name__ == "__main__":
    try:
        run_news_intelligence()
    except KeyboardInterrupt:
        print("\nStopped by user.")
    except Exception as error:
        print(
            f"\nNews intelligence failed: "
            f"{type(error).__name__}: {error}"
        )