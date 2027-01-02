# KRYPTOMAN AI

**Repository:** LucketMan/KRYPTOMAN  
**Branch:** main  
**Latest exact-head audit:** 2027-01-02  
**Verified GitHub/Codespaces HEAD:** `6637eb2d378dbbc196784418c722cbde5b8b6e4b`

## Purpose and operating boundary

Deterministic Python market-analysis assistant for Bybit USDT Perpetual scalping. It may send manually actionable LONG/SHORT scenarios only after the configured data, structure, MTF, quality, cost and risk gates pass. The operator decides whether to open and manage every trade.

- No exchange order execution, wallet/private-account access, automatic leverage, automatic position sizing or automatic position close.
- All trading decisions remain Python-only. JavaScript is not part of the trading runtime.
- Telegram is intended for final actionable LONG/SHORT cards only. No BIAS, WATCH, DEVELOPING, proximity or zone-arrival alerts.
- Never weaken quality or risk filters merely to force more signals.
- Passing automated tests or a dry run is not proof of profitability.

## Active trading policy

- **1h:** primary trend, impulse and directional evidence.
- **15m:** directional evidence and mandatory scenario-structure anchor.
- **30m:** liquidity, key levels and genuine structural-conflict checks; not a weighted directional vote.
- **5m:** entry geometry, prospective Entry Zone and structural SL/TP refinement. It contributes evidence to the five-family 4-of-5 quality gate, but is not a weighted directional vote and cannot independently reverse LONG/SHORT.
- **4h/2h:** optional context only; absence, neutrality or direction-only disagreement cannot independently veto a qualified main-frame scenario.
- **1m/2m:** completely excluded from active trading logic.
- Entry Zones are prospective structural levels. Touching the zone or waiting for a retest is not a signal-release prerequisite.
- Preserve Data Validation, MTF, technical-family, structural-conflict, freshness, cost, SL/TP and risk gates.
- Current configured execution constraints include ticker age <= 5 seconds, spread <= 0.08%, and TP2 Net R/R >= 1.5 after modeled costs.

## Main architecture

- `main.py`: sole scanner, MTF aggregation, prospective scenarios/Entry Zones, final gates, Telegram and user-confirmed position monitoring.
- `decisions.py`: deterministic five-family technical scoring.
- `fibonacci.py`: confirmed swing and Fibonacci structure.
- `impulse_forecast.py`: disabled legacy compatibility module; not an active signal or gate.
- `data_validator.py`, `models.py`, `adapter.py`: market-data and model contracts.
- `risk.py`, `emergency_risk.py`: read-only market and scenario risk validation.
- `telegram.py`: final signal and user-confirmed monitoring interface.

## Latest exact-head Codespaces audit

Full Codespaces audit workflow **53289160449** completed successfully on the exact GitHub and live Codespaces HEAD shown above.

- Reference HEAD = live Codespaces HEAD = `6637eb2d378dbbc196784418c722cbde5b8b6e4b`.
- 102 safe workspace files inventoried; source hash comparison passed; tracked worktree clean. The audit's missing/different-file checks passed.
- 27 non-empty UTF-8 Markdown/TXT files; all 9 required MD/TXT pairs byte-identical.
- 2 JSON files and 2 JSONL files parsed successfully; no document-format errors.
- Python compileall and MAIN import passed.
- Regression groups: 84 passed / 1 skipped / 14 subtests; 94 passed; 134 passed / 9 skipped; 72 passed. Total: **384 passed, 10 skipped, 14 subtests**.
- Runtime diagnostics at this audit: 0 user-confirmed OPEN positions, 0 pending reversals, no active Telegram send lease. The one-time position-reconciliation step was skipped because no eligible OPEN records remained.
- Local runtime/data/config/log files were preserved; no workspace reset or destructive cleanup of user data was performed.

## Latest public Bybit dry run

Fresh market validation workflow **53289223040** completed successfully on the same HEAD.

- 3 scan cycles, 30 symbol reports, 10 symbols, 7 directional candidates and 4 signal candidates.
- One candidate passed the pipeline final gate in cycle 2 (NEARUSDT SHORT, prospective structural Entry Zone 2.446–2.448). The run's aggregate `live_signal_verified` flag was false; do not describe this as a verified live Telegram signal.
- Telegram queueing was simulated: 1 simulated queue insertion; **0 external Telegram messages**.
- **0 exchange orders** and **0 safety violations**.
- The dry run verifies repeated-scan pipeline invariants and a final-gate candidate, not forecast accuracy, profitability or long-duration reliability.

## Remaining production validation

1. Historical no-lookahead replay including fees, spread, slippage and funding.
2. Independent out-of-sample forecast calibration and per-symbol/per-direction performance statistics.
3. Entry Zone lifecycle, stale/consumed target handling, structural SL invalidation, TP reachability and execution-cost sensitivity on historical and forward paper data.
4. Controlled end-to-end Telegram delivery verification.
5. Longer-duration 24/7 paper monitoring and reliability testing.

**Status:** exact-head repository/Codespaces synchronization, documentation/format validation, Python compile/import and regression tests passed. The bot is an alert-only/manual-trading system; do not treat these checks as profitability certification or evidence that Telegram delivery has been verified.
