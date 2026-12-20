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
- SHA: ed801d8583a3239cda10b085ad8d1bafa6e2b476.
- GitHub regression run 50614978182: compile PASS, undefined-name check PASS, 316 tests PASS, 10 skipped.
- Codespaces apply run 50614978160 applied 79 files from exact ed801 to main.
- Codespaces offline regression: 306 passed, 10 skipped, 14 subtests; correction-entry/auxiliary regression: 68 passed.
- One-cycle public Bybit pipeline smoke PASS: 10 contracts, 60 timeframe analyses, 10 reports, 0 failed analyses, complete coverage. That cycle did not produce an approved signal/Entry Zone; no Telegram message or exchange order was sent.

## Current sync and limitations
The latest GitHub policy-document commits are newer than the verified Codespaces snapshot ed801. Do not claim exact current-head GitHub↔Codespaces sync until a new apply/full audit is completed at the latest main SHA. Actual live Telegram delivery, repeated multi-cycle scenario recalculation/invalidation, forecast probability/horizon calibration, profitability and 24/7 reliability remain unverified. Historical audit snapshots are not current certification.
