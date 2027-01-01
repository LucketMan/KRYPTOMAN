# KRYPTOMAN — CURRENT SPEC COMPLIANCE
Date: 20.12.2026
Authoritative policy: MASTER_TRADING_SPEC.md and MASTER_TRADING_SPEC.txt
This section replaces older status tables in this file. Older run snapshots are historical and must not be used to certify current HEAD.

## Current timeframe policy
- Main working/admission frames: 1h, 30m, 15m, 5m.
- Context only: 4h and 2h. They can enrich qualitative confidence/structure context but cannot gate direction, Entry Zone, approval or Telegram release by absence, neutrality or direction-only disagreement.
- 1m and 2m are fully excluded from active trading logic: direction, forecast, Entry Zone/candidate/confluence/width, entry reference, SL/TP, risk, quality/MTF, approval, final gate, invalidation, state, queue, dedupe, Telegram or position monitoring. Legacy helpers are inert compatibility only; no active path may consume minute data.

## Current signal/Entry Zone policy
MAIN is the single decision engine. It builds a prospective structural Entry Zone from validated main-frame support/resistance and confirmed 5m+ swings before price reaches the zone. Touch, retest, reaction, recovery, minute candle close or separate entry-confirmation state is not a release condition. The scenario still must pass existing Data Validation, quality/technical-family, MTF, structural-conflict, freshness, SL/TP, cost and Net R/R gates. Do not loosen gates or invent targets to increase signal count.

Telegram releases final actionable LONG/SHORT cards with instrument, direction, Entry Zone/entry reference, SL, TP1/2/3 and structural rationale. A separate informational ENTRY_APPROACH notice is allowed only for an already approved scenario; it is not an entry confirmation and cannot gate or modify a signal. No NO TRADE, WATCH, DEVELOPING, EARLY MOVEMENT or minute diagnostics. Manual trading only; no exchange order execution, wallet/private-account access, leverage or sizing.

## Verification status at 20.12.2026
- Trading source revision: 3d3a7e9e58756f02add20c9f80f26b829bcf66ef plus regression-tested source/test snapshot ed801d8583a3239cda10b085ad8d1bafa6e2b476.
- GitHub regression run 50614978182: compile PASS, undefined-name check PASS, 316 tests PASS, 10 skipped.
- Codespaces apply run 50614978160 applied 79 files from exact ed801 SHA to Codespaces main. Offline regression 306 passed, 10 skipped, 14 subtests; correction-entry/auxiliary regression 68 passed; public Bybit one-cycle smoke PASS (10 contracts, 60 timeframe analyses, 10 reports, 0 failed analyses, coverage complete).
- Live dry-run did not generate a final approved candidate/Entry Zone in that cycle; no Telegram message or exchange order was sent. Pipeline smoke is not proof of end-to-end live signal delivery, forecast calibration, profitability or 24/7 reliability.
- Latest GitHub documentation HEAD b7f2ab3f4c99cccd2a1a5ab5373d506577836d96 is a docs/status-only commit after the verified ed801 code/test snapshot. Codespaces was verified at ed801, not b7f2ab3.
- Outstanding validation: repeated multi-cycle scenario lifecycle/recalculation, actual Telegram delivery, statistically calibrated forecast probability/horizon, profitability and long-run reliability.

## Forecast limitation
The forecast is deterministic structural inference, not a statistically calibrated probability model. Do not claim a proven hit rate, guaranteed zone touch or profitability.
