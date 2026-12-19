# KRYPTOMAN AI — MASTER TRADING SPECIFICATION
Дата принятия: 19 декабря 2026 года
Рынок: Bybit USDT Perpetual
Режим: 24/7
Основной принцип: качество сигналов важнее количества.

Это единственный действующий стандарт торговой логики KRYPTOMAN. Он сохраняет анализ встречного импульса и коррекционной лимитной зоны внутри MAIN, но не требует отдельного параллельного прогнозного движка 1m или обязательного ожидания касания зоны/истощения/пробоя перед выдачей итоговой карточки. Промежуточные стадии остаются внутренними и не отправляются в Telegram. Все старые записи ниже в других документах являются историческими, если противоречат этому стандарту.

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
- Итоговый сканерный LONG/SHORT разрешён только при валидированном 1m встречном импульсе/коррекции и готовой структурной лимитной зоне на основе подтверждённого локального swing или liquidity sweep. Обычная S/R или Fibonacci зона не заменяет отсутствующую 1m коррекционную точку входа.
- Сценарий отменяется или пересматривается только при подтверждённом структурном сломе основного направления либо при нарушении остальных обязательных фильтров риска/качества.
- Не требовать глубокую коррекцию любой ценой. Если рынок может продолжить движение без глубокого отката, не растягивать entry-зону искусственно и не догонять цену. Если валидной 1m коррекционной точки входа нет, итоговый сигнал не выдаётся; сценарий остаётся внутренним NO TRADE/наблюдением, без Telegram промежуточных предупреждений.

## 3. Иерархия таймфреймов

Основное направление определяется взвешенным консенсусом всех шести TF с убывающим весом от старшего к младшему. Иерархия:

**4h → 2h → 1h → 30m → 15m → 5m.**

Пара 5m/15m подтверждает возможность исполнения уже определённого старшими TF направления; она не может самостоятельно установить или переопределить глобальный LONG/SHORT. Если взвешенный основной bias и пара 5m/15m расходятся, новый сигнал не выдаётся. Таймфрейм 1m имеет нулевой вес для определения направления и используется только для локального встречного импульса, коррекции и уточнения Entry Zone.

Роли:
- 4h — глобальная старшая структура и основной контекст направления.
- 2h — подтверждение/проверка старшего сценария.
- 1h — внутридневная структура и направление.
- 30m — промежуточная структура, BOS/CHoCH/MSS и важные уровни.
- 15m — подтверждение направления и импульса.
- 5m — уточнение структуры и практического сценария входа.
- 1m — только локальный импульс, встречная коррекция, подтверждённые экстремумы и уточнение лимитной зоны. 1m не голосует за основное направление и не может самостоятельно создать LONG/SHORT.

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


## T3 — Early correction forecast and bounded entry timing (19.12.2026)

This amendment is mandatory for implementation in the existing MAIN pipeline. It does not replace or weaken the active senior-first MTF, technical-family, structure, data-quality, liquidity, cost, SL/TP or Net R/R gates.

1. Once MAIN approves a primary LONG/SHORT direction, it may start an internal correction-entry scenario. The primary side and structural invalidation are frozen into that scenario; 1m/2m may refine timing but may not vote on or reverse direction.
2. The correction forecast should be proactive: estimate a plausible pullback endpoint from confirmed structure, liquidity, recent swing pivots, volatility and higher-timeframe levels before the opposing micro move has fully completed. Forecast is internal only and is not a Telegram signal.
3. Include 2m candle data as a short-term refinement/context stream within existing market-data collection. It must not be added as an independent direction engine, scanner, aggregator or final vote. Missing/stale 1m or 2m data fails closed for timing confirmation.
4. Calculate a symbol-specific structural Entry Zone from confirmed levels and volatility/tick-size confluence. A zone touch alone is not an entry confirmation. Require correction completion and continuation/reclaim evidence plus the unchanged final MAIN gates.
5. The entry search window is capped at 120 seconds from scenario start. This is a maximum waiting period, not a required delay. Re-evaluate during the window. If the zone is not reached or confirmation does not occur before expiry, mark the scenario expired and re-evaluate from fresh market data; never extend stale scenarios indefinitely or chase a breakout.
6. Cancel immediately if the approved higher-timeframe structure or structural invalidation is broken, if data becomes stale/invalid, or if risk/Net R/R/position-conflict gates fail.
7. Scanner Telegram remains final LONG/SHORT only. No forecast, early movement, entry zone preview, approach, zone touch, timeout, cancellation, weak setup or internal NO TRADE may be sent as a scanner signal. Keep lifecycle diagnostics in logs/runtime state.
8. Persist scenario identity, approved side, creation/expiry timestamps, zone and basis, data timestamps, confirmation state, invalidation and terminal reason. Prevent duplicate active scenarios and duplicate final signal after restart.
9. Required regression cases: LONG pullback then LONG continuation; SHORT pullback then SHORT continuation; zone touch without continuation; no zone within 120s; HTF invalidation; stale 1m/2m; missed entry without chase; restart idempotence; no interim Telegram; all existing MTF/risk/SL/TP/Net R/R gates still enforced.

Implementation status must be documented separately from this requirement. A spec/document update alone does not count as code integration, Codespace synchronization, or release approval.


### Implementation status — T3 integration branch

Current partial integration in the existing MAIN pipeline: Bybit 2m candles are collected as entry-timing context only (not a directional MTF vote). Approved scenarios are kept internal while price is outside their structure-derived Entry Zone. The 120-second window is anchored to the wall-clock first creation, and scenario identity no longer changes when rolling entry/SL/TP estimates change. Zone touch alone is not an entry trigger: Telegram requires a fresh explicit continuation-confirmation field from the existing report layer, while the existing final MTF, critic, financial scenario, position-conflict and pre-Telegram market gates remain mandatory. Expiry and waiting states are logged; regression tests cover timing bounds, stable scenario identity, 2m directional isolation and no alert on zone touch alone.

**Still incomplete / not release-ready:** the producer of explicit continuation-confirmation evidence is not yet integrated with live 1m/2m candle monitoring; proactive correction forecasting before the zone, dedicated candle freshness validation, invalidation on higher-timeframe structural break, restart/re-entry lifecycle behavioral tests and actual CI execution remain outstanding. Codespace sync is not verified. Do not start the bot as if full T3 were complete.
