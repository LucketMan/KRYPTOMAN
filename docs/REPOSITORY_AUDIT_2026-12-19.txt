# REPOSITORY AUDIT — POLICY CURRENT AS OF 20.12.2026
Repository: LucketMan/KRYPTOMAN
Branch: main
This current policy summary supersedes the older implementation details previously recorded under this filename.

## Trading timeframe policy
- Required main working frames: 1h, 30m, 15m, 5m.
- 4h and 2h: optional context only; neither may hard-gate direction, Entry Zone, approval or Telegram release because it is missing, neutral or direction-only opposed.
- 1m and 2m: fully excluded from active trading logic, including direction, forecast, Entry Zone, entry reference, zone width, SL/TP, risk, quality/MTF, approval, final gate, invalidation, state, queue, dedupe, Telegram or position monitoring. Legacy helpers are inert compatibility only.

## Entry and release
MAIN remains the only decision engine. It proactively calculates a structural Entry Zone from validated main-frame S/R and confirmed 5m+ swings before price touch. No touch, retest, reaction, recovery, minute candle close or separate entry-confirmation lifecycle is required to release an approved scenario. Preserve existing Data Validation, quality, MTF, structural-conflict, freshness, SL/TP, cost and Net R/R filters; reject invalid geometry rather than fabricate levels.

Telegram sends only final actionable LONG/SHORT with instrument, side, Entry Zone/entry reference, SL, TP1/2/3 and concise structural rationale. No NO TRADE/WATCH/DEVELOPING/EARLY/zone or minute warnings. User manually executes; no exchange order or private-account access.

## Verified code/test snapshot
- Current GitHub main source HEAD at the time of this audit: 3605062ed54990a24275ab8c1dd41146e1befc3d.
- GitHub regression on this SHA: compile PASS, undefined-name check PASS, 319 tests PASS, 10 skipped; correction-entry/auxiliary regression: 66 passed.
- The earlier Codespaces apply/full audit and three-cycle public Bybit dry-run were completed on older SHA b17f618, not current HEAD.

## Current sync and limitations
The full Codespaces audit for current GitHub source HEAD 3605062 ended with startup_failure before any audit job started because the self-hosted runner did not start. Exact GitHub↔Codespaces sync at current HEAD is therefore NOT VERIFIED; last confirmed Codespaces snapshot is b17f618. Current revision regression tests do not establish live Telegram delivery, repeated multi-cycle scenario recalculation/invalidation, forecast probability/horizon calibration, profitability or 24/7 reliability. Historical audit snapshots are not current certification.
