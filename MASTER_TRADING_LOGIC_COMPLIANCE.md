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

## Verification status at 01.01.2027

- Active Python source change: commit 34954be38ed5b2fc4ca425eb18aca86deb2535c9. The regression for alternate structural Entry Zone reforecast is in test commit e184aff753a893b3ea3dac240d59af379dcbf1bc.
- Latest completed exact-head Codespaces audit before this documentation refresh: run 53162025021 on e184aff. GitHub reference and live Codespaces HEAD matched; MISSING=0; DIFFERENT=0; tracked worktree clean; 11 local extras preserved.
- Documentation validation: 9 tracked MD/TXT pairs matched byte-for-byte; 26 Markdown/TXT files were non-empty UTF-8; both local Entry Zone MD/TXT pairs were checked and synchronized.
- Regression groups: 83 passed/1 skipped/14 subtests, 91 passed, 136 passed/9 skipped, correction-entry/Telegram 66 passed (376 passed, 10 skipped, 14 subtests). MAIN/core compile and import passed.
- Read-only live preflight: Telegram identity/destination PASS; Supabase connection and required schema/read permissions PASS.
- Fresh public Bybit dry-run within Codespaces apply run 53161605822: 3 cycles, 30 reports, 11 symbols, 9 directional candidates, 9 prospective structural Entry Zones, 0 final-approved scenarios, 0 Telegram queue entries, 0 safety violations, 0 exchange orders. Telegram simulated; no external message sent. Temporal confirmation was not evaluated.
- Alternate structural Entry Zone reforecast after stale/consumed final-gate rejection is implemented and its dedicated regression passed. The live dry-run still produced no final-approved signal; some scenarios remained too late at the final gate.
- Historical no-lookahead replay, statistically calibrated forecast probability/horizon, actual Telegram delivery and 24/7 reliability remain unverified. This audit snapshot predates this documentation refresh.

## Outstanding production blockers
- Historical no-lookahead replay with fees, slippage and funding has not been completed.
- Forecast probability and time horizon are not statistically calibrated.
- Actual Telegram delivery, longer multi-cycle scenario lifecycle/reforecasting, historical profitability and 24/7 reliability remain unverified. A single alternate-candidate reforecast regression is covered, but live successful reforecast was not demonstrated.
- No profitability or accuracy guarantee is justified. Do not loosen filters to force more signals.

## Forecast limitation
The forecast is deterministic structural inference, not a statistically calibrated probability model. Do not claim a proven hit rate, guaranteed zone touch or profitability.
