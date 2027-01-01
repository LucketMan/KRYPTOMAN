# KRYPTOMAN — CURRENT MIGRATION PLAN
Date: 01.01.2027
Status: Core minute-lifecycle migration is implemented; this file is retained as a verification checklist/history, not an instruction to create a parallel engine.

## Required target
- Main working frames: 1h → 30m → 15m → 5m. 4h/2h are optional context only and cannot hard-gate signal admission.
- MAIN remains the sole scanner and decision engine.
- Direction, forecast, Entry Zone, SL/TP, risk, invalidation and final Telegram gate use validated main-frame 1h/30m/15m/5m structure; 4h/2h only add context.
- Entry Zone is prospective, based on MTF S/R and confirmed 5m+ swings; calculate before price touches it.
- Preserve Data Validation, 4-of-5 technical family, MTF, structural veto, cost, SL/TP, Net R/R and final fresh-market gates.
- Telegram sends final actionable LONG/SHORT; a separate informational ENTRY_APPROACH is allowed only for an already approved scenario and cannot gate the signal.
- User manually opens and manages trades; no automatic exchange execution.

## Implemented source corrections
- Remove 1m swing/liquidity candidates and minute confluence from Entry Zone.
- Remove minute ATR from zone width.
- Remove minute counter-impulse context from unified scenario construction.
- Remove 1m-to-2m aggregation branch from active scan.
- Disable minute forecast, persisted warning veto and separate minute lifecycle helpers.
- Replace minute retest/recovery entry text with immediate planned MTF zone semantics.
- Replace old regression assertions that expected minute confirmation.
- Reforecast alternate validated structural entry candidates after specified final-gate stale/consumed-path rejection; every alternative must pass the unchanged final gate.

## Remaining verification
The exact-head source/docs sync and static/regression audit passed on HEAD c8f68bc. Historical no-lookahead replay with fees/slippage/funding, calibrated forecast performance, controlled external Telegram delivery and 24/7 reliability remain outstanding. Do not weaken filters or declare production ready from tests alone.
