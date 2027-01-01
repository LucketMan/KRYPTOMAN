# KRYPTOMAN — CURRENT SPEC COMPLIANCE MATRIX
Date: 01.01.2027
Authoritative policy: MASTER_TRADING_SPEC.md / MASTER_TRADING_SPEC.txt
Verified GitHub main and live Codespaces HEAD: `52c8635c42b2221f7176a12fdaff1285b5afc8d9`

## Current verification

| Requirement | Evidence on exact HEAD | Status |
|---|---|---|
| 1h/15m directional scenario; 15m structural anchor | Source inspection, MTF regressions and full exact-head Codespaces audit | PASS — automated/source checks |
| 30m liquidity/levels and structural-conflict checks; not a directional vote | Source inspection and MTF regressions | PASS — automated/source checks |
| 5m execution/Entry Zone/SL/TP; five-family quality evidence aggregated from 5m/15m | Source inspection and MTF regressions | PASS — automated/source checks |
| 4h/2h optional context | MTF policy tests and source inspection; direction-only disagreement is non-veto | PASS — automated/source checks |
| 1m/2m excluded | Disabled compatibility stub, source policy and regression checks | PASS — automated/source checks |
| Prospective structural Entry Zone | 3 prospective zones observed in the latest live-data dry-run | PASS — generation observed; lifecycle not historically validated |
| Structural SL/TP and Net R/R | Structural and cost gates covered by tests; latest live dry-run had no final-approved scenario | PARTIAL — historical reachability and realized execution costs unverified |
| Telegram card: planned entry, Entry Zone, structure/levels, SL, TP1-TP3 and Net R/R | Formatter regression verifies exact planned entry, structural levels and LONG/SHORT display | PASS — output formatting tested; real delivery not tested |
| Final actionable LONG/SHORT path | Final-gate and Telegram regression suites passed; latest dry-run had 0 final approvals / 0 queue entries | PARTIAL — no approved live signal or external message demonstrated in latest run |
| Entry Zone proximity notices suppressed | Telegram regression coverage and current output policy | PASS — automated/source checks |
| Manual execution only | 0 exchange orders in dry-run; source safety tests passed | PASS — dry-run safety invariant; continue protecting API permissions |
| GitHub ↔ Codespaces synchronization | Exact same HEAD; MISSING=0; DIFFERENT=0; tracked worktree clean | PASS — current exact-head audit |
| Local-only workspace extras | 11 extras preserved; one unnamed 2.47 MB file `-` is not yet classified | PARTIAL — manual review required |
| Historical no-lookahead replay with fees/spread/slippage/funding | No completed replay/backtest run verified | NOT DONE |
| Independent forecast calibration / holdout performance | No valid holdout metrics available | NOT DONE |
| External Telegram delivery | Configuration preflight passed; no external message sent | NOT DONE |
| Long-duration 24/7 forward paper reliability | No qualifying duration test completed | NOT DONE |

## Exact-head repository audit

- Codespaces apply: `53188850570` — SUCCESS.
- Codespaces sync-finalize: `53189061534` — SUCCESS.
- Full Codespaces audit: `53189090650` — SUCCESS.
- Position-risk/reversal regression: `53188850544` — SUCCESS.
- Exact GitHub main and live Codespaces HEAD: `52c8635c42b2221f7176a12fdaff1285b5afc8d9`.
- 99 safe workspace files inventoried; MISSING=0; DIFFERENT=0; source hash comparison passed; tracked worktree clean. Eleven local-only files were preserved. The unnamed 2.47 MB file `-` remains unclassified.
- All 9 required MD/TXT pairs byte-identical; 26 Markdown/TXT files valid non-empty UTF-8; 2 JSON and 2 JSONL files validated; FORMAT_DOC_ERRORS=[].
- MASTER_TRADING_SPEC Markdown/TXT section and feature-anchor validation passed. Two local Entry Zone MD/TXT pairs passed exact-content checks.
- Python compileall and MAIN import passed.
- Regression totals: 83 passed, 1 skipped, 14 subtests; 93 passed; 134 passed, 9 skipped; 72 passed. Total: 382 passed, 10 skipped, 14 subtests.

## Fresh Bybit dry-run — Codespaces apply run 53188850570

- PASS_PIPELINE_INVARIANTS on exact HEAD: 3 cycles × 10 reports = 30 reports; 11 distinct symbols.
- 3 directional candidates; 0 signal candidates; 0 final-approved scenarios; 3 prospective structural Entry Zones; 0 Telegram queue entries.
- 0 safety violations, 0 exchange orders and 0 external Telegram messages (delivery disabled).
- Temporal confirmation was not evaluated: temporal observations=0, required observations=0; all scans reused the same closed 5m candle timestamp.
- No valid live signal, multi-snapshot temporal confirmation or profitability was demonstrated.

## Release blockers

1. Complete historical no-lookahead replay with taker fees, spread, slippage and funding; prevent future-candle leakage.
2. Run an independent out-of-sample holdout and report Win Rate, Profit Factor, Expectancy, maximum drawdown, TP/SL outcomes and sample sizes by symbol, side and regime. Do not claim calibrated probability before this exists.
3. Validate Entry Zone freshness/consumption, structural SL invalidation, TP reachability, scenario expiry and execution-delay sensitivity on historical and forward paper data.
4. Verify real Telegram delivery in a controlled test, separately from simulated queue tests.
5. Run longer-duration 24/7 forward paper monitoring and reconcile logs, duplicate suppression, restarts and state recovery.
6. Classify the unnamed local file `-` (2,474,745 bytes) before deciding whether it is valid runtime data or an unnecessary artifact.

Do not weaken the existing quality, structural, Data Validation, freshness, cost or Net R/R gates merely to increase signal frequency. Automated test success is not production certification, profitability proof or authorization for real-money trading.
