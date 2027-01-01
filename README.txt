# KRYPTOMAN AI

Deterministic Python market-analysis agent for Bybit USDT Perpetual. It produces manually actionable LONG/SHORT scenarios; it does not place exchange orders.

## Current trading policy
- Direction: weighted 1h/15m evidence, with 15m as the scenario anchor.
- 30m supplies liquidity/levels and genuine structural-conflict checks; it is not a directional vote.
- 5m supplies execution, Entry Zone and SL/TP geometry; it is not a directional vote.
- 4h/2h are context only, not mandatory vetoes.
- 1m/2m are completely excluded from active trading logic, including direction, forecast, Entry Zone, SL/TP, risk, approval, invalidation, Telegram and position monitoring.
- MAIN is the single decision engine. It prospectively calculates structural Entry Zones from validated MTF support/resistance and confirmed 5m+ swings. Price touching the zone or a later retest is not required for signal release.
- Preserve Data Validation, MTF, technical-family, structural-conflict, freshness, cost, SL/TP and Net R/R gates. Reject invalid geometry; never invent levels or weaken filters to force signals.
- Scalp execution is fail-closed: live ticker age <= 5 seconds, live spread <= 0.08%, and final Net R/R charges taker fee + slippage + half-spread per side. The final Telegram gate independently requires the 15m structure anchor to be explicitly aligned.
- Telegram sends only final actionable LONG/SHORT cards. ENTRY_APPROACH/proximity/zone-arrival notices are disabled; Entry Zone lifecycle tracking remains internal.
- User manually opens and manages trades. No exchange order execution, wallet/private account access, leverage setting or position sizing.

## Architecture
- main.py: sole scanner, MTF aggregation, prospective scenario/Entry Zone, final gates, Telegram and position monitor.
- decisions.py: deterministic technical-family scoring.
- fibonacci.py: confirmed swing and Fibonacci structure.
- impulse_forecast.py: disabled legacy compatibility module; it does not create active signals or gates.
- data_validator.py, models.py, adapter.py: data/model contracts.
- risk.py, emergency_risk.py: risk validation.
- telegram.py: final signal and user-confirmed position interface.

## Latest exact-head repository and Codespaces audit — 01.01.2027

Verified source / Codespaces HEAD: `49b4bf2f20dc220c1d7e58a5d687e5cba1bdde49`.
Codespaces sync-finalize run `53170849554` and full repository audit run `53170878672` both completed successfully against this HEAD.

- 98 safe files inventoried; **MISSING=0**, **DIFFERENT=0**, reference and live HEAD identical; tracked worktree clean.
- 11 local runtime/data/config extras preserved, including SQLite, runtime state, JSONL logs, locks and local settings. No user data or secrets were removed.
- 9 required MD/TXT pairs byte-identical; 26 Markdown/TXT files valid, non-empty UTF-8. JSON: 2 valid files; JSONL: 2 valid files; no format/pair errors.
- MAIN import and compile passed; MASTER_TRADING_SPEC language-aware MD/TXT check passed.
- Regression groups: 83 passed / 1 skipped / 14 subtests; 91 passed; 136 passed / 9 skipped; 72 passed. Total: **382 passed, 10 skipped, 14 subtests**.

## Fresh Bybit dry-run — same source HEAD

Run `53170878566`: 3 scan cycles, 30 reports, 11 distinct symbols. There were 12 preliminary approvals but **0 final-approved scenarios**, **0 Telegram queue entries**, and no external Telegram messages or exchange orders (both disabled in dry-run). The final gate rejected candidates for stale/consumed TP1 paths, structural obstacles, and insufficient Net R/R.

`temporal_gate_verified=false`; temporal observations and required observations were both zero. This dry-run validates repeated-scan pipeline invariants only. It does not evaluate multi-scan temporal confirmation, prove an actionable live signal, or establish profitability.

## Remaining release limitations

Historical no-lookahead replay with fees/slippage/funding, forecast calibration, actual Telegram end-to-end delivery, temporal confirmation across real scan intervals and long-duration 24/7 reliability remain unverified. Automated tests and dry-run do not certify that every future signal is correct. Do not treat this audit as profitability proof or production/real-money launch approval.

The three previously duplicated tests were replaced with focused Fibonacci input/ATR, disabled legacy forecast lifecycle, and prospective MTF Entry Zone tests; all 72 tests in `tests/` passed in the exact-HEAD audit.
