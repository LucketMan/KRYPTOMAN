# KRYPTOMAN AI

Deterministic Python market-analysis assistant for Bybit USDT Perpetual scalping. It produces manually actionable LONG/SHORT scenarios; the operator decides whether to open a trade.

## Active trading policy

- Direction: weighted 1h/15m evidence, with 15m as the mandatory scenario-structure anchor.
- 30m: liquidity, levels and genuine structural-conflict checks; not a directional vote.
- 5m: execution geometry, prospective Entry Zone and structural SL/TP; not a directional vote. The five-family quality gate aggregates evidence from the primary 5m/15m pair.
- 4h/2h: optional context only; direction-only disagreement does not automatically veto a qualified main-frame scenario.
- 1m/2m: completely excluded from active trading decisions.
- Entry Zones are structural and prospective. Price touching the zone or waiting for a retest is not a signal-release prerequisite.
- Preserve Data Validation, MTF, technical-family, structure, freshness, cost, SL/TP and Net R/R gates. Never invent levels or weaken filters to force signals.
- Execution gates: ticker age <= 5 seconds; spread <= 0.08%; TP2 Net R/R >= 1.5 after modeled costs.
- Telegram sends final actionable LONG/SHORT cards only. No BIAS, WATCH, DEVELOPING, ENTRY_APPROACH, proximity or zone-arrival notices.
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

GitHub `main` and live Codespaces are synchronized and audited on exact HEAD `f2cf3277a539140ae4778a58b77584ccac8aa8d1`.

- Codespaces apply `53187456905`: SUCCESS; sync-finalize `53187669405`: SUCCESS; full Codespaces audit `53187696808`: SUCCESS.
- Position-risk/reversal regression `53187456917`: SUCCESS.
- Inventory: 99 safe workspace files; MISSING=0; DIFFERENT=0; source hashes matched; tracked worktree clean. Eleven local runtime/data/config/runner-template extras were preserved intentionally.
- Documentation/format checks: all 9 required MD/TXT pairs byte-identical; 26 Markdown/TXT files valid non-empty UTF-8; 2 JSON and 2 JSONL files valid; FORMAT_DOC_ERRORS=[].
- Python compileall and MAIN import passed. Regression groups: 83 passed/1 skipped/14 subtests; 93 passed; 134 passed/9 skipped; 72 passed. Total: 382 passed, 10 skipped, 14 subtests.
- Read-only Telegram configuration preflight and Supabase PostgreSQL connection check passed; no external Telegram message or database write was performed.

## Fresh Bybit dry-run — exact HEAD `f2cf3277a539140ae4778a58b77584ccac8aa8d1`

Run `53187744756` completed successfully:

- 3 scan cycles, 30 reports, 11 distinct symbols.
- 8 directional/signal candidates and 8 prospective structural Entry Zone instances.
- 1 BANANAUSDT LONG passed the final gate and entered the simulated Telegram queue. The earlier same-symbol candidate was rejected as late after TP1 path consumption; 7 other candidate instances were rejected by the final gate.
- 0 safety violations; 0 exchange orders; 0 external Telegram messages.
- All scans reused the same closed 5m candle timestamp. Temporal observations=0, required observations=0; multi-snapshot temporal confirmation was not tested.
- This demonstrates one simulated final-gate/queue path on live public data, not a delivered Telegram signal, a winning trade, forecast accuracy or profitability.

## Outstanding release blockers

1. Historical no-lookahead replay with fees, spread, slippage and funding.
2. Independent out-of-sample forecast calibration and per-symbol/per-direction statistics: Win Rate, Profit Factor, Expectancy, drawdown and TP/SL outcomes.
3. Entry Zone lifecycle, stale/consumed target handling, structural SL invalidation, TP reachability and execution-cost sensitivity on historical and forward paper data.
4. Controlled end-to-end Telegram delivery verification.
5. Longer-duration 24/7 paper monitoring and reliability testing.

Passing tests and a live-data dry-run do not certify profitability or guarantee future signals. This checkpoint is not production/real-money launch approval.
