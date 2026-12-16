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


## Latest deployment and market-validation boundary — 16 December 2026

PR #34 merged the automatic Codespaces apply → backup-first Git finalization → full live audit chain. Apply run 49880504197 is queued for source revision 098752ce353f423bb061f51a3555286db227fe34. The live workspace must not be declared synchronized until the manifest, Git HEAD/status, compile/tests, read-only preflights and full source inventory are inspected.

Hosted Bybit run 49878450737 failed before analysis because Bybit returned HTTP 403 on all three cycles; no symbols were analyzed and no report was produced. This is a hosted-network access failure. Earlier Codespaces run 49874298976 captured 30 reports but failed report validation due cross-cycle duplicate counting and inconsistent aggregate totals; no signals were approved, no Telegram messages were sent and no orders were placed. A fresh scan from the active Codespaces network is still required.


## Authoritative audit and deployment status — 16 December 2026

Repository baseline reviewed: `92de6e3e82405960f829fd25910740a9b2a19cb3`. This status block supersedes earlier dated sections labelled current/latest; those entries remain as historical audit records.

- Main offline regression run `49878242427`: PASS — compilation and undefined-name checks passed; 266 tests passed, 10 skipped.
- Active Codespaces three-cycle public-Bybit dry run `49876774398`: PASS for pipeline invariants on source revision `daca42f88514da8739438befd16dc626660d481d`. The workflow synchronized the active workspace to that exact revision before scanning. It produced 30 reports (10 instruments × 3 cycles), 6 directional candidates, 2 final-approved scenarios and 28 rejected/NO TRADE reports; there were 0 reported invariant violations. Distinct closed 5m candle timestamps were recorded for all three cycles. The dry-run explicitly disabled Telegram delivery, background workers, persistence and exchange order execution; no message or order was sent.
- The two point-in-time approved dry-run examples were SOXLUSDT LONG (cycle 2; Entry 35.46, SL 35.32, TP1 35.62, TP2 35.87, TP3 36.02, Net R/R 1.564) and SOXSUSDT SHORT (cycle 3; Entry 44.73, SL 45.10, TP1 43.81, TP2 43.32, TP3 43.23, Net R/R 2.838). These are historical market observations, not current recommendations or evidence of predictive profitability.
- Important deployment boundary: the successful live Codespaces market run tested revision `daca42f...`, not the current repository baseline. PR #34 added the apply → backup-first finalization → full workspace audit chain; PR #37 pinned the apply checkout to the exact triggering commit to prevent source/finalizer SHA races; PR #38 filtered preliminary-only warnings from both MTF evidence sources and added regression coverage. PR #37 (exact-SHA Codespaces apply pin) and PR #38 (filter preliminary-only warnings from approved unified signals) are merged; current main is `92de6e3...`.
- Latest Codespaces apply run `49881681573` targets current main `92de6e3...` and is queued. Current-main regression run `49881682022` passed. A new live Codespaces market validation `49881683436` is queued; hosted validation `49881681617` is in progress. The finalization/audit chain has not yet completed for this exact revision. Therefore current live Codespaces synchronization, its final Git status, full file/hash comparison and post-sync tests remain NOT VERIFIED.
- Hosted Bybit run `49878450737` failed before symbol analysis with HTTP 403. This is a hosted-network access failure; no fixed-symbol fallback was used.
- Historical QQQUSDT wrong-signal replay, out-of-sample predictive performance, live Telegram delivery test and 24/7 soak remain NOT VERIFIED. Production certification is withheld.
- Preserve user logs, 1.txt, databases, news archive, credentials, Runner internals, untracked user files and backups. Delete only generated caches or individually confirmed obsolete artifacts after identity checks and backup. Do not remove unknown files.

