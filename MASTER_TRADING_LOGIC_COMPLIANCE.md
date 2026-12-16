# KRYPTOMAN — MASTER TRADING LOGIC & SYSTEM REQUIREMENTS

**Controlling specification:** 16 December 2026  
**Market:** Bybit USDT Perpetual · **Mode:** 24/7  
**Internal decision output:** LONG / SHORT / NO TRADE. **Telegram trade cards:** LONG / SHORT only; NO TRADE and unqualified candidates remain internal and are never sent.

## 1. Dynamic universe
Select up to 10 suitable linear USDT perpetuals dynamically from the active exchange universe. Rank by 24h turnover, spread, executable top-of-book depth, open-interest notional, activity and volatility. Reject stale ticker data, missing executable depth, insufficient liquidity, or unusable mandatory candle history. Do not silently fall back to a fixed symbol list.

## 2. Timeframes
Use 1m, 5m, 15m, 30m, 1h, 2h, 4h and 1d. The 5m/15m/30m frames form the mandatory intraday directional agreement. Both closed 5m and 15m must independently confirm Trend, Momentum and Participation in the same direction. At least two available senior frames among 1h/2h/4h must support the candidate, including 1h or 4h; two senior frames opposing the candidate are a hard veto. MTF weights prioritize 1h/2h/4h over 5m/15m. 2h adds context and can carry a structure veto. 1m is internal timing/veto only; early observations are local-audit only and never sent to Telegram. A qualified opposite-side event blocks a conflicting candidate: either at least two independent families with score margin >=0.5 plus structural/participation/volatility evidence, or at least three families with margin >=1.0, a same-direction closed candle, RSI (>=55 LONG / <=45 SHORT) and confirming MACD histogram. Active warning state is checked again immediately before Telegram scenario enqueue and remains active until two clear 1m closes. It never creates an entry signal. 1d is global context only and never votes or vetoes an otherwise qualified intraday setup.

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

Separate market-activity emergencies from directional reversal warnings. Emergency risk alerts cover repeated stop breaches, severe or repeated adverse price impulses, persistent spread blowouts, and persistent top-of-book depth collapse. Reversal warnings must not be generated from pre-entry candles, a lone 1m direction, or one isolated indicator. Before entry, a strong opposite-side 1m event is an internal fail-closed veto against a conflicting fresh scenario; it is never an entry signal and is never delivered to Telegram. All market-wide 1m early observations, including EARLY WARNING and DEVELOPING REVERSAL stages, are written only to local market audit/runtime logs. Suppression is enforced in both main.py (no queueing) and telegram.py (gateway rejects MARKET_EARLY_WARNING before message creation). The active opposite-side veto remains checked before normal LONG/SHORT Telegram enqueue and clears only after two clean closed 1m candles. Require fully formed 5m and 15m candles whose open timestamps are after the actual fill (a candle that started before the fill is not post-entry evidence); EARLY and DEVELOPING reversal stages are internal diagnostics only and are never delivered to Telegram. A user-facing reversal warning requires full opposite MTF consensus (state OPPOSITE_CONFIRMED) on fresh, fully closed post-entry 5m/15m candles. MARKET_UNCLEAR, one-frame opposition, isolated indicators and cancelled developing evidence never generate exit warnings. Reversal state may advance, confirm, or clear only on a new closed 5m/15m primary snapshot; a new 1m candle alone cannot advance or clear it. telegram.py independently rejects EARLY_REVERSAL_WARNING, reversal-related EXIT_WARNING and any REVERSAL_WARNING lacking explicit CONFIRMED + OPPOSITE_CONFIRMED payload evidence. A distinct ENTRY_QUALITY_WARNING remains deliverable when the user's actual fill differs from the planned entry/SL/TP geometry.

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


## 16 DECEMBER 2026 — CURRENT VERIFICATION STATUS (AUTHORITATIVE UPDATE)

Current main baseline: e936f153f28b784f3a2c2bcc18666c7188aa485c. This revision adds preliminary-warning diagnostics only; the trading thresholds and directional gates are unchanged. The latest self-hosted market validation was run on runtime revision 4696fde34947c1a0f5838ebfab0247840b4f55b4, before that diagnostics-only change.

- Latest main regression run 49882198197: compilation and undefined-name checks passed; 267 tests passed, 10 skipped. The current PR regression run 49882704231 also completed all 267 tests successfully (10 skipped); final workflow cleanup was still completing at the time of this note.
- Self-hosted fresh Bybit validation run 49876774398: PASS for pipeline invariants on runtime revision 4696fde. Three cycles × 10 symbols = 30 unified reports; 3 distinct closed 5m timestamps; 6 directional candidate observations; 2 final approvals (SOXLUSDT LONG and SOXSUSDT SHORT); 28 rejected/NO TRADE; zero reported violations. Telegram delivery and exchange orders were disabled. This validates pipeline operation on that sample, not profitability or future signal accuracy.
- Because main subsequently advanced to e936f15 with diagnostics-only changes, the fresh-market workflow has been changed to run after a successful Codespaces apply. The next live validation must complete on the applied current revision before it is called current.
- Hosted dry run 49878450737 failed before symbol analysis because the public Bybit dynamic-universe request returned HTTP 403. It produced zero unified reports. This is an external-access failure, not a trading-logic pass/fail. A fixed-symbol fallback remains prohibited.
- Codespaces apply run 49882198270 is queued for main revision e936f15. PR #43 adds safe Git metadata synchronization, a strict full-source audit, MD/TXT parity checks, and a fresh-market validation workflow that verifies the applied HEAD without resetting the workspace.
- Snapshot run 49876269607 copied 49 safe files, but its manifest records old applied source 080d5565e9435614287e40bcd62e868d9417025e. The snapshot branch is not authoritative and must not be merged over main; a guard now refuses stale snapshots.
- Runtime source was synchronized to 4696fde during run 49876774398. Latest docs/Git HEAD synchronization, live file-hash comparison, full MD/TXT audit, apply manifest and final Git status remain pending the current apply and full-audit workflows.
- Repository inventory: 55 tracked files, including 9 Markdown documents and 1 master-spec TXT. The master Markdown and TXT copies have matching numbered sections and required trading concepts; the full Codespaces audit will enforce this parity.
- Preserve runtime databases, logs, ignored files, credentials, Runner internals, user-created files and backups. Remove only generated caches or individually confirmed obsolete artifacts; do not delete unknown files.
- Historical QQQUSDT replay, out-of-sample predictive performance, live Telegram/Bybit incident replay and 24/7 soak remain NOT VERIFIED. Production certification remains withheld.

Older dated deployment and validation notes above are historical records. This is the latest authoritative status block until superseded by a newer dated update.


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

