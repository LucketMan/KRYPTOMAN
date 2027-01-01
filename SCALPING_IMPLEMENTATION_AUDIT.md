# KRYPTOMAN AI — CURRENT IMPLEMENTATION AUDIT
Date: 20.12.2026
Branch: main
Authoritative policy: MASTER_TRADING_SPEC.md / .txt
Historical GitHub code/test snapshot at that checkpoint: 3605062ed54990a24275ab8c1dd41146e1befc3d

## Active timeframe policy
- Main working frames: 1h, 30m, 15m, 5m.
- Optional context only: 4h and 2h; no absent, neutral or direction-only opposing context is a hard veto.
- 1m/2m are fully excluded from active trade logic and cannot influence direction, forecast, Entry Zone, zone width, entry reference, SL/TP, risk, filters, confirmation, invalidation, scenario state, Telegram or position monitor. Disabled legacy helpers are compatibility-only.

## Defects corrected in the active code path
- Removed 1m swing/pullback and liquidity-sweep candidates from Entry Zone generation.
- Removed minute swing/liquidity as entry confluence and 1m ATR from zone width.
- Removed minute report, early-warning and counter-impulse context from unified scenario construction.
- Removed active 1m-to-2m candle aggregation.
- Disabled counter-impulse validation/depth, persisted minute-warning veto and separate minute impulse lifecycle.
- Removed runtime minute early-warning scan/queue path.
- Replaced entry wording that implied later 1m retest/recovery with prospective structural MTF Entry Zone.
- Disabled legacy entry-confirmation hook and corrected Telegram eligibility: approved prospective zone metadata is sufficient; no CONFIRMED retest state is required.
- Removed 4h/2h as required direction/approval/final-gate coverage; main direction and required coverage use 1h/30m/15m/5m.
- Senior-frame hard structural veto now only applies to the required main-frame 1h structure; 4h/2h opposition remains contextual diagnostics.

## Active decision pipeline
MAIN remains the sole scanner and decision engine. Prospective entry candidates use validated main-frame support/resistance and confirmed 5m+ swing structure. Existing Data Validation, MTF, technical-family, genuine main-frame structural conflict, SL/TP, cost, Net R/R, freshness, dedup and final gates remain. Telegram is final actionable LONG/SHORT only. User executes manually; no exchange orders or private account access.

## Tests and verification
- Current GitHub HEAD 3605062: core compile PASS, undefined-name check PASS, 319 tests PASS, 10 skipped.
- Current GitHub correction-entry/auxiliary regression: 66 passed.
- Exact Codespaces sync/full audit at current HEAD: NOT VERIFIED. Workflow 53156571224 ended with startup_failure before any audit job started; last confirmed Codespaces revision remains b17f618.
- Three-cycle public Bybit dry-run passed only on b17f618: 30 reports, 0 analysis failures, 0 safety violations, 0 final-approved signals and 0 Telegram queue entries. It is not evidence of profitability or successful signal delivery.

## Limits
Structural forecast/Entry Zone is deterministic inference, not statistically calibrated probability or horizon. Actual Telegram delivery, repeated multi-cycle invalidation, profitability and 24/7 reliability are unverified. A no-signal dry run is not permission to loosen filters.


## Latest implementation verification — 01.01.2027

- Active Python source correction: 34954be38ed5b2fc4ca425eb18aca86deb2535c9. Final-gate stale-zone handling retries alternate validated structural entry candidates and reruns the unchanged final market gate; no filters are relaxed and no 1m/2m data is used.
- Dedicated alternate-entry reforecast regression passed in test commit e184aff753a893b3ea3dac240d59af379dcbf1bc.
- Latest exact-head Codespaces full audit: run 53162569896 on HEAD c8f68bc1ea4e6b6987baddd5ff0345deef7cada0. GitHub/live Codespaces HEAD matched; MISSING=0, DIFFERENT=0, tracked worktree clean; 11 local extras preserved; 9 MD/TXT pairs byte-identical; 26 Markdown/TXT files valid/non-empty UTF-8.
- Regression totals: 376 passed, 10 skipped, 14 subtests. Core compile/import and JSON/JSONL/MD/TXT validation passed.
- Latest three-cycle public Bybit dry-run: run 53162569945 on the same HEAD; 30 reports, 11 symbols, 12 directional candidates, 12 structural zones, 0 final-approved signals, 0 Telegram queue entries, 0 violations, 0 orders. Telegram simulated; no external delivery.
- No successful live reforecast or actionable signal was demonstrated. Historical no-lookahead replay, calibrated forecast performance, actual Telegram delivery and 24/7 reliability remain unverified. Not production-certified; do not launch real-money trading.

## Superseding current-status addendum — 01.01.2027

This historical audit snapshot is superseded by the current MTF policy and verification state. The active role split is: 1h/15m provide weighted directional evidence (15m scenario anchor); 30m provides liquidity/levels and genuine structural-conflict checks; 5m provides execution/Entry Zone/SL/TP and five-family quality evidence, but is not a directional vote. 4h/2h are optional context; 1m/2m are excluded. Existing risk, Data Validation, structural, cost and Net R/R gates are retained.

The Codespaces apply workflow on parent revision `dd3098006f6c7676871191d5c3a7aa45a0c98903` passed compile, offline tests, correction-entry regressions and three-cycle public Bybit pipeline invariants. A subsequent MTF source refinement exposed and corrected a docstring syntax error and one regression fixture; current same-SHA validation is being rerun. The earlier hosted Bybit dry-run returned HTTP 403 from both official REST endpoints and is not valid market evidence. No external Telegram message or exchange order was sent in the dry-run. Historical replay, actual Telegram end-to-end delivery and long-duration reliability remain unverified. This document does not authorize launch.

## Final same-HEAD verification — 01.01.2027

The current source and repository were audited on exact GitHub/Codespaces HEAD `622369228d7c20cf941e763e713125ffcaf53cff`. Full audit run `53169287346` passed: 98 safe files, MISSING=0, DIFFERENT=0, tracked worktree clean; 11 local runtime/data/config extras preserved; 9 tracked MD/TXT pairs byte-identical; 26 Markdown/TXT files valid, non-empty UTF-8. Python compile/import and JSON/JSONL/MD/TXT validation passed. Regression summary: 375 passed, 10 skipped, 14 subtests across the full audit groups. Codespaces apply `53169048562`, sync finalize `53169261600`, position-risk regression `53169048501` (71 passed), and fresh public Bybit dry-run `53169287269` all succeeded.

The Bybit dry-run covered 3 cycles × 10 symbols (30 reports); 4 directional candidates and 3 preliminary signal approvals appeared, but zero candidates passed the final pipeline gate. No Telegram message or exchange order was sent because the dry-run disabled both. This is correct fail-closed behavior, not a verified live signal. Historical no-lookahead replay, forecast calibration, real Telegram end-to-end delivery and long-duration reliability remain outstanding. This audit does not establish profitability or authorize real-money launch.

Current timeframe policy: weighted direction from 1h/15m with 15m scenario anchor; 30m liquidity/levels and structural-conflict checks; 5m execution/Entry Zone/SL/TP and five-family quality evidence. 30m/5m are not directional votes; 4h/2h are optional context; 1m/2m are excluded.

## Latest exact-head verification — 01.01.2027

Verified GitHub/Codespaces HEAD: `49b4bf2f20dc220c1d7e58a5d687e5cba1bdde49`. Sync-finalize workflow `53170849554` and full Codespaces audit `53170878672` passed against this exact HEAD. The audit inventoried 98 safe files, with MISSING=0, DIFFERENT=0, matching reference/live HEAD, and a clean tracked worktree. Eleven local runtime/data/config extras were preserved. All 9 required MD/TXT pairs matched; 26 Markdown/TXT files were valid non-empty UTF-8; JSON/JSONL validation and MAIN import/compile passed.

Regression groups: 83 passed, 1 skipped, 14 subtests; 91 passed; 136 passed, 9 skipped; 72 passed. Total: 382 passed, 10 skipped, 14 subtests.

Fresh Bybit dry-run `53170878566`: 3 cycles, 30 reports, 11 distinct symbols; 12 preliminary approvals, 0 final-approved scenarios, 0 Telegram queue entries. Telegram and exchange orders were disabled. `temporal_gate_verified=false`, with 0 temporal observations and 0 required observations. This validates pipeline invariants only; it does not prove a live signal, temporal confirmation, profitability, or long-duration reliability. Historical no-lookahead replay and forecast calibration remain unverified. This audit is not production/real-money launch approval.


## Scalping hardening changes — 01.01.2027

- The final Telegram gate now independently requires explicit 15m scenario structure alignment (scenario_structure_aligned=true, scenario_structure_conflict=false); a stale or incomplete alignment payload is rejected.
- Live ticker freshness ceiling tightened from 15s to 5s.
- Maximum live bid/ask spread tightened from 0.35% to 0.08% for the scan universe and live ticker admission.
- Final Net R/R now charges the live quoted spread (half-spread per side) in addition to taker fee and slippage allowance. Missing/invalid/excessive spread is a hard NO TRADE.
- Added regression coverage for spread economics, excessive/missing spread and the final 15m structural anchor.
- These are conservative execution-quality controls, not statistically calibrated profitability claims. Historical no-lookahead replay, spread/fill sensitivity and forward dry-run remain required before any real-money use.


## Exact-head scalp hardening verification — 01.01.2027

- Exact GitHub/Codespaces HEAD: `8c08e7d8a0192f41c7fbc24746f1cf8ea3738c3a`; Codespaces finalize run `53179466510` completed successfully, synced this exact SHA, and reported a clean tracked worktree.
- GitHub position-risk regression run `53179322494`: 324 tests passed; the focused auxiliary group reported 72 passed. Codespaces post-sync compile and focused safety smoke: 106 passed. Telegram and Supabase read-only preflight both exited 0.
- Final Telegram economics now overwrite the displayed TP1/TP2/TP3 net profit, net loss and Net R/R fields using the final live-spread-adjusted cost model; the card cannot keep displaying the earlier optimistic spread-free ratio.
- Full exact-head repository audit and fresh Bybit multi-cycle dry-run were cancelled/skipped on this SHA and are still outstanding. No claim is made about forecast accuracy or profitability. Do not start real-money trading until those checks and no-lookahead replay are completed.


## Final-gate propagation correction — 01.01.2027

- The three-cycle Bybit dry run on HEAD `8c08e7d8a0192f41c7fbc24746f1cf8ea3738c3a` produced 30 reports and 13 directional candidates, but zero final approvals. Inspection showed that the unified MTF report did not serialize the 15m structure-anchor flags into `multi_timeframe_alignment`; the final gate therefore correctly failed closed on missing evidence, even where the underlying 15m frame was aligned.
- Fixed in `main.py` commit `a65c3df05dffc6aaebd1334802394013b57548af`: propagate `scenario_structure_aligned`, `scenario_structure_conflict`, structure side/event, scenario-frame alignment and family-gate status into the unified report. Added a regression assertion in `test_spec_compliance.py` so the final report must preserve those flags.
- GitHub regression on the corrected source passed 324 tests. The subsequent fresh Bybit dry run could not complete because the Bybit public API returned HTTP 403 during dynamic-universe selection; it yielded zero market reports and is not a valid trading-quality result.
- This fixes a verified data-contract defect but does not demonstrate improved win rate. Exact-head full repository audit, successful fresh Bybit dry run, no-lookahead historical replay and forward paper validation remain mandatory. Do not enable real-money trading.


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


## Follow-up validation — 2027-01-01 (stale Entry Zone reforecast)

- Code baseline: `20266363dcefc0b78714c8e5b0fea8c5201fe538` (includes the stale Entry Zone reforecast fix from `9e923f7a890b5507fbe22235ed71a0bde82b39ae`). Reforecast now enumerates a bounded set of current validated structural candidate indexes instead of trusting potentially stale `scenario.entry_candidate_count`; every alternate still passes the existing final gate. No TP1-staleness, structural SL, fee/slippage/spread, or Net R/R filter was weakened.
- Regression workflow `53192765978` on the exact code baseline: SUCCESS. Core compilation and undefined-name checks passed; 325 tests passed with 10 skipped, plus 72 additional tests passed.
- Fresh hosted Bybit validation `53192759918`: FAILED to obtain market data. All 3 scan cycles were blocked by HTTP 403 from both official Bybit REST endpoints; 0 symbols/reports were processed. This is an environment/network access failure, not evidence about market conditions or signal quality.
- The Codespaces apply/sync/final audit workflows for this exact baseline were cancelled before producing jobs/results. Therefore exact Codespaces synchronization and a full repository audit after this code change are NOT VERIFIED. Do not treat the earlier audit of `66b2b8e379c24094c7addb9d8320e3c6a5917d91` as proof for this newer baseline.
- Telegram delivery and Supabase write-path were not tested on this exact baseline. No real Telegram message or exchange order was sent.
- Status: NOT RELEASE-READY. Required next checks are exact-head Codespaces apply/sync/full audit, fresh Bybit data validation from a network that can reach the official endpoints, and controlled Telegram/Supabase connectivity checks. Historical no-lookahead/holdout performance and 24/7 paper reliability remain unproven.
