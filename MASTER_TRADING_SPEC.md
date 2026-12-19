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

## HISTORICAL REPOSITORY / CODESPACES STATUS — 18 DECEMBER 2026 (SUPERSEDED)

- Current trading policy and runtime MTF gates were revised during the 18 December scalping audit. Use the latest `main` branch commit shown by GitHub as the source-of-truth SHA; the Codespaces Apply workflow must confirm the same `SYNCED_HEAD`.
HISTORICAL — superseded by the 19 Dec 2026 policy at the top of this document. Previous MTF rule: - 5m establishes scalp direction, 15m confirms. 30m is context and blocks only a strong opposing structural break; 1h/2h/4h are senior risk frames: an opposing majority (at least two available frames) hard-blocks unless the documented structural-reversal exception is confirmed.
- No mandatory one/two closed-5m wait, candle count, temporal hysteresis, or fresh-5m timestamp is allowed.
- 1m corrective structure forecasts an entry zone; a zone retest followed by a distinct later 1m recovery candle confirms entry timing.
Historical release checkpoint only. Current verification status is determined by the latest main commit and its Apply/Finalize/test workflows; do not infer readiness from this dated note.


## 1. Главная цель
Непрерывно находить качественные внутридневные сценарии, отсеивать слабые и противоречивые условия, рассчитывать реалистичные Entry, Stop Loss и три Take Profit, учитывать торговые расходы, сопровождать только подтверждённые пользователем позиции и своевременно предупреждать о потере импульса/развороте. Качество важнее количества сигналов.

## 2. Динамический выбор инструментов
Каждый цикл выбирать до 10 наиболее пригодных контрактов Bybit USDT Perpetual. Рейтинг учитывает 24h turnover, ликвидность, spread, исполнимую глубину стакана, Open Interest, торговую активность и пригодность для внутридневной торговли. Список динамический; фиксированный список как fallback запрещён. Устаревшие тикеры, недостаточная ликвидность, отсутствие обязательной глубины или непригодная история свечей исключают инструмент.

## 3. Таймфреймы
Использовать 1m, 5m, 15m, 30m, 1h, 2h, 4h и 1d.  
- 1m — прогноз коррекционной Entry Zone, pullback/retest и подтверждение времени входа; не голосует за направление и не отправляет ранние предупреждения в Telegram.
- 5m — основное направление скальпа.
- 15m — обязательное подтверждение того же направления.
- 30m — дополнительный контекст; нейтральность допустима, сильный противоположный структурный пробой может блокировать.
- 1h/2h/4h — старшие кадры риска: два и более доступных противоположных кадра блокируют сценарий, кроме подтверждённого структурного разворота; один противоположный кадр остаётся контекстом.
- 1d — общий контекст; не голосует и не блокирует сам по себе.
Все таймфреймы объединяются в один сценарий на символ.

## 4. Пять независимых технических семейств
Каждый индикатор учитывается только в одном семействе. Коррелирующие индикаторы не являются независимыми подтверждениями.

| Семейство | Состав | Максимум |
|---|---|---:|
| TREND | EMA20/50/200, Supertrend, ADX, DI | 2.5 |
| MOMENTUM | RSI, MACD, Stochastic | 2.0 |
| VOLATILITY / LOCATION | Bollinger Bands, VWAP, ATR-контекст | 2.0 |
| STRUCTURE | HH/HL/LH/LL, BOS, CHoCH, MSS, Support/Resistance | 2.5 |
| PARTICIPATION | объём, relative volume, активность покупателей/продавцов | 1.0 |
| **Итого** | | **10.0** |

**Состояние participation diagnostics:** если данные объёма/направления свечи или агрессивного trade-flow доступны и корректны, но не подтверждают сторону, в MTF-диагностике кадра семейство фиксируется как `NEUTRAL`. Это не голос и не подтверждение LONG/SHORT; семейство PARTICIPATION может голосовать на любом одном из основных 5m/15m кадров; общий 5m/15m direction всё равно должен совпадать, но участие не обязано отдельно подтверждаться на обоих кадрах. Если оба источника participation отсутствуют или некорректны, семейство остаётся отсутствующим, а кандидат отклоняется как имеющий неполные/некорректные данные. Отсутствующие данные никогда не считаются нейтральным подтверждением или направленным голосом.

**Согласованность предупреждений:** сообщения предварительного анализа отдельного таймфрейма (WATCH/NO TRADE, DEVELOPING 1/2) сохраняются в `preliminary_warnings` и не должны противоречить подтверждённому объединённому MTF-решению в итоговом `warnings`. Фактические предупреждения о слабом объёме, источниках данных и старшем контексте сохраняются.

## 5. Обязательные условия сигнала — актуальная скальпинг-политика 18.12.2026

1. 5m задаёт основное направление скальпа; 15m обязателен как подтверждение того же направления.
2. Не менее 4 из 5 независимых технических семейств подтверждают одно направление; учитываются только корректные, реальные данные.
3. 30m — дополнительный контекст: нейтральное состояние допустимо, обычное расхождение направления само по себе не блокирует сигнал. Блокирует только сильный противоположный структурный пробой, подтверждённый структурным семейством и не менее чем 4/5 семей на 30m.
4. 1h/2h/4h — контекст риска. Отсутствие и нейтральность не считаются голосами; один противоположный кадр остаётся контекстом, но два и более доступных противоположных кадра блокируют скальп, кроме подтверждённого структурного разворота.
5. Никакого ожидания одной/двух закрытых 5m свечей, счётчика закрытий, temporal hysteresis или нового timestamp 5m перед кандидатом нет. MTF оценивается по доступным свежим данным сразу.
6. 1m используется для прогноза коррекционной зоны, pullback/retest и подтверждения времени входа; не задаёт направление самостоятельно и не отправляет ранние/слабые сигналы.
7. Сильное противоречие структуры на основном 5m кадре, синхронное противоположное структурное подтверждение 5m+15m или сильный синхронный противоположный импульс могут блокировать сценарий.
8. Требуются обоснованная структурная Entry Zone, инвалидационный SL и три реальные структурные TP-цели; произвольные ATR/процентные цели вместо структуры запрещены.
9. Net R/R до TP2 не ниже 1.50 после известных комиссий и slippage. Недоступный funding фиксируется как неизвестная стоимость/предупреждение, а не самостоятельный автоматический запрет на скальп.
10. Отсутствующие, невалидные или устаревшие обязательные 5m/15m данные исключаются и не считаются нейтральным подтверждением. Неполные основные данные блокируют сигнал.
## 6. Entry, Stop Loss и Take Profit
Entry должен опираться на подтверждённую Support/Resistance или Fibonacci-зону и требовать retest/подтверждение закрытием свечи; произвольная цена или ATR-only fallback запрещены.

SL рассчитывается по структурной инвалидации, последним Swing High/Low, ATR и буферу рыночного шума/ликвидности. Произвольный процентный стоп запрещён. Если подтверждённого структурного уровня инвалидации нет, сценарий отклоняется: ATR может задавать только буфер, но не заменять структурный стоп.

Три TP должны быть реальными упорядоченными противоположными структурными целями: Support/Resistance, Swing High/Low или Fibonacci Extensions. Нельзя синтезировать цели через ATR или R-множители.

Мониторинг TP обязан проверять геометрию каждой цели относительно фактической цены пользовательского исполнения, а не только планового Entry. TP на неправильной стороне фактического входа никогда не считается достигнутым. Цель не может сработать сразу при первом опросе после подтверждения: монитор должен сначала зафиксировать свежую Last Price на стороне фактического входа (до TP), затем на более позднем опросе увидеть реальное пересечение TP. Уже достигнутая до подтверждения или ранее зафиксированная цель не должна отправляться повторно. Каждое TP-событие фиксируется однократно.

Минимальное движение цены от Entry после округления:
- TP1: 0.30%.
- TP2: 0.50%.
- TP3: 1.00%.

Это минимальные ориентиры, а не обязательные искусственные уровни. Учитывать taker-комиссии на вход/выход, проскальзывание на обеих сторонах и funding. Проверять положительную чистую прибыль и Net R/R TP2 >= 1.50. После округления по tick size повторно проверять расстояния, порядок уровней и геометрию. Если нет трёх реальных целей, корректного SL/Entry или Net R/R — NO TRADE. Уведомление TP_HIT разрешено только после того, как монитор свежей Last Price сначала увидел цену на непройденной стороне конкретной цели, а на более позднем опросе — пересечение уровня. Если первая котировка уже находится за TP, немедленное сообщение о достижении запрещено: нужно дождаться возврата на непройденную сторону и нового пересечения. Mark Price сама по себе не подтверждает TP.

## 7. Защита прибыли
После пользовательского подтверждения фактического входа отслеживать цену, gross/net PnL, R-множитель, максимальную благоприятную цену (high-water mark для LONG, low-water mark для SHORT) и пик прибыли. При движении цены примерно на +2% в пользу позиции активировать усиленную оценку защиты. Предупреждать при материальном откате от пика только вместе с новым техническим признаком угрозы: ослабление импульса, противоположный поток сделок, CHoCH или подтверждающиеся признаки разворота. Цель — по возможности предупредить, пока остаётся около 1–1.5% движения, но это не гарантия. Не реагировать на каждый тик, подавлять дубли и не спамить. Только уведомления: запрещено автоматически закрывать позицию или двигать SL.

Разделять два типа предупреждений. **Экстренный риск активности рынка** — отдельное уведомление при подтверждённом пробое SL, сильном/повторном неблагоприятном импульсе, устойчивом расширении спреда или обвале доступной глубины стакана. **Риск разворота позиции** — отдельная техническая оценка по закрытым post-entry свечам и полному противоположному MTF-консенсусу. Единичный тик, один только 1m, старые свечи до входа, один изолированный признак, стадия EARLY/DEVELOPING или MARKET_UNCLEAR не должны запускать Telegram-предупреждение о закрытии. Пользователь получает предупреждение о развороте только при статусе OPPOSITE_CONFIRMED на полном MTF-консенсусе, после новых закрытых 5m и 15m свечей, начавшихся после фактического входа. Сильный ценовой шок относится к отдельному экстренному риску активности рынка, а не к неподтверждённому развороту.

## 8. Мониторинг позиций
Сигнал не является открытой позицией. Telegram предлагает **ОТСЛЕЖИВАТЬ СИГНАЛ**; затем пользователь вручную открывает сделку, нажимает **ОТКРЫЛ СДЕЛКУ** и вводит фактическую цену исполнения. Только после этого создаётся уникальный position ID и начинается мониторинг. Если фактическая цена исполнения отличается от исходной зоны или меняет геометрию риска/целей, отправить отдельное предупреждение ENTRY_QUALITY_WARNING с описанием расхождения. Оно не является предупреждением о развороте и не закрывает позицию; пользователь вручную проверяет фактические уровни.

Поддерживать несколько одновременных позиций по разным символам, но не более одной открытой пользовательски подтверждённой позиции на символ. После нажатия **ОТКРЫЛ СДЕЛКУ** и подтверждения фактического входа символ исключается из сканера новых LONG/SHORT сигналов до подтверждённого закрытия позиции. Это правило действует и при временной остановке мониторинга. По этому символу продолжается только мониторинг открытой позиции: цена, PnL/R, SL/TP, риск и предупреждение о развороте только после полного противоположного MTF-подтверждения. Признаки разворота остаются уведомлениями по текущей позиции и не превращаются в новую карточку входа. После подтверждённого закрытия символ снова допускается в сканер. Состояние, high-water mark, события и дедупликация сохраняются после перезапуска. Остановка мониторинга прекращает только наблюдение и не закрывает биржевую позицию.

Защита от ложного немедленного разворота: после фактического входа мониторинг ждёт полностью сформированные 5m и 15m свечи, которые НАЧАЛИ формироваться после фактического входа. Свеча, начавшаяся до входа и закрывшаяся сразу после него, не считается post-entry подтверждением. До этого старые рыночные признаки не считаются разворотом открытой позиции. EARLY и DEVELOPING могут существовать только как внутренние стадии диагностики и локального аудита — они никогда не отправляются пользователю и не являются рекомендацией закрыть сделку. Telegram-предупреждение разрешено только при полном противоположном MTF-консенсусе со статусом OPPOSITE_CONFIRMED, после новых закрытых post-entry 5m/15m свечей. Отдельное ENTRY_QUALITY_WARNING разрешено, если фактическая цена исполнения пользователя отличается от плановой геометрии; оно не является предупреждением о развороте и не закрывает позицию. MARKET_UNCLEAR, одиночная противоположная свеча, один индикатор или отмена ранее развивавшихся признаков не являются основанием для exit-предупреждения. 1m остаётся только таймингом и сам по себе не запускает предупреждение о развороте открытой позиции. Переходы внутреннего состояния допускаются только при новом закрытом snapshot 5m или 15m; обновление одного 1m не может продвинуть или сбросить состояние.

До открытия позиции 1m используется исключительно как внутренний защитный фильтр и источник локального аудита. Сильное противоположное событие 1m определяется по закрытой свече и независимым семействам подтверждения; если оно направлено против кандидата LONG/SHORT, новый конфликтующий сценарий блокируется со статусом NO TRADE до исчезновения импульса. Само событие 1m никогда не является торговым сигналом и никогда не отправляется в Telegram — ни как EARLY WARNING, ни как DEVELOPING REVERSAL. Оно записывается только в локальный market audit / runtime log. Запрет реализован на двух уровнях: main.py не ставит такие события в очередь, а telegram.py отклоняет MARKET_EARLY_WARNING до создания сообщения/очереди. Активное противоположное состояние повторно проверяется перед постановкой обычного LONG/SHORT сценария в Telegram и сохраняется до двух последующих чистых закрытий 1m-свечей. Это внутреннее veto не является подтверждением разворота открытой позиции и не разрешает вход.

Исключение из блокировки символа — только **одна связанная проверка обратного сценария** после статуса OPPOSITE_CONFIRMED на полном MTF-консенсусе и свежих post-entry 5m/15m свечах. Такая проверка привязана к исходному position ID, допускает только противоположное направление и не является разрешением на вторую открытую позицию. Пользователь сначала вручную закрывает исходную сделку на бирже, затем отдельно принимает решение по новой карточке. Бот никогда не закрывает и не переворачивает позицию автоматически.

## 9. Telegram
Подтверждённая карточка краткая и содержит: символ, LONG/SHORT, Entry, SL, TP1/TP2/TP3, Technical Families (x/5), Directional Confluence и краткое подтверждение 5m + 15m + 30m. Кнопка — **ОТСЛЕЖИВАТЬ СИГНАЛ**. Второй шаг — **ОТКРЫЛ СДЕЛКУ** и фактическая цена входа. Не отправлять длинные ENTRY CONDITION, ENTRY APPROACH, ENTRY MISSED и EXPIRED уведомления без реальной пользы; события должны быть короткими, редкими и actionable.

## 10. Дополнительные источники
Order Book, Open Interest, Funding, Blockchain, Whales, News и иные источники — только контекст. Они не могут самостоятельно задавать направление, заменять технические семейства или создавать сигнал. Order Book учитывается только при свежих, синхронизированных и соответствующих символу данных; его влияние ограничено контекстом RISK. Сбой необязательного источника не останавливает техническое сканирование.

## 11. Технические и безопасностные ограничения
Python; публичные рыночные данные Bybit; детерминированные решения. 24/7 runtime. Не использовать торговые API-ключи, приватные аккаунты, кошельки или LLM для принятия решений. Запрещены автоматическое выставление/изменение/закрытие ордеров, расчёт размера позиции и рекомендации плеча. Все сделки выполняет пользователь. Сканер продолжает работать по остальным символам; символы с открытыми подтверждёнными позициями исключаются из новых торговых сигналов до закрытия. Состояние и необходимая история сохраняются.

## 12. Проверка готовности
Проверять исходники, тесты и документы вместе: compile, полный offline regression suite, строгую MTF/CHoCH-логику без требования счётчика закрытых 5m свечей, геометрию Entry/SL/TP и расходы, одна активная позиция на символ и подавление повторных LONG/SHORT сигналов, сохранение состояния, Telegram callbacks, live Telegram, Supabase schema/connection, историческое качество сигналов и длительный 24/7 soak test. Успех unit/offline тестов сам по себе не означает production-ready. Не объявлять готовность до завершения live-проверок.

## 13. Правило адаптации
Этот документ является управляющей спецификацией отдельного проекта **KRYPTOMAN** и не изменяет legacy-проект KRYPTONITE AI. Не переиспользовать старые секреты/бота/БД и не изменять legacy-репозиторий. Сохранять совместимость существующих модулей, памяти, Order Book и Telegram, если это не противоречит настоящему стандарту.


## 6.1. Критерий фактического достижения TP1

- Статус «ДОСТИГНУТ TP1» разрешён только после фактического пересечения уровня TP1 свежей публичной Last Price в направлении сделки и после подтверждения пользователем фактического входа.
- Если первая котировка мониторинга уже находится за TP1, это не считается новым пересечением после регистрации мониторинга; событие TP1 не отправляется.
- Промежуточные R-мультипликаторы, расчётный PnL и уровни защиты прибыли не являются достижением торговой цели и не должны отправляться как «цель достигнута».
- Достижение TP1 означает только то, что публичная рыночная Last Price пересекла уровень; это не подтверждает исполнение ордера или фиксацию прибыли на бирже.
- Ни один сигнал не может гарантировать достижение TP1: фильтры должны отбирать сценарии с аргументированным потенциалом, а не обещать результат.

## 16 December 2026 — final decision and reversal-veto implementation

- A symmetric fail-closed veto blocks a LONG/SHORT candidate when both closed 5m and 15m primary frames confirm a strong opposite impulse. It returns NO TRADE; it does not automatically reverse the direction.
- The signal-quality decision is authoritative for the nested profitability scenario. If a mandatory gate rejects the candidate, the scenario must also be REJECTED and preserve the rejection reasons.
- Regression coverage verifies both bullish and bearish opposite-impulse cases and prevents a rejected signal from retaining an approved scenario.
- The configured timeframe set remains 1m, 5m, 15m, 30m, 1h, 2h, 4h and 1d. The task's 3m/6h description is not applied unless the controlling timeframe requirement is explicitly changed; the runtime set is preserved.
- Latest verification: GitHub run 49856224651 (256 tests, 10 optional skips); Codespaces apply run 49856324795 (52 files copied, compilation passed, 246 tests passed, 10 skipped, 14 subtests). Historical QQQUSDT replay and live/24-7 quality remain release gates.


## 16 December 2026 — live Codespaces audit and finalization

- Full workspace audit: zero missing tracked source files; runtime logs, SQLite databases, news archive, runner diagnostics and the user's `1.txt` log were preserved.
- Codespaces Git branch synchronized to the current main revision and tracked working tree clean after backup.
- Post-sync Python compilation and regression suite: 246 passed, 10 skipped, 14 subtests. Main module import passed.
- Telegram identity and Supabase connection/schema/read-permission preflights passed without sending a Telegram message or modifying database data.
- These checks do not replace historical QQQUSDT replay, measured predictive performance, live event replay or a 24/7 soak. Production certification remains withheld.

## 16 DECEMBER 2026 — PRIMARY IMPULSE DIAGNOSTICS AND FINAL-STATUS CONSISTENCY

- Final 5m/15m impulse gates are evaluated only on MAIN_AGGREGATED symbol reports. Per-timeframe reports remain preliminary and are not treated as final unified evidence.
- Missing 5m/15m frame data is reported separately from present-but-neutral or opposing family evidence. Missing/invalid fields remain fail-closed; no absent value is converted into confirmation.
- A final approval consistency guard requires signal_approved, final_approved, validation status and scenario approval to agree. Any mismatch is rejected and cannot be queued as a trade signal.
- The existing 4/5 family consensus, primary 5m/15m direction and 4-of-5 family votes based only on the primary pair; optional 30m/senior inputs with strong-structure/majority-conflict vetoes, structural Entry/SL/TP requirements and Net R/R floor are unchanged. No consecutive 5m candle count or temporal wait is required; 5m remains an analysis frame, not an entry timer.
- Regression tests cover preliminary-vs-unified diagnostics and contradictory final/scenario approval flags.


## 16 December 2026 — participation diagnostics and current regression

- Valid but non-directional volume/trade-flow evidence is recorded as `participation: NEUTRAL` and adds no vote. The former mandatory per-frame participation confirmation is superseded: PARTICIPATION may vote from either primary 5m or 15m frame, with no separate both-frames gate.
- Missing/invalid participation data is not fabricated as a vote; the overall 4-of-5 family and primary-direction gates determine approval. Missing participation alone is not an extra veto when the remaining families and core data meet the active gate.
- The final 5m/15m impulse gate is evaluated on unified `MAIN_AGGREGATED` reports; preliminary per-timeframe reports cannot substitute for unified evidence.
- The final approval guard keeps signal approval, validation status and nested scenario approval consistent. A rejected quality gate cannot leave an approved scenario.
- PR #23 merged to `main` at `7ed7c533970ca01ef604dea450faa18407215570`. GitHub regression run 49876190354 passed compilation, undefined-name checks and 263 tests (10 optional skips).
- Codespaces application of this merge is pending run 49876324319. Do not claim workspace synchronization until its backup, manifest, compile and test results are inspected.
- Historical QQQUSDT replay, predictive performance, live event replay and sustained 24/7 operation remain unverified. Production certification remains withheld.


## 16 December 2026 — current repository and validation status

- Canonical `main`: `cf5253a8160d206fbd8e3a2ce6024116af879e88` (PR #23 logic fix and PR #26 documentation alignment merged).
- Participation diagnostics: valid weak/non-directional evidence is NEUTRAL and adds no vote; missing/invalid inputs remain missing and fail closed. NEUTRAL cannot satisfy the mandatory 5m/15m same-side confirmation.
- Historical validation reports that counted distinct closed 5m timestamps are not live trading/entry wait rules. Current runtime has no mandatory 5m candle-count or temporal gate.
- Regression for the PR #23 source passed compilation, undefined-name checks and 263 tests (10 optional skips). PR #26 documentation regression passed.
- Codespaces apply run 49876962362 is queued. Live workspace synchronization, MD/TXT comparison, full file inventory and final Codespace test results are not yet verified.
- Historical QQQUSDT replay, predictive performance, live Telegram/Bybit incident replay and 24/7 soak remain unverified. Production certification remains withheld.


## Fresh Bybit dry-run validation — 16 December 2026

Run 49874298976 completed with a validation failure in the report checker: it flagged repeated symbols across separate scan cycles as duplicate unified reports, and the overall candidate summary did not reconcile with per-cycle counts. It captured 30 reports across three cycles; zero signals were approved, and no Telegram notification or exchange order was sent. The source correction fixes per-cycle accounting; timestamp-count checks in that historical validation report do not impose a live 5m signal wait. Revalidation run 49876774398 is queued; do not mark the three-cycle live validation PASS until its artifact and result are reviewed.


## 16 December 2026 — current MTF warning and validation reporting policy

- Timeframe-local preliminary warnings are preserved in `preliminary_warnings`; they must not contradict a confirmed unified MTF decision in the final `warnings` field. Genuine warnings about weak volume, source quality and senior timeframe context remain.
- Numeric configured timeframe values are normalized to the report labels before coverage validation. This prevents a false missing-timeframe report when values such as 5 and 60 are represented as 5m and 1h.
- Current canonical main is `4696fde34947c1a0f5838ebfab0247840b4f55b4`. PR #28 (warning scope), PR #29 (timeframe coverage normalization) and PR #30 (Codespaces apply triggers for runtime-source changes) are merged.
- Latest main regression 49878242427 passed; fresh three-cycle validation 49878242401 is queued. The earlier run 49874298976 failed its report checker due cross-cycle duplicate counting and inconsistent aggregate candidate totals; zero signals were approved and no Telegram messages or orders were sent.
- Codespaces apply is still queued for prior commit 7da1d38. The active workspace must be verified against current main before synchronization can be claimed.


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

## HISTORICAL AUDIT STATUS — 17 DECEMBER 2026

- Canonical source is GitHub main. The synchronized source commit is 3ed81ce45548203a22db95a437d10464b5e9c68c.
- Codespaces apply run 50018786346 completed successfully: 54 source files applied, live Git HEAD synchronized to 3ed81ce45548203a22db95a437d10464b5e9c68c, Python compilation passed, and offline tests passed (258 passed, 10 skipped, 14 subtests).
- Codespaces finalization run 50019670823 completed successfully. It removed generated backup copies KRYPTOMAN_BACKUP_before_sync_50014505995, KRYPTOMAN_BACKUP_before_sync_50015963137, and KRYPTOMAN_BACKUP_before_git_finalize_50018150226 (175,678,673 bytes). Active source, .git, secrets, databases, logs, and Runner internals were preserved.
- Full audit runs 50020893438 and 50021922799 confirmed exact Git HEAD parity, MISSING 0, DIFFERENT 0, SOURCE_HASH_COMPARISON=PASS, TRACKED_WORKTREE=CLEAN, successful compilation, 258 passing tests, and MAIN_IMPORT=PASS. The first audit found a current-status block mismatch; after that was aligned, the second audit confirmed the status block matched but found one historical heading missing from TXT. This update adds that heading; a fresh final audit is still required.
- Snapshot artifact 17099641625 (run 50018150283, 651,975 bytes) was captured before the final synchronization and is not accepted as the post-sync source snapshot. The audit workflow is being updated to publish one clean source-only ZIP artifact after a successful full audit.
- Runtime source was not rewritten during this cleanup. No production certification is claimed; fresh market validation, historical QQQUSDT replay, signal-quality measurement, controlled Telegram/Bybit replay, and sustained 24/7 soak remain open release gates.

## HISTORICAL AUDIT STATUS — 17 DECEMBER 2026

Audited runtime/source baseline: bf061c12af0939d02f2bf53a83bf5711c8da9810. Subsequent commits contain documentation and CI-workflow maintenance only; Python runtime source, tests, trading logic and thresholds are unchanged from this audited baseline.
Codespaces Apply run 50024129698 and Finalize run 50024403331 completed successfully on the audited baseline. Full live Codespaces audit run 50024403302 completed successfully.
Live Codespaces HEAD and reference main HEAD both matched the audited baseline. Safe tracked-source comparison: MISSING 0, DIFFERENT 0; SOURCE_HASH_COMPARISON=PASS; TRACKED_WORKTREE=CLEAN. Twenty-four extra untracked/local runtime files were preserved, including SQLite databases, runtime state, market/news archives, logs, artifacts and Runner templates. They are local runtime data, not source discrepancies, and were not deleted.
Python compileall passed. Main-module import passed. Offline regression suite: 258 passed, 10 skipped, 14 subtests passed. Master trading specification Markdown/TXT alignment, numbered sections and current-status parity passed on the audited baseline.
Fresh source-only Codespaces snapshot artifact: run 50024403302, artifact 17101088232, 668,374 bytes, 59 tracked source files. Runtime data, databases, logs, artifacts, secrets and Runner internals were excluded from the artifact and preserved in the live workspace.
Runner maintenance completed successfully. No project caches, stale workspaces or old diagnostic logs needed removal during that run; zero bytes were removed.
A duplicate full-audit run 50024467960 was queued and is redundant; completed audit 50024403302 is authoritative for the audited baseline. Fresh live-market validation run 50024403397 was still in progress when this status was recorded; check its result separately.
NOT VERIFIED / RELEASE GATES: historical QQQUSDT loss replay against complete post-entry candles; out-of-sample predictive performance and TP1-before-SL statistics; controlled live Telegram/Bybit incident replay; successful fresh-market validation on the latest source; sustained 24/7 soak; and equivalence of Order Book legacy scoring to the user's reference implementation.
Offline tests and a clean source sync do not prove profitability or production reliability. No production certification or real-money trading approval is claimed. Do not start MAIN as a production trading service until the remaining release gates are completed.


## HISTORICAL CODESPACES AUDIT UPDATE — 17 DECEMBER 2026 (14:36 CET)

Latest repository main: `7fde37746566bb8cf6db816315a29a462b952991` (`docs: remove stale deployment notes and align audit references`). GitHub Apply run `50025840006` completed successfully on this exact SHA using self-hosted Runner `codespaces-696613`. Its logs confirm that 59 safe tracked project files were applied in place, live Codespaces Git HEAD was set to this SHA, core Python modules compiled, and the offline suite passed: 258 passed, 10 skipped, 14 subtests passed. The workflow did not start or stop MAIN. It preserved .git, secrets, Supabase/database data, project logs/artifacts, virtual environments, Runner installation and caches; no full-project backup was created. Only regenerable project caches were removed.

The automatic Finalize, Full Audit and Fresh Market Validation workflows for this SHA were SKIPPED because this Apply run did not invoke the Finalize workflow. Therefore, a fresh live-workspace file inventory/hash audit and latest-SHA market validation have not yet been completed by those workflows. Do not label the full Codespaces audit as PASS solely from Apply.

The previous fresh public Bybit validation run `50024403397` completed successfully on runtime baseline `bf061c12af0939d02f2bf53a83bf5711c8da9810`. That baseline's Python runtime and trading logic are unchanged in `7fde377`; the later commits are documentation/workflow maintenance. Report: 3 cycles, 12 symbols, 30 market reports, 4 directional candidates, 1 signal candidate and 1 final approved scenario; 29 no-trade/rejected, zero validation violations, 0 exchange orders, and 0 Telegram notifications (dry-run suppression). This is a smoke test of the pipeline, not evidence of signal profitability or live Telegram delivery.

RELEASE GATES STILL OPEN: fresh safe-file/hash audit against this exact SHA; historical QQQUSDT loss replay against complete post-entry candles; out-of-sample predictive performance and TP1-before-SL statistics; controlled Telegram delivery and incident replay; sustained 24/7 soak; and equivalence of Order Book legacy scoring to the user's reference implementation. Offline tests and a successful dry-run do not certify profitability or production reliability. No real-money production approval is claimed.


## 17. Pullback-aware limit-entry scenario — implemented in feature branch (17 Dec 2026)

This implementation supplements, but does not weaken, the existing confirmation, data-quality, structural-invalidation, risk, and final-approval gates. It is implemented in the existing MAIN pipeline; no parallel scanner or trade-decision engine.

### Direction and counter-move
HISTORICAL — superseded by the 19 Dec 2026 policy at the top of this document. Previous MTF rule: - The current authoritative direction gate is 5m primary direction + 15m same-side confirmation and 4-of-5 technical-family votes from either primary frame. 30m is optional context and can veto only with a strong independently evidenced opposing structural break; 1h/2h/4h are senior risk frames: an opposing majority (at least two available frames) hard-blocks unless the documented structural-reversal exception is confirmed. 1m never votes for trade direction. This 17 Dec addendum is historical and is superseded by the 18 Dec policy below.
- An opposite 1m movement may be classified as a *candidate corrective pullback* only when the primary and senior continuation structure remains valid and the 1m move has not produced a confirmed structural break against that scenario.
- The 1m counter-move is not automatically a veto, but it is also not automatically a pullback. If evidence is insufficient, keep the scenario internal and do not publish a limit-entry card.
- A confirmed opposing primary-frame CHoCH/BOS/MSS, the dedicated strong opposing 30m structural veto, or hard risk/data failure invalidates the continuation setup and its pending entry zone.

### LONG / SHORT mirrored workflow
- LONG continuation + short-term 1m sell-off: estimate a plausible pullback support/termination area and propose a LONG limit-entry zone below/near current price.
- SHORT continuation + short-term 1m rally: estimate a plausible pullback resistance/termination area and propose a SHORT limit-entry zone above/near current price.
- Use confirmed local swing/pivot structure, support/resistance, liquidity areas, Fibonacci retracement, VWAP/location, ATR/noise buffer, volume/impulse and higher-timeframe context. Do not invent a fixed percentage or ATR-only entry when structural evidence is absent.
- Provide a zone/range and a central reference price, not a guaranteed turning point. Preserve structural SL, cost-aware TP1/2/3 and existing net R/R requirements.

### Limit-order lifecycle and safety
- Telegram presents a directional scenario and estimated limit-entry zone; the user places the order manually in Bybit. Bybit may fill that user-created order when price reaches it.
- KRYPTOMAN does not connect to private exchange endpoints, place/cancel/modify orders, select size/leverage, or close positions.
- Every proposed zone must have a timestamp, scenario ID, invalidation condition and expiry. Re-evaluate the scenario while waiting; on structure break, direction change, stale data, expiry or replacement by a newer scenario, mark the old zone INVALIDATED/EXPIRED/SUPERSEDED and notify only through the existing approved operational event flow.
- Do not repeatedly resend the same waiting zone. Do not call a zone “confirmed fill”: without private account/order data, the bot only knows market price touched the zone, not whether Bybit filled the user's order.

### Required diagnostics and tests
- Record main direction, 1m counter direction, pullback classification, structural evidence, proposed zone/basis, current scenario lifecycle and invalidation/expiry reason.
- Test mirrored LONG and SHORT pullbacks; ordinary 1m counter-move; confirmed structural reversal; missing/stale candles; zone reached vs not reached; price gaps through zone; stale zone invalidation; no duplicate Telegram messages; and preservation of existing strict final signal gates.
- Do not increase signal count by relaxing the 5m/15m primary-direction agreement, 4-of-5 independent technical-family gate, risk, data freshness, structural Entry/SL/TP, fee/slippage, or net R/R rules. Senior 1h/2h/4h support is not mandatory; one opposing frame or a single senior CHoCH alone is not a veto; however, strong opposing direction + STRUCTURE + at least 4/5 opposing families on one senior frame, or an opposing majority (at least two available frames) hard-blocks unless the confirmed structural-reversal exception passes; see the authoritative 18 Dec 2026 MTF policy below.


### Pullback-zone calculation implementation detail
When a countertrend 1m move passes the conservative continuation classifier, the existing profitability/entry builder may add explicit 1m confirmed swing-low/pullback-low/support pivots for LONG or swing-high/pullback-high/resistance pivots for SHORT as entry candidates. The candidate must be on the correction side of current price and within a bounded distance (max 2.5 ATR or 0.10% of price). Prefer the closest valid candidate; preserve existing S/R and Fibonacci candidates and all structural SL/TP, fees, net R/R and freshness checks. If no explicit suitable pivot exists, do not synthesize a limit price.

## 18. HISTORICAL Telegram entry-zone lifecycle alerts — SUPERSEDED 18 Dec 2026 (not active)

- Current rule: one deduplicated Telegram reminder is allowed when price approaches or enters the Entry Zone of a fully approved scenario. It is informational, not entry confirmation. Forecast/prepared-zone cards and all other progress remain internal; final approved LONG/SHORT still requires full pullback confirmation and final validation.
- The scenario lifecycle persists the one-shot approach-notified state across restarts. It does not emit a new approach alert every scan. Existing scenario expiry, invalidation, supersession, and TP1-before-entry protections remain active.
- After the user manually confirms a position and supplies the actual fill, position monitoring sends TP1/TP2/TP3 notifications only after the target is armed by a fresh Last Price observed on its unhit side and a subsequent crossing. Each target is marked hit and alerted once. Price reaching a target does not prove that an exchange order or position was filled/closed.
- The bot has no private exchange order status, so it reports observed market-price milestones only. It never submits, cancels, modifies, or closes an exchange order.
- Tests must cover one-shot approach alerts with current price/zone details, mirrored pullback pivot retrieval, target arming/crossing, duplicate suppression, scenario invalidation/expiry, and manual-entry boundaries.


## 18 December 2026 — authoritative correction: remove the two-closed-5m entry wait

This correction supersedes older wording in this document that required mandatory 5m close-count wait (superseded; no timer; 5m direction + 15m confirmation) for final signal timing or entry confirmation.

- The unified MTF direction/quality gate evaluates available fresh MTF evidence immediately. There is NO temporal wait for one or two new closed 5m candles, consecutive 5m closes, or a fresh 5m timestamp. Primary 5m/15m directional agreement, 4-of-5 technical-family votes based on the primary pair, optional 30m strong-structure veto, primary structural conflict/CHoCH vetoes, data-quality checks, Entry/SL/TP geometry, cost checks, and Net R/R checks remain substantive gates.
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
- Primary 5m/15m directional agreement, 4-of-5 family votes based on that pair, optional 30m strong-structure veto, primary structure/conflict vetoes, data validation, pullback forecasting/zone, entry timing, risk, structural SL/TP, fees, and net R/R requirements remain. This correction removes waiting, not substantive signal-quality checks.
- Entry is scalp-timed from 1m pullback/retest and subsequent directional recovery evidence. The 1m frame still cannot independently set trade direction.
- This is not a promise of immediate Telegram alerts: all existing structural, risk, price-location and final approval gates still apply.
- Regression expectation: an otherwise fully aligned MTF scenario is not delayed for a new closed 5m candle; no temporal 5m observation count is required.

Source correction is committed to main.py and the existing regression test. Compile, offline tests, Codespaces synchronization and fresh public-market validation must be checked separately; no profitability or production reliability is implied.


## 18 DECEMBER 2026 — SCALPING MTF POLICY OVERRIDE (AUTHORITATIVE)

This policy supersedes earlier conflicting MTF/candle-count/senior-frame requirements in this file and in older audit notes:
- 5m supplies the primary scalp direction; 15m must confirm the same side. These are evidence frames, not a candle-close timer. The scan evaluates available fresh data immediately; no one/two closed-5m wait, count, hysteresis, or fresh-5m timestamp is required.
- 30m may be neutral; it blocks only on a strong, independently evidenced opposing structural break.
- 1h/2h/4h are senior risk frames: two or more opposing available frames hard-block unless the confirmed structural-reversal exception is satisfied. One opposing frame without strong opposing structure is context; a single senior frame with opposing direction, opposing STRUCTURE and at least 4/5 opposing technical families hard-blocks; missing/neutral frames are not votes.
- Keep the independent 4-of-5 technical-family quality rule, validated core data, structural Entry/SL/TP, fee/slippage-aware net reward/risk, and final approval consistency. Do not duplicate the requirement that Trend, Momentum, and Participation all individually confirm on BOTH primary frames as a second stacked gate.
- A clear opposing structure on both 5m and 15m or synchronized strong opposing primary impulse may veto. 1m is forecast/pullback/entry timing only; it cannot set direction alone.
- Telegram emits only approved LONG/SHORT trade cards. NO TRADE, weak, early, and developing candidates stay internal.

This is a policy correction, not a guarantee of signal frequency or profitability. Verify runtime tests, Codespaces synchronization, live public-market validation, and historical replay separately.


## 18 December 2026 — current scalping gate correction

- Primary scoring and family consensus are based on 5m and 15m only; 5m sets direction and 15m confirms.
HISTORICAL — superseded by the 19 Dec 2026 policy at the top of this document. Previous MTF rule: - 30m is optional context; only a strong opposing structural break can block. 1h/2h/4h cannot dilute primary family votes; however, two or more opposing available senior frames hard-block the candidate unless the confirmed structural-reversal exception is satisfied.
- No separate Trend/Momentum/Participation confirmation checklist is required on BOTH primary frames beyond the 4-of-5 family gate.
- No 5m close-count or temporal wait. 1m structural pullback forecast/retest/recovery controls entry timing only.


## 18 December 2026 — family-vote clarification

The 4-of-5 family rule counts a family with directional evidence on either primary 5m or 15m frame. The overall 5m and 15m directions still must agree; each individual family is not forced to duplicate its vote on both frames.

## 18 December 2026 — integrated 1m impulse forecast → entry zone → pullback → final signal

This is the current implementation target and supersedes older entry-timing descriptions:
- Keep the approved 5m direction + 15m confirmation and 4-of-5 technical-family gate in the existing MAIN pipeline. 1m never creates direction by itself.
- When a validated opposing 1m impulse is classified as a corrective pullback inside an approved MTF continuation, calculate a bounded structural impulse target and manual entry zone using existing market structure, support/resistance and Fibonacci confluence where available. Do not invent a target when the required structural pivots are missing.
- Record one deduplicated PREPARED ENTRY ZONE event internally for a fully approved MTF candidate with a validated opposing 1m impulse; it is not sent to Telegram and is preparation state, not a final trade card or instruction to enter with forecast impulse direction, target range, manual entry zone, invalidation and selected Fibonacci confluence/extension context. This is explicitly a forecast/preparation notice, not an approved trade card or instruction to enter.
- Persist forecast identity, state, pending approved signal and accuracy counters. Track zone approach/touch, then require a distinct later 1m exhaustion/rejection candle and a separate directional break candle before releasing the final approved LONG/SHORT card. Do not release the pending trade card merely because the zone was touched.
- Cancel/expire the forecast on structural invalidation, material target/invalidation revision, opposing impulse direction, stale/invalid 1m data or lifecycle expiry. A cancelled forecast cannot re-emit its old signal; state and dedupe survive restart.
- No fixed 5m candle-close count or wait. All final structural, MTF, freshness, costs, SL/TP and net R/R approval gates remain mandatory. Manual exchange execution only.
- Required regressions cover forecast math/Fibonacci, lifecycle stage progression, persisted state, prepared-zone internal state and Telegram suppression, final signal deferred/released, cancellation, duplicate scans and invalidation.


## HISTORICAL — SUPERSEDED 19 DECEMBER 2026: Telegram release rule — 18 December 2026

Telegram delivers only the final, fully approved LONG/SHORT trade card. The prepared entry zone, 1m impulse forecast, approach/touch, exhaustion/recovery progress, early/developing warnings, NO TRADE, weak setups, cancelled/updated/reversal and all other scanner lifecycle events remain internal; no PREPARED_ENTRY_ZONE or progress notice is sent to Telegram. MAIN stores the structural/Fibonacci zone and defers the final card until zone touch → distinct 1m exhaustion/rejection candle → later 1m directional break confirms entry timing. No 5m candle-close count, artificial timer, mandatory 30m/senior alignment or duplicate frame-by-frame family gate is allowed. Primary direction remains 5m structure + 15m confirmation with the 4-of-5 family gate; 30m and senior frames are risk context: one opposing frame without strong opposing structure is context; a single senior frame with opposing direction, opposing STRUCTURE and at least 4/5 opposing technical families hard-blocks, but an opposing majority (at least two available 1h/2h/4h frames) hard-blocks unless the confirmed structural-reversal exception passes, with only objectively strong structural conflict allowed to veto.

## CRITICAL LOSS PREVENTION UPDATE — 18 DECEMBER 2026

This amendment supersedes any earlier statement in this document that describes all 1h/2h/4h direction conflicts as context-only or says senior-timeframe direction can never veto a scalp.

**Implementation status:** merged into GitHub `main` and synchronized to `/workspaces/KRYPTOMAN`; the active runtime policy is described below.
- A candidate is hard-blocked when at least two of the available 1h, 2h and 4h frames oppose its direction. Simultaneous opposing 2h and 4h structure cannot be ignored as a decorative warning. A single opposing senior frame without strong opposing structure remains risk context; opposing direction plus opposing STRUCTURE and at least 4/5 opposing families on that frame hard-blocks.
- The narrow countertrend exception requires aligned 5m+15m market-structure family votes AND candidate-direction CHoCH on 30m and at least one of 1h/2h/4h. 1m movement, RSI/MACD/EMA agreement alone, funding or Long/Short Ratio cannot satisfy it.
- Telegram release is suppressed if the unified 5m scenario has no valid, direction-matched 1m counter-impulse forecast. Existing persisted forecast state is reused; missing forecast no longer falls through to direct signal delivery. The existing lifecycle must still confirm zone touch, exhaustion/rejection and a later directional break.
- The 1m worker never sends the final card: it only marks the pending scenario ready. The next unified 5m scan must revalidate current MTF direction, structural conflicts, scenario identity, fresh ticker status/age, Entry Zone geometry, SL/TP1 and whether price invalidated the setup, reached TP1 or moved too far beyond the zone. A failed check suppresses the card.
- Extreme directional crowding becomes a hard block when combined with at least two independent exhaustion risks: oscillator extension, weak volume participation, proximity to opposing structure, or opposing higher-timeframe context/CHoCH. Crowding alone is not an automatic veto.

The 1m timeframe remains entry timing only; 1d remains background context. No fixed 5m candle-close count is added. The bot remains manual-execution only.

**Verification status:** the source is merged to `main`, synchronized to Codespaces, and passed the latest full source-hash audit, compile/import, MD/TXT alignment, regression suites and one-cycle public Bybit dry run. Historical replay, out-of-sample performance, actual live Telegram/position lifecycle and 24/7 soak remain release gates. This does not claim profitability or eliminate market risk.


## ACTIVE CRITICAL LOSS PREVENTION POLICY — 18 DECEMBER 2026

The active senior-timeframe rule is a hard majority-conflict gate: at least two of the available 1h/2h/4h frames opposing the 5m+15m candidate block the scenario. One opposing senior frame without strong opposing structure is context, not an automatic veto; opposing direction plus opposing STRUCTURE and at least 4/5 opposing families on one senior frame is a hard block. A countertrend exception requires aligned 5m+15m STRUCTURE family votes and candidate-direction CHoCH on both 30m and at least one of 1h/2h/4h. 1m is entry timing only; 1d is background context.

Final Telegram release requires a fresh, direction-matched 1m counter-impulse forecast, a valid structural Entry Zone, the existing pullback/retest and later directional confirmation lifecycle, and a fresh final price check. Stale price, invalidated geometry, TP1 already reached, or price too far beyond the planned zone suppresses delivery. Crowding only becomes a hard block when combined with at least two independent exhaustion risks; funding and Long/Short Ratio never determine direction alone. The bot remains manual-execution only.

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
