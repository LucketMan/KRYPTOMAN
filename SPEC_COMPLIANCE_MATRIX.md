# KRYPTOMAN — 16 December 2026 master-spec compliance matrix

Controlling source: [MASTER_TRADING_SPEC.md](MASTER_TRADING_SPEC.md). The plain-text equivalent is [MASTER_TRADING_SPEC.txt](MASTER_TRADING_SPEC.txt).

| Requirement | Implementation / verification |
|---|---|
| Dynamic top-10 Bybit USDT perpetual universe | Implemented: turnover, spread, executable depth, OI notional and activity ranking; no fixed-list fallback. |
| Eight configured timeframes | Implemented: 1m, 5m, 15m, 30m, 1h, 2h, 4h, 1d. |
| 1m timing / 1d context only | Implemented; 1m is an internal timing/veto input, never a signal. Opposite 1m events block conflicting entries at quality and final Telegram-enqueue gates, but all 1m early observations are local-audit only and are suppressed both before queueing in main.py and at the Telegram gateway in telegram.py. 1d remains context-only. |
| TP monitor anti-false-hit arming | Implemented: each target must be armed by a fresh Last Price on its unhit side and crossed on a later quote; a first quote already beyond TP cannot emit a hit. |
| Post-entry reversal candle timing | Implemented: 5m/15m candles must have opened at or after the actual fill; candles that began before the fill are excluded. |
| Reversal state snapshot gating | Internal EARLY/DEVELOPING/CONFIRMED/CANCELLED transitions require a new closed 5m/15m primary snapshot. Only CONFIRMED + full OPPOSITE_CONFIRMED MTF consensus may notify Telegram; EARLY, DEVELOPING, MARKET_UNCLEAR and CANCELLED are suppressed in MAIN and rejected again by the Telegram gateway. |
| Five independent technical families | Implemented in `decisions.py`; caps 2.5 / 2.0 / 2.0 / 2.5 / 1.0; total 10. |
| Four of five families | Implemented in unified MTF consensus; every counted family requires at least two intraday timeframe confirmations. |
| Strong primary impulse | Both closed 5m and 15m must independently align Trend, Momentum and Participation with the candidate; otherwise NO TRADE. |
| Neutral vs missing participation | Valid but weak volume/trade-flow diagnostics are explicitly recorded as NEUTRAL (no vote); genuinely missing/invalid inputs remain absent and fail closed. |
| Senior timeframe weighting | 5m/15m weight reduced and 1h/2h/4h weights increased; senior majority opposition is a hard veto. |
| 5m + 15m + 30m agreement | Enforced; mandatory data coverage and agreement fail closed. |
| Senior trend support | Strengthened: at least two of 1h/2h/4h must support the candidate, including 1h or 4h; two senior frames opposing the candidate hard-veto it. |
| Two consecutive closed 5m candles | Implemented with distinct contiguous timestamps and persisted confirmation state. |
| Opposing CHoCH veto | 30m/1h/2h/4h individually veto; both 5m and 15m together veto; 1m/1d are context only. |
| Missing/stale required data | Invalid snapshots are excluded; mandatory coverage and validated 5m execution reference fail closed. |
| Structural Entry and SL | Entry uses S/R or Fibonacci; SL must use a confirmed structural invalidation pivot with ATR/noise buffer. No structural pivot means NO TRADE; ATR-only SL is rejected. |
| Three structural TPs | Requires three distinct ordered S/R, swing or Fibonacci extension levels; no synthetic ATR/R-multiple targets. |
| TP minimum movement | 0.30% / 0.50% / 1.00%, rechecked after conservative tick rounding. |
| Costs and TP2 Net R/R | Taker fees, two-sided slippage and funding estimate included; TP2 Net R/R >= 1.50. Funding absence/invalidity blocks a new scenario. |
| Profit protection | Activates after approx. +2% favorable underlying move; records favorable price and peak net PnL; material giveback plus fresh technical threat required; alert-only. |
| One open position per symbol | **PASS** — confirmed OPEN position symbols are excluded from the entry scanner; same-symbol LONG and SHORT alerts and second registrations are suppressed until user-confirmed close. Position monitoring continues; Telegram reversal alerts require confirmed opposite MTF consensus after fresh post-entry 5m/15m closes. |
| Telegram lifecycle | `ОТСЛЕЖИВАТЬ СИГНАЛ` -> manual fill -> `ОТКРЫЛ СДЕЛКУ` -> actual fill price -> position monitoring. |
| Telegram trade-signal policy | Only qualified LONG/SHORT cards are sent; NO TRADE is internal and the bot stays silent when no setup passes. Position reversal alerts require CONFIRMED + OPPOSITE_CONFIRMED post-entry MTF evidence. Prices on low-priced contracts retain up to 10 decimal places. |
| Entry-quality warning | A distinct ENTRY_QUALITY_WARNING remains deliverable when the actual user-confirmed fill differs from the planned scenario; reversal-related EXIT_WARNING remains suppressed. |
| Concise Telegram signal | Shows symbol, side, Entry, SL, TP1-3, family count, directional confluence and 5m/15m/30m confirmation. |
| Supplemental feeds | Order Book, OI, funding, news, blockchain and whales are context only. Legacy Order Book score equivalence remains pending the user's reference implementation. |
| Manual execution boundary | No private Bybit account access, wallet access, sizing, leverage recommendation or order execution. |
| Telegram live identity | Previously **PASS** for `@KRYPTOMAN_AI_bot` and configured private destination. Recheck after any Telegram credential change. |
| Supabase live connection/schema | **PASS** in run `49541564427` on an earlier revision: PostgreSQL connection and read permissions verified without changing data. |
| Offline regression suite | **PASS** — GitHub Actions run `49847102569`: 254 passed, 10 optional tests skipped. Codespaces apply run `49847270591`: 244 passed, 10 skipped, 14 subtests; compilation passed. |
| Codespaces source apply | **PASS** in run `49847270591`: 52 tracked files copied from `main` commit `e7251c1293091da4a773a002512b254c1dc9d59a`; compile passed; 244 tests passed, 10 skipped, 14 subtests. A pre-sync backup was created. No KRYPTOMAN process was running; the workflow did not start it. |
| Historical signal quality / 24-7 soak | **NOT VERIFIED.** Required before production readiness. |

## Release decision

The strong-opposite 1m veto and post-entry TP confirmation safeguards were present on the earlier main revision. A separate branch `fix/strong-impulse-signal-quality` now strengthens senior-trend agreement and requires synchronized Trend/Momentum/Participation confirmation on both closed 5m and 15m frames. The 1m early-observation notification is disabled at both the scanner and Telegram gateway; observations remain in local audit logs only. Finalization run `49818857743` synchronized commit `d33ba8aa9d67a594d25338297f40b843225f2f68`, passed compilation and 237 tests (10 skipped; 14 subtests), and passed read-only Telegram/Supabase preflight. Historical/backtest signal quality, live TP/reversal event verification and sustained 24/7 runtime remain unverified. The impulse-quality branch passed compile, undefined-name checks and 249 offline regression tests (10 optional skipped) in GitHub Actions run `49823612461`. It is merged to `main` and synchronized to Codespaces by run `49825699402`. Historical signal replay and live 24/7 quality remain unverified; KRYPTOMAN is **not production-certified**.


## 6.1. Критерий фактического достижения TP1

- Статус «ДОСТИГНУТ TP1» разрешён только после фактического пересечения уровня TP1 свежей публичной Last Price в направлении сделки и после подтверждения пользователем фактического входа.
- Если первая котировка мониторинга уже находится за TP1, это не считается новым пересечением после регистрации мониторинга; событие TP1 не отправляется.
- Промежуточные R-мультипликаторы, расчётный PnL и уровни защиты прибыли не являются достижением торговой цели и не должны отправляться как «цель достигнута».
- Достижение TP1 означает только то, что публичная рыночная Last Price пересекла уровень; это не подтверждает исполнение ордера или фиксацию прибыли на бирже.
- Ни один сигнал не может гарантировать достижение TP1: фильтры должны отбирать сценарии с аргументированным потенциалом, а не обещать результат.

| TP1 achievement notification | Only a fresh post-entry Last Price crossing of TP1 emits TP1_HIT; intermediate R milestones are suppressed and cannot be labelled as achieved targets. |


## Latest deployment — 16 December 2026

- Main merge: `08815a0c6865e6c78ad5600514b91ad047abbc76` (PR #14).
- GitHub regression: run `49844252739`, 251 passed / 10 optional skipped.
- Codespaces apply: run `49844252551`, 52 files copied, compile passed, 241 passed / 10 skipped / 14 subtests.
- Confirmed-only position reversal alerts are enforced in both MAIN and Telegram gateway.
- Historical signal quality, live Telegram/Bybit replay, current Supabase connection and 24/7 soak remain unverified. KRYPTOMAN is not production-certified.


## Current release verification — 16 December 2026

- Telegram trade cards: qualified LONG/SHORT only; NO TRADE is internal.
- Position reversal Telegram warning: CONFIRMED + OPPOSITE_CONFIRMED only, with new post-entry 5m/15m confirmation; early/developing/unclear/cancelled states are suppressed in MAIN and the Telegram gateway.
- Telegram low-priced contract prices: up to 10 decimal places; regression covers 1000PEPEUSDT Entry Zone and SL/TP formatting.
- Latest GitHub Actions: 254 passed, 10 optional skipped.
- Latest Codespaces apply: 52 files copied, compilation passed, 244 passed, 10 skipped, 14 subtests.
- Still unverified: historical/backtest signal quality, live Telegram delivery and sustained 24/7 operation. The agent is not production-certified.

## Current verification — 16 December 2026 (latest)

- PR #18 merged the symmetric closed-5m/15m opposite-impulse veto into `main`.
- PR #19 merged the unified final decision gate: a rejected signal-quality decision also forces its nested profitability scenario to REJECTED. Regression assertions cover both LONG and SHORT cases.
- GitHub Actions run [49856224651](https://github.com/LucketMan/KRYPTOMAN/actions/runs/49856224651): compile and undefined-name checks passed; 256 tests ran, 10 optional tests skipped.
- Codespaces apply run [49856324795](https://github.com/LucketMan/KRYPTOMAN/actions/runs/49856324795): 52 source files copied from `f3c8e9954bb27f29cb684ebe202065e5ed3fc058`; core compilation passed; 246 tests passed, 10 skipped, 14 subtests passed. A backup was created. No bot process was running, and none was started.
- Runtime timeframe configuration is 1m, 5m, 15m, 30m, 1h, 2h, 4h and 1d. The separate 3m/6h description in the latest task has not been applied because the task also requires preserving the existing configured set.
- Still NOT VERIFIED: historical QQQUSDT replay, historical predictive performance/TP-SL statistics, live Telegram/Bybit incident replay, and sustained 24/7 soak. Offline regression is not production certification.

**Release status: NOT PRODUCTION-CERTIFIED. Real-money execution remains disabled.**


## Live Codespaces audit — 16 December 2026

- Audit run [49857326805](https://github.com/LucketMan/KRYPTOMAN/actions/runs/49857326805): zero missing tracked files; the sole content difference was the audit workflow just edited to trigger the run. Runtime/runner extras were classified separately and preserved.
- Codespaces Git finalization [49857780889](https://github.com/LucketMan/KRYPTOMAN/actions/runs/49857780889): branch `main` synchronized to the then-current GitHub commit; tracked working tree clean; local logs, databases and three local reports preserved.
- Post-sync compile and tests: **246 passed, 10 skipped, 14 subtests**. Main import: PASS.
- Telegram live identity and Supabase connectivity/schema/read permissions: PASS (read-only; no DB writes).
- Historical QQQUSDT replay, historical performance statistics and 24/7 soak remain NOT VERIFIED. Release remains NOT PRODUCTION-CERTIFIED.


## Latest verification — 16 December 2026 (PR #23)

- Neutral-vs-missing participation handling: **PASS in regression**. Valid weak/non-directional participation is explicitly NEUTRAL, adds no vote and cannot satisfy the 5m/15m same-side gate. Missing/invalid inputs remain absent and fail closed.
- PR #23 is merged to main at `7ed7c533970ca01ef604dea450faa18407215570`.
- GitHub Actions run [49876190354](https://github.com/LucketMan/KRYPTOMAN/actions/runs/49876190354): compile passed, undefined-name check passed, 263 tests passed, 10 optional tests skipped.
- Codespaces apply run [49876324319](https://github.com/LucketMan/KRYPTOMAN/actions/runs/49876324319) is pending; deployment is not yet verified.
- Historical QQQUSDT replay, out-of-sample predictive performance, live Telegram/Bybit incident replay and 24/7 soak remain **NOT VERIFIED**. Production certification remains withheld.

Earlier run IDs and counts in this matrix are retained as historical records; this block is the latest regression status.


## Current verification and workspace status — 16 December 2026

- Neutral-vs-missing participation handling: **PASS in regression**. Neutral adds no vote and cannot satisfy the 5m/15m same-side gate; missing/invalid inputs remain absent and fail closed.
- Canonical main: `cf5253a8160d206fbd8e3a2ce6024116af879e88`; PR #23 and PR #26 merged.
- Regression evidence: compilation passed, undefined-name check passed, 263 tests passed, 10 optional blockchain tests skipped; documentation PR regression passed.
- Three-cycle validation reporting was improved in commit `daca42f88514da8739438befd16dc626660d481d`, including distinct closed 5m candle verification, without changing trading gates.
- Codespaces apply run 49876962362 is queued. Live workspace file inventory, MD/TXT comparison, sync manifest and local test results remain **NOT VERIFIED**.
- Historical QQQUSDT replay, out-of-sample predictive performance, live Telegram/Bybit event replay and 24/7 soak remain **NOT VERIFIED**. Production certification remains withheld.


## Fresh live-market validation — 16 December 2026

- Run 49874298976: **FAIL (validation/reporting)**. Three scan cycles produced 30 reports; validator incorrectly flagged the same symbols appearing in different cycles and aggregate candidate totals did not reconcile with per-cycle counts.
- Trading safety during this run: **PASS for suppression** — zero approved signals, zero Telegram notifications, zero exchange orders.
- Source correction in commit `daca42f88514da8739438befd16dc626660d481d` fixes per-cycle counts and requires distinct closed 5m timestamps.
- Revalidation run 49876774398 is queued. Live-market validation remains **NOT VERIFIED** until the new report is reviewed.


## Latest MTF and validation status — 16 December 2026

- Preliminary warning scope: **PASS in regression**. Preliminary timeframe-local WATCH/NO TRADE/DEVELOPING warnings are stored separately and cannot contradict a confirmed unified MTF decision; substantive volume/source/senior-context warnings remain.
- MTF timeframe coverage labels: **PASS in regression**. Numeric configuration values are normalized to labels before coverage comparison.
- PR #28, PR #29 and PR #30 are merged into main `4696fde34947c1a0f5838ebfab0247840b4f55b4`.
- Latest main regression 49878242427 is in progress; fresh three-cycle validation 49878242401 is queued.
- Run 49874298976: **FAIL (report validation)** due cross-cycle duplicate counting and inconsistent aggregate candidate totals. Zero signals were approved; no Telegram messages or exchange orders were sent.
- Current Codespaces apply has not completed; run 49878650342 targets current main but remains queued. Live workspace verification remains **NOT VERIFIED**.


## Current authoritative verification — 16 December 2026

- Current main: `e936f153f28b784f3a2c2bcc18666c7188aa485c`. It adds preliminary-warning diagnostics only; trading thresholds and directional gates are unchanged.
- Latest main regression `49882198197`: **PASS** — compile and undefined-name checks passed; 267 tests passed, 10 skipped. PR regression `49882704231` also completed all 267 tests successfully (10 skipped); workflow cleanup was still finishing at the time of this note.
- Latest self-hosted fresh Bybit validation `49876774398`: **PASS for pipeline invariants** on runtime revision `4696fde` — 3 cycles × 10 symbols, 30 unified reports, 3 distinct closed 5m timestamps, 2 final approvals, 28 rejected/NO TRADE, zero violations. Telegram and orders disabled. This is not a profitability test and predates the diagnostics-only `e936f15` revision.
- The fresh-market workflow now runs after a successful Codespaces apply and verifies the applied Git HEAD without resetting the workspace; a new live validation on current main is pending.
- Hosted dry run `49878450737`: **FAIL / external access** — public Bybit dynamic-universe request returned HTTP 403 before symbol analysis; zero reports. Fixed-symbol fallback remains prohibited.
- Codespaces apply `49882198270` is queued for current main `e936f15`. PR #43 adds safe Git metadata synchronization, strict source-hash audit, and MD/TXT parity checks. Live docs/Git HEAD sync, manifest and final Git status remain pending.
- Snapshot `49876269607` copied 49 safe files but its manifest records old applied revision `080d5565e9435614287e40bcd62e868d9417025e`; the snapshot branch is stale and must not be merged into main.
- Main contains 55 tracked files, 9 Markdown documents and 1 master-spec TXT. Master MD/TXT numbered sections and required trading concepts are aligned; the full Codespaces audit will enforce parity and exact source hashes.
- Historical QQQUSDT log confirms an approved/delivered SHORT later reached SL_HIT; the opposing long/short-ratio warning was non-blocking. Full replay remains incomplete; no threshold change is justified from one trade.
- Historical QQQUSDT replay, predictive performance, live Telegram/Bybit incident replay and 24/7 soak remain **NOT VERIFIED**. Production certification withheld.

Earlier status blocks are historical records; this is the current authoritative release state.


## Authoritative current status — 16 December 2026

- Current repository main at the start of this audit update: `e936f153f28b784f3a2c2bcc18666c7188aa485c`. This is the exact source baseline for the pending Codespaces apply.
- Regression run `49882198197` on this main revision completed successfully. Additional regression run `49882704231` also passed on a later candidate revision; run `49882992146` completed successfully. Do not mix these test results with the live workspace status.
- Codespaces apply run `49882198270` targets current main and is queued. No final apply manifest, live Git HEAD, complete source hash comparison, full MD/TXT inventory, post-sync compile/test report or clean tracked Git status has yet been confirmed for this exact revision.
- Last successful self-hosted three-cycle Bybit dry run `49876774398` tested runtime revision `4696fde34947c1a0f5838ebfab0247840b4f55b4`: 30 reports, 2 final approvals, 28 rejected/NO TRADE, 0 invariant violations. Telegram delivery, persistence, background workers and exchange order execution were disabled. This validates pipeline invariants for that sample only, not profitability or current-main behavior.
- Hosted Bybit validation `49882198035` is in progress; no result is claimed until it finishes and its artifact is reviewed. The earlier hosted run `49878450737` failed before symbol analysis with HTTP 403.
- The full audit must inventory and compare user-owned files, including logs and data, without printing secret contents or deleting user data. Only runner internals, credentials and generated caches may be excluded from appropriate reports; no unknown files may be removed.
- Historical QQQUSDT SHORT replay, predictive performance, live Telegram delivery test and 24/7 soak remain NOT VERIFIED. Production certification is withheld.



## Latest repository and Codespaces audit status — 16 December 2026

Current repository baseline before this documentation correction: `de598570428eab2081dca729bf55be7e604925f1`.

- Main regression run `49882198197`: PASS — compile and undefined-name checks passed; 267 tests passed, 10 skipped. Follow-up PR regression runs `49882704231` and `49882992146` also completed successfully; 267 tests passed, 10 skipped.
- The completed self-hosted Bybit validation `49876774398` actually ran on Codespaces runtime revision `4696fde34947c1a0f5838ebfab0247840b4f55b4` (confirmed by the job log's VALIDATION_HEAD), not `daca42f`. It produced 30 reports across 3 cycles, 2 final approvals (SOXLUSDT LONG and SOXSUSDT SHORT), 28 rejected/NO TRADE and 0 invariant violations. Telegram delivery and exchange orders were disabled. This is a pipeline sample, not a profitability test.
- Current Codespaces apply run `49883657468` is queued for repository revision `de598570...`. No final apply manifest, live Git HEAD, exact file-hash comparison, full workspace inventory, post-sync compile/test result or final clean tracked Git status is yet confirmed for this revision.
- Self-hosted market validation run `49878242401` is still in progress. Its event SHA is older; do not treat it as current-main evidence until its log's actual VALIDATION_HEAD and final artifact are inspected.
- Hosted Bybit run `49882198035` failed before symbol analysis: all three cycles received HTTP 403 from the public dynamic-universe request, produced zero reports and used no fixed-symbol fallback. This is an external access failure, not a signal-quality result.
- The repository contains 55 tracked files, 9 Markdown documents and 1 master-spec TXT. The tracked tree has no zero-byte files or identical Git blobs. The master Markdown/TXT pre-check finds all 14 numbered sections (including 6.1), all headings and required trading anchors in both copies. Full live-Codespaces hash and document checks remain pending.
- PR #43 added exact-SHA Codespaces apply, safe Git HEAD/index alignment after backup, stale-snapshot protection, full inventory/hash checks, master MD/TXT parity and post-apply market validation. The full-audit workflow's redundant malformed shell echo is corrected in this update.
- Preserve databases, logs, `1.txt`, news archive, credentials, Runner internals, backups and unknown/untracked user files. Only generated caches and individually confirmed obsolete bootstrap artifacts may be removed after identity checks. No unnecessary tracked source file has been identified for deletion.
- The QQQUSDT SHORT incident is confirmed in `1 (8).txt`: the signal was approved and delivered; Entry 631.33, SL 631.90, TP1 628.82, TP2 626.97, TP3 624.57, reported R/R 1.6024; a bullish-against-SHORT account-ratio warning (1.58398) and weak-volume warning were present; a later SL_HIT was logged at Mark 632.51. The complete user-fill/post-entry chronology is not established, so this single loss does not justify silently changing the derivatives threshold.
- Historical QQQUSDT causal replay, out-of-sample predictive performance, live Telegram delivery retest and 24/7 soak remain NOT VERIFIED. Production certification remains withheld.

