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

- Active Python source revision: 3605062ed54990a24275ab8c1dd41146e1befc3d. Later commits update audit workflows and documentation without changing the active Python source.
- Earlier Codespaces exact sync/audit at 40ed557 is historical. Latest successful finalize run 53158479240 synchronized daffd825; subsequent audit-workflow and documentation commits require a fresh exact-HEAD audit.
- Earlier full Codespaces test snapshot at 40ed557: 375 passed, 10 skipped, 14 subtests; historical only, not current-HEAD certification.
- Read-only live preflight: Telegram identity/destination PASS; Supabase connection and required schema/read permissions PASS.
- Fresh public Bybit dry-run on Codespaces HEAD daffd825 (run 53158504444): 3 cycles, 30 reports, 12 symbols, 4 directional candidates, 4 prospective structural Entry Zones, 0 final-approved scenarios, 0 Telegram queue entries, 0 safety violations, 0 exchange orders. Telegram simulated; no external message sent. Temporal gate not evaluated.
- This dry-run confirms that one candidate reached the final gate under the tested snapshot. It does not validate a real delivered signal or forecast outcome.

- All 4 candidate directions were withheld by final MTF/technical gates; no actionable LONG/SHORT was demonstrated in this dry-run. This is a safe no-signal result, not evidence of profitability.

- Five prospective Entry Zones were created, but none of the candidates passed the final MTF/technical gates; no actionable LONG/SHORT was demonstrated in this run.

## Outstanding production blockers
- Historical no-lookahead replay with fees, slippage and funding has not been completed.
- Forecast probability and time horizon are not statistically calibrated.
- Actual Telegram delivery, longer multi-cycle scenario lifecycle/reforecasting and 24/7 reliability remain unverified.
- No profitability or accuracy guarantee is justified. Do not loosen filters to force more signals.

## Forecast limitation
The forecast is deterministic structural inference, not a statistically calibrated probability model. Do not claim a proven hit rate, guaranteed zone touch or profitability.
