# KRYPTOMAN — CURRENT COMPLIANCE MATRIX
Date: 20.12.2026
Authoritative reference: MASTER_TRADING_SPEC.md
Audited source SHA before this documentation refresh: 6ce6e8a78899c747ec9be6824204cccdf5c83215

| Requirement | Code / test evidence | Status |
|---|---|---|
| Active frames only 4h→2h→1h→30m→15m→5m | MAIN frame constants and MTF weights; minute-frame exclusion regression | PASS |
| 1m/2m cannot influence direction, confluence, entry, zone width, SL/TP, risk or approval | MAIN no longer loads legacy forecast component; minute scan/confluence/ATR paths removed; regression tests | PASS (static + regression) |
| No minute confirmation, retest, touch, wait or scenario lifecycle | entry text and gate policy; legacy helpers inert; tests assert no minute gate | PASS (static + regression) |
| Proactive structural Entry Zone before price touch | existing MTF scenario builder uses validated S/R and confirmed 5m+ swings | Code path present; fresh market dry-run did not generate a trade candidate, so end-to-end emitted-zone behavior remains UNVERIFIED |
| Senior MTF structure sets direction; preserve existing quality/data/structure filters | MAIN + decisions + data validator; no threshold relaxation in latest patch | Regression/audit PASS; no profitability guarantee |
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