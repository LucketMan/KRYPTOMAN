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


## Latest live-validation and deployment status — 16 December 2026

- Main regression 49878242427 passed.
- Hosted Bybit validation 49878450737 failed before analysis because Bybit returned HTTP 403 in all three cycles; zero symbols/reports were analyzed. No fallback, Telegram notification or exchange order was used.
- The earlier Codespaces validation 49874298976 captured 30 reports but failed report validation due cross-cycle duplicate counting and aggregate-count mismatch. Reporting fixes and timeframe normalization are now merged.
- Current Codespaces apply run 49880504197 is queued. PR #34 adds automatic backup-first Git finalization and a full audit after successful apply. Do not start MAIN until that chain completes and the runtime preflights are reviewed.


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

