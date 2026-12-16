# KRYPTOMAN AI — MASTER TRADING LOGIC & SYSTEM REQUIREMENTS

**Дата:** 16 декабря 2026 года  
**Адаптация:** KRYPTOMAN (отдельный бот и репозиторий)  
**Рынок:** Bybit USDT Perpetual  
**Режим:** 24/7  
**Внутренний выход решения:** LONG / SHORT / NO TRADE  
**Торговые карточки Telegram:** только LONG / SHORT; NO TRADE и неподтверждённые кандидаты остаются внутри системы, без сообщения пользователю.

Этот документ — единственный управляющий стандарт торговой логики. Все изменения кода, тестов и документации KRYPTOMAN должны соответствовать ему. При расхождении старые правила считаются отменёнными.

## 1. Главная цель
Непрерывно находить качественные внутридневные сценарии, отсеивать слабые и противоречивые условия, рассчитывать реалистичные Entry, Stop Loss и три Take Profit, учитывать торговые расходы, сопровождать только подтверждённые пользователем позиции и своевременно предупреждать о потере импульса/развороте. Качество важнее количества сигналов.

## 2. Динамический выбор инструментов
Каждый цикл выбирать до 10 наиболее пригодных контрактов Bybit USDT Perpetual. Рейтинг учитывает 24h turnover, ликвидность, spread, исполнимую глубину стакана, Open Interest, торговую активность и пригодность для внутридневной торговли. Список динамический; фиксированный список как fallback запрещён. Устаревшие тикеры, недостаточная ликвидность, отсутствие обязательной глубины или непригодная история свечей исключают инструмент.

## 3. Таймфреймы
Использовать 1m, 5m, 15m, 30m, 1h, 2h, 4h и 1d.  
- 1m — только точность входа и внутренний защитный фильтр; не голосует за направление и не отправляет ранние предупреждения в Telegram.
- 5m — основной таймфрейм входа.
- 15m — подтверждение импульса.
- 30m — подтверждение структуры.
- 1h — внутридневное направление.
- 2h — дополнительный контекст и структурный veto.
- 4h — старшая структура и альтернативная поддержка направления.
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

**Состояние participation diagnostics:** если данные объёма/направления свечи или агрессивного trade-flow доступны и корректны, но не подтверждают сторону, в MTF-диагностике кадра семейство фиксируется как `NEUTRAL`. Это не голос и не подтверждение LONG/SHORT; обязательная проверка 5m/15m по-прежнему отклоняет сценарий, если участие не подтверждает одну сторону на обоих таймфреймах. Если оба источника participation отсутствуют или некорректны, семейство остаётся отсутствующим, а кандидат отклоняется как имеющий неполные/некорректные данные. Отсутствующие данные никогда не считаются нейтральным подтверждением или направленным голосом.

**Согласованность предупреждений:** сообщения предварительного анализа отдельного таймфрейма (WATCH/NO TRADE, DEVELOPING 1/2) сохраняются в `preliminary_warnings` и не должны противоречить подтверждённому объединённому MTF-решению в итоговом `warnings`. Фактические предупреждения о слабом объёме, источниках данных и старшем контексте сохраняются.

## 5. Обязательные условия сигнала
Все условия обязательны; иначе NO TRADE:
1. Не менее 4 из 5 семейств подтверждают одно направление.
2. Каждое засчитанное семейство имеет согласованное подтверждение минимум на двух внутридневных таймфреймах.
3. Направление 5m, 15m и 30m согласовано.
4. Не менее двух из доступных 1h/2h/4h поддерживают направление; среди них обязательно 1h или 4h. Если два старших таймфрейма направлены против кандидата, сигнал блокируется.
5. Две последовательные разные, непрерывные, закрытые свечи 5m подтверждают направление.
6. Нет критических структурных противоречий.
7. Есть обоснованная зона входа и отдельное подтверждение входа.
8. Рассчитаны структурный SL и все три структурные цели TP.
9. Чистая прибыльность положительна; Net R/R до TP2 не ниже 1.50 после расходов.
10. На ОБОИХ закрытых таймфреймах 5m и 15m семейства Trend, Momentum и Participation подтверждают одну и ту же сторону. Нейтральное/отсутствующее подтверждение хотя бы одного из этих семейств на любом основном таймфрейме означает NO TRADE.
11. Отсутствующие, невалидные или устаревшие обязательные данные исключаются и не считаются нейтральным подтверждением. Неполное обязательное покрытие блокирует сигнал.

**CHoCH veto:** противоположный CHoCH на любом из 30m, 1h, 2h или 4h блокирует новый сценарий. Противоположный CHoCH одновременно на 5m и 15m также блокирует. CHoCH на 1m/1d — только контекст.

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
Проверять исходники, тесты и документы вместе: compile, полный offline regression suite, строгие MTF/CHoCH/две закрытые 5m свечи, геометрию Entry/SL/TP и расходы, одна активная позиция на символ и подавление повторных LONG/SHORT сигналов, сохранение состояния, Telegram callbacks, live Telegram, Supabase schema/connection, историческое качество сигналов и длительный 24/7 soak test. Успех unit/offline тестов сам по себе не означает production-ready. Не объявлять готовность до завершения live-проверок.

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
- The existing 4/5 family consensus, primary timeframe confirmations, two closed 5m observations, structural Entry/SL/TP requirements and Net R/R floor are unchanged. No filter was loosened.
- Regression tests cover preliminary-vs-unified diagnostics and contradictory final/scenario approval flags.


## 16 December 2026 — participation diagnostics and current regression

- Valid but non-directional volume/trade-flow evidence is recorded as `participation: NEUTRAL`; it adds no directional vote and cannot satisfy the mandatory 5m/15m participation confirmation.
- Genuinely missing or invalid participation inputs remain missing and fail closed. Neutral evidence is never synthesized from absent data.
- The final 5m/15m impulse gate is evaluated on unified `MAIN_AGGREGATED` reports; preliminary per-timeframe reports cannot substitute for unified evidence.
- The final approval guard keeps signal approval, validation status and nested scenario approval consistent. A rejected quality gate cannot leave an approved scenario.
- PR #23 merged to `main` at `7ed7c533970ca01ef604dea450faa18407215570`. GitHub regression run 49876190354 passed compilation, undefined-name checks and 263 tests (10 optional skips).
- Codespaces application of this merge is pending run 49876324319. Do not claim workspace synchronization until its backup, manifest, compile and test results are inspected.
- Historical QQQUSDT replay, predictive performance, live event replay and sustained 24/7 operation remain unverified. Production certification remains withheld.


## 16 December 2026 — current repository and validation status

- Canonical `main`: `cf5253a8160d206fbd8e3a2ce6024116af879e88` (PR #23 logic fix and PR #26 documentation alignment merged).
- Participation diagnostics: valid weak/non-directional evidence is NEUTRAL and adds no vote; missing/invalid inputs remain missing and fail closed. NEUTRAL cannot satisfy the mandatory 5m/15m same-side confirmation.
- The latest source commit `daca42f88514da8739438befd16dc626660d481d` improves three-cycle validation reporting and requires three distinct closed 5m candle timestamps; it does not loosen trading gates.
- Regression for the PR #23 source passed compilation, undefined-name checks and 263 tests (10 optional skips). PR #26 documentation regression passed.
- Codespaces apply run 49876962362 is queued. Live workspace synchronization, MD/TXT comparison, full file inventory and final Codespace test results are not yet verified.
- Historical QQQUSDT replay, predictive performance, live Telegram/Bybit incident replay and 24/7 soak remain unverified. Production certification remains withheld.


## Fresh Bybit dry-run validation — 16 December 2026

Run 49874298976 completed with a validation failure in the report checker: it flagged repeated symbols across separate scan cycles as duplicate unified reports, and the overall candidate summary did not reconcile with per-cycle counts. It captured 30 reports across three cycles; zero signals were approved, and no Telegram notification or exchange order was sent. The source correction in commit `daca42f88514da8739438befd16dc626660d481d` fixes per-cycle accounting and requires distinct closed 5m candle timestamps. Revalidation run 49876774398 is queued; do not mark the three-cycle live validation PASS until its artifact and result are reviewed.


## 16 December 2026 — current MTF warning and validation reporting policy

- Timeframe-local preliminary warnings are preserved in `preliminary_warnings`; they must not contradict a confirmed unified MTF decision in the final `warnings` field. Genuine warnings about weak volume, source quality and senior timeframe context remain.
- Numeric configured timeframe values are normalized to the report labels before coverage validation. This prevents a false missing-timeframe report when values such as 5 and 60 are represented as 5m and 1h.
- Current canonical main is `4696fde34947c1a0f5838ebfab0247840b4f55b4`. PR #28 (warning scope), PR #29 (timeframe coverage normalization) and PR #30 (Codespaces apply triggers for runtime-source changes) are merged.
- Latest main regression 49878242427 passed; fresh three-cycle validation 49878242401 is queued. The earlier run 49874298976 failed its report checker due cross-cycle duplicate counting and inconsistent aggregate candidate totals; zero signals were approved and no Telegram messages or orders were sent.
- Codespaces apply is still queued for prior commit 7da1d38. The active workspace must be verified against current main before synchronization can be claimed.


## 16 DECEMBER 2026 — CURRENT VERIFICATION STATUS (AUTHORITATIVE UPDATE)

Repository documentation/workflow baseline: 9f6d10eac82438ab53cb99332ac76fd8c07c029e. Runtime source used in the latest live Codespaces validation: 4696fde34947c1a0f5838ebfab0247840b4f55b4. The difference is documentation/workflow-only; no runtime trading code changed between these revisions.

- Main regression run 49878242427: compilation and undefined-name checks passed; 266 tests passed, 10 skipped.
- Self-hosted fresh Bybit validation run 49876774398: PASS for pipeline invariants. Codespaces synchronized to runtime commit 4696fde; 3 cycles × 10 symbols = 30 unified reports; 3 distinct closed 5m candle timestamps; 6 directional candidate observations; 2 final approvals (SOXLUSDT LONG and SOXSUSDT SHORT); 28 rejected/NO TRADE; zero reported violations. Telegram delivery and exchange orders were disabled. This validates pipeline operation on that sample, not profitability or future signal accuracy.
- Hosted dry run 49878450737 failed before symbol analysis because the public Bybit dynamic-universe request returned HTTP 403. It produced zero unified reports. This is an external-access failure, not a trading-logic pass/fail. A fixed-symbol fallback remains prohibited.
- Codespaces apply run 49879202838 is queued for documentation/workflow baseline 9f6d10e. The earlier snapshot run 49876269607 copied 49 safe files, but its manifest records old applied source 080d5565e9435614287e40bcd62e868d9417025e. The snapshot branch is not authoritative and must not be merged over main.
- Runtime source was synchronized to 4696fde during run 49876774398. Latest documentation/Git HEAD synchronization, live file-hash comparison, full MD/TXT audit, apply manifest and final Git status remain pending the current apply and full-audit workflows.
- Repository inventory: 55 tracked files, including 9 Markdown documents and 1 master-spec TXT. The master Markdown and TXT copies have matching numbered sections and required trading concepts; the full Codespaces audit will enforce this parity.
- Preserve runtime databases, logs, ignored files, credentials, Runner internals, user-created files and backups. Remove only generated caches or individually confirmed obsolete artifacts; do not delete unknown files.
- Historical QQQUSDT replay, out-of-sample predictive performance, live Telegram/Bybit incident replay and 24/7 soak remain NOT VERIFIED. Production certification remains withheld.

Older dated deployment and validation notes above are historical records. This is the latest authoritative status block until superseded by a newer dated update.


## Latest main, validation and deployment status — 16 December 2026

Repository baseline reviewed before this audit PR: `e936f153f28b784f3a2c2bcc18666c7188aa485c`.

- PR #38 and PR #41 are merged. They filter preliminary-only warning notices from both MTF evidence sources for confirmed unified decisions, while preserving the original diagnostics in the preliminary audit record. These are warning/reporting changes; no directional thresholds or signal-quality gates were loosened.
- Current-main regression run `49882198197`: PASS — compilation and undefined-name checks passed; 267 tests passed, 10 skipped.
- The successful self-hosted Bybit dry run `49876774398` ran against runtime revision `4696fde34947c1a0f5838ebfab0247840b4f55b4`: 3 cycles × 10 instruments = 30 reports, 3 distinct closed 5m timestamps, 6 directional candidate observations, 2 final dry-run approvals (SOXLUSDT LONG and SOXSUSDT SHORT), 28 rejected/NO TRADE and 0 invariant violations. Telegram delivery and exchange orders were disabled. This is a pipeline sample, not proof of profitability.
- Current Codespaces apply run `49882198270` is queued for baseline `e936f153...`. The current workspace has not yet been verified against this revision. Earlier run `49881683436` is queued for a prior main event; its actual validated revision must be read from its job log, not inferred from the event SHA.
- Hosted Bybit validation `49882198035` is still in progress at this status snapshot. Earlier hosted run `49878450737` failed before symbol analysis with HTTP 403; this is an external access failure, not a strategy result.
- This audit PR adds: exact-trigger-commit apply checkout, backup-first alignment of Codespaces Git HEAD/index without deleting untracked files, a guard against stale source snapshots, exact source-hash/HEAD checks, and MD/TXT section-title parity checks. The Bybit validation workflow is moved to an isolated worktree at the exact triggering commit so it no longer resets or overwrites the user's active Codespaces workspace. After this PR merges, its own apply/finalization/full-audit chain must complete before synchronization is declared.
- The supplied `1 (8).txt` confirms QQQUSDT SHORT was approved and delivered, with Entry 631.33, SL 631.90, TP1 628.82, TP2 626.97, TP3 624.57 and reported R/R 1.6024. The approval carried a bullish-against-SHORT long/short ratio warning (1.58398) and a weak-volume warning; the log later records SL_HIT at Mark 632.51. The complete user-fill/post-entry chronology is not established, so this single loss does not justify silently changing the derivatives threshold. Full replay remains open.
- Historical QQQUSDT causal replay, out-of-sample predictive performance, live Telegram delivery retest and 24/7 soak remain NOT VERIFIED. Production certification remains withheld.
- Preserve databases, logs, news archive, user TXT files, credentials, Runner internals, unknown/untracked files and backups. Only generated caches and individually confirmed obsolete artifacts may be removed after backup and identity checks.

