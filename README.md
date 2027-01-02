# KRYPTOMAN AI

**Repository:** LucketMan/KRYPTOMAN  
**Branch:** main  
**Verified repository and live Codespaces HEAD:** `62a9c5703e9b554b46fc2c19fd2d8d8328b7f2ac`  
**Audit date:** 2027-01-02

## Purpose and safety boundary

Deterministic Python market-analysis assistant for Bybit USDT Perpetual scalping. It emits manually actionable LONG/SHORT scenarios only after configured data, structure, MTF, quality, cost and risk gates pass. The operator decides whether to open and manage a trade.

- No exchange order execution, wallet/private-account access, automatic leverage, automatic position sizing or automatic position close.
- Trading decisions remain Python-only. JavaScript is not part of the trading runtime.
- Telegram is intended for final actionable LONG/SHORT cards only; no BIAS, WATCH, DEVELOPING, proximity or zone-arrival alerts.
- Passing tests or a dry run is not evidence of profitability or production readiness.

## Active trading policy

- **1h:** primary trend, impulse and directional evidence.
- **15m:** directional evidence and mandatory scenario-structure anchor.
- **30m:** liquidity, key levels and genuine structural-conflict checks; not a weighted directional vote.
- **5m:** entry geometry, prospective Entry Zone and structural SL/TP refinement. It contributes evidence to the five-family 4-of-5 quality gate, but is not a weighted directional vote and cannot independently reverse LONG/SHORT.
- **4h/2h:** optional context only; absence, neutrality or direction-only disagreement cannot independently veto a qualified main-frame scenario.
- **1m/2m:** completely excluded from active trading logic.
- Entry Zones are structural and prospective. Touching the zone or waiting for a retest is not a signal-release prerequisite.
- Preserve Data Validation, MTF, technical-family, structural-conflict, freshness, cost, SL/TP and risk gates. Never invent levels or weaken filters to force signals.
- Execution gates include ticker age <= 5 seconds, spread <= 0.08%, and TP2 Net R/R >= 1.5 after modeled costs.

## Architecture

- `main.py`: sole scanner, MTF aggregation, prospective scenarios/Entry Zones, final gates, Telegram and user-confirmed position monitoring.
- `decisions.py`: deterministic five-family technical scoring.
- `fibonacci.py`: confirmed swing and Fibonacci structure.
- `impulse_forecast.py`: disabled legacy compatibility module; not an active signal or gate.
- `data_validator.py`, `models.py`, `adapter.py`: market-data and model contracts.
- `risk.py`, `emergency_risk.py`: read-only market and scenario risk validation.
- `telegram.py`: final signal and user-confirmed monitoring interface.

## Latest exact-head repository and Codespaces audit — 2027-01-02

- GitHub `main`, the audit reference checkout and live `/workspaces/KRYPTOMAN` matched HEAD `62a9c5703e9b554b46fc2c19fd2d8d8328b7f2ac`.
- Codespaces apply run `53287639378`, sync-finalize run `53287817019`, and full Codespaces audit run `53287838661`: SUCCESS on the exact same HEAD.
- Full audit inventory: 102 safe workspace files. Source hash comparison PASS; MISSING=0; DIFFERENT=0; tracked worktree CLEAN. Fourteen local-only runtime/data/config/log/runner-template files were preserved, not treated as tracked source.
- Documentation/format validation: 27 non-empty UTF-8 Markdown/TXT files; all 9 required MD/TXT pairs byte-identical; 2 JSON and 2 JSONL files valid; FORMAT_DOC_ERRORS=[].
- Python compileall and MAIN import passed.
- Regression groups: 84 passed / 1 skipped / 14 subtests; 94 passed; 134 passed / 9 skipped; 72 passed. Total: 384 passed, 10 skipped, 14 subtests.
- Telegram SQLite quick_check=ok. At audit time, no main.py process was running; polling lease was expired and send lease absent.
- Runtime state contained 50 user-confirmed OPEN records with monitoring disabled and no pending reversal scans. The guarded reconciliation step recorded all 50 as closed, with 0 OPEN records remaining. Exact exchange close time, exit price, realized PnL, fees and slippage were not supplied and were not invented. No exchange order or Telegram message was sent.

## Latest public Bybit dry-run — 2027-01-02

- Validation run `53287895416`: SUCCESS; 3 scan cycles, 29 reports across 10 symbols, 6 directional candidates, 3 preliminary signal candidates and 3 prospective structural Entry Zones.
- Final approved scenarios: 0. Simulated Telegram queue insertions: 0. External Telegram messages: 0. Exchange orders: 0. Safety violations: 0.
- Two distinct closed 5m timestamps were observed across cycles. Temporal confirmation is NOT_REQUIRED_BY_POLICY; this run is not a test of multi-snapshot temporal confirmation.
- The dry run verifies pipeline execution and structural zone creation, not a released live signal, forecast accuracy or profitability.

## Outstanding release blockers

1. Historical no-lookahead replay including fees, spread, slippage and funding.
2. Independent out-of-sample forecast calibration and per-symbol/per-direction performance statistics.
3. Entry Zone lifecycle, stale/consumed target handling, structural SL invalidation, TP reachability and execution-cost sensitivity on historical and forward paper data.
4. Controlled end-to-end Telegram delivery verification.
5. Longer-duration 24/7 paper monitoring and reliability testing.

**Status:** repository/code synchronization and automated audit passed on the exact HEAD above. This is not profitability certification and is not approval for real-money production trading.

## Documentation-only follow-up after exact-head audit — 2027-01-02

The latest completed full Codespaces audit was run on exact GitHub/live Codespaces HEAD `ac340057ead32ac9c3a46b4c0a5b4ec22c617b34` (workflow `53288622369`, SUCCESS). It confirmed 100 safe workspace files, MISSING=0, DIFFERENT=0, source hash comparison PASS and tracked worktree CLEAN; 12 local-only runtime/data/config/log/runner-template files were preserved. All 27 Markdown/TXT files were non-empty UTF-8, all 9 required MD/TXT pairs were byte-identical, 2 JSON and 2 JSONL files validated, and FORMAT_DOC_ERRORS=[]. Python compileall and MAIN import passed. Regression outputs: 84 passed / 1 skipped / 14 subtests; 94 passed; 134 passed / 9 skipped; 72 passed (384 passed, 10 skipped, 14 subtests).

This README mirror refresh is documentation-only; no Python trading source or trading policy was changed by it. The verified trading-code baseline remains the source present at audit HEAD `ac340057ead32ac9c3a46b4c0a5b4ec22c617b34`. The follow-up README commit is not itself covered by workflow `53288622369`; its exact-head Codespaces sync and audit must be allowed to complete before claiming that final documentation-only commit has also been re-audited.

## Exact-head audit note — 2027-01-02

The full audit on `ac340057ead32ac9c3a46b4c0a5b4ec22c617b34` passed (workflow `53288622369`). This later README mirror-only revision does not modify Python files, trading rules, dependencies or workflows. The verified Python/trading source baseline therefore remains unchanged from that successful audit. The README Markdown and TXT mirrors use identical content and Git blob SHA.
