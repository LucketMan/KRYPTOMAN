# KRYPTOMAN — CURRENT SPEC COMPLIANCE MATRIX
Date: 20.12.2026
Authoritative specification: MASTER_TRADING_SPEC.md / .txt
Current verified code + tests snapshot: ed801d8583a3239cda10b085ad8d1bafa6e2b476
Latest GitHub docs/status HEAD: b7f2ab3f4c99cccd2a1a5ab5373d506577836d96 (docs-only after the verified code/test snapshot)

| Requirement | Evidence/status |
|---|---|
| Required main frames 1h/30m/15m/5m | MAIN required-frame and direction/final coverage logic; regression suite PASS |
| 4h/2h optional context, never hard gate | Context-only scoring/diagnostics and optional-frame tests; regression PASS |
| 1m/2m fully inert in trading decisions | Active minute scan/aggregation and entry candidates/confluence/ATR/veto paths removed or disabled; minute-exclusion tests PASS |
| No minute confirmation, retest or touch wait | Disabled legacy confirmation hook; final signal path uses prospective-zone readiness; regression PASS |
| Prospective Entry Zone before touch | MAIN creates structural zone from validated MTF S/R and confirmed 5m+ swings; approved dry-run scenario demonstrated before zone touch |
| Existing Data Validation, quality, MTF, structure and risk gates retained | Source changes did not intentionally loosen thresholds; compile/regression PASS |
| Structural SL/TP and Net R/R/cost checks | Existing fail-closed risk geometry retained; tests PASS; no candidate in latest dry-run to demonstrate live targets |
| Invalidation/recalculation and no stale zone | Static/regression protections remain; repeated multi-cycle live behavior not independently proven |
| Telegram final LONG/SHORT only | Final-gate/queue/dedupe regressions PASS; actual live Telegram delivery not performed |
| Manual execution only | No exchange order, wallet, auto leverage or sizing path; source contract and tests |
| Docs, MD/TXT pairs and repository formats | Codespaces audit workflow previously passed on earlier SHA; latest docs have been reviewed and updated here; final audit run on this docs HEAD remains pending |
| GitHub↔Codespaces exact synchronization | Codespaces verified at ed801; later docs-only commit b7f2ab3 not yet confirmed in Codespaces |

## Verified tests (snapshot ed801)
- GitHub regression workflow 50614978182: compile PASS; undefined-name check PASS; 316 tests PASS; 10 skipped.
- Codespaces apply workflow 50614978160: 79 files applied from ed801 to main.
- Codespaces offline regression: 306 passed, 10 skipped, 14 subtests.
- Correction-entry and auxiliary regressions: 68 passed.
- One-cycle public Bybit pipeline smoke: PASS; 10 contracts, 60 timeframe analyses, 10 unified reports, 0 failed analyses, complete coverage.
- Dry-run produced no approved signal/Entry Zone and sent no Telegram message or exchange order.

## Remaining limits
No proof yet of actual live Telegram delivery, repeated multi-cycle signal lifecycle/invalidation, calibrated forecast probability/horizon, profitability or 24/7 reliability. Automated tests and pipeline smoke are not production certification. Do not weaken existing filters because a scan returns no candidate.
