# KRYPTOMAN — CURRENT SPEC COMPLIANCE
Date: 01.01.2027
Authoritative policy: MASTER_TRADING_SPEC.md and MASTER_TRADING_SPEC.txt

## Current timeframe policy
- Directional scenario: weighted 1h/15m evidence, with 15m as the scenario anchor.
- 30m: liquidity/levels and genuine structural-conflict checks, not a directional vote.
- 5m: required execution/Entry Zone/SL/TP frame; it contributes to the five-family quality gate together with 15m, but is not a directional vote. The 30m frame is checked separately for liquidity/levels and structural conflict.
- Context only: 4h and 2h. They can enrich qualitative confidence/structure context but cannot gate direction, Entry Zone, approval or Telegram release by absence, neutrality or direction-only disagreement.
- 1m and 2m are fully excluded from active trading logic: direction, forecast, Entry Zone/candidate/confluence/width, entry reference, SL/TP, risk, quality/MTF, approval, final gate, invalidation, state, queue, dedupe, Telegram or position monitoring. Legacy helpers are inert compatibility only; no active path may consume minute data.

## Current signal/Entry Zone policy
MAIN is the single decision engine. It builds a prospective structural Entry Zone from validated main-frame support/resistance and confirmed 5m+ swings before price reaches the zone. Touch, retest, reaction, recovery, minute candle close or separate entry-confirmation state is not a release condition. The scenario still must pass existing Data Validation, quality/technical-family, MTF, structural-conflict, freshness, SL/TP, cost and Net R/R gates. Do not loosen gates or invent targets to increase signal count.

Telegram releases final actionable LONG/SHORT cards with instrument, direction, Entry Zone/entry reference, SL, TP1/2/3 and structural rationale. No separate ENTRY_APPROACH/proximity/zone-arrival notice is sent; Entry Zone lifecycle tracking is internal and cannot gate or delay a final signal. No NO TRADE, WATCH, DEVELOPING, EARLY MOVEMENT or minute diagnostics. Manual trading only; no exchange order execution, wallet/private-account access, leverage or sizing.

## Latest verification — 01.01.2027

- Current source revision: `47711794b614b3e7aaf450021908fdb59b8d65d5`. The MTF policy now separates 1h/15m directional scoring from 30m structure/liquidity and 5m execution. Final same-SHA Codespaces audit is pending; historical run IDs below refer to older commits.
- Active Python source correction: 34954be38ed5b2fc4ca425eb18aca86deb2535c9. Alternate validated structural Entry Zone candidates are retried after stale/consumed TP1 path or opposing structural obstacle; each candidate must pass the unchanged final market gate.
- Dedicated reforecast regression is present in test commit e184aff753a893b3ea3dac240d59af379dcbf1bc.
- Latest exact-head Codespaces audit: run 53162569896 on c8f68bc1ea4e6b6987baddd5ff0345deef7cada0. GitHub and live Codespaces HEAD match; MISSING=0; DIFFERENT=0; tracked worktree clean; 11 local extras preserved.
- Documentation validation: 9 tracked MD/TXT pairs byte-identical; 26 Markdown/TXT files non-empty UTF-8; both local Entry Zone MD/TXT pairs checked and synchronized.
- Regression groups: 83 passed/1 skipped/14 subtests, 91 passed, 136 passed/9 skipped, correction-entry/Telegram 66 passed (376 passed, 10 skipped, 14 subtests). MAIN/core compile and import passed.
- Read-only live preflight: Telegram identity/destination PASS; Supabase connection and required schema/read permissions PASS.
- Fresh public Bybit dry-run run 53162569945: 3 cycles, 30 reports, 11 symbols, 12 directional candidates, 12 prospective structural Entry Zones, 0 final-approved signals, 0 Telegram queue entries, 0 safety violations, 0 exchange orders. Telegram simulated; no external message sent.

## Outstanding production blockers
- Historical no-lookahead replay with fees, slippage and funding has not been completed.
- Forecast probability and time horizon are not statistically calibrated.
- Actual Telegram delivery, longer multi-cycle scenario lifecycle/reforecasting, historical profitability and 24/7 reliability remain unverified. A single alternate-candidate reforecast regression is covered, but live successful reforecast was not demonstrated.
- No profitability or accuracy guarantee is justified. Do not loosen filters to force more signals.

## Forecast limitation
The forecast is deterministic structural inference, not a statistically calibrated probability model. Do not claim a proven hit rate, guaranteed zone touch or profitability.

## Release gate
A successful Codespaces apply or offline test is not a production certificate. The final current-SHA full repository audit, no-lookahead historical replay, and real Telegram end-to-end delivery remain required. Do not start real-money trading before those checks.

## Final verification snapshot — 01.01.2027

- Exact GitHub/Codespaces HEAD: `622369228d7c20cf941e763e713125ffcaf53cff`; live Codespaces HEAD matched exactly.
- Full Codespaces repository audit: run `53169287346` — success. 98 safe files inventoried; MISSING=0; DIFFERENT=0; tracked worktree clean; 11 local runtime/data/config extras preserved. All 9 tracked MD/TXT pairs byte-identical; 26 Markdown/TXT files valid, non-empty UTF-8.
- Codespaces apply: run `53169048562` — success. Compile/import, offline regressions, correction-entry/auxiliary tests and three-cycle public Bybit pipeline invariants passed. Codespaces Git sync finalize: run `53169261600` — success. Position risk/reversal regression: run `53169048501` — success (71 passed).
- Regression groups in the full audit: 83 passed/1 skipped/14 subtests; 90 passed; 136 passed/9 skipped; correction-entry/Telegram 66 passed. Audit summary: 375 passed, 10 skipped, 14 subtests.
- Fresh public Bybit dry-run: run `53169287269` — success; 3 cycles, 10 symbols, 30 reports. 4 directional candidates and 3 preliminary signal approvals were observed, but 0 passed the final pipeline gate. No Telegram messages or exchange orders were sent; both were disabled in dry-run.
- Active MTF roles: weighted direction from 1h/15m with 15m scenario anchor; 30m liquidity/levels and structural-conflict checks; 5m execution/Entry Zone/SL/TP and five-family quality evidence. 30m/5m are not directional votes; 4h/2h are optional context; 1m/2m are excluded.
- Historical no-lookahead replay, forecast calibration, actual Telegram end-to-end delivery and long-duration 24/7 reliability remain unverified. This audit is not proof of profitability and is not production/real-money launch approval.

## Latest exact-head verification — 01.01.2027

Verified GitHub/Codespaces HEAD: `49b4bf2f20dc220c1d7e58a5d687e5cba1bdde49`. Sync-finalize workflow `53170849554` and full Codespaces audit `53170878672` passed against this exact HEAD. The audit inventoried 98 safe files, with MISSING=0, DIFFERENT=0, matching reference/live HEAD, and a clean tracked worktree. Eleven local runtime/data/config extras were preserved. All 9 required MD/TXT pairs matched; 26 Markdown/TXT files were valid non-empty UTF-8; JSON/JSONL validation and MAIN import/compile passed.

Regression groups: 83 passed, 1 skipped, 14 subtests; 91 passed; 136 passed, 9 skipped; 72 passed. Total: 382 passed, 10 skipped, 14 subtests.

Fresh Bybit dry-run `53170878566`: 3 cycles, 30 reports, 11 distinct symbols; 12 preliminary approvals, 0 final-approved scenarios, 0 Telegram queue entries. Telegram and exchange orders were disabled. `temporal_gate_verified=false`, with 0 temporal observations and 0 required observations. This validates pipeline invariants only; it does not prove a live signal, temporal confirmation, profitability, or long-duration reliability. Historical no-lookahead replay and forecast calibration remain unverified. This audit is not production/real-money launch approval.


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


## Current exact-head verification — 01.01.2027 (supersedes earlier status snapshots)

- Exact GitHub `main` and live Codespaces HEAD: `f2cf3277a539140ae4778a58b77584ccac8aa8d1`.
- Codespaces apply run `53187456905`: SUCCESS. Sync-finalize run `53187669405`: SUCCESS. Full Codespaces audit run `53187696808`: SUCCESS on the exact same HEAD. Position-risk/reversal regression run `53187456917`: SUCCESS.
- Workspace inventory: 99 safe files. Reference/live HEAD matched; MISSING=0; DIFFERENT=0; source-hash comparison PASS; tracked worktree CLEAN. Eleven local-only runtime/data/config/runner-template files were preserved intentionally.
- Documentation/format checks: all 9 required tracked MD/TXT pairs byte-identical; 26 Markdown/TXT files valid, non-empty UTF-8; 2 JSON and 2 JSONL files valid; FORMAT_DOC_ERRORS=[].
- Python compileall and MAIN import passed. Regression groups: 83 passed / 1 skipped / 14 subtests; 93 passed; 134 passed / 9 skipped; 72 passed. Total: 382 passed, 10 skipped, 14 subtests.
- Read-only Telegram configuration preflight passed (bot token/chat configured; polling enabled). Supabase read-only check established the PostgreSQL connection. No secrets were printed and no database data was changed.
- Fresh public Bybit dry-run `53187744756`: SUCCESS; 3 cycles, 30 reports, 11 distinct symbols, 8 directional/signal candidates and 8 prospective structural Entry Zone instances. One BANANAUSDT LONG passed the final gate and entered the simulated Telegram queue; the earlier same-symbol candidate was rejected as late after TP1 path consumption. Seven other candidate instances were rejected by the final gate. Zero external Telegram messages, zero exchange orders and zero safety violations.
- The three scans reused the same closed 5m candle timestamp; temporal observations=0, required observations=0 and `temporal_gate_verified=false`. This run does not demonstrate multi-snapshot temporal confirmation or profitability.
- Outstanding: historical no-lookahead replay with fees/spread/slippage/funding; independent holdout statistics and forecast calibration; Entry Zone/SL/TP lifecycle and execution-delay validation; controlled real Telegram delivery; long-duration 24/7 paper reliability.
- This technical audit is not profitability certification and does not authorize real-money trading.


## Latest verified trading-code baseline — 01.01.2027

- Verified trading-code HEAD: `bbd07c6eff69bdef4e171477908ec4aaa1b32fa2`. This follow-on documentation snapshot does not change runtime or trading-decision logic.
- Codespaces apply run `53190608044` (attempt 3): SUCCESS. Sync-finalize run `53190928297`: SUCCESS. Full Codespaces audit run `53190955277`: SUCCESS on exact HEAD `bbd07c6eff69bdef4e171477908ec4aaa1b32fa2`. Position-risk/reversal regression run `53190608058`: SUCCESS.
- Workspace inventory: 99 safe files. Reference/live HEAD matched; MISSING=0; DIFFERENT=0; source-hash comparison PASS; tracked worktree CLEAN. Eleven local-only runtime/data/config/runner-template files were preserved intentionally.
- The unnamed local file `-` was classified without exposing its contents: 2,474,745 bytes, valid UTF-8 text, 24,614 lines, not JSON/SQLite/ZIP/GZIP/PNG/PDF; its prefix identifies a Telegram identity-verification text artifact. It was preserved for owner review, not deleted. `run-helper.sh.template` is byte-identical to the active helper and was preserved as a local runner template; empty lock files are runtime coordination files.
- Documentation/format checks: 26 Markdown/TXT files valid, non-empty UTF-8; all 9 required tracked MD/TXT pairs byte-identical; 2 JSON and 2 JSONL files valid; FORMAT_DOC_ERRORS=[]. Two local Entry Zone MD/TXT pairs passed their dedicated content checks. All 9 tracked workflow YAML files were synchronized; core workflows were exercised, scheduled/manual maintenance workflows were not triggered.
- Python compileall and MAIN import passed. Regression groups: 83 passed / 1 skipped / 14 subtests; 94 passed; 134 passed / 9 skipped; 72 passed. Total: 383 passed, 10 skipped, 14 subtests.
- Read-only Telegram configuration preflight passed (chat ID present; polling enabled). Supabase read-only check established the PostgreSQL connection. No secrets were printed and no database data was changed.
- Codespaces apply smoke `53191562963` on documentation-only HEAD `66b2b8e`: 3 cycles, 30 reports, 10 symbols, 9 directional candidates, 3 preliminary signal candidates, 0 final approvals, 9 prospective Entry Zones, 0 simulated queue entries, 0 safety violations and 0 exchange orders. No external Telegram message was sent; the trading-Python baseline remains `bbd07c6`.
- The temporal state is now explicitly `NOT_REQUIRED_BY_POLICY` for directional candidates: the active policy does not wait for one/two newly closed 5m candles. The warning filter regression covers this state. All three scans reused the same closed 5m candle timestamp; multi-snapshot stability was not measured.
- A separate GitHub-hosted Bybit attempt returned HTTP 403 from primary and official fallback endpoints and produced zero reports. It is excluded from market evidence; the successful Codespaces smoke used live public Bybit data, not synthetic substitutes.
- Outstanding: historical no-lookahead replay with fees/spread/slippage/funding; independent holdout statistics and forecast calibration; Entry Zone/SL/TP lifecycle and execution-delay validation; controlled real Telegram delivery; long-duration 24/7 paper reliability.
- This technical audit is not profitability certification and does not authorize real-money trading.


## Follow-up live Bybit validation — 01.01.2027

- Fresh Codespaces dry-run `53191026039` completed successfully: 3 cycles, 30 reports, 11 distinct symbols, 5 preliminary signal candidates, 0 final-approved signals and 0 Telegram queue entries.
- The final gate rejected all five candidates. Examples include SOXLUSDT/STRKUSDT scenarios whose TP1 path was already consumed; no stale scenario was queued.
- Zero safety violations, zero exchange orders and zero external Telegram messages.
- Temporal state for directional candidates was `NOT_REQUIRED_BY_POLICY`; the same closed 5m candle timestamp was reused across cycles. This is not a multi-snapshot stability test and does not imply a mandatory temporal wait.


## Latest exact-head validation — 01.01.2027

- Documentation/workflow HEAD: `66b2b8e379c24094c7addb9d8320e3c6a5917d91`; trading-Python source baseline: `bbd07c6eff69bdef4e171477908ec4aaa1b32fa2` (no Python logic changes after this baseline).
- Codespaces apply `53191562963`, sync-finalize `53192035481`, full Codespaces audit `53192061881`, and position-risk regression `53191563076`: SUCCESS.
- Full audit: 99 safe workspace files; exact GitHub/Codespaces HEAD match; MISSING=0; DIFFERENT=0; tracked worktree clean; 11 local-only runtime/data/config extras preserved. The unnamed 2.47 MB UTF-8 file `-` (24,614 lines) begins with a Telegram identity-verification marker and remains preserved for owner review.
- All 9 required MD/TXT pairs byte-identical; 26 Markdown/TXT files valid non-empty UTF-8; 2 JSON and 2 JSONL files valid; FORMAT_DOC_ERRORS=[]. Python compileall and MAIN import passed.
- Regression groups: 83 passed / 1 skipped / 14 subtests; 94 passed; 134 passed / 9 skipped; 72 passed. Total: 383 passed, 10 skipped, 14 subtests.
- Latest dedicated public Bybit validation `53192148789`: SUCCESS; 3 cycles, 28 reports, 10 symbols, 8 directional candidates, 3 preliminary candidates, 0 final approvals, 8 prospective Entry Zones, 0 Telegram queue entries, 0 safety violations and 0 exchange orders. Two distinct closed 5m timestamps were observed across the cycles; temporal state was `NOT_REQUIRED_BY_POLICY`, so this did not test a temporal confirmation requirement.
- The apply smoke `53191562963` separately produced 30 reports and 0 final approvals; Telegram transport and exchange execution were disabled. No external message or order was sent.
- Earlier pre-fix snapshot `53189465443` on prior code/document revision `544ca624` did queue one simulated BANANAUSDT LONG at Net R/R 1.52838. This is historical evidence only and must not be attributed to the current `bbd07c6` source baseline.
- Hosted Bybit workflow `53190608101` returned HTTP 403 and produced no market evidence; no mock data was substituted. Codespaces public-data runs succeeded.
- Remaining blockers: historical no-lookahead replay with fees/spread/slippage/funding; independent holdout metrics and forecast calibration; Entry Zone/SL/TP lifecycle and execution-delay validation; real Telegram delivery; long-duration 24/7 paper reliability; owner review of the preserved local Telegram log.
- This audit is not profitability certification or real-money launch approval.
