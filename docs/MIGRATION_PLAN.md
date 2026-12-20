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

# CURRENT TRADING DECISION POLICY — 2026-12-20

This document's operational/trading guidance is subordinate to the current KRYPTOMAN policy: only 4h → 2h → 1h → 30m → 15m → 5m may influence a trade. 1m and 2m are completely excluded from fetching, aggregation, direction, forecasting, Entry Zone, SL/TP, risk, confirmation, invalidation, signal gating or delay. No minute candle close or separate minute retest lifecycle is required.

MAIN is the sole deterministic decision engine; the predictive Entry Zone must be structurally grounded and calculated before price reaches it. Preserve all MTF, structure, data-validation and risk filters. Telegram scanner messages are final actionable LONG/SHORT only; no interim status, early-warning or zone-approach messages. User opens trades manually; no auto-execution, leverage or position sizing. For detailed policy, see README.md and MASTER_TRADING_SPEC.md.

---

# CURRENT CONTROLLING ENTRY-SEARCH POLICY — 20 DECEMBER 2026

This current rule supersedes older conflicting wording in this document and historical audit notes. KRYPTOMAN first approves main LONG/SHORT direction using senior-first MTF, structure and existing risk/final gates. It prospectively forecasts a correction and calculates Entry Zone from validated 1m data and completed 2m candles aggregated from consecutive 1m Bybit candles; a fully confirmed opposite 1m impulse is not a prerequisite. Search is bounded to 120 seconds/two completed 1m candles. Zone touch alone is not an entry: closed local correction exhaustion/rejection and continuation in the approved direction are required. Missed, expired or invalidated setups are recalculated from fresh data and never chased. Existing freshness, 5m/15m and senior structure, SL/TP, risk, Net RR, position/reversal, deduplication and FINAL SIGNAL GATE checks remain mandatory. Telegram emits only final approved LONG/SHORT. No second scanner, MAIN, parallel decision engine or separate 2m feed. This is not a profitability or paper-trading readiness claim.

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

## Target
Maintain a separate KRYPTOMAN deployment: repository `LucketMan/KRYPTOMAN`, Telegram bot `@KRYPTOMAN_AI_bot`, and its own Supabase project. The legacy KRYPTONITE agent/repository remains untouched.

## Controlling trading logic
Use the 19 December 2026 CRITICAL LOSS PREVENTION & ENTRY QUALITY policy at the top of `MASTER_TRADING_SPEC.md` and its aligned TXT copy. It requires fresh valid 4h/2h/1h/30m/15m/5m coverage, a 1m counter-impulse → Entry Zone → pullback → exhaustion/rejection → confirmed-return lifecycle, hard structural vetoes, late-entry rejection, participation/crowding controls, structural SL/TP, fee/slippage-aware Net R/R, and a live final pre-Telegram gate. Telegram emits only final LONG/SHORT; execution remains manual.

## Integrated components
Python-only deterministic runtime: public Bybit USDT linear perpetual market data, validation, five-family decisions, structural risk, position monitoring, emergency monitoring, Telegram, local-first memory, news, Order Book and optional blockchain/whale context.

## External configuration
- Telegram: `KRYPTOMAN_TELEGRAM_BOT_TOKEN`, `KRYPTOMAN_TELEGRAM_CHAT_ID`, optional `KRYPTOMAN_TELEGRAM_ALLOWED_USER_IDS`.
- Supabase: `KRYPTOMAN_SUPABASE_DB_URL`.
- Secrets must remain in Codespaces/GitHub secret storage; never commit them or send them in chat.
- Apply `supabase/migrations/0001_kryptoman_memory.sql` to the dedicated KRYPTOMAN database before remote memory sync.

## Position and Order Book rules
- Multiple simultaneous positions on different symbols are allowed; only one user-confirmed OPEN position per symbol is allowed. A confirmed open symbol is excluded from new LONG/SHORT entry scanning until confirmed closure, while its position monitor continues.
- Telegram signal flow is watch signal -> user confirms actual fill -> position monitoring. Stopping monitoring does not close the exchange position.
- Order Book collector runs as optional context for the dynamically selected universe. Fresh synchronized depth imbalance may feed bounded RISK context only; it is not a technical family or directional vote. Exact legacy-score equivalence remains pending review of the user's reference implementation.
- No private exchange account access, position sizing, leverage recommendation or order execution.

## Verification gates
1. Python compilation and complete offline test suite.
2. Component self-tests for memory, Telegram, news, risk, microstructure and Order Book.
3. Strict six-frame 4h/2h/1h/30m/15m/5m MTF coverage, 4-of-5 family evidence, 1m Entry Zone lifecycle, confirmed CHoCH/BOS/MSS vetoes and scenario-geometry regression tests.
4. One-open-position-per-symbol enforcement, same-symbol signal suppression, persistence across restart, and per-position monitoring tests.
5. Supabase connectivity and schema verification against the dedicated project.
6. Telegram token/chat identity verification and a startup delivery receipt to the private owner chat.
7. Historical/backtest signal-quality evaluation and 24/7 soak test.

Updates merged to `main` trigger the guarded Codespaces apply workflow. It synchronizes tracked project files in place to `/workspaces/KRYPTOMAN`, does not create full-project backup copies, and preserves `.git`, Runner credentials/internals, local databases, ignored environment files, runtime logs and private user data. It compiles and tests the source but does not start MAIN. Verify the apply/finalize runs and their results. If synchronization fails, preserve local Runner state and runtime data; never use a blind hard reset.

## Current verification reference

The latest verified Codespaces inventory, source-hash comparison, offline test results and outstanding release gates are recorded in [KRYPTOMAN_AUDIT.md](../KRYPTOMAN_AUDIT.md). The controlling trading rules remain in [MASTER_TRADING_SPEC.md](../MASTER_TRADING_SPEC.md) and its aligned TXT counterpart.


## HISTORICAL 18 DECEMBER MTF POLICY — SUPERSEDED BY 19 DECEMBER POLICY

This policy supersedes earlier conflicting MTF/candle-count/senior-frame requirements in this file and in older audit notes:
- 5m supplies the primary scalp direction; 15m must confirm the same side. These are evidence frames, not a candle-close timer. The scan evaluates available fresh data immediately; no one/two closed-5m wait, count, hysteresis, or fresh-5m timestamp is required.
- 30m may be neutral and is context only. A 30m opposing direction alone is not a veto; only a strong, independently evidenced opposing structural break can block the candidate.
- 1h/2h/4h are senior regime/risk frames. A single opposing frame does not automatically veto unless it also shows opposing STRUCTURE and at least 4/5 opposing technical families; an opposing majority (at least two available frames) also blocks the candidate unless a confirmed countertrend structural reversal exists: aligned 5m+15m structure plus candidate-direction CHoCH on 30m and at least one senior frame.
- Keep the independent 4-of-5 technical-family quality rule, validated core data, structural Entry/SL/TP, fee/slippage-aware net reward/risk, and final approval consistency. Do not duplicate the requirement that Trend, Momentum, and Participation all individually confirm on BOTH primary frames as a second stacked gate.
- A clear opposing structure on both 5m and 15m or synchronized strong opposing primary impulse may veto. 1m is forecast/pullback/entry timing only; it cannot set direction alone.
- Telegram emits only approved LONG/SHORT trade cards. NO TRADE, weak, early, and developing candidates stay internal.

This is a policy correction, not a guarantee of signal frequency or profitability. Verify runtime tests, Codespaces synchronization, live public-market validation, and historical replay separately.


## 18 December 2026 — family-vote clarification

The 4-of-5 family rule counts a family with directional evidence on either primary 5m or 15m frame. The overall 5m and 15m directions still must agree; each individual family is not forced to duplicate its vote on both frames.

## 18 Dec 2026 — current integrated 1m forecast and entry release

Do not create a parallel engine: MAIN uses the integrated impulse_forecast module. An approved 5m/15m continuation may create a corrective 1m impulse forecast with structural target and bounded entry zone, using Fibonacci confluence where available. PREPARED ENTRY ZONE remains internal only and is never sent to Telegram, but the final approved LONG/SHORT card is deferred until the forecast zone is touched, a distinct 1m exhaustion/rejection candle forms, and a later separate 1m directional break confirms. Persist lifecycle and statistics; cancel on invalidation, material revision, opposite impulse, stale data or expiry. No fixed 5m close-count wait. Retain all MTF, structural SL/TP, fees, risk and net R/R gates; execution remains manual.


## Current Telegram release rule — 18 December 2026

Telegram delivery is restricted to the final, fully approved LONG or SHORT signal card. Forecast impulse, prepared entry zone, approach/touch, exhaustion/recovery progress, early/developing warnings, NO TRADE, weak setups, and scanner lifecycle events remain internal and are suppressed at the Telegram gateway. The 1m worker never sends the final card: it only marks the pending scenario ready. The next unified 5m scan must revalidate current MTF direction, structural conflicts, scenario identity, fresh price, SL/TP1 and final approval before delivery. No 5m candle-close count or artificial timer is allowed. The primary directional gate remains 5m structure plus 15m confirmation and the 4-of-5 family rule. A majority of opposing 1h/2h/4h frames blocks unless the narrow confirmed structural reversal exception passes.

## 18 December 2026 — critical loss prevention implementation amendment

The existing MAIN pipeline enforces the senior-frame majority veto, mandatory direction-matched 1m counter-impulse forecast before final Telegram release, fresh-price/late-entry validation before deferred-card release, and the combined crowding/exhaustion gate. These changes are merged to `main` and verified in Codespaces: full source-hash audit, compile/import, MD/TXT alignment, 277 passed / 10 skipped / 14 subtests, and 48 integrated tests passed. One-cycle public Bybit dry run passed with 0 invariant violations and 0 exchange orders. Historical losing-trade replay, out-of-sample performance, actual Telegram/position-lifecycle validation and 24/7 soak remain open. This supersedes older statements that all senior-frame conflicts are context-only.

## CURRENT VERIFICATION BASELINE — 18 DECEMBER 2026 23:14 UTC

GitHub `main` and Codespace `/workspaces/KRYPTOMAN` are synchronized to `6eb3e814546fa2f3dcbd6bd6ad60c91395c01e95`. Full Codespaces audit `50408485044` passed: 85 safe files, 0 missing/different, clean worktree, Python compile/import and MD/TXT alignment passed. Regression results: 277 passed, 10 skipped, 14 subtests; integrated suite 48 passed. Public Bybit dry run `50408105510`: 10 instruments, 1 final-approved analysis scenario, 9 NO TRADE/rejected, 0 invariant violations, 0 orders. No live Telegram delivery or trade execution was performed. Historical replay, out-of-sample performance, actual Telegram/position lifecycle and 24/7 soak remain unverified. See [KRYPTOMAN_AUDIT.md](KRYPTOMAN_AUDIT.md) for the full verification record; these tests do not establish profitability or production certification.



---

KRYPTOMAN CURRENT BEHAVIORAL CONTRACT — 2026-12-19

This current contract is authoritative for runtime behavior. Any earlier conflicting trading rules in this document are HISTORICAL / SUPERSEDED. The detailed operator specification was the historical “PROACTIVE IMPULSE FORECAST & PRECISION SCALPING ENTRY SPECIFICATION”; the master Markdown and TXT copies must remain aligned in requirements and language-specific presentation.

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

## ACTIVE TRADING POLICY OVERRIDE — 2026-12-19
This current rule overrides any older or historical trading-policy statement in this document: KRYPTOMAN establishes the global direction from validated, senior-first MTF structure 4h → 2h → 1h → 30m → 15m → 5m. 1m has zero directional vote and is used only to detect/classify a local counter-impulse, correction and confirmed swing/liquidity endpoint for the prospective limit-entry zone. A final scanner LONG/SHORT is allowed only when the validated 1m corrective context and structural entry zone exist, the main MTF scenario remains intact, and all existing data, structure, liquidity, cost, SL/TP and Net R/R filters pass. Generic S/R or Fibonacci cannot replace a missing 1m correction-entry anchor. Ordinary 1m counter-movement does not flip or cancel the main trend; confirmed structural break does. Scanner Telegram sends final LONG/SHORT only; intermediate forecasts/zone states remain internal. No automatic exchange execution. Historical audit text below remains historical and is not a substitute for this active policy.
