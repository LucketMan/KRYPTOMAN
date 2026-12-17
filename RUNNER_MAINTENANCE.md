> Canonical sources: MASTER_TRADING_SPEC.md/.txt are the only trading specification; SCALPING_IMPLEMENTATION_AUDIT.md/.txt are the only current verification/status record. Keep this document implementation-, operations- or history-specific; do not copy the full rules or dated status snapshots. No parallel engine.

KRYPTOMAN current repository status, exact HEAD, CI/Codespace evidence and open release gates are maintained only in SCALPING_IMPLEMENTATION_AUDIT.md/.txt. The sole normative trading specification is MASTER_TRADING_SPEC.md and its plain-text counterpart MASTER_TRADING_SPEC.txt. This document contains implementation, operational or historical details and must not override those sources.

KRYPTOMAN RUNNER STORAGE MAINTENANCE
Purpose: prevent obsolete runner workspaces and regenerable caches from accumulating without damaging project data.

Protected: active /workspaces/KRYPTOMAN source and .git, .env/secrets/credentials, Runner registration/configuration, Supabase/database data, temporary operator log, logs/, artifacts/, runtime state JSON, SQLite, news archive, virtual environments, Runner installation and _tool cache. Never run broad git clean or rm -rf against the project or Runner root. Delete only verified disposable caches and stale inactive workspace/log residue under the existing maintenance script policy.

Successful cleanup says nothing about trading correctness.

## Current scalping/Fibonacci policy amendment — 17 December 2026
The only governing trading rules are in MASTER_TRADING_SPEC.md; MASTER_TRADING_SPEC.txt is its plain-text counterpart. Current implementation gaps and validation status are tracked in SCALPING_IMPLEMENTATION_AUDIT.md.


Fibonacci Extension context levels 1.272 and 1.618 are also exposed by the existing forecast when confirmed swing anchors and ATR validity checks are available. They are diagnostic potential objective/context references only: they cannot create a trade direction, forecast target, TP, or signal on their own. Structural/liquidity target selection and all entry confirmation/risk gates retain priority.

Telegram PREPARED ENTRY ZONE now carries Fibonacci diagnostics when available: selected Retracement Confluence ratio/price and Extension 1.272/1.618 context prices. Missing confluence is omitted rather than presented as a signal. Extension values are explicitly context-only; structure and mandatory pullback/MTF/risk validation remain authoritative.