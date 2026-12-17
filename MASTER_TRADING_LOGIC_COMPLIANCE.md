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


# CURRENT REPOSITORY / CODESPACES STATUS — 17 DECEMBER 2026

> This is the authoritative status snapshot for this branch. Older dated status notes below are historical records and are superseded where they conflict with this snapshot.

- Repository: `LucketMan/KRYPTOMAN`; branch: `feat/1m-impulse-forecast-entry`; current HEAD: `3cdfb4c25c29b1507807fb55837b621200475ed5`.
- Codespaces self-hosted sync/audit run #233 (`50115136516`) completed SUCCESS on this exact HEAD. Its steps passed: exact feature checkout, safe fast-forward of `/workspaces/KRYPTOMAN`, Python compilation, tracked-file hash/inventory audit, full regression plus master MD/TXT audit, safe cache/runner maintenance, and final exact-HEAD/artifact-preservation verification.
- Codespaces audit compared 66 tracked files; the workflow's hash/inventory step completed successfully. Existing user artifacts and runtime data are preserved; no project files were deleted as part of this status update.
- GitHub Actions focused regression run #272 (`50115147899`) and Position Risk and Reversal run #331 (`50115147712`) both completed SUCCESS on this exact HEAD.
- `main` remains unchanged at `f516c9c62ead8dae5ba22257a661780a06594075`. PR #54 remains OPEN, DRAFT and UNMERGED.
- Release gates still open: historical/out-of-sample predictive performance, controlled live Telegram delivery, fresh read-only Supabase connectivity, legacy Order Book score-equivalence review, and sustained 24/7 soak. Green CI and source synchronization do not establish profitability or production readiness.
- No exchange order execution, wallet access, automatic position sizing, leverage selection, or automatic position closing is permitted.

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

# KRYPTOMAN — MASTER TRADING LOGIC & SYSTEM REQUIREMENTS

**Controlling specification:** 17 December 2026  
**Market:** Bybit USDT Perpetual · **Mode:** 24/7  
**Internal decision output:** LONG / SHORT / NO TRADE. **Telegram trade cards:** LONG / SHORT only; NO TRADE and unqualified candidates remain internal and are never sent.

## 1. Dynamic universe
Select up to 10 suitable linear USDT perpetuals dynamically from the active exchange universe. Rank by 24h turnover, spread, executable top-of-book depth, open-interest notional, activity and volatility. Reject stale ticker data, missing executable depth, insufficient liquidity, or unusable mandatory candle history. Do not silently fall back to a fixed symbol list.

## 2. Timeframes
Use 1m, 5m, 15m, 30m, 1h, 2h, 4h and 1d. The 5m/15m/30m frames form the mandatory intraday directional agreement. Both closed 5m and 15m must independently confirm Trend, Momentum and Participation in the same direction. At least two available senior frames among 1h/2h/4h must support the candidate, including 1h or 4h; two senior frames opposing the candidate are a hard veto. MTF weights prioritize 1h/2h/4h over 5m/15m. 2h adds context and can carry a structure veto. 1m is a structural impulse-forecast and pullback-timing engine, not a five-family direction vote. It may send prepared/approaching/cancelled zone states only when the senior MTF context supports the opposite trade direction; raw EARLY/DEVELOPING observations remain internal. A qualified opposite-side event blocks a conflicting candidate: either at least two independent families with score margin >=0.5 plus structural/participation/volatility evidence, or at least three families with margin >=1.0, a same-direction closed candle, RSI (>=55 LONG / <=45 SHORT) and confirming MACD histogram. Active warning state is checked again immediately before Telegram scenario enqueue and remains active until two clear 1m closes. It never creates an entry signal. 1d is global context only and never votes or vetoes an otherwise qualified intraday setup.

## 3. Five independent technical families
Every indicator belongs to one family only; correlated indicators cannot create extra votes.

| Family | Maximum |
|---|---:|
| TREND — EMA20/50/200, Supertrend, ADX, DI | 2.5 |
| MOMENTUM — RSI, MACD, Stochastic | 2.0 |
| VOLATILITY / LOCATION — Bollinger, VWAP, ATR context | 2.0 |
| STRUCTURE — HH/HL/LH/LL, BOS, CHoCH, MSS, S/R | 2.5 |
| PARTICIPATION — volume, relative volume, buyer/seller activity | 1.0 |
| **Total** | **10.0** |

A signal requires at least 4 of 5 families aligned to the same side. Each qualifying family must have directional support on at least two intraday frames.

## 4. Mandatory signal gates
All conditions must pass; otherwise return NO TRADE:
- Valid, fresh, non-stale required market data. Missing/stale values are excluded, never converted into neutral evidence.
- At least 4/5 independent families align to the same direction.
- Each counted family confirms on at least two intraday timeframes.
- 5m, 15m and 30m agree directionally.
- Both closed 5m and 15m independently confirm Trend, Momentum and Participation for the same side; missing/neutral confirmation means NO TRADE.
- At least two senior frames among 1h/2h/4h support the candidate, including 1h or 4h; senior majority opposition means NO TRADE.
- At least 1h or 4h supports the candidate.
- Two consecutive, distinct, contiguous, completed 5m candles confirm the same direction.
- No critical structural contradiction.
- A justified entry zone and explicit entry confirmation exist.
- Structural SL and three ordered structural targets exist.
- Net R/R to TP2 is at least 1.50 after costs.

Opposing CHoCH on any of 30m, 1h, 2h or 4h blocks a new scenario. Opposing CHoCH on both 5m and 15m also blocks it. A 1m or 1d CHoCH is context only.

## 5. Entry, stop and targets
Entry must be justified by confirmed Support/Resistance or Fibonacci structure; no price-only/ATR placeholder entry. SL uses structural invalidation, swing structure, ATR/noise buffer and liquidity context. If no confirmed structural invalidation pivot exists, reject the setup; ATR may only add a buffer, never act as a standalone stop. TP1/TP2/TP3 must be real opposing structural objectives (S/R, swing pivots or Fibonacci extensions), not synthetic ATR/R-multiple targets.

Minimum underlying-price travel after conservative tick rounding: TP1 0.30%, TP2 0.50%, TP3 1.00%. These are floors, not fabricated target prices. Include taker fees, slippage and the current funding rate. If funding is unavailable/invalid, structural entry is missing, any target is missing, or net TP2 R/R is below 1.50, reject the setup. A position TP_HIT alert requires the monitor to observe a fresh Last Price on the unhit side of that target, followed by a later quote crossing it. If the first quote is already beyond the target, suppress the immediate alert until price returns to the unhit side and crosses again. Mark Price alone never confirms a TP. Position TP monitoring must validate target geometry against the actual user-reported fill and require a first fresh Last Price observation on the entry side before a later TP crossing can fire.

## 6. Profit protection
Track actual entry, gross/net price movement, current and peak PnL, R multiple and maximum favorable price. Begin profit-protection evaluation after approximately +2% favorable underlying-price movement. A giveback alert requires a material net retracement plus a fresh technical threat, such as opposing 5m aggressor flow, an opposite CHoCH, or developing reversal evidence; it is a profit-protection notice, not a directional reversal or a command to close. Aim to warn while approximately 1–1.5% of the move may remain; this is a target, not a guarantee. Price giveback without a technical threat must not create noise. Alert only: never close a position or modify SL automatically. Deduplicate warnings.

## 7. Position lifecycle
A signal is not a position. Telegram first offers **ОТСЛЕЖИВАТЬ СИГНАЛ**; the user then receives **ОТКРЫЛ СДЕЛКУ**. Only after an explicit user confirmation and the actual fill price does MAIN create a unique position ID and start monitoring. Support multiple simultaneous positions on different symbols, but only one user-confirmed OPEN position per symbol. After actual fill confirmation, exclude that symbol from all new LONG/SHORT entry signals until user-confirmed closure. Continue the existing position monitor and risk/reversal alerts; do not convert reversal evidence into a new entry signal. Stopping monitoring does not close the exchange position and does not unlock the symbol for new entry signals.

Separate market-activity emergencies from directional reversal warnings. Emergency risk alerts cover repeated stop breaches, severe or repeated adverse price impulses, persistent spread blowouts, and persistent top-of-book depth collapse. Reversal warnings must not be generated from pre-entry candles, a lone 1m direction, or one isolated indicator. Before entry, 1m forecasts the counter-direction impulse target and invalidation from validated local structure/liquidity and ATR. A downward impulse prepares LONG; an upward impulse prepares SHORT. A prepared zone is advisory, deduplicated and sent before target touch; approach is one-shot. Touch alone never confirms entry. The touch candle is excluded. The first subsequent closed 1m candle must show a directional body and close beyond the touch candle's high (LONG) or low (SHORT) before existing MTF/family/structure/financial/risk gates can issue the final signal. Loss of senior support, changed impulse, invalidation, stale data or expiry cancels the zone. Raw EARLY/DEVELOPING observations remain local diagnostics and are not sent. Suppression is enforced in both main.py (no queueing) and telegram.py (gateway rejects MARKET_EARLY_WARNING before message creation). The active opposite-side veto remains checked before normal LONG/SHORT Telegram enqueue and clears only after two clean closed 1m candles. Require fully formed 5m and 15m candles whose open timestamps are after the actual fill (a candle that started before the fill is not post-entry evidence); EARLY and DEVELOPING reversal stages are internal diagnostics only and are never delivered to Telegram. A user-facing reversal warning requires full opposite MTF consensus (state OPPOSITE_CONFIRMED) on fresh, fully closed post-entry 5m/15m candles. MARKET_UNCLEAR, one-frame opposition, isolated indicators and cancelled developing evidence never generate exit warnings. Reversal state may advance, confirm, or clear only on a new closed 5m/15m primary snapshot; a new 1m candle alone cannot advance or clear it. telegram.py independently rejects EARLY_REVERSAL_WARNING, reversal-related EXIT_WARNING and any REVERSAL_WARNING lacking explicit CONFIRMED + OPPOSITE_CONFIRMED payload evidence. A distinct ENTRY_QUALITY_WARNING remains deliverable when the user's actual fill differs from the planned entry/SL/TP geometry.

A single position-linked reversal-only scan is the sole exception to the open-symbol scanner block. It is queued only after the full MTF consensus confirms the opposite direction using post-entry 5m/15m confirmation. The scan is tied to the source position ID and may produce only the opposite direction. It does not permit a second simultaneous position: the user must manually close the original exchange position before considering the new scenario. No automatic close, order modification, or position flip is allowed.

## 8. Supplemental sources
Order Book, open interest, funding, blockchain, whales, news and other feeds are context only. They cannot independently create direction or replace the five technical families. The Order Book WebSocket collector is enabled as optional context; only fresh, synchronized, symbol-matched depth imbalance may feed bounded RISK assessment, never directional voting. Exact legacy-score equivalence remains pending comparison with the user's reference implementation. Optional source outages must not stop technical scanning; invalid core market data must block new entries.

## 9. Execution and runtime boundaries
Python-only deterministic decision logic. Public Bybit market data only. No LLM/Ollama/ChatGPT API in trade decisions. No private Bybit API keys, wallet access, automated execution, order modification, order closure, position sizing or leverage recommendation. User performs every real trading action.

## 10. Verification
Verify the full source tree, documentation and tests together. Run compile, offline regression/self-tests, scenario geometry tests, multi-position persistence tests, Telegram callback tests and historical/backtest quality checks. Do not call the system production-ready until live Telegram, Supabase and 24/7 runtime checks pass.


## 16 December 2026 — verified implementation update

The controlling Telegram policy now sends only qualified LONG/SHORT trade cards; NO TRADE remains internal. Open-position reversal alerts are delivered only after a fresh post-entry 5m/15m snapshot and full opposite MTF consensus (OPPOSITE_CONFIRMED). EARLY, DEVELOPING, MARKET_UNCLEAR and cancelled states are internal only; the Telegram gateway independently rejects unconfirmed reversal events.

Telegram Entry Zone, Stop Loss and TP1-TP3 now preserve up to 10 decimal places on low-priced contracts. The 1000PEPEUSDT formatting regression verifies the displayed Entry Zone 0.003536–0.003538 and exact price levels.

GitHub Actions:
- Run [49843993539](https://github.com/LucketMan/KRYPTOMAN/actions/runs/49843993539): 251 tests passed, 10 optional tests skipped.
- Run [49847102569](https://github.com/LucketMan/KRYPTOMAN/actions/runs/49847102569): 254 tests passed, 10 optional tests skipped.
- Codespaces apply run [49847270591](https://github.com/LucketMan/KRYPTOMAN/actions/runs/49847270591) copied all 52 tracked source files from main commit `e7251c1293091da4a773a002512b254c1dc9d59a`, compiled the core modules, and passed 244 tests, 10 skipped, 14 subtests. A backup was created before copying. The process inspection found no running KRYPTOMAN bot process or service; no process was stopped or started.

Historical signal replay, live Telegram delivery and sustained 24/7 quality remain unverified. Offline tests do not guarantee TP1 or certify production readiness.


Entry-quality warning is a separate event type from reversal/exit warnings. It must remain deliverable after a user-confirmed fill if the actual entry price invalidates or materially differs from the planned scenario; it does not recommend an automatic close and does not bypass the confirmed-only reversal rule.


Confirmation-button startup recovery is diagnostic and fail-safe: already-sent cards with an attached keyboard are counted as already_attached; legacy sent cards without reply markup are counted as legacy_missing_markup and are not given a detached keyboard; non-SENT cards are counted separately as not_sent. No orphaned confirmation button is sent.


## 16 December 2026 — primary impulse diagnostics and final-status consistency

- Final 5m/15m impulse gates are evaluated only on `MAIN_AGGREGATED` symbol reports. Per-timeframe reports remain preliminary and are not treated as final unified evidence.
- Missing 5m/15m frame data is reported separately from present-but-neutral or opposing family evidence. Missing/invalid fields remain fail-closed; no absent value is converted into confirmation.
- Added a final approval consistency guard: `signal_approved`, `final_approved`, validation status and scenario approval must all agree before a report can remain approved. Any mismatch is rejected and cannot be queued as a trade signal.
- The existing 4/5 family consensus, primary timeframe confirmations, two closed 5m observations, structural Entry/SL/TP requirements and Net R/R floor are unchanged. No filter was loosened.
- Added regression coverage for preliminary-vs-unified diagnostics and contradictory final/scenario approval flags.


## Latest regression update — 16 December 2026

- Valid weak/non-directional participation diagnostics are explicitly NEUTRAL, with no directional vote. Missing/invalid volume and trade-flow inputs remain missing and fail closed.
- The mandatory 5m/15m Trend, Momentum and Participation same-side confirmation remains unchanged; NEUTRAL cannot satisfy it.
- PR #23 merged into main at `7ed7c533970ca01ef604dea450faa18407215570`.
- GitHub run [49876190354](https://github.com/LucketMan/KRYPTOMAN/actions/runs/49876190354): compilation and undefined-name checks passed; 263 tests passed, 10 optional tests skipped.
- Codespaces synchronization of this merge is pending run [49876324319](https://github.com/LucketMan/KRYPTOMAN/actions/runs/49876324319); do not infer deployment from repository CI.
- Historical signal replay, measured predictive performance, live Telegram/Bybit event replay and sustained 24/7 operation remain unverified. The system is not production-certified.


## Repository state and outstanding workspace verification — 16 December 2026

- Current canonical main: `cf5253a8160d206fbd8e3a2ce6024116af879e88`.
- PR #23 participation diagnostics fix is merged; its regression passed compilation, undefined-name checks and 263 tests (10 optional skips). PR #26 documentation alignment is also merged and its regression passed.
- The latest source change `daca42f88514da8739438befd16dc626660d481d` improves three-cycle validation reporting and distinct closed-5m-candle checks without changing directional or quality thresholds.
- Codespaces apply run [49876962362](https://github.com/LucketMan/KRYPTOMAN/actions/runs/49876962362) remains queued. The active workspace must still be audited for MD/TXT differences, extra/missing files, compile/tests and Git status.
- Exact legacy Order Book score equivalence remains pending comparison with the user's reference implementation. Historical QQQUSDT replay and predictive performance remain unverified.


## Latest source update — 16 December 2026

- Current main: `4696fde34947c1a0f5838ebfab0247840b4f55b4`.
- PR #28 separates preliminary timeframe-local warnings from final unified MTF warnings. Stale preliminary WATCH/NO TRADE/DEVELOPING messages are retained in `preliminary_warnings` and removed from the final warning set only when the unified MTF and temporal decision is confirmed. Actual volume, source-quality and senior-context warnings remain.
- PR #29 normalizes numeric configured timeframe values and report labels before calculating MTF coverage; this changes reporting/validation only, not signal thresholds.
- Latest main regression run 49878242427 is in progress; latest fresh three-cycle Bybit validation run 49878450737 is in progress (hosted dry run).
- Codespaces apply is still queued for prior commit 7da1d38; current main 25de99f must be applied and verified separately. Historical QQQUSDT replay and predictive performance remain unverified.


## CURRENT AUDIT STATUS — 16 DECEMBER 2026

Repository audit/workflow revision: de598570428eab2081dca729bf55be7e604925f1 (PR #43 merged). Runtime source revision: e936f153f28b784f3a2c2bcc18666c7188aa485c; this revision preserves preliminary-warning diagnostics and does not change directional or quality thresholds.

- Latest main regression run 49882198197: compilation and undefined-name checks passed; 267 tests passed, 10 skipped. PR #43 regression run 49882704231 also passed all 267 tests (10 skipped).
- Latest self-hosted fresh Bybit validation run 49876774398: PASS for pipeline invariants on runtime revision 4696fde34947c1a0f5838ebfab0247840b4f55b4. Three cycles × 10 symbols = 30 unified reports; three distinct closed 5m timestamps; six directional candidate observations; two final approvals (SOXLUSDT LONG and SOXSUSDT SHORT); 28 rejected/NO TRADE; zero reported violations. Telegram delivery and exchange orders were disabled. This validates pipeline operation on that sample, not profitability or future signal accuracy.
- The live validation above predates runtime revision e936f15. A new self-hosted validation is configured to run after Codespaces finalization and has not yet completed on the latest source.
- Hosted Bybit validation run 49882198035: FAIL before symbol analysis in all three cycles; Bybit public dynamic-universe request returned HTTP 403, producing zero reports. This is an external-access failure, not a trading-logic pass/fail. A fixed-symbol fallback remains prohibited.
- Latest Codespaces apply run 49883657468 is queued for repository revision de598570. Finalization, live source-hash comparison, full Codespaces inventory, post-sync compile/tests, MD/TXT parity report and final Git status are still pending. Do not claim workspace synchronization until those checks finish.
- Snapshot run 49876269607 copied 49 safe files, but its manifest records old applied source 080d5565e9435614287e40bcd62e868d9417025e. The snapshot branch is not authoritative and must not be merged over main; the stale-snapshot guard is now in place.
- Repository inventory: 55 tracked files, including 9 Markdown documents and 1 master-spec TXT (requirements.txt is a dependency file, not a second specification). The Markdown/TXT master specifications have matching numbered sections and required trading concepts; the full Codespaces audit enforces this parity.
- Preserve databases, logs, ignored files, credentials, Runner internals, user-created files and backups. The audit reports protected runtime-directory counts without exposing their contents. Remove only generated caches and individually confirmed obsolete artifacts; do not delete unknown files.
- Historical QQQUSDT replay, out-of-sample predictive performance, live Telegram/Bybit incident replay and 24/7 soak remain NOT VERIFIED. Production certification remains withheld.

Earlier dated status blocks are historical records. This is the current authoritative status until a newer verified update supersedes it.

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

## Change record — Participation source integrity — 17 December 2026

- Corrected DECISIONS so candle-volume direction cannot cast a directional Participation vote without validated Bybit aggressor trade flow.
- Fresh aggressor delta is the only directional source for Participation. A candle-direction conflict with fresh flow withholds the Participation vote.
- Missing/insufficient flow is neutral and contributes no directional family vote; it is not silently converted into LONG/SHORT from candle colour.
- The four-of-five independent-family requirement and all MTF/structure gates remain unchanged.
- Added tests/test_participation_trade_flow.py for the above cases.
- Validation is pending GitHub Actions execution; do not describe the change as runtime-verified until the workflow result is green.


## 17 December 2026 — 1m impulse forecast / prepared entry / pullback gate

The feature branch `feat/1m-impulse-forecast-entry` adds `impulse_forecast.py` as a deterministic state-machine helper called by the existing MAIN scan. It consumes validated 1m reports and confirmed structural/liquidity targets with ATR buffers, persists state per symbol, and emits one-shot PREPARED ENTRY ZONE / ENTRY ZONE APPROACHING / CANCELLED Telegram events. The final signal-quality gate requires the matching forecast to reach CONFIRMED on the first subsequent closed 1m candle after the touch candle, with a directional body and a close beyond the touch candle's high (LONG) or low (SHORT) and beyond the prepared zone; all pre-existing 4/5, 5m/15m/30m, Participation, senior structure, cost-aware TP and risk gates remain in force.

Focused regression and Codespaces hash-parity execution are pending. This branch is not merged to main and is not production-certified. No order execution, private Bybit access, size or leverage selection was added.


## 17 December 2026 — 1m impulse lifecycle integration correction

- Fresh public aggressor trade flow is now supplied to 1m, 5m and 15m microstructure analysis (60-second window for 1m; 300-second window for 5m/15m). Directional Participation still requires validated trade prints and remains one independent family.
- Active prepared zones are not cancelled merely because the original 1m impulse warning fades after target touch. The pullback watcher remains active while MTF continuation structure is valid. Changed impulse direction, senior MTF conflict, invalidation, material target/invalidation revision, or missing/stale 1m timing data cancels the zone.
- After a closed 1m pullback confirms, MAIN transfers the forecast zone reference into the existing pullback-entry context. The final scenario preserves the exact prepared 1m zone bounds/midpoint and approach buffer (no 5m-ATR re-sizing), carries forecast invalidation alongside structural SL, and suppresses the legacy duplicate ENTRY_APPROACH alert; the existing entry/SL/TP, fee, net-RR, family, MTF and risk gates remain authoritative.
- Added regression coverage for the warning fading after target touch. The current workflow compiles runtime modules and runs all three focused test modules, but the latest successful run predates this workflow update. A new green run is required.
- Codespaces root parity is NOT VERIFIED: the Actions runner checked out into its _work directory, not the live project root. PR #54 remains draft/unmerged; main is unchanged.


### Invalidation and forecast accuracy — 17 December 2026

The invalidation geometry is mirrored correctly: LONG invalidation is below the projected lower target; SHORT invalidation is above the projected upper target. A normal pullback toward the prepared zone cannot trip invalidation. The state machine now records target-reached and pullback-confirmed lifecycle events; MAIN persists per-symbol forecast counts, target-hit rate, pullback-confirmation rate and cancellation-reason counts. These metrics describe forecast behavior only and do not establish profitability.


### Intrabar zone and invalidation monitoring — 17 December 2026

MAIN checks fresh 1m Last Price on every scan before closed-candle timestamp deduplication. A live price entering the prepared zone moves the state to WAITING_FOR_PULLBACK; the touch itself does not confirm entry, and the in-progress touch candle is excluded from pullback confirmation. A live approach can send its one-shot ENTRY ZONE APPROACHING notice before the next 1m candle closes. A live break of the correctly placed invalidation cancels immediately; closed-candle high/low checks remain as a second source. Regression tests cover same-candle approach, touch, and invalidation for both sides.


## 17 December 2026 — 1m forecast compliance status

The feature branch implements the requested three-stage lifecycle inside MAIN: 1m impulse forecast; pre-target opposite PREPARED ENTRY ZONE; live zone approach/touch; then later closed-1m pullback confirmation. LONG mirrors a forecasted down impulse; SHORT mirrors a forecasted up impulse. Structural target and invalidation require confirmed market levels and ATR buffers; no arbitrary percentage target or single-indicator trigger is permitted. 4h/2h/1h/30m/15m/5m remain context and risk; 1m does not vote in the five-family consensus and cannot veto it through an unvalidated warning. Existing 4/5, MTF, temporal, risk, SL/TP and Net RR gates remain mandatory. Fresh-price invalidation/zone monitoring and persisted per-symbol forecast statistics are integrated. User alone places orders. PR #54 remains draft; main unchanged. Focused run #259 on code commit `ee35f64` passed 308 tests (10 skipped, 14 subtests); Position Risk and Reversal rerun #318 is pending. Pullback confirmation excludes the touch candle: one subsequent closed 1m candle must show a directional body and close beyond the touch candle's high (LONG) or low (SHORT) and beyond the prepared zone. Last confirmed Codespaces sync is `4e41d1e`; current branch sync and full live-root pytest/doc audit remain pending. Not production-certified.


### Senior MTF direction and 1m warning separation

An unvalidated 1m counter-move is recorded as a warning and prevents that observation from creating a prepared zone; it does not veto the senior MTF direction and is not a last-stage Telegram suppression rule. Final entry still requires the separate confirmed 1m forecast lifecycle and all existing quality/risk gates.
