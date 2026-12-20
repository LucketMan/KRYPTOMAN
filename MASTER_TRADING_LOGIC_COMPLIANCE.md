# STRICT CURRENT POLICY — 20 DECEMBER 2026 — FULL MINUTE-FRAME EXCLUSION

The only active trading frames are **4h → 2h → 1h → 30m → 15m → 5m**. 1m and 2m are
fully excluded, including optional refinement/context: they are not fetched or analyzed
for trade decisions and cannot influence direction, forecast, Entry Zone, confluence,
ATR/zone width, SL/TP, risk, confirmation, invalidation, signal release, delay, block,
cancel, Telegram or scenario state. No 1m→2m aggregation, minute lifecycle, candle-close
wait, minute retest or counter-impulse requirement exists. All later legacy sections in
this document that mention minute-frame trading inputs or minute confirmation are
historical only and superseded by this block.

MAIN is the sole engine. It proactively forecasts a structurally plausible pullback/retest
zone from validated six-frame MTF structure, confirmed 5m+ swings, support/resistance,
BOS/CHoCH/MSS, liquidity levels and volatility context. Entry Zone, structural SL and
real structural TP are calculated before price touches the zone; zone touch is not a
publication prerequisite. Preserve existing quality/data/MTF/risk filters. Telegram emits
only final actionable LONG/SHORT cards; user manually opens trades. No auto execution,
wallet access, leverage or position sizing. Do not claim production readiness or
profitability solely from unit tests.

---

# CURRENT AUTHORITATIVE POLICY — 2026-12-20 (supersedes conflicting historical sections)

KRYPTOMAN runtime trading decisions use exactly these timeframes: **4h → 2h → 1h → 30m → 15m → 5m**. The runtime excludes 1m and 2m entirely. They must not be fetched, aggregated, scored, used for direction or forecast, Entry Zone, SL/TP, risk, confirmation, invalidation, signal release, delay, block or cancel. No minute candle close, pullback/retest, recovery or separate minute lifecycle is a requirement.

The existing MAIN pipeline is the sole engine. It must predict likely movement and structural pullback/retest and calculate a valid Entry Zone before price reaches it, based on validated MTF structure, confirmed swings, BOS/CHoCH/MSS, support/resistance, liquidity and volatility. Retain all existing data validation, MTF, structural, financial and risk filters; do not lower thresholds or invent levels. Recalculate/cancel only on relevant structure changes from the six active frames.

Telegram user-facing scanner messages are final actionable LONG/SHORT only, with instrument, direction, Entry Zone/entry reference, SL, TP1/TP2/TP3, short rationale and key levels. No NO TRADE/WATCH/DEVELOPING/EARLY MOVEMENT/zone approach/intermediate minute alerts. No auto-execution, leverage or position sizing; user opens manually.

This section is the current policy. The remainder of this file is retained as historical audit/spec material and must not be used to assert current runtime compliance without fresh tests on the current commit.

---

# CURRENT ENTRY-ZONE POLICY — 20 DECEMBER 2026 (AUTHORITATIVE)

Direction is determined by the approved senior-first MTF analysis (4h → 2h → 1h → 30m → 15m → 5m) and existing technical-family, structure, data-quality and risk gates. A predictive limit-entry zone is calculated from validated MTF Support/Resistance and confirmed 5m+ swing structure. ATR is volatility-distance/zone-width context; Fibonacci is structural confluence only. A special counter-impulse, completed 1m/2m pattern, or local 1m pullback lifecycle is NOT a prerequisite to scenario creation or final LONG/SHORT approval.

1m/2m data, local liquidity and minute-observed counter-moves are excluded entirely; they cannot refine, vote, gate, or otherwise influence any trade decision. The zone must be technically grounded, fresh, not already passed, and compatible with structural SL/TP, fees/slippage/funding estimate and minimum Net R/R. If no valid structural entry, invalidation, targets, or risk geometry exists, reject rather than invent levels.

The existing MAIN pipeline remains the only decision engine. Final approved LONG/SHORT cards are sent to Telegram with the structural entry zone; all internal NO TRADE/diagnostics and interim zone events remain off Telegram. Manual exchange entry only; no auto-execution, leverage or position sizing. All historical sections below are subordinate to this policy wherever wording conflicts. This policy change does not claim profitability or production readiness.

# CURRENT CONTROLLING ENTRY-SEARCH POLICY — 20 DECEMBER 2026

This current rule supersedes any older conflicting entry-search wording in the historical audit/compliance material below: direction comes only from the approved senior-first MTF + existing structural/risk gates. The existing MAIN prospectively forecasts a correction and builds Entry Zone from validated 1m data plus completed 2m bars aggregated from consecutive 1m Bybit candles; a fully confirmed opposite 1m impulse is not a prerequisite. Search is bounded to 120 seconds/two completed 1m candles. Zone touch alone is not an entry: a closed local rejection/exhaustion and continuation in the approved direction are required. Expired/missed/invalidated scenarios are not chased. All existing freshness, 5m/15m and senior structure, SL/TP, risk, Net RR, position/reversal and Telegram dedup/final-gate checks remain mandatory. Telegram emits only final approved LONG/SHORT. No separate scanner, second MAIN, parallel decision engine, or 2m exchange feed is created. This does not claim profitability or paper-trading readiness.

---

# ACTIVE TRADING POLICY — 19 DECEMBER 2026

The sole active trading standard is MASTER_TRADING_SPEC.md / MASTER_TRADING_SPEC.txt: the user's nine-section rule “KRYPTOMAN AI — Правило поиска коррекционных импульсов для входа в основное движение”.

Active runtime interpretation:
- Main direction and structure follow 4h → 2h → 1h → 30m → 15m → 5m.
- 1m is limited to observed local counter-impulses, corrective structure, confirmed local extremes and refinement of a structural limit-entry zone. It never sets the main direction.
- A counter-move on 1m is not automatically a trend reversal or a reason to cancel the higher-timeframe scenario.
- Entry, SL and TP levels must be structurally grounded; ATR/volatility is context/buffer, not a substitute for structure. Fibonacci is used only when confirmed by structure.
- Preserve all existing MTF, technical-family, participation, data-quality, liquidity, structural and risk filters. Do not loosen them to increase signal count.
- Scanner Telegram may send only final approved LONG/SHORT cards. Prepared-zone, approach/touch, early-warning, intermediate-confirmation, missed-entry and internal NO TRADE events are not sent.
- Manual exchange actions only. Position-monitor events remain separate and require the user's explicit position confirmation.

Any following dated audit, status snapshot or legacy section that mentions the proactive 1m forecast lifecycle, mandatory 1m exhaustion/reclaim confirmation, prepared-zone/approach reminders or other conflicting behavior is historical and superseded. Do not treat those passages as current runtime requirements.

---

## HISTORICAL RECORDS — NOT ACTIVE POLICY

## HISTORICAL VERIFIED RUNTIME / CODESPACES CHECKPOINT — 18 DECEMBER 2026 (SUPERSEDED BY CURRENT POLICY ABOVE)

This is a dated verification record, not a self-updating claim about the newest documentation commit. Runtime/trading code remains at baseline `bdb6183efedfb222fe14190165bec06438daec32`; the verified revision below contained documentation-only changes relative to that code. Subsequent documentation edits do not change runtime logic and are checked by their own Apply/Finalize/Audit workflows.

- Verified revision `9536297afb8bbac32ec1faca1fac59a2e96e14b8`: GitHub `main` and live Codespace `/workspaces/KRYPTOMAN` matched exactly, branch `main`, tracked worktree clean.
- Apply `50396707616`, Finalize `50396867230`, Full Codespaces Audit `50396915844`, and Fresh Bybit validation `50396915925` all completed SUCCESS on that revision. Audit: 84 safe files hash-compared, 0 missing / 0 differing; compile exit 0; full suite **310 passed, 10 skipped, 14 subtests passed**; MAIN import PASS; required MASTER_TRADING_SPEC MD/TXT sections and anchors passed.
- Apply regression results: root suite **263 passed, 10 skipped, 14 subtests passed**; integrated impulse/entry/position/Telegram suite **47 passed**.
- Fresh public Bybit dry-run: **10 symbols, 6 directional candidates, 4 final-approved scenarios, 6 rejected/NO TRADE, 0 invariant violations, 0 exchange orders**. One immediate scan cycle only.
- Telegram delivery and exchange execution were disabled in the market dry-run. Finalize read-only Telegram and Supabase configuration preflight both returned exit 0; this is not an end-to-end live Telegram send or database-write test. Live Codespace inventory counted 19 text entries: 17 documentation files plus `requirements.txt` and operational `RUNNER_LOG.txt`.
- CURRENT RULE (19 Dec 2026): all six decision frames 4h/2h/1h/30m/15m/5m must be fresh and valid before admission; 5m/15m determine the working side, while 4h/2h/1h/30m provide mandatory regime and structural vetoes. Confirmed opposing BOS/MSS/CHoCH or strong opposing structure blocks unless a confirmed structural reversal is independently established. The 1m pullback lifecycle and final live-price/Entry Zone/SL/TP/Net R/R gate are mandatory. Telegram emits only final LONG/SHORT; NO TRADE and preliminary states remain internal; all trading remains manual.
- Still unverified: actual live Telegram delivery, full live position lifecycle under real user-confirmed fills, historical signal/outcome replay, TP1-before-SL statistics, sustained 24/7 reliability, and predictive profitability. This checkpoint is not a production or profitability certification.

HISTORICAL SPEC SNAPSHOT — 18.12.2026 (SUPERSEDED BY THE AUTHORITATIVE 19.12.2026 POLICY ABOVE)
Источник истины: текущий runtime-код `main.py` и тесты на GitHub `main`. Исторические записи ниже не являются действующими торговыми требованиями, если расходятся с этим блоком.

- Направление скальпа определяется основным MTF анализом 5m (структура/направление) + 15m (контекст/структурное подтверждение). Обязательного совпадения всех старших ТФ нет.
- 30m — дополнительный контекст; veto допустим только при противоположном направлении 30m, противоположном голосе STRUCTURE и не менее 4/5 противоположных 30m технических семейств. 1h/2h/4h — старший риск-контекст: большинство противоположных доступных кадров блокирует сигнал, кроме подтверждённого структурного разворота; 1d — только фон.
- Нет обязательного ожидания двух закрытых 5m свечей, искусственного confirmation timer или дополнительного ожидания закрытия 5m перед выпуском сигнала.
- 1m не определяет глобальное направление. Он используется встроенным в MAIN механизмом прогноза встречного отката, расчёта entry zone, мониторинга подхода/касания зоны и распознавания завершения отката/возобновления движения.
- Forecast / Entry Zone — внутреннее состояние, не самостоятельный сигнал и не повод спамить Telegram. Telegram выпускает только итоговые LONG/SHORT после единого финального структурного и риск-контроля; слабые/развивающиеся/NO TRADE сообщения запрещены.
- Entry, SL, TP1/TP2/TP3 должны иметь структурное основание с учётом комиссии/проскальзывания и R:R. TP считается достигнутым только при фактическом касании цены.
- После подтверждения пользователем открытия позиции отслеживается подтверждённая позиция; противоположные сигналы/разворотные сообщения требуют реального подтверждённого структурного основания, а не одного 1m шума.
- Синхронизация и запуск подтверждаются только по фактическому commit SHA, git status и результатам compile/full tests; успех одного workflow не означает автоматическую готовность live-запуска.

---

## HISTORICAL REPOSITORY / CODESPACES STATUS — 17 DECEMBER 2026 (SUPERSEDED)

HISTORICAL REPOSITORY CHECKPOINT — superseded by later 19 Dec 2026 runtime changes; consult latest main SHA and workflow results.
- Runtime source was applied to Codespaces at `770166931be88864a28cb0743ee5ebf569330691`; that apply/finalize and regression workflow passed, including compile, 258 passed / 10 skipped / 14 subtests, and main import.
- The latest documentation/audit-workflow commits still need to complete their own Apply → Finalize → Full Audit chain. Do not claim Codespaces HEAD equals `816578c` until the fresh hash audit confirms it.
- A full audit on `7701669` found a false failure in the MD/TXT parity checker: it compared English Markdown headings against the Russian TXT edition literally. The checker has been made language-aware; the new audit must pass before declaring complete.
- Fresh public Bybit dry-run and historical signal-quality replay remain separate verification gates. Offline tests and source synchronization do not prove profitability, Telegram delivery, or production reliability.

# KRYPTOMAN — MASTER TRADING LOGIC & SYSTEM REQUIREMENTS

**Controlling specification:** 16 December 2026  
**Market:** Bybit USDT Perpetual · **Mode:** 24/7  
**Internal decision output:** LONG / SHORT / NO TRADE. **Telegram trade cards:** LONG / SHORT only; NO TRADE and unqualified candidates remain internal and are never sent.

## 1. Dynamic universe
Select up to 10 suitable linear USDT perpetuals dynamically from the active exchange universe. Rank by 24h turnover, spread, executable top-of-book depth, open-interest notional, activity and volatility. Reject stale ticker data, missing executable depth, insufficient liquidity, or unusable mandatory candle history. Do not silently fall back to a fixed symbol list.

## 2. Timeframes
HISTORICAL — superseded by the 19 Dec 2026 current policy at the top of this document. Previous runtime rule: Use 1m, 5m, 15m, 30m, 1h, 2h, 4h and 1d. 5m establishes scalp direction and 15m confirms; only these primary frames are required and they anchor directional scoring and the 4-of-5 family vote. Do not stack separate Trend/Momentum/Participation confirmations on both frames as a second gate. 30m is optional context and only a strong opposing structural break can block. 1h/2h/4h are optional senior risk frames: one opposing frame without strong opposing structure is context; a single senior frame with opposing direction, opposing STRUCTURE and at least 4/5 opposing technical families hard-blocks, but an opposing majority (at least two available frames) hard-blocks unless the confirmed structural-reversal exception passes: no mandatory support, senior-direction veto, or senior-CHoCH-only veto. Senior frames cannot dilute the primary family vote. 1m forecasts corrective pullback/entry zones and confirms entry timing; it never chooses direction alone. Early observations remain local-audit only and never go to Telegram. A qualified opposite-side event blocks a conflicting candidate: either at least two independent families with score margin >=0.5 plus structural/participation/volatility evidence, or at least three families with margin >=1.0, a same-direction closed candle, RSI (>=55 LONG / <=45 SHORT) and confirming MACD histogram. Active warning state is checked again immediately before Telegram scenario enqueue and remains active until two clear 1m closes. It never creates an entry signal. 1d is global context only and never votes or vetoes an otherwise qualified intraday setup.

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

A signal requires at least 4 of 5 families aligned to the same side. Each qualifying family needs directional evidence on at least one primary scalp frame (5m or 15m); 5m/15m overall direction must agree, but a family is not required to duplicate a vote on both frames. Optional context frames do not dilute or override the 4-of-5 vote.

## 4. Mandatory signal gates
All conditions must pass; otherwise return NO TRADE:
- Valid, fresh, non-stale required market data. Missing/stale values are excluded, never converted into neutral evidence.
- At least 4/5 independent families align to the same direction.
- Each counted family may contribute directional evidence from either primary 5m or 15m frame; overall 5m/15m direction must agree and 4/5 families must vote.
HISTORICAL — superseded by the 19 Dec 2026 current policy at the top of this document. Previous runtime rule: - 5m establishes direction and 15m confirms; 30m is optional context and only a strong opposing structural break can block.
HISTORICAL — superseded by the 19 Dec 2026 current policy at the top of this document. Previous runtime rule: - 5m establishes direction and 15m confirms; no duplicated family checklist on both frames for the same side; missing/invalid core primary data or a primary direction conflict means NO TRADE.
HISTORICAL — superseded by 19 Dec 2026 current policy: - 1h/2h/4h are senior risk frames: senior support is not mandatory, one opposing frame without strong opposing structure is context; a single senior frame with opposing direction, opposing STRUCTURE and at least 4/5 opposing technical families hard-blocks, but an opposing majority (at least two available frames) blocks unless aligned 5m+15m structure and candidate-direction CHoCH on 30m plus at least one senior frame confirm reversal.
- Evaluate the latest available closed 5m/15m/30m MTF evidence immediately. These closed candles are analysis inputs only: do not require two consecutive 5m closes, a fresh 5m timestamp, or any 5m temporal count before allowing an otherwise-qualified candidate to proceed.
- No critical structural contradiction.
- A justified entry zone and explicit entry confirmation exist.
- Structural SL and three ordered structural targets exist.
- Net R/R to TP2 is at least 1.50 after costs.

Opposing CHoCH on both primary 5m and 15m blocks a new scenario. 30m blocks only when accompanied by the explicit strong opposing structural break (market-structure family opposing and at least 4/5 opposing 30m families). A single 1h/2h/4h CHoCH is context only; two or more opposing available senior directions hard-block unless the confirmed countertrend structural-reversal exception is satisfied. 1m/1d never decide direction.

## 5. Entry, stop and targets
Entry must be justified by confirmed Support/Resistance or Fibonacci structure; no price-only/ATR placeholder entry. SL uses structural invalidation, swing structure, ATR/noise buffer and liquidity context. If no confirmed structural invalidation pivot exists, reject the setup; ATR may only add a buffer, never act as a standalone stop. TP1/TP2/TP3 must be real opposing structural objectives (S/R, swing pivots or Fibonacci extensions), not synthetic ATR/R-multiple targets.

Minimum underlying-price travel after conservative tick rounding: TP1 0.30%, TP2 0.50%, TP3 1.00%. These are floors, not fabricated target prices. Include taker fees, slippage and the current funding rate. If funding is unavailable/invalid, log an unknown-cost warning and use the explicit conservative estimate policy; it is not a standalone directional veto. Reject if structural entry is missing, any target is missing, or net TP2 R/R is below 1.50. A position TP_HIT alert requires the monitor to observe a fresh Last Price on the unhit side of that target, followed by a later quote crossing it. If the first quote is already beyond the target, suppress the immediate alert until price returns to the unhit side and crosses again. Mark Price alone never confirms a TP. Position TP monitoring must validate target geometry against the actual user-reported fill and require a first fresh Last Price observation on the entry side before a later TP crossing can fire.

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
- The 4/5 family consensus is based on the primary 5m/15m pair; 30m can veto on a strong opposing structural break; two or more opposing available 1h/2h/4h frames also hard-block unless the confirmed structural-reversal exception is satisfied. Structural Entry/SL/TP and Net R/R floor remain. No consecutive 5m candle count or temporal wait is required; 5m remains an analysis frame, not an entry timer.
- Added regression coverage for preliminary-vs-unified diagnostics and contradictory final/scenario approval flags.


## Latest regression update — 16 December 2026

- Valid weak/non-directional participation diagnostics are explicitly NEUTRAL, with no directional vote. Missing/invalid volume and trade-flow inputs remain missing and fail closed.
- The 5m/15m primary direction and 4-of-5 independent family gate remain. Do not add a separate mandatory Trend+Momentum+Participation checklist on BOTH frames; neutral family votes simply do not count toward 4/5.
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


## HISTORICAL AUDIT STATUS — 16 DECEMBER 2026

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

## HISTORICAL AUDIT STATUS — 17 DECEMBER 2026

Canonical GitHub main commit: faa6e450cc7d54b6f81d872f55ff30bebd229bb6.
Codespaces finalization run 50009253567 completed successfully: the live workspace was fast-forwarded to current main, its HEAD matched the repository, and the tracked working tree was clean. The run preserved the untracked artifacts/ directory and backups, removed only confirmed obsolete workflow copies and the legacy KRYPTONITE archive, and did not start or stop KRYPTOMAN.
Post-sync compileall and offline regression suite passed: 257 passed, 10 skipped, 14 subtests. Read-only Telegram identity/private-destination and Supabase connection/schema/read-permission preflights passed without sending a Telegram message or modifying database data.
The full live audit run 50009342516 is still QUEUED. Fresh Codespaces snapshot runs 50009595335 and 50010255406 are also QUEUED; no new artifact has yet been produced after the latest synchronization.
Last available snapshot: run 49876269607, artifact 17036288057, captured 16 December 2026. Its source compiles and its offline unittest suite passes: 262 passed, 10 skipped. Comparing the snapshot's 42 shared tracked source/test/document files against current main gives 28 exact Git-blob matches and 14 differences, with no missing shared paths. This proves that artifact is older than current main and must not be used as the current live-workspace hash audit.
The old snapshot contains separate operator logs 1.txt and один.txt. Both were preserved; neither is source code or a proven disposable duplicate. No credential, runner, service, database, backup or user-log files were deleted during this audit.
Master trading spec Markdown/TXT copies carry the same policy and current-status text; TXT numbered sections use explicit РАЗДЕЛ/ПОДРАЗДЕЛ labels for the audit validator. No filter was loosened and no trading thresholds were changed as a result of offline tests.
Still NOT VERIFIED: full current Codespaces safe-file inventory/hash parity from a fresh artifact, historical QQQUSDT loss replay, predictive signal-quality and TP1-before-SL statistics, controlled live Telegram/Bybit incident replay, fresh market validation (the hosted attempt failed before analysis with Bybit HTTP 403), 24/7 soak, and legacy Order Book score equivalence.
No real-money execution or production certification is approved. Do not start MAIN until remaining release gates are complete.

## HISTORICAL AUDIT UPDATE — 17 DECEMBER 2026 (FRESH CODESPACE CAPTURE + FIXES)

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
- Historical checkpoint only: the earlier runner queue and missing live-workspace audit described a previous revision. The current synchronized baseline and remaining release gates are recorded in the latest verification section below.
- This status supersedes earlier queued-run snapshots/status notes above; historical audit records remain for traceability.

---

## Latest verification state

HISTORICAL VERIFIED STATUS — 17 DECEMBER 2026

Canonical repository: LucketMan/KRYPTOMAN, branch main.
Current source commit: bf061c12af0939d02f2bf53a83bf5711c8da9810.
Codespaces Apply run 50024129698 and Finalize run 50024403331 completed successfully on this commit. Full live Codespaces audit run 50024403302 completed successfully on the same commit.
Live Codespaces HEAD and reference main HEAD both equal bf061c12af0939d02f2bf53a83bf5711c8da9810. Safe tracked-source comparison: MISSING 0, DIFFERENT 0; SOURCE_HASH_COMPARISON=PASS; TRACKED_WORKTREE=CLEAN. Twenty-four extra untracked/local runtime files were preserved; they include SQLite databases, runtime state, market/news archives, logs, artifacts and Runner templates. They are not repository-source discrepancies and were not deleted.
Python compileall passed. Main-module import passed. Offline regression suite: 258 passed, 10 skipped, 14 subtests passed. Master trading specification Markdown/TXT alignment, numbered sections and current-status parity passed.
Fresh source-only Codespaces snapshot artifact: run 50024403302, artifact 17101088232, 668,374 bytes, 59 tracked source files. Runtime data, databases, logs, artifacts, secrets and Runner internals were excluded from the artifact and preserved in the live workspace.
Runner maintenance completed successfully. No project caches, stale workspaces or old diagnostic logs needed removal during this audit; zero bytes were removed by that run.
A duplicate full-audit run 50024467960 remains queued and is redundant; the completed audit above is authoritative for this commit. Fresh live-market validation run 50024403397 was still in progress at the time of this documentation update; its result must be checked separately.
NOT VERIFIED / RELEASE GATES: historical QQQUSDT loss replay against complete post-entry candles; out-of-sample predictive performance and TP1-before-SL statistics; controlled live Telegram/Bybit incident replay; successful fresh-market validation on the latest source; sustained 24/7 soak; and equivalence of the Order Book legacy scoring to the user's reference implementation.
Offline tests and a clean source sync do not prove profitability or production reliability. No production certification or real-money trading approval is claimed. Do not start MAIN as a production trading service until the remaining release gates are completed.


## 18 December 2026 — historical correction: remove the two-closed-5m entry wait

This correction supersedes older wording in this document that required mandatory 5m close-count wait (superseded; no timer; 5m direction + 15m confirmation) for final signal timing or entry confirmation.

HISTORICAL — superseded by 19 Dec 2026 current policy: - The unified MTF direction/quality gate evaluates available fresh MTF evidence immediately. There is NO temporal wait for one or two new closed 5m candles, consecutive 5m closes, or a fresh 5m timestamp. Primary 5m/15m direction and 4-of-5 family votes based only on the primary pair; optional 30m context with strong structural veto only, senior frames are optional risk inputs: one opposing frame without strong opposing structure is context; a single senior frame with opposing direction, opposing STRUCTURE and at least 4/5 opposing technical families hard-blocks, but an opposing majority (at least two available 1h/2h/4h frames) hard-blocks unless the confirmed structural-reversal exception passes, structural conflict/primary CHoCH vetoes, data-quality checks, Entry/SL/TP geometry, cost checks, and Net R/R checks remain substantive gates.
- After an already-approved scenario reaches its Entry Zone, entry timing is confirmed on 1m: a 1m candle retests/touches the zone, then a distinct later closed 1m candle confirms renewed movement in the scenario direction by closing beyond the zone with directional candle structure.
- The entry-confirmation function accepts 1m candles only. A 5m candle cannot be used to hold an Entry Zone scenario in RETEST_SEEN while waiting for the former extra 5m close.
- No fixed wait for two newly closed 5m candles is allowed after the Entry Zone is reached. The bot must not chase price after it has moved too far from the planned zone; current risk, structural invalidation and R/R gates remain mandatory.
- A green 1m candle alone is not a LONG; a red 1m candle alone is not a SHORT. Confirmation requires prior zone retest, later distinct candle, direction-consistent close beyond the zone, and continued validity of the approved MTF scenario.
- Regression tests cover immediate evaluation without a 5m timer, a 1m zone retest followed by a distinct later 1m confirmation, rejection of 5m as entry-timing confirmation, duplicate-candle suppression, and no confirmation without a prior zone retest.

This is a source-policy correction, not proof of profitable forecasting. Compile, offline regression, Codespaces synchronization and fresh public-market validation must be checked separately before runtime/production status is claimed.


## 18 December 2026 — scalping correction: NO mandatory closed-5m temporal wait

This rule supersedes any earlier requirement for one or two newly closed 5m candles, consecutive 5m closes, 5m temporal hysteresis, or waiting for a fresh 5m timestamp before a directional candidate can proceed.

- The bot evaluates the available MTF evidence immediately on each scan. The 5m frame remains part of analysis and structure context, but its candle close is NOT a timer or extra signal-confirmation step.
- There is no 5m candle-count confirmation stage. The temporal gate is disabled (temporal_required = 0, temporal_observations = 0) and cannot hold LONG/SHORT candidates back as EARLY/DEVELOPING solely because another 5m candle has not closed.
HISTORICAL — superseded by 19 Dec 2026 current policy: - Existing directional agreement, technical-family consensus, senior-frame risk context (no mandatory support; one opposing frame without strong opposing structure is context; a single senior frame with opposing direction, opposing STRUCTURE and at least 4/5 opposing technical families hard-blocks, but an opposing majority of available 1h/2h/4h frames hard-blocks unless the confirmed structural-reversal exception passes), structure/conflict vetoes, data validation, pullback forecasting/zone, entry timing, risk, structural SL/TP, fees, and net R/R requirements remain. This correction removes waiting, not substantive signal-quality checks.
- Entry is scalp-timed from 1m pullback/retest and subsequent directional recovery evidence. The 1m frame still cannot independently set trade direction.
- This is not a promise of immediate Telegram alerts: all existing structural, risk, price-location and final approval gates still apply.
- Regression expectation: an otherwise fully aligned MTF scenario is not delayed for a new closed 5m candle; no temporal 5m observation count is required.

Source correction is committed to main.py and the existing regression test. Compile, offline tests, Codespaces synchronization and fresh public-market validation must be checked separately; no profitability or production reliability is implied.


## 18 DECEMBER 2026 — SCALPING MTF POLICY OVERRIDE (AUTHORITATIVE)

This policy supersedes earlier conflicting MTF/candle-count/senior-frame requirements in this file and in older audit notes:
- 5m supplies the primary scalp direction; 15m must confirm the same side. These are evidence frames, not a candle-close timer. The scan evaluates available fresh data immediately; no one/two closed-5m wait, count, hysteresis, or fresh-5m timestamp is required.
- 30m may be neutral and is context only. A 30m opposing direction alone is not a veto; only a strong, independently evidenced opposing structural break can block the candidate.
HISTORICAL — superseded by 19 Dec 2026 current policy: - 1h/2h/4h are optional senior risk frames: one opposing frame without strong opposing structure is context; a single senior frame with opposing direction, opposing STRUCTURE and at least 4/5 opposing technical families hard-blocks, but an opposing majority (at least two available frames) hard-blocks unless the confirmed structural-reversal exception passes. Their absence, neutral state, direction, or CHoCH alone cannot automatically veto a scalp.
- Keep the independent 4-of-5 technical-family quality rule, validated core data, structural Entry/SL/TP, fee/slippage-aware net reward/risk, and final approval consistency. Do not duplicate the requirement that Trend, Momentum, and Participation all individually confirm on BOTH primary frames as a second stacked gate.
- A clear opposing structure on both 5m and 15m or synchronized strong opposing primary impulse may veto. 1m is forecast/pullback/entry timing only; it cannot set direction alone.
- Telegram emits only approved LONG/SHORT trade cards. NO TRADE, weak, early, and developing candidates stay internal.

This is a policy correction, not a guarantee of signal frequency or profitability. Verify runtime tests, Codespaces synchronization, live public-market validation, and historical replay separately.


## 18 December 2026 — family-vote clarification

The 4-of-5 technical-family gate counts each family once when it has directional evidence on either primary 5m or 15m frame. The overall 5m and 15m directions still must agree. Do not require each individual family to independently confirm the same direction on both frames; this duplicated subgate is removed.

## 18 Dec 2026 — integrated impulse forecast and signal-release compliance

Current entry flow: approved 5m/15m MTF continuation → opposing 1m corrective impulse forecast → structural/Fibonacci target and bounded manual entry zone → persisted zone approach/touch → distinct 1m exhaustion/rejection → later 1m directional break → final approved LONG/SHORT Telegram card. The PREPARED ENTRY ZONE event is internal only and must never be sent to Telegram; it is preparation state, never a final trade card. The approved signal is held until the pullback sequence confirms; forecast cancellation/invalidation prevents stale signal release. No 5m candle-count wait is allowed. Structural Entry/SL/TP, freshness, fees/slippage, net R/R, and manual-only exchange execution remain mandatory.

## 18 Dec 2026 — impulse forecast and deferred signal release

Integrated MAIN flow: approved 5m direction + 15m confirmation → 1m corrective impulse forecast → structural target/entry zone with Fibonacci confluence where available → internal PREPARED ENTRY ZONE state (no Telegram notice) → persisted zone touch → distinct 1m exhaustion/rejection candle → later separate 1m directional break → final approved LONG/SHORT card. The forecast notice is preparation only; final trade card stays deferred until confirmed. Structural invalidation, material forecast revision, opposite impulse, stale data and expiry cancel the pending signal. No 5m close-count wait. All structural, risk, freshness, costs and net R/R gates remain; user executes manually.


## 18 December 2026 — integrated 1m impulse forecast and delayed final signal

The tracked `impulse_forecast.py` helper is loaded and called by MAIN as an entry-timing lifecycle component, not a second scanner or directional decision engine. Only an already-approved 5m/15m continuation with the 4-of-5 family gate can prepare a forecast. A validated opposing 1m impulse creates a deduplicated PREPARED ENTRY ZONE internal state event with target, manual entry zone, invalidation and Fibonacci context. It is never sent to Telegram. The final approved LONG/SHORT card is deferred until the zone touch, separate 1m exhaustion/rejection and later directional break confirm entry. The final approved LONG/SHORT card is held until the zone is touched, a later 1m exhaustion/rejection candle forms, and a separate 1m directional break confirms the pullback. Forecast state and accuracy counters persist across restart; invalidation, material zone revision, opposite impulse or expiry cancels the pending signal. No 5m close-count or wait is introduced; all SL/TP, costs, net R/R and manual-execution gates remain intact.


## Current Telegram release rule — 18 December 2026

HISTORICAL — superseded 19 Dec 2026: 30m/senior frame availability and structural checks are mandatory; confirmed opposing structure blocks.

## CRITICAL LOSS PREVENTION UPDATE — 18 DECEMBER 2026

This amendment supersedes any earlier statement in this document that describes all 1h/2h/4h direction conflicts as context-only or says senior-timeframe direction can never veto a scalp.

**Implementation status:** merged into GitHub `main` and synchronized to `/workspaces/KRYPTOMAN`; the active runtime policy is described below.
- A candidate is hard-blocked when at least two of the available 1h, 2h and 4h frames oppose its direction. Simultaneous opposing 2h and 4h structure cannot be ignored as a decorative warning. A single opposing senior frame without strong opposing structure remains risk context; opposing direction plus opposing STRUCTURE and at least 4/5 opposing families on that frame hard-blocks.
- The narrow countertrend exception requires aligned 5m+15m market-structure family votes AND candidate-direction CHoCH on 30m and at least one of 1h/2h/4h. 1m movement, RSI/MACD/EMA agreement alone, funding or Long/Short Ratio cannot satisfy it.
- Telegram release is suppressed if the unified 5m scenario has no valid, direction-matched 1m counter-impulse forecast. Existing persisted forecast state is reused; missing forecast no longer falls through to direct signal delivery. The existing lifecycle must still confirm zone touch, exhaustion/rejection and a later directional break.
- Immediately before releasing the deferred card, MAIN checks fresh ticker status/age, Entry Zone geometry, SL/TP1 validity and whether price has already invalidated the setup, reached TP1 or moved too far beyond the entry zone. A failed check suppresses the card.
- Extreme directional crowding becomes a hard block when combined with at least two independent exhaustion risks: oscillator extension, weak volume participation, proximity to opposing structure, or opposing higher-timeframe context/CHoCH. Crowding alone is not an automatic veto.

The 1m timeframe remains entry timing only; 1d remains background context. No fixed 5m candle-close count is added. The bot remains manual-execution only.

**Verification status:** the source is merged to `main`, synchronized to Codespaces, and passed the latest full source-hash audit, compile/import, MD/TXT alignment, regression suites and one-cycle public Bybit dry run. Historical replay, out-of-sample performance, actual live Telegram/position lifecycle and 24/7 soak remain release gates. This does not claim profitability or eliminate market risk.


## ACTIVE CRITICAL LOSS PREVENTION POLICY — 18 DECEMBER 2026

The active senior-timeframe rule is a hard majority-conflict gate: at least two of the available 1h/2h/4h frames opposing the 5m+15m candidate block the scenario. One opposing senior frame without strong opposing structure is context, not an automatic veto; opposing direction plus opposing STRUCTURE and at least 4/5 opposing families on one senior frame is a hard block. A countertrend exception requires aligned 5m+15m STRUCTURE family votes and candidate-direction CHoCH on both 30m and at least one of 1h/2h/4h. 1m is entry timing only; 1d is background context.

The 1m worker never sends the final card; it only marks the pending scenario ready. The next unified 5m scan must revalidate current MTF direction, structural conflicts, scenario identity and final approval. Final Telegram release then requires a fresh ticker, valid Entry Zone geometry, valid SL/TP1, and no prior invalidation, TP1 touch or late move beyond the zone. Crowding only becomes a hard block when combined with at least two independent exhaustion risks; funding and Long/Short Ratio never determine direction alone. The bot remains manual-execution only.

This policy supersedes earlier conflicting summary statements in this file. Historical dated checkpoints remain historical and are not claims about the current revision.


Performance tracking: pre-entry scenarios and user-confirmed positions persist MFE/MAE percentages and, when initial risk is known, R-multiples. Manual close without a reported fill leaves realized PnL explicitly UNKNOWN; last observed unrealized PnL is stored separately. Historical backtesting and profitability remain unverified.

## CURRENT VERIFICATION BASELINE — 18 DECEMBER 2026 23:14 UTC

GitHub `main` and Codespace `/workspaces/KRYPTOMAN` are synchronized to `6eb3e814546fa2f3dcbd6bd6ad60c91395c01e95`. Full Codespaces audit `50408485044` passed: 85 safe files, 0 missing/different, clean worktree, Python compile/import and MD/TXT alignment passed. Regression results: 277 passed, 10 skipped, 14 subtests; integrated suite 48 passed. Public Bybit dry run `50408105510`: 10 instruments, 1 final-approved analysis scenario, 9 NO TRADE/rejected, 0 invariant violations, 0 orders. No live Telegram delivery or trade execution was performed. Historical replay, out-of-sample performance, actual Telegram/position lifecycle and 24/7 soak remain unverified. See [KRYPTOMAN_AUDIT.md](KRYPTOMAN_AUDIT.md) for the full verification record; these tests do not establish profitability or production certification.



## CRITICAL LOSS PREVENTION & ENTRY QUALITY — authoritative update (2026-12-19)

This section is the current controlling addendum. If an older paragraph in this document conflicts with it, this addendum takes precedence; historical notes are not evidence of current runtime behavior.

The final MAIN.PY pre-Telegram gate revalidates fresh ticker age, LONG/SHORT direction, MTF conflict state, the current scenario approval state, crowding/exhaustion, Entry Zone, SL/TP geometry, opposing support/resistance before TP1, and remaining TP2 net reward/risk after estimated fees, slippage and applicable funding. Missing critical context fails closed. TP2 Net R/R must remain at least the existing `MIN_REWARD_TO_RISK = 1.5`; target prices remain structure-derived and must not be moved to manufacture a passing ratio. The gate also rejects insufficient remaining TP1/TP2/TP3 movement potential.

HISTORICAL — superseded by the 19 Dec 2026 current policy at the top of this document. Previous runtime rule: The MTF policy remains 4h → 2h → 1h → 30m → 15m → 5m → 1m. 5m establishes the scalp direction, 15m confirms, 30m and senior structure can veto, and 1m is forecast/entry timing only. A strong single senior structural conflict, an opposing senior majority, opposing CHoCH, or strong 30m structural conflict blocks unless the configured confirmed structural-reversal exception is satisfied. Crowding and funding/Long-Short Ratio are risk context, not standalone direction signals.

Signal-performance snapshots capture decision context and outcome fields, including MAE/MFE; this is not proof of strategy profitability. TP/SL events must be grounded in actual price observations, not unrealized PnL. The bot does not execute trades; the user opens and manages positions manually.

This addendum describes the current code path and its tests; it does NOT certify every specification item or production readiness. Final readiness requires the full regression suite, successful live-market data validation, TP/SL event-path verification, and Codespace synchronization confirmation. A live-market dry run that cannot obtain the dynamic universe because of HTTP/API access failure is inconclusive, not a pass.


---

KRYPTOMAN CURRENT BEHAVIORAL CONTRACT — 2026-12-19

This current contract is authoritative for runtime behavior. Any earlier conflicting trading rules in this document are HISTORICAL / SUPERSEDED. The detailed operator specification is the user-approved “PROACTIVE IMPULSE FORECAST & PRECISION SCALPING ENTRY SPECIFICATION”; the master Markdown and TXT copies must remain aligned in requirements and language-specific presentation.

REQUIRED EXISTING-BOT FLOW (no duplicate engine, bot, MAIN, or project):
MARKET REGIME → PROACTIVE IMPULSE FORECAST → DIRECTION/TARGET → ADAPTIVE ENTRY ZONE → PULLBACK MONITOR → EXHAUSTION/REJECTION → STRUCTURAL RECLAIM / CONFIRMED RETURN → FINAL ENTRY/RISK GATE → FINAL LONG/SHORT ONLY.

MANDATORY GUARDS:
- Keep all existing MTF, structural, data-quality, crowding/participation, risk and final Telegram gates strict; never bypass or weaken them to increase signal count.
- Required decision frames are fresh and valid 4h/2h/1h/30m/15m/5m. 5m/15m provide working direction; higher frames are mandatory regime/structure vetoes. A critical opposing BOS/MSS/CHoCH or strong structural conflict blocks unless a separately confirmed structural reversal qualifies.
- 1m is entry timing and counter-impulse/pullback lifecycle only; it cannot independently define global direction. Forecast and Entry Zone remain internal, not Telegram alerts. A zone touch alone is never a signal.
- Every final signal must revalidate fresh price/data, forecast identity/age, current MTF/structure, pullback confirmation, Entry Zone, late-entry risk, participation/crowding, opposing levels, structural SL, realistic TP1/2/3, and net R/R after fees/spread/slippage immediately before Telegram enqueue.
- Telegram emits only final LONG or SHORT. Never emit NO TRADE, preliminary forecast, developing/early/weak setup, or unconfirmed signal. No exchange order execution; user trades manually.
- Scenario expires/cancels on invalidation break, stale age, changed market regime/target, lost zone, opposing impulse/structure, or non-realistic TP1. Never chase price or manufacture TP/SL geometry.
- Probability figures are prohibited unless calibrated and tested on out-of-sample historical data. Directional score/confidence is not win probability.
- Validation must include historical replay without future-data leakage, TP1-before-SL, net results after costs, MAE/MFE, late-entry and false-forecast rates, separate LONG/SHORT/regime breakdown, tests for adverse cases and at least one valid setup. Offline unit tests alone do not certify profitability or 24/7 readiness.
- Codespace and GitHub source must be verified by exact HEAD and file hashes; compile, import, full regression, live Telegram, sustained runtime and historical performance are distinct release checks.

Do not create backup copies or duplicate documentation. Preserve secrets, user data, Supabase and Telegram identity/configuration.

## 2026-12-19 CURRENT IMPLEMENTATION STATUS — LATE ENTRY / TP1 PATH GUARD

The existing MAIN final pre-Telegram gate now calculates direction-aware live progress from the scenario's planned entry to TP1. A candidate is rejected at 60% or more path consumption, independently of the ATR-expanded zone-edge check. Invalid planned-entry/TP1 geometry fails closed. Approved reports record `planned_entry_to_tp1_path_progress_pct` for auditability.

Regression case: WLDUSDT LONG planned entry 0.2649, TP1 0.2697, live price 0.2689 is approximately 83.33% along the planned path and is rejected as late. This fixed threshold is a conservative guard, not a calibrated probability or proof of profitable edge. Historical replay, cost-aware TP1-before-SL statistics, and out-of-sample comparison remain required before any accuracy/profitability claim. Hosted public Bybit validation recently returned HTTP 403; a live-market result is not certified by that run.


## ACTIVE TRADING POLICY OVERRIDE — 2026-12-19
This current rule overrides any older or historical trading-policy statement in this document: KRYPTOMAN establishes the global direction from validated, senior-first MTF structure 4h → 2h → 1h → 30m → 15m → 5m. 1m has zero directional vote and is used only to detect/classify a local counter-impulse, correction and confirmed swing/liquidity endpoint for the prospective limit-entry zone. A final scanner LONG/SHORT is allowed only when the validated 1m corrective context and structural entry zone exist, the main MTF scenario remains intact, and all existing data, structure, liquidity, cost, SL/TP and Net R/R filters pass. Generic S/R or Fibonacci cannot replace a missing 1m correction-entry anchor. Ordinary 1m counter-movement does not flip or cancel the main trend; confirmed structural break does. Scanner Telegram sends final LONG/SHORT only; intermediate forecasts/zone states remain internal. No automatic exchange execution. Historical audit text below remains historical and is not a substitute for this active policy.


## 20 December 2026 — MAIN-integrated 1m entry confirmation

The active branch now connects `impulse_forecast.py` as a deterministic entry-timing helper inside `main.py`, not as a second scanner or directional engine. LONG/SHORT direction still comes only from the unified MTF decision. Prepared zone, approach, and zone-touch states remain internal and cannot send preliminary Telegram trade alerts. Final signal admission waits for the same MTF direction to complete the closed-1m-candle rejection/exhaustion then directional-break sequence, with the existing final market gate still required. Post-zone confirmation expires after two closed 1m candles (approximately two minutes); failure cancels the setup rather than chasing price. Runtime forecast state/statistics use the existing persisted runtime-state file. No trading execution, account access, amount sizing, or leverage setting is added. This is an implementation statement, not a performance claim; CI and live/paper validation remain required before deployment.


## Current entry-search policy (supersedes older entry-timing wording)

- Main direction remains approved by the existing senior-first MTF + structure + risk gates. 1m and 2m are timing/location only and cannot set direction.
- MAIN starts prospective entry search from validated 1m structure and completed 2m bars aggregated from consecutive 1m Bybit candles. A fully confirmed opposing 1m impulse is not required.
- Entry Zone uses 1m/2m confirmed swing/support/resistance/liquidity levels, ATR/volatility and optional Fibonacci confluence; no fixed percentage or ATR-only target.
- One per-symbol lifecycle searches at most 120 seconds/two completed 1m candles. Zone touch alone is not entry; closed-candle local rejection and directional continuation are required. Missed/expired/invalidated scenarios cannot be chased or reused.
- Existing final MTF, 5m/15m, freshness, risk, SL/TP, cost, RR, position/reversal and Telegram deduplication gates remain mandatory. Telegram emits only final approved LONG/SHORT.
- 2m is synthesized within existing MAIN; no independent scanner, decision engine or extra Bybit interval feed.
- Offline regression tests and live dry-run do not establish profitability or paper-trading readiness.
