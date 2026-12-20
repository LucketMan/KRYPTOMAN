# REPOSITORY AUDIT — HISTORICAL REPORT REPLACED BY 20.12.2026 POLICY
This document is retained as a filename for continuity. Its former 19 December and earlier implementation notes described minute-frame entry timing and are no longer active requirements.

## Current authoritative state
- Active trade frames: 4h → 2h → 1h → 30m → 15m → 5m.
- 1m/2m are completely excluded, including optional context, refinement, confluence, ATR, warnings, retests, aggregation, risk and scenario lifecycle.
- MAIN is the only decision engine. Prospective Entry Zone uses validated MTF S/R and confirmed 5m+ swings. Final LONG/SHORT passes existing data, structure, MTF, cost, SL/TP and Net R/R gates.
- Telegram sends final actionable LONG/SHORT only. Manual execution; no exchange orders, wallet access, leverage or position sizing.
- Legacy minute forecasting/aggregation helpers are disabled compatibility stubs and must not be reactivated.

## Current audit corrections
1. 1m swing/liquidity Entry Zone candidates removed.
2. 1m confluence sources removed.
3. 1m ATR removed from Entry Zone width.
4. 1m counter-impulse context removed from scenario path.
5. Active 1m-to-2m aggregation branch removed.
6. Persisted minute warning veto and minute warning scan disabled.
7. Entry confirmation wording and final scan message corrected to no minute wait.
8. Tests changed to verify minute inputs are inert.

## Validation
Read the latest GitHub Actions run and current commit SHA before relying on status. Previous historical run results do not prove current compliance. No profitability or production-readiness claim.
