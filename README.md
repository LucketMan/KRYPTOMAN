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
- Current GitHub main source revision: 3605062ed54990a24275ab8c1dd41146e1befc3d.
- Codespaces exact sync to this revision: NOT VERIFIED. The full Codespaces audit workflow ended with startup_failure because the self-hosted runner did not start. The last confirmed exact Codespaces revision is the older b17f618cb08f49a12ccebffc52c0cfd89f524d4d.
- GitHub regression on current revision 3605062: compile and undefined-name checks PASS; 319 tests passed, 10 skipped; separate correction-entry/auxiliary regression: 66 passed.
- Three-cycle public Bybit dry-run was successful only on the older b17f618 revision: 30 reports, complete coverage, 0 analysis failures, 0 safety violations; 12 directional candidates, 9 preliminary approvals, 0 final-approved scenarios, 0 Telegram queue entries and 0 orders. No external Telegram messages or exchange orders were sent.
- Current-revision regression tests verify code invariants only. They do not prove a successful live signal, calibrated accuracy, profitability, live Telegram delivery or 24/7 reliability.

## Known limitations
Structural direction and Entry Zone are deterministic MTF inference, not statistically calibrated probability/horizon. Tests and dry-runs do not prove profitability, live Telegram delivery, repeated multi-cycle scenario recalculation/invalidation or 24/7 reliability. Do not claim production certification.
