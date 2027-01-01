# KRYPTOMAN AI

Deterministic Python market-analysis assistant for Bybit USDT Perpetual scalping. It produces manually actionable LONG/SHORT scenarios; the operator decides whether to open a trade.

## Active trading policy

- Direction: weighted 1h/15m evidence, with 15m as the mandatory scenario-structure anchor.
- 30m: liquidity, levels and genuine structural-conflict checks; not a directional vote.
- 5m: execution geometry, prospective Entry Zone, structural SL/TP and quality evidence; not a directional vote.
- 4h/2h: optional context only; disagreement alone is not an automatic veto.
- 1m/2m: completely excluded from active trading decisions.
- Entry Zones are structural and prospective. Price touching the zone or waiting for a retest is not a signal-release prerequisite.
- Preserve Data Validation, MTF, technical-family, structure, freshness, cost, SL/TP and Net R/R gates. Never invent levels or weaken filters to force signals.
- Execution gates: ticker age <= 5 seconds; spread <= 0.08%; TP2 Net R/R >= 1.5 after modeled costs.
- Telegram is for final actionable LONG/SHORT cards only. No BIAS, WATCH, DEVELOPING, ENTRY_APPROACH or zone-arrival notices.
- Manual execution only. No exchange order execution, wallet/private-account access, leverage setting or automatic position sizing.

## Architecture

- `main.py`: sole scanner, MTF aggregation, prospective scenarios/Entry Zones, final gates, Telegram and user-confirmed position monitoring.
- `decisions.py`: deterministic five-family technical scoring.
- `fibonacci.py`: confirmed swing and Fibonacci structure.
- `impulse_forecast.py`: disabled legacy compatibility module; not an active signal or gate.
- `data_validator.py`, `models.py`, `adapter.py`: market-data and model contracts.
- `risk.py`, `emergency_risk.py`: read-only market and scenario risk validation.
- `telegram.py`: final signal and user-confirmed monitoring interface.

## Latest exact-head verification — 01.01.2027

GitHub `main` and live Codespaces were synchronized and audited on exact HEAD `7fece3708006c86ea4460b021b299f07fa4645c2`.

- Codespaces apply: `53183563106` — SUCCESS.
- Sync finalize: `53183914731` — SUCCESS.
- Full Codespaces audit: `53183942285` — SUCCESS on the exact same HEAD.
- Inventory: 99 safe workspace files; MISSING=0; DIFFERENT=0; source hashes matched; tracked worktree clean. Eleven local runtime/data/config extras were preserved.
- Documentation/format checks: 9 tracked MD/TXT pairs byte-identical; 26 Markdown/TXT files valid non-empty UTF-8; 2 JSON and 2 JSONL files valid; FORMAT_DOC_ERRORS=[].
- Python compile and MAIN import passed. Regression groups: 83 passed/1 skipped/14 subtests; 93 passed; 134 passed/9 skipped; 72 passed. Total: 382 passed, 10 skipped, 14 subtests.
- Position-risk/reversal regression: `53183563111` — SUCCESS.

## Fresh Bybit dry-run — exact HEAD `451dd110ee925c0332cb77b902474d20f6fa7e0d`

Run `53184708447` completed successfully on the same strategy-code and documentation revision:

- 3 scan cycles, 30 reports, 11 distinct symbols, 4 directional/signal candidates.
- 4 passed the pipeline final-approval counter; 2 unique final scenarios were accepted by the simulated Telegram queue.
- BTCUSDT SHORT was accepted; BANANAUSDT LONG was rejected by the later final gate when TP1's path had already been consumed. This demonstrates a stale/late-entry rejection, not a successful trade.
- 4 structural Entry Zones were generated across the reports.
- 0 safety violations; 0 exchange orders; 0 external Telegram messages.
- All three scans used the same closed 5m candle timestamp. Temporal observations and required observations were both 0; `temporal_gate_verified=0`.
- Telegram delivery was simulated only. This validates current market-data pipeline behaviour and final-gate rejection/acceptance paths, not external delivery, historical accuracy, multi-snapshot reliability or profitability.

## Outstanding release blockers

1. Historical no-lookahead replay with fees, spread, slippage and funding.
2. Independent out-of-sample forecast calibration and per-symbol/per-direction statistics: Win Rate, Profit Factor, Expectancy, drawdown and TP/SL outcomes.
3. Entry Zone lifecycle, stale/consumed target handling, structural SL invalidation, TP reachability and execution-cost sensitivity on historical and forward paper data.
4. Controlled end-to-end Telegram delivery verification.
5. Longer-duration 24/7 paper monitoring and reliability testing.

Passing tests and a live-data dry-run do not certify profitability or guarantee future signals. This checkpoint is not production/real-money launch approval.
