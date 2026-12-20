# KRYPTOMAN AI — CURRENT IMPLEMENTATION AUDIT
Date: 20.12.2026
Branch: main
Authoritative policy: MASTER_TRADING_SPEC.md / .txt
Verified code/test snapshot: ed801d8583a3239cda10b085ad8d1bafa6e2b476

## Active timeframe policy
- Main working frames: 1h, 30m, 15m, 5m.
- Optional context only: 4h and 2h; no absent, neutral or direction-only opposing context is a hard veto.
- 1m/2m are fully excluded from active trade logic and cannot influence direction, forecast, Entry Zone, zone width, entry reference, SL/TP, risk, filters, confirmation, invalidation, scenario state, Telegram or position monitor. Disabled legacy helpers are compatibility-only.

## Defects corrected in the active code path
- Removed 1m swing/pullback and liquidity-sweep candidates from Entry Zone generation.
- Removed minute swing/liquidity as entry confluence and 1m ATR from zone width.
- Removed minute report, early-warning and counter-impulse context from unified scenario construction.
- Removed active 1m-to-2m candle aggregation.
- Disabled counter-impulse validation/depth, persisted minute-warning veto and separate minute impulse lifecycle.
- Removed runtime minute early-warning scan/queue path.
- Replaced entry wording that implied later 1m retest/recovery with prospective structural MTF Entry Zone.
- Disabled legacy entry-confirmation hook and corrected Telegram eligibility: approved prospective zone metadata is sufficient; no CONFIRMED retest state is required.
- Removed 4h/2h as required direction/approval/final-gate coverage; main direction and required coverage use 1h/30m/15m/5m.
- Senior-frame hard structural veto now only applies to the required main-frame 1h structure; 4h/2h opposition remains contextual diagnostics.

## Active decision pipeline
MAIN remains the sole scanner and decision engine. Prospective entry candidates use validated main-frame support/resistance and confirmed 5m+ swing structure. Existing Data Validation, MTF, technical-family, genuine main-frame structural conflict, SL/TP, cost, Net R/R, freshness, dedup and final gates remain. Telegram is final actionable LONG/SHORT only. User executes manually; no exchange orders or private account access.

## Tests and verification
- GitHub run 50614978182: compile PASS, undefined-name check PASS, 316 tests PASS, 10 skipped.
- Codespaces apply run 50614978160: exact ed801 source/test snapshot applied to main; offline regression 306 passed/10 skipped/14 subtests; correction-entry and auxiliary regressions 68 passed.
- One-cycle public Bybit smoke passed pipeline invariants with 10 contracts/60 timeframe analyses/10 reports/0 failed analyses. No candidate passed final filters that cycle; no signal, Telegram message or order was emitted.
- Latest docs-only GitHub HEAD b7f2ab3 is after the Codespaces-verified ed801 snapshot; this docs HEAD sync is still pending a new Codespaces apply/audit.

## Limits
Structural forecast/Entry Zone is deterministic inference, not statistically calibrated probability or horizon. Actual Telegram delivery, repeated multi-cycle invalidation, profitability and 24/7 reliability are unverified. A no-signal dry run is not permission to loosen filters.
