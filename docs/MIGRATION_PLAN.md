# KRYPTOMAN — CURRENT MIGRATION PLAN
Date: 20.12.2026
Goal: remove legacy minute-entry lifecycle and align the existing MAIN pipeline with the current four-main-frame proactive structural Entry Zone specification.

## Required target
- Main working frames: 1h → 30m → 15m → 5m. 4h/2h are optional context only and cannot hard-gate signal admission.
- MAIN remains the sole scanner and decision engine.
- Direction, forecast, Entry Zone, SL/TP, risk, invalidation and final Telegram gate use validated main-frame 1h/30m/15m/5m structure; 4h/2h only add context.
- Entry Zone is prospective, based on MTF S/R and confirmed 5m+ swings; calculate before price touches it.
- Preserve Data Validation, 4-of-5 technical family, MTF, structural veto, cost, SL/TP, Net R/R and final fresh-market gates.
- Telegram final actionable LONG/SHORT only; manual trade entry.

## Implemented source corrections
- Remove 1m swing/liquidity candidates and minute confluence from Entry Zone.
- Remove minute ATR from zone width.
- Remove minute counter-impulse context from unified scenario construction.
- Remove 1m-to-2m aggregation branch from active scan.
- Disable minute forecast, persisted warning veto and separate minute lifecycle helpers.
- Replace minute retest/recovery entry text with immediate planned MTF zone semantics.
- Replace old regression assertions that expected minute confirmation.

## Remaining verification
Run latest-SHA full pytest/compile, live Bybit pipeline dry run, final Telegram delivery simulation, stale/conflict/dedup and structure-invalidation tests, then full Codespaces file-hash audit. Do not loosen existing filters or declare production ready from tests alone.
