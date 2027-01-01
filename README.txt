# KRYPTOMAN AI

Deterministic Python market-analysis agent for Bybit USDT Perpetual. It produces manually actionable LONG/SHORT scenarios; it does not place exchange orders.

## Current trading policy
- Direction: weighted **1h/15m**, with 15m as the scenario anchor. **30m** supplies liquidity/levels and structural-conflict checks. **5m** is required for execution, Entry Zone and SL/TP, but 30m/5m are not directional votes.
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

## Latest verification — 01.01.2027

- MTF role split in current source: 1h/15m directional scenario; 30m liquidity/levels and structural conflict; 5m execution/Entry Zone/SL/TP and five-family quality evidence. 4h/2h optional context; 1m/2m excluded.
- Current source revision: `47711794b614b3e7aaf450021908fdb59b8d65d5`. Final same-SHA Codespaces audit is pending.

- Latest completed exact-head Codespaces audit: run 53162569896 on HEAD c8f68bc1ea4e6b6987baddd5ff0345deef7cada0.
- GitHub and live Codespaces HEAD matched exactly; MISSING=0; DIFFERENT=0; tracked worktree clean; 11 local extras preserved.
- Documentation validation: 9 tracked MD/TXT pairs byte-identical; 26 Markdown/TXT files non-empty UTF-8; both local Entry Zone MD/TXT pairs checked and synchronized.
- Regression groups: 83 passed/1 skipped/14 subtests, 91 passed, 136 passed/9 skipped, correction-entry/Telegram 66 passed (376 passed, 10 skipped, 14 subtests). MAIN/core compile and import passed.
- Read-only live preflight: Telegram identity/destination PASS; Supabase connection and required schema/read permissions PASS.
- Fresh public Bybit dry-run run 53162569945: 3 cycles, 30 reports, 11 symbols, 12 directional candidates, 12 prospective structural Entry Zones, 0 final-approved signals, 0 Telegram queue entries, 0 safety violations, 0 exchange orders. Telegram was simulated; no external message was sent.
- Alternate structural Entry Zone reforecast after stale/consumed final-gate rejection is implemented and regression-tested. No successful live reforecast or actionable signal was demonstrated.
- Historical no-lookahead replay, statistically calibrated forecast probability/horizon, actual Telegram delivery and 24/7 reliability remain unverified.

## Known limitations

Structural direction and Entry Zone are deterministic MTF inference, not statistically calibrated probability/horizon. Tests and dry-runs do not prove profitability, live Telegram delivery, repeated multi-cycle scenario recalculation/invalidation or 24/7 reliability. Do not claim production certification or launch real-money trading on technical checks alone.

Historical verification snapshots below are retained for audit history and are not certification of the current revision. Do not launch until the current SHA passes the final Codespaces audit and the live Telegram delivery path is verified.

## Final synchronization checkpoint — 01.01.2027

Trading-code revision: `b4222e6171f25471b2fb3250de1cd43907c6d328`; final regression/documentation revision: `622369228d7c20cf941e763e713125ffcaf53cff`. Codespaces apply, finalize sync, fresh public Bybit dry-run and exact-HEAD full audit all passed; see the final verification snapshot below.

## Final verification snapshot — 01.01.2027

- Exact GitHub/Codespaces HEAD: `622369228d7c20cf941e763e713125ffcaf53cff`; live Codespaces HEAD matched exactly.
- Full Codespaces repository audit: run `53169287346` — success. 98 safe files inventoried; MISSING=0; DIFFERENT=0; tracked worktree clean; 11 local runtime/data/config extras preserved. All 9 tracked MD/TXT pairs byte-identical; 26 Markdown/TXT files valid, non-empty UTF-8.
- Codespaces apply: run `53169048562` — success. Compile/import, offline regressions, correction-entry/auxiliary tests and three-cycle public Bybit pipeline invariants passed. Codespaces Git sync finalize: run `53169261600` — success. Position risk/reversal regression: run `53169048501` — success (71 passed).
- Regression groups in the full audit: 83 passed/1 skipped/14 subtests; 90 passed; 136 passed/9 skipped; correction-entry/Telegram 66 passed. Audit summary: 375 passed, 10 skipped, 14 subtests.
- Fresh public Bybit dry-run: run `53169287269` — success; 3 cycles, 10 symbols, 30 reports. 4 directional candidates and 3 preliminary signal approvals were observed, but 0 passed the final pipeline gate. No Telegram messages or exchange orders were sent; both were disabled in dry-run.
- Active MTF roles: weighted direction from 1h/15m with 15m scenario anchor; 30m liquidity/levels and structural-conflict checks; 5m execution/Entry Zone/SL/TP and five-family quality evidence. 30m/5m are not directional votes; 4h/2h are optional context; 1m/2m are excluded.
- Historical no-lookahead replay, forecast calibration, actual Telegram end-to-end delivery and long-duration 24/7 reliability remain unverified. This audit is not proof of profitability and is not production/real-money launch approval.
