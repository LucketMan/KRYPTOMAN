# CURRENT AUTHORITATIVE POLICY — 2026-12-19

The user's controlling requirement is **KRYPTOMAN AI — PROACTIVE IMPULSE FORECAST & PRECISION SCALPING ENTRY SPECIFICATION** (14 sections, provided on 2026-12-19). Apply it to the existing KRYPTOMAN architecture and MAIN only. Do not create a second engine, parallel forecast/scanner, bot, project copy, alternate MAIN, or duplicate documentation. Keep current MTF, structural, risk, protection, data-quality and manual-trading filters strict; never relax or bypass them to increase signal count.

Required integrated decision lifecycle: MARKET REGIME DETECTION → PROACTIVE IMPULSE FORECAST → DIRECTION & STRUCTURAL TARGET FORECAST → ADAPTIVE ENTRY ZONE → PULLBACK MONITORING → PULLBACK EXHAUSTION → STRUCTURAL RECLAIM / CONFIRMATION → FINAL ENTRY QUALITY VALIDATION → FINAL LONG/SHORT. Forecasts, prepared zones, touch/confirmation progress, developing setups and NO TRADE are internal only; exception: one deduplicated Telegram reminder may notify that price approaches or enters the Entry Zone of a fully approved scenario, explicitly stating this is NOT a confirmed entry. 1m is entry timing/counter-impulse context only, never global direction. Order flow, order book and external context are optional corroboration, never mandatory decision gates.

Targets and zones must derive from validated structure, actual volatility and available market levels; no fixed universal percentages, fabricated TP, synthetic probability or late price chasing. Every final signal must revalidate scenario freshness/identity, MTF and structure, live price/zone, entry lateness and remaining TP1 potential, structural SL, real TP levels, costs/slippage, liquidity/spread and required Net R/R. Cancel stale, invalidated, exhausted or missed scenarios. Telegram sends final confirmed LONG/SHORT only; manual execution only.

Probability values remain hidden/unavailable until calibrated and independently validated. Collect outcome data and evaluate TP1 hit rate, TP1-before-SL, net expectancy/RR after costs, MAE/MFE, false forecasts, late entries, cancellations, regime, LONG/SHORT and horizon using leak-free out-of-sample historical replay against baseline. Do not enable a new model in signal admission or claim improved accuracy/profitability without demonstrated improvement. Tests must cover forecast → zone → pullback → exhaustion → reclaim → final gate, invalidation/expiry, late entry, adverse/conflicting setups and a valid approved setup. This policy supersedes conflicting legacy requirements below; preserve legacy material only as clearly labeled historical reference.

## 19 DECEMBER 2026 — PROACTIVE 1M COUNTER-IMPULSE FORECAST (MERGED — CODESPACE VERIFIED)

The supplied runtime log showed pre-entry approved candidates but no final trade-signal queue acceptance. Its earlier MMTUSDT 1m snapshot showed bearish LH/LL structure, price below EMA20 and a negative MACD histogram, while the family-majority classifier leaned LONG and masked the counter-impulse. A later live Codespace snapshot showed the opposite case: MMTUSDT 1m was BULLISH, price 0.18380 versus EMA20 0.18125 (about 1.20 ATR), RSI 68.86, Stochastic 86.4, and price 0.21 ATR below the Keltner upper band at 0.18424. The old classifier incorrectly treated same-side BULLISH structure/EMA20/MACD as a LONG counter-event, which took priority over the proactive SHORT pullback forecast and prevented it from being built. The corrected classifier recognizes an observed counter-impulse only when it opposes the prevailing 1m family direction; same-side continuation is evaluated separately for proactive overextension.

The existing 1m timing path now recognizes two distinct cases:
1. An already-forming counter-impulse when local structure trend, price versus EMA20, and MACD histogram align against the MTF continuation.
2. An anticipatory pullback forecast before a counter-direction candle sequence is established, when at least 3 of 4 independent 1m extension checks agree: distance from EMA20 of at least 1.0 ATR, RSI extension (65/35), Stochastic extension (85/15), and price within 0.25 ATR of the relevant Keltner band. A confirmed local BOS/CHoCH in the opposite direction prevents this anticipatory forecast.

For a LONG continuation, a qualified upward 1m extension forecasts a corrective SHORT impulse toward a validated structural support/entry zone; SHORT is mirrored toward structural resistance. ATR is used only to measure extension, enforce the valid target-distance band (0.35–3.0 ATR), and set zone width. If the nearest structural pivot is too close, the helper selects the next nearest confirmed structural/liquidity level inside that band; it never substitutes a synthetic ATR target. The forecast event is entry-timing context only: it cannot set global direction, approve a trade, bypass MTF/structure/risk/TP/SL/final Telegram checks, or execute orders. If the evidence is incomplete, no forecast is invented.

The prepared zone remains internal until the existing approved-scenario reminder conditions are met. The one-shot reminder must identify that it is NOT a confirmed entry. Final LONG/SHORT still requires zone retest, distinct 1m exhaustion/rejection, later directional recovery, and a fresh final MTF/risk/price gate. INITUSDT's neutral 1m snapshot and other nonqualifying cases remain unforced; no message count target is imposed.

The 3-of-4 extension rule is a conservative engineering heuristic, not a calibrated probability or demonstrated trading edge. Regression tests cover both directions, insufficient extension evidence, observed counter-impulses and 1m-only scope. This implementation is merged to main and synchronized to Codespace; see the verified checkpoint below. Historical replay and false-forecast/TP1-before-SL statistics remain outstanding.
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
4h → 2h → 1h → 30m → 15m → 5m → 1m. Для допуска обязательны свежие валидные 4h/2h/1h/30m/15m/5m; 1m обязателен для цикла counter-impulse → Entry Zone → pullback → exhaustion/rejection → confirmed return, но не определяет глобальное направление. 5m/15m задают рабочую сторону после старших фильтров. Подтверждённый встречный BOS/MSS/CHoCH или сильный структурный конфликт блокирует сценарий, кроме подтверждённого структурного разворота. 1d — только фон.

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

# KRYPTOMAN AI

KRYPTOMAN is a deterministic Python analytical agent for Bybit USDT linear perpetual markets. Its controlling trading policy is [MASTER_TRADING_SPEC.md](MASTER_TRADING_SPEC.md); [MASTER_TRADING_SPEC.txt](MASTER_TRADING_SPEC.txt) is the plain-text counterpart.

The agent dynamically selects up to 10 suitable contracts, evaluates eight timeframes, forms one unified LONG/SHORT/NO TRADE decision per symbol, and monitors only positions explicitly confirmed by the user. NO TRADE and preliminary/developing observations are internal only. Telegram trade cards are LONG/SHORT only.

## Controlling trading rules

- Dynamic universe: up to 10 contracts ranked by turnover, spread, executable depth, open-interest notional, activity and intraday suitability. No fixed-list fallback.
- MTF order and coverage: 4h → 2h → 1h → 30m → 15m → 5m, with mandatory 1m pullback lifecycle before final entry timing; all six decision frames must be fresh/valid. 1m never sets global direction; 1d is background only.
- 1m counter-impulse forecast is internal entry timing only. Final LONG/SHORT requires an objectively derived Entry Zone, zone touch/retest, exhaustion/rejection and confirmed return, followed by fresh final MTF/structure/price/risk validation. It cannot bypass any 4h/2h/1h/30m structural veto.
- Validated pullback scenarios use confirmed 1m swing-low/swing-high pivots carried into the existing MTF structural-level report, together with the existing S/R and Fibonacci entry-zone candidates; zones are labeled `PULLBACK_LIMIT_ZONE`. The 1m pivots are entry-timing data only and never vote on direction. User manually places the limit order in Bybit. Price touching the zone is not proof of order fill.
- Forecast approach/touch, exhaustion/recovery, cancellation and missed-entry lifecycle are tracked internally. Telegram may send one deduplicated approach/zone-entry reminder only for an already fully approved scenario, clearly stating entry is not confirmed. Forecast cards, unapproved zones and other progress remain internal; final LONG/SHORT still waits for distinct 1m confirmation and fresh final gates.
- After the user confirms an actual position fill, monitoring sends TP1/TP2/TP3 alerts only after a fresh Last Price is first observed on the unhit side and then crosses each target. Each target alert is one-shot; observed price reaching a target does not prove order fill or position closure.
- Five independent technical families: TREND (2.5), MOMENTUM (2.0), VOLATILITY/LOCATION (2.0), STRUCTURE (2.5), PARTICIPATION (1.0).
- A qualified setup requires 4/5 technical families and aligned working direction on 5m/15m, after mandatory fresh 4h/2h/1h/30m/15m/5m data coverage. 30m and senior frames are mandatory structure/regime gates; confirmed opposing BOS/MSS/CHoCH or strong structure conflict blocks unless a confirmed structural reversal passes.
- Confirmed opposing structure on 30m/1h/2h/4h, opposing CHoCH on both 5m and 15m, or a strong opposing senior majority blocks the candidate unless the documented structural-reversal exception is independently confirmed. Missing any required decision frame fails closed.
- Entry, SL and TP1/TP2/TP3 must be structurally justified and include fees, slippage and funding. TP2 net R/R must be at least 1.50 after costs and tick rounding. No synthetic targets.
- TP notifications require a fresh Last Price observed on the unhit side followed by a later crossing. A first quote already beyond a target cannot trigger an immediate TP alert.
- Position reversal requires fresh post-entry closed 5m/15m evidence and full opposite MTF confirmation. EARLY, DEVELOPING, MARKET_UNCLEAR and cancelled states remain internal.
- Profit protection is advisory only. KRYPTOMAN never places, modifies or closes exchange orders.

## Runtime modules

- `main.py` — dynamic universe, scanner, unified MTF decision, structural scenario geometry and position monitoring.
- `decisions.py` — five capped technical families and preliminary scoring.
- `telegram.py` — private-owner delivery, signal tracking and manual entry confirmation.
- `risk.py`, `emergency_risk.py` — market risk and position-risk monitoring.
- `orderbook.py` — optional synchronized depth context; not a standalone directional vote.
- `memory.py` — local-first SQLite memory with queued synchronization to the dedicated Supabase database.
- `news.py`, `blockchain.py`, `whales.py` — optional contextual sources, never standalone trade triggers.
- `data_validator.py`, `adapter.py`, `models.py`, `fibonacci.py`, `microstructure.py` — validated data contracts and market-structure analysis.

## Telegram position workflow

1. Receive a qualified LONG or SHORT card.
2. Press **ОТСЛЕЖИВАТЬ СИГНАЛ**.
3. After manually opening the exchange position, press **ОТКРЫЛ СДЕЛКУ** and enter the actual fill price.
4. KRYPTOMAN tracks that confirmed position. It does not set leverage/size, execute orders, modify SL, or close positions. Stopping monitoring does not close an exchange position.

## Configuration

Telegram environment variables:
- `KRYPTOMAN_TELEGRAM_BOT_TOKEN`
- `KRYPTOMAN_TELEGRAM_CHAT_ID`
- `KRYPTOMAN_TELEGRAM_ALLOWED_USER_IDS` (optional)
- `KRYPTOMAN_TELEGRAM_POLLING=true`
- `KRYPTOMAN_TELEGRAM_STATE_DB=data/kryptoman_telegram.sqlite3`

Supabase:
- Set `KRYPTOMAN_SUPABASE_DB_URL` to the Session Pooler URI for the dedicated KRYPTOMAN Supabase project.
- Apply `supabase/migrations/0001_kryptoman_memory.sql` in the Supabase SQL Editor.
- Run `python tools/check_supabase.py` for the read-only connection/schema check.

Never paste credentials into chat or commit them to Git. GitHub Actions repository secrets do not automatically appear in an interactive Codespace terminal; see [TELEGRAM_SUPABASE_SETUP.md](TELEGRAM_SUPABASE_SETUP.md).

## Install, verify and run

```bash
python -m pip install -r requirements.txt
python -m compileall -q .
python -m pytest -q
python main.py
```

Run `python main.py` only when intentionally starting the agent. Compilation, imports and offline tests do not start it. A passing offline suite does not establish live signal quality, profitability, Telegram delivery, Supabase availability or 24/7 stability.

## Safety boundaries

- Public Bybit market data only; no private exchange account or wallet access.
- No automatic exchange execution, order modification/closure, position sizing or leverage recommendations.
- No LLM/Ollama/ChatGPT API in trading decisions.
- No real credentials, local SQLite databases, Runner credentials or runtime logs in Git.
- Keep the original KRYPTONITE agent and repository separate and unchanged.

## Historical verified repository and Codespaces status — 18 December 21:43 UTC (superseded by checkpoint above)

## HISTORICAL CODESPACES AUDIT UPDATE — 17 DECEMBER 2026 (SUPERSEDED 18 DECEMBER)

Historical repository main at the time of the 17 Dec report: `7fde37746566bb8cf6db816315a29a462b952991` (`docs: remove stale deployment notes and align audit references`). GitHub Apply run `50025840006` completed successfully on this exact SHA using self-hosted Runner `codespaces-696613`. Its logs confirm that 59 safe tracked project files were applied in place, live Codespaces Git HEAD was set to this SHA, core Python modules compiled, and the offline suite passed: 258 passed, 10 skipped, 14 subtests passed. The workflow did not start or stop MAIN. It preserved .git, secrets, Supabase/database data, project logs/artifacts, virtual environments, Runner installation and caches; no full-project backup was created. Only regenerable project caches were removed.

The automatic Finalize, Full Audit and Fresh Market Validation workflows for this SHA were SKIPPED because this Apply run did not invoke the Finalize workflow. Therefore, a fresh live-workspace file inventory/hash audit and latest-SHA market validation have not yet been completed by those workflows. Do not label the full Codespaces audit as PASS solely from Apply.

The previous fresh public Bybit validation run `50024403397` completed successfully on runtime baseline `bf061c12af0939d02f2bf53a83bf5711c8da9810`. That baseline's Python runtime and trading logic are unchanged in `7fde377`; the later commits are documentation/workflow maintenance. Report: 3 cycles, 12 symbols, 30 market reports, 4 directional candidates, 1 signal candidate and 1 final approved scenario; 29 no-trade/rejected, zero validation violations, 0 exchange orders, and 0 Telegram notifications (dry-run suppression). This is a smoke test of the pipeline, not evidence of signal profitability or live Telegram delivery.

RELEASE GATES STILL OPEN: fresh safe-file/hash audit against this exact SHA; historical QQQUSDT loss replay against complete post-entry candles; out-of-sample predictive performance and TP1-before-SL statistics; controlled Telegram delivery and incident replay; sustained 24/7 soak; and equivalence of Order Book legacy scoring to the user's reference implementation. Offline tests and a successful dry-run do not certify profitability or production reliability. No real-money production approval is claimed.

Further audit detail and historical findings are recorded in [KRYPTOMAN_AUDIT.md](KRYPTOMAN_AUDIT.md). The open requirements and evidence matrix are in [SPEC_COMPLIANCE_MATRIX.md](SPEC_COMPLIANCE_MATRIX.md). Scalping source findings and verification gates are in [SCALPING_IMPLEMENTATION_AUDIT.md](SCALPING_IMPLEMENTATION_AUDIT.md) and [KRYPTOMAN_AUDIT.md](KRYPTOMAN_AUDIT.md). Runner storage rules are in [RUNNER_MAINTENANCE.md](RUNNER_MAINTENANCE.md).


## 18 December 2026 — authoritative correction: remove the two-closed-5m entry wait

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
- Existing directional agreement, technical-family consensus, optional senior risk inputs with a hard opposing-majority veto (at least two available 1h/2h/4h frames, subject to the confirmed-reversal exception), structure/conflict vetoes, data validation, pullback forecasting/zone, entry timing, risk, structural SL/TP, fees, and net R/R requirements remain. This correction removes waiting, not substantive signal-quality checks.
- Entry is scalp-timed from 1m pullback/retest and subsequent directional recovery evidence. The 1m frame still cannot independently set trade direction.
- This is not a promise of immediate Telegram alerts: all existing structural, risk, price-location and final approval gates still apply.
- Regression expectation: an otherwise fully aligned MTF scenario is not delayed for a new closed 5m candle; no temporal 5m observation count is required.

Source correction is committed to main.py and the existing regression test. Compile, offline tests, Codespaces synchronization and fresh public-market validation must be checked separately; no profitability or production reliability is implied.


Current family voting rule: each of the 5 independent families may contribute its one directional vote from either primary 5m or 15m; overall 5m and 15m direction still must agree. No duplicated same-side family vote on both frames is required.


## 18 December 2026 — authoritative current scalping gates

This current rule supersedes older README wording about mandatory senior-frame support or higher-timeframe confirmation:
- Required directional pair is fresh 5m + 15m; 5m sets scalp direction and 15m confirms.
- No waiting for one/two newly closed 5m candles, candle counts, temporal hysteresis, or a fresh 5m timestamp as a separate approval gate.
HISTORICAL — superseded by the 19 Dec 2026 policy at the top of this document. Previous MTF rule: - 30m is optional context and vetoes only on a strong independently evidenced opposing structural break. 1h/2h/4h are senior risk frames: two or more opposing available frames hard-block unless the confirmed structural-reversal exception is satisfied; a single opposing frame is context. Missing/neutral frames are not votes.
- Keep the 4-of-5 technical-family quality rule, data validation, structural entry/SL/TP, fees/slippage, and Net R/R. Do not stack duplicate family requirements on both 5m and 15m.
- 1m forecast/pullback/zone/retest/recovery is entry timing only; it cannot set direction and must not create a fixed 5m wait.
- Telegram sends only final approved LONG/SHORT trade signals; preliminary/NO TRADE/developing states remain internal.

This policy describes intended source behavior, not proof of profitability or 24/7 reliability. Exact-HEAD tests, Codespaces sync and dry-run validation remain release checks.

## 18 December 2026 — integrated 1m impulse forecast and delayed final signal

The tracked `impulse_forecast.py` helper is loaded and called by MAIN as an entry-timing lifecycle component, not a second scanner or directional decision engine. Only an already-approved scenario can prepare a forecast. A validated opposing 1m impulse creates a deduplicated PREPARED ENTRY ZONE internal state event with target, manual entry zone, invalidation and Fibonacci context. The prepared forecast itself is never sent to Telegram; one deduplicated approach/touch reminder is allowed only for a still-approved active scenario and is explicitly not an entry confirmation. The final approved LONG/SHORT card is deferred until the zone touch, separate 1m exhaustion/rejection and later directional break confirm entry. The final approved LONG/SHORT card is held until the zone is touched, a later 1m exhaustion/rejection candle forms, and a separate 1m directional break confirms the pullback. Forecast state and accuracy counters persist across restart; invalidation, material zone revision, opposite impulse or expiry cancels the pending signal. No 5m close-count or wait is introduced; all SL/TP, costs, net R/R and manual-execution gates remain intact.


## HISTORICAL — SUPERSEDED 19 DECEMBER 2026: Telegram release rule — 18 December 2026

Telegram delivers only the final, fully approved LONG/SHORT trade card. The prepared entry zone, 1m impulse forecast, approach/touch, exhaustion/recovery progress, early/developing warnings, NO TRADE, weak setups, cancelled/updated/reversal and all other scanner lifecycle events remain internal; no PREPARED_ENTRY_ZONE or progress notice is sent to Telegram. MAIN stores the structural/Fibonacci zone and defers the final card until zone touch → distinct 1m exhaustion/rejection candle → later 1m directional break confirms entry timing. No 5m candle-close count, artificial timer, mandatory 30m/senior alignment or duplicate frame-by-frame family gate is allowed. Primary direction remains 5m structure + 15m confirmation with the 4-of-5 family gate; 30m and senior frames are risk context: one opposing frame without strong opposing structure is context; a single senior frame with opposing direction, opposing STRUCTURE and at least 4/5 opposing technical families hard-blocks, but an opposing majority (at least two available 1h/2h/4h frames) hard-blocks unless the confirmed structural-reversal exception passes, with only objectively strong structural conflict allowed to veto.


CURRENT VERIFIED CHECKPOINT — 18 DECEMBER 2026 21:17 UTC

- GitHub main and Codespace /workspaces/KRYPTOMAN are synchronized exactly to b4e744f5f9a93941b3faf9ff467d7a8505f85ced. Branch main; tracked Git status clean at initial/final sync. Codespaces Apply and Finalize succeeded.
- Python core compile passed. Codespace offline suite: 263 passed, 10 skipped, 14 subtests passed. Integrated impulse forecast, position and Telegram regressions: 47 passed.
- Read-only Telegram and Supabase configuration preflight both returned exit code 0.
- Fresh public Bybit dry run on this source scanned 10 symbols: 5 directional candidates, 3 final-approved scenarios, 7 rejected/NO TRADE, 0 pipeline violations, 0 exchange orders. One scan only; no historical profitability or 24/7 reliability is inferred. Telegram delivery was not performed in dry-run.
- Telegram sends only final fully approved LONG/SHORT trade cards. Forecast, prepared entry zone, approach/touch, 1m exhaustion/recovery, weak/developing warnings, NO TRADE and scanner lifecycle stay internal. No artificial 5m candle-close count/wait. Primary MTF is 5m direction + 15m confirmation, 4-of-5 technical family gate; 30m/senior inputs optional for admission, but a strong opposing 30m structural break and an opposing majority of available 1h/2h/4h frames are explicit hard blocks (subject to the documented senior-reversal exception).
- 1m handles corrective impulse forecast, entry zone retest and distinct later recovery candle; it cannot set direction alone. Structural Entry/SL/TP, risk, fees/slippage and net R/R gates remain.
- Execution remains manual: no exchange orders, wallet/private API, position sizing or leverage selection by the bot. This checkpoint verifies compile, regression and one live public-data pipeline scan, not profitability or future trade outcomes.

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

The 1m worker never sends the final card: it only marks the pending scenario ready. The next unified 5m scan must revalidate current MTF direction, structural conflicts, scenario identity, current final approval and fresh price. Final Telegram release still requires a valid direction-matched 1m counter-impulse forecast, structural Entry Zone, pullback/retest and later directional confirmation, plus valid SL/TP1 geometry. Stale price, invalidated geometry, TP1 already reached, or price too far beyond the planned zone suppresses delivery. Crowding only becomes a hard block when combined with at least two independent exhaustion risks; funding and Long/Short Ratio never determine direction alone. The bot remains manual-execution only.

This policy supersedes earlier conflicting summary statements in this file. Historical dated checkpoints remain historical and are not claims about the current revision.


## Signal performance tracking — 18 December 2026

The existing runtime now persists pre-entry scenario and user-confirmed position excursion metrics: maximum favorable/adverse excursion (MFE/MAE) as percentages and, when initial risk is known, R-multiples. It records observation count, last observed price/time and excursion price. A user-confirmed manual close stores the last observed unrealized PnL separately and explicitly labels realized PnL UNKNOWN when the user has not supplied an actual closing fill. Do not treat unrealized PnL or a planned scenario's MFE/MAE as realized trade profit. Historical replay/backtesting, reliable actual close-fill capture and statistical profitability validation remain separate release requirements.

## CURRENT VERIFICATION BASELINE — 18 DECEMBER 2026 23:14 UTC

GitHub `main` and Codespace `/workspaces/KRYPTOMAN` are synchronized to `6eb3e814546fa2f3dcbd6bd6ad60c91395c01e95`. Full Codespaces audit `50408485044` passed: 85 safe files, 0 missing/different, clean worktree, Python compile/import and MD/TXT alignment passed. Regression results: 277 passed, 10 skipped, 14 subtests; integrated suite 48 passed. Public Bybit dry run `50408105510`: 10 instruments, 1 final-approved analysis scenario, 9 NO TRADE/rejected, 0 invariant violations, 0 orders. No live Telegram delivery or trade execution was performed. Historical replay, out-of-sample performance, actual Telegram/position lifecycle and 24/7 soak remain unverified. See [KRYPTOMAN_AUDIT.md](KRYPTOMAN_AUDIT.md) for the full verification record; these tests do not establish profitability or production certification.



## CRITICAL LOSS PREVENTION & ENTRY QUALITY — authoritative update (2026-12-19)

This section is the current controlling addendum. If an older paragraph in this document conflicts with it, this addendum takes precedence; historical notes are not evidence of current runtime behavior.

The final MAIN.PY pre-Telegram gate revalidates fresh ticker age, LONG/SHORT direction, MTF conflict state, the current scenario approval state, crowding/exhaustion, Entry Zone, SL/TP geometry, opposing support/resistance before TP1, and remaining TP2 net reward/risk after estimated fees, slippage and applicable funding. Missing critical context fails closed. TP2 Net R/R must remain at least the existing `MIN_REWARD_TO_RISK = 1.5`; target prices remain structure-derived and must not be moved to manufacture a passing ratio. The gate also rejects insufficient remaining TP1/TP2/TP3 movement potential.

HISTORICAL — superseded by the 19 Dec 2026 policy at the top of this document. Previous MTF rule: The MTF policy remains 4h → 2h → 1h → 30m → 15m → 5m → 1m. 5m establishes the scalp direction, 15m confirms, 30m and senior structure can veto, and 1m is forecast/entry timing only. A strong single senior structural conflict, an opposing senior majority, opposing CHoCH, or strong 30m structural conflict blocks unless the configured confirmed structural-reversal exception is satisfied. Crowding and funding/Long-Short Ratio are risk context, not standalone direction signals.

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

## 2026-12-19 LIVE ENTRY QUALITY FIX — TP1 PATH CONSUMPTION

The final pre-Telegram gate now independently measures directional progress from the scenario's planned entry price to TP1 using the live ticker. A candidate is rejected when the live price has already consumed 60% or more of that planned entry-to-TP1 path, even if it remains inside the ATR-expanded entry-zone allowance. The diagnostic metric `planned_entry_to_tp1_path_progress_pct` is recorded on approved scenarios. Missing or invalid planned-entry/TP1 geometry fails closed.

Regression example: WLDUSDT LONG planned entry 0.2649, TP1 0.2697, live price 0.2689 consumes about 83.33% of the planned TP1 path and must be rejected as `FINAL_TP1_PATH_ALREADY_CONSUMED_ENTRY_TOO_LATE`. This gate is a conservative engineering threshold, not a statistically calibrated edge claim; it must be validated against historical replay and out-of-sample results before any accuracy or profitability claim.


## 19 DECEMBER 2026 — DRY-RUN TELEGRAM QUEUE DIAGNOSTICS

The isolated live-market validator now calls MAIN's real `_record_scenario` path instead of replacing it with a capture-only stub. Telegram transport remains simulated and sends no external messages; order execution remains disabled. The report distinguishes a final technical/scenario approval from an actual queue-eligible outcome, including `FORECAST_PENDING`, `ENTRY_FORECAST_REQUIRED`, `QUEUE_REJECTED`, and simulated `QUEUED`. It also records whether a structural 1m forecast and Entry Zone exist. This prevents a dry-run from incorrectly presenting `final_approved=1` as proof that Telegram would have received a final signal. A forecast-pending result is expected until the 1m zone retest, exhaustion/rejection and later recovery are confirmed; a missing-forecast result identifies the exact remaining timing gate rather than bypassing it.


## 2026-12-19 — 1M TIMING-ONLY ADMISSION CORRECTION

The 1m forecast builder requires validated market data and real structural/liquidity target geometry, but does not require the 1m chart to pass the standalone directional technical-contract vote count. Direction is still decided by the approved multi-timeframe MAIN path. Before a counter-impulse can prepare a zone, MAIN accepts only one of two explicit 1m timing classifications: (a) confirmed local structure + price/EMA20 location + MACD-histogram alignment, or (b) a proactive overextension forecast with at least 3 of 4 independent extension facts and a matching prevailing 1m direction. Generic family-majority early warnings cannot create an Entry Zone. The 5m/15m continuation, mandatory higher-timeframe conflict checks, structural target, invalidation, risk and final Telegram gates remain in force. Regression tests cover the timing-only boundary, generic-warning rejection, proactive 3-of-4 threshold, and MTF conflict veto. This improves the forecast admission path; it does not guarantee that any market scan will produce a valid trade or Telegram signal.


Additional lifecycle safeguard: an active forecast is now advanced only with a fresh, validated 1m report and one of the same two explicit counter-impulse classifications. Generic family-majority early warnings are not passed into the forecast state machine, so they cannot accidentally rebuild or cancel a prepared Entry Zone. A confirmed structural invalidation, forecast expiry, or valid changed counter-impulse remains able to cancel the forecast.

## VERIFIED CODESPACE CHECKPOINT — 2026-12-19 10:05 UTC

- GitHub main and live Codespace /workspaces/KRYPTOMAN match exactly at commit 30d6f2f92b008c55c42864c2c5e8b1ff47d0d160. Full audit compared 87 safe files: 0 missing, 0 different; tracked worktree clean.
- Compile/import MAIN passed. Required MASTER_TRADING_SPEC Markdown/TXT sections and feature anchors passed; JSON/JSONL and paired-document checks passed.
- Codespace Apply regression: 300 passed, 10 optional skips, 14 subtests; integrated impulse/entry suite 79 passed. Full audit regression groups: 81 passed/1 skipped/14 subtests, 86 passed, 133 passed/9 skipped, and 79 passed. GitHub PR CI: 310 unittest and 79 pytest passed.
- Telegram identity/configuration preflight and Supabase read-only preflight passed. This is not proof of actual live Telegram message delivery.
- Isolated fresh Bybit dry-run used the real MAIN._record_scenario path and simulated Telegram queueing without sending messages or placing orders. It analyzed 10 symbols; one BTCUSDT LONG MTF/pre-entry scenario passed, but its 1m report was NEUTRAL/RANGE_OR_MIXED (ADX 16.47, RSI 46.71, Stochastic 39.9, no structure event, below-average volume). No valid counter-impulse or 3-of-4 proactive extension forecast was present, so the final signal was correctly deferred; 0 final Telegram queue attempts and 0 exchange orders.
- The MMTUSDT same-side-continuation regression now verifies that an extended 1m LONG snapshot can create a structure-derived SHORT corrective-impulse forecast and LONG Entry Zone. The 3-of-4 extension trigger is an engineering heuristic, not a calibrated probability or proven trading edge.
- Still unverified: actual live Telegram delivery, real user-confirmed position lifecycle, historical/out-of-sample replay, TP1-before-SL statistics, sustained 24/7 soak and profitability. Do not treat this checkpoint as production/profitability certification.
