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

Documentation/workflow baseline: `9f6d10eac82438ab53cb99332ac76fd8c07c029e`; runtime source validated at `4696fde34947c1a0f5838ebfab0247840b4f55b4`. Main regression run `49878242427` passed compilation, undefined-name checks and 266 tests (10 skipped). Self-hosted three-cycle Bybit validation `49876774398` passed pipeline invariants: 30 reports across 10 symbols and 3 distinct closed 5m candles, 2 dry-run approvals, 28 rejected/NO TRADE, no violations, no Telegram delivery or orders. Hosted validation `49878450737` failed before analysis because Bybit returned HTTP 403; zero reports, no fixed-list fallback.

Runtime source was synchronized to `4696fde` during the self-hosted validation. Apply run `49879202838` is queued to apply the latest documentation and Git revision. The prior 49-file snapshot recorded an older applied revision and is not authoritative. The live full inventory, source hashes, MD/TXT parity, apply manifest, compile/tests and final Git status remain pending. Preserve databases, logs, credentials, Runner internals, untracked user files and backups. Delete only confirmed generated caches or individually verified obsolete artifacts.

Historical QQQUSDT log evidence confirms a SHORT signal was approved and delivered, then a later SL_HIT was logged; the full position replay remains incomplete. Out-of-sample predictive performance, live Telegram/Bybit incident replay and 24/7 soak remain unverified. Do not start MAIN or claim production readiness before the remaining release gates pass.


## Latest main, validation and deployment status — 16 December 2026

Repository baseline reviewed before this audit PR: `e936f153f28b784f3a2c2bcc18666c7188aa485c`.

- PR #38 and PR #41 are merged. They filter preliminary-only warning notices from both MTF evidence sources for confirmed unified decisions, while preserving the original diagnostics in the preliminary audit record. These are warning/reporting changes; no directional thresholds or signal-quality gates were loosened.
- Current-main regression run `49882198197`: PASS — compilation and undefined-name checks passed; 267 tests passed, 10 skipped.
- The successful self-hosted Bybit dry run `49876774398` ran against runtime revision `4696fde34947c1a0f5838ebfab0247840b4f55b4`: 3 cycles × 10 instruments = 30 reports, 3 distinct closed 5m timestamps, 6 directional candidate observations, 2 final dry-run approvals (SOXLUSDT LONG and SOXSUSDT SHORT), 28 rejected/NO TRADE and 0 invariant violations. Telegram delivery and exchange orders were disabled. This is a pipeline sample, not proof of profitability.
- Current Codespaces apply run `49882198270` is queued for baseline `e936f153...`. The current workspace has not yet been verified against this revision. Earlier run `49881683436` is queued for a prior main event; its actual validated revision must be read from its job log, not inferred from the event SHA.
- Hosted Bybit validation `49882198035` is still in progress at this status snapshot. Earlier hosted run `49878450737` failed before symbol analysis with HTTP 403; this is an external access failure, not a strategy result.
- This audit PR adds: exact-trigger-commit apply checkout, backup-first alignment of Codespaces Git HEAD/index without deleting untracked files, a guard against stale source snapshots, exact source-hash/HEAD checks, and MD/TXT section-title parity checks. The Bybit validation workflow is moved to an isolated worktree at the exact triggering commit so it no longer resets or overwrites the user's active Codespaces workspace. After this PR merges, its own apply/finalization/full-audit chain must complete before synchronization is declared.
- The supplied `1 (8).txt` confirms QQQUSDT SHORT was approved and delivered, with Entry 631.33, SL 631.90, TP1 628.82, TP2 626.97, TP3 624.57 and reported R/R 1.6024. The approval carried a bullish-against-SHORT long/short ratio warning (1.58398) and a weak-volume warning; the log later records SL_HIT at Mark 632.51. The complete user-fill/post-entry chronology is not established, so this single loss does not justify silently changing the derivatives threshold. Full replay remains open.
- Historical QQQUSDT causal replay, out-of-sample predictive performance, live Telegram delivery retest and 24/7 soak remain NOT VERIFIED. Production certification remains withheld.
- Preserve databases, logs, news archive, user TXT files, credentials, Runner internals, unknown/untracked files and backups. Only generated caches and individually confirmed obsolete artifacts may be removed after backup and identity checks.

