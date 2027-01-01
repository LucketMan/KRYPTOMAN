# KRYPTOMAN AI

Deterministic Python market-analysis assistant for Bybit USDT Perpetual scalping. It creates manually actionable LONG/SHORT scenarios. The operator decides whether to place a trade.

## Active trading policy

- Directional evidence: weighted 1h and 15m; 15m is the mandatory scenario-structure anchor.
- 30m: liquidity, key levels and genuine structural-conflict checks; not a directional vote.
- 5m: execution geometry, prospective Entry Zone, structural SL/TP and quality evidence; not a directional vote.
- 4h/2h: optional context only; absence or direction-only disagreement is not an automatic veto.
- 1m/2m: completely excluded from active trading decisions, including direction, forecast, Entry Zone, SL/TP, risk, approval, invalidation, Telegram and position monitoring.
- MAIN is the single decision engine. It builds prospective structural Entry Zones from validated MTF support/resistance and confirmed 5m+ swings. Touching the zone or waiting for a retest is not required for signal release.
- Preserve Data Validation, MTF, technical-family, structure, freshness, cost, SL/TP and Net R/R gates. Reject invalid geometry; never invent levels or weaken filters to force signals.
- Scalp execution is fail-closed: ticker age <= 5 seconds; spread <= 0.08%; final Net R/R includes taker fee, slippage and half-spread per side. TP2 Net R/R must meet the configured minimum of 1.5.
- Telegram is for final actionable LONG/SHORT cards only. No BIAS, WATCH, DEVELOPING, ENTRY_APPROACH or zone-arrival notices.
- The user manually opens and manages trades. No exchange order execution, wallet/private-account access, leverage setting or automatic position sizing.

## Architecture

- `main.py`: sole scanner, MTF aggregation, prospective scenarios/Entry Zones, final gates, Telegram and user-confirmed position monitoring.
- `decisions.py`: deterministic five-family technical scoring.
- `fibonacci.py`: confirmed swing and Fibonacci structure.
- `impulse_forecast.py`: disabled legacy compatibility module; not an active signal or gate.
- `data_validator.py`, `models.py`, `adapter.py`: market-data and model contracts.
- `risk.py`, `emergency_risk.py`: read-only market and scenario risk validation.
- `telegram.py`: final signal and user-confirmed monitoring interface.

## Latest verified checkpoint — 01.01.2027

Verified strategy-code baseline: `f2f86b96c2b7044bf7a9521a71664a3a991c28df`. The documentation-only revision `da9368aeba220d67d53f565127a8b65aa602f9eb` was separately synchronized to Codespaces and passed the full same-HEAD audit (runs `53183196027` and `53183217119`); no Python strategy source changed between these checkpoints.

- Codespaces apply run `53182334567`: SUCCESS.
- Codespaces sync-finalize run `53182545903`: SUCCESS.
- Full Codespaces audit run `53182574242`: SUCCESS on the exact same HEAD.
- Audit inventory: 99 safe workspace files; MISSING=0; DIFFERENT=0; source hashes matched; tracked worktree clean. Eleven local runtime/data/config extras were preserved, not deleted.
- All 9 tracked MD/TXT pairs byte-identical; 26 Markdown/TXT files valid non-empty UTF-8; 2 JSON and 2 JSONL files valid; FORMAT_DOC_ERRORS=[].
- Python compile and MAIN import passed. Regression groups: 83 passed/1 skipped/14 subtests; 93 passed; 134 passed/9 skipped; 72 passed. Total: 382 passed, 10 skipped, 14 subtests.
- Fresh public Bybit dry-run `53182639938`: SUCCESS; 3 cycles, 29 reports, 11 symbols, 9 directional candidates, 3 signal candidates, 1 final-approved scenario and 1 simulated queue insertion. No external Telegram messages, no exchange orders and no safety violations.
- The dry-run had two distinct closed 5m timestamps, but temporal observations and required observations remained zero; `temporal_gate_verified=0`. It does not prove multi-scan temporal confirmation, forecast accuracy or profitability. The Telegram queue was simulated, not delivered externally.

## Not yet verified — release blockers

1. Historical no-lookahead replay with fees, spread, slippage and funding.
2. Independent out-of-sample forecast calibration and per-symbol/per-direction statistics: Win Rate, Profit Factor, Expectancy, drawdown and TP/SL outcomes.
3. Entry Zone lifecycle, structural SL invalidation, TP reachability and sensitivity to execution delay/costs on historical and forward paper data.
4. Controlled end-to-end Telegram delivery test.
5. Longer-duration 24/7 monitoring and reliability test.

Passing tests and a live-data dry-run do not certify profitability or guarantee future signals. Do not treat this checkpoint as production/real-money launch approval.
