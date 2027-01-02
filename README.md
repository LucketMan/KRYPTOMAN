# KRYPTOMAN AI

Deterministic Python market-analysis assistant for Bybit USDT Perpetual scalping. It produces manually actionable LONG/SHORT scenarios; the operator decides whether to open a trade.

## Active trading policy

- Direction: weighted 1h/15m evidence, with 15m as the mandatory scenario-structure anchor.
- 30m: liquidity, levels and genuine structural-conflict checks; not a directional vote.
- 5m: execution geometry, prospective Entry Zone and structural SL/TP; not a weighted directional vote. Its evidence is aggregated with 15m in the five-family 4-of-5 admission gate, so it can qualify or block a signal without independently choosing LONG/SHORT.
- 4h/2h: optional context only; direction-only disagreement does not automatically veto a qualified main-frame scenario.
- 1m/2m: completely excluded from active trading decisions.
- Entry Zones are structural and prospective. Price touching the zone or waiting for a retest is not a signal-release prerequisite.
- Preserve Data Validation, MTF, technical-family, structure, freshness, cost, SL/TP and Net R/R gates. Never invent levels or weaken filters to force signals.
- Execution gates: ticker age <= 5 seconds; spread <= 0.08%; TP2 Net R/R >= 1.5 after modeled costs.
- Telegram sends final actionable LONG/SHORT cards only. Cards include planned entry price, Entry Zone, structural trend/event and nearest support/resistance levels, SL, TP1-TP3, Net R/R and scenario rationale. No BIAS, WATCH, DEVELOPING, ENTRY_APPROACH, proximity or zone-arrival notices.
- Manual execution only. No exchange order execution, wallet/private-account access, leverage setting or automatic position sizing.

## Architecture

- `main.py`: sole scanner, MTF aggregation, prospective scenarios/Entry Zones, final gates, Telegram and user-confirmed position monitoring.
- `decisions.py`: deterministic five-family technical scoring.
- `fibonacci.py`: confirmed swing and Fibonacci structure.
- `impulse_forecast.py`: disabled legacy compatibility module; not an active signal or gate.
- `data_validator.py`, `models.py`, `adapter.py`: market-data and model contracts.
- `risk.py`, `emergency_risk.py`: read-only market and scenario risk validation.
- `telegram.py`: final signal and user-confirmed monitoring interface.

## Latest verified trading-code baseline — 01.01.2027

Trading-code HEAD `bbd07c6eff69bdef4e171477908ec4aaa1b32fa2`; this follow-on documentation snapshot does not change trading-decision logic.

- Codespaces apply `53190608044` (attempt 3): SUCCESS; sync-finalize `53190928297`: SUCCESS; full Codespaces audit `53190955277`: SUCCESS.
- Position-risk/reversal regression `53190608058`: SUCCESS.
- Inventory: 99 safe workspace files; MISSING=0; DIFFERENT=0; source hashes matched; tracked worktree clean. Eleven local runtime/data/config/runner-template extras were preserved intentionally.
- The unnamed local file `-` is a 2.47 MB UTF-8 text artifact (24,614 lines) with a Telegram identity-verification marker; contents were not exposed and the file was preserved for owner review. The local `run-helper.sh.template` is byte-identical to the active helper and remains as a runner template.
- Documentation/format checks: 26 Markdown/TXT files valid non-empty UTF-8; all 9 required MD/TXT pairs byte-identical; 2 JSON and 2 JSONL files valid; FORMAT_DOC_ERRORS=[]. All 9 tracked workflow YAML files were synchronized.
- Python compileall and MAIN import passed. Regression groups: 83 passed/1 skipped/14 subtests; 94 passed; 134 passed/9 skipped; 72 passed. Total: 383 passed, 10 skipped, 14 subtests.
- Read-only Telegram configuration preflight and Supabase PostgreSQL connection check passed; no external Telegram message or database write was performed.

## Fresh Bybit smoke

- Codespaces apply smoke `53191562963` on the documentation-only follow-up HEAD `66b2b8e`: 3 cycles, 30 reports, 10 symbols, 9 directional candidates, 3 preliminary signal candidates, 0 final-approved scenarios, 9 prospective Entry Zones and 0 simulated Telegram queue entries. Zero safety violations and zero exchange orders; no external message was sent. The trading-Python source baseline remains `bbd07c6`.
- 0 safety violations; 0 exchange orders; 0 external Telegram messages.
- The active temporal state is `NOT_REQUIRED_BY_POLICY`: the strategy does not wait for one/two new 5m candle closes. All three scans reused the same closed 5m timestamp, so multi-snapshot stability was not measured.
- A separate GitHub-hosted Bybit attempt returned HTTP 403 and produced zero reports; it was excluded from evidence. Codespaces smoke used live public Bybit data, not synthetic substitutes.

## Outstanding release blockers

1. Historical no-lookahead replay with fees, spread, slippage and funding.
2. Independent out-of-sample forecast calibration and per-symbol/per-direction statistics: Win Rate, Profit Factor, Expectancy, drawdown and TP/SL outcomes.
3. Entry Zone lifecycle, stale/consumed target handling, structural SL invalidation, TP reachability and execution-cost sensitivity on historical and forward paper data.
4. Controlled end-to-end Telegram delivery verification.
5. Longer-duration 24/7 paper monitoring and reliability testing.

Passing tests and a live-data dry-run do not certify profitability or guarantee future signals. This checkpoint is not production/real-money launch approval.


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


## Follow-up validation — 2027-01-01 (stale Entry Zone reforecast)

- Code baseline: `20266363dcefc0b78714c8e5b0fea8c5201fe538` (includes the stale Entry Zone reforecast fix from `9e923f7a890b5507fbe22235ed71a0bde82b39ae`). Reforecast now enumerates a bounded set of current validated structural candidate indexes instead of trusting potentially stale `scenario.entry_candidate_count`; every alternate still passes the existing final gate. No TP1-staleness, structural SL, fee/slippage/spread, or Net R/R filter was weakened.
- Regression workflow `53192765978` on the exact code baseline: SUCCESS. Core compilation and undefined-name checks passed; 325 tests passed with 10 skipped, plus 72 additional tests passed.
- Fresh hosted Bybit validation `53192759918`: FAILED to obtain market data. All 3 scan cycles were blocked by HTTP 403 from both official Bybit REST endpoints; 0 symbols/reports were processed. This is an environment/network access failure, not evidence about market conditions or signal quality.
- The Codespaces apply/sync/final audit workflows for this exact baseline were cancelled before producing jobs/results. Therefore exact Codespaces synchronization and a full repository audit after this code change are NOT VERIFIED. Do not treat the earlier audit of `66b2b8e379c24094c7addb9d8320e3c6a5917d91` as proof for this newer baseline.
- Telegram delivery and Supabase write-path were not tested on this exact baseline. No real Telegram message or exchange order was sent.
- Status: NOT RELEASE-READY. Required next checks are exact-head Codespaces apply/sync/full audit, fresh Bybit data validation from a network that can reach the official endpoints, and controlled Telegram/Supabase connectivity checks. Historical no-lookahead/holdout performance and 24/7 paper reliability remain unproven.
