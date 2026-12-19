# CURRENT AUTHORITATIVE POLICY — 2026-12-19

The user's controlling requirement is **KRYPTOMAN AI — PROACTIVE IMPULSE FORECAST & PRECISION SCALPING ENTRY SPECIFICATION** (14 sections, provided on 2026-12-19). Apply it to the existing KRYPTOMAN architecture and MAIN only. Do not create a second engine, parallel forecast/scanner, bot, project copy, alternate MAIN, or duplicate documentation. Keep current MTF, structural, risk, protection, data-quality and manual-trading filters strict; never relax or bypass them to increase signal count.

Required integrated decision lifecycle: MARKET REGIME DETECTION → PROACTIVE IMPULSE FORECAST → DIRECTION & STRUCTURAL TARGET FORECAST → ADAPTIVE ENTRY ZONE → PULLBACK MONITORING → PULLBACK EXHAUSTION → STRUCTURAL RECLAIM / CONFIRMATION → FINAL ENTRY QUALITY VALIDATION → FINAL LONG/SHORT. Forecasts, prepared zones, touch/confirmation progress, developing setups and NO TRADE are internal only; exception: one deduplicated Telegram reminder may notify that price approaches or enters the Entry Zone of a fully approved scenario, explicitly stating this is NOT a confirmed entry. 1m is entry timing/counter-impulse context only, never global direction. Order flow, order book and external context are optional corroboration, never mandatory decision gates.

Targets and zones must derive from validated structure, actual volatility and available market levels; no fixed universal percentages, fabricated TP, synthetic probability or late price chasing. Every final signal must revalidate scenario freshness/identity, MTF and structure, live price/zone, entry lateness and remaining TP1 potential, structural SL, real TP levels, costs/slippage, liquidity/spread and required Net R/R. Cancel stale, invalidated, exhausted or missed scenarios. Telegram sends final confirmed LONG/SHORT only; manual execution only.

Probability values remain hidden/unavailable until calibrated and independently validated. Collect outcome data and evaluate TP1 hit rate, TP1-before-SL, net expectancy/RR after costs, MAE/MFE, false forecasts, late entries, cancellations, regime, LONG/SHORT and horizon using leak-free out-of-sample historical replay against baseline. Do not enable a new model in signal admission or claim improved accuracy/profitability without demonstrated improvement. Tests must cover forecast → zone → pullback → exhaustion → reclaim → final gate, invalidation/expiry, late entry, adverse/conflicting setups and a valid approved setup. This policy supersedes conflicting legacy requirements below; preserve legacy material only as clearly labeled historical reference.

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

АКТУАЛЬНАЯ ДЕЙСТВУЮЩАЯ СПЕЦИФИКАЦИЯ — 19.12.2026
Источник истины: текущий runtime-код `main.py` и тесты на GitHub `main`. Исторические записи ниже не являются действующими торговыми требованиями, если расходятся с этим блоком.

- MTF приоритет: 4h → 2h → 1h → 30m → 15m → 5m → 1m. Для допуска обязательны свежие валидные 4h/2h/1h/30m/15m/5m; 1m обязателен для pullback Entry Zone lifecycle, но не определяет направление. 1d — только фон.
- 30m/1h/2h/4h — обязательные структурные и режимные фильтры. Подтверждённый встречный BOS/MSS/CHoCH или сильный конфликт старшей структуры блокирует сценарий; большинство встречных старших кадров блокирует, кроме подтверждённого структурного разворота.
- Нет искусственного ожидания закрытия двух 5m свечей; однако свежесть и валидность всех шести обязательных MTF кадров проверяется перед анализом и повторно перед Telegram.
- 1m не определяет глобальное направление. Он используется встроенным в MAIN механизмом прогноза встречного отката, расчёта entry zone, мониторинга подхода/касания зоны и распознавания завершения отката/возобновления движения.
- Forecast / Entry Zone — внутреннее состояние, не самостоятельный сигнал и не Telegram-сообщение. Для заранее одобренного MTF сценария MAIN рассчитывает прогнозную цель, ручную entry zone, invalidation и Fibonacci-контекст, сохраняет состояние и отслеживает касание/завершение отката. Telegram получает только итоговую LONG/SHORT карточку после касания зоны, отдельной 1m свечи истощения/отказа и последующего 1m направленного пробоя плюс повторного финального risk/structure gate. Слабые/развивающиеся/NO TRADE/ранние reversal/entry-zone сообщения запрещены.
- Entry, SL, TP1/TP2/TP3 должны иметь структурное основание с учётом комиссии/проскальзывания и R:R. TP считается достигнутым только при фактическом касании цены.
- После подтверждения пользователем открытия позиции отслеживается подтверждённая позиция; противоположные сигналы/разворотные сообщения требуют реального подтверждённого структурного основания, а не одного 1m шума.
- Синхронизация и запуск подтверждаются только по фактическому commit SHA, git status и результатам compile/full tests; успех одного workflow не означает автоматическую готовность live-запуска.

---

# KRYPTOMAN implementation and verification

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