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

- Current GitHub main and Codespaces source revision: b17f618cb08f49a12ccebffc52c0cfd89f524d4d.
- Codespaces apply/finalize succeeded; exact branch main/HEAD b17f618 confirmed.
- Codespaces offline regression: 309 passed, 10 skipped, 14 subtests passed. Correction-entry and auxiliary tests: 66 passed.
- GitHub position-risk/reversal regression workflow 53156123356: SUCCESS.
- Three-cycle public Bybit dry-run: 30 reports, 60 timeframe analyses per scan, complete coverage, 0 analysis failures, 0 safety violations. It produced 12 directional candidates and 9 preliminary approvals, but **0 final-approved scenarios**, **0 Telegram queue entries** and **0 exchange orders**. This verifies fail-closed pipeline invariants only, not a successful live signal or trading accuracy.
- Telegram delivery was simulated/disabled; no external Telegram message was sent.
- Historical verification entries apply only to their named older SHAs and are not current certification.

## Outstanding production blockers
- No final-approved signal completed the pipeline during the three-cycle run.
- Reforecasting after a prospective Entry Zone becomes too far behind current price or the TP1 path is substantially consumed still requires explicit multi-cycle regression and historical replay.
- Forecast probability and time horizon are not statistically calibrated.
- Profitability after fees/slippage/funding, real Telegram delivery and long-running 24/7 reliability remain unverified.
- Do not claim guaranteed accuracy or profitability. Do not loosen filters to force signals.

## Forecast limitation
The forecast is deterministic structural inference, not a statistically calibrated probability model. Do not claim a proven hit rate, guaranteed zone touch or profitability.
