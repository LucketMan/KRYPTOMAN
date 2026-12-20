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

The existing MAIN pipeline remains the only decision engine. A scenario is persisted and monitored after approval; Telegram final LONG/SHORT is not queued until a closed candle has retested the entry zone and a distinct later closed candle confirms a directional reaction beyond the zone, followed by fresh final MTF, structural, data-quality, risk and market gates. Confirmation may use 1m (optional timing), 5m, 15m, 30m, 1h, 2h or 4h; 1m/2m cannot be a mandatory prerequisite. Zone approach, touch-only, intermediate confirmation, internal NO TRADE and diagnostics remain off Telegram. Manual exchange entry only; no auto-execution, leverage or position sizing. All historical sections below are subordinate to this policy wherever wording conflicts. This policy change does not claim profitability or production readiness.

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

## 19 DECEMBER 2026 — PROACTIVE 1M COUNTER-IMPULSE FORECAST (IN REVIEW)

The supplied runtime log showed pre-entry approved candidates but no final trade-signal queue acceptance. Its earlier MMTUSDT 1m snapshot showed bearish LH/LL structure, price below EMA20 and a negative MACD histogram, while the family-majority classifier leaned LONG and masked the counter-impulse. A later live Codespace snapshot showed the opposite case: MMTUSDT 1m was BULLISH, price 0.18380 versus EMA20 0.18125 (about 1.20 ATR), RSI 68.86, Stochastic 86.4, and price 0.21 ATR below the Keltner upper band at 0.18424. The old classifier incorrectly treated same-side BULLISH structure/EMA20/MACD as a LONG counter-event, which took priority over the proactive SHORT pullback forecast and prevented it from being built. The corrected classifier recognizes an observed counter-impulse only when it opposes the prevailing 1m family direction; same-side continuation is evaluated separately for proactive overextension.

The existing 1m timing path now recognizes two distinct cases:
1. An already-forming counter-impulse when local structure trend, price versus EMA20, and MACD histogram align against the MTF continuation.
2. An anticipatory pullback forecast before a counter-direction candle sequence is established, when at least 3 of 4 independent 1m extension checks agree: distance from EMA20 of at least 1.0 ATR, RSI extension (65/35), Stochastic extension (85/15), and price within 0.25 ATR of the relevant Keltner band. A confirmed local BOS/CHoCH in the opposite direction prevents this anticipatory forecast.

For a LONG continuation, a qualified upward 1m extension forecasts a corrective SHORT impulse toward a validated structural support/entry zone; SHORT is mirrored toward structural resistance. ATR is used only to measure extension, enforce the valid target-distance band (0.35–3.0 ATR), and set zone width. If the nearest structural pivot is too close, the helper selects the next nearest confirmed structural/liquidity level inside that band; it never substitutes a synthetic ATR target. The forecast event is entry-timing context only: it cannot set global direction, approve a trade, bypass MTF/structure/risk/TP/SL/final Telegram checks, or execute orders. If the evidence is incomplete, no forecast is invented.

The prepared zone remains internal until the existing approved-scenario reminder conditions are met. The one-shot reminder must identify that it is NOT a confirmed entry. Final LONG/SHORT still requires zone retest, a distinct later closed-candle directional reaction, and a fresh final MTF/risk/price gate. Confirmation is timeframe-flexible across 1m, 5m, 15m, 30m, 1h, 2h and 4h; 1m is optional timing, not a mandatory gate. INITUSDT's neutral 1m snapshot and other nonqualifying cases remain unforced; no message count target is imposed.

The 3-of-4 extension rule is a conservative engineering heuristic, not a calibrated probability or demonstrated trading edge. Regression tests cover both directions, insufficient extension evidence, observed counter-impulses and 1m-only scope. This branch is not production-ready until the GitHub workflow passes and Codespace Apply/Finalize plus fresh market dry-run are confirmed. Historical replay and false-forecast/TP1-before-SL statistics remain outstanding.
## 19 DECEMBER 2026 — LOG FOLLOW-UP AND ENTRY-ZONE REMINDER FIX

- Runtime follow-up is merged in commit `4b91e079ba63b85e85393cef31d0b9083aeb86ae`: the existing 1m lifecycle may send one deduplicated Entry Zone approach/touch reminder only when the linked scenario is still fully approved, active, symbol/direction-matched, and there is no user-confirmed open position for that symbol. The message explicitly says it is NOT a confirmed entry. Final LONG/SHORT still requires the later confirmed 1m pullback and fresh final MTF/risk/price gate.
- The same change reports **pre-entry approval** separately from Telegram delivery-queue acceptance, so an approved candidate is no longer mislabeled as a delivered/final signal. Missing funding remains unknown and is reported as excluded, not included at zero cost.
- The supplied `1 (10)(1).txt` runtime log shows 15 scan summaries; each reports 10 successful analyses, 0 failed analyses and 0 validation errors. It contains 88 `SCENARIO_NOT_CREATED` suppressions and 52 `MANDATORY_1M_ENTRY_FORECAST_MISSING` suppressions. Those are fail-closed admission outcomes, not exceptions to be bypassed. The log's final summary had 2 pre-entry approvals but 0 delivery-queue acceptances; this is precisely why the summary wording was corrected.
- News collection was partial rather than fully clean: the final collector status reported 43/45 direct-feed requests successful, with CryptoSlate returning HTTP 403 and the Bitcoin Magazine URL redirecting to HTTP. The feed list now uses the current Bitcoin Magazine `/feed` endpoint and substitutes BeInCrypto's published `/feed/` endpoint for the blocked CryptoSlate URL. Community RSS 404/429/timeouts remain optional-source conditions and must never gate trading decisions.
- PR #82 regression workflow passed 310 unittest cases (10 optional skips) and 60 pytest cases; compile and undefined-name checks passed. This is offline/source verification, not proof of live Telegram delivery, market profitability or 24/7 reliability. Codespaces synchronization is confirmed only by the Apply/Finalize workflow results for the resulting main commit.

---

---

CURRENT POLICY OVERRIDE — 2026-12-19
KRYPTOMAN AI — CRITICAL LOSS PREVENTION & ENTRY QUALITY

This is the active behavioral standard for the existing KRYPTOMAN AI project. It supersedes any conflicting legacy wording below, including older timeframe priorities, signal-admission rules, early Telegram alerts, Entry Zone handling, and TP/SL event rules. Preserve the existing architecture, Supabase, Telegram configuration, and manual-trading model; do not create another bot, engine, or signal system.

MANDATORY DECISION ORDER
4h → 2h → 1h → 30m → 15m → 5m → 1m. Для допуска обязательны свежие валидные 4h/2h/1h/30m/15m/5m; 1m обязателен для цикла counter-impulse → Entry Zone → pullback → exhaustion/rejection → confirmed return, но не определяет глобальное направление. Подтверждённый встречный BOS/MSS/CHoCH или сильный структурный конфликт блокирует сценарий, кроме подтверждённого структурного разворота. 1d — только фон.

A direction is not enough. Reject late/exhausted entries, price outside the valid Entry Zone, insufficient space to opposing S/R, weak or opposing market participation, dangerous crowding/reversal conditions, invalid structural invalidation, excessive/noisy SL, unreachable or level-conflicted TP, and inadequate Net R/R after fees/slippage. Never distort SL/TP to manufacture approval.

ENTRY LIFECYCLE
1m counter-impulse forecast → objectively calculated Entry Zone → wait for pullback into/near the zone → exhaustion/rejection check → confirmed return in trade direction → final validation. No final signal after the zone is lost or the scenario becomes stale/superseded.

FINAL TELEGRAM GATE
Run immediately before delivery on every signal path, not only the 1m-forecast path. Recheck fresh price/data, scenario timestamp and identity, current MTF/structure, direction, Entry Zone, impulse/reversal risk, participation/crowding, opposing levels, SL/TP geometry, remaining potential, Net R/R, and an existing confirmed position. Any critical failure cancels delivery. Telegram receives only final LONG/SHORT; NO TRADE and preliminary forecasts remain internal. No automatic order execution.

TP/SL events require actual direction-aware market-price touches; unrealized PnL or forecasts are not proof. Performance records include every delivered signal, including losses, with MAE/MFE and available fees/slippage/PnL. Tests must cover adverse cases and at least one valid setup. Never claim readiness or profitability without evidence from executed tests and representative performance data.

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
- 30m, 1h, 2h, 4h, 1d — дополнительный контекст. Отсутствие старшего ТФ само по себе не блокирует сигнал; запрет допустим только при доказанном существенном структурном конфликте.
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

# KRYPTOMAN source audit — 16 December 2026

## Scope
Reviewed the live working source branch `fix/position-risk-reversal` in `LucketMan/KRYPTOMAN`. The audit covered actual-fill confirmation, TP target geometry and event generation, position-monitor persistence, post-entry technical assessment, reversal-state progression, Telegram system-event routing, the unified MTF decision gate, controlling specifications, regression tests and the CI workflow.

## Confirmed defects and corrections

### 1. False TP_HIT immediately after opening a position
The scenario-fill path could retain a target already crossed relative to the user-reported actual fill and record `tpN_hit_at_confirmation`. The monitor could then compare the current Last Price with all stored targets and announce a TP immediately after registration. A stale/mismatched first quote could also appear to cross a target before the monitor had observed the unhit side.

Corrections:
- A target on the wrong side of the actual user-reported fill is never eligible for a TP_HIT alert.
- Targets already marked hit at confirmation or in the live position state are skipped.
- Each target is armed only after a fresh Last Price is observed on its unhit side; only a later quote crossing that level can emit TP_HIT.
- If the first quote is already beyond a target, the monitor does not claim that it observed a new TP crossing.
- A newly reached TP is marked hit in the position record so it cannot be announced again.

### 2. Position reversal assessment could use pre-entry evidence
The previous post-entry check accepted a 5m/15m candle that began before the actual fill but closed after it. The reversal snapshot key also included 1m updates, allowing position-state progression/clearing to react to a new 1m candle even when primary 5m/15m candles had not changed.

Corrections:
- Position reversal confirmation now requires 5m and 15m candles that began at or after the actual fill.
- Position reversal stages advance only on a new 5m/15m snapshot, not on 1m-only updates.
- A 1m-only observation cannot independently create or confirm a position reversal.
- Historical note: the earlier implementation delivered qualified 1m observations to Telegram. This behaviour was removed on 16 December 2026 after operator feedback; current policy is local audit logging only. The opposite-side 1m veto remains active internally.
- A confirmed opposite thesis queues only one position-linked opposite-direction scan; it does not place or reverse an exchange order.

### 3. Position monitor could crash while waiting for fresh post-entry candles
The normal state `POST_ENTRY_CONFIRMATION_PENDING` was produced before the required post-fill candles existed, but its interpretation string was missing. That caused a KeyError during technical reassessment.

Correction:
- Added an explicit safe interpretation for the pending state. This was a historical crash fix only; the former post-entry 5m/15m candle-wait behavior is superseded and is not an active signal/entry timer. Current entry confirmation is 1m zone retest plus a distinct later 1m recovery candle.

## Signal-quality and MTF review
HISTORICAL — superseded by the 19 Dec 2026 current policy at the top of this document. Previous runtime rule: Current main uses 5m direction + 15m confirmation; directional scoring and the 4-of-5 family vote are anchored to that primary pair. 30m is optional context and only a strong opposing structural break can block. 1h/2h/4h are senior risk frames; one opposing frame without strong opposing structure is context; a single senior frame with opposing direction, opposing STRUCTURE and at least 4/5 opposing technical families hard-blocks, but an opposing majority (at least two available frames) hard-blocks unless the confirmed structural-reversal exception is satisfied. No 5m close-count wait exists. 1m forecasts corrective pullback zones and confirms entry timing; it cannot set direction. Structural/risk/data checks remain. Deterministic regression tests verify these gates, but they do not establish historical predictive accuracy or guarantee profitable signals.

## Verification
- Python compilation of `main.py`, `emergency_risk.py`, and `telegram.py`: **PASS**.
- Full unittest discovery on code revision `850d57d45e4a72899ca4a2e973814b77efa3fb7a`: **PASS — 242 tests, 10 skipped**. Skipped tests are optional blockchain tests; blockchain remains disabled by default.
- Regression coverage includes TP first-quote arming and later crossing, wrong-side/already-passed targets, one-way TP hit state, post-fill candle eligibility, 1m-only reversal rejection, primary-timeframe reversal progression, local-only early 1m observation logging with Telegram gateway suppression, and the 4-of-5 MTF policy.
- Master Markdown/TXT specifications, logic-compliance document, README and this audit have been aligned with the corrected behavior.

## Not yet verified
- The repository branch has been updated, but synchronization of these files into the running Codespaces workspace has not yet been confirmed.
- The already-running Python process has not been restarted on this source revision.
- A live Telegram dry run against the active bot and a live Bybit public-market soak have not been performed.
- Historical/backtest signal-quality evaluation and sustained 24/7 stability remain release gates.

**Release status: NOT PRODUCTION-READY. Do not use the runtime for real-money decisions until the Codespaces files are synchronized, the process is restarted, and the TP/reversal behavior is manually verified.**


## 16 December 2026 — post-entry candle and TP false-alert hardening

The active branch `fix/position-risk-reversal` now requires:
- A fresh Last Price on the unhit side of each valid TP to arm that target, followed by a later fresh quote crossing the target. A first quote already beyond TP cannot generate an immediate TP hit.
- Actual-fill geometry validation and one-way hit flags remain mandatory.
- Reversal evidence candles must have opened at or after the actual fill. A candle that began before the fill is not post-entry evidence, even if it closed after entry.
- Reversal stage transitions require a new 5m/15m primary snapshot; 1m-only changes cannot advance, confirm, or clear the position reversal state.
- Historical behaviour (superseded 16 December 2026): a strong opposite-side 1m event was delivered to Telegram. Current behaviour is local audit/runtime logging only; the internal opposite-side veto still blocks a conflicting fresh LONG/SHORT candidate as NO TRADE.

GitHub Actions run `49777061148` on the active branch: **PASS** — Python compilation passed; **242 tests passed, 10 optional blockchain tests skipped**. This is offline verification only. The active Codespace has not yet been confirmed synchronized or restarted; no live Telegram/Bybit incident replay has been performed. Historical signal-quality review and a 24/7 soak test remain release gates.

**Runtime status: not yet verified in the active Codespace. Keep real entries disabled until synchronization and live checks are completed.**

## 16 December 2026 — full tracked-file audit and stronger pre-entry reversal veto

### Repository inventory
- Audited branch: `fix/position-risk-reversal`, then created isolated fix branch `fix/strong-opposite-1m-gate`.
- Tracked repository inventory at audit start: **50 files** — 32 Python files, 11 Markdown/TXT/requirements documents, 4 GitHub Actions workflows, 1 SQL migration, and 2 configuration/ignore files.
- All 11 Markdown/TXT/requirements documents were fetched and reviewed, including both master-spec copies, compliance matrix, README, migration/setup notes and prior audit.
- The master Markdown and TXT specifications had a wording mismatch in section 13; the plain-text copy was aligned. Table/heading presentation remains intentionally plain text.

### Additional signal-quality defect
The 1m early-event detector previously required at least two aligned families plus a separate structure/liquidity/Keltner/volume event. A strong three-family momentum turn could therefore be missed when the candle, RSI and MACD had already aligned but no separate structure/participation/volatility event had printed.

### Changes on `fix/strong-opposite-1m-gate`
- Added a second fail-closed 1m event path: at least three independent families, score margin >=1.0, a closed candle in the event direction, RSI >=55 for LONG / <=45 for SHORT, and MACD histogram confirming the same direction.
- Added a final Telegram-enqueue guard: a persisted active opposite-side 1m warning blocks a normal conflicting LONG/SHORT scenario even if an earlier quality gate did not carry the warning through. The position-linked reversal-only scan remains a separate permitted path.
- Added regression tests for strong 1m momentum detection without a structure event and for the final dispatch veto.
- Updated the controlling master Markdown/TXT specifications, logic-compliance document, README and compliance matrix to describe the actual thresholds and final veto.

### Verification and deployment boundary
- The previous active-branch CI run `49777061148` passed compilation and **242 tests, 10 skipped** before these additional changes.
- GitHub Actions run `49778897183` on the isolated patch branch: **PASS** — compilation passed; **244 tests passed, 10 skipped**. Both newly added regressions passed.
- After merge, GitHub Actions run `49779237810` on `fix/position-risk-reversal`: **PASS** — compilation passed; **244 tests passed, 10 skipped**.
- This GitHub audit does **not** prove the live Codespaces filesystem is synchronized. The running Codespace, already-running Python process, Telegram delivery order and the user's exact incident have not been directly inspected or replayed.
- No historical/backtest evaluation can prove future signal accuracy. The bot must not be described as guaranteed accurate or production-ready based only on offline tests.

**Historical status snapshot: additional 1m reversal safeguards are merged into `fix/position-risk-reversal` and offline CI passed; Codespaces synchronization, process restart and live incident replay remain pending.**


## 2026-12-16 — Post-entry Take-Profit confirmation fix

### Defect found
- Scenario-linked position confirmation classified TP levels already crossed by the user's actual fill as `tp*_hit_at_confirmation=True`.
- The position record copied those flags into `tp*_hit`, so a target reached before the position existed could be treated as an earned TP.
- This contradicted the controlling rule that TP success requires a fresh post-entry LAST_PRICE observation on the unhit side followed by a later crossing.

### Fix merged
- Pre-entry target crossings are now stored only as `tp*_preentry_crossed` diagnostics.
- New confirmed positions always start with TP1/TP2/TP3 unhit.
- Legacy runtime records with `tp*_hit_at_confirmation` are migrated back to unhit state and must re-arm from the unhit side before a later crossing can generate TP_HIT.
- Added three focused regressions and updated the late-manual-fill compliance test.
- PR #8 merged into `fix/position-risk-reversal` at merge commit `f3d0f31702746b62dc29cf138b2ce62fc2f30878`.
- GitHub Actions run `49780330423`: **PASS** — compilation and full regression suite; 247 tests ran, 10 optional blockchain tests skipped.

### Deployment boundary
- The repository branch contains the fix. The user's live Codespace has not yet been confirmed synchronized, and its running process has not been restarted.
- TP success still means the market's public LAST_PRICE reached/crossed the target after a fresh unhit-side observation; it does not prove the user's exchange order was filled or closed.


## 16 December 2026 — fresh Codespaces snapshot review

The uploaded snapshot was created at **2026-12-16 13:36:37 UTC**.

### Workspace state
- The Codespaces Git working tree is on branch `main`, HEAD `da0822b223923bec133e16d222ef6f9401e4fd84`.
- The KRYPTOMAN source files are present in the workspace but appear as untracked files relative to that old bootstrap commit.
- `CODESPACES_APPLIED_FIX_MANIFEST.txt` reports that 46 files were copied from `fix/position-risk-reversal` at commit `011f3a20`.
- The latest verified post-entry TP correction is later: PR #8 merge `f3d0f31702746b62dc29cf138b2ce62fc2f30878`, CI run `49780330423` (247 tests passed, 10 optional blockchain tests skipped). Therefore the uploaded workspace manifest does not prove that the latest TP correction is present.

### Existing apply workflow caution
- The workspace contains an untracked `.github/workflows/apply-adaptation-to-codespaces.yml` targeting the older branch `kryptoman/adaptation`, not the current canonical `fix/position-risk-reversal`.
- Its hard-coded cleanup list includes audit/snapshot files and old module names. Do not execute that workflow unchanged against the current workspace.
- The snapshot also contains active Runner internals, `_work`, `externals`, `_diag` and runtime logs. These are not safe to delete while the self-hosted Runner may be using them.

### Actions taken
- Updated `README.md`, `SPEC_COMPLIANCE_MATRIX.md` and `TELEGRAM_SUPABASE_SETUP.md` to report the 247-test latest CI result and the older Codespaces snapshot revision.
- Added a guarded Codespaces apply workflow on the canonical branch and a main-branch trigger. It backs up the workspace, copies tracked project files, preserves secrets/databases/Runner state, and does not delete files or start MAIN.
- No workflow run for the new trigger is visible yet. Consequently, the live Codespaces workspace has **not** been confirmed synchronized. No cleanup or bot restart has been performed.

**Current release gate:** synchronize the latest `fix/position-risk-reversal` source into `/workspaces/KRYPTOMAN`, verify the apply workflow and local compilation/tests, then perform controlled Telegram/Bybit checks. Do not start real-money trading based solely on repository CI.


## 16 December 2026 — remove non-actionable 1m Telegram notifications

- Operator requirement: no standalone 1m EARLY WARNING / DEVELOPING REVERSAL messages in Telegram. These are market observations, not actionable entry signals, and were creating notification noise.
- `main.py` `_emit_early_market_warnings()` now persists 1m event state and local audit records only; it reports `warnings_queued=0` and does not enqueue a Telegram message.
- `telegram.py` `send_system_event()` has a second fail-closed guard: `MARKET_EARLY_WARNING` returns `SUPPRESSED_NON_ACTIONABLE_EARLY_OBSERVATION` before message formatting or queue insertion.
- Regression tests in `test_signal_safety_regressions.py`, `test_telegram_event_regression.py` and `test_spec_compliance.py` assert local logging, zero queueing, and gateway suppression.
- The internal opposite-side 1m veto remains active before normal LONG/SHORT Telegram scenario enqueue; only the noisy standalone observation notification is disabled. Open-position reversal logic still relies on fresh closed 5m/15m evidence.
- `MASTER_TRADING_SPEC.md` and `MASTER_TRADING_SPEC.txt` now state the same policy. `MASTER_TRADING_LOGIC_COMPLIANCE.md`, `SPEC_COMPLIANCE_MATRIX.md` and `README.md` were aligned; no current normative document authorizes sending 1m early observations to Telegram.
- Verified Codespaces finalization run [49818857743](https://github.com/LucketMan/KRYPTOMAN/actions/runs/49818857743): workspace synchronized to `main` commit `d33ba8aa9d67a594d25338297f40b843225f2f68`; compilation passed; 237 tests passed, 10 skipped, 14 subtests passed; Telegram and Supabase read-only preflight both returned exit code 0.
- Remaining limitation: a previously claimed Telegram message cannot be recalled. The running bot must be restarted to load the synchronized code; historical signal quality and live 24/7 behaviour are not certified by offline tests.


## 16-Dec-2026 — Strong impulse signal-quality hardening (offline regression PASS)

The repeated user-reported failure mode is a short counter-move being promoted to SHORT shortly before a materially larger move in the opposite direction. This is a signal-quality defect, not a Telegram wording issue. The following fail-closed gates were added on branch `fix/strong-impulse-signal-quality`:

- MTF weights were rebalanced: 5m/15m reduced; 1h/2h/4h increased.
- MTF policy clarification: senior support is not mandatory. Current rule: 1h/2h/4h are senior risk frames; one opposing frame without strong opposing structure is context; a single senior frame with opposing direction, opposing STRUCTURE and at least 4/5 opposing technical families hard-blocks, but an opposing majority (at least two available frames) blocks unless aligned 5m+15m structure and candidate-direction CHoCH on 30m plus at least one senior frame confirm reversal. Only an independently validated strong structural conflict may veto under the current explicit risk gate.
HISTORICAL — superseded by the 19 Dec 2026 current policy at the top of this document. Previous runtime rule: - Historical gate note (superseded): current 5m establishes direction and 15m confirms, with 4-of-5 families voting from either primary frame; missing one non-core family alone is not a veto, while missing/invalid core primary data or overall direction conflict blocks.
- Existing 5m direction + 15m confirmation; 30m context/strong-conflict only, four-of-five family consensus, CHoCH vetoes, structural Entry/SL/TP and cost checks remain in force. The former two-closed-5m temporal confirmation is removed.
- Regression tests were updated for the stricter senior-frame and synchronized-impulse requirements.

This is a quality filter, not a forecast guarantee. It deliberately reduces signal frequency and may miss some fast reversals. GitHub Actions run `49823612461` passed Python compilation, undefined-name checks and 249 offline regression tests (10 optional skipped). The branch is not merged to main or applied to the active Codespace. Historical replay of the XAUUSDT and BARDUSDT incidents is still required before production use.


## 16-Dec-2026 — Active Codespace strong-impulse deployment and audit

- PR #13 merged into `main`; the strong-impulse gates are now the controlling source.
- Codespaces apply run `49825502757` copied 52 source/documentation files, compiled core Python modules, and passed 239 tests (10 skipped, 14 subtests).
- A subsequent apply run `49825699402` synchronized the finalizer safety change; compilation and the full root test suite passed again.
- Full live Codespaces audit run `49825537053`: 0 missing reference files; one temporary difference was the finalizer workflow, subsequently synchronized by run `49825699402`. It found 16 Markdown/TXT documents; the master MD and TXT specs each had 102 lines. Compile exit 0, root tests 239 passed / 10 skipped / 14 subtests, MAIN import PASS.
- Audit identified 591 additional workspace files, predominantly self-hosted Runner binaries/diagnostics, local SQLite databases, append-only logs, runtime state and generated manifests. These were not deleted because they are runner infrastructure or user/runtime data. Only generated Python/test caches were cleaned. The two explicitly identified obsolete bootstrap artifacts were removed only after exact marker/path verification.
- Automatic hard-reset finalizer was disabled; its workflow remains manual-only. This avoids races where a stale expected commit could abort a concurrent Codespaces synchronization.
- The active Codespace was synchronized from `main`; the bot was not started. Historical replay for XAUUSDT/BARDUSDT, Telegram live delivery, live price-path quality and sustained 24/7 stability remain unverified. Passing offline tests do not certify profitability or production readiness.


## 2026-12-16 — TP1 achievement notification correction

- Intermediate `PROFIT_MILESTONE` events are suppressed by the position Telegram event filter; an R-multiple milestone is not reported as an achieved trading target.
- The Telegram fallback label explicitly states that a profit milestone is not TP1.
- The specification defines TP1 achievement only as a fresh post-entry Last Price crossing of the TP1 level in the trade direction. A first monitoring quote already beyond TP1 does not prove a new crossing.
- This confirms market-price level crossing only; it does not claim that an exchange order filled or that profit was realized.
- Regression workflow passed after the filter and self-test expectation update. Codespaces synchronization of this correction is pending its apply workflow.


## 2026-12-16 — full Codespaces synchronization audit

- Full audit run [49828353119](https://github.com/LucketMan/KRYPTOMAN/actions/runs/49828353119) completed successfully against `main`.
- Repository inventory: 58 tracked tree entries. Live workspace inventory: 657 safe-to-list files after excluding secrets and selected runner internals.
- Reference comparison: 0 missing files; 1 differing file (`.github/workflows/full-codespaces-audit.yml`), which had been edited immediately before this audit. The workspace Git checkout reported `main...origin/main [behind 3]`; this is a commit-history difference and must not be repaired with a blind hard reset.
- Python compile passed; MAIN import passed; root regression suite passed: 239 passed, 10 skipped, 14 subtests. Master Markdown/TXT specs both have 111 lines.
- 601 untracked/extra workspace files were identified. They are predominantly Runner binaries and diagnostics, local databases, logs, lock/runtime state, `один.txt` and generated manifests. They were preserved because the audit cannot safely classify them as disposable. Duplicate content mostly belongs to Runner support files, logs and lock files.
- Added `_diag/` to `.gitignore` so Runner diagnostics are not accidentally committed. A follow-up apply is required after the README, ignore rule and apply-workflow trigger updates to make the repository and workspace content match again.
- No live bot process was started or stopped; no database, user log, secret or Runner component was deleted.


## 16 December 2026 — suppress premature open-position reversal alerts

- Operator requirement: Telegram must not announce EARLY or DEVELOPING reversal stages, and must not suggest closing a position when the market is merely unclear or one timeframe/indicator turns against the trade.
- Root cause found in the active code: `_filter_position_telegram_events()` allowed `REVERSAL_WARNING` at the DEVELOPING stage and passed `EXIT_WARNING` even when the market state was `MARKET_UNCLEAR`. The monitor also converted a thesis transition to MARKET_UNCLEAR into an EXIT_WARNING event.
- Corrected MAIN: only the position reversal state machine's `CONFIRMED` transition can pass `REVERSAL_WARNING`; EARLY, DEVELOPING and CANCELLED are internal only. Removed the MARKET_UNCLEAR-to-exit-notification path.
- Added a second fail-closed gate in `telegram.py`: EARLY_REVERSAL_WARNING and EXIT_WARNING are rejected; REVERSAL_WARNING requires `reversal_stage=CONFIRMED`, `technical_assessment.state=OPPOSITE_CONFIRMED`, and fresh post-entry 5m/15m confirmation.
- Updated `test_signal_safety_regressions.py`, `test_telegram_event_regression.py`, the controlling MD/TXT specifications, compliance document and compliance matrix.
- GitHub Actions run [49843567085](https://github.com/LucketMan/KRYPTOMAN/actions/runs/49843567085): **PASS** — compilation and undefined-name checks passed; 251 tests passed, 10 optional tests skipped.
- This verifies offline logic only. Historical signal replay, live Telegram delivery and active Codespace synchronization/restart remain unverified. No signal can be guaranteed to reach TP1; production readiness remains unverified.


## 16 December 2026 — final confirmed-reversal hardening and Codespaces apply

- PR #14, **KRYPTOMAN: precision, strict signals and confirmed-only reversal alerts**, was merged into `main` at merge commit `08815a0c6865e6c78ad5600514b91ad047abbc76`.
- The final reversal policy is enforced twice: MAIN sends only `REVERSAL_WARNING` when the staged state is `CONFIRMED`; the Telegram gateway independently requires `reversal_stage=CONFIRMED`, `technical_assessment.state=OPPOSITE_CONFIRMED` and `post_entry_confirmation_ready=true`. EARLY, DEVELOPING, MARKET_UNCLEAR and cancelled states are not exit notifications. The MARKET_UNCLEAR-to-exit path was removed.
- GitHub Actions regression run [49844252739](https://github.com/LucketMan/KRYPTOMAN/actions/runs/49844252739): **PASS** — core compilation, undefined-name checks and **251 tests passed, 10 optional blockchain tests skipped**.
- Codespaces apply run [49844252551](https://github.com/LucketMan/KRYPTOMAN/actions/runs/49844252551): **PASS** — copied 52 tracked project files from merge commit `08815a0c6865e6c78ad5600514b91ad047abbc76` into `/workspaces/KRYPTOMAN`, compiled core modules and passed **241 tests, 10 skipped, 14 subtests**. A backup was created at `/workspaces/KRYPTOMAN_BACKUP_before_sync_49844252551`.
- The Codespaces workflow inspected running KRYPTOMAN processes/services and found none; it did not start or stop the bot. Secrets, local databases, logs and self-hosted Runner internals were preserved.
- The master Markdown and TXT specifications both contain 113 lines. Their prose requirements are aligned; Markdown table syntax is represented as plain text in the TXT version.
- **Still not verified:** live Telegram delivery after this revision, replay of the user's XAUUSDT/BARDUSDT incidents, historical/backtest TP1-before-SL statistics, fresh Supabase connectivity on this exact revision, and sustained 24/7 operation. Passing offline tests does not guarantee TP1 or certify production readiness.


## 16 December 2026 — final Telegram precision and Codespaces verification

- PR #15 merged as commit `11ee2d594cd2c91e42616b903d66f38e213b92fa`.
- Final LONG/SHORT Telegram cards format Entry Zone, SL and TP1-TP3 with up to 10 decimal places instead of Python's default six significant digits. This prevents low-priced contracts from displaying collapsed or ambiguous levels.
- Regression `test_telegram_signal_prices_preserve_low_price_precision` verifies 1000PEPEUSDT Entry Zone `0.003536 – 0.003538`, SL and all three TPs.
- Restored the emergency market-activity risk paragraph in `MASTER_TRADING_SPEC.txt`; MD and TXT now express the same reversal and emergency-risk policy. Both master specifications are dated 16 December 2026.
- GitHub Actions run [49844882448](https://github.com/LucketMan/KRYPTOMAN/actions/runs/49844882448): **PASS** — compilation and undefined-name checks passed; 252 tests passed, 10 optional tests skipped.
- Codespaces apply run [49845015154](https://github.com/LucketMan/KRYPTOMAN/actions/runs/49845015154): **PASS** — 52 tracked files copied from the merged main commit, core compilation passed, 242 tests passed, 10 skipped, 14 subtests passed. A pre-sync backup was created.
- Process inspection found no active KRYPTOMAN Python bot process or system service. No bot process was stopped or started.
- No tracked project file was deleted: the 52-file tree consists of active runtime modules, tests, migration/schema, docs and workflows. Runner internals, local databases, logs, secrets and unknown workspace files were preserved.
- Remaining release gates: historical/backtest signal replay, live Telegram delivery verification and sustained 24/7 soak test. Offline tests cannot guarantee TP1 or profitability.


## 16 December 2026 — preserve post-fill entry-quality warning

- A final gateway review found that suppressing all `EXIT_WARNING` events also suppressed a separate, valid warning emitted when the user's actual fill differs from the planned entry/SL/TP geometry.
- MAIN now emits this case as `ENTRY_QUALITY_WARNING`, not as a reversal-related `EXIT_WARNING`.
- Telegram has a dedicated event priority/title for `ENTRY_QUALITY_WARNING`; the fail-closed reversal gate continues to reject `EARLY_REVERSAL_WARNING` and `EXIT_WARNING`, and accepts `REVERSAL_WARNING` only with CONFIRMED + OPPOSITE_CONFIRMED post-entry MTF evidence.
- Added a gateway regression ensuring entry-quality warnings remain deliverable.


## 16 December 2026 — final PR #17 verification and Codespaces sync

- PR #17 merged as `e7251c1293091da4a773a002512b254c1dc9d59a`.
- GitHub Actions run [49847102569](https://github.com/LucketMan/KRYPTOMAN/actions/runs/49847102569): **PASS** — compile and undefined-name checks passed; 254 tests passed, 10 optional tests skipped.
- Codespaces apply run [49847270591](https://github.com/LucketMan/KRYPTOMAN/actions/runs/49847270591): **PASS** — 52 tracked files copied from the exact merged `main` commit; core modules compiled; 244 passed, 10 skipped, 14 subtests passed. Backup created at `/workspaces/KRYPTOMAN_BACKUP_before_sync_49847270591`.
- The bot process/service inspection returned no running KRYPTOMAN process or service. The workflow did not start or stop a bot.
- The confirmation-button recovery diagnostic now distinguishes already-attached keyboards, legacy sent cards without markup, and cards not marked SENT. It never sends a detached legacy keyboard.
- No tracked project files were deleted. The workspace's runner internals, databases, logs, secrets and unknown files remain preserved.
- Remaining unverified: historical signal replay/backtest quality, live Telegram event delivery and sustained 24/7 operation. Offline tests do not guarantee TP1 or profitability.

## 2026-12-16 — synchronized 5m/15m opposite-impulse veto merged

### Change
- PR #18 (`fix/primary-reversal-impulse-veto`) was reviewed and squash-merged into `main` as commit `cee50187a30ec8786e3ab154e665a0a1918de588`.
- `main.py` now carries per-frame price, EMA20/EMA50, RSI14, MACD histogram and Supertrend direction into the unified 5m/15m diagnostics.
- The signal-quality gate rejects a candidate when BOTH closed primary frames show price/EMA and MACD evidence against the candidate, plus at least one independent confirmation (EMA alignment, RSI regime or Supertrend). The rule is symmetric for LONG and SHORT and resolves to NO TRADE; it does not force the opposite side.
- Two symmetric regression tests were added to `test_signal_safety_regressions.py`.

### Verification
- GitHub Actions run `49852550110`: **PASS**. Checkout, dependency installation, core compilation, Ruff undefined-name checks and the complete unittest discovery step all completed successfully.
- Merge commit: `cee50187a30ec8786e3ab154e665a0a1918de588`.

### Remaining release gates — NOT VERIFIED by this change
- This patch addresses only one countertrend-signal failure mode. It does not certify the complete decision pipeline, entry revalidation, actual-fill handling, all Entry/SL/TP paths, monitor lifecycle, or the QQQUSDT historical replay.
- The active Codespaces workspace has not yet been confirmed synchronized to the merge commit. The Codespaces apply workflow must complete successfully and its manifest/commit must be checked before claiming synchronization.
- The user's requested 3m and 6h role descriptions differ from the repository's currently documented eight-frame configuration (1m, 5m, 15m, 30m, 1h, 2h, 4h, 1d). Do not silently add or remove timeframes; reconcile the controlling specification with the actual configured set before changing runtime configuration.
- Historical/backtest signal quality, live Telegram/Bybit replay and sustained 24/7 soak remain unverified. No production-readiness claim is permitted.

**Release status: NOT PRODUCTION-CERTIFIED. Keep real-money execution disabled.**

## 16 December 2026 — unified final decision gate merged

### Defect
The signal-quality function could return a rejected candidate while leaving its nested profitability scenario marked approved. The Telegram gateway also required the top-level and scenario approvals, so this was an inconsistent internal state rather than proof that a rejected signal had been delivered.

### Correction
- PR #19 merged into `main` as `0d9f0f043da5667a0cf67b75f82903bdb2988997`.
- When the mandatory signal-quality decision rejects a candidate, the nested scenario is now also forced to `approved=false`, `signal_approved=false`, and `scenario_status=REJECTED`.
- Rejection reasons are retained and deduplicated.
- Both bullish and bearish opposite-impulse regression cases now assert that a rejected candidate cannot retain an approved scenario.
- GitHub Actions run `49856001686` for PR #19 completed successfully (compile, undefined-name checks and full unittest discovery).

### Deployment
- The merge commit is in GitHub `main`.
- Codespaces apply must now be run against this merge commit and its resulting manifest/test output checked. Earlier successful apply runs were against the preceding commit and do not prove this merge is present in the workspace.
- Do not claim active Codespaces synchronization until the apply run explicitly reports commit `0d9f0f043da5667a0cf67b75f82903bdb2988997` and passes its offline tests.

### Remaining release gates
- Full QQQUSDT historical replay from the supplied 16 December 2026 log is not yet demonstrated.
- All 12 requested scenario classes have not yet been individually evidenced in test reports.
- Historical signal accuracy, drawdown, TP/SL distribution and sustained 24/7 stability are not established by unit tests.
- Actual exchange fill remains distinct from user-confirmed tracking; no exchange execution is enabled.

**Release status: NOT PRODUCTION-CERTIFIED. Keep real-money execution disabled.**


## 16 December 2026 — complete live Codespaces workspace audit and Git finalization

- Full audit workflow run [49857326805](https://github.com/LucketMan/KRYPTOMAN/actions/runs/49857326805) inspected the live workspace on runner `codespaces-696613`. At audit time, every tracked source file from GitHub was present (MISSING 0); only the audit workflow file differed because it had just been edited to launch the audit. The workspace Git branch was three commits behind and 17 tracked paths reflected newer copied source; this was a Git metadata lag, not missing source.
- Live compilation passed; `main.py` imported successfully; offline tests passed: **246 passed, 10 skipped, 14 subtests**.
- The master Markdown/TXT copies were compared: both had 120 lines and matching counts for LONG, SHORT, NO TRADE, TP1-TP3, required timeframe names, Last Price and reversal terms. Their presentation differs only where Markdown formatting is used.
- The live workspace contained local runtime state, SQLite databases, news archive, logs, runner binaries/diagnostics and the operator's `1.txt` log (about 5.3 MB). These were preserved, not treated as source files or deleted. Generated Python/test caches were safely removed by the audit workflow.
- Git finalization run [49857780889](https://github.com/LucketMan/KRYPTOMAN/actions/runs/49857780889) created a pre-finalization backup, moved Codespaces `main` to commit `6a8f478a7b7e0b4152795e9bf9dca71b2a95a042`, and confirmed a clean tracked working tree. The three local files `1.txt`, `CODESPACES_APPLIED_FIX_MANIFEST.txt` and `KRYPTOMAN_CODESPACE_VERIFICATION.txt` remained untracked and were preserved.
- Read-only live checks passed: Telegram bot identity/private destination; Supabase PostgreSQL connection, required `knowledge_memory` and `market_observations` columns, and read permissions. No database data was changed.
- The final post-sync compile and regression suite passed again: **246 passed, 10 skipped, 14 subtests**. No bot process was started and no exchange orders were placed.
- Local Codespaces logs, generated reports and `1.txt` are now ignored by Git to prevent accidental commits. No runtime database, market log or user diagnostic file was deleted.

**Release status remains NOT PRODUCTION-CERTIFIED.** Historical QQQUSDT replay, predictive signal-quality statistics, controlled live Telegram/Bybit incident replay and sustained 24/7 soak remain outstanding. Offline checks and configuration preflights do not prove profitable signals.


## Historical verified state — 16 December 2026 (supersedes earlier deployment-status notes)

- PR #23, `Distinguish neutral 5m/15m participation from missing diagnostics`, is merged into `main` at `7ed7c533970ca01ef604dea450faa18407215570`.
- Historical implementation note (superseded by the 18 December family-vote policy): valid weak/non-directional participation is NEUTRAL and does not vote; the family can now contribute on either primary 5m or 15m frame, without a duplicated both-frame participation subgate. Missing/invalid inputs remain absent.
- GitHub Actions run [49876190354](https://github.com/LucketMan/KRYPTOMAN/actions/runs/49876190354) passed core compilation, undefined-name checks and 263 tests; 10 optional blockchain tests were skipped.
- Codespaces apply run [49876324319](https://github.com/LucketMan/KRYPTOMAN/actions/runs/49876324319) is queued. Workspace synchronization is NOT YET VERIFIED. Inspect the run's backup path, applied commit manifest, compile/test results and final Git status before claiming it is synchronized.
- The separate Codespaces snapshot run [49876269607](https://github.com/LucketMan/KRYPTOMAN/actions/runs/49876269607) targets the `port/kryptoman-full-source` working branch; it is not evidence that the canonical `main` source has been applied.
- The current patch does not prove that the historical QQQUSDT SHORT was correct or profitable. Historical replay, predictive performance statistics, live Telegram/Bybit incident replay and 24/7 soak remain release gates.
- No live trade, exchange order, Telegram test message or database write was performed by this regression run. Keep real-money use disabled until the remaining release gates pass.

Earlier dated entries below are retained as historical audit records; their branch names, test counts and deployment states are not current status.


## Latest repository and Codespaces audit status — 16 December 2026

- Canonical `main` is at `cf5253a8160d206fbd8e3a2ce6024116af879e88` after PR #23 (logic) and PR #26 (documentation) were merged.
- PR #23 regression: compilation and undefined-name checks passed; 263 tests passed, 10 optional blockchain tests skipped. PR #26 documentation-only regression also passed.
- A subsequent source commit `daca42f88514da8739438befd16dc626660d481d` improved three-cycle live-validation reporting: neutral participation state, correct symbol/candidate counts, and verification of three distinct closed 5m candles without changing trading gates.
- Codespaces apply run [49876962362](https://github.com/LucketMan/KRYPTOMAN/actions/runs/49876962362) is queued for the current main revision. The prior fresh Bybit validation run 49874298976 completed with a report-checker failure; details are recorded below. Revalidation run 49876774398 and current-main Codespaces apply run 49876962362 are queued.
- The repository contains 54 tracked files, including 9 Markdown documents, 1 master specification TXT, and requirements.txt. This is a repository inventory only; the live Codespace may contain additional runtime TXT/MD files.
- No live Codespaces inventory, document comparison against the live workspace, final Git status, or apply manifest has yet been obtained in this audit cycle. Do not mark workspace sync or cleanup complete.
- Preserve user data, logs, SQLite/Supabase state, credentials, Runner files and backups. Delete only files identified as generated caches or confirmed obsolete artifacts with exact evidence.
- Historical QQQUSDT replay, predictive performance, live Telegram/Bybit incident replay and 24/7 soak remain unverified. Production certification remains withheld.


## Fresh Bybit validation result — run 49874298976

The three-cycle public-Bybit dry run completed with a validation failure, not a trading signal failure: 30 unified reports were captured across three cycles, but the report validator incorrectly flagged duplicate symbols across different cycles and the top-level candidate summary did not match the per-cycle candidate counts. No candidate was approved; no Telegram notification or exchange order was sent. The report artifact is attached to run 49874298976. Source commit `daca42f88514da8739438befd16dc626660d481d` corrects per-cycle symbol/candidate accounting and checks three distinct closed 5m timestamps. Revalidation run [49876774398](https://github.com/LucketMan/KRYPTOMAN/actions/runs/49876774398) is queued; its result must be inspected before treating the three-cycle validation as passed.


## Latest audit update — 16 December 2026

- Current canonical main: `4696fde34947c1a0f5838ebfab0247840b4f55b4`.
- PR #23 participation diagnostics and PR #26 documentation alignment are merged. PR #28 is merged: preliminary timeframe-local warnings are preserved separately and cannot contradict a confirmed unified MTF decision; valid volume/source/senior-context warnings remain. PR #29 is merged: numeric timeframe settings are normalized to labels before coverage validation.
- Latest main regression run [49878242427](https://github.com/LucketMan/KRYPTOMAN/actions/runs/49878242427) passed. Latest three-cycle public-Bybit validation [49878242401](https://github.com/LucketMan/KRYPTOMAN/actions/runs/49878242401) is queued.
- Codespaces apply run [49878650342](https://github.com/LucketMan/KRYPTOMAN/actions/runs/49878650342) is queued for current main. It has not yet run on the self-hosted Codespaces runner.
- Repository source inventory: 54 tracked files, 9 Markdown documents and 1 master specification TXT (plus requirements.txt). Live Codespace inventory, extra runtime files, MD/TXT comparison, final Git status and sync manifest remain unverified.
- Run 49874298976 failed only its report-validation step: cross-cycle repeated symbols were incorrectly flagged and aggregate candidate counts did not reconcile. No signals were approved, no Telegram notifications were sent and no orders were placed. The corrected report logic is in main; revalidation remains queued.
- Preserve user logs, SQLite/Supabase state, credentials, Runner files and backups. No unknown file is to be deleted without exact identification and backup.
- Historical QQQUSDT replay, predictive performance, live event replay and 24/7 soak remain unverified. Production certification remains withheld.


## Historical QQQUSDT SHORT incident — log evidence and open review

The supplied 1 (8).txt records a QQQUSDT 5m SHORT approved and queued to Telegram. The scenario used entry 631.33, stop 631.90, TP1 628.82, TP2 626.97 and TP3 624.57, with reported reward/risk 1.6024. The log later records QQQUSDT SHORT SL_HIT at Mark 632.51. At approval, the report also contained a warning that the long/short account ratio (1.58398) was bullish against the SHORT bias and a weak-volume warning; the 5m family map showed market structure LONG while the unified MTF family consensus was SHORT. The report's higher-timeframe map had 1h NEUTRAL and 2h/4h SHORT, with the required 5m/15m/30m direction aligned.

This confirms a real losing signal and identifies a concrete review point: the opposing derivatives-ratio warning was non-blocking. The log excerpt does not provide a complete user fill/position-event chronology or enough post-entry candles to prove whether a stricter derivatives veto would have prevented the loss without suppressing valid setups. Do not silently change the threshold based on one trade. Replay the full sequence and add regression cases before changing this gate. The older preliminary WATCH/NO TRADE warning also appeared in the final warning list; the later unified-warning-scope fix separates preliminary warnings from final warnings.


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


## HISTORICAL AUDIT STATUS — 17 DECEMBER 2026 (LIVE UPDATE)

- Canonical GitHub `main` is commit `383c6d6d4e3f70d96dc1942fda93f7c35145b343`. The diff from its immediate audited parent `239af35672120bcc5c02f63a6907e1fbe4281c5a` is workflow-only; no trading/runtime source, tests, or trading thresholds changed in that commit.
- Full Codespaces audit run `50011428980` and Codespaces apply/sync run `50011488318` are queued. Latest snapshot run `50012558374` is also queued on the self-hosted Linux x64 runner; GitHub has not assigned a runner (runner ID 0, no runner name/steps). Therefore there is no fresh snapshot artifact and current Codespaces-to-main exact file/hash parity is NOT VERIFIED.
- The prior completed audit `50011310186` was on parent commit `239af356`: it reported safe source hashes MISSING 0 / DIFFERENT 0, clean tracked worktree, compile/import pass, and 257 passed / 10 skipped / 14 subtests. It is not a new verification of commit `383c6d6` or the current live workspace.
- Master spec Markdown and TXT are present and contain matching controlling trading rules; both include older status history. This entry supersedes earlier workspace/snapshot status claims for 17 December. Do not treat queued jobs as completed, and do not claim the Codespace has been changed by this chat until an apply run or fresh artifact proves it.
- Current release gates remain open: fresh workspace inventory/hash parity, fresh post-sync tests, historical QQQUSDT loss replay, measured signal quality and TP1-before-SL statistics, controlled live Telegram/Bybit incident replay, successful fresh market validation, sustained 24/7 soak, and Order Book legacy-score equivalence. No production certification; do not start MAIN for real-money decisions.


## Repository revision clarification — 17 December 2026

The trading/runtime source baseline audited here is commit 383c6d6d4e3f70d96dc1942fda93f7c35145b343. The subsequent audit-status documentation commits change documentation only; they do not alter Python runtime code, tests, trading logic or thresholds. GitHub main now contains those documentation updates. The self-hosted Codespaces audit/apply/snapshot jobs remain queued and the live workspace is not yet verified against the updated repository.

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


## HISTORICAL CODESPACES AUDIT UPDATE — 17 DECEMBER 2026 (SUPERSEDED 18 DECEMBER)

Historical repository main at the time of the 17 Dec report: `7fde37746566bb8cf6db816315a29a462b952991` (`docs: remove stale deployment notes and align audit references`). GitHub Apply run `50025840006` completed successfully on this exact SHA using self-hosted Runner `codespaces-696613`. Its logs confirm that 59 safe tracked project files were applied in place, live Codespaces Git HEAD was set to this SHA, core Python modules compiled, and the offline suite passed: 258 passed, 10 skipped, 14 subtests passed. The workflow did not start or stop MAIN. It preserved .git, secrets, Supabase/database data, project logs/artifacts, virtual environments, Runner installation and caches; no full-project backup was created. Only regenerable project caches were removed.

The automatic Finalize, Full Audit and Fresh Market Validation workflows for this SHA were SKIPPED because this Apply run did not invoke the Finalize workflow. Therefore, a fresh live-workspace file inventory/hash audit and latest-SHA market validation have not yet been completed by those workflows. Do not label the full Codespaces audit as PASS solely from Apply.

The previous fresh public Bybit validation run `50024403397` completed successfully on runtime baseline `bf061c12af0939d02f2bf53a83bf5711c8da9810`. That baseline's Python runtime and trading logic are unchanged in `7fde377`; the later commits are documentation/workflow maintenance. Report: 3 cycles, 12 symbols, 30 market reports, 4 directional candidates, 1 signal candidate and 1 final approved scenario; 29 no-trade/rejected, zero validation violations, 0 exchange orders, and 0 Telegram notifications (dry-run suppression). This is a smoke test of the pipeline, not evidence of signal profitability or live Telegram delivery.

RELEASE GATES STILL OPEN: fresh safe-file/hash audit against this exact SHA; historical QQQUSDT loss replay against complete post-entry candles; out-of-sample predictive performance and TP1-before-SL statistics; controlled Telegram delivery and incident replay; sustained 24/7 soak; and equivalence of Order Book legacy scoring to the user's reference implementation. Offline tests and a successful dry-run do not certify profitability or production reliability. No real-money production approval is claimed.


## Pullback entry + Telegram lifecycle implementation update — 17 Dec 2026

The feature branch now carries confirmed 1m swing pivots from the actual timeframe analysis into the existing mtf_structural_levels report (swing_lows_1m / swing_highs_1m). _pullback_entry_candidates() consumes those levels only when the conservative countertrend-pullback context is validated; 1m pivots do not participate in direction votes. Existing S/R and Fibonacci candidate selection, structural SL/TP, fees, net R/R and final approval remain in force.

Current approach-alert rule: one deduplicated Telegram reminder is permitted when price nears or enters the Entry Zone of a fully approved scenario; it explicitly states entry is not confirmed. Forecast cards, unapproved zones and all other progress remain internal. Confirmed-position monitoring may emit one-shot TP1/TP2/TP3 market-price milestones only after observed crossing; these are not proof of Bybit order fill or closure. No private API or order execution was added.

Regression coverage verifies the internal 1m pullback lifecycle, suppression of forecast/prepared-zone cards, delivery of one approved Entry Zone approach reminder, and final LONG/SHORT validation. This change was merged to main at commit 770166931be88864a28cb0743ee5ebf569330691 on 17 Dec 2026. Regression workflow and Codespaces Apply/synchronization workflows completed successfully for that exact merge SHA. The fresh public-market dry-run is being validated separately; do not treat source sync or regression tests as proof of profitability or production reliability. Do not start MAIN as a production service solely on these results.


## 18 December 2026 — historical correction: remove the two-closed-5m entry wait

This correction supersedes older wording in this document that required mandatory 5m close-count wait (superseded; no timer; 5m direction + 15m confirmation) for final signal timing or entry confirmation.

HISTORICAL — superseded by 19 Dec 2026 current policy: - The unified MTF direction/quality gate evaluates available fresh MTF evidence immediately. There is NO temporal wait for one or two new closed 5m candles, consecutive 5m closes, or a fresh 5m timestamp. Primary 5m/15m directional agreement and 4-of-5 family votes based only on the primary pair; optional 30m context with strong structural veto only; senior frames are optional risk inputs: one opposing frame without strong opposing structure is context; a single senior frame with opposing direction, opposing STRUCTURE and at least 4/5 opposing technical families hard-blocks, but an opposing majority (at least two available 1h/2h/4h frames) hard-blocks unless the confirmed structural-reversal exception passes; primary structural conflict/CHoCH vetoes, data-quality checks, Entry/SL/TP geometry, cost checks, and Net R/R checks remain substantive gates.
- After an already-approved scenario reaches its Entry Zone, entry timing is confirmed on 1m: a 1m candle retests/touches the zone, then a distinct later closed 1m candle confirms renewed movement in the scenario direction by closing beyond the zone with directional candle structure.
- The entry-confirmation function accepts 1m candles only. A 5m candle cannot be used to hold an Entry Zone scenario in RETEST_SEEN while waiting for the former extra 5m close.
- No fixed wait for two newly closed 5m candles is allowed after the Entry Zone is reached. The bot must not chase price after it has moved too far from the planned zone; current risk, structural invalidation and R/R gates remain mandatory.
- A green 1m candle alone is not a LONG; a red 1m candle alone is not a SHORT. Confirmation requires prior zone retest, later distinct candle, direction-consistent close beyond the zone, and continued validity of the approved MTF scenario.
- Regression tests cover immediate evaluation without a 5m timer, a 1m zone retest followed by a distinct later 1m confirmation, rejection of 5m as entry-timing confirmation, duplicate-candle suppression, and no confirmation without a prior zone retest.

This is a source-policy correction, not proof of profitable forecasting. Compile, offline regression, Codespaces synchronization and fresh public-market validation must be checked separately before runtime/production status is claimed.


## 18 December 2026 — historical scalping correction: NO mandatory closed-5m temporal wait

This rule supersedes any earlier requirement for one or two newly closed 5m candles, consecutive 5m closes, 5m temporal hysteresis, or waiting for a fresh 5m timestamp before a directional candidate can proceed.

- The bot evaluates the available MTF evidence immediately on each scan. The 5m frame remains part of analysis and structure context, but its candle close is NOT a timer or extra signal-confirmation step.
- There is no 5m candle-count confirmation stage. The temporal gate is disabled (temporal_required = 0, temporal_observations = 0) and cannot hold LONG/SHORT candidates back as EARLY/DEVELOPING solely because another 5m candle has not closed.
- Existing directional agreement, technical-family consensus, optional senior risk inputs with a hard opposing-majority veto (at least two available 1h/2h/4h frames, subject to the confirmed-reversal exception), structure/conflict vetoes, data validation, pullback forecasting/zone, entry timing, risk, structural SL/TP, fees, and net R/R requirements remain. This correction removes waiting, not substantive signal-quality checks.
- Entry is scalp-timed from 1m pullback/retest and subsequent directional recovery evidence. The 1m frame still cannot independently set trade direction.
- This is not a promise of immediate Telegram alerts: all existing structural, risk, price-location and final approval gates still apply.
- Regression expectation: an otherwise fully aligned MTF scenario is not delayed for a new closed 5m candle; no temporal 5m observation count is required.

Source correction is committed to main.py and the existing regression test. Compile, offline tests, Codespaces synchronization and fresh public-market validation must be checked separately; no profitability or production reliability is implied.


## 18 December 2026 — audit correction: 5m evidence is not a timer

HISTORICAL — superseded by the 19 Dec 2026 current policy at the top of this document. Previous runtime rule: The active runtime requires fresh validated 5m/15m primary data; 30m/senior frames are optional context. The 5m frame remains a required intraday context and can legitimately veto a conflicting structure; however, no signal path may wait for historical 5m candle-count check (superseded; no 5m wait/count), or require a fresh 5m timestamp solely as temporal confirmation. Entry timing after an approved setup is handled on 1m via zone retest and a distinct later recovery candle. A naturally not-yet-closed candle is not treated as closed data, but its closure is not an extra timer beyond the normal data refresh. This policy is documentation-aligned with the current runtime temporal gate set to zero; compile/offline tests do not establish signal quality or profitability.


## 18 DECEMBER 2026 — SCALPING MTF POLICY OVERRIDE (AUTHORITATIVE)

This policy supersedes earlier conflicting MTF/candle-count/senior-frame requirements in this file and in older audit notes:
- 5m supplies the primary scalp direction; 15m must confirm the same side. These are evidence frames, not a candle-close timer. The scan evaluates available fresh data immediately; no one/two closed-5m wait, count, hysteresis, or fresh-5m timestamp is required.
- 30m may be neutral and is context only. A 30m opposing direction alone is not a veto; only a strong, independently evidenced opposing structural break can block the candidate.
- 1h/2h/4h are senior risk frames: one opposing frame without strong opposing structure is context; a single senior frame with opposing direction, opposing STRUCTURE and at least 4/5 opposing technical families hard-blocks; two or more opposing available frames hard-block unless the confirmed structural-reversal exception is satisfied. Missing/neutral frames are not votes.
- Keep the independent 4-of-5 technical-family quality rule, validated core data, structural Entry/SL/TP, fee/slippage-aware net reward/risk, and final approval consistency. Do not duplicate the requirement that Trend, Momentum, and Participation all individually confirm on BOTH primary frames as a second stacked gate.
- A clear opposing structure on both 5m and 15m or synchronized strong opposing primary impulse may veto. 1m is forecast/pullback/entry timing only; it cannot set direction alone.
- Telegram emits only approved LONG/SHORT trade cards. NO TRADE, weak, early, and developing candidates stay internal.

This is a policy correction, not a guarantee of signal frequency or profitability. Verify runtime tests, Codespaces synchronization, live public-market validation, and historical replay separately.


## 18 December 2026 — CURRENT IMPLEMENTATION OVERRIDE (main)

This section is the current active source-policy summary. Older audit chronology records former rules and must not be interpreted as active requirements.

HISTORICAL — superseded by the 19 Dec 2026 current policy at the top of this document. Previous runtime rule: - 5m establishes scalp direction; 15m confirms. Both primary frames are required, fresh and valid.
- 4-of-5 independent technical-family votes are evaluated from 5m/15m only. Senior/context frames cannot dilute the primary family score. No separate Trend+Momentum+Participation confirmation checklist is stacked on BOTH frames.
HISTORICAL — superseded by the 19 Dec 2026 current policy at the top of this document. Previous runtime rule: - 30m is optional context. Neutral or ordinary opposing direction does not veto; only a strong opposing 30m structural break with market-structure opposition and at least 4/5 opposing family directions can block. Separately, an opposing majority of available 1h/2h/4h frames hard-blocks unless the confirmed structural-reversal exception is satisfied.
- 1h/2h/4h are senior risk frames: no mandatory support; one opposing frame without strong opposing structure is context; a single senior frame with opposing direction, opposing STRUCTURE and at least 4/5 opposing technical families hard-blocks; an opposing majority (at least two available frames) hard-blocks unless the confirmed structural-reversal exception is satisfied.
- No 5m candle-close timer/count/fresh-timestamp wait. 1m provides corrective pullback forecast/entry zone, retest and distinct later recovery candle; it never chooses direction alone.
- Structural Entry/SL/TP, real risk geometry, data validity, fees/slippage and Net R/R remain intentional quality gates. Missing funding is an explicit unknown-cost warning, not a standalone signal veto.
- Source edits and offline regression are not live-signal-frequency, profitability or 24/7 reliability proof. Fresh dry-run, Codespaces sync and historical replay must be verified separately.


Current family voting rule: each of the 5 independent families may contribute its one directional vote from either primary 5m or 15m; overall 5m and 15m direction still must agree. No duplicated same-side family vote on both frames is required.


## 18 December 2026 — integrated 1m impulse forecast and delayed final signal

The tracked `impulse_forecast.py` helper is loaded and called by MAIN as an entry-timing lifecycle component, not a second scanner or directional decision engine. Only an already-approved 5m/15m continuation with the 4-of-5 family gate can prepare a forecast. A validated opposing 1m impulse creates a deduplicated PREPARED ENTRY ZONE internal state event with target, manual entry zone, invalidation and Fibonacci context. It is never sent to Telegram. The final approved LONG/SHORT card is deferred until the zone touch, separate 1m exhaustion/rejection and later directional break confirm entry. The final approved LONG/SHORT card is held until the zone is touched, a later 1m exhaustion/rejection candle forms, and a separate 1m directional break confirms the pullback. Forecast state and accuracy counters persist across restart; invalidation, material zone revision, opposite impulse or expiry cancels the pending signal. No 5m close-count or wait is introduced; all SL/TP, costs, net R/R and manual-execution gates remain intact.

## 18 Dec 2026 — current impulse forecast lifecycle

The integrated source now loads `impulse_forecast.py` from MAIN, stores forecast and accuracy state durably, records a one-shot structural/Fibonacci PREPARED ENTRY ZONE internal state event for approved corrective-pullback candidates, defers the final trade card, and advances the lifecycle on validated 1m scan reports. The intended release sequence is zone touch → separate 1m exhaustion/rejection candle → later directional break candle. Forecast invalidation/revision/opposite impulse/expiry cancels pending release. Latest Codespaces SHA `12e594b97a5a4824832a5488bcc98b07944677cd` is synced; core compile, root suite 258 passed/10 skipped/14 subtests, integrated forecast suite 46 passed, and Telegram/Supabase read-only preflight passed. Fresh public Bybit dry-run and historical outcome replay remain unverified; no profitability/24-7 guarantee is claimed.


## HISTORICAL — SUPERSEDED 19 DECEMBER 2026: Telegram release rule — 18 December 2026

HISTORICAL — superseded 19 Dec 2026: 30m/senior frame availability and structural checks are mandatory; confirmed opposing structure blocks.

## Final verification checkpoint — 18 Dec 2026 21:07 UTC

- Latest source/docs checkpoint before this audit update: GitHub main `e011662670b29fdff536d7c6187b06e5b3552054`; Codespace `/workspaces/KRYPTOMAN` was verified on `2cdb57a47218045321aadadf7860d0fb9f25c658`. The remaining difference was a workflow-only change in `.github/workflows/codespace-apply.yml`; a fresh apply run is queued for the newer SHA.
- Codespace compile and offline suites: **262 passed, 10 skipped, 14 subtests passed**; integrated impulse/position/Telegram regressions: **47 passed**. Telegram and Supabase read-only preflight both returned exit 0. Final Git status was clean at the synced SHA.
- Fresh public Bybit dry-run at the synced source: **10 symbols, 6 directional candidates, 4 final-approved scenarios, 6 rejected/NO TRADE, 0 validation violations, 0 exchange orders**. This was one dry-run scan; it is not historical profitability evidence, a 24/7 soak, or a guarantee of live signal outcomes.
- Telegram policy is final approved LONG/SHORT cards only. Forecast zones and all progress/lifecycle events stay internal. No fixed 5m close-count or wait is used. User manually executes and manages exchange positions.
- Final production gates still open: historical losing-trade replay, out-of-sample signal statistics, actual live Telegram and user-confirmed position lifecycle validation, realized close-fill capture, and a sustained 24/7 soak test. Codespaces sync, source-hash audit, compilation and regression suites have now passed.

## Final release gate — 18 Dec 2026 21:15 UTC

- GitHub `main` and Codespace `/workspaces/KRYPTOMAN` are synced exactly to `8dabd57b140e32eb73a210f74e3f86f22f377440`; branch is `main`; both initial and final Git status were clean. Final sync workflow passed.
- Final Codespace compile and offline suites: **263 passed, 10 skipped, 14 subtests passed**; integrated impulse/position/Telegram regression suite: **47 passed**. Telegram and Supabase read-only preflight: exit **0** each.
- Fresh public Bybit data dry run at the synced source: **10 symbols, 4 directional candidates, 3 final-approved scenarios, 7 rejected/NO TRADE, 0 validation violations, 0 exchange orders**. This was a single scan; it does not prove historical profitability, 24/7 reliability, or future trade outcomes.
HISTORICAL — superseded by the 19 Dec 2026 current policy at the top of this document. Previous runtime rule: - Telegram policy: only final fully approved LONG/SHORT cards are deliverable. 1m forecast, prepared zone and lifecycle progress remain internal. No artificial 5m candle-close count/wait; 5m/15m primary MTF and 4-of-5 family gate retained; one opposing senior frame without strong opposing structure is context; strong opposing direction + STRUCTURE + at least 4/5 opposing families on one senior frame hard-blocks, but an opposing majority of available 1h/2h/4h frames hard-blocks unless the confirmed-reversal exception passes.
- Execution remains manual. This verification is for data analysis and signal delivery only; it is not a profitability claim or an auto-trading release.


CURRENT VERIFIED CHECKPOINT — 18 DECEMBER 2026 21:17 UTC

- GitHub main and Codespace /workspaces/KRYPTOMAN are synchronized exactly to b4e744f5f9a93941b3faf9ff467d7a8505f85ced. Branch main; tracked Git status clean at initial/final sync. Codespaces Apply and Finalize succeeded.
- Python core compile passed. Codespace offline suite: 263 passed, 10 skipped, 14 subtests passed. Integrated impulse forecast, position and Telegram regressions: 47 passed.
- Read-only Telegram and Supabase configuration preflight both returned exit code 0.
- Fresh public Bybit dry run on this source scanned 10 symbols: 5 directional candidates, 3 final-approved scenarios, 7 rejected/NO TRADE, 0 pipeline violations, 0 exchange orders. One scan only; no historical profitability or 24/7 reliability is inferred. Telegram delivery was not performed in dry-run.
- Telegram sends only final fully approved LONG/SHORT trade cards. Forecast, prepared entry zone, approach/touch, 1m exhaustion/recovery, weak/developing warnings, NO TRADE and scanner lifecycle stay internal. No artificial 5m candle-close count/wait. Primary MTF is 5m direction + 15m confirmation, 4-of-5 technical family gate; 30m/senior inputs are optional for admission, but a strong opposing 30m structural break and an opposing majority of available 1h/2h/4h frames are explicit hard blocks, subject to the confirmed-reversal exception.
- 1m handles corrective impulse forecast, entry zone retest and distinct later recovery candle; it cannot set direction alone. Structural Entry/SL/TP, risk, fees/slippage and net R/R gates remain.
- Execution remains manual: no exchange orders, wallet/private API, position sizing or leverage selection by the bot. This checkpoint verifies compile, regression and one live public-data pipeline scan, not profitability or future trade outcomes.

## Latest exact Codespaces verification — 18 December 2026 21:43 UTC

- Verified code baseline SHA: `bdb6183efedfb222fe14190165bec06438daec32`; GitHub main and `/workspaces/KRYPTOMAN` match exactly on branch `main`; tracked Git status clean.
- Full Codespaces audit run `50394214059`: 84 safe files compared, no missing or differing files; compile exit 0; full suite 310 passed, 10 skipped, 14 subtests; MAIN import PASS; 19 Markdown/TXT files inventoried; required MASTER_TRADING_SPEC.md/.txt sections and feature anchors aligned.
- Apply run `50394116403`: root suite 263 passed, 10 skipped, 14 subtests; integrated forecast/entry/position/Telegram suite 47 passed; fresh public Bybit one-cycle dry run analyzed 10 symbols, 4 directional candidates, 4 approved, 6 rejected/NO TRADE, 0 invariant violations, 0 exchange orders.
- Finalize run `50394371398`: Telegram and Supabase read-only preflight exit 0 each. Telegram delivery was disabled in the market dry run; this is not an end-to-end live send.
- This verification is a point-in-time pipeline/regression check, not historical signal accuracy, profitability, fill quality, or 24/7 soak evidence. Keep these production gates open until independently measured.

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

The 1m worker never sends the final card: it only marks the pending scenario ready. The next unified 5m scan must revalidate current MTF direction, structural conflicts, scenario identity and final approval. Final Telegram release then requires a fresh ticker, valid Entry Zone geometry, valid SL/TP1, and no prior invalidation, TP1 touch or late move beyond the zone. Stale price or changed MTF/scenario conditions suppress delivery. Crowding only becomes a hard block when combined with at least two independent exhaustion risks; funding and Long/Short Ratio never determine direction alone. The bot remains manual-execution only.

This policy supersedes earlier conflicting summary statements in this file. Historical dated checkpoints remain historical and are not claims about the current revision.


Performance tracking: pre-entry scenarios and user-confirmed positions persist MFE/MAE percentages and, when initial risk is known, R-multiples. Manual close without a reported fill leaves realized PnL explicitly UNKNOWN; last observed unrealized PnL is stored separately. Historical backtesting and profitability remain unverified.

## CURRENT VERIFIED BASELINE — 18 DECEMBER 2026 23:14 UTC

- Source revision: GitHub `main` and Codespace `/workspaces/KRYPTOMAN` both at `6eb3e814546fa2f3dcbd6bd6ad60c91395c01e95` (workflow-only runner-serialization commit; trading Python logic unchanged from the audited source baseline). Codespaces Apply run `50408105510` and Finalize run `50408290361` succeeded. Finalize read-only Telegram identity and Supabase PostgreSQL preflight passed; its focused smoke suite reported 98 passed.
- Full Codespaces audit run `50408485044` succeeded: 85 safe files inventoried; 0 missing and 0 different files; reference and live Git HEAD identical; tracked worktree clean; Python compile and MAIN import passed; Markdown/TXT master-spec section and feature-anchor alignment passed.
- Codespaces root regression groups: 81 passed, 1 skipped, 14 subtests; 65 passed; 131 passed, 9 skipped. Combined: 277 passed, 10 skipped, 14 subtests. Integrated impulse/entry regression suite: 48 passed.
- Fresh public Bybit dry run `50408105510` succeeded in one scan cycle: 10 instruments analyzed, 3 directional candidates, 1 final-approved analysis scenario, 9 NO TRADE/rejected, 0 invariant violations and 0 exchange orders. This was a dry run: no live Telegram delivery and no trade execution. A single scan is not a multi-cycle or profitability test.
- Clean source snapshot artifact from audit run `50408485044`: artifact ID `17275767122`. It excludes secrets, environment credentials, Runner installation/state and local database/runtime data.
- Still unverified: historical replay of the reported losing trades with complete post-entry candles; out-of-sample predictive performance and TP1-before-SL statistics; actual live Telegram delivery and full user-confirmed position lifecycle; reliable realized close-fill capture; and a sustained 24/7 soak test. No profitability claim, production certification or guarantee of loss prevention is made. Exchange execution remains manual.



## CRITICAL LOSS PREVENTION & ENTRY QUALITY — authoritative update (2026-12-19)

This section is the current controlling addendum. If an older paragraph in this document conflicts with it, this addendum takes precedence; historical notes are not evidence of current runtime behavior.

The final MAIN.PY pre-Telegram gate revalidates fresh ticker age, LONG/SHORT direction, MTF conflict state, the current scenario approval state, crowding/exhaustion, Entry Zone, SL/TP geometry, opposing support/resistance before TP1, and remaining TP2 net reward/risk after estimated fees, slippage and applicable funding. Missing critical context fails closed. TP2 Net R/R must remain at least the existing `MIN_REWARD_TO_RISK = 1.5`; target prices remain structure-derived and must not be moved to manufacture a passing ratio. The gate also rejects insufficient remaining TP1/TP2/TP3 movement potential.

HISTORICAL — superseded by the 19 Dec 2026 current policy at the top of this document. Previous runtime rule: The MTF policy remains 4h → 2h → 1h → 30m → 15m → 5m → 1m. 5m establishes the scalp direction, 15m confirms, 30m and senior structure can veto, and 1m is forecast/entry timing only. A strong single senior structural conflict, an opposing senior majority, opposing CHoCH, or strong 30m structural conflict blocks unless the configured confirmed structural-reversal exception is satisfied. Crowding and funding/Long-Short Ratio are risk context, not standalone direction signals.

Signal-performance snapshots capture decision context and outcome fields, including MAE/MFE; this is not proof of strategy profitability. TP/SL events must be grounded in actual price observations, not unrealized PnL. The bot does not execute trades; the user opens and manages positions manually.

This addendum describes the current code path and its tests; it does NOT certify every specification item or production readiness. Final readiness requires the full regression suite, successful live-market data validation, TP/SL event-path verification, and Codespace synchronization confirmation. A live-market dry run that cannot obtain the dynamic universe because of HTTP/API access failure is inconclusive, not a pass.


## SEMANTIC DOCUMENT AUDIT — 19 DECEMBER 2026

Scope: every tracked project documentation file with .md/.txt extension plus README.md and README.txt on GitHub main (17 documentation files; requirements.txt excluded as dependency metadata). The 19 Dec CRITICAL LOSS PREVENTION & ENTRY QUALITY block at the beginning of each document is the active policy. Content below it is historical evidence, setup/operations guidance, test records, or implementation notes; any older trading rule is non-normative where it conflicts with the active block. This audit checked document headings, active rule statements, dated status checkpoints, and known legacy conflicts; it did not infer runtime behavior from prose.

Reviewed files:
- KRYPTOMAN_AUDIT.md / KRYPTOMAN_AUDIT.txt
- MASTER_TRADING_LOGIC_COMPLIANCE.md / MASTER_TRADING_LOGIC_COMPLIANCE.txt
- MASTER_TRADING_SPEC.md / MASTER_TRADING_SPEC.txt
- README.md / README.txt
- SCALPING_IMPLEMENTATION_AUDIT.md / SCALPING_IMPLEMENTATION_AUDIT.txt
- RUNNER_MAINTENANCE.md / RUNNER_MAINTENANCE.txt
- MICROSTRUCTURE_RELEASE_NOTES.md
- NEWS_PERFOMANCE_DIAGNOSTICS.md
- SPEC_COMPLIANCE_MATRIX.md
- TELEGRAM_SUPABASE_SETUP.md
- docs/MIGRATION_PLAN.md

Consistency result: all reviewed files carry the current-policy override at the top. Known conflicting historical MTF/senior-frame, 5m candle-wait, early Telegram, and prior Entry Zone/TP rules are marked HISTORICAL or SUPERSEDED in their relevant sections. README active summary agrees with the current six-frame mandatory coverage, 1m-only entry lifecycle, structural/risk vetoes, final-only LONG/SHORT Telegram, and manual execution. No new parallel system or duplicate documentation file was created.

Limitations: this is a repository text/semantic audit, not a proof that every described feature exists in runtime or behaves correctly. Codespaces file-hash synchronization, compile/import, and automated tests are separate workflow evidence; historical replay, live Telegram/position flow, TP1-before-SL statistics, 24/7 soak, and profitability remain unverified unless a newer run explicitly proves them.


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

## 2026-12-19 — proactive target forecast and final-card update

- User-approved proactive impulse / precision entry contract was added as the current authoritative behavior block to all 17 existing Markdown/TXT/README documentation files. No duplicate documents or project copies were created.
- Existing MAIN profitability scenario now exposes a structural forecast object through fields: forecast direction, validated TP1 target, expected move from planned entry, stop/invalidation price, target basis, and explicit null probability/time horizon until calibration exists.
- Final Telegram signal card now displays a compact Forecast line (TP1 target, expected move, invalidation) while preserving the existing short card layout. Forecast is a structural scenario, not a calibrated probability or exact-time prediction.
- Regression workflow on source commit `cd286c444d0949ddd9507b6e603b4268a3814ce8` completed SUCCESS after the compact card correction. Compile and undefined-name checks passed; position/risk/reversal regression passed.
- Earlier regression on `c285aa6b22f67fb5ce80c16bfd28c6337382a417` exposed two card-length/Telegram self-test failures; corrected in `cd286c4` by collapsing forecast display into one line.
- Hosted public Bybit dry-run `50459801093` failed to retrieve market data because the runner received HTTP 403 from Bybit universe selection; this is an external-data access failure, not a successful live-market validation. No report/candidate data was produced, so current hosted market validation remains INCONCLUSIVE/FAILED.
- Latest Codespace full audit on `cd286c4` did not pass source hash comparison, so do not claim latest commit is fully synced yet. Re-run Apply → Finalize → Full Audit and inspect final HEAD/hash/tests. No production readiness, profitability, live Telegram or 24/7 certification is implied.


## 2026-12-19 LIVE ENTRY QUALITY FIX — TP1 PATH CONSUMPTION

The final pre-Telegram gate now independently measures directional progress from the scenario's planned entry price to TP1 using the live ticker. A candidate is rejected when the live price has already consumed 60% or more of that planned entry-to-TP1 path, even if it remains inside the ATR-expanded entry-zone allowance. The diagnostic metric `planned_entry_to_tp1_path_progress_pct` is recorded on approved scenarios. Missing or invalid planned-entry/TP1 geometry fails closed.

Regression example: WLDUSDT LONG planned entry 0.2649, TP1 0.2697, live price 0.2689 consumes about 83.33% of the planned TP1 path and must be rejected as `FINAL_TP1_PATH_ALREADY_CONSUMED_ENTRY_TOO_LATE`. This gate is a conservative engineering threshold, not a statistically calibrated edge claim; it must be validated against historical replay and out-of-sample results before any accuracy or profitability claim.


## 19 DECEMBER 2026 — DRY-RUN TELEGRAM QUEUE DIAGNOSTICS

The isolated live-market validator now calls MAIN's real `_record_scenario` path instead of replacing it with a capture-only stub. Telegram transport remains simulated and sends no external messages; order execution remains disabled. The report distinguishes a final technical/scenario approval from an actual queue-eligible outcome, including `FORECAST_PENDING`, `ENTRY_FORECAST_REQUIRED`, `QUEUE_REJECTED`, and simulated `QUEUED`. It also records whether a structural 1m forecast and Entry Zone exist. This prevents a dry-run from incorrectly presenting `final_approved=1` as proof that Telegram would have received a final signal. A forecast-pending result is expected until the 1m zone retest, exhaustion/rejection and later recovery are confirmed; a missing-forecast result identifies the exact remaining timing gate rather than bypassing it.


## 19 December 2026 — preserve active impulse lifecycle across scenario refreshes

A code-path review found that an active forecast was reused only when its full forecast ID matched. Because that ID includes calculated target/invalidation prices, a refreshed scenario could replace the per-symbol record and reset accumulated 1m pullback progress even when the same validated counter-impulse episode was still active.

Correction on `fix/preserve-active-impulse-episode`:
- Continue an active or confirmed lifecycle only when the stored and refreshed forecasts have the same non-empty impulse signature and trade direction.
- A changed target/forecast ID no longer resets the active lifecycle for that same episode. The existing lifecycle state machine receives the refreshed forecast and applies its existing material target/invalidation revision cancellation rule.
- A changed/missing impulse signature, changed direction, or terminal state does not inherit the old lifecycle.
- Added regression tests for target-ID refresh preservation and fail-closed rejection of changed, missing, or terminal episode identity.

This correction preserves existing MTF, structural, risk, and final Telegram gates. It does not relax admission thresholds or establish live-market profitability. It requires the branch regression workflow and subsequent Codespaces Apply/Finalize verification before deployment.

## 19 DECEMBER 2026 — TELEGRAM STARTUP READINESS GATE

The scanner must not enter its continuous market loop unless both the durable Telegram delivery worker and the Telegram command listener report `started=True`. A process that scans without delivery can silently miss signals; a process without the command listener cannot reliably receive position-confirmation and monitoring controls. MAIN now fails startup with a clear error before announcing continuous monitoring or scanning. This is a startup-integrity guard only; it does not prove that Telegram messages are ultimately delivered, that Bybit data is healthy, or that a trading setup will pass the strict admission gates. Regression tests cover both services ready, either service unavailable, and missing startup status.


## 19 DECEMBER 2026 — STARTUP RECEIPT ORDERING REGRESSION

The Telegram startup receipt is queued only after both the durable delivery worker and command listener report `started=True` and the fail-closed readiness check passes. A failed command-listener startup must not produce a misleading “scanner started” receipt. Regression tests verify that no receipt is submitted when either service is unavailable and that one receipt is queued when both are ready. The receipt is asynchronous queue submission, not proof of final Telegram delivery.


## ACTIVE TRADING POLICY OVERRIDE — 2026-12-19
This current rule overrides any older or historical trading-policy statement in this document: KRYPTOMAN establishes the global direction from validated, senior-first MTF structure 4h → 2h → 1h → 30m → 15m → 5m. 1m has zero directional vote and is used only to detect/classify a local counter-impulse, correction and confirmed swing/liquidity endpoint for the prospective limit-entry zone. A final scanner LONG/SHORT is allowed only when the validated 1m corrective context and structural entry zone exist, the main MTF scenario remains intact, and all existing data, structure, liquidity, cost, SL/TP and Net R/R filters pass. Generic S/R or Fibonacci cannot replace a missing 1m correction-entry anchor. Ordinary 1m counter-movement does not flip or cancel the main trend; confirmed structural break does. Scanner Telegram sends final LONG/SHORT only; intermediate forecasts/zone states remain internal. No automatic exchange execution. Historical audit text below remains historical and is not a substitute for this active policy.


## Current entry-search policy (supersedes older entry-timing wording)

- Main direction remains approved by the existing senior-first MTF + structure + risk gates. 1m and 2m are timing/location only and cannot set direction.
- MAIN starts prospective entry search from validated 1m structure and completed 2m bars aggregated from consecutive 1m Bybit candles. A fully confirmed opposing 1m impulse is not required.
- Entry Zone uses 1m/2m confirmed swing/support/resistance/liquidity levels, ATR/volatility and optional Fibonacci confluence; no fixed percentage or ATR-only target.
- One per-symbol lifecycle searches at most 120 seconds/two completed 1m candles. Zone touch alone is not entry; closed-candle local rejection and directional continuation are required. Missed/expired/invalidated scenarios cannot be chased or reused.
- Existing final MTF, 5m/15m, freshness, risk, SL/TP, cost, RR, position/reversal and Telegram deduplication gates remain mandatory. Telegram emits only final approved LONG/SHORT.
- 2m is synthesized within existing MAIN; no independent scanner, decision engine or extra Bybit interval feed.
- Offline regression tests and live dry-run do not establish profitability or paper-trading readiness.
