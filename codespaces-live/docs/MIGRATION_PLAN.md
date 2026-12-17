# KRYPTOMAN implementation and verification

## Target
Maintain a separate KRYPTOMAN deployment: repository `LucketMan/KRYPTOMAN`, Telegram bot `@KRYPTOMAN_AI_bot`, and its own Supabase project. The legacy KRYPTONITE agent/repository remains untouched.

## Controlling trading logic
Use the 16 December 2026 MASTER TRADING LOGIC & SYSTEM REQUIREMENTS in `MASTER_TRADING_SPEC.md` and its aligned plain-text copy. The final decision gate is fail-closed: a mandatory signal-quality rejection also rejects the nested profitability scenario. The required MTF gate is 5m+15m+30m agreement, 1h-or-4h support, 4/5 technical families with two intraday frames per family, two consecutive closed 5m confirmations and opposing-CHoCH vetoes. 1m is timing-only and 1d context-only. Entry/SL/TP geometry is structural; fees, slippage and funding are included; TP2 Net R/R >=1.50. Profit protection activates after about +2% favorable price movement and is advisory only.

## Integrated components
Python-only deterministic runtime: public Bybit USDT linear perpetual market data, validation, five-family decisions, structural risk, position monitoring, emergency monitoring, Telegram, local-first memory, news, Order Book and optional blockchain/whale context.

## External configuration
- Telegram: `KRYPTOMAN_TELEGRAM_BOT_TOKEN`, `KRYPTOMAN_TELEGRAM_CHAT_ID`, optional `KRYPTOMAN_TELEGRAM_ALLOWED_USER_IDS`.
- Supabase: `KRYPTOMAN_SUPABASE_DB_URL`.
- Secrets must remain in Codespaces/GitHub secret storage; never commit them or send them in chat.
- Apply `supabase/migrations/0001_kryptoman_memory.sql` to the dedicated KRYPTOMAN database before remote memory sync.

## Position and Order Book rules
- Multiple simultaneous positions on different symbols are allowed; only one user-confirmed OPEN position per symbol is allowed. A confirmed open symbol is excluded from new LONG/SHORT entry scanning until confirmed closure, while its position monitor continues.
- Telegram signal flow is watch signal -> user confirms actual fill -> position monitoring. Stopping monitoring does not close the exchange position.
- Order Book collector runs as optional context for the dynamically selected universe. Fresh synchronized depth imbalance may feed bounded RISK context only; it is not a technical family or directional vote. Exact legacy-score equivalence remains pending review of the user's reference implementation.
- No private exchange account access, position sizing, leverage recommendation or order execution.

## Verification gates
1. Python compilation and complete offline test suite.
2. Component self-tests for memory, Telegram, news, risk, microstructure and Order Book.
3. Strict MTF/CHoCH/temporal confirmation and scenario-geometry regression tests.
4. One-open-position-per-symbol enforcement, same-symbol signal suppression, persistence across restart, and per-position monitoring tests.
5. Supabase connectivity and schema verification against the dedicated project.
6. Telegram token/chat identity verification and a startup delivery receipt to the private owner chat.
7. Historical/backtest signal-quality evaluation and 24/7 soak test.

Updates merged to `main` trigger the guarded Codespaces apply workflow, which backs up the workspace and copies tracked project files into `/workspaces/KRYPTOMAN`; it preserves Runner credentials, local databases, ignored environment files and private user data, and does not start MAIN. Verify the apply run and its compile/test results. If the workflow fails or is not triggered, synchronize manually in Codespaces using Git only after preserving local Runner state and runtime data; never use a blind hard reset.


## Latest source and deployment state — 16 December 2026

PR #23 is merged into canonical `main` at `7ed7c533970ca01ef604dea450faa18407215570`. Its participation diagnostic correction records valid but non-directional volume/trade-flow evidence as NEUTRAL (no vote), while genuinely missing/invalid data remains absent and fail-closed. The mandatory 5m/15m same-side confirmation is unchanged.

GitHub run 49876190354 passed compilation, undefined-name checks and 263 tests (10 optional skips). Codespaces apply run 49876324319 is pending; confirm the generated backup, applied-source manifest, compile/test results and Git status before considering the workspace synchronized. No bot process should be started as part of source synchronization.

Historical signal replay, predictive performance, live Telegram/Bybit event replay and 24/7 soak remain unverified; do not mark the agent production-ready.


## Current repository and Codespaces status — 16 December 2026

Canonical `main` is at `cf5253a8160d206fbd8e3a2ce6024116af879e88`, after PR #23 (participation diagnostics) and PR #26 (documentation alignment) were merged. Regression evidence includes successful compilation, undefined-name checks and 263 tests (10 optional skips); the documentation PR regression passed.

The latest source commit `daca42f88514da8739438befd16dc626660d481d` improves three-cycle market-validation reporting and checks three distinct closed 5m candle timestamps without changing signal thresholds.

Codespaces apply run 49876962362 is queued. The live workspace has not yet been inventoried against main; MD/TXT comparison, backup/manifest verification, compile/tests and final Git status remain outstanding. Preserve runtime state, credentials, logs, databases, Runner internals and backups. Delete only confirmed generated caches or obsolete artifacts after exact identification.

Historical QQQUSDT replay, predictive performance, live Telegram/Bybit event replay and 24/7 soak remain unverified; do not mark the agent production-ready.


The first three-cycle public-Bybit validation run 49874298976 ended with a report-checker failure: cross-cycle repeated symbols were incorrectly treated as duplicate reports, and aggregate candidate totals did not match cycle summaries. No signal was approved, and no Telegram notification or exchange order was sent. Commit `daca42f88514da8739438befd16dc626660d481d` corrects the per-cycle accounting and distinct-candle checks. Revalidation run 49876774398 is queued; keep live validation marked pending until its artifact is inspected.


## Latest MTF and deployment status — 16 December 2026

Current main is `4696fde34947c1a0f5838ebfab0247840b4f55b4`. PR #28 separates preliminary timeframe warnings from final unified MTF warnings; PR #29 normalizes numeric timeframe settings to labels for coverage reporting; PR #30 expands Codespaces apply triggers to runtime source, tests, tools, docs and workflow changes. Neither change loosens signal gates.

The latest main regression run 49878242427 passed and the fresh three-cycle Bybit validation run 49878450737 is in progress (hosted dry run). Earlier run 49874298976 failed report validation because the checker treated repeated symbols across separate cycles as duplicates and aggregate candidate counts did not reconcile. No signals were approved, no Telegram notifications were sent and no orders were placed.

Codespaces apply run 49877895701 is queued for prior main 7da1d38; a new apply must target current main after this documentation PR is merged. Verify the backup, applied commit manifest, compile/tests, full MD/TXT inventory and final Git status before declaring synchronization complete.


## Authoritative repository and live Codespaces status — 16 December 2026

Repository audit/workflow revision: `de598570428eab2081dca729bf55be7e604925f1`; runtime source revision: `e936f153f28b784f3a2c2bcc18666c7188aa485c`. Main regression `49882198197` and PR #43 regression `49882704231` passed compilation, undefined-name checks and 267 tests (10 skipped).

Self-hosted Bybit validation `49876774398` passed pipeline invariants on prior runtime revision `4696fde`: 30 reports across 10 symbols and 3 distinct closed 5m candles, 2 dry-run approvals, 28 rejected/NO TRADE, no violations, no Telegram delivery or orders. A new current-main validation is configured to run after finalization. Hosted validation `49882198035` failed before analysis in all 3 cycles because Bybit returned HTTP 403; zero reports, no fixed-list fallback.

Codespaces apply run `49883657468` is queued. PR #43 adds safe Git metadata synchronization, strict source hash verification, master MD/TXT parity checks, and prevents stale snapshots. The prior 49-file snapshot recorded an older applied revision and is not authoritative. The live full inventory, source hashes, MD/TXT parity, apply manifest, compile/tests and final Git status remain pending. Preserve databases, logs, credentials, Runner internals, untracked user files and backups. Delete only confirmed generated caches or individually verified obsolete artifacts.

Historical QQQUSDT log evidence confirms a SHORT signal was approved and delivered, then a later SL_HIT was logged; the full position replay remains incomplete. Out-of-sample predictive performance, live Telegram/Bybit incident replay and 24/7 soak remain unverified. Do not start MAIN or claim production readiness before the remaining release gates pass.


CURRENT AUDIT STATUS — 17 DECEMBER 2026

Canonical GitHub main commit: faa6e450cc7d54b6f81d872f55ff30bebd229bb6.
Codespaces finalization run 50009253567 completed successfully: the live workspace was fast-forwarded to current main, its HEAD matched the repository, and the tracked working tree was clean. The run preserved the untracked artifacts/ directory and backups, removed only confirmed obsolete workflow copies and the legacy KRYPTONITE archive, and did not start or stop KRYPTOMAN.
Post-sync compileall and offline regression suite passed: 257 passed, 10 skipped, 14 subtests. Read-only Telegram identity/private-destination and Supabase connection/schema/read-permission preflights passed without sending a Telegram message or modifying database data.
The full live audit run 50009342516 is still QUEUED. Fresh Codespaces snapshot runs 50009595335 and 50010255406 are also QUEUED; no new artifact has yet been produced after the latest synchronization.
Last available snapshot: run 49876269607, artifact 17036288057, captured 16 December 2026. Its source compiles and its offline unittest suite passes: 262 passed, 10 skipped. Comparing the snapshot's 42 shared tracked source/test/document files against current main gives 28 exact Git-blob matches and 14 differences, with no missing shared paths. This proves that artifact is older than current main and must not be used as the current live-workspace hash audit.
The old snapshot contains separate operator logs 1.txt and один.txt. Both were preserved; neither is source code or a proven disposable duplicate. No credential, runner, service, database, backup or user-log files were deleted during this audit.
Master trading spec Markdown/TXT copies carry the same policy and current-status text; TXT numbered sections use explicit РАЗДЕЛ/ПОДРАЗДЕЛ labels for the audit validator. No filter was loosened and no trading thresholds were changed as a result of offline tests.
Still NOT VERIFIED: full current Codespaces safe-file inventory/hash parity from a fresh artifact, historical QQQUSDT loss replay, predictive signal-quality and TP1-before-SL statistics, controlled live Telegram/Bybit incident replay, fresh market validation (the hosted attempt failed before analysis with Bybit HTTP 403), 24/7 soak, and legacy Order Book score equivalence.
No real-money execution or production certification is approved. Do not start MAIN until remaining release gates are complete.

## CURRENT AUDIT UPDATE — 17 DECEMBER 2026 (FRESH CODESPACE CAPTURE + FIXES)

- Fresh Codespaces snapshot run 50013782568 succeeded; artifact 17095518973 (18.2 MB, 71 files). It captured live Codespace HEAD 239af35672120bcc5c02f63a6907e1fbe4281c5a while origin/main was 847f1565b9559a173abf5668037840ef60cd2f3b; workspace was 9 commits behind and had modified workflow/docs plus untracked artifacts. Exact parity with current main is NOT VERIFIED.
- The first snapshot artifact (run 50013236151, 44.8 MB, 332 files) included Codespaces host/runtime bin contents. Snapshot workflow was corrected to exclude root bin and now rebuilds its destination from scratch. A further privacy fix excludes runtime data/logs/backups/artifacts, SQLite/DB/lock/log files, 1.txt/один.txt and runtime state from the public snapshot branch. These exclusions preserve the files in live Codespace; they only prevent publishing local runtime/user data. Cleanup snapshot run 50014372298 is queued, so removal from the public snapshot branch is not yet verified.
- Log 1.txt audit found a QQQUSDT SHORT candidate at 631.26 approved despite a LONG market-structure family on closed 5m and a warning that structure did not confirm the direction; the tracked position later reported SL_HIT at 632.51. Runtime gate added: opposing market-structure family on either closed primary 5m/15m frame blocks the new candidate (NO TRADE). A targeted regression reproducing this conflict was added.
- Structural Stop Loss minimum was widened from 0.35 ATR to 0.75 ATR while keeping the stop anchored to a real structural invalidation pivot. This addresses stops placed too close to ordinary candle noise without loosening entry/confirmation filters.
- Regression runs 50014214930 and 50014231012 completed SUCCESS on the updated runtime. The captured older Codespace source separately passed compileall and 267 unittest cases, with 10 optional skips. Full current main test-suite and live Codespace hash parity still await the latest apply/audit workflow.
- 1.txt contains early/developing observation records; these are local diagnostics, not proof of Telegram delivery. Telegram gateway regression tests cover suppression of early/developing/conflicting reversal events.
- NOT VERIFIED: current Codespace exact file/hash parity after sync, full audit on the latest applied commit, fresh live-market validation (current hosted dry-run still in progress; prior attempt returned Bybit HTTP 403), historical QQQUSDT replay beyond the logged event, measured signal quality/TP1-before-SL statistics, controlled live Telegram/Bybit incident replay, 24/7 soak, and Order Book legacy-score equivalence. No production certification; no real-money operation.

This update supersedes earlier 17 December entries that cite older commits, queued run IDs, or claim no new snapshot was available.


## LIVE AUDIT UPDATE — 17 DECEMBER 2026 (FRESH SNAPSHOT + CURRENT MAIN)

- Fresh Codespaces snapshot run 50013782568 completed successfully; artifact 17095518973 (18.2 MB, 71 files). It captured live Codespace HEAD 239af35672120bcc5c02f63a6907e1fbe4281c5a while origin/main was 847f1565b9559a173abf5668037840ef60cd2f3b. Workspace was 9 commits behind and had modified audit/spec/README/workflow files plus untracked artifacts. Exact Codespaces-to-current-main parity is NOT VERIFIED.
- Snapshot code compiles; offline tests in the captured workspace pass: 257 passed, 10 skipped, 14 subtests. This is a test of the captured older workspace, not current main and not live trading quality.
- Snapshot artifact still contains operator log 1.txt and local data/ SQLite files. Do not publish or treat this artifact as a clean source-only snapshot. Later workflow changes exclude root bin, runtime data/logs/backups/artifacts and user logs/state; a new snapshot after those commits is still required to confirm exclusions.
- Current GitHub main includes the runtime changes in main.py: minimum structural stop buffer widened from 0.35 ATR to 0.75 ATR, and an opposing market-structure family on closed 5m or 15m is a hard NO TRADE veto. Regression tests were added. Position-risk regression run 50014231012 on commit fc8fa397 completed successfully. These changes do not certify profitability.
- Multiple Codespaces apply/audit/snapshot runs remain queued on the self-hosted runner. No current live workspace sync, exact safe-file hash parity, current-main full audit, historical QQQUSDT replay, live Telegram/Supabase check, 24/7 soak, or production readiness is confirmed. Do not start MAIN as a production trading service until release gates pass.
- This status supersedes earlier queued-run snapshots/status notes above; historical audit records remain for traceability.
