# CURRENT VERIFIED BASELINE — 17 DECEMBER 2026

- Repository: `LucketMan/KRYPTOMAN`; active branch: `feat/1m-impulse-forecast-entry`.
- Verified baseline before this documentation-only refresh: `32dbd77b1cd5ce419c05f0163e8376e236fa743c`.
- Codespaces sync/audit run `50115691571`: SUCCESS; live Codespaces branch and HEAD matched this commit exactly.
- Codespaces audit: 66 tracked files, missing 0, different 0; 13 tracked MD/TXT documents inventoried. Existing untracked runtime files, `1.txt`, `artifacts/`, logs, SQLite/state files, Runner files and secrets were preserved.
- Live Codespaces checks: Python 3.14.2; compileall PASS; pytest 308 passed, 10 skipped, 14 subtests passed; master MD/TXT section/anchor audit PASS; `import main` PASS; tracked worktree clean.
- GitHub Actions on this baseline: focused regression run ID `50115702131` SUCCESS; position-risk regression run ID `50115702024` SUCCESS.
- `main` remains unchanged at `f516c9c62ead8dae5ba22257a661780a06594075`. PR #54 is OPEN, DRAFT and UNMERGED.
- Remaining release gates: out-of-sample predictive-quality evaluation, controlled Telegram delivery, fresh read-only Supabase verification, Order Book legacy-score equivalence review and sustained 24/7 soak. Passing tests and synchronization do not prove profitability or production readiness.
- No automatic exchange orders, wallet access, automatic sizing/leverage, or automatic position closing.
- Normative rule: `MASTER_TRADING_SPEC.md` and `MASTER_TRADING_SPEC.txt` are the sole controlling trading specification. Other documents may describe implementation, operations, tests or historical evidence, but must not add, weaken or contradict trading requirements. Older dated status snapshots below are historical and superseded.
- This is the verified baseline immediately before this documentation-only refresh. The new documentation commit must be re-synchronized and re-audited before its own HEAD is called verified.

---


## АКТУАЛЬНЫЙ СТАТУС — 17 ДЕКАБРЯ 2026

- Репозиторий: LucketMan/KRYPTOMAN. Рабочая ветка: feat/1m-impulse-forecast-entry. PR #54 остаётся Draft и НЕ объединён. main не изменён: f516c9c62ead8dae5ba22257a661780a06594075.
- Последний проверенный runtime/source HEAD: 93d236cb9f586e4c614e1308e53447da6d8183e4. После него были только документационные коммиты; торговый Python-код не менялся.
- GitHub Actions на проверенном HEAD 288486f2: focused regression run #270 — 308 passed, 10 skipped, 14 subtests passed; Position Risk and Reversal run #329 — 272 tests passed, 10 skipped. Python compile и Ruff undefined-name checks прошли; DECISIONS self-tests прошли.
- Последний завершённый live Codespaces audit: sync run #231 (ID 50114456299) на HEAD 288486f211983cea1401a2713f56003cc8864cb5 — SUCCESS. 66 tracked files: MISSING 0, DIFFERENT 0; compileall, import main, полный pytest 308 passed / 10 skipped / 14 subtests и MD/TXT section-anchor audit прошли. Существующие 1.txt, artifacts/, логи, runtime state, SQLite, secrets и Runner-файлы сохранены.
- MASTER_TRADING_SPEC.txt приведён к содержанию MASTER_TRADING_SPEC.md в plain-text формате; нумерация разделов сохранена как РАЗДЕЛ. Явно зафиксировано, что лимитный ордер вручную выставляет только пользователь, а агент не создаёт, не изменяет и не отменяет биржевые ордера.
- Этот статусный блок фиксирует проверку на HEAD 288486f2. Настоящее документационное обновление само создаёт новый commit и запускает повторную синхронизацию; результат проверки нового SHA в этом блоке заранее не заявляется.
- Оставшиеся release gates: исторический QQQUSDT replay; out-of-sample оценка точности импульсов/зон и TP1-before-SL; контролируемая проверка Telegram delivery; read-only проверка Supabase; сверка Order Book legacy scoring с эталоном; длительный soak test 24/7.
- Offline tests и синхронизация не доказывают прибыльность, реальную доставку Telegram или production reliability. Не заявлять production-ready и не использовать для реальных торговых решений до закрытия release gates. Автоматическое исполнение ордеров запрещено.

# KRYPTOMAN — 17 December 2026 master-spec compliance matrix

Controlling source: [MASTER_TRADING_SPEC.md](MASTER_TRADING_SPEC.md). The plain-text equivalent is [MASTER_TRADING_SPEC.txt](MASTER_TRADING_SPEC.txt).

| Requirement | Implementation / verification |
|---|---|
| Dynamic top-10 Bybit USDT perpetual universe | Implemented: turnover, spread, executable depth, OI notional and activity ranking; no fixed-list fallback. |
| Eight configured timeframes | Implemented: 1m, 5m, 15m, 30m, 1h, 2h, 4h, 1d. |
| 1m impulse forecast / 1d context only | Feature branch implementation: 1m predicts counter-direction impulse target + invalidation from validated structure/liquidity and ATR, sends one-shot PREPARED ENTRY ZONE / ENTRY ZONE APPROACHING / CANCELLED, then requires a later closed 1m pullback confirmation before the final MTF gates can pass. 1m does not vote in the five-family direction consensus. Regression/Codespaces parity pending. 1d remains context-only. |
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
| Opposing CHoCH veto | 30m/1h/2h/4h individually veto; both 5m and 15m together veto. 1m CHoCH is used within the separate impulse/pullback lifecycle, without adding a five-family vote or standalone MTF veto; 1d is context only. |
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

- Repository audit/workflow revision: `de598570428eab2081dca729bf55be7e604925f1` (PR #43 merged). Runtime source revision: `e936f153f28b784f3a2c2bcc18666c7188aa485c`; preliminary-warning diagnostics only, no trading-gate changes.
- Regression: **PASS** — main run `49882198197` and PR #43 run `49882704231`; both passed compilation and undefined-name checks with 267 tests passed, 10 skipped.
- Self-hosted fresh Bybit validation `49876774398`: **PASS for pipeline invariants** on prior runtime revision `4696fde` — 3 cycles × 10 symbols, 30 unified reports, 3 distinct closed 5m timestamps, 2 final approvals, 28 rejected/NO TRADE, zero violations. Telegram and orders disabled. This is not a profitability test and predates `e936f15`.
- Hosted Bybit validation `49882198035`: **FAIL / external access** — public dynamic-universe request returned HTTP 403 in all 3 cycles before symbol analysis; zero reports. Fixed-symbol fallback remains prohibited.
- Codespaces apply `49883657468` is queued for repository revision `de598570`. Finalization, live hash audit, complete workspace inventory, post-sync tests and final Git status remain pending. A new self-hosted market validation is configured after finalization.
- Snapshot `49876269607` copied 49 safe files but its manifest records old revision `080d5565e9435614287e40bcd62e868d9417025e`; the snapshot branch is stale and must not be merged into main.
- Main contains 55 tracked files, 9 Markdown documents and 1 master-spec TXT. Master MD/TXT numbered sections and required trading concepts match; full Codespaces audit enforces parity.
- Historical QQQUSDT log confirms an approved/delivered SHORT later reached SL_HIT; an opposing long/short-ratio warning was non-blocking. Full replay remains incomplete; no threshold change is justified from one trade.
- Historical QQQUSDT replay, predictive performance, live Telegram/Bybit incident replay and 24/7 soak remain **NOT VERIFIED**. Production certification withheld.

## CURRENT AUDIT STATUS — 17 DECEMBER 2026

Canonical GitHub main commit: faa6e450cc7d54b6f81d872f55ff30bebd229bb6.
Codespaces finalization run 50009253567 completed successfully: the live workspace was fast-forwarded to current main, its HEAD matched the repository, and the tracked working tree was clean. The run preserved the untracked artifacts/ directory and backups, removed only confirmed obsolete workflow copies and the legacy KRYPTONITE archive, and did not start or stop KRYPTOMAN.
Post-sync compileall and offline regression suite passed: 257 passed, 10 skipped, 14 subtests. Read-only Telegram identity/private-destination and Supabase connection/schema/read-permission preflights passed without sending a Telegram message or modifying database data.
The full live audit run 50009342516 is still QUEUED. Fresh Codespaces snapshot runs 50009595335 and 50010255406 are also QUEUED; no new artifact has yet been produced after the latest synchronization.
Last available snapshot: run 49876269607, artifact 17036288057, captured 16 December 2026. Its source compiles and its offline unittest suite passes: 262 passed, 10 skipped. Comparing the snapshot's 42 shared tracked source/test/document files against current main gives 28 exact Git-blob matches and 14 differences, with no missing shared paths. This proves that artifact is older than current main and must not be used as the current live-workspace hash audit.
The old snapshot contains separate operator logs 1.txt and один.txt. Both were preserved; neither is source code or a proven disposable duplicate. No credential, runner, service, database, backup or user-log files were deleted during this audit.
Master trading spec Markdown/TXT copies carry the same policy and current-status text; TXT numbered sections use explicit РАЗДЕЛ/ПОДРАЗДЕЛ labels for the audit validator. No filter was loosened and no trading thresholds were changed as a result of offline tests.
Still NOT VERIFIED: full current Codespaces safe-file inventory/hash parity from a fresh artifact, historical QQQUSDT loss replay, predictive signal-quality and TP1-before-SL statistics, controlled live Telegram/Bybit incident replay, fresh market validation (the hosted attempt failed before analysis with Bybit HTTP 403), 24/7 soak, and legacy Order Book score equivalence.
No real-money execution or production certification is approved. Do not start MAIN until remaining release gates are complete.


## CURRENT AUDIT STATUS — 17 DECEMBER 2026 (LIVE UPDATE)

- Canonical GitHub `main` is commit `383c6d6d4e3f70d96dc1942fda93f7c35145b343`. The diff from its immediate audited parent `239af35672120bcc5c02f63a6907e1fbe4281c5a` is workflow-only; no trading/runtime source, tests, or trading thresholds changed in that commit.
- Full Codespaces audit run `50011428980` and Codespaces apply/sync run `50011488318` are queued. Latest snapshot run `50012558374` is also queued on the self-hosted Linux x64 runner; GitHub has not assigned a runner (runner ID 0, no runner name/steps). Therefore there is no fresh snapshot artifact and current Codespaces-to-main exact file/hash parity is NOT VERIFIED.
- The prior completed audit `50011310186` was on parent commit `239af356`: it reported safe source hashes MISSING 0 / DIFFERENT 0, clean tracked worktree, compile/import pass, and 257 passed / 10 skipped / 14 subtests. It is not a new verification of commit `383c6d6` or the current live workspace.
- Master spec Markdown and TXT are present and contain matching controlling trading rules; both include older status history. This entry supersedes earlier workspace/snapshot status claims for 17 December. Do not treat queued jobs as completed, and do not claim the Codespace has been changed by this chat until an apply run or fresh artifact proves it.
- Current release gates remain open: fresh workspace inventory/hash parity, fresh post-sync tests, historical QQQUSDT loss replay, measured signal quality and TP1-before-SL statistics, controlled live Telegram/Bybit incident replay, successful fresh market validation, sustained 24/7 soak, and Order Book legacy-score equivalence. No production certification; do not start MAIN for real-money decisions.


## Repository revision clarification — 17 December 2026

The trading/runtime source baseline audited here is commit 383c6d6d4e3f70d96dc1942fda93f7c35145b343. The subsequent audit-status documentation commits change documentation only; they do not alter Python runtime code, tests, trading logic or thresholds. GitHub main now contains those documentation updates. The self-hosted Codespaces audit/apply/snapshot jobs remain queued and the live workspace is not yet verified against the updated repository.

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

---

## Latest verification state

HISTORICAL VERIFIED STATUS — 17 DECEMBER 2026 (baseline bf061c12; superseded by later repository state)

Canonical repository: LucketMan/KRYPTOMAN, branch main.
Source commit in that historical audit: bf061c12af0939d02f2bf53a83bf5711c8da9810.
Codespaces Apply run 50024129698 and Finalize run 50024403331 completed successfully on this commit. Full live Codespaces audit run 50024403302 completed successfully on the same commit.
At the time of that historical audit, live Codespaces HEAD and reference main HEAD both equalled bf061c12af0939d02f2bf53a83bf5711c8da9810. Safe tracked-source comparison: MISSING 0, DIFFERENT 0; SOURCE_HASH_COMPARISON=PASS; TRACKED_WORKTREE=CLEAN. Twenty-four extra untracked/local runtime files were preserved; they include SQLite databases, runtime state, market/news archives, logs, artifacts and Runner templates. They are not repository-source discrepancies and were not deleted.
Python compileall passed. Main-module import passed. Offline regression suite: 258 passed, 10 skipped, 14 subtests passed. Master trading specification Markdown/TXT alignment, numbered sections and current-status parity passed.
Fresh source-only Codespaces snapshot artifact: run 50024403302, artifact 17101088232, 668,374 bytes, 59 tracked source files. Runtime data, databases, logs, artifacts, secrets and Runner internals were excluded from the artifact and preserved in the live workspace.
Runner maintenance completed successfully. No project caches, stale workspaces or old diagnostic logs needed removal during this audit; zero bytes were removed by that run.
A duplicate full-audit run 50024467960 remains queued and is redundant; the completed audit above is authoritative for this commit. Fresh live-market validation run 50024403397 was still in progress at the time of this documentation update; its result must be checked separately.
NOT VERIFIED / RELEASE GATES: historical QQQUSDT loss replay against complete post-entry candles; out-of-sample predictive performance and TP1-before-SL statistics; controlled live Telegram/Bybit incident replay; successful fresh-market validation on the latest source; sustained 24/7 soak; and equivalence of the Order Book legacy scoring to the user's reference implementation.
Offline tests and a clean source sync do not prove profitability or production reliability. No production certification or real-money trading approval is claimed. Do not start MAIN as a production trading service until the remaining release gates are completed.


## HISTORICAL CODESPACES AUDIT SNAPSHOT — 17 DECEMBER 2026 (14:36 CET)

Repository main at the time of that historical snapshot: `7fde37746566bb8cf6db816315a29a462b952991` (`docs: remove stale deployment notes and align audit references`). GitHub Apply run `50025840006` completed successfully on this exact SHA using self-hosted Runner `codespaces-696613`. Its logs confirm that 59 safe tracked project files were applied in place, live Codespaces Git HEAD was set to this SHA, core Python modules compiled, and the offline suite passed: 258 passed, 10 skipped, 14 subtests passed. The workflow did not start or stop MAIN. It preserved .git, secrets, Supabase/database data, project logs/artifacts, virtual environments, Runner installation and caches; no full-project backup was created. Only regenerable project caches were removed.

The automatic Finalize, Full Audit and Fresh Market Validation workflows for this SHA were SKIPPED because this Apply run did not invoke the Finalize workflow. Therefore, a fresh live-workspace file inventory/hash audit and latest-SHA market validation have not yet been completed by those workflows. Do not label the full Codespaces audit as PASS solely from Apply.

The previous fresh public Bybit validation run `50024403397` completed successfully on runtime baseline `bf061c12af0939d02f2bf53a83bf5711c8da9810`. That baseline's Python runtime and trading logic are unchanged in `7fde377`; the later commits are documentation/workflow maintenance. Report: 3 cycles, 12 symbols, 30 market reports, 4 directional candidates, 1 signal candidate and 1 final approved scenario; 29 no-trade/rejected, zero validation violations, 0 exchange orders, and 0 Telegram notifications (dry-run suppression). This is a smoke test of the pipeline, not evidence of signal profitability or live Telegram delivery.

RELEASE GATES STILL OPEN: fresh safe-file/hash audit against this exact SHA; historical QQQUSDT loss replay against complete post-entry candles; out-of-sample predictive performance and TP1-before-SL statistics; controlled Telegram delivery and incident replay; sustained 24/7 soak; and equivalence of Order Book legacy scoring to the user's reference implementation. Offline tests and a successful dry-run do not certify profitability or production reliability. No real-money production approval is claimed.


## Pullback entry + Telegram lifecycle implementation update — 17 Dec 2026

The feature branch now carries confirmed 1m swing pivots from the actual timeframe analysis into the existing mtf_structural_levels report (swing_lows_1m / swing_highs_1m). _pullback_entry_candidates() consumes those levels only when the conservative countertrend-pullback context is validated; 1m pivots do not participate in direction votes. Existing S/R and Fibonacci candidate selection, structural SL/TP, fees, net R/R and final approval remain in force.

The existing one-shot scenario lifecycle alert ENTRY_APPROACH now includes current price and entry-zone bounds/reference price in the Telegram compact message. The runtime already tracks approach-notified state durably, and confirmed-position monitoring already emits one-shot TP1/TP2/TP3 crossing events after a fresh Last Price is observed on the unhit side. These are market-price observations, not proof of Bybit order fill or closure. No private API or order execution was added.

Regression coverage was extended in the existing pullback test module for the real MTF 1m pivot keys and Telegram approach-alert details. This change was merged to main at commit 770166931be88864a28cb0743ee5ebf569330691 on 17 Dec 2026. Regression workflow and Codespaces Apply/synchronization workflows completed successfully for that exact merge SHA. The fresh public-market dry-run is being validated separately; do not treat source sync or regression tests as proof of profitability or production reliability. Do not start MAIN as a production service solely on these results.


## 17 December 2026 — 1m impulse forecast release status

| Requirement | Implementation / verification |
|---|---|
| 1m impulse direction + structural target + invalidation | Implemented in feature branch helper `impulse_forecast.py`; requires validated 1m report, confirmed local structure/liquidity levels and ATR noise buffers. Missing target/invalidation fails closed. |
| Prepared opposite-side entry zone before target | Integrated into existing MAIN scan; downward impulse prepares LONG, upward impulse prepares SHORT; Telegram event is deduplicated and includes target, entry zone and invalidation. |
| Zone approach / touch / pullback | One-shot approach status; touch only arms the watcher; the in-progress touch candle is excluded; the first subsequent closed 1m candle must close beyond the touch candle's high (LONG) or low (SHORT) and beyond the zone boundary before state becomes CONFIRMED. |
| Invalidation / changed forecast / expiry | Pending zones cancel on invalidation break, changed impulse direction, materially revised target/invalidation, loss of senior MTF context or expiry. |
| Final signal authorization | Final quality gate requires matching CONFIRMED 1m state plus all existing 4/5, primary 5m/15m Participation, 5m/15m/30m, senior structure, cost-aware TP and risk checks. |
| Telegram final card | Final approved cards are labelled LONG CONFIRMED / SHORT CONFIRMED; no order is placed or fill inferred. |
| Regression | Added mirrored LONG/SHORT, no-touch/expiry, invalidation, no-pullback, changed-direction and Telegram payload tests. GitHub Action result must be green before claiming verified. |
| Codespaces parity | NOT VERIFIED for this feature-branch HEAD. Do not claim Codespaces contains the new helper until the self-hosted apply/finalize/hash audit completes. |
| Merge / production | PR remains draft and unmerged. No production certification or profitability claim. |


## 17 December 2026 — current 1m forecast integration checks

| Requirement | Current branch implementation / evidence |
|---|---|
| 1m aggressor-flow context | MAIN supplies the existing public recent-trade snapshot to 1m (60s), 5m and 15m (300s) microstructure windows; the DECISIONS Participation family still accepts only fresh validated aggressor flow. |
| Warning fade after target | Active watcher survives disappearance of the original 1m warning after target touch while senior MTF context remains valid; changed impulse or MTF conflict cancels. A dedicated regression covers warning fade followed by a confirmed pullback. |
| Stale 1m timing feed | Missing/invalid 1m timing report or unavailable current price cancels an active prepared zone and queues a deduplicated cancellation event. |
| Final entry integration | CONFIRMED forecast zone is copied into existing pullback-entry context; exact prepared 1m low/high/midpoint and 1m approach buffer are preserved (no 5m-ATR re-sizing); forecast invalidation accompanies structural SL; legacy duplicate ENTRY_APPROACH is suppressed; existing final quality, structural SL/TP, fees, net-RR and risk gates remain unchanged. |
| Action regression | Workflow now compiles runtime files and executes Participation, pullback-entry and impulse-lifecycle tests. Latest green run #19 predates this workflow update; fresh run pending. |
| Codespaces exact parity | NOT VERIFIED for the current feature branch. The self-hosted runner's checkout path is under _work and does not prove the user's live project-root source hashes. |

PR #54 remains draft and unmerged. Repository main HEAD remains f516c9c62ead8dae5ba22257a661780a06594075. No live trading or profitability claim is made.


| Requirement | Current branch implementation / evidence |
|---|---|
| Correct mirrored invalidation | LONG invalidation is below the lower target; SHORT invalidation is above the upper target. Regression tests verify both directions and ensure the normal pullback path remains valid. |
| Forecast accuracy statistics | Per-symbol persisted counters record prepared forecasts, target hits, pullback confirmations, cancellations and cancellation reasons; target-hit and post-target pullback rates are derived. |
| Telegram lifecycle payload | Regression verifies PREPARED ENTRY ZONE includes symbol, opposite entry direction, impulse direction, target range, entry zone, invalidation and advisory-only status; cancellation title explicitly says CANCELLED. |


| Requirement | Current branch implementation / evidence |
|---|---|
| Intrabar zone lifecycle | Fresh live Last Price is checked before closed-candle deduplication: approach notice is one-shot, zone touch arms WAITING_FOR_PULLBACK only, and live invalidation cancels immediately. Closed-candle OHLC remains a second check. Same-candle LONG/SHORT tests cover these paths. |


## 17 December 2026 — latest 1m lifecycle status

| Requirement | Current branch implementation / verification |
|---|---|
| Forecast before target | Existing MAIN pipeline calls impulse_forecast.py from validated 1m reports; structural/liquidity target and ATR range required. |
| Opposite prepared zone | LONG forecasts a downward 1m impulse and prepares LONG; SHORT forecasts upward impulse and prepares SHORT. Missing target/invalidation fails closed. |
| Live monitoring | Fresh Last Price checks approach, touch and invalidation before closed-candle deduplication. Touch only arms WAITING_FOR_PULLBACK. |
| Pullback confirmation | The touch candle is excluded; the first subsequent closed 1m candle must show directional follow-through beyond the touch candle's high (LONG) or low (SHORT). Final MTF, 4/5, temporal, risk, structural SL/TP and Net RR gates remain unchanged. |
| Telegram and statistics | Prepared/approaching/cancelled events are formatted; per-symbol target/pullback/cancellation statistics persist. User execution remains manual. |
| Latest verification | Focused regression run #259 on code commit ee35f64: 308 passed, 10 skipped, 14 subtests; DECISIONS self-tests passed. Position Risk and Reversal rerun #318 pending. Last confirmed Codespaces sync: 4e41d1e (compile/hash passed, full pytest not run); current exact root SHA and full live pytest/doc audit remain pending. PR #54 draft/unmerged; main unchanged. |


| Requirement | Current branch implementation / evidence |
|---|---|
| 1m is not an MTF veto | Unvalidated 1m counter-moves are warnings only: they do not veto senior MTF direction or trigger last-stage Telegram suppression; they simply cannot create a prepared zone. Final entry still requires a valid forecast lifecycle. Regression test guards against reintroducing the veto. |
