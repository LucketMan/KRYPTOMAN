# KRYPTOMAN AI — CURRENT IMPLEMENTATION AUDIT
Date: 20.12.2026
Branch: main
Scope: main.py, entry-zone/correction helpers, scenario/final gate, Telegram flow, position monitor, regression tests and policy docs.

## Minute-frame exclusion changes
- Removed 1m swing/pullback candidates and 1m liquidity-sweep candidates from Entry Zone generation.
- Removed minute swing and liquidity as entry confluence.
- Removed 1m ATR from entry-zone width; width now uses validated main MTF ATR only.
- Removed the 1m report source, early-warning event and counter-impulse from unified scenario construction.
- Removed the 1m-to-2m candle aggregation branch from the active market scan.
- Disabled counter-impulse validation/depth, persisted minute-warning veto and separate impulse episode helpers.
- Removed the runtime call that queued/logged minute early-warning scans.
- Replaced 1m candle retest/recovery text with planned MTF Entry Zone, ready for manual decision without a touch/candle wait.
- Corrected final scan log; it no longer claims 1m confirmation is needed.
- Position monitor uses validated 5m/15m and senior MTF structure; minute warning is disabled.
- Updated tests that encoded minute confirmation as required behavior.

## Active decision pipeline
Only 4h → 2h → 1h → 30m → 15m → 5m are configured and required. MAIN is the single decision engine. Entry candidates come from MTF support/resistance and confirmed 5m+ swing structure; existing MTF, Data Validation, technical-family, structural conflict, SL/TP, cost and Net R/R filters remain. Telegram is final actionable LONG/SHORT only. Manual trading only.

## Documents
MASTER_TRADING_SPEC, README, audit and compliance files now use the same six-frame policy. Legacy implementation reports that previously described minute-based entry timing have been rewritten or marked historical/superseded.

## Known limitations
- Structural scenario/Entry Zone forecast is deterministic MTF inference, not a statistically calibrated probability or horizon; forecast probability/horizon remain unset.
- A live-data cycle can legitimately produce no signal when existing quality/risk gates reject all candidates.
- Production readiness requires all latest-SHA regression, repeated live Bybit dry-run, Telegram delivery simulation, invalidation/dedup and Codespaces synchronization checks to pass. No profitability claim.
