> Canonical sources: MASTER_TRADING_SPEC.md/.txt are the only trading specification; SCALPING_IMPLEMENTATION_AUDIT.md/.txt are the only current verification/status record. Keep this document implementation-, operations- or history-specific; do not copy the full rules or dated status snapshots. No parallel engine.

KRYPTOMAN current repository status, exact HEAD, CI/Codespace evidence and open release gates are maintained only in SCALPING_IMPLEMENTATION_AUDIT.md/.txt. The sole normative trading specification is MASTER_TRADING_SPEC.md and its plain-text counterpart MASTER_TRADING_SPEC.txt. This document contains implementation, operational or historical details and must not override those sources.

# KRYPTOMAN — NEWS performance notes

The NEWS module uses public, unauthenticated sources and deterministic processing. News is context, not a directional vote and never a standalone trade trigger.

The inherited diagnostic notes identified slow sequential community-source requests and repeated consent/redirect resolution as latency risks. The current module includes bounded request behavior, caching/circuit-breaker handling and background refresh integration in MAIN.

A live improvement claim must be based on a fresh KRYPTOMAN runtime report. Historical KRYPTONITE timings are not evidence of current KRYPTOMAN performance.


## Current scalping/Fibonacci policy amendment — 17 December 2026
The only governing trading rules are in MASTER_TRADING_SPEC.md; MASTER_TRADING_SPEC.txt is its plain-text counterpart. Current implementation gaps and validation status are tracked in SCALPING_IMPLEMENTATION_AUDIT.md.


Fibonacci Extension context levels 1.272 and 1.618 are also exposed by the existing forecast when confirmed swing anchors and ATR validity checks are available. They are diagnostic potential objective/context references only: they cannot create a trade direction, forecast target, TP, or signal on their own. Structural/liquidity target selection and all entry confirmation/risk gates retain priority.

Telegram PREPARED ENTRY ZONE now carries Fibonacci diagnostics when available: selected Retracement Confluence ratio/price and Extension 1.272/1.618 context prices. Missing confluence is omitted rather than presented as a signal. Extension values are explicitly context-only; structure and mandatory pullback/MTF/risk validation remain authoritative.