# CURRENT VERIFIED BASELINE — 17 DECEMBER 2026

- Repository: `LucketMan/KRYPTOMAN`; active branch: `feat/1m-impulse-forecast-entry`.
- Verified baseline before this documentation-only refresh: `32dbd77b1cd5ce419c05f0163e8376e236fa743c`.
- Codespaces sync/audit run `50115691571`: SUCCESS; live Codespaces branch and HEAD matched this commit exactly.
- Codespaces audit: 66 tracked files, missing 0, different 0; 13 tracked MD/TXT documents inventoried. Existing untracked runtime files, `1.txt`, `artifacts/`, logs, SQLite/state files, Runner files and secrets were preserved.
- Live Codespaces checks: Python 3.14.2; compileall PASS; pytest 308 passed, 10 skipped, 14 subtests passed; master MD/TXT section/anchor audit PASS; `import main` PASS; tracked worktree clean.
- GitHub Actions on this baseline: focused regression run ID `50115702131` SUCCESS; position-risk regression run ID `50115702024` SUCCESS.
- `main` remains unchanged at `f516c9c62ead8dae5ba22257a661780a06594075`. PR #54 is OPEN, DRAFT and UNMERGED.
- Remaining release gates: out-of-sample predictive-quality evaluation, controlled Telegram delivery, fresh read-only Supabase verification, Order Book legacy-score equivalence review and sustained 24/7 soak. Passing tests and synchronization do not prove profitability or production readiness.
- No automatic exchange orders, wallet access, automatic sizing/leverage, or automatic position closing.
- Normative rule: `MASTER_TRADING_SPEC.md` and `MASTER_TRADING_SPEC.txt` are the sole controlling trading specification. Other documents may describe implementation, operations, tests or historical evidence, but must not add, weaken or contradict trading requirements. Older dated status snapshots below are historical and superseded.
- This is the verified baseline immediately before this documentation-only refresh. The new documentation commit must be re-synchronized and re-audited before its own HEAD is called verified.

---


# HISTORICAL REPOSITORY / CODESPACES STATUS — 17 DECEMBER 2026

> This is the authoritative status snapshot for this branch. Older dated status notes below are historical records and are superseded where they conflict with this snapshot.

- Repository: `LucketMan/KRYPTOMAN`; branch: `feat/1m-impulse-forecast-entry`; current HEAD: `3cdfb4c25c29b1507807fb55837b621200475ed5`.
- Codespaces self-hosted sync/audit run #233 (`50115136516`) completed SUCCESS on this exact HEAD. Its steps passed: exact feature checkout, safe fast-forward of `/workspaces/KRYPTOMAN`, Python compilation, tracked-file hash/inventory audit, full regression plus master MD/TXT audit, safe cache/runner maintenance, and final exact-HEAD/artifact-preservation verification.
- Codespaces audit compared 66 tracked files; the workflow's hash/inventory step completed successfully. Existing user artifacts and runtime data are preserved; no project files were deleted as part of this status update.
- GitHub Actions focused regression run #272 (`50115147899`) and Position Risk and Reversal run #331 (`50115147712`) both completed SUCCESS on this exact HEAD.
- `main` remains unchanged at `f516c9c62ead8dae5ba22257a661780a06594075`. PR #54 remains OPEN, DRAFT and UNMERGED.
- Release gates still open: historical/out-of-sample predictive performance, controlled live Telegram delivery, fresh read-only Supabase connectivity, legacy Order Book score-equivalence review, and sustained 24/7 soak. Green CI and source synchronization do not establish profitability or production readiness.
- No exchange order execution, wallet access, automatic position sizing, leverage selection, or automatic position closing is permitted.

---

## ИСТОРИЧЕСКИЙ СТАТУС — 17 ДЕКАБРЯ 2026

- Репозиторий: LucketMan/KRYPTOMAN. Рабочая ветка: feat/1m-impulse-forecast-entry. PR #54 остаётся Draft и НЕ объединён. main не изменён: f516c9c62ead8dae5ba22257a661780a06594075.
- Последний проверенный runtime/source HEAD: 93d236cb9f586e4c614e1308e53447da6d8183e4. После него были только документационные коммиты; торговый Python-код не менялся.
- GitHub Actions на проверенном HEAD 288486f2: focused regression run #270 — 308 passed, 10 skipped, 14 subtests passed; Position Risk and Reversal run #329 — 272 tests passed, 10 skipped. Python compile и Ruff undefined-name checks прошли; DECISIONS self-tests прошли.
- Последний завершённый live Codespaces audit: sync run #231 (ID 50114456299) на HEAD 288486f211983cea1401a2713f56003cc8864cb5 — SUCCESS. 66 tracked files: MISSING 0, DIFFERENT 0; compileall, import main, полный pytest 308 passed / 10 skipped / 14 subtests и MD/TXT section-anchor audit прошли. Существующие 1.txt, artifacts/, логи, runtime state, SQLite, secrets и Runner-файлы сохранены.
- MASTER_TRADING_SPEC.txt приведён к содержанию MASTER_TRADING_SPEC.md в plain-text формате; нумерация разделов сохранена как РАЗДЕЛ. Явно зафиксировано, что лимитный ордер вручную выставляет только пользователь, а агент не создаёт, не изменяет и не отменяет биржевые ордера.
- Этот статусный блок фиксирует проверку на HEAD 288486f2. Настоящее документационное обновление само создаёт новый commit и запускает повторную синхронизацию; результат проверки нового SHA в этом блоке заранее не заявляется.
- Оставшиеся release gates: исторический QQQUSDT replay; out-of-sample оценка точности импульсов/зон и TP1-before-SL; контролируемая проверка Telegram delivery; read-only проверка Supabase; сверка Order Book legacy scoring с эталоном; длительный soak test 24/7.
- Offline tests и синхронизация не доказывают прибыльность, реальную доставку Telegram или production reliability. Не заявлять production-ready и не использовать для реальных торговых решений до закрытия release gates. Автоматическое исполнение ордеров запрещено.

# KRYPTOMAN AI — MASTER TRADING LOGIC & SYSTEM REQUIREMENTS

**Дата:** 17 декабря 2026 года  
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
- 1m — отдельный прогноз краткосрочного импульса, его структурной цели/зоны и invalidation с последующим подтверждением отката; он не голосует в пяти MTF-семействах за основное направление. При поддержке старшей структуры 1m-прогноз заранее готовит противоположную зону входа и отправляет только статусные сообщения PREPARED ENTRY ZONE / ENTRY ZONE APPROACHING / CANCELLED.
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

**Состояние participation diagnostics:** направленный голос PARTICIPATION допускается только по свежему, валидированному Bybit aggressor trade flow (trade prints и delta). Направление свечи, OHLCV volume и relative volume остаются контекстом и никогда не заменяют реальный поток сделок. Если поток свежий и валидный, но delta нейтральна, семейство фиксируется как `NEUTRAL` без голоса. Если поток отсутствует, устарел или содержит недостаточно сделок, направленного голоса нет; свечной объём не используется как fallback. Обязательная проверка 5m/15m отклоняет сценарий, если Participation не подтверждает одну сторону на обоих таймфреймах. Отсутствующие/невалидные данные не считаются подтверждением.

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

**CHoCH veto:** противоположный CHoCH на любом из 30m, 1h, 2h или 4h блокирует новый сценарий. Противоположный CHoCH одновременно на 5m и 15m также блокирует. На 1m CHoCH используется внутри отдельного импульсного прогноза/подтверждения отката, но не добавляет голос и не создаёт самостоятельный MTF veto; 1d остаётся только контекстом.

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

Защита от ложного немедленного разворота: после фактического входа мониторинг ждёт полностью сформированные 5m и 15m свечи, которые НАЧАЛИ формироваться после фактического входа. Свеча, начавшаяся до входа и закрывшаяся сразу после него, не считается post-entry подтверждением. До этого старые рыночные признаки не считаются разворотом открытой позиции. EARLY и DEVELOPING могут существовать только как внутренние стадии диагностики и локального аудита — они никогда не отправляются пользователю и не являются рекомендацией закрыть сделку. Telegram-предупреждение разрешено только при полном противоположном MTF-консенсусе со статусом OPPOSITE_CONFIRMED, после новых закрытых post-entry 5m/15m свечей. Отдельное ENTRY_QUALITY_WARNING разрешено, если фактическая цена исполнения пользователя отличается от плановой геометрии; оно не является предупреждением о развороте и не закрывает позицию. MARKET_UNCLEAR, одиночная противоположная свеча, один индикатор или отмена ранее развивавшихся признаков не являются основанием для exit-предупреждения. В post-entry мониторинге разворота 1m используется только как дополнительный тайминг/контекст и сам по себе не запускает exit warning; это не ограничивает отдельный pre-entry impulse-forecast lifecycle из раздела 19. Переходы внутреннего состояния допускаются только при новом закрытом snapshot 5m или 15m; обновление одного 1m не может продвинуть или сбросить состояние.

До открытия позиции 1m не голосует за основное направление и не создаёт самостоятельный LONG/SHORT. Вместо этого он прогнозирует краткосрочный импульс по закрытой 1m-структуре, движению цены, свечам, объёму, локальной ликвидности, VWAP/ATR и доступному микроструктурному контексту. Если прогнозируемый импульс направлен против подтверждённого 5m/15m/30m + старшего контекста, MAIN заранее рассчитывает структурную цель, диапазон завершения и уровень invalidation, затем отправляет PREPARED ENTRY ZONE. При приближении отправляется одноразовый ENTRY ZONE APPROACHING. Касание зоны переводит сценарий в ожидание отката, но не подтверждает вход. Финальный LONG/SHORT разрешён только после последующей закрытой 1m-свечи с подтверждённым откатом и повторного прохождения всех действующих MTF, 4/5, Participation, structure, financial и risk gates. Если старшая структура конфликтует, импульс меняет направление, invalidation пробит, данные устарели или сценарий истёк, зона отменяется. Сырые EARLY WARNING / DEVELOPING REVERSAL остаются внутренними и не отправляются. Это состояние до входа не меняет отдельные правила post-entry мониторинга: разворот открытой позиции по-прежнему требует новых закрытых 5m/15m свечей.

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


## CURRENT AUDIT STATUS — 16 DECEMBER 2026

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

## CURRENT AUDIT STATUS — 17 DECEMBER 2026

Canonical GitHub main commit: faa6e450cc7d54b6f81d872f55ff30bebd229bb6.
Codespaces finalization run 50009253567 completed successfully: the live workspace was fast-forwarded to current main, its HEAD matched the repository, and the tracked working tree was clean. The run preserved the untracked artifacts/ directory and backups, removed only confirmed obsolete workflow copies and the legacy KRYPTONITE archive, and did not start or stop KRYPTOMAN.
Post-sync compileall and offline regression suite passed: 257 passed, 10 skipped, 14 subtests. Read-only Telegram identity/private-destination and Supabase connection/schema/read-permission preflights passed without sending a Telegram message or modifying database data.
The full live audit run 50009342516 is still QUEUED. Fresh Codespaces snapshot runs 50009595335 and 50010255406 are also QUEUED; no new artifact has yet been produced after the latest synchronization.
Last available snapshot: run 49876269607, artifact 17036288057, captured 16 December 2026. Its source compiles and its offline unittest suite passes: 262 passed, 10 skipped. Comparing the snapshot's 42 shared tracked source/test/document files against current main gives 28 exact Git-blob matches and 14 differences, with no missing shared paths. This proves that artifact is older than current main and must not be used as the current live-workspace hash audit.
The old snapshot contains separate operator logs 1.txt and один.txt. Both were preserved; neither is source code or a proven disposable duplicate. No credential, runner, service, database, backup or user-log files were deleted during this audit.
Master trading spec Markdown/TXT copies carry the same policy and current-status text; TXT numbered sections use explicit РАЗДЕЛ/ПОДРАЗДЕЛ labels for the audit validator. No filter was loosened and no trading thresholds were changed as a result of offline tests.
Still NOT VERIFIED: full current Codespaces safe-file inventory/hash parity from a fresh artifact, historical QQQUSDT loss replay, predictive signal-quality and TP1-before-SL statistics, controlled live Telegram/Bybit incident replay, fresh market validation (the hosted attempt failed before analysis with Bybit HTTP 403), 24/7 soak, and legacy Order Book score equivalence.
No real-money execution or production certification is approved. Do not start MAIN until remaining release gates are complete.


## CURRENT AUDIT STATUS — 17 DECEMBER 2026 (LIVE UPDATE)

- Canonical GitHub `main` is commit `383c6d6d4e3f70d96dc1942fda93f7c35145b343`. The diff from its immediate audited parent `239af35672120bcc5c02f63a6907e1fbe4281c5a` is workflow-only; no trading/runtime source, tests, or trading thresholds changed in that commit.
- Full Codespaces audit run `50011428980` and Codespaces apply/sync run `50011488318` are queued. Latest snapshot run `50012558374` is also queued on the self-hosted Linux x64 runner; GitHub has not assigned a runner (runner ID 0, no runner name/steps). Therefore there is no fresh snapshot artifact and current Codespaces-to-main exact file/hash parity is NOT VERIFIED.
- The prior completed audit `50011310186` was on parent commit `239af356`: it reported safe source hashes MISSING 0 / DIFFERENT 0, clean tracked worktree, compile/import pass, and 257 passed / 10 skipped / 14 subtests. It is not a new verification of commit `383c6d6` or the current live workspace.
- Master spec Markdown and TXT are present and contain matching controlling trading rules; both include older status history. This entry supersedes earlier workspace/snapshot status claims for 17 December. Do not treat queued jobs as completed, and do not claim the Codespace has been changed by this chat until an apply run or fresh artifact proves it.
- Current release gates remain open: fresh workspace inventory/hash parity, fresh post-sync tests, historical QQQUSDT loss replay, measured signal quality and TP1-before-SL statistics, controlled live Telegram/Bybit incident replay, successful fresh market validation, sustained 24/7 soak, and Order Book legacy-score equivalence. No production certification; do not start MAIN for real-money decisions.


## Repository revision clarification — 17 December 2026

The trading/runtime source baseline audited here is commit 383c6d6d4e3f70d96dc1942fda93f7c35145b343. The subsequent audit-status documentation commits change documentation only; they do not alter Python runtime code, tests, trading logic or thresholds. GitHub main now contains those documentation updates. The self-hosted Codespaces audit/apply/snapshot jobs remain queued and the live workspace is not yet verified against the updated repository.

## CURRENT AUDIT UPDATE — 17 DECEMBER 2026 (FRESH CODESPACE CAPTURE + FIXES)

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

## CURRENT AUDIT STATUS — 17 DECEMBER 2026

- Canonical source is GitHub main. The synchronized source commit is 3ed81ce45548203a22db95a437d10464b5e9c68c.
- Codespaces apply run 50018786346 completed successfully: 54 source files applied, live Git HEAD synchronized to 3ed81ce45548203a22db95a437d10464b5e9c68c, Python compilation passed, and offline tests passed (258 passed, 10 skipped, 14 subtests).
- Codespaces finalization run 50019670823 completed successfully. It removed generated backup copies KRYPTOMAN_BACKUP_before_sync_50014505995, KRYPTOMAN_BACKUP_before_sync_50015963137, and KRYPTOMAN_BACKUP_before_git_finalize_50018150226 (175,678,673 bytes). Active source, .git, secrets, databases, logs, and Runner internals were preserved.
- Full audit runs 50020893438 and 50021922799 confirmed exact Git HEAD parity, MISSING 0, DIFFERENT 0, SOURCE_HASH_COMPARISON=PASS, TRACKED_WORKTREE=CLEAN, successful compilation, 258 passing tests, and MAIN_IMPORT=PASS. The first audit found a current-status block mismatch; after that was aligned, the second audit confirmed the status block matched but found one historical heading missing from TXT. This update adds that heading; a fresh final audit is still required.
- Snapshot artifact 17099641625 (run 50018150283, 651,975 bytes) was captured before the final synchronization and is not accepted as the post-sync source snapshot. The audit workflow is being updated to publish one clean source-only ZIP artifact after a successful full audit.
- Runtime source was not rewritten during this cleanup. No production certification is claimed; fresh market validation, historical QQQUSDT replay, signal-quality measurement, controlled Telegram/Bybit replay, and sustained 24/7 soak remain open release gates.

## CURRENT AUDIT STATUS — 17 DECEMBER 2026

Historical audited runtime/source baseline: bf061c12af0939d02f2bf53a83bf5711c8da9810. Subsequent commits contain documentation and CI-workflow maintenance only; Python runtime source, tests, trading logic and thresholds are unchanged from this audited baseline.
Codespaces Apply run 50024129698 and Finalize run 50024403331 completed successfully on the audited baseline. Full live Codespaces audit run 50024403302 completed successfully.
Live Codespaces HEAD and reference main HEAD both matched the audited baseline. Safe tracked-source comparison: MISSING 0, DIFFERENT 0; SOURCE_HASH_COMPARISON=PASS; TRACKED_WORKTREE=CLEAN. Twenty-four extra untracked/local runtime files were preserved, including SQLite databases, runtime state, market/news archives, logs, artifacts and Runner templates. They are local runtime data, not source discrepancies, and were not deleted.
Python compileall passed. Main-module import passed. Offline regression suite: 258 passed, 10 skipped, 14 subtests passed. Master trading specification Markdown/TXT alignment, numbered sections and current-status parity passed on the audited baseline.
Fresh source-only Codespaces snapshot artifact: run 50024403302, artifact 17101088232, 668,374 bytes, 59 tracked source files. Runtime data, databases, logs, artifacts, secrets and Runner internals were excluded from the artifact and preserved in the live workspace.
Runner maintenance completed successfully. No project caches, stale workspaces or old diagnostic logs needed removal during that run; zero bytes were removed.
A duplicate full-audit run 50024467960 was queued and is redundant; completed audit 50024403302 is authoritative for the audited baseline. Fresh live-market validation run 50024403397 was still in progress when this status was recorded; check its result separately.
NOT VERIFIED / RELEASE GATES: historical QQQUSDT loss replay against complete post-entry candles; out-of-sample predictive performance and TP1-before-SL statistics; controlled live Telegram/Bybit incident replay; successful fresh-market validation on the latest source; sustained 24/7 soak; and equivalence of Order Book legacy scoring to the user's reference implementation.
Offline tests and a clean source sync do not prove profitability or production reliability. No production certification or real-money trading approval is claimed. Do not start MAIN as a production trading service until the remaining release gates are completed.


## HISTORICAL CODESPACES AUDIT SNAPSHOT — 17 DECEMBER 2026 (14:36 CET)

Repository main at the time of that historical snapshot: `7fde37746566bb8cf6db816315a29a462b952991` (`docs: remove stale deployment notes and align audit references`). GitHub Apply run `50025840006` completed successfully on this exact SHA using self-hosted Runner `codespaces-696613`. Its logs confirm that 59 safe tracked project files were applied in place, live Codespaces Git HEAD was set to this SHA, core Python modules compiled, and the offline suite passed: 258 passed, 10 skipped, 14 subtests passed. The workflow did not start or stop MAIN. It preserved .git, secrets, Supabase/database data, project logs/artifacts, virtual environments, Runner installation and caches; no full-project backup was created. Only regenerable project caches were removed.

The automatic Finalize, Full Audit and Fresh Market Validation workflows for this SHA were SKIPPED because this Apply run did not invoke the Finalize workflow. Therefore, a fresh live-workspace file inventory/hash audit and latest-SHA market validation have not yet been completed by those workflows. Do not label the full Codespaces audit as PASS solely from Apply.

The previous fresh public Bybit validation run `50024403397` completed successfully on runtime baseline `bf061c12af0939d02f2bf53a83bf5711c8da9810`. That baseline's Python runtime and trading logic are unchanged in `7fde377`; the later commits are documentation/workflow maintenance. Report: 3 cycles, 12 symbols, 30 market reports, 4 directional candidates, 1 signal candidate and 1 final approved scenario; 29 no-trade/rejected, zero validation violations, 0 exchange orders, and 0 Telegram notifications (dry-run suppression). This is a smoke test of the pipeline, not evidence of signal profitability or live Telegram delivery.

RELEASE GATES STILL OPEN: fresh safe-file/hash audit against this exact SHA; historical QQQUSDT loss replay against complete post-entry candles; out-of-sample predictive performance and TP1-before-SL statistics; controlled Telegram delivery and incident replay; sustained 24/7 soak; and equivalence of Order Book legacy scoring to the user's reference implementation. Offline tests and a successful dry-run do not certify profitability or production reliability. No real-money production approval is claimed.


## 17. Pullback-aware limit-entry scenario — implemented in feature branch (17 Dec 2026)

This implementation supplements, but does not weaken, the existing confirmation, data-quality, structural-invalidation, risk, and final-approval gates. It is implemented in the existing MAIN pipeline; no parallel scanner or trade-decision engine.

### Direction and counter-move
- The qualified 5m/15m/30m and senior-frame consensus establishes the continuation side; 1m never votes for the trade direction.
- An opposite 1m movement may be classified as a *candidate corrective pullback* only when the primary and senior continuation structure remains valid and the 1m move has not produced a confirmed structural break against that scenario.
- The 1m counter-move is not automatically a veto, but it is also not automatically a pullback. If evidence is insufficient, keep the scenario internal and do not publish a limit-entry card.
- A confirmed opposing CHoCH/BOS/MSS, loss of senior support, or hard risk/data failure invalidates the continuation setup and its pending entry zone.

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
- Do not increase signal count by relaxing 5m/15m participation, family consensus, senior support, risk, data freshness or structural target rules.


### Pullback-zone calculation implementation detail
When a countertrend 1m move passes the conservative continuation classifier, the existing profitability/entry builder may add explicit 1m confirmed swing-low/pullback-low/support pivots for LONG or swing-high/pullback-high/resistance pivots for SHORT as entry candidates. The candidate must be on the correction side of current price and within a bounded distance (max 2.5 ATR or 0.10% of price). Prefer the closest valid candidate; preserve existing S/R and Fibonacci candidates and all structural SL/TP, fees, net R/R and freshness checks. If no explicit suitable pivot exists, do not synthesize a limit price.

## 18. Telegram entry-zone and take-profit lifecycle alerts (17 Dec 2026)

- An approved, active scenario sends one deduplicated Telegram alert when price first enters its configured approach buffer, or touches the entry zone first. The alert includes symbol/direction, current price, entry-zone bounds/reference price, and clarifies that the user places the order manually.
- The scenario lifecycle persists the one-shot approach-notified state across restarts. It does not emit a new approach alert every scan. Existing scenario expiry, invalidation, supersession, and TP1-before-entry protections remain active.
- After the user manually confirms a position and supplies the actual fill, position monitoring sends TP1/TP2/TP3 notifications only after the target is armed by a fresh Last Price observed on its unhit side and a subsequent crossing. Each target is marked hit and alerted once. Price reaching a target does not prove that an exchange order or position was filled/closed.
- The bot has no private exchange order status, so it reports observed market-price milestones only. It never submits, cancels, modifies, or closes an exchange order.
- Tests must cover one-shot approach alerts with current price/zone details, mirrored pullback pivot retrieval, target arming/crossing, duplicate suppression, scenario invalidation/expiry, and manual-entry boundaries.

## Participation evidence integrity — 17 December 2026

Directional Participation votes require fresh, validated Bybit public aggressor trade prints (side=Buy/Sell) and a signed trade-flow delta. OHLCV volume magnitude, candle colour, or close-versus-previous-close may be used only as context; they must never substitute for missing, stale, or insufficient trade-flow data.

If fresh aggressor flow and candle direction conflict, Participation is withheld for that frame. If trade flow is unavailable, Participation remains neutral/unavailable and contributes no directional family vote. This does not lower the existing four-of-five independent-family requirement, alter the 5m/15m/30m execution alignment, or weaken structural and higher-timeframe risk gates. Missing Participation is not bearish or bullish evidence.

Regression coverage: tests/test_participation_trade_flow.py verifies flow-only direction, no OHLCV fallback, conflict withholding, unavailable-flow behavior, and preservation of the four-of-five threshold.


## 19. 1m impulse forecast → prepared entry zone → pullback confirmation (17 Dec 2026)

This section is the controlling pre-entry timing workflow and supersedes any older wording that describes 1m as veto-only. The 1m frame still does not vote in the five-family MTF direction consensus and cannot override a serious higher-timeframe structural conflict.

- STAGE 1 — IMPULSE FORECAST: detect a validated short-term 1m impulse direction using the existing market structure, price speed/acceleration, closed-candle bodies/wicks, relative volume, local swing highs/lows, liquidity, VWAP, ATR and available order-book/trade-flow context. No single indicator or signal is sufficient.
- Calculate a structural target range and a separate invalidation level. A downward impulse prepares LONG; an upward impulse prepares SHORT. Targets must use actual 1m support/resistance, confirmed swing/liquidity levels and ATR noise buffers. No arbitrary fixed percentage or ATR-only target is allowed. If target or invalidation cannot be grounded, do not publish a zone.
- STAGE 2 — PREPARED ENTRY ZONE: before price reaches the target range, send one deduplicated `PREPARED ENTRY ZONE` card with symbol, expected impulse direction, target range, opposite entry zone, invalidation price and PREPARED status. The user may prepare and manually place a лимитный ордер (limit order) in Bybit; this is not an opened/filled position, and the agent never places, modifies or cancels exchange orders. Send one `ENTRY ZONE APPROACHING` event when the price enters the approach buffer.
- STAGE 3 — PULLBACK CONFIRMATION: zone touch only arms the pullback watcher. The touch candle is excluded. The first subsequent closed 1m candle must show a directional body and close beyond the touch candle's high (LONG) or low (SHORT), and beyond the prepared zone boundary. No final signal is emitted on touch alone. Only after this timing confirmation may the existing final MTF, four-of-five, primary-frame Participation, structure, data-freshness, cost-aware TP and risk gates approve LONG/SHORT.
- LONG mirror: 1m sell impulse → structural lower target → prepare LONG zone in advance → target touched → later confirmed upward pullback → LONG CONFIRMED.
- SHORT mirror: 1m buy impulse → structural upper target → prepare SHORT zone in advance → target touched → later confirmed downward pullback → SHORT CONFIRMED.
- Cancel/revise on invalidation break, changed impulse direction, materially revised target/invalidation, loss of senior MTF support, stale data or expiry. Do not resend identical zones; persist state and dedupe event IDs across restarts. A prepared zone is never described as a fill.
- Telegram states: `PREPARED ENTRY ZONE`, `ENTRY ZONE APPROACHING`, `CANCELLED`; final approved trade cards are `LONG CONFIRMED` / `SHORT CONFIRMED` and retain structural Entry, SL and TP1/TP2/TP3.
- Tests: mirrored LONG/SHORT complete paths; not reached/expiry; invalidation; touch without pullback; changed impulse direction; deduplication/persistence; Telegram payload; and full final-gate preservation.
- Implementation boundary: deterministic helper `impulse_forecast.py` is called by the existing MAIN scan. It is not a parallel scanner or trade engine. No private exchange access, automatic order execution, position sizing or leverage selection is added. Feature-branch validation and Codespaces hash parity must pass before release.


### Runtime integration update — 17 December 2026

- The existing Bybit recent-trade collector now supplies fresh aggressor-flow context to the 1m, 5m and 15m analyses. The 1m window is 60 seconds; 5m and 15m use a 300-second recent-flow window. Participation still counts as one family only and only validated aggressor flow may vote.
- When the forecast target is touched, the state machine enters WAITING_FOR_PULLBACK. A live Last Price touch may arm this state intrabar, but the in-progress touch candle is never eligible to confirm the pullback. The first subsequent closed 1m candle must have a directional body and close beyond the touch candle's high (LONG) or low (SHORT) and beyond the prepared zone. The disappearance of the original 1m impulse warning alone does not cancel the expected completion/pullback sequence; the watcher continues while senior MTF structure remains valid. A changed impulse direction, senior MTF conflict, invalidation break, material target/invalidation revision, or missing/stale 1m timing data cancels the prepared zone.
- Once the first subsequent closed 1m candle confirms the pullback beyond the touch candle's high/low and the prepared zone, MAIN transfers the forecast entry-zone reference into the existing pullback-entry context. The existing profitability/entry builder can then use that structural forecast target; final LONG/SHORT still requires every existing family, MTF, structural SL/TP, fee/net-RR and risk check. The final scenario preserves the exact prepared 1m entry-zone low/high/midpoint (it does not recalculate the zone from 5m ATR), carries the forecast invalidation alongside the structural SL condition, and marks the legacy scenario approach alert as already handled so it cannot duplicate the forecast lifecycle's one-shot approach message.
- The final Telegram trade card is sent only through the existing approved-scenario path and is labelled LONG CONFIRMED or SHORT CONFIRMED. A prepared zone, zone touch, or internal pullback state is not represented as an order fill.
- The focused workflow has been expanded to compile MAIN/Telegram/DECISIONS/impulse_forecast and execute the Participation, pullback-entry and impulse-lifecycle test modules. The last successful Action run predates this expanded workflow, so a new green run is still required.
- The Actions runner checkout is a separate _work directory. It does not establish exact source/hash parity of the user's live /workspaces/KRYPTOMAN project root. Codespaces Apply → Finalize → Full Audit remains a release gate.


### Forecast invalidation geometry and accuracy tracking

The LONG invalidation must be below the projected lower impulse/entry zone; the SHORT invalidation must be above the projected upper zone. A normal counter-pullback toward the prepared entry zone must never trigger invalidation. The invalidation is anchored beyond the structural target with an ATR noise buffer. The watcher cancels fail-closed when a fresh live Last Price or a newly closed 1m candle breaks that level; it does not wait for a candle close after an already-observed invalidation break. Persist per-symbol counts for forecasts prepared, target ranges reached, pullbacks confirmed, cancellations and cancellation reasons. Report target-hit rate and pullback-confirmation rate after target touch. These are descriptive statistics, not a profitability claim.

## 17 December 2026 — authoritative 1m IMPULSE FORECAST → ENTRY ZONE → PULLBACK ENTRY specification

This lifecycle is part of the existing MAIN scan and existing scenario/risk pipeline; it is not a parallel scanner or trading engine.

1. **STAGE 1 — IMPULSE FORECAST.** On validated 1m data, identify a short counter-direction impulse using multiple corroborating inputs already available in the project: local structure and confirmed swing levels, candle sequence/body/wicks, price speed/acceleration, volume and relative volume, aggressor trade flow, VWAP/indicators, ATR/volatility, liquidity and optional synchronized Order Book context. No single indicator or feed may create a forecast.
2. **STAGE 2 — PREPARED ENTRY ZONE.** Calculate the structural impulse target range, opposite-direction entry zone and invalidation level before price reaches the zone. LONG preparation forecasts a 1m SHORT/down impulse; SHORT preparation forecasts a 1m LONG/up impulse. The range must be grounded in confirmed structure/liquidity and ATR/noise buffers; no arbitrary percentage target. Missing structural target or invalidation means no alert. Include symbol, impulse direction, projected target, opposite entry zone, invalidation and PREPARED status. It is advisory only; the user alone places any limit order.
3. **STAGE 3 — PULLBACK CONFIRMATION.** Monitor fresh Last Price for approach, zone touch and invalidation during the live candle, while also processing each newly closed 1m candle once. A touch only arms WAITING_FOR_PULLBACK; it never confirms entry. The touch candle is excluded. The first subsequent closed 1m candle after the touch must show a directional body and close beyond the touch candle's high (LONG) or low (SHORT), and beyond the prepared zone boundary. This confirms the 1m pullback timing only; the existing final MTF and risk gates remain mandatory. Then the ordinary unified MTF, five-family 4/5, temporal confirmation, structural entry, risk, SL/TP and Net RR gates remain mandatory before a final scenario is eligible.
4. **Timeframe responsibilities.** 4h/2h/1h/30m/15m/5m provide market context, structure, key levels and risk controls. 1m is timing/forecast only and never votes in the five-family directional consensus. A serious opposing senior-structure/CHoCH/BOS/MSS conflict invalidates or cancels the forecast under the existing MTF rules.
5. **Lifecycle events.** Telegram statuses are PREPARED ENTRY ZONE, ENTRY ZONE APPROACHING and CANCELLED. Final LONG/SHORT confirmation is allowed only after pullback confirmation and all existing final quality/risk gates. Do not label a prepared zone as a trade or claim an exchange fill. Final scenario must include entry, structural SL and TP1/TP2/TP3. No private exchange endpoints, automatic order placement, sizing or leverage selection.
6. **Protection and statistics.** Do not send duplicate zones. Cancel/recalculate on invalidation break, changed impulse direction, materially revised target/invalidation, loss of senior MTF support, stale/unavailable 1m data or expiry. LONG invalidation is structurally below its projected lower target; SHORT invalidation is above its projected upper target. Persist per-symbol forecasts prepared, target touches, confirmed pullbacks, cancellations and reasons; report target-hit and post-target pullback rates as descriptive statistics, never as profitability proof.

**Current implementation status:** code is isolated on feature branch `feat/1m-impulse-forecast-entry` / draft PR #54; `main` is unchanged. Focused regression run #259 on code commit `ee35f64` passed 308 tests (10 skipped, 14 subtests), including the non-veto 1m warning regression. Position Risk and Reversal rerun #318 is pending. The last confirmed Codespaces sync is `4e41d1e` (sync run #129); compilation and exact HEAD verification passed, but full pytest was not run. The current self-hosted sync workflow now runs full pytest, MAIN import and MD/TXT audit. Do not claim current Codespaces parity until the latest run verifies the exact current branch HEAD and full suite.


## Verification update — 17 December 2026

Fresh Actions run on feature HEAD b5a16f96be4b3e357326cb9b21b1d37c32106075: focused regression passed with 302 tests, 10 optional skips and 14 subtests; DECISIONS self-tests passed. The position-risk/reversal regression also completed successfully. The self-hosted sync workflow fast-forwarded the live /workspaces/KRYPTOMAN project to this exact SHA, compileall passed, VERIFIED_CODESPACE_HEAD matched, tracked worktree was clean, and the pre-existing untracked artifacts/ directory was preserved. This verifies source/docs parity at this SHA, not live market performance, Telegram delivery, profitability or production readiness. PR #54 remains draft/unmerged; main remains unchanged.


### 1m observation is not a senior-MTF veto

A 1m counter-move that does not pass the corrective-pullback validation must not reverse or veto the direction established by the senior MTF consensus, and it must not suppress a Telegram signal solely because of an active early-warning record. It only means that no PREPARED ENTRY ZONE is created from that unvalidated observation. The final entry remains gated by the separate valid 1m forecast → zone touch → closed-candle pullback confirmation lifecycle and every existing MTF, family, structure, cost and risk rule.
