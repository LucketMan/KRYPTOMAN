# KRYPTOMAN AI

Deterministic Python market-analysis agent for Bybit USDT Perpetual. It produces manually actionable LONG/SHORT scenarios; it does not place exchange orders.

## Current trading policy (20.12.2026)
- Main working frames: **1h → 30m → 15m → 5m**.
- Optional context only: **4h and 2h**. They may enrich qualitative context but cannot gate direction, Entry Zone, approval or Telegram release because data is absent, neutral or direction-only opposed.
- **1m and 2m are completely excluded** from active trading logic—not context/refinement. They cannot influence direction, forecast, Entry Zone, zone width, entry reference, SL/TP, risk, quality/MTF/structure filters, approval, final gate, invalidation, state, queue, Telegram or position monitoring. Legacy helpers are inert compatibility only.
- MAIN is the single decision engine. It proactively calculates a structural Entry Zone from validated main-frame support/resistance and confirmed 5m+ swings before price touches the zone; no touch, retest, reaction or minute confirmation is required to send an approved signal.
- Preserve Data Validation, MTF, technical-family, structural-conflict, freshness, cost, SL/TP and Net R/R filters. Missing structural targets or invalid risk geometry means reject, never invent.
- Telegram sends final actionable LONG/SHORT cards with instrument, direction, Entry Zone/entry reference, SL, TP1/TP2/TP3 and structural rationale. It may also send a separate informational ENTRY_APPROACH notice for an already approved scenario; this is not an entry confirmation and never gates a signal. No NO TRADE/WATCH/DEVELOPING/EARLY or minute alerts.
- User manually opens and manages trades. No order execution, wallet/private account access, leverage setting or position sizing.

## Architecture
- main.py: sole scanner, MTF aggregation, prospective structural scenario/Entry Zone, final gates, Telegram and position monitor.
- decisions.py: deterministic technical-family scoring.
- impulse_forecast.py: disabled compatibility module; no active MAIN decision or signal gate depends on it.
- data_validator.py, models.py, adapter.py: data/model contracts.
- risk.py, emergency_risk.py: risk validation.
- telegram.py: final signal and user-confirmed position interface.

## Verification snapshot
- Active Python source revision: 3605062ed54990a24275ab8c1dd41146e1befc3d. Later commits in Git history update audit workflows and documentation without changing the active Python source.
- Earlier Codespaces exact sync/audit at 40ed557 is historical and does not certify the current HEAD. Latest successful finalize run 53158479240 synchronized daffd825; later documentation/audit-workflow commits still require a fresh exact-HEAD audit.
- Earlier full Codespaces test snapshot (40ed557) reported 375 passed, 10 skipped, 14 subtests; it is historical, not a result for the current HEAD.
- Read-only live preflight: Telegram identity/destination PASS; Supabase connection and required schema/read permissions PASS.
- Fresh public Bybit dry-run on Codespaces HEAD daffd825 (run 53158504444): 3 cycles, 30 reports, 12 symbols, 4 directional candidates, 4 prospective structural Entry Zones, 0 final-approved scenarios, 0 queued Telegram signals, 0 safety violations, 0 exchange orders. Telegram was simulated; no external message was sent. Temporal gate was not evaluated.
- These checks validate implementation/pipeline invariants only. They do not prove forecast accuracy, profitability, real Telegram delivery or 24/7 reliability.

- The dry-run correctly withheld all 4 candidate directions at the final MTF/technical gates; no actionable LONG/SHORT was demonstrated in this run. This is a safe no-signal result, not evidence of forecast profitability.

- The dry-run created five structural Entry Zones but none of the candidates passed the final MTF/technical gates. No actionable LONG/SHORT was demonstrated in this run.

## Known limitations
Structural direction and Entry Zone are deterministic MTF inference, not statistically calibrated probability/horizon. Tests and dry-runs do not prove profitability, live Telegram delivery, repeated multi-cycle scenario recalculation/invalidation or 24/7 reliability. Do not claim production certification.
