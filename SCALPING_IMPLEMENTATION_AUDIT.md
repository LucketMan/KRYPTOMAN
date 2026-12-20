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

# KRYPTOMAN Scalping Implementation Audit — 18 December 2026

## Scope and baseline

Repository: `LucketMan/KRYPTOMAN`, branch `main`. This report records a source-level audit and changes made during the 18 December correction. It is not a profitability claim.

## HISTORICAL CORRECTED RUNTIME GATES — SUPERSEDED BY 19 DECEMBER POLICY

- `_MTF_REQUIRED_TIMEFRAMES` is `{5, 15, 30, 60, 120, 240}`. Universe preflight validates all six required decision frames; 1m is validated by the pullback-entry lifecycle and 1d remains optional background.
- `_evaluate_mtf_family_consensus()`: 5m is the primary scalp direction; 15m must confirm. Final directional score is anchored to 5m/15m. Neutral or directionally opposing 30m alone does not veto; only a strong 30m opposing structural break with structure-family opposition and at least 4/5 opposing families blocks.
- 1h/2h/4h are senior risk frames: an opposing majority (at least two available frames) hard-blocks unless the documented structural-reversal exception is confirmed. One opposing frame without strong opposing structure is context; a single senior frame with opposing direction, opposing STRUCTURE and at least 4/5 opposing technical families hard-blocks; missing/neutral frames are not votes.
- The independent 4-of-5 technical-family requirement remains; each family can vote from either primary 5m or 15m, with overall frame direction aligned. This is a quality gate, not a candle timer.
- Removed the redundant final requirement that Trend, Momentum and Participation each individually confirm on BOTH primary frames. Data presence/validity, primary direction agreement, structure conflict and synchronized strong opposing impulse safety checks remain.
- Funding missing is now an explicit warning/unknown estimate, not an automatic rejection. Known funding is still included in scenario cost calculation.
- A validated opposing 1m event may be classified as corrective pullback; 1m structural swings are used to forecast a continuation entry zone. Signal lifecycle then waits for zone retest and a distinct later 1m recovery candle. No 5m entry confirmation/count is used.
- Validated pullback scenarios are exempt from the final generic opposite-1m-warning suppression; unvalidated opposing warnings still block.
- Telegram remains final approved LONG/SHORT only; no weak/developing/NO TRADE alerts.

## Remaining substantive gates (intentional risk controls)

- Core data validation, stale/missing required primary data, directional family consensus, strong structural contradictions and synchronized strong opposite impulse.
- Structural Entry, invalidation-based SL, real structure-based TP objectives, costs and TP2 net R/R floor. These can still reject setups where the geometry is not defensible; they were not replaced with arbitrary price/ATR targets.
- Entry lifecycle uses a 1m zone retest followed by a later, distinct 1m recovery candle. This is price-action confirmation, not a fixed-time delay.
- Sideways regime, risk limits, tick/quantity and final approval consistency remain checked.

## Documentation correction

README, MASTER_TRADING_SPEC.md/.txt, MASTER_TRADING_LOGIC_COMPLIANCE.md, SPEC_COMPLIANCE_MATRIX.md, KRYPTOMAN_AUDIT.md and docs/MIGRATION_PLAN.md now include the authoritative 18 December MTF scalp policy. Older statements in history sections are superseded by that policy; status claims must be refreshed after the final Codespaces audit.

## Verification gates at the time of the initial audit (superseded by the latest checkpoint below)

- Latest Codespaces Apply must finish on the final main SHA, compile core modules, and run the complete offline test suite.
- Legacy tests that encoded 30m/senior vetoes or two-frame participation stacking must be updated to assert the current policy.
- Fresh public Bybit dry-run should report symbol coverage, candidate counts, rejection reasons and approved LONG/SHORT count. This is diagnostic validation, not a profitability guarantee.
- Historical log replay should measure whether approved signals actually reach Telegram, zone approach, 1m confirmation and subsequent TP/SL events without false target claims or contradictory follow-up.
- No live production reliability or profitability is claimed from source edits or offline tests alone.


## 18 December 2026 — family-vote clarification

The 4-of-5 family rule counts a family with directional evidence on either primary 5m or 15m frame. The overall 5m and 15m directions still must agree; each individual family is not forced to duplicate its vote on both frames.


- The fresh-market dry-run harness (`tools/fresh_market_validation.py`) currently runs one immediate public-data scan (cycle count is fixed at one) without waiting for a 5m candle close or requiring distinct 5m timestamps; it verifies pipeline invariants and is not a profitability test.

## Integrated 1m forecast and Codespaces audit — 18 December 2026

- `impulse_forecast.py` is now tracked and loaded by MAIN as a lifecycle helper, not a parallel signal/decision engine. It builds a structural 1m pullback zone, stores forecast state/statistics durably, and requires zone touch plus later 1m exhaustion/recovery confirmation before final signal release.
- The prior audit finding about untracked forecast/test extras is superseded: forecast module and its `tests/` regression suite are now part of the repository. The Codespaces Apply workflow treats `tests/` as a mandatory gate and fails the apply verification if it does not pass.
- Latest verified Codespaces SHA `12e594b97a5a4824832a5488bcc98b07944677cd` is synchronized exactly. Core compile passed; root suite 258 passed, 10 skipped, 14 subtests; integrated 1m forecast suite 46 passed. Telegram and Supabase read-only preflight both passed. Fresh public Bybit dry-run on the final SHA and historical outcome replay remain unverified; this is not a profitability or 24/7 reliability claim.
- The fresh-market dry-run harness now runs one immediate public Bybit scan with Telegram/order execution disabled and no 5m candle-close timer. Hosted GitHub validation returned HTTP 403 from Bybit public API; the Codespace runner's real Bybit dry-run result is the relevant next check. Dry-run invariants are not profitability proof.
- No production reliability or profitability is claimed until the latest Codespace compile, root and nested test suites, exact SHA sync, and current market validation are complete.

## 18 Dec 2026 — impulse forecast integration checkpoint

The existing MAIN pipeline loads `impulse_forecast.py`, stores forecast lifecycle/statistics in durable runtime state, creates an internal structural/Fibonacci-based prepared entry zone for approved corrective-pullback candidates, defers the final trade card, and advances forecast state on 1m scan reports. PREPARED_ENTRY_ZONE is internal only; no forecast or entry-zone notice is allowed through Telegram. The gateway suppresses every scanner lifecycle event except final approved LONG/SHORT cards. The final approved LONG/SHORT card is deferred until the 1m pullback sequence confirms. The intended release sequence is zone touch → distinct exhaustion/rejection candle → later directional break candle. Latest Codespaces SHA `12e594b97a5a4824832a5488bcc98b07944677cd` is synced; core compile, root suite 258 passed/10 skipped/14 subtests, integrated forecast suite 46 passed, and Telegram/Supabase read-only preflight passed. Fresh public Bybit dry-run and historical outcome replay remain unverified; no profitability/24-7 guarantee is claimed.


## Active Telegram gate — validated prepared-zone exception
Telegram sends final fully approved LONG/SHORT cards. PREPARED_ENTRY_ZONE, forecasts, exhaustion/recovery, NO TRADE, weak/developing warnings, cancellation/update/reversal and other scanner lifecycle events remain internal. Exception: one deduplicated approach/touch reminder is allowed for a fully approved active scenario; it is informational, explicitly not an entry confirmation, and is suppressed when a user-confirmed position is already open for that symbol. The final card is deferred until zone touch → distinct 1m exhaustion/rejection → later 1m directional break and final risk/structure approval.

## Final verification checkpoint — 18 Dec 2026 21:07 UTC

- Latest source/docs checkpoint before this audit update: GitHub main `e011662670b29fdff536d7c6187b06e5b3552054`; Codespace `/workspaces/KRYPTOMAN` was verified on `2cdb57a47218045321aadadf7860d0fb9f25c658`. The remaining difference was a workflow-only change in `.github/workflows/codespace-apply.yml`; a fresh apply run is queued for the newer SHA.
- Codespace compile and offline suites: **262 passed, 10 skipped, 14 subtests passed**; integrated impulse/position/Telegram regressions: **47 passed**. Telegram and Supabase read-only preflight both returned exit 0. Final Git status was clean at the synced SHA.
- Fresh public Bybit dry-run at the synced source: **10 symbols, 6 directional candidates, 4 final-approved scenarios, 6 rejected/NO TRADE, 0 validation violations, 0 exchange orders**. This was one dry-run scan; it is not historical profitability evidence, a 24/7 soak, or a guarantee of live signal outcomes.
- Telegram policy is final approved LONG/SHORT cards only. Forecast zones and all progress/lifecycle events stay internal. No fixed 5m close-count or wait is used. User manually executes and manages exchange positions.
- Final production gates still open: historical losing-trade replay, out-of-sample signal statistics, actual live Telegram and user-confirmed position lifecycle validation, realized close-fill capture, and a sustained 24/7 soak test. Codespaces sync, source-hash audit, compilation and regression suites have now passed.

## Final release gate — 18 Dec 2026 21:17 UTC

- GitHub `main` and Codespace `/workspaces/KRYPTOMAN` are synced exactly to `b4e744f5f9a93941b3faf9ff467d7a8505f85ced`; branch is `main`; initial and final Git status were clean. Codespaces Apply and Finalize workflows passed.
- Final Codespace compile and offline suites: **263 passed, 10 skipped, 14 subtests passed**; integrated impulse/position/Telegram regression suite: **47 passed**. Telegram and Supabase read-only preflight: exit **0** each.
- Fresh public Bybit data dry run on this exact source: **10 symbols, 5 directional candidates, 3 final-approved scenarios, 7 rejected/NO TRADE, 0 validation violations, 0 exchange orders**. One live-data scan only; no profitability, historical edge or 24/7 guarantee.
- Telegram sends only final fully approved LONG/SHORT cards. Forecast, prepared entry zone and lifecycle progress remain internal; the 1m worker never sends the final card. The next unified 5m scan revalidates current MTF direction, structural conflicts, scenario identity and fresh price before delivery. No artificial 5m close-count or wait; primary MTF is 5m/15m with 4-of-5 family vote, and a majority of opposing 1h/2h/4h frames is a hard veto unless the confirmed structural reversal exception passes.
- Execution remains manual. This verifies compilation, deterministic regressions and one live public-data pipeline scan; it is not a profitability claim or auto-trading release.


## Latest source/test/market checkpoint — 18 December 2026 21:43 UTC

- Code baseline SHA `bdb6183efedfb222fe14190165bec06438daec32` is synced between GitHub main and Codespaces; full live workspace audit run `50394214059` passed (84 safe files; 0 missing/different; clean tracked Git status).
- Compile and MAIN import passed; full suite 310 passed, 10 skipped, 14 subtests. Root suite 263 passed, 10 skipped, 14 subtests; integrated 1m forecast/entry/position/Telegram suite 47 passed.
- Fresh public Bybit one-cycle dry run run `50394116403`: 10 symbols, 4 directional candidates, 4 final approved, 6 rejected/NO TRADE, 0 invariant violations, 0 exchange orders. Telegram delivery disabled.
- Harness currently executes one immediate scan cycle; do not describe it as a three-cycle or three-distinct-5m-timestamp test. This is a pipeline smoke test, not a profitability or production reliability result.
- Finalize run `50394371398`: read-only Telegram and Supabase preflight exit 0 each.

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

HISTORICAL — superseded by 19 Dec 2026 current policy: all 4h/2h/1h/30m/15m/5m frames are required, and confirmed opposing BOS/MSS/CHoCH or strong structural conflict blocks unless a confirmed structural reversal passes.

Final Telegram release requires a fresh, direction-matched 1m counter-impulse forecast, a valid structural Entry Zone, the existing pullback/retest and later directional confirmation lifecycle, and a fresh final price check. Stale price, invalidated geometry, TP1 already reached, or price too far beyond the planned zone suppresses delivery. Crowding only becomes a hard block when combined with at least two independent exhaustion risks; funding and Long/Short Ratio never determine direction alone. The bot remains manual-execution only.

This policy supersedes earlier conflicting summary statements in this file. Historical dated checkpoints remain historical and are not claims about the current revision.


Performance tracking: pre-entry scenarios and user-confirmed positions persist MFE/MAE percentages and, when initial risk is known, R-multiples. Manual close without a reported fill leaves realized PnL explicitly UNKNOWN; last observed unrealized PnL is stored separately. Historical backtesting and profitability remain unverified.

## CURRENT VERIFICATION BASELINE — 18 DECEMBER 2026 23:14 UTC

GitHub `main` and Codespace `/workspaces/KRYPTOMAN` are synchronized to `6eb3e814546fa2f3dcbd6bd6ad60c91395c01e95`. Full Codespaces audit `50408485044` passed: 85 safe files, 0 missing/different, clean worktree, Python compile/import and MD/TXT alignment passed. Regression results: 277 passed, 10 skipped, 14 subtests; integrated suite 48 passed. Public Bybit dry run `50408105510`: 10 instruments, 1 final-approved analysis scenario, 9 NO TRADE/rejected, 0 invariant violations, 0 orders. No live Telegram delivery or trade execution was performed. Historical replay, out-of-sample performance, actual Telegram/position lifecycle and 24/7 soak remain unverified. See [KRYPTOMAN_AUDIT.md](KRYPTOMAN_AUDIT.md) for the full verification record; these tests do not establish profitability or production certification.



## CRITICAL LOSS PREVENTION & ENTRY QUALITY — authoritative update (2026-12-19)

This section is the current controlling addendum. If an older paragraph in this document conflicts with it, this addendum takes precedence; historical notes are not evidence of current runtime behavior.

The final MAIN.PY pre-Telegram gate revalidates fresh ticker age, LONG/SHORT direction, MTF conflict state, the current scenario approval state, crowding/exhaustion, Entry Zone, SL/TP geometry, opposing support/resistance before TP1, and remaining TP2 net reward/risk after estimated fees, slippage and applicable funding. Missing critical context fails closed. TP2 Net R/R must remain at least the existing `MIN_REWARD_TO_RISK = 1.5`; target prices remain structure-derived and must not be moved to manufacture a passing ratio. The gate also rejects insufficient remaining TP1/TP2/TP3 movement potential.

HISTORICAL — superseded by 19 Dec 2026 current policy: 4h/2h/1h/30m/15m/5m are mandatory admission frames; 1m is entry timing only.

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


## Current entry-search policy (supersedes older entry-timing wording)

- Main direction remains approved by the existing senior-first MTF + structure + risk gates. 1m and 2m are timing/location only and cannot set direction.
- MAIN starts prospective entry search from validated 1m structure and completed 2m bars aggregated from consecutive 1m Bybit candles. A fully confirmed opposing 1m impulse is not required.
- Entry Zone uses 1m/2m confirmed swing/support/resistance/liquidity levels, ATR/volatility and optional Fibonacci confluence; no fixed percentage or ATR-only target.
- One per-symbol lifecycle searches at most 120 seconds/two completed 1m candles. Zone touch alone is not entry; closed-candle local rejection and directional continuation are required. Missed/expired/invalidated scenarios cannot be chased or reused.
- Existing final MTF, 5m/15m, freshness, risk, SL/TP, cost, RR, position/reversal and Telegram deduplication gates remain mandatory. Telegram emits only final approved LONG/SHORT.
- 2m is synthesized within existing MAIN; no independent scanner, decision engine or extra Bybit interval feed.
- Offline regression tests and live dry-run do not establish profitability or paper-trading readiness.
