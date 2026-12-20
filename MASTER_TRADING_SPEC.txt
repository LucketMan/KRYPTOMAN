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

# CURRENT TRADING POLICY — 20 DECEMBER 2026 (AUTHORITATIVE)

**1m and 2m are fully excluded from runtime trading logic.** KRYPTOMAN scans and makes decisions only on 4h → 2h → 1h → 30m → 15m → 5m. Minute data cannot set direction, build or modify Entry Zone, affect SL/TP or risk, confirm, invalidate, delay, block or cancel a signal. No minute candle close, minute retest or separate minute lifecycle is required.

The existing MAIN pipeline forecasts the market scenario and structural pullback/retest Entry Zone from validated MTF structure, confirmed swings, liquidity/levels and volatility context. It must calculate the zone proactively before price reaches it, retain existing quality/data/MTF/risk filters, and re-evaluate or cancel only when the six primary timeframes invalidate the scenario. Telegram is reserved for final actionable LONG/SHORT cards; no interim status/zone approach/NO TRADE messages. Manual entry only; no exchange order execution, leverage or position sizing. This policy supersedes conflicting historical descriptions elsewhere in the repository.

## Required regression checks
- LONG and SHORT approval work without 1m/2m inputs.
- 1m/2m absent from configured scan frames, MTF weights and entry-confirmation frames.
- No minute lifecycle can gate final MTF LONG/SHORT Telegram delivery.
- Predictive Entry Zone exists before price touches it and is grounded in validated structure.
- Existing data, MTF, structural, financial and risk gates are unchanged.
- Structure changes on 4h/2h/1h/30m/15m/5m invalidate or recalculate the scenario.
- Telegram deduplication and stale/conflicting signal protections remain active.

# CURRENT ENTRY-ZONE POLICY — 20 DECEMBER 2026 (AUTHORITATIVE)

Direction is determined by the approved senior-first MTF analysis (4h → 2h → 1h → 30m → 15m → 5m) and existing technical-family, structure, data-quality and risk gates. A predictive limit-entry zone is calculated from validated MTF Support/Resistance and confirmed 5m+ swing structure. ATR is volatility-distance/zone-width context; Fibonacci is structural confluence only. A special counter-impulse, completed 1m/2m pattern, or local 1m pullback lifecycle is NOT a prerequisite to scenario creation or final LONG/SHORT approval.

1m/2m data, local liquidity and minute-observed counter-moves are excluded entirely; they cannot refine, vote, gate, or otherwise influence any trade decision. The zone must be technically grounded, fresh, not already passed, and compatible with structural SL/TP, fees/slippage/funding estimate and minimum Net R/R. If no valid structural entry, invalidation, targets, or risk geometry exists, reject rather than invent levels.

The existing MAIN pipeline remains the only decision engine. Final approved LONG/SHORT cards are sent to Telegram with the structural entry zone; all internal NO TRADE/diagnostics and interim zone events remain off Telegram. Manual exchange entry only; no auto-execution, leverage or position sizing. All historical sections below are subordinate to this policy wherever wording conflicts. This policy change does not claim profitability or production readiness.

# CURRENT ENTRY-ZONE POLICY — 20 DECEMBER 2026 (AUTHORITATIVE)

Direction is determined by the approved senior-first MTF analysis (4h → 2h → 1h → 30m → 15m → 5m) and existing technical-family, structure, data-quality and risk gates. A predictive limit-entry zone is calculated from validated MTF Support/Resistance and confirmed 5m+ swing structure. ATR is volatility-distance/zone-width context; Fibonacci is structural confluence only. A special counter-impulse, completed 1m/2m pattern, or local 1m pullback lifecycle is NOT a prerequisite to scenario creation or final LONG/SHORT approval.

1m/2m data, local liquidity and minute-observed counter-moves are excluded entirely; they cannot refine, vote, gate, or otherwise influence any trade decision. The zone must be technically grounded, fresh, not already passed, and compatible with structural SL/TP, fees/slippage/funding estimate and minimum Net R/R. If no valid structural entry, invalidation, targets, or risk geometry exists, reject rather than invent levels.

The existing MAIN pipeline remains the only decision engine. Final approved LONG/SHORT cards are sent to Telegram with the structural entry zone; all internal NO TRADE/diagnostics and interim zone events remain off Telegram. Manual exchange entry only; no auto-execution, leverage or position sizing. All historical sections below are subordinate to this policy wherever wording conflicts. This policy change does not claim profitability or production readiness.

# KRYPTOMAN AI — MASTER TRADING SPECIFICATION
Дата принятия: 19 декабря 2026 года
Рынок: Bybit USDT Perpetual
Режим: 24/7
Основной принцип: качество сигналов важнее количества.

Это единственный действующий стандарт торговой логики KRYPTOMAN. После одобрения основного MTF-направления существующий MAIN prospectively ищет более выгодный Entry Zone по валидированным 1m данным и завершённым 2m барам, агрегированным из 1m. Сценарий может ждать до 120 секунд; касание зоны само по себе не подтверждает вход, необходима локальная закрытая свечная реакция и возобновление основного движения. По истечении окна сценарий отменяется/пересчитывается по свежим данным, цену не догонять. Промежуточные стадии остаются внутренними и не отправляются в Telegram. Все старые формулировки ниже, противоречащие текущему правилу, считать историческими.

## 1. Главная задача

KRYPTOMAN должен определять подтверждённое основное направление LONG или SHORT и искать встречные импульсы/коррекции, которые могут дать более выгодную лимитную точку входа перед продолжением основного движения.

Агент должен учитывать:
- основное направление рынка;
- временное движение против основного направления;
- вероятную область завершения коррекции;
- подтверждённые структурные уровни для лимитного входа;
- уровень структурной отмены сценария;
- реальные структурные цели TP1, TP2 и TP3.

Сигналы должны быть редкими, обоснованными и проверяемыми. Отсутствие сигнала при отсутствии достаточных данных или рыночного основания является правильным результатом.

## 2. Основной принцип коррекции

- При подтверждённом LONG искать встречное SHORT-движение/коррекцию для потенциального LONG-входа.
- При подтверждённом SHORT искать встречное LONG-движение/коррекцию для потенциального SHORT-входа.
- Встречное движение на 1m само по себе не означает разворот и не меняет основное направление.
- Entry Search создаётся только после одобрения основного MTF-направления. Он заранее прогнозирует возможную коррекцию вниз для LONG или вверх для SHORT и рассчитывает структурную Entry Zone по 1m/2m swing, support/resistance, liquidity и ATR/volatility; Fibonacci только уточняет уже существующий структурный уровень. Длинный полностью подтверждённый встречный импульс 1m не является обязательным условием создания зоны.
- Сценарий отменяется или пересматривается только при подтверждённом структурном сломе основного направления либо при нарушении остальных обязательных фильтров риска/качества.
- Не требовать глубокую коррекцию любой ценой. Если рынок может продолжить движение без отката в Entry Zone за 120 секунд, сценарий истекает и цена не преследуется. Entry Zone touch без закрытой свечной локальной реакции и подтверждения возобновления основного движения не является сигналом. Если подтверждение не получено в пределах окна, итоговый сигнал не выдаётся; промежуточные статусы не отправляются в Telegram.

## 3. Иерархия таймфреймов

Основное направление определяется взвешенным консенсусом всех шести TF с убывающим весом от старшего к младшему. Иерархия:

**4h → 2h → 1h → 30m → 15m → 5m.**

Пара 5m/15m подтверждает возможность исполнения уже определённого старшими TF направления; она не может самостоятельно установить или переопределить глобальный LONG/SHORT. Если взвешенный основной bias и пара 5m/15m расходятся, новый сигнал не выдаётся. Таймфреймы 1m и 2m (двухминутный, не путать с 2h/двухчасовым) имеют нулевой вес для определения направления. 1m используется для локальной динамики, предварительного прогноза коррекции и закрытой свечной реакции. 2m строится внутри MAIN из завершённых последовательных 1m Bybit candles и добавляет локальную структуру/pivot/ATR для расчёта Entry Zone и тайминга.

Роли:
- 4h — глобальная старшая структура и основной контекст направления.
- 2h — подтверждение/проверка старшего сценария.
- 1h — внутридневная структура и направление.
- 30m — промежуточная структура, BOS/CHoCH/MSS и важные уровни.
- 15m — подтверждение направления и импульса.
- 5m — уточнение структуры и практического сценария входа.
- 1m — локальная динамика, прогноз коррекции, подтверждённые экстремумы и тайминг Entry Zone; не голосует за направление.
- 2m — завершённая агрегированная структура из consecutive 1m Bybit candles, дополнительный pivot/ATR context и entry timing. 2m не имеет отдельного сетевого feed, scanner или directional vote.

Таймфрейм 1d может использоваться только как дополнительный широкий контекст, если он уже доступен; он не заменяет перечисленную иерархию.

Существующие строгие фильтры MTF, технических семейств, структуры, качества данных и риска сохраняются. В частности, обязательны все шесть рабочих TF (4h/2h/1h/30m/15m/5m), согласие 5m и 15m, не менее 4 из 5 технических семейств на основном execution pair и поддержка основного направления минимум двумя старшими TF из 1h/2h/4h, включая 1h или 4h. Подтверждённый противоположный структурный слом старшего TF остаётся veto. Эта спецификация не разрешает ослаблять эти фильтры или менять пороги ради увеличения количества сигналов.

## 4. Поиск встречного импульса

После подтверждения основного направления анализировать локальное движение против него.

Для LONG:
- выявлять фактически формирующийся локальный SHORT-импульс;
- анализировать подтверждённые 1m swing lows и локальную структуру;
- учитывать снятие ликвидности, поддержку и структурные уровни;
- оценивать глубину предыдущих коррекций и текущую волатильность;
- искать область, в которой SHORT-коррекция может завершиться и основной LONG-сценарий сохранится.

Для SHORT — зеркально:
- выявлять локальный LONG-импульс;
- анализировать подтверждённые 1m swing highs;
- учитывать снятие ликвидности, сопротивление и структурные уровни;
- рассчитывать вероятную область завершения коррекции вверх.

Один индикатор, один 1m бар или один сигнал Order Book не являются достаточным доказательством встречного импульса. Классификация встречного импульса должна пройти текущий строгий валидатор MAIN; затем entry anchor выбирается только из подтверждённых 1m swing/liquidity уровней.

## 5. Расчёт лимитной зоны

Зона рассчитывается из совокупности реальных рыночных оснований:
- подтверждённая локальная структура и swing-экстремумы;
- фактический импульс и глубина предыдущих коррекций;
- зоны ликвидности и подтверждённые снятия ликвидности;
- Support/Resistance и структурные уровни старших таймфреймов;
- ATR и текущая волатильность;
- Fibonacci только при совпадении с подтверждённой структурой;
- сохранение основного MTF-сценария.

Правила:
- Не использовать одинаковый фиксированный процент/глубину отката для всех монет.
- Не создавать entry-зону из одного ATR без структурного уровня.
- Не растягивать зону ради красивого R/R.
- Не придумывать уровень при отсутствии подтверждённых экстремумов.
- Ширина зоны должна учитывать реальную волатильность и tick size.
- Если валидной 1m коррекционной зоны нет, кандидат остаётся внутренним NO TRADE и не может быть заменён generic S/R или Fibonacci entry.
- Если рассчитанная зона уже пройдена и цена ушла за неё, не догонять рынок.

## 6. Проверка сценария и риск

До итогового сигнала повторно проверить:
1. Основное направление подтверждено и сохраняется на иерархии 4h→2h→1h→30m→15m→5m.
2. Нет подтверждённого структурного слома основного сценария.
3. Встречный 1m импульс используется только как коррекционный контекст, а не как противоположное направление сделки.
4. Entry-зона опирается на реальные уровни и находится на правильной стороне текущей цены.
5. SL находится за структурным уровнем отмены сценария; ATR может давать буфер, но не заменяет структуру.
6. TP1/TP2/TP3 являются реальными структурными целями, расположенными в правильном порядке.
7. После комиссий, проскальзывания и доступных данных funding остаётся необходимый Net R/R.
8. Сохраняются все действующие фильтры ликвидности, spread, свежести данных, MTF, технических семейств, участия рынка, структуры и риска.

Недостающие или устаревшие обязательные данные не считаются подтверждением. При конфликте структуры или недостаточном Net R/R сигнал не отправляется.

## 7. Telegram

В Telegram отправляются только итоговые карточки **LONG** или **SHORT**, прошедшие все проверки.

Итоговая карточка содержит:
- тикер и направление;
- текущую цену;
- основное направление и подтверждение MTF;
- встречный коррекционный импульс, если он наблюдается;
- рассчитанную лимитную Entry Zone и основание её расчёта;
- структурный SL;
- структурные TP1/TP2/TP3;
- Net R/R после расходов;
- условия отмены сценария.

Не отправлять отдельные сообщения о раннем движении, подготовленной зоне, приближении/касании зоны, промежуточном подтверждении коррекции, пропущенном входе или внутреннем NO TRADE. Эти состояния остаются внутри агента и в диагностике.

Пользователь самостоятельно выставляет лимитный ордер вручную (manual entry) и открывает/закрывает позицию на бирже. Автоматическое исполнение, изменение ордеров, установка плеча/размера позиции и доступ к кошельку запрещены.

После явного подтверждения пользователем фактического открытия позиции остаётся действующим отдельный мониторинг позиции и его необходимые уведомления о TP/SL/подтверждённом риске разворота. Он не должен путаться с предварительными уведомлениями сканера.

## 8. Запреты

- Не путать коррекцию с разворотом.
- Не использовать 1m как источник основного LONG/SHORT.
- Не отменять основной сценарий только из-за обычного движения против него на 1m.
- Не выдавать противоположный сигнал только из-за локального встречного импульса.
- Не выдавать промежуточные события сканера в Telegram.
- Не обещать точное достижение расчётной зоны.
- Не создавать искусственные entry/SL/TP и не ослаблять фильтры ради частоты сигналов.
- Не догонять цену после ухода от валидной зоны.
- Не считать тесты или единичную прибыльную сделку доказательством будущей доходности.

## 9. Цель и контроль качества

Цель — определять основное движение, находить встречную коррекцию и предлагать обоснованную лимитную зону с контролируемым риском до возможного продолжения тренда.

Внутренне сохранять:
- причину допуска или NO TRADE;
- основное MTF-направление и состояние структуры;
- наблюдавшийся 1m counter-impulse;
- уровни Entry/SL/TP и основания зоны;
- отмены, устаревшие и пропущенные сценарии;
- фактические результаты после пользовательского подтверждения позиции.

Оценивать качество по TP1-before-SL, SL-before-TP1, Net R/R, MAE/MFE, ложным коррекционным классификациям, качеству зон и результатам отдельно по LONG/SHORT и символам. Не менять торговые правила автоматически на основании нескольких сделок.

Это вероятностный аналитический сценарий, а не гарантия движения цены.


## Active 1m prospective entry timing (integrated in MAIN)

- Unified MTF (4h→2h→1h→30m→15m→5m) alone establishes LONG/SHORT direction. The 1m helper receives that direction and cannot vote, reverse it, or bypass existing risk, freshness, structural, or final gates.
- MAIN advances a persistent 1m forecast lifecycle from validated 1m structure and closed candles. It tracks a prospective correction target/Entry Zone, approach, zone touch, rejection/exhaustion, and a later directional break.
- Zone touch alone is not confirmation. Prepared zone, approach, target-touch, and developing states remain internal; no preliminary Telegram trade signal is sent.
- Telegram LONG/SHORT admission is blocked until the forecast lifecycle reaches CONFIRMED for the same MTF direction. The normal final market gate still runs before delivery.
- Forecast state and per-symbol lifecycle counters are persisted in existing runtime state. No exchange execution, account access, amount sizing, or leverage setting is introduced.
- This is deterministic logic, not evidence of profitability. Live/paper-trading measurement is required before performance claims.


## Current entry-search policy (supersedes older entry-timing wording)

- Main direction remains approved by the existing senior-first MTF + structure + risk gates. 1m and 2m are timing/location only and cannot set direction.
- MAIN starts prospective entry search from validated 1m structure and completed 2m bars aggregated from consecutive 1m Bybit candles. A fully confirmed opposing 1m impulse is not required.
- Entry Zone uses 1m/2m confirmed swing/support/resistance/liquidity levels, ATR/volatility and optional Fibonacci confluence; no fixed percentage or ATR-only target.
- One per-symbol lifecycle searches at most 120 seconds/two completed 1m candles. Zone touch alone is not entry; closed-candle local rejection and directional continuation are required. Missed/expired/invalidated scenarios cannot be chased or reused.
- Existing final MTF, 5m/15m, freshness, risk, SL/TP, cost, RR, position/reversal and Telegram deduplication gates remain mandatory. Telegram emits only final approved LONG/SHORT.
- 2m is synthesized within existing MAIN; no independent scanner, decision engine or extra Bybit interval feed.
- Offline regression tests and live dry-run do not establish profitability or paper-trading readiness.
