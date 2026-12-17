# KRYPTOMAN AI

KRYPTOMAN is a deterministic Python analytical agent for Bybit USDT linear perpetual markets. Its controlling trading policy is the 16 December 2026 master specification: [MASTER_TRADING_SPEC.md](MASTER_TRADING_SPEC.md) (plain-text copy: [MASTER_TRADING_SPEC.txt](MASTER_TRADING_SPEC.txt)).

It dynamically ranks up to 10 suitable contracts, scans eight timeframes, forms one unified LONG/SHORT/NO TRADE scenario per symbol, and monitors only positions explicitly confirmed by the user. NO TRADE is internal only: Telegram receives qualified LONG/SHORT cards and remains silent when no setup passes every gate.

## Controlling trading rules

- Dynamic universe: up to 10 Bybit USDT perpetuals ranked by turnover, spread, executable depth, open-interest notional, activity and intraday suitability; no fixed-list fallback.
- Timeframes: 1m, 5m, 15m, 30m, 1h, 2h, 4h, 1d. 1m is timing-only; strong opposite events (2+ families plus structural/participation/volatility evidence, or 3+ families plus candle/RSI/MACD confluence) block conflicting fresh entries and are rechecked before Telegram enqueue. 1d is context-only.
- Five independent technical families, capped at TREND 2.5, MOMENTUM 2.0, VOLATILITY/LOCATION 2.0, STRUCTURE 2.5 and PARTICIPATION 1.0.
- Require 4/5 same-side families, each supported by at least two intraday frames; 5m/15m/30m agreement; Trend + Momentum + Participation agreement independently on BOTH closed 5m and 15m; support from at least two senior frames among 1h/2h/4h including 1h or 4h; and two distinct contiguous completed 5m closes. Senior majority opposition blocks the candidate.
- Opposing CHoCH on 30m/1h/2h/4h individually vetoes; opposing CHoCH on both 5m and 15m also vetoes. Missing/stale required data means NO TRADE.
- Entry, SL and all three TPs must be structurally justified. Minimum price travel: TP1 0.30%, TP2 0.50%, TP3 1.00%. Include fees, slippage and funding; TP2 Net R/R >=1.50 after costs and tick rounding. No synthetic targets. Telegram price formatting preserves up to 10 decimal places for low-priced contracts.
- Profit protection evaluates after roughly +2% favorable price movement and warns only on material net giveback plus a fresh technical threat. It never closes positions or changes SL automatically.
- Only one user-confirmed OPEN position per symbol is allowed. Once confirmed, that symbol is excluded from all new LONG/SHORT entry signals until the position is confirmed closed. Position reversal alerts reach Telegram only after full opposite MTF consensus (OPPOSITE_CONFIRMED) on fresh post-entry 5m/15m closes; EARLY, DEVELOPING, MARKET_UNCLEAR and cancelled states remain internal.
- TP alerts are fail-closed: each target must first be armed by a fresh Last Price on the unhit side, then crossed on a later quote. A first quote already beyond TP is baseline only and cannot trigger an immediate TP alert.
- Position reversal requires completed 5m/15m candles that started after the actual fill. Reversal state advances/clears only on a new 5m/15m snapshot; 1m-only updates cannot advance it.
- A position TP_HIT notification requires an observed fresh Last Price on the unhit side of the valid target, followed by a later crossing. A first quote already beyond the target cannot trigger an immediate TP alert.
- 1m early-market observations are recorded in the local market audit only and are never sent to Telegram. They remain a fail-closed veto against a conflicting fresh entry while active; they do not authorize an entry or independently advance an open-position reversal.

## Runtime modules

- `main.py` — dynamic universe, market scanner, unified MTF decision, structural scenario geometry, position and emergency monitoring.
- `telegram.py` — private-owner Telegram delivery, two-step signal tracking/entry confirmation, per-position monitoring controls.
- `decisions.py` — five capped independent technical families and deterministic preliminary scoring.
- `risk.py`, `emergency_risk.py` — public-market risk assessment and emergency monitoring.
- `orderbook.py` — optional WebSocket depth collector; fresh synchronized depth is bounded RISK context only, never a directional vote. Legacy-score equivalence awaits the user's reference implementation.
- `memory.py` — local-first SQLite memory with durable synchronization to the dedicated Supabase PostgreSQL database.
- `news.py`, `blockchain.py`, `whales.py` — optional public context sources; no standalone trade triggers.
- `data_validator.py`, `adapter.py`, `models.py`, `fibonacci.py`, `microstructure.py` — validated data contracts, structure, Fibonacci and public trade-flow analysis.

## Telegram workflow

1. Receive a concise confirmed setup card.
2. Press **ОТСЛЕЖИВАТЬ СИГНАЛ**.
3. After manually opening the exchange position, press **ОТКРЫЛ СДЕЛКУ** and enter the actual fill price.
4. MAIN creates a unique position ID and monitors that position. The symbol is removed from new-entry scanning until confirmed closure. Stopping monitoring does not close the exchange position.

## Dedicated Telegram configuration

- `KRYPTOMAN_TELEGRAM_BOT_TOKEN`
- `KRYPTOMAN_TELEGRAM_CHAT_ID`
- `KRYPTOMAN_TELEGRAM_ALLOWED_USER_IDS` (optional)
- `KRYPTOMAN_TELEGRAM_POLLING=true`
- `KRYPTOMAN_TELEGRAM_STATE_DB=data/kryptoman_telegram.sqlite3`

Never paste tokens into chat or commit them to Git.

## Dedicated Supabase configuration

Set `KRYPTOMAN_SUPABASE_DB_URL` to the Session Pooler URI for the dedicated KRYPTOMAN Supabase project. Apply `supabase/migrations/0001_kryptoman_memory.sql` in its SQL Editor, then run `python tools/check_supabase.py`. Local SQLite remains the durable source while remote sync is queued/retried.

**Latest credential verification:** after the database password and GitHub Actions secret were updated, latest-branch Supabase check [49493394370](https://github.com/LucketMan/KRYPTOMAN/actions/runs/49493394370) passed. PostgreSQL connected, required columns in `public.knowledge_memory` and `public.market_observations` were verified, and read permissions passed without modifying data.

## Verification status — 16 December 2026

- Canonical source branch: `main`; latest decision-gate merge is `0d9f0f043da5667a0cf67b75f82903bdb2988997` (PR #19). The audit documentation commit is `f3c8e9954bb27f29cb684ebe202065e5ed3fc058`.
- PR #18 merged the symmetric closed-5m/15m opposite-impulse veto. PR #19 made the nested profitability scenario obey the same authoritative rejection decision as signal quality.
- GitHub regression run [49856224651](https://github.com/LucketMan/KRYPTOMAN/actions/runs/49856224651): compilation and undefined-name checks passed; 256 tests ran, 10 optional tests skipped.
- Codespaces apply run [49856324795](https://github.com/LucketMan/KRYPTOMAN/actions/runs/49856324795): copied 52 files from commit `f3c8e9954bb27f29cb684ebe202065e5ed3fc058`, created a pre-sync backup, compiled core modules, and passed 246 tests, 10 skipped, 14 subtests. No KRYPTOMAN bot process or service was running; the workflow did not start or stop one.
- The active Codespaces workspace now contains the source from the audit commit above. The bot process itself was not restarted or launched.
- The configured runtime timeframe set remains 1m, 5m, 15m, 30m, 1h, 2h, 4h and 1d. The requested 3m/6h role description is not part of the current code configuration; no timeframe was silently added or removed.
- 1m early-market observations remain local audit data only; they are not sent as standalone Telegram alerts. TP1 achievement requires a fresh post-entry Last Price crossing of the TP1 level.
- Historical QQQUSDT replay, historical/backtest signal quality, live Telegram/Bybit event replay, confirmed TP1 crossing against the exchange chart, and sustained 24/7 stability remain unverified. Offline tests do not guarantee profitable signals or production readiness.

## Install and run

```bash
python -m pip install -r requirements.txt
python -m compileall -q .
python -m pytest -q
python main.py
```

A passing offline suite does not prove live Telegram, Supabase, historical signal quality or 24/7 stability. Do not treat the bot as production-ready until all live verification gates in [SPEC_COMPLIANCE_MATRIX.md](SPEC_COMPLIANCE_MATRIX.md) pass.

## Safety and project separation

- Public Bybit market data only. No private exchange account or wallet access.
- No automatic exchange execution, order modification/closure, position sizing or leverage recommendations.
- No LLM/Ollama/ChatGPT API in trading decisions.
- No real credentials, local SQLite databases, runner credentials or runtime logs in Git.
- Keep the original KRYPTONITE agent and its repository unchanged.


## Full Codespaces audit — 16 December 2026

- Live audit [49857326805](https://github.com/LucketMan/KRYPTOMAN/actions/runs/49857326805): no missing tracked source files; Python compilation and main import passed; 246 tests passed, 10 skipped, 14 subtests.
- Git finalization [49857780889](https://github.com/LucketMan/KRYPTOMAN/actions/runs/49857780889): Codespaces `main` synchronized and tracked working tree clean after backup. Local logs, SQLite databases, runner diagnostics and `1.txt` were preserved.
- Read-only Telegram identity and Supabase connection/schema/read-permission checks passed. No bot process was started and no exchange orders were placed.
- Historical QQQUSDT replay, predictive performance, live incident replay and sustained 24/7 stability remain unverified. **Not production-certified.**


## Latest source verification — 16 December 2026

- PR #23 merged to `main` at `7ed7c533970ca01ef604dea450faa18407215570`.
- Valid weak/non-directional participation is now explicitly NEUTRAL (no vote); missing/invalid participation data remains missing and fail-closed. NEUTRAL does not satisfy the mandatory 5m/15m participation confirmation.
- GitHub Actions run [49876190354](https://github.com/LucketMan/KRYPTOMAN/actions/runs/49876190354) passed compilation, undefined-name checks and 263 tests (10 optional skipped).
- Codespaces apply run [49876324319](https://github.com/LucketMan/KRYPTOMAN/actions/runs/49876324319) is pending. The workspace must not be described as synchronized until its manifest, backup, compile, tests and Git status are verified.
- Historical QQQUSDT replay, measured predictive performance, live Telegram/Bybit event replay and sustained 24/7 stability remain unverified. **Not production-certified.**


## Current repository and workspace status — 16 December 2026

- Canonical main is `cf5253a8160d206fbd8e3a2ce6024116af879e88`; PR #23 and PR #26 are merged.
- PR #23 regression passed compilation, undefined-name checks and 263 tests (10 optional skipped); PR #26 documentation regression passed.
- The latest source commit improves three-cycle live-validation reporting and checks distinct closed 5m candles without loosening trading gates.
- Codespaces apply run [49876962362](https://github.com/LucketMan/KRYPTOMAN/actions/runs/49876962362) is queued. The active Codespace has not yet been verified against current main.
- Do not use for live trading until the Codespace audit, historical signal replay, predictive-performance review, Telegram/Bybit event replay and 24/7 soak are complete.


## Fresh market validation boundary — 16 December 2026

The first three-cycle public-Bybit dry run (49874298976) completed with a report-validation failure: repeated symbols across different cycles were incorrectly treated as duplicates, and aggregate candidate counts did not reconcile with cycle summaries. Zero signals were approved; no Telegram messages or exchange orders were sent. Source commit `daca42f88514da8739438befd16dc626660d481d` corrected the reporting logic. Revalidation run 49876774398 is queued. Do not treat live validation as passed until that run completes and its artifact is reviewed.


## Latest MTF and validation status — 16 December 2026

- Current main: `4696fde34947c1a0f5838ebfab0247840b4f55b4`; PR #28, PR #29 and PR #30 are merged.
- Preliminary timeframe warnings are preserved separately and cannot contradict a confirmed unified MTF decision. Timeframe coverage reporting now normalizes numeric configuration values to display labels.
- Latest main regression run 49878242427 passed; fresh three-cycle Bybit validation run 49878450737 is in progress (hosted dry run).
- The previous three-cycle run 49874298976 failed report validation due cross-cycle duplicate counting and aggregate-count mismatch. No signals were approved, no Telegram messages were sent and no orders were placed.
- Current Codespaces apply has not completed; the queued apply run 49878650342 targets current main but has not yet completed.


## Authoritative repository and Codespaces status — 16 December 2026

- Repository audit/workflow revision: `de598570428eab2081dca729bf55be7e604925f1` (PR #43 merged). Runtime source revision: `e936f153f28b784f3a2c2bcc18666c7188aa485c`; the latest source change preserves preliminary-warning diagnostics without changing trading thresholds.
- Regression runs `49882198197` and `49882704231`: compile and undefined-name checks passed; 267 tests passed, 10 skipped.
- Self-hosted Bybit validation `49876774398` passed pipeline invariants on prior runtime revision `4696fde`: 3 cycles, 10 symbols, 30 reports, 3 distinct closed 5m candles, 2 final dry-run approvals, 28 rejected/NO TRADE, zero violations. No Telegram messages or exchange orders were sent. This does not prove profitability.
- Hosted validation `49882198035` failed before symbol analysis in all 3 cycles because Bybit returned HTTP 403 to the public dynamic-universe request; zero reports were produced. No fixed-list fallback is permitted.
- Current Codespaces apply run `49883657468` is queued. Finalization, exact source hashes, full audit and post-sync tests are not yet confirmed. A new live Bybit validation is configured to run after finalization.
- The 49-file snapshot from run `49876269607` records an older applied revision and is not authoritative. Do not merge the snapshot branch over main.
- Main contains 55 tracked files, including 9 Markdown documents and 1 master-spec TXT. Do not start MAIN until latest apply, exact hash comparison, compile/tests and final Git status are verified.
- Historical QQQUSDT replay, predictive performance, live event replay and 24/7 soak remain unverified. Not production-certified.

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


## Current audit status — 17 December 2026 (live update)

- Canonical main is 383c6d6d4e3f70d96dc1942fda93f7c35145b343. Its change from audited parent 239af35672120bcc5c02f63a6907e1fbe4281c5a is workflow-only; runtime/trading source and tests were not changed.
- Full Codespaces audit 50011428980, apply/sync 50011488318 and latest snapshot 50012558374 are queued. GitHub has not assigned the self-hosted runner; no fresh snapshot artifact exists, so current workspace parity is not verified.
- Completed audit 50011310186 checked parent 239af356, not current main/live Codespace: 0 missing/0 different safe source hashes, clean tracked worktree, compile/import pass, 257 passed, 10 skipped, 14 subtests.
- Do not claim current Codespace synchronization or production readiness until fresh snapshot/apply, exact inventory/hash parity and post-sync checks complete. Historical signal replay, measured performance, live event replay, fresh market validation and 24/7 soak remain release gates.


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


## Runner storage maintenance

The self-hosted GitHub Actions Runner uses conservative automatic cleanup. See [RUNNER_MAINTENANCE.md](RUNNER_MAINTENANCE.md) for retention rules, protected data, and verification details.
