CURRENT POLICY OVERRIDE — 2026-12-19
KRYPTOMAN AI — CRITICAL LOSS PREVENTION & ENTRY QUALITY

This is the active behavioral standard for the existing KRYPTOMAN AI project. It supersedes any conflicting legacy wording below, including older timeframe priorities, signal-admission rules, early Telegram alerts, Entry Zone handling, and TP/SL event rules. Preserve the existing architecture, Supabase, Telegram configuration, and manual-trading model; do not create another bot, engine, or signal system.

MANDATORY DECISION ORDER
4h regime/major structure → 2h confirmation/conflict → 1h structure/risk → 30m local structure/reversal → 15m working-direction confirmation → 5m main signal/impulse → 1m timing and pullback only. 1m must never set global direction. Confirmed opposing structure on senior frames is a hard veto unless a real structural reversal is confirmed on 30m and a senior frame with 5m/15m structure aligned.

A direction is not enough. Reject late/exhausted entries, price outside the valid Entry Zone, insufficient space to opposing S/R, weak or opposing market participation, dangerous crowding/reversal conditions, invalid structural invalidation, excessive/noisy SL, unreachable or level-conflicted TP, and inadequate Net R/R after fees/slippage. Never distort SL/TP to manufacture approval.

ENTRY LIFECYCLE
1m counter-impulse forecast → objectively calculated Entry Zone → wait for pullback into/near the zone → exhaustion/rejection check → confirmed return in trade direction → final validation. No final signal after the zone is lost or the scenario becomes stale/superseded.

FINAL TELEGRAM GATE
Run immediately before delivery on every signal path, not only the 1m-forecast path. Recheck fresh price/data, scenario timestamp and identity, current MTF/structure, direction, Entry Zone, impulse/reversal risk, participation/crowding, opposing levels, SL/TP geometry, remaining potential, Net R/R, and an existing confirmed position. Any critical failure cancels delivery. Telegram receives only final LONG/SHORT; NO TRADE and preliminary forecasts remain internal. No automatic order execution.

TP/SL events require actual direction-aware market-price touches; unrealized PnL or forecasts are not proof. Performance records include every delivered signal, including losses, with MAE/MFE and available fees/slippage/PnL. Tests must cover adverse cases and at least one valid setup. Never claim readiness or profitability without evidence from executed tests and representative performance data.

АКТУАЛЬНАЯ ДЕЙСТВУЮЩАЯ СПЕЦИФИКАЦИЯ — 18.12.2026
Источник истины: текущий runtime-код `main.py` и тесты на GitHub `main`. Исторические записи ниже не являются действующими торговыми требованиями, если расходятся с этим блоком.

- Направление скальпа определяется основным MTF анализом 5m (структура/направление) + 15m (контекст/структурное подтверждение). Обязательного совпадения всех старших ТФ нет.
- 30m — структурный контекст: сильный встречный пробой блокирует сценарий. 1h/2h/4h — старший режим и риск-контекст: конфликт большинства доступных кадров (не менее двух из 1h/2h/4h) блокирует сценарий; один встречный старший кадр сам по себе не является автоматическим запретом. Контртрендовый допуск требует согласия структуры 5m+15m и CHoCH в сторону кандидата на 30m и минимум одном из 1h/2h/4h. 1d остаётся фоновым контекстом.
- Нет обязательного ожидания двух закрытых 5m свечей, искусственного confirmation timer или дополнительного ожидания закрытия 5m перед выпуском сигнала.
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
Use the 16 December 2026 MASTER TRADING LOGIC & SYSTEM REQUIREMENTS in `MASTER_TRADING_SPEC.md` and its aligned plain-text copy. The final decision gate is fail-closed: a mandatory signal-quality rejection also rejects the nested profitability scenario. The required primary scalp gate is 5m direction + 15m confirmation and 4/5 independent family votes based on primary 5m/15m evidence, each family may vote on either frame. 30m is structural context and a strong opposing break can block. A majority of available 1h/2h/4h frames opposing the candidate (at least two) is a hard veto; one opposing senior frame alone is context. The narrow countertrend exception requires aligned 5m+15m structure plus candidate-direction CHoCH on 30m and at least one of 1h/2h/4h. No 5m candle-close count, temporal wait or fresh-5m timestamp is required. 1m is pullback/entry timing only and 1d context-only. Evaluate available MTF evidence immediately; keep substantive MTF consensus, structure, data, risk, cost and Net R/R filters intact. Entry timing is 1m zone retest followed by a distinct later 1m directional recovery candle; never wait for a 5m close as an entry timer. Entry/SL/TP geometry is structural; fees, slippage and funding are included; TP2 Net R/R >=1.50. Profit protection activates after about +2% favorable price movement and is advisory only.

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
3. Strict 5m/15m primary MTF, 4-of-5 family, 1m entry lifecycle, CHoCH safety and scenario-geometry regression tests.
4. One-open-position-per-symbol enforcement, same-symbol signal suppression, persistence across restart, and per-position monitoring tests.
5. Supabase connectivity and schema verification against the dedicated project.
6. Telegram token/chat identity verification and a startup delivery receipt to the private owner chat.
7. Historical/backtest signal-quality evaluation and 24/7 soak test.

Updates merged to `main` trigger the guarded Codespaces apply workflow. It synchronizes tracked project files in place to `/workspaces/KRYPTOMAN`, does not create full-project backup copies, and preserves `.git`, Runner credentials/internals, local databases, ignored environment files, runtime logs and private user data. It compiles and tests the source but does not start MAIN. Verify the apply/finalize runs and their results. If synchronization fails, preserve local Runner state and runtime data; never use a blind hard reset.

## Current verification reference

The latest verified Codespaces inventory, source-hash comparison, offline test results and outstanding release gates are recorded in [KRYPTOMAN_AUDIT.md](../KRYPTOMAN_AUDIT.md). The controlling trading rules remain in [MASTER_TRADING_SPEC.md](../MASTER_TRADING_SPEC.md) and its aligned TXT counterpart.


## 18 DECEMBER 2026 — SCALPING MTF POLICY OVERRIDE (AUTHORITATIVE)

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

## HISTORICAL VERIFICATION BASELINE — 18 DECEMBER 2026 23:14 UTC (superseded by later main commits)

GitHub `main` and Codespace `/workspaces/KRYPTOMAN` are synchronized to `6eb3e814546fa2f3dcbd6bd6ad60c91395c01e95`. Full Codespaces audit `50408485044` passed: 85 safe files, 0 missing/different, clean worktree, Python compile/import and MD/TXT alignment passed. Regression results: 277 passed, 10 skipped, 14 subtests; integrated suite 48 passed. Public Bybit dry run `50408105510`: 10 instruments, 1 final-approved analysis scenario, 9 NO TRADE/rejected, 0 invariant violations, 0 orders. No live Telegram delivery or trade execution was performed. Historical replay, out-of-sample performance, actual Telegram/position lifecycle and 24/7 soak remain unverified. See [KRYPTOMAN_AUDIT.md](KRYPTOMAN_AUDIT.md) for the full verification record; these tests do not establish profitability or production certification.

FINAL PARTICIPATION VETO — ACTIVE 2026-12-19
The final pre-Telegram market gate blocks a candidate when BOTH primary participation diagnostics (5m and 15m) are explicitly CONFIRMED in the direction opposite to the candidate. A single opposing frame or an AVAILABLE_NEUTRAL frame does not trigger this two-frame veto. This gate is independent of the 4-of-5 family vote and cannot be bypassed by an earlier approved scenario. Telegram receives no signal when this veto fires.

ACTIVE MULTI-TIMEFRAME DATA HIERARCHY — 2026-12-19
Universe admission requires fresh, valid, sufficient data for ALL six decision frames: 4h, 2h, 1h, 30m, 15m and 5m. Missing, stale, short or invalid data on any required frame blocks admission before analysis. This is a mandatory data-coverage rule, not a requirement that every frame point in the same direction. The 5m/15m pair establishes the working scalp direction and five-family vote; 30m controls local structure and reversal risk; 1h/2h/4h provide mandatory senior regime/risk evidence. A single senior direction disagreement alone is context, but a confirmed opposing senior BOS/MSS/CHoCH, opposing STRUCTURE plus at least 4/5 opposing technical families on one senior frame, or a majority of opposing available senior directions blocks unless the confirmed structural-reversal exception passes (aligned 5m+15m STRUCTURE plus candidate-direction CHoCH on 30m and at least one senior frame). The 1m frame is exclusively pullback/entry timing and never sets global direction; 1d is optional background only. No two-closed-5m-candle waiting rule is implied.
