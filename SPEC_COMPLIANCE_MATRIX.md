# KRYPTOMAN — CURRENT SPEC COMPLIANCE MATRIX
Date: 01.01.2027
Authoritative policy: MASTER_TRADING_SPEC.md / MASTER_TRADING_SPEC.txt
Verified GitHub main and live Codespaces HEAD: `f2cf3277a539140ae4778a58b77584ccac8aa8d1`

## Current verification

| Requirement | Evidence on exact HEAD | Status |
|---|---|---|
| 1h/15m directional scenario; 15m structural anchor | Source inspection, MTF regressions and full exact-head Codespaces audit | PASS — automated/source checks |
| 30m liquidity/levels and structural-conflict checks; not a directional vote | Source inspection and MTF regressions | PASS — automated/source checks |
| 5m execution/Entry Zone/SL/TP; five-family quality evidence aggregated from 5m/15m | Source inspection and MTF regressions | PASS — automated/source checks |
| 4h/2h optional context | MTF policy tests and source inspection; direction-only disagreement is non-veto | PASS — automated/source checks |
| 1m/2m excluded | Disabled compatibility stub, source policy and regression checks | PASS — automated/source checks |
| Prospective structural Entry Zone | 8 prospective zones observed in the latest live-data dry-run | PASS — generation observed; lifecycle not historically validated |
| Structural SL/TP and Net R/R | One BANANAUSDT LONG passed the simulated final gate; 7 other candidate instances were rejected | PARTIAL — historical reachability and realized execution costs unverified |
| Final actionable LONG/SHORT path | 1 final-approved BANANAUSDT LONG entered the simulated queue | PARTIAL — no external Telegram message sent |
| Entry Zone proximity notices suppressed | Telegram regression coverage and current output policy | PASS — automated/source checks |
| Manual execution only | 0 exchange orders in dry-run; no private trading API or auto-sizing used | PASS — dry-run safety invariant |
| GitHub ↔ Codespaces synchronization | Exact same HEAD; MISSING=0; DIFFERENT=0; tracked worktree clean | PASS — current exact-head audit |
| Historical no-lookahead replay with fees/spread/slippage/funding | No completed replay/backtest run verified | NOT DONE |
| Independent forecast calibration / holdout performance | No valid holdout metrics available | NOT DONE |
| External Telegram delivery | Simulated queue only; no external send | NOT DONE |
| Long-duration 24/7 forward paper reliability | No qualifying duration test completed | NOT DONE |

## Exact-head repository audit

- Codespaces apply: `53187456905` — SUCCESS.
- Codespaces sync-finalize: `53187669405` — SUCCESS.
- Full Codespaces audit: `53187696808` — SUCCESS.
- Position-risk/reversal regression: `53187456917` — SUCCESS.
- Exact GitHub main and live Codespaces HEAD: `f2cf3277a539140ae4778a58b77584ccac8aa8d1`.
- 99 safe workspace files inventoried; MISSING=0; DIFFERENT=0; source hash comparison passed; tracked worktree clean. Eleven local runtime/data/config/runner-template extras were preserved.
- All 9 required MD/TXT pairs byte-identical; 26 Markdown/TXT files valid non-empty UTF-8; 2 JSON and 2 JSONL files validated; FORMAT_DOC_ERRORS=[].
- Python compileall and MAIN import passed.
- Regression totals: 83 passed, 1 skipped, 14 subtests; 93 passed; 134 passed, 9 skipped; 72 passed. Total: 382 passed, 10 skipped, 14 subtests.

## Fresh Bybit dry-run — run 53187744756

- SUCCESS on the same HEAD: 3 cycles × 10 reports = 30 reports; 11 distinct symbols across the cycles.
- 8 directional/signal candidates; 8 prospective structural Entry Zone instances; 1 final-approved BANANAUSDT LONG; 1 simulated Telegram queue insertion.
- BANANAUSDT LONG was rejected as late in cycle 1 after the TP1 path was consumed, then passed the final gate in cycle 2. Seven other candidate instances were rejected by the final gate.
- 0 safety violations, 0 exchange orders and 0 external Telegram messages (delivery disabled).
- Temporal confirmation was not evaluated: temporal observations=0, required observations=0; the scans reused the same closed 5m candle timestamp. No multi-snapshot confirmation is claimed.

## Release blockers

1. Complete historical no-lookahead replay with taker fees, spread, slippage and funding; prevent future-candle leakage.
2. Run an independent out-of-sample holdout and report Win Rate, Profit Factor, Expectancy, maximum drawdown, TP/SL outcomes and sample sizes by symbol, side and regime. Do not claim calibrated probability before this exists.
3. Validate Entry Zone freshness/consumption, structural SL invalidation, TP reachability, scenario expiry and execution-delay sensitivity on historical and forward paper data.
4. Verify real Telegram delivery in a controlled test, separately from simulated queue tests.
5. Run longer-duration 24/7 forward paper monitoring and reconcile logs, duplicate suppression, restarts and state recovery.

Do not weaken the existing quality, structural, Data Validation, freshness, cost or Net R/R gates merely to increase signal frequency. Automated test success is not production certification, profitability proof or authorization for real-money trading.
