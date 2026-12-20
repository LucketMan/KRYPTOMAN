# KRYPTOMAN AI

Deterministic Python market-analysis agent for Bybit USDT Perpetual. It produces manually actionable LONG/SHORT scenarios; it does not place exchange orders.

## Current trading policy
- Main working frames: **1h → 30m → 15m → 5m**. Optional context: **4h/2h**; missing, neutral or direction-only disagreement cannot gate a qualified signal.
- 1m and 2m are fully excluded—not optional context/refinement. They cannot influence direction, forecast, Entry Zone, zone width, SL/TP, risk, confirmation, invalidation, Telegram, or scenario state.
- MAIN proactively calculates a structurally grounded Entry Zone, SL and TP from validated main-frame MTF S/R and confirmed 5m+ swings before price touches the zone; 4h/2h enrich context only.
- Preserve Data Validation, MTF, structure, financial and risk filters. Missing structural targets or invalid risk geometry means reject, never invent.
- Telegram sends final actionable LONG/SHORT only; no NO TRADE/WATCH/DEVELOPING/EARLY/zone approach or minute alerts.
- User manually opens trades. No order execution, wallet access, leverage or position sizing.

## Architecture
- main.py: sole scanner, MTF aggregation, prospective structural scenario/Entry Zone, final gates, Telegram and position monitor.
- decisions.py: deterministic technical-family scoring.
- impulse_forecast.py: inert legacy file retained for migration/reference only; MAIN does not import or load it.
- data_validator.py, models.py, adapter.py: data/model contracts.
- risk.py, emergency_risk.py: risk validation.
- telegram.py: final signal and user-confirmed position interface.

## Verification
Run:
python -m compileall -q .
python -m pytest -q

Only use test results from the exact latest commit. Passing tests do not prove profitability, calibrated prediction, reliable Telegram delivery, live readiness or 24/7 uptime. See KRYPTOMAN_AUDIT.md and SPEC_COMPLIANCE_MATRIX.md.


## Correction forecast and counter-impulse policy
KRYPTOMAN estimates a plausible structural correction/pullback from the validated four-main-frame scenario with optional 4h/2h context and calculates a prospective Entry Zone before price touches it. A completed or observed counter-impulse is not a prerequisite. 1m/2m counter-impulse, correction candles, retests and minute context are excluded entirely; no minute input can refine or gate the zone. The entry zone is anchored to validated MTF support/resistance and confirmed 5m+ swings.


## Prospective Entry Zone — latest source behavior
- MAIN now explicitly records `entry_zone_forecast_status=PROSPECTIVE_MTF_STRUCTURAL_PULLBACK`, the selected structural basis, and the four mandatory main frames; 4h/2h are separately marked optional context.
- `entry_zone_waits_for_touch` and `entry_zone_waits_for_minute_confirmation` are explicitly false: the calculated zone is planned before price touch and does not create a minute confirmation lifecycle.
- This is deterministic structural inference, not a statistically calibrated forecast. Probability and horizon remain unset; no win-rate or profitability guarantee is claimed.
- Existing approved MTF support/resistance and confirmed swing candidates, quality/Data Validation/structure/risk checks and fail-closed TP/SL logic are preserved. No thresholds were loosened.
- Repeated live signal delivery, statistical calibration and profitability remain separate production validation items; passing source tests does not establish them.


## Current requirement-set implementation and verification (20.12.2026)

- Code: KRYPTOMAN v3.2.37; main.py source commit 2302afcb54578e2d321ec7ec8d12233274af62fa.
- Required trading frames: 1h/30m/15m/5m. 4h/2h are optional context only; no missing, neutral or direction-only disagreement is a hard signal gate.
- Entry Zone is prospective, calculated before market touch. No touch, retest, reaction or 1m/2m confirmation gate. The hidden Telegram gate requiring entry_confirmation_state=CONFIRMED was removed; valid prospective zone metadata now makes an approved scenario Telegram-eligible.
- Optional 4h/2h support/opposition is reported as qualitative context confidence; it is uncalibrated and does not change direction or admission.
- GitHub regression run 50614135320: core compile PASS, regression compile PASS, undefined-name check PASS, 315 tests PASS, 10 skipped.
- Final Codespaces source parity, auxiliary regressions and public Bybit one-cycle dry-run are pending the final apply workflow. No live Telegram signal or exchange order has been sent/executed.


## Final requirement-set verification — 20.12.2026

- Main trading logic source: 3d3a7e9e58756f02add20c9f80f26b829bcf66ef. Current repo/test/documentation HEAD at validation: ed801d8583a3239cda10b085ad8d1bafa6e2b476.
- Required trading frames 1h/30m/15m/5m; 4h/2h optional context only. Context support/opposition is reported qualitatively and never hard-gates direction, Entry Zone, approval or Telegram release.
- Entry Zone is prospective and sent before price touch when the scenario passes quality, structure, risk and data checks. Removed hidden Telegram eligibility requirement for entry_confirmation_state=CONFIRMED; valid prospective zone metadata now qualifies as PROSPECTIVE_ZONE_READY. No touch/retest/reaction/1m/2m confirmation gate.
- Added official Bybit api.bytick.com fallback after primary api.bybit.com failures; dynamic universe remains dynamic and no fixed-symbol fallback was added.
- GitHub regression run 50614978182: compile PASS, undefined-name check PASS, 316 tests PASS, 10 skipped.
- Codespaces apply run 50614978160: applied 79 files from exact current main commit ed801d8583a3239cda10b085ad8d1bafa6e2b476; Codespaces branch main and SYNCED_HEAD exact match.
- Codespaces offline regression: 306 passed, 10 skipped, 14 subtests passed. Correction-entry and auxiliary regressions: 68 passed. One-cycle public Bybit pipeline smoke: PASS; 10 contracts, 60 timeframe analyses, 10 unified reports, 0 failed analyses, coverage COMPLETE.
- The live scan produced no actionable scenario in that cycle: market data was fresh, but the current 5m/15m structure/family gates rejected candidates. No Telegram signal was sent and no exchange order was placed. This is a safe NO-SIGNAL dry run, not proof of trading profitability or guaranteed future signal delivery.
