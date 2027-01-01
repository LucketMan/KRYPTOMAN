# KRYPTOMAN — CURRENT SPEC COMPLIANCE MATRIX
Date: 01.01.2027
Authoritative policy: MASTER_TRADING_SPEC.md / MASTER_TRADING_SPEC.txt
Historical verified trading-code baseline (before stale Entry Zone reforecast fix): `bbd07c6eff69bdef4e171477908ec4aaa1b32fa2`
Latest Python source commit containing the reforecast fix: `9e923f7a890b5507fbe22235ed71a0bde82b39ae` (regression test commit: `20266363dcefc0b78714c8e5b0fea8c5201fe538`)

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
| Structural SL/TP and Net R/R | Current-code dry-runs produced no final-approved scenario; structural/cost gates covered by tests | PARTIAL — historical reachability and realized execution costs unverified |
| Telegram signal-card content | Regression verifies planned entry, Entry Zone, structural trend/event, nearest support/resistance, TP2 Net R/R and LONG/SHORT display | PASS — formatting/regression only; no external delivery |
| Final actionable LONG/SHORT path | Latest dedicated dry-run produced 0 final approvals and 0 queue entries | PARTIAL — no external Telegram message sent |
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

- Apply smoke `53191562963` on docs-only HEAD `66b2b8e`: 3 cycles, 30 reports, 10 symbols, 9 directional candidates, 3 preliminary candidates, 0 final approvals, 9 prospective zones, 0 queue entries, 0 violations and 0 exchange orders.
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


## Latest exact-head validation — 01.01.2027

- Documentation/workflow HEAD: `66b2b8e379c24094c7addb9d8320e3c6a5917d91`; trading-Python source baseline: `bbd07c6eff69bdef4e171477908ec4aaa1b32fa2` (no Python logic changes after this baseline).
- Codespaces apply `53191562963`, sync-finalize `53192035481`, full Codespaces audit `53192061881`, and position-risk regression `53191563076`: SUCCESS.
- Full audit: 99 safe workspace files; exact GitHub/Codespaces HEAD match; MISSING=0; DIFFERENT=0; tracked worktree clean; 11 local-only runtime/data/config extras preserved. The unnamed 2.47 MB UTF-8 file `-` (24,614 lines) begins with a Telegram identity-verification marker and remains preserved for owner review.
- All 9 required MD/TXT pairs byte-identical; 26 Markdown/TXT files valid non-empty UTF-8; 2 JSON and 2 JSONL files valid; FORMAT_DOC_ERRORS=[]. Python compileall and MAIN import passed.
- Regression groups: 83 passed / 1 skipped / 14 subtests; 94 passed; 134 passed / 9 skipped; 72 passed. Total: 383 passed, 10 skipped, 14 subtests.
- Latest dedicated public Bybit validation `53192148789`: SUCCESS; 3 cycles, 28 reports, 10 symbols, 8 directional candidates, 3 preliminary candidates, 0 final approvals, 8 prospective Entry Zones, 0 Telegram queue entries, 0 safety violations and 0 exchange orders. Two distinct closed 5m timestamps were observed across the cycles; temporal state was `NOT_REQUIRED_BY_POLICY`, so this did not test a temporal confirmation requirement.
- The apply smoke `53191562963` separately produced 30 reports and 0 final approvals; Telegram transport and exchange execution were disabled. No external message or order was sent.
- Earlier pre-fix snapshot `53189465443` on prior code/document revision `544ca624` did queue one simulated BANANAUSDT LONG at Net R/R 1.52838. This is historical evidence only and must not be attributed to the current `bbd07c6` source baseline.
- Hosted Bybit workflow `53190608101` returned HTTP 403 and produced no market evidence; no mock data was substituted. Codespaces public-data runs succeeded.
- Remaining blockers: historical no-lookahead replay with fees/spread/slippage/funding; independent holdout metrics and forecast calibration; Entry Zone/SL/TP lifecycle and execution-delay validation; real Telegram delivery; long-duration 24/7 paper reliability; owner review of the preserved local Telegram log.
- This audit is not profitability certification or real-money launch approval.


## Repository re-audit addendum — 01.01.2027

- Repository HEAD when this addendum was first written: `ec432475a8116fe929f780679e132ec3bc2fdc08`. The matrix-only follow-up commit is `fc704869cc22b402ec7230679b4abb2eb32b616a`; it does not change Python code.
- Current `main.py` blob SHA: `591816f96a564b83e0e681ea84c361aba528a158`; `test_signal_safety_regressions.py` blob SHA: `a79fe50149268c48fdfc4ca0d0fa5683b465e151`. The current main.py includes the bounded stale Entry Zone reforecast change; this must not be confused with the older `bbd07c6` baseline referenced in historical sections above.
- Repository tree enumeration: 84 tracked files; recursive tree was not truncated. All 9 tracked Markdown/TXT pairs have identical Git blob SHAs. README.md/.txt and SCALPING_IMPLEMENTATION_AUDIT.md/.txt also have identical SHAs after their latest updates.
- Latest regression workflow `53192964130`: SUCCESS (position-risk/reversal regression workflow). The dedicated regression run `53192765978` on code HEAD `20266363dcefc0b78714c8e5b0fea8c5201fe538` reported compile and undefined-name checks successful, 325 tests passed / 10 skipped, plus 72 tests passed.
- Exact-head Codespaces apply run `53192964068`: CANCELLED before a job was created. Therefore this audit cannot certify that live `/workspaces/KRYPTOMAN` matches the current GitHub HEAD. Prior exact-head Codespaces results apply only to their recorded older commits.
- Hosted fresh Bybit validation `53192759918`: FAILED because both official public REST endpoints returned HTTP 403 in all 3 cycles; 0 reports were processed. No market conclusions can be drawn from that run.
- Telegram delivery and Supabase live write-path remain unverified on this latest revision. No external Telegram message or exchange order was sent.
- Release decision remains NOT READY. The current repository's tracked documentation mirrors are SHA-identical, but the live Codespace exact-head sync, real Bybit reachability from the target runner, Telegram/Supabase connectivity, historical no-lookahead replay, independent holdout metrics, and long-duration paper reliability still require evidence.
