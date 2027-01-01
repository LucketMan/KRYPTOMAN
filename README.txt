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


## Current verified repository / Codespaces checkpoint — 01.01.2027

This checkpoint supersedes all earlier status snapshots in this document. Exact verified GitHub main and live Codespaces HEAD at audit time: `9c144cbfb54e312d7bcceebca2e5a6d20b20fb80`.

- Codespaces sync-finalize workflow run `53180251272`: SUCCESS; live branch `main`, live HEAD exactly matches GitHub main.
- Full Codespaces repository audit run `53180282349`: SUCCESS on the same HEAD. Reference/live HEAD matched; source hash comparison passed; MISSING=0; DIFFERENT=0; tracked worktree clean.
- Audit inventory: 99 safe workspace files; 11 local-only runtime/data/config/runner-template extras were preserved rather than deleted. These include SQLite/runtime state, JSONL market/news logs and locks, local VS Code settings and runner templates. They are intentionally outside the tracked source tree.
- Documentation/format audit: all 9 required MD/TXT pairs byte-identical; 26 Markdown/TXT files valid, non-empty UTF-8; 2 JSON files and 2 JSONL files valid; FORMAT_DOC_ERRORS=[].
- Python compile and MAIN import passed. Regression groups: 83 passed / 1 skipped / 14 subtests; 93 passed; 134 passed / 9 skipped; 72 passed. Total: 382 passed, 10 skipped, 14 subtests.
- Telegram and Supabase read-only configuration preflight both exited 0. Codespaces focused safety regression group: 106 passed.
- Fresh public Bybit dry-run run `53180282401`: 3 scan cycles × 10 symbols = 30 reports; 14 directional candidates; 10 preliminary signal approvals; 14 structural Entry Zones observed; 0 final-approved signals; 0 Telegram queue entries; 0 exchange orders; 0 safety violations. Telegram delivery was simulated only; no external message was sent.
- Temporal confirmation was NOT verified: the three cycles reused the same closed 5m candle timestamp, temporal observations were 0, and `temporal_gate_verified=false`. Do not describe this as multi-cycle temporal validation.
- The dry-run proves pipeline invariants and successful market-data analysis only. It does not prove a correct live signal, forecast accuracy, win rate, profitability, real Telegram delivery or 24/7 reliability.

## Remaining release blockers

1. Complete historical no-lookahead replay with fees, spread, slippage and funding.
2. Calibrate forecast probability and horizon on a separate validation set; do not treat indicator dominance as success probability.
3. Verify true temporal confirmation across distinct closed-candle timestamps and normal scan intervals.
4. Diagnose why all 30 reports were rejected before final approval, including the 4-of-5 technical-family gate and final opposing-structure gate. Improve signal quality only through measured evidence; do not weaken safety gates to force signals.
5. Validate Entry Zone lifecycle, stale/consumed target handling, SL invalidation and TP reachability on historical and forward paper data.
6. Perform controlled end-to-end Telegram delivery verification and longer-duration 24/7 reliability testing.

No automated exchange execution, exchange orders or private account access were used. This checkpoint is not a profitability certification and does not authorize real-money trading.


## Latest post-documentation same-head verification — 01.01.2027

Verified code baseline and synchronized documentation HEAD: `e1d3c3e8ba0d59fa921b25123ba19fe5ad3dcbb7`.

- Codespaces sync-finalize run `53180963674`: SUCCESS; live branch `main`, exact HEAD synchronized.
- Full Codespaces repository audit run `53180993182`: SUCCESS on exact GitHub/Codespaces HEAD `e1d3c3e8ba0d59fa921b25123ba19fe5ad3dcbb7`.
- Source comparison: MISSING=0, DIFFERENT=0, source hash comparison PASS, tracked worktree CLEAN. Audit inventory: 99 safe workspace files; 11 local-only runtime/data/config/runner-template extras were preserved intentionally.
- All 9 required MD/TXT pairs byte-identical; 26 Markdown/TXT files valid, non-empty UTF-8; 2 JSON and 2 JSONL files valid; FORMAT_DOC_ERRORS=[].
- Python compile and MAIN import passed. Regression groups: 83 passed / 1 skipped / 14 subtests; 93 passed; 134 passed / 9 skipped; 72 passed. Total: 382 passed, 10 skipped, 14 subtests.
- Telegram and Supabase read-only configuration preflight: both exit 0. Post-sync focused safety smoke: 106 passed.
- Fresh public Bybit dry-run run `53180993161`: 3 scan cycles × 10 symbols = 30 reports; 16 directional candidates; 13 signal candidates; 3 final-approved cycle results representing one recurring HYPEUSDT LONG scenario; 1 simulated queue insertion; 0 external Telegram messages; 0 exchange orders; 0 safety violations.
- The same HYPEUSDT scenario repeated across all three cycles. The cycles used the same closed 5m candle timestamp; temporal observations remained 0 and `temporal_gate_verified=false`. This is not proof of multi-scan temporal confirmation. The strategy intentionally does not wait for two new 5m candles before creating a scalp scenario.
- This dry run validates the live-data pipeline and one simulated final-gate pass. It does not prove that the signal would win, that its SL/TP are statistically sound, or that Telegram delivery and long-duration reliability work in production.

## Outstanding work — do not treat as launch approval

1. Historical no-lookahead replay with fees, spread, slippage and funding.
2. Independent out-of-sample forecast calibration and per-symbol / per-direction performance statistics.
3. Review the repeated HYPEUSDT candidate and ensure duplicate suppression / signal lifecycle behaves correctly across actual scan intervals.
4. Validate Entry Zone freshness, SL structural invalidation, TP reachability and net execution costs using historical and forward paper results.
5. Controlled end-to-end Telegram delivery test and longer-duration 24/7 reliability test.

No exchange execution or private account access was used. This verification is not a profitability certification and does not authorize real-money trading.


Documentation sync note: the current README.md and README.txt are byte-identical. Their next Codespaces sync and full audit must be run against the resulting latest main HEAD; no Python strategy source is changed by this note.
