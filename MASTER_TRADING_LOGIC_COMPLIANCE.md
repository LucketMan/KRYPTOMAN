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

- Current GitHub main source revision: 3605062ed54990a24275ab8c1dd41146e1befc3d (documentation-only commits have since updated README status).
- Current revision GitHub regression: compile and undefined-name checks PASS; 319 tests passed, 10 skipped; correction-entry/auxiliary regression: 66 passed.
- Exact Codespaces sync at current source HEAD is NOT VERIFIED. Full Codespaces audit run 53156571224 ended with startup_failure before a job started; self-hosted runner startup was unavailable. Last exact Codespaces sync/audit succeeded only at older b17f618cb08f49a12ccebffc52c0cfd89f524d4d.
- Three-cycle public Bybit dry-run remains verified only on b17f618: 30 reports, complete coverage, 0 analysis failures, 0 safety violations; 12 directional candidates, 9 preliminary approvals, 0 final-approved scenarios, 0 Telegram queue entries and 0 orders. No external Telegram message was sent.
- Current GitHub regression confirms tested code invariants only, not a successful live signal or trading accuracy.

## Outstanding production blockers
- Current exact GitHub↔Codespaces synchronization and full Codespaces audit are pending because the self-hosted runner did not start.
- No final-approved signal completed the full market pipeline in the three-cycle run.
- Reforecasting after a prospective Entry Zone becomes stale/consumed still requires explicit multi-cycle regression and historical replay.
- Forecast probability and time horizon are not statistically calibrated.
- Profitability after fees/slippage/funding, real Telegram delivery and long-running 24/7 reliability remain unverified.
- Do not claim guaranteed accuracy or profitability. Do not loosen filters to force signals.

## Forecast limitation
The forecast is deterministic structural inference, not a statistically calibrated probability model. Do not claim a proven hit rate, guaranteed zone touch or profitability.
