# KRYPTOMAN — CURRENT COMPLIANCE MATRIX
Date: 20.12.2026
Authoritative reference: MASTER_TRADING_SPEC.md
Audited trading-code SHA: 6ce6e8a78899c747ec9be6824204cccdf5c83215
Latest repository/documentation SHA: fdf83a2c8b879ed1ca09e67f97912356ede84e44

| Requirement | Code / test evidence | Status |
|---|---|---|
| Main required frames 1h→30m→15m→5m; 4h/2h optional context | MAIN required-frame constant and contextual evaluator; tests pending current revision | SOURCE CHANGE; REGRESSION PENDING |
| 1m/2m cannot influence direction, confluence, entry, zone width, SL/TP, risk or approval | MAIN no longer loads legacy forecast component; minute scan/confluence/ATR paths removed; regression tests | PASS (static + regression) |
| No minute confirmation, retest, touch, wait or scenario lifecycle | entry text and gate policy; legacy helpers inert; tests assert no minute gate | PASS (static + regression) |
| Proactive structural Entry Zone before price touch | existing MTF scenario builder uses validated S/R and confirmed 5m+ swings | Code path present; fresh market dry-run did not generate a trade candidate, so end-to-end emitted-zone behavior remains UNVERIFIED |
| Main-frame MTF structure sets direction; 4h/2h cannot gate; preserve quality/data/structure filters | MAIN updated on current revision; full test/audit still pending | SOURCE CHANGE; REGRESSION PENDING |
| Structural SL/TP1/2/3 and net risk/cost checks | existing scenario geometry and risk gate; regression workflow | PASS in code/regression; fresh candidate not produced in latest dry-run |
| Structure-driven invalidation/recalculation | active MTF scenario update and fresh final market gate | Static/regression PASS; repeated multi-cycle live lifecycle not independently proven |
| Telegram final actionable LONG/SHORT only | final sender/dedupe path; regression suite checks final-only behavior | Regression PASS; actual live Telegram delivery not performed |
| Manual execution only; no exchange orders/wallet/auto leverage/size | MAIN and Telegram module contracts | PASS by code inspection |
| Python, tests, docs and paired MD/TXT alignment | Full Codespaces repository audit workflow checks compile/import, docs/config formats and regression groups | PASS on SHA 6ce6e8a78899c747ec9be6824204cccdf5c83215 |
| GitHub and Codespaces synchronized | Codespaces finalize workflow fast-forwarded main; subsequent full audit refreshed and verified live Codespaces | PASS on audited SHA |

## Latest verification (20.12.2026)

- GitHub main SHA: 6ce6e8a78899c747ec9be6824204cccdf5c83215
- Position risk/reversal regression workflow: PASS
- Full Codespaces repository audit workflow: PASS; every listed job step succeeded, including compile/import, spec/docs/config validation and four regression groups.
- Codespaces finalize/sync workflow: PASS; repository fast-forwarded to main, legacy KRYPTONITE artifact/old backup copies removed, secret preflight read-only, post-sync compile and focused safety smoke tests PASS.
- Fresh Bybit market validation dry-run: PASS; source revision verified and real analysis/final gates executed. It produced no actionable candidate/Entry Zone in that run and sent no Telegram message. This proves pipeline execution/invariants, not that a trade signal is guaranteed.
- Telegram real delivery: NOT tested live.
- Forecast probability/time-horizon statistical calibration, profitable performance, 24/7 reliability, and repeated live scenario lifecycle: NOT verified.

## Readiness

Repository compliance and automated checks passed on the same SHA, but this is not evidence of profitable forecasting or guaranteed live signals. A fresh dry-run did not create an actionable scenario; therefore end-to-end signal generation and actual Telegram delivery remain unverified. No quality filters were weakened.

## Final repository/Codespaces audit (20.12.2026)

- Latest repository SHA `fdf83a2c8b879ed1ca09e67f97912356ede84e44`; audited trading-code SHA `6ce6e8a78899c747ec9be6824204cccdf5c83215` (subsequent commits are documentation-only).
- Full Codespaces audit run `50607355813`: PASS; live Codespaces HEAD matches main, tracked tree clean, zero missing/different tracked files, compile/import, spec/docs formats and regression groups all passed.
- Fresh Bybit public-data dry-run run `50607355765`: PASS_PIPELINE_INVARIANTS, 10 contracts across six configured frames scanned in that historical strict-six-frame revision; current policy requires four main frames and treats 4h/2h as optional. No candidate passed; Entry Zone NOT_CREATED, no Telegram message and no order. Therefore live signal/Entry Zone generation and real Telegram delivery remain unverified.
- Four local untracked Codespaces policy/status MD/TXT files were preserved and are not in GitHub main; canonical tracked project source/docs are synchronized.
- This confirms code/repository regression compliance, not profitability, forecast calibration, multi-cycle live behavior or production/24×7 readiness.


## Prospective Entry Zone — latest source behavior
- MAIN now explicitly records `entry_zone_forecast_status=PROSPECTIVE_MTF_STRUCTURAL_PULLBACK`, the selected structural basis, and the four mandatory main frames; 4h/2h are optional context.
- `entry_zone_waits_for_touch` and `entry_zone_waits_for_minute_confirmation` are explicitly false: the calculated zone is planned before price touch and does not create a minute confirmation lifecycle.
- This is deterministic structural inference, not a statistically calibrated forecast. Probability and horizon remain unset; no win-rate or profitability guarantee is claimed.
- Existing approved MTF support/resistance and confirmed swing candidates, quality/Data Validation/structure/risk checks and fail-closed TP/SL logic are preserved. No thresholds were loosened.
- Repeated live signal delivery, statistical calibration and profitability remain separate production validation items; passing source tests does not establish them.


## Current source revision — 20.12.2026
- Trading-code commit: 15769436cfd292d90d362a6178c3717549a8e547.
- Required main frames: 1h/30m/15m/5m. Optional context: 4h/2h. Missing/neutral/opposing 4h/2h cannot gate direction, Entry Zone, final approval or Telegram release.
- New tests: tests/test_optional_context_timeframes_and_prospective_entry.py.
- Compile, pytest, Codespaces SHA parity, full audit and live-signal/Telegram end-to-end status: PENDING for this exact revision. Earlier pass reports apply to earlier SHAs only.


## Current requirement-set validation — 20.12.2026
- Main source: 2302afcb54578e2d321ec7ec8d12233274af62fa (v3.2.37); final repo documentation/tests will be on the subsequent docs commit.
- Required frames 1h/30m/15m/5m: SOURCE PASS; 4h/2h optional context only.
- Prospective Entry Zone before price touch; no retest/reaction/1m/2m confirmation gate: SOURCE PASS; hidden Telegram confirmation-state gate removed.
- Regression: workflow 50614037050 — 315 passed, 10 skipped; compile and undefined-name checks passed.
- Codespaces latest SHA parity, auxiliary tests and public Bybit one-cycle dry-run still pending final apply workflow. Live Telegram delivery/profitability remain unverified.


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
