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

- Active Python source change: commit 34954be38ed5b2fc4ca425eb18aca86deb2535c9. The regression for alternate structural Entry Zone reforecast is in test commit e184aff753a893b3ea3dac240d59af379dcbf1bc.
- Latest completed exact-head Codespaces audit before this documentation refresh: run 53162025021 on e184aff. GitHub reference and live Codespaces HEAD matched; MISSING=0; DIFFERENT=0; tracked worktree clean; 11 local extras preserved.
- Documentation validation: 9 tracked MD/TXT pairs matched byte-for-byte; 26 Markdown/TXT files were non-empty UTF-8; both local Entry Zone MD/TXT pairs were checked and synchronized.
- Regression groups: 83 passed/1 skipped/14 subtests, 91 passed, 136 passed/9 skipped, correction-entry/Telegram 66 passed (376 passed, 10 skipped, 14 subtests). MAIN/core compile and import passed.
- Read-only live preflight: Telegram identity/destination PASS; Supabase connection and required schema/read permissions PASS.
- Fresh public Bybit dry-run within Codespaces apply run 53161605822: 3 cycles, 30 reports, 11 symbols, 9 directional candidates, 9 prospective structural Entry Zones, 0 final-approved scenarios, 0 Telegram queue entries, 0 safety violations, 0 exchange orders. Telegram was simulated; no external message was sent. Temporal confirmation was not evaluated.
- The new final-gate reforecast path tries alternate validated structural entry candidates after a stale/consumed TP1 path or an opposing structural obstacle. Its dedicated regression test passed. The live dry-run still produced no final-approved signal; some scenarios remained too late at the final gate.
- Historical no-lookahead replay, statistically calibrated forecast probability/horizon, actual Telegram delivery and 24/7 reliability remain unverified. This audit snapshot predates this documentation refresh.

## Known limitations
Structural direction and Entry Zone are deterministic MTF inference, not statistically calibrated probability/horizon. Tests and dry-runs do not prove profitability, live Telegram delivery, repeated multi-cycle scenario recalculation/invalidation or 24/7 reliability. Do not claim production certification.
