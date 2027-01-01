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

GitHub `main` and live Codespaces were synchronized and audited on exact HEAD `fa51347ae02a309214fa1530381d4c7e712096c2`.

- Codespaces apply: `53185088894` — SUCCESS.
- Full Codespaces audit: `53185359588` — SUCCESS on the exact same HEAD.
- Inventory: 99 safe workspace files; MISSING=0; DIFFERENT=0; source hashes matched; tracked worktree clean. Eleven local runtime/data/config extras were preserved.
- Documentation/format checks: 9 tracked MD/TXT pairs byte-identical; 26 Markdown/TXT files valid non-empty UTF-8; 2 JSON and 2 JSONL files valid; FORMAT_DOC_ERRORS=[].
- Python compile and MAIN import passed. Regression groups: 83 passed/1 skipped/14 subtests; 93 passed; 134 passed/9 skipped; 72 passed. Total: 382 passed, 10 skipped, 14 subtests.
- Position-risk/reversal regression: `53185088940` — SUCCESS.

## Fresh Bybit dry-run — exact HEAD `fa51347ae02a309214fa1530381d4c7e712096c2`

Run `53185411888` completed successfully on the same HEAD:

- 3 scan cycles, 30 reports, 10 symbols and 6 directional candidates.
- 3 candidates passed the pipeline final-approval counter; one unique BTCUSDT SHORT scenario entered the simulated Telegram queue.
- A later STRKUSDT SHORT candidate was rejected because the TP1 path had already been consumed (late-entry protection).
- 6 prospective structural Entry Zones were observed.
- 0 safety violations; 0 exchange orders; 0 external Telegram messages.
- All three scans used the same closed 5m candle timestamp. Temporal observations=0, required observations=0; multi-snapshot temporal confirmation was not tested.
- Telegram delivery was simulated only. This validates pipeline invariants and one simulated queue path, not external delivery, historical accuracy, multi-snapshot reliability or profitability.

## Outstanding release blockers

1. Historical no-lookahead replay with fees, spread, slippage and funding.
2. Independent out-of-sample forecast calibration and per-symbol/per-direction statistics: Win Rate, Profit Factor, Expectancy, drawdown and TP/SL outcomes.
3. Entry Zone lifecycle, stale/consumed target handling, structural SL invalidation, TP reachability and execution-cost sensitivity on historical and forward paper data.
4. Controlled end-to-end Telegram delivery verification.
5. Longer-duration 24/7 paper monitoring and reliability testing.

Passing tests and a live-data dry-run do not certify profitability or guarantee future signals. This checkpoint is not production/real-money launch approval.
