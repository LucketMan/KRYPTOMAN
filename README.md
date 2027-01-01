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
- Telegram sends final actionable LONG/SHORT cards only. No BIAS, WATCH, DEVELOPING, ENTRY_APPROACH, proximity or zone-arrival notices. The card displays planned entry price, Entry Zone, structural levels, SL, TP1-TP3 and Net R/R.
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

GitHub `main` and live Codespaces are synchronized and audited on exact HEAD `52c8635c42b2221f7176a12fdaff1285b5afc8d9`.

- Codespaces apply `53188850570`: SUCCESS; sync-finalize `53189061534`: SUCCESS; full Codespaces audit `53189090650`: SUCCESS.
- Position-risk/reversal regression `53188850544`: SUCCESS.
- Inventory: 99 safe workspace files; MISSING=0; DIFFERENT=0; source hashes matched; tracked worktree clean. Eleven local-only runtime/data/config/runner files were preserved. One unnamed 2.47 MB file named `-` remains to be classified before claiming the workspace has no unnecessary extras.
- Documentation/format checks: all 9 required MD/TXT pairs byte-identical; 26 Markdown/TXT files valid non-empty UTF-8; 2 JSON and 2 JSONL files valid; FORMAT_DOC_ERRORS=[].
- Python compileall and MAIN import passed. Regression groups: 83 passed/1 skipped/14 subtests; 93 passed; 134 passed/9 skipped; 72 passed. Total: 382 passed, 10 skipped, 14 subtests.
- Read-only Telegram configuration preflight and Supabase PostgreSQL connection check passed; no external Telegram message or database write was performed.

## Fresh Bybit dry-run — exact HEAD `52c8635c42b2221f7176a12fdaff1285b5afc8d9`

The Codespaces apply workflow `53188850570` completed its public Bybit dry-run with:

- 3 scan cycles, 30 reports, 11 distinct symbols.
- 3 directional candidates; 0 signal candidates; 0 final-approved scenarios.
- 3 prospective structural Entry Zones; 0 simulated Telegram queue entries.
- 0 safety violations; 0 exchange orders; 0 external Telegram messages.
- All cycles reused the same closed 5m candle timestamp. Temporal observations=0 and required observations=0; independent multi-snapshot confirmation was not tested.
- The run confirms live public-data ingestion and pipeline safety invariants, not a delivered signal, forecast accuracy or profitability.

## Outstanding release blockers

1. Historical no-lookahead replay with fees, spread, slippage and funding.
2. Independent out-of-sample forecast calibration and per-symbol/per-direction statistics: Win Rate, Profit Factor, Expectancy, drawdown and TP/SL outcomes.
3. Entry Zone lifecycle, stale/consumed target handling, structural SL invalidation, TP reachability and execution-cost sensitivity on historical and forward paper data.
4. Controlled end-to-end Telegram delivery verification.
5. Longer-duration 24/7 paper monitoring and reliability testing.
6. Classification of the unnamed 2.47 MB local file `-` before removing or retaining it as a confirmed project artifact.

Passing tests and a live-data dry-run do not certify profitability or guarantee future signals. This checkpoint is not production/real-money launch approval.
