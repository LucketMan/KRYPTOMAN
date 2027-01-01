# KRYPTOMAN AI

Deterministic Python market-analysis agent for Bybit USDT Perpetual. It produces manually actionable LONG/SHORT scenarios; it does not place exchange orders.

## Current trading policy
- Direction: weighted 1h/15m evidence, with 15m as the scenario anchor.
- 30m supplies liquidity/levels and genuine structural-conflict checks; it is not a directional vote.
- 5m supplies execution, Entry Zone and SL/TP geometry; it is not a directional vote.
- 4h/2h are optional context only and cannot independently veto a qualified main-frame scenario.
- 1m/2m are completely excluded from active trading logic, including direction, forecast, Entry Zone, SL/TP, risk, approval, invalidation, Telegram and position monitoring.
- MAIN is the single decision engine. It prospectively calculates structural Entry Zones from validated MTF support/resistance and confirmed 5m+ swings. Price touching the zone or a later retest is not required for signal release.
- Preserve Data Validation, MTF, technical-family, structural-conflict, freshness, cost, SL/TP and Net R/R gates. Reject invalid geometry; never invent levels or weaken filters to force signals.
- Telegram may send final actionable LONG/SHORT cards and a separate informational ENTRY_APPROACH notice for an already-approved scenario. The notice cannot gate or alter a signal.
- User manually opens and manages trades. No exchange order execution, wallet/private account access, leverage setting or position sizing.

## Architecture
- main.py: sole scanner, MTF aggregation, prospective scenario/Entry Zone, final gates, Telegram and position monitor.
- decisions.py: deterministic technical-family scoring.
- fibonacci.py: confirmed swing and Fibonacci structure.
- impulse_forecast.py: disabled legacy compatibility module; it does not create active signals or gates.
- data_validator.py, models.py, adapter.py: data/model contracts.
- risk.py, emergency_risk.py: risk validation.
- telegram.py: final signal and user-confirmed position interface.

## Latest verified source snapshot — 01.01.2027

Source SHA: `88da5a371c789e078dade77b258503ada06f3181`.
Codespaces apply run `53169654331` completed successfully on that exact source SHA.

- Python compile and offline regression suite: **310 passed, 10 skipped, 14 subtests passed**.
- Correction-entry and auxiliary tests: **71 passed**.
- Public Bybit dry-run: 3 cycles, 30 reports, 11 symbols; 14 directional candidates and 9 preliminary signal candidates; **0 final-approved scenarios** and **0 Telegram queue entries**.
- Telegram was simulated; no external Telegram message or exchange order was sent.
- Temporal gate was not tested: `temporal_gate_verified=false`, with 0 observations and 0 required observations.

This verifies technical checks and repeated-scan pipeline invariants for the source snapshot. It does not prove that the bot will produce a valid actionable signal, that Telegram delivery works end-to-end, or that the strategy is profitable.

## Current audit limitations

The exact-HEAD full repository audit for the subsequent documentation-only commit must complete after Codespaces apply and finalize-sync. Historical audit snapshots in older documents are archival and must not be read as verification of the latest HEAD. Historical no-lookahead replay with fees/slippage/funding, calibrated forecast probability/horizon, actual Telegram end-to-end delivery and long-duration 24/7 reliability remain unverified.

Three files in `tests/` — `test_impulse_forecast_fibonacci.py`, `test_impulse_forecast_lifecycle.py` and `test_mtf_entry_lifecycle.py` — were found to contain byte-identical copies of minute-exclusion tests. They have been replaced in commit `f8b659276e309bb386123e4bd8da27a0a03df461` with focused tests for Fibonacci input/ATR validation, disabled legacy forecast lifecycle, and prospective MTF Entry Zone readiness. The replacement tests still require a successful same-HEAD Codespaces run before their coverage is certified.

Do not claim production certification or launch real-money trading based on compile/tests/dry-run alone.
