# KRYPTOMAN — CURRENT SPEC COMPLIANCE MATRIX
Date: 01.01.2027
Authoritative policy: MASTER_TRADING_SPEC.md / MASTER_TRADING_SPEC.txt
Verified trading-code baseline: `bbd07c6eff69bdef4e171477908ec4aaa1b32fa2`

## Current verification

| Requirement | Evidence on verified trading-code baseline | Status |
|---|---|---|
| 1h/15m directional scenario; 15m structural anchor | Source inspection, MTF regressions and full exact-head Codespaces audit | PASS — automated/source checks |
| 30m liquidity/levels and structural-conflict checks; not a directional vote | Source inspection and MTF regressions | PASS — automated/source checks |
| 5m execution/Entry Zone/SL/TP; five-family quality evidence aggregated from 5m/15m | Source inspection and MTF regressions | PASS — automated/source checks |
| 4h/2h optional context | MTF policy tests and source inspection; direction-only disagreement is non-veto | PASS — automated/source checks |
| 1m/2m excluded | Disabled compatibility stubs, source policy and regression checks | PASS — automated/source checks |
| Temporal wait | Explicit `NOT_REQUIRED_BY_POLICY`; no one/two newly closed 5m candles required; preliminary-warning filtering regression passed | PASS — policy and regression |
| Prospective structural Entry Zone | Entry Zone states generated in 3-cycle live-data smoke; final gate only queues approved scenarios | PASS — generation observed; lifecycle not historically validated |
| Structural SL/TP and Net R/R | BANANAUSDT LONG passed simulated final gate at Net R/R 1.52838 | PARTIAL — historical reachability and realized execution costs unverified |
| Telegram signal-card content | Regression verifies planned entry, Entry Zone, structural trend/event, nearest support/resistance, TP2 Net R/R and LONG/SHORT display | PASS — formatting/regression only; no external delivery |
| Final actionable LONG/SHORT path | One BANANAUSDT LONG entered simulated queue in apply smoke | PARTIAL — no external Telegram message sent |
| Entry Zone proximity notices suppressed | Telegram regression coverage and current output policy | PASS — automated/source checks |
| Manual execution only | 0 exchange orders in dry-run; source safety tests passed | PASS — dry-run safety invariant |
| GitHub ↔ Codespaces synchronization | Exact same HEAD; MISSING=0; DIFFERENT=0; tracked worktree clean | PASS — current exact-head audit |
| Local-only workspace extras | 11 extras preserved; unnamed 2.47 MB file classified as UTF-8 Telegram identity-verification text; runner template retained | PARTIAL — owner review before deleting local artifacts |
| Historical no-lookahead replay with fees/spread/slippage/funding | No completed replay/backtest run verified | NOT DONE |
| Independent forecast calibration / holdout performance | No valid holdout metrics available | NOT DONE |
| External Telegram delivery | Configuration preflight passed; no external message sent | NOT DONE |
| Long-duration 24/7 forward paper reliability | No qualifying duration test completed | NOT DONE |

## Exact-head repository audit

- Codespaces apply: `53190608044` (attempt 3) — SUCCESS.
- Codespaces sync-finalize: `53190928297` — SUCCESS.
- Full Codespaces audit: `53190955277` — SUCCESS.
- Position-risk/reversal regression: `53190608058` — SUCCESS.
- Verified trading-code baseline: `bbd07c6eff69bdef4e171477908ec4aaa1b32fa2`.
- 99 safe workspace files inventoried; MISSING=0; DIFFERENT=0; source hash comparison passed; tracked worktree clean. Eleven local runtime/data/config/runner-template extras were preserved.
- All 9 required MD/TXT pairs byte-identical; 26 Markdown/TXT files valid non-empty UTF-8; 2 JSON and 2 JSONL files validated; FORMAT_DOC_ERRORS=[]. All 9 tracked workflow YAML files synchronized.
- Unnamed file `-`: 2,474,745 bytes; valid UTF-8 text; 24,614 lines; Telegram identity-verification marker; content not exposed; preserved.
- Python compileall and MAIN import passed.
- Regression totals: 83 passed, 1 skipped, 14 subtests; 94 passed; 134 passed, 9 skipped; 72 passed. Total: 383 passed, 10 skipped, 14 subtests.

## Live Bybit checks

- Apply smoke: 3 cycles × 10 reports = 30 reports; 11 symbols; 4 candidates; 1 final-approved BANANAUSDT LONG at Net R/R 1.52838; 1 simulated queue insertion.
- 0 safety violations, 0 exchange orders and 0 external Telegram messages.
- Temporal state `NOT_REQUIRED_BY_POLICY`; no two-candle wait. The completed cycles reused the same closed 5m timestamp; multi-snapshot stability was not measured.
- GitHub-hosted Bybit attempt returned HTTP 403 and produced zero reports; excluded from evidence. Codespaces run used real public Bybit data.

## Release blockers

1. Complete historical no-lookahead replay with taker fees, spread, slippage and funding; prevent future-candle leakage.
2. Run an independent out-of-sample holdout and report Win Rate, Profit Factor, Expectancy, maximum drawdown, TP/SL outcomes and sample sizes by symbol, side and regime. Do not claim calibrated probability before this exists.
3. Validate Entry Zone freshness/consumption, structural SL invalidation, TP reachability, scenario expiry and execution-delay sensitivity on historical and forward paper data.
4. Verify real Telegram delivery in a controlled test, separately from simulated queue tests.
5. Run longer-duration 24/7 forward paper monitoring and reconcile logs, duplicate suppression, restarts and state recovery.

Do not weaken the existing quality, structural, Data Validation, freshness, cost or Net R/R gates merely to increase signal frequency. Automated test success is not production certification, profitability proof or authorization for real-money trading.


## Follow-up live Bybit validation — 01.01.2027

- Fresh Codespaces dry-run `53191026039` completed successfully: 3 cycles, 30 reports, 11 distinct symbols, 5 preliminary signal candidates, 0 final-approved signals and 0 Telegram queue entries.
- The final gate rejected all five candidates. Examples include SOXLUSDT/STRKUSDT scenarios whose TP1 path was already consumed; no stale scenario was queued.
- Zero safety violations, zero exchange orders and zero external Telegram messages.
- Temporal state for directional candidates was `NOT_REQUIRED_BY_POLICY`; the same closed 5m candle timestamp was reused across cycles. This is not a multi-snapshot stability test and does not imply a mandatory temporal wait.
