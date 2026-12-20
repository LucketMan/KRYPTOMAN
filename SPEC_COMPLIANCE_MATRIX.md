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

## 19 DECEMBER 2026 — PROACTIVE 1M COUNTER-IMPULSE FORECAST (IN REVIEW)

The supplied runtime log showed pre-entry approved candidates but no final trade-signal queue acceptance. Its earlier MMTUSDT 1m snapshot showed bearish LH/LL structure, price below EMA20 and a negative MACD histogram, while the family-majority classifier leaned LONG and masked the counter-impulse. A later live Codespace snapshot showed the opposite case: MMTUSDT 1m was BULLISH, price 0.18380 versus EMA20 0.18125 (about 1.20 ATR), RSI 68.86, Stochastic 86.4, and price 0.21 ATR below the Keltner upper band at 0.18424. The old classifier incorrectly treated same-side BULLISH structure/EMA20/MACD as a LONG counter-event, which took priority over the proactive SHORT pullback forecast and prevented it from being built. The corrected classifier recognizes an observed counter-impulse only when it opposes the prevailing 1m family direction; same-side continuation is evaluated separately for proactive overextension.

The existing 1m timing path now recognizes two distinct cases:
1. An already-forming counter-impulse when local structure trend, price versus EMA20, and MACD histogram align against the MTF continuation.
2. An anticipatory pullback forecast before a counter-direction candle sequence is established, when at least 3 of 4 independent 1m extension checks agree: distance from EMA20 of at least 1.0 ATR, RSI extension (65/35), Stochastic extension (85/15), and price within 0.25 ATR of the relevant Keltner band. A confirmed local BOS/CHoCH in the opposite direction prevents this anticipatory forecast.

For a LONG continuation, a qualified upward 1m extension forecasts a corrective SHORT impulse toward a validated structural support/entry zone; SHORT is mirrored toward structural resistance. ATR is used only to measure extension, enforce the valid target-distance band (0.35–3.0 ATR), and set zone width. If the nearest structural pivot is too close, the helper selects the next nearest confirmed structural/liquidity level inside that band; it never substitutes a synthetic ATR target. The forecast event is entry-timing context only: it cannot set global direction, approve a trade, bypass MTF/structure/risk/TP/SL/final Telegram checks, or execute orders. If the evidence is incomplete, no forecast is invented.

The prepared zone remains internal until the existing approved-scenario reminder conditions are met. The one-shot reminder must identify that it is NOT a confirmed entry. Final LONG/SHORT still requires zone retest, distinct 1m exhaustion/rejection, later directional recovery, and a fresh final MTF/risk/price gate. INITUSDT's neutral 1m snapshot and other nonqualifying cases remain unforced; no message count target is imposed.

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

## VERIFIED RUNTIME / CODESPACES CHECKPOINT — 18 DECEMBER 2026 21:58 UTC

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
- 30m — дополнительный структурный контекст; сильный встречный пробой 30m блокирует. 1h/2h/4h — необязательные старшие риск-кадры: один встречный кадр остаётся контекстом, но большинство противоположных доступных кадров (не менее двух) блокирует сценарий, кроме подтверждённого структурного разворота. 1d — только фон.
- Нет обязательного ожидания двух закрытых 5m свечей, искусственного confirmation timer или дополнительного ожидания закрытия 5m перед выпуском сигнала.
- 1m не определяет глобальное направление. Он используется встроенным в MAIN механизмом прогноза встречного отката, расчёта entry zone, мониторинга подхода/касания зоны и распознавания завершения отката/возобновления движения.
- Forecast / Entry Zone — внутреннее состояние, не самостоятельный сигнал и не повод спамить Telegram. Telegram выпускает только итоговые LONG/SHORT после единого финального структурного и риск-контроля; слабые/развивающиеся/NO TRADE сообщения запрещены.
- Entry, SL, TP1/TP2/TP3 должны иметь структурное основание с учётом комиссии/проскальзывания и R:R. TP считается достигнутым только при фактическом касании цены.
- После подтверждения пользователем открытия позиции отслеживается подтверждённая позиция; противоположные сигналы/разворотные сообщения требуют реального подтверждённого структурного основания, а не одного 1m шума.
- Синхронизация и запуск подтверждаются только по фактическому commit SHA, git status и результатам compile/full tests; успех одного workflow не означает автоматическую готовность live-запуска.

---

## HISTORICAL REPOSITORY / CODESPACES STATUS — 17 DECEMBER 2026 (SUPERSEDED)

- Current repository main HEAD: `816578c853f7eaca10cf899af6ea7e957c998562`. This commit corrects the documentation audit workflow only; trading/runtime code is unchanged from the already merged and regression-tested runtime commit `770166931be88864a28cb0743ee5ebf569330691`.
- Runtime source was applied to Codespaces at `770166931be88864a28cb0743ee5ebf569330691`; that apply/finalize and regression workflow passed, including compile, 258 passed / 10 skipped / 14 subtests, and main import.
- The latest documentation/audit-workflow commits still need to complete their own Apply → Finalize → Full Audit chain. Do not claim Codespaces HEAD equals `816578c` until the fresh hash audit confirms it.
- A full audit on `7701669` found a false failure in the MD/TXT parity checker: it compared English Markdown headings against the Russian TXT edition literally. The checker has been made language-aware; the new audit must pass before declaring complete.
- Fresh public Bybit dry-run and historical signal-quality replay remain separate verification gates. Offline tests and source synchronization do not prove profitability, Telegram delivery, or production reliability.

# KRYPTOMAN — 16 December 2026 master-spec compliance matrix

Controlling source: [MASTER_TRADING_SPEC.md](MASTER_TRADING_SPEC.md). The plain-text equivalent is [MASTER_TRADING_SPEC.txt](MASTER_TRADING_SPEC.txt).

| Requirement | Implementation / verification |
|---|---|
| Dynamic top-10 Bybit USDT perpetual universe | Implemented: turnover, spread, executable depth, OI notional and activity ranking; no fixed-list fallback. |
| Eight configured timeframes | Implemented: 1m, 5m, 15m, 30m, 1h, 2h, 4h, 1d. |
| 1m timing / 1d context only | Implemented; 1m is an internal entry-timing/pullback input, never global direction. Unvalidated opposing 1m warnings block a conflicting candidate and are rechecked before Telegram enqueue; a validated countertrend pullback is exempt from generic suppression only when 5m/15m remain aligned and structural/risk gates pass. Early/developing 1m observations are local audit only; 1d remains context-only. |
| TP monitor anti-false-hit arming | Implemented: each target must be armed by a fresh Last Price on its unhit side and crossed on a later quote; a first quote already beyond TP cannot emit a hit. |
| Post-entry reversal candle timing | Implemented: 5m/15m candles must have opened at or after the actual fill; candles that began before the fill are excluded. |
| Reversal state snapshot gating | Open-position reversal checks may use fresh closed 5m/15m market snapshots after entry; this is post-entry risk monitoring, not a pre-signal candle-count wait. Entry candidates are evaluated immediately on available fresh 5m/15m evidence. Only approved LONG/SHORT trade cards are sent; weak/developing/NO TRADE states stay internal. |
| Five independent technical families | Implemented in `decisions.py`; caps 2.5 / 2.0 / 2.0 / 2.5 / 1.0; total 10. |
| Four of five families | Implemented in unified MTF consensus; Each counted family may vote from directional evidence on either primary 5m or 15m frame; overall 5m and 15m direction must agree. No duplicated per-family vote on both frames. |
| Strong primary impulse | 5m/15m working direction and 4-of-5 family evidence remain subordinate to mandatory 4h/2h/1h/30m structural/risk gates; confirmed opposing structure blocks. |
| Neutral vs missing participation | Valid but weak volume/trade-flow diagnostics are explicitly recorded as NEUTRAL (no vote); genuinely missing/invalid inputs remain absent and fail closed. |
| Senior timeframe weighting | 4h/2h/1h are mandatory regime/risk gates; all six decision frames must be present. Confirmed opposing senior BOS/MSS/CHoCH or strong opposing structure hard-blocks unless confirmed structural reversal passes. Senior frames do not add extra family votes. |
| Primary timeframe confirmation | 5m/15m establish working direction only after fresh 4h/2h/1h/30m/15m/5m coverage; 30m and senior structure can veto. |
| Senior trend support | 1h/2h/4h are senior risk frames: an opposing majority or a single senior frame with opposing direction + opposing STRUCTURE + at least 4/5 opposing families hard-blocks unless the documented structural-reversal exception is confirmed. No required senior support and no direction/CHoCH-only veto. |
| Two consecutive closed 5m candles (obsolete rule; superseded by immediate 5m/15m MTF evaluation with no candle-count wait) | REMOVED — no 5m candle-count timer, consecutive-close requirement, or fresh-5m temporal wait; evaluate latest available MTF evidence immediately. |
| Opposing CHoCH veto | Opposing CHoCH on both primary 5m and 15m can block. 30m blocks only with strong opposing structure. One senior CHoCH alone is context; a majority-opposed senior direction or a single senior frame with opposing direction + opposing STRUCTURE + at least 4/5 opposing families hard-blocks unless a confirmed candidate-direction structural reversal is present. 1m/1d do not decide direction. |
| Missing/stale required data | Fresh validated 4h/2h/1h/30m/15m/5m data required for admission; missing or stale any required frame fails closed. 1m pullback lifecycle must also pass before final release. |
| Structural Entry and SL | Entry uses S/R or Fibonacci; SL must use a confirmed structural invalidation pivot with ATR/noise buffer. No structural pivot means NO TRADE; ATR-only SL is rejected. |
| Three structural TPs | Requires three distinct ordered S/R, swing or Fibonacci extension levels; no synthetic ATR/R-multiple targets. |
| TP minimum movement | 0.30% / 0.50% / 1.00%, rechecked after conservative tick rounding. |
| Costs and TP2 Net R/R | Taker fees, two-sided slippage and funding estimate included; TP2 Net R/R >= 1.50. Funding absence/invalidity blocks a new scenario. |
| Profit protection | Activates after approx. +2% favorable underlying move; records favorable price and peak net PnL; material giveback plus fresh technical threat required; alert-only. |
| One open position per symbol | **PASS** — confirmed OPEN position symbols are excluded from the entry scanner; same-symbol LONG and SHORT alerts and second registrations are suppressed until user-confirmed close. Position monitoring continues; reversal alerts require confirmed opposite MTF consensus from fresh post-entry structural evidence, with no mandatory 5m candle-count wait. |
| Telegram lifecycle | `ОТСЛЕЖИВАТЬ СИГНАЛ` -> manual fill -> `ОТКРЫЛ СДЕЛКУ` -> actual fill price -> position monitoring. |
| Telegram trade-signal policy | Only qualified LONG/SHORT cards are sent; NO TRADE is internal and the bot stays silent when no setup passes. Position reversal alerts require CONFIRMED + OPPOSITE_CONFIRMED post-entry MTF evidence. Prices on low-priced contracts retain up to 10 decimal places. |
| Entry-quality warning | A distinct ENTRY_QUALITY_WARNING remains deliverable when the actual user-confirmed fill differs from the planned scenario; reversal-related EXIT_WARNING remains suppressed. |
| Concise Telegram signal | Shows symbol, side, Entry, SL, TP1-3, family count, primary 5m direction + 15m confirmation, and risk/structure details. |
| Supplemental feeds | Order Book, OI, funding, news, blockchain and whales are context only. Legacy Order Book score equivalence remains pending the user's reference implementation. |
| Manual execution boundary | No private Bybit account access, wallet access, sizing, leverage recommendation or order execution. |
| Telegram live identity | Previously **PASS** for `@KRYPTOMAN_AI_bot` and configured private destination. Recheck after any Telegram credential change. |
| Supabase live connection/schema | **PASS** in run `49541564427` on an earlier revision: PostgreSQL connection and read permissions verified without changing data. |
| Offline regression suite | **PASS** — GitHub Actions run `49847102569`: 254 passed, 10 optional tests skipped. Codespaces apply run `49847270591`: 244 passed, 10 skipped, 14 subtests; compilation passed. |
| Codespaces source apply | **PASS** in run `49847270591`: 52 tracked files copied from `main` commit `e7251c1293091da4a773a002512b254c1dc9d59a`; compile passed; 244 tests passed, 10 skipped, 14 subtests. A pre-sync backup was created. No KRYPTOMAN process was running; the workflow did not start it. |
| Historical signal quality / 24-7 soak | **NOT VERIFIED.** Required before production readiness. |

## Release decision

HISTORICAL — superseded by 19 Dec 2026 current policy: all six decision frames are mandatory; 30m/senior structural conflicts are hard admission gates.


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


## Historical release verification — 16 December 2026

- Telegram trade cards: qualified LONG/SHORT only; NO TRADE is internal.
- Position reversal Telegram warning: CONFIRMED + OPPOSITE_CONFIRMED only, with new post-entry 5m/15m confirmation; early/developing/unclear/cancelled states are suppressed in MAIN and the Telegram gateway.
- Telegram low-priced contract prices: up to 10 decimal places; regression covers 1000PEPEUSDT Entry Zone and SL/TP formatting.
- Latest GitHub Actions: 254 passed, 10 optional skipped.
- Latest Codespaces apply: 52 files copied, compilation passed, 244 passed, 10 skipped, 14 subtests.
- Still unverified: historical/backtest signal quality, live Telegram delivery and sustained 24/7 operation. The agent is not production-certified.

## Historical verification — 16 December 2026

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


## Historical verification and workspace status — 16 December 2026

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


## Historical authoritative verification — 16 December 2026

- Repository audit/workflow revision: `de598570428eab2081dca729bf55be7e604925f1` (PR #43 merged). Runtime source revision: `e936f153f28b784f3a2c2bcc18666c7188aa485c`; preliminary-warning diagnostics only, no trading-gate changes.
- Regression: **PASS** — main run `49882198197` and PR #43 run `49882704231`; both passed compilation and undefined-name checks with 267 tests passed, 10 skipped.
- Self-hosted fresh Bybit validation `49876774398`: **PASS for pipeline invariants** on prior runtime revision `4696fde` — 3 cycles × 10 symbols, 30 unified reports, 3 distinct closed 5m timestamps, 2 final approvals, 28 rejected/NO TRADE, zero violations. Telegram and orders disabled. This is not a profitability test and predates `e936f15`.
- Hosted Bybit validation `49882198035`: **FAIL / external access** — public dynamic-universe request returned HTTP 403 in all 3 cycles before symbol analysis; zero reports. Fixed-symbol fallback remains prohibited.
- Codespaces apply `49883657468` is queued for repository revision `de598570`. Finalization, live hash audit, complete workspace inventory, post-sync tests and final Git status remain pending. A new self-hosted market validation is configured after finalization.
- Snapshot `49876269607` copied 49 safe files but its manifest records old revision `080d5565e9435614287e40bcd62e868d9417025e`; the snapshot branch is stale and must not be merged into main.
- Main contains 55 tracked files, 9 Markdown documents and 1 master-spec TXT. Master MD/TXT numbered sections and required trading concepts match; full Codespaces audit enforces parity.
- Historical QQQUSDT log confirms an approved/delivered SHORT later reached SL_HIT; an opposing long/short-ratio warning was non-blocking. Full replay remains incomplete; no threshold change is justified from one trade.
- Historical QQQUSDT replay, predictive performance, live Telegram/Bybit incident replay and 24/7 soak remain **NOT VERIFIED**. Production certification withheld.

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
- Multiple Codespaces apply/audit/snapshot runs remain queued on the self-hosted runner. No current live workspace sync, exact safe-file hash parity, current-main full audit, historical QQQUSDT replay, live Telegram/Supabase check, 24/7 soak, or production readiness is confirmed. Do not start MAIN as a production trading service until release gates pass.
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


## HISTORICAL CODESPACES AUDIT UPDATE — 17 DECEMBER 2026 (14:36 CET)

Latest repository main: `7fde37746566bb8cf6db816315a29a462b952991` (`docs: remove stale deployment notes and align audit references`). GitHub Apply run `50025840006` completed successfully on this exact SHA using self-hosted Runner `codespaces-696613`. Its logs confirm that 59 safe tracked project files were applied in place, live Codespaces Git HEAD was set to this SHA, core Python modules compiled, and the offline suite passed: 258 passed, 10 skipped, 14 subtests passed. The workflow did not start or stop MAIN. It preserved .git, secrets, Supabase/database data, project logs/artifacts, virtual environments, Runner installation and caches; no full-project backup was created. Only regenerable project caches were removed.

The automatic Finalize, Full Audit and Fresh Market Validation workflows for this SHA were SKIPPED because this Apply run did not invoke the Finalize workflow. Therefore, a fresh live-workspace file inventory/hash audit and latest-SHA market validation have not yet been completed by those workflows. Do not label the full Codespaces audit as PASS solely from Apply.

The previous fresh public Bybit validation run `50024403397` completed successfully on runtime baseline `bf061c12af0939d02f2bf53a83bf5711c8da9810`. That baseline's Python runtime and trading logic are unchanged in `7fde377`; the later commits are documentation/workflow maintenance. Report: 3 cycles, 12 symbols, 30 market reports, 4 directional candidates, 1 signal candidate and 1 final approved scenario; 29 no-trade/rejected, zero validation violations, 0 exchange orders, and 0 Telegram notifications (dry-run suppression). This is a smoke test of the pipeline, not evidence of signal profitability or live Telegram delivery.

RELEASE GATES STILL OPEN: fresh safe-file/hash audit against this exact SHA; historical QQQUSDT loss replay against complete post-entry candles; out-of-sample predictive performance and TP1-before-SL statistics; controlled Telegram delivery and incident replay; sustained 24/7 soak; and equivalence of Order Book legacy scoring to the user's reference implementation. Offline tests and a successful dry-run do not certify profitability or production reliability. No real-money production approval is claimed.


## Pullback entry + Telegram lifecycle implementation update — 17 Dec 2026

The feature branch now carries confirmed 1m swing pivots from the actual timeframe analysis into the existing mtf_structural_levels report (swing_lows_1m / swing_highs_1m). _pullback_entry_candidates() consumes those levels only when the conservative countertrend-pullback context is validated; 1m pivots do not participate in direction votes. Existing S/R and Fibonacci candidate selection, structural SL/TP, fees, net R/R and final approval remain in force.

ENTRY_APPROACH Telegram reminder is permitted once per fully approved scenario when price approaches or enters its Entry Zone; it is informational, not entry confirmation. Forecast/prepared-zone cards and all other scanner progress remain internal; final approved LONG/SHORT requires complete pullback confirmation and final validation. Confirmed-position TP1/TP2/TP3 crossing events require fresh Last Price observed on the unhit side and are price observations, not proof of Bybit order fill or closure. No private API or order execution was added.

Regression coverage was extended in the existing pullback test module for the real MTF 1m pivot keys and Telegram approach-alert details. This change was merged to main at commit 770166931be88864a28cb0743ee5ebf569330691 on 17 Dec 2026. Regression workflow and Codespaces Apply/synchronization workflows completed successfully for that exact merge SHA. The fresh public-market dry-run is being validated separately; do not treat source sync or regression tests as proof of profitability or production reliability. Do not start MAIN as a production service solely on these results.


## 18 December 2026 — historical correction: remove the two-closed-5m entry wait

This correction supersedes older wording in this document that required mandatory 5m close-count wait (superseded; no timer; 5m direction + 15m confirmation) for final signal timing or entry confirmation.

- The unified MTF direction/quality gate evaluates available fresh MTF evidence immediately. There is NO temporal wait for one or two new closed 5m candles, consecutive 5m closes, or a fresh 5m timestamp. Primary 5m/15m direction and 4-of-5 family votes based only on primary frames, optional 30m strong-structure veto, senior frames are risk context: one opposing frame without strong opposing structure is context; a single senior frame with opposing direction, opposing STRUCTURE and at least 4/5 opposing technical families hard-blocks, but an opposing majority (at least two available 1h/2h/4h frames) hard-blocks unless the confirmed structural-reversal exception passes, primary structural conflict/CHoCH vetoes, data-quality checks, Entry/SL/TP geometry, cost checks, and Net R/R checks remain substantive gates.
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
- Existing directional agreement, technical-family consensus, optional senior risk inputs with a hard opposing-majority veto, structure/conflict vetoes, data validation, pullback forecasting/zone, entry timing, risk, structural SL/TP, fees, and net R/R requirements remain. This correction removes waiting, not substantive signal-quality checks.
- Entry is scalp-timed from 1m pullback/retest and subsequent directional recovery evidence. The 1m frame still cannot independently set trade direction.
- This is not a promise of immediate Telegram alerts: all existing structural, risk, price-location and final approval gates still apply.
- Regression expectation: an otherwise fully aligned MTF scenario is not delayed for a new closed 5m candle; no temporal 5m observation count is required.

Source correction is committed to main.py and the existing regression test. Compile, offline tests, Codespaces synchronization and fresh public-market validation must be checked separately; no profitability or production reliability is implied.


## HISTORICAL 18 DECEMBER MTF POLICY — SUPERSEDED BY 19 DECEMBER CRITICAL LOSS PREVENTION POLICY

This policy supersedes earlier conflicting MTF/candle-count/senior-frame requirements in this file and in older audit notes:
- 5m supplies the primary scalp direction; 15m must confirm the same side. These are evidence frames, not a candle-close timer. The scan evaluates available fresh data immediately; no one/two closed-5m wait, count, hysteresis, or fresh-5m timestamp is required.
- 30m may be neutral and is context only. A 30m opposing direction alone is not a veto; only a strong, independently evidenced opposing structural break can block the candidate.
- 1h/2h/4h are optional senior risk frames: one opposing frame without strong opposing structure is context; a single senior frame with opposing direction, opposing STRUCTURE and at least 4/5 opposing technical families hard-blocks, but an opposing majority (at least two available frames) hard-blocks unless the confirmed structural-reversal exception passes. Their absence, neutral state, direction, or CHoCH alone cannot automatically veto a scalp.
- Keep the independent 4-of-5 technical-family quality rule, validated core data, structural Entry/SL/TP, fee/slippage-aware net reward/risk, and final approval consistency. Do not duplicate the requirement that Trend, Momentum, and Participation all individually confirm on BOTH primary frames as a second stacked gate.
- A clear opposing structure on both 5m and 15m or synchronized strong opposing primary impulse may veto. 1m is forecast/pullback/entry timing only; it cannot set direction alone.
- Telegram emits only approved LONG/SHORT trade cards. NO TRADE, weak, early, and developing candidates stay internal.

This is a policy correction, not a guarantee of signal frequency or profitability. Verify runtime tests, Codespaces synchronization, live public-market validation, and historical replay separately.


## 18 December 2026 — current scalping policy supersedes older matrix rows

- Primary directional scoring and 4-of-5 family count use 5m+15m only. a single 30m/1h/2h/4h directional disagreement cannot reduce the primary family vote or veto by direction alone; strong opposing 30m structure and an opposing majority of available 1h/2h/4h frames remain explicit hard blocks (subject to the documented senior-reversal exception).
HISTORICAL — superseded by 19 Dec 2026 current policy: all six decision frames are mandatory; 30m/senior structural conflicts are hard admission gates.
- 1h/2h/4h are optional senior risk frames: one opposing frame without strong opposing structure is context; a single senior frame with opposing direction, opposing STRUCTURE and at least 4/5 opposing technical families hard-blocks, but an opposing majority (at least two available frames) hard-blocks unless the confirmed structural-reversal exception passes; senior support is not required; one opposing frame or a single senior CHoCH alone is not a veto, but an opposing majority of available 1h/2h/4h frames hard-blocks unless the confirmed structural-reversal exception passes.
- No candle-count wait on 5m; 1m structural pullback zone and later distinct 1m recovery candle provide entry timing.


## 18 December 2026 — family-vote clarification

The 4-of-5 family rule counts a family with directional evidence on either primary 5m or 15m frame. The overall 5m and 15m directions still must agree; each individual family is not forced to duplicate its vote on both frames.

| Integrated 1m impulse forecast lifecycle | Implemented in `impulse_forecast.py` and MAIN runtime state: bounded structural/Fibonacci forecast zone, prepared-zone internal state event (not sent to Telegram), approach/touch, distinct exhaustion and later directional break, then final approved signal release. Forecast persists and cancels on invalidation/revision/expiry. Regression tests cover the lifecycle. |
| 1m entry confirmation vs 5m wait | 1m is entry timing only; no fixed 5m close-count or wait. Final trade card remains deferred until the 1m pullback sequence confirms. |

| Impulse forecast and deferred final signal | MAIN loads the integrated impulse_forecast module; creates a structural/Fibonacci forecast zone and one-shot internal prepared-zone state (not a Telegram notice), persists lifecycle state, then releases the final approved LONG/SHORT only after a zone touch, distinct 1m exhaustion/rejection and later directional break. Cancellation/invalidation prevents stale release. |
| 1m confirmation | 1m is entry timing only; no fixed 5m close-count wait or 5m candle used as the extra entry confirmation. |


## 18 December 2026 — integrated 1m impulse forecast and delayed final signal

The tracked `impulse_forecast.py` helper is loaded and called by MAIN as an entry-timing lifecycle component, not a second scanner or directional decision engine. Only an already-approved 5m/15m continuation with the 4-of-5 family gate can prepare a forecast. A validated opposing 1m impulse creates one deduplicated PREPARED ENTRY ZONE internal state event (never sent to Telegram) only for a fully approved MTF candidate with a validated opposing 1m impulse; it is preparation state, not a final trade card or instruction to enter with target, manual entry zone, invalidation and Fibonacci context. The final approved LONG/SHORT card is held until the zone is touched, a later 1m exhaustion/rejection candle forms, and a separate 1m directional break confirms the pullback. Forecast state and accuracy counters persist across restart; invalidation, material zone revision, opposite impulse or expiry cancels the pending signal. No 5m close-count or wait is introduced; all SL/TP, costs, net R/R and manual-execution gates remain intact.


## HISTORICAL — SUPERSEDED 19 DECEMBER 2026: Telegram release rule — 18 December 2026

Telegram delivery is restricted to the final, fully approved LONG/SHORT trade card. The prepared entry zone and all forecast/lifecycle progress, approach/touch, exhaustion/recovery, early/developing warnings, NO TRADE, weak setups, cancelled/updated/reversal and other scanner events remain internal and are suppressed. The final trade card stays deferred until zone touch → distinct 1m exhaustion/rejection candle → later 1m directional break. No 5m candle-close count, artificial timer, mandatory 30m/senior alignment or duplicate frame-by-frame family gate is allowed. Primary direction remains 5m structure + 15m confirmation with the 4-of-5 family gate; 30m and senior frames are risk context: one opposing frame without strong opposing structure is context; a single senior frame with opposing direction, opposing STRUCTURE and at least 4/5 opposing technical families hard-blocks, but an opposing majority (at least two available 1h/2h/4h frames) hard-blocks unless the confirmed structural-reversal exception passes, with only objectively strong structural conflict allowed to veto.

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

The active senior-timeframe rule blocks an opposing majority (at least two available 1h/2h/4h frames) or a single senior frame with opposing direction + opposing STRUCTURE + at least 4/5 opposing technical families. A single direction disagreement without that structural evidence is context, not an automatic veto. A countertrend exception requires aligned 5m+15m STRUCTURE family votes and candidate-direction CHoCH on both 30m and at least one of 1h/2h/4h. 1m is entry timing only; 1d is background context.

The 1m worker never sends the final card; it only marks the pending scenario ready. The next unified 5m scan must revalidate current MTF direction, structural conflicts, scenario identity and final approval. Final Telegram release then requires a fresh ticker, valid Entry Zone geometry, valid SL/TP1, and no prior invalidation, TP1 touch or late move beyond the zone. Crowding only becomes a hard block when combined with at least two independent exhaustion risks; funding and Long/Short Ratio never determine direction alone. The bot remains manual-execution only.

This policy supersedes earlier conflicting summary statements in this file. Historical dated checkpoints remain historical and are not claims about the current revision.


## Performance evidence

The runtime persists planned-scenario and user-confirmed-position MFE/MAE in percentages and, when initial risk is known, R-multiples. Actual realized PnL remains UNKNOWN when a manual closing fill is not reported; unrealized values are not counted as realized. Historical backtesting and profitability claims remain unverified.

## CURRENT VERIFICATION BASELINE — 18 DECEMBER 2026 23:14 UTC

GitHub `main` and Codespace `/workspaces/KRYPTOMAN` are synchronized to `6eb3e814546fa2f3dcbd6bd6ad60c91395c01e95`. Full Codespaces audit `50408485044` passed: 85 safe files, 0 missing/different, clean worktree, Python compile/import and MD/TXT alignment passed. Regression results: 277 passed, 10 skipped, 14 subtests; integrated suite 48 passed. Public Bybit dry run `50408105510`: 10 instruments, 1 final-approved analysis scenario, 9 NO TRADE/rejected, 0 invariant violations, 0 orders. No live Telegram delivery or trade execution was performed. Historical replay, out-of-sample performance, actual Telegram/position lifecycle and 24/7 soak remain unverified. See [KRYPTOMAN_AUDIT.md](KRYPTOMAN_AUDIT.md) for the full verification record; these tests do not establish profitability or production certification.



## CRITICAL LOSS PREVENTION & ENTRY QUALITY — authoritative update (2026-12-19)

This section is the current controlling addendum. If an older paragraph in this document conflicts with it, this addendum takes precedence; historical notes are not evidence of current runtime behavior.

The final MAIN.PY pre-Telegram gate revalidates fresh ticker age, LONG/SHORT direction, MTF conflict state, the current scenario approval state, crowding/exhaustion, Entry Zone, SL/TP geometry, opposing support/resistance before TP1, and remaining TP2 net reward/risk after estimated fees, slippage and applicable funding. Missing critical context fails closed. TP2 Net R/R must remain at least the existing `MIN_REWARD_TO_RISK = 1.5`; target prices remain structure-derived and must not be moved to manufacture a passing ratio. The gate also rejects insufficient remaining TP1/TP2/TP3 movement potential.

HISTORICAL — superseded by 19 Dec 2026 current policy: The MTF policy remains 4h → 2h → 1h → 30m → 15m → 5m → 1m. 5m establishes the scalp direction, 15m confirms, 30m and senior structure can veto, and 1m is forecast/entry timing only. A strong single senior structural conflict, an opposing senior majority, opposing CHoCH, or strong 30m structural conflict blocks unless the configured confirmed structural-reversal exception is satisfied. Crowding and funding/Long-Short Ratio are risk context, not standalone direction signals.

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


## 19 DECEMBER 2026 — DRY-RUN TELEGRAM QUEUE DIAGNOSTICS

The isolated live-market validator now calls MAIN's real `_record_scenario` path instead of replacing it with a capture-only stub. Telegram transport remains simulated and sends no external messages; order execution remains disabled. The report distinguishes a final technical/scenario approval from an actual queue-eligible outcome, including `FORECAST_PENDING`, `ENTRY_FORECAST_REQUIRED`, `QUEUE_REJECTED`, and simulated `QUEUED`. It also records whether a structural 1m forecast and Entry Zone exist. This prevents a dry-run from incorrectly presenting `final_approved=1` as proof that Telegram would have received a final signal. A forecast-pending result is expected until the 1m zone retest, exhaustion/rejection and later recovery are confirmed; a missing-forecast result identifies the exact remaining timing gate rather than bypassing it.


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
