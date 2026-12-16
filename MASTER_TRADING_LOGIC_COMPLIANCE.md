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


## Latest validation boundary — 16 December 2026

- Main regression run 49878242427 passed.
- Hosted public-Bybit run 49878450737 failed before analysis because all three cycles received HTTP 403 from Bybit. Zero symbols/reports were analyzed; this is a hosted-network restriction, not a strategy decision. No fallback list, Telegram delivery or exchange orders were used.
- The earlier Codespaces run 49874298976 captured 30 reports but failed the validator's cross-cycle duplicate and aggregate-count checks. The reporting fixes and timeframe normalization are merged; a fresh Codespaces-network validation remains required.
- Current Codespaces apply run 49880504197 is queued for source revision 098752ce353f423bb061f51a3555286db227fe34. PR #34 adds automatic backup-first Git finalization and a full audit after successful apply.
- Historical QQQUSDT replay and predictive performance remain unverified.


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

