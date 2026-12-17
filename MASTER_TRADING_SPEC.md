> **CURRENT PROJECT STATUS — 17 DECEMBER 2026 — KRYPTOMAN SCALPING / FIBONACCI ENTRY FORECAST**
> Repository: LucketMan/KRYPTOMAN. Working branch: feat/fibonacci-entry-forecast-upgrade. PR #56 is OPEN and UNMERGED. Fibonacci code was introduced and focused-tested at commit 17f52fe344a81bfc1d000e2d1ca6743fc4f57b77; later commits amend documentation/specification, so the current HEAD must be read from live PR metadata and revalidated. The branch contains substantial changes relative to main; inspect the full PR diff before merge.
> Final branch HEAD d14e6a15adf605bfad568dc8c70eae9bc19aff2a passed self-hosted Codespace exact-HEAD sync/audit and full pytest: 314 passed, 10 skipped, 14 subtests; compile/import and master MD/TXT audit PASS. Position-risk/reversal regression PASS on the same HEAD. The separate focused workflow was cancelled by concurrency; the complete pytest suite includes those regression tests. No market accuracy/profitability claim.
> Fibonacci Retracement 0.382/0.500/0.618/0.786 is implemented as optional confluence refinement against an existing structure/liquidity target; Extension 1.272/1.618 are context-only diagnostics. Telegram prepared-zone Fib diagnostics are added. This is not proof of predictive improvement or profitability.
> Still unvalidated in market data: out-of-sample forecast/zone accuracy, regime classifier/score calibration, fee/slippage realism, live Telegram delivery, Supabase/restart recovery, order-book equivalence, and 24/7 soak. Manual execution only; no exchange trading API, LLM decisions, auto-orders, sizing or leverage selection.
> **Normative trading requirements:** MASTER_TRADING_SPEC.md and MASTER_TRADING_SPEC.txt are the single controlling rules. All other documents describe code, operations, tests or release status and may not weaken or override them. Historical status notes below are archival only.

---

> **HISTORICAL REPOSITORY STATUS — SUPERSEDED BY AUDIT UPDATE — 17 DECEMBER 2026 (PR #55, NOT YET MERGED OR VERIFIED IN CODESPACES)**
> Current review branch: `fix/scalping-rules-final-alignment`; HEAD `700c2601fe7239d0e703a801a69d0f3df1663ed7`. It includes current `main` at `f516c9c62ead8dae5ba22257a661780a06594075` (0 commits behind). PR #55 is open/draft. This revision aligns the 1h countertrend policy with the master requirement: keep 4/5 families on each closed 5m and 15m frame, require strengthened structure/impulse-pullback/room/Net R/R checks, and do not add a 5/5 gate. No CI run is recorded for this exact SHA; Codespaces exact-HEAD sync, full regression, MD/TXT audit and import check remain unverified. Historical snapshots below are archival, not proof for this revision. Release gates remain open: historical/out-of-sample signal quality, controlled Telegram delivery, current read-only Supabase/restart check, Order Book equivalence review and sustained 24/7 soak. Do not claim production readiness or profitability.
KRYPTOMAN AI — ЕДИНАЯ УПРАВЛЯЮЩАЯ СПЕЦИФИКАЦИЯ
Версия: 17 декабря 2026
Рынок: Bybit USDT Perpetual
Режим: 24/7
Основной принцип: прогнозировать → рассчитывать → ждать → подтверждать. Пользователь вручную управляет всеми ордерами и позициями.

НОРМАТИВНОЕ ПРАВИЛО
Этот документ содержит единственные действующие торговые требования KRYPTOMAN. MASTER_TRADING_SPEC.md и MASTER_TRADING_SPEC.txt должны содержать одинаковые требования и статусы; формат заголовков адаптируется к MD/TXT. Другие MD/TXT документы описывают реализацию, операции, проверки и статус, но не могут добавлять, ослаблять или отменять торговые правила. Исторические статусы ниже в старых редакциях не являются текущим состоянием проекта. При конфликте действует эта спецификация.

## 1. ГЛАВНАЯ ЦЕЛЬ ПРОЕКТА
KRYPTOMAN AI — автономный аналитический криптоагент для Bybit USDT Perpetual, работающий круглосуточно. Он самостоятельно анализирует рынок, выбирает инструменты, прогнозирует движение, рассчитывает предварительные зоны, подтверждает LONG/SHORT и сопровождает только позиции, открытие которых подтвердил пользователь. Автоматическое исполнение ордеров запрещено.
Ключевой цикл: 1m IMPULSE FORECAST → ENTRY ZONE → PULLBACK ENTRY → CONFIRMED SIGNAL. Агент не преследует уже ушедшую цену и не отправляет сигналы ради активности.

## 2. ПОСТОЯННЫЙ МОНИТОРИНГ РЫНКА
Постоянно получать публичные актуальные данные Bybit. В каждом цикле динамически выбирать до 10 наиболее перспективных USDT Perpetual по обороту, ликвидности, спреду, глубине стакана, Open Interest и активности. Исключать низколиквидные контракты и инструменты с устаревшими, неполными или противоречивыми данными; заменять их подходящими. Контролировать задержки, разрывы соединения и свежесть каждого обязательного набора данных. Нельзя принимать решение на устаревших данных.

## 3. МНОГОТАЙМФРЕЙМОВЫЙ АНАЛИЗ
KRYPTOMAN использует следующие роли таймфреймов для скальпинга:

- **1M — прогноз импульса и точка входа.** Прогнозирует краткосрочный импульс, рассчитывает противоположную зону входа и invalidation, отслеживает достижение зоны и подтверждённый откат. 1M не голосует за основное направление и не может самостоятельно создать финальный LONG/SHORT.
- **5M — основной рабочий таймфрейм.** Определяет краткосрочное направление сделки. Направление и подтверждение проверяются по закрытым свечам. Для финального подтверждения сохраняется требование двух последовательных закрытых 5M свечей.
- **15M — обязательное подтверждение.** Должен подтверждать направление 5M. Если 5M и 15M расходятся либо 15M нейтрален/невалиден, сигнал не выдаётся.
- **30M — обязательная структурная проверка, но не обязательное направленное совпадение.** Поддержка направления усиливает сценарий. Нейтральное состояние допустимо. Подтверждённая противоположная структура BOS/CHoCH/MSS блокирует сценарий. Одного противоположного directional score без такого структурного события недостаточно для автоматического запрета.
- **1H — дополнительный фильтр риска, не обязательное согласование.** Совпадение усиливает сценарий. Противоположное направление означает контртрендовый скальпинг, а не автоматический запрет. Для такого входа сохраняется базовый минимум 4/5 аналитических семейств на каждом закрытом первичном таймфрейме 5M и 15M; дополнительно требуются чёткая согласованная структура 5M/15M, подтверждённый импульс/откат, отсутствие блокирующего конфликта 30M, две последовательные закрытые 5M свечи, достаточное структурное пространство до цели и TP2 Net R/R не ниже 1.50 после расходов. Если 1H данные отсутствуют, агент не считает их подтверждением и явно отмечает отсутствие контекста.
- **2H и 4H — глобальный контекст.** Учитываются для уровней, препятствий и риска. Не являются обязательным подтверждением направления и не имеют права самостоятельно блокировать согласованный сценарий 5M/15M.
- **1D — общий фон.** Не голосует и не блокирует сам по себе.

Базовое правило направления: 5M задаёт LONG/SHORT, 15M обязательно подтверждает ту же сторону, минимум 4 из 5 независимых аналитических семейств должны быть согласованы на обоих первичных таймфреймах. 30M проверяет структуру; нейтральность допустима. Противоположный контекст 1H/2H/4H не перевешивает автоматически рабочий скальпинговый сценарий. Все подтверждения структуры используют закрытые свечи; live Last Price допустим для своевременного обнаружения касания или invalidation предварительной зоны.

## 4. 1M IMPULSE FORECAST — ОСНОВНОЙ МЕХАНИЗМ
Реализовать в существующем MAIN.PY и текущем Scenario/Risk pipeline, без второго сканера или торгового движка. Прогноз должен учитывать совокупность: скорость/ускорение цены, последовательность свечей, тела/тени, ATR/волатильность, VWAP, объём/relative volume, локальные экстремумы и структуру, ликвидность, признаки ослабления, доступный Order Book и подтверждённый aggressor trade flow. Ни один индикатор или источник отдельно не создаёт прогноз.
Для каждого прогноза рассчитать структурную целевую область импульса, противоположную зону входа, уровень invalidation, срок актуальности и статус. Нельзя подменять структурные уровни произвольными фиксированными процентами или одним ATR. Если цель или invalidation не подтверждаются структурой/данными — сценарий не публикуется. LONG подготавливается перед прогнозируемым движением вниз; SHORT — перед прогнозируемым движением вверх.

## 5. LONG — ПОЛНЫЙ ЖИЗНЕННЫЙ ЦИКЛ
STAGE 1: обнаружить подтверждённые условия краткосрочного движения вниз на 1M; рассчитать нижнюю структурную цель/диапазон и invalidation.
STAGE 2: до достижения цели отправить PREPARED LONG ENTRY ZONE с парой, ценой, прогнозом импульса, целью, диапазоном LONG-входа, invalidation, сроком и статусом. Это подготовительная зона, не сигнал и не исполнение ордера.
STAGE 3: при достижении зоны перейти в ожидание отката. Одного касания недостаточно.
STAGE 4: подтвердить откат вверх по последующей закрытой 1M свече и действующим структурным условиям. Свеча касания не может подтверждать откат.
STAGE 5: передать неизменённую подготовленную зону в существующие MTF, family, structure, profitability и risk проверки. Только при прохождении всех фильтров выдать LONG CONFIRMED.

## 6. SHORT — ПОЛНЫЙ ЖИЗНЕННЫЙ ЦИКЛ
Зеркально LONG: обнаружить краткосрочный импульс вверх; рассчитать верхнюю структурную цель и invalidation; заранее отправить PREPARED SHORT ENTRY ZONE; дождаться касания; исключить свечу касания; подтвердить последующий откат вниз закрытой 1M свечой; затем провести все существующие MTF, аналитические, структурные, cost и risk проверки. Только после их успешного прохождения отправить SHORT CONFIRMED.

## 7. РАСЧЁТ ЗОН И ОТМЕНА ПРОГНОЗОВ
Каждый сценарий хранит направление импульса, текущую цену и время, ожидаемую дальность, target range, opposite entry zone, invalidation, expiry, уникальный scenario/forecast ID и lifecycle status. Расчёт основан на реальной структуре, подтверждённых swing/pivot, ликвидности и ATR noise buffer. LONG invalidation располагается структурно ниже projected lower target/entry zone; SHORT — выше projected upper target/entry zone. Нормальный откат к зоне не является invalidation.
Отменять/пересчитывать при пробое invalidation, смене направления импульса, существенном пересчёте цели/инвалидации, потере согласования 5M/15M или подтверждении блокирующей противоположной структуры на 30M, устаревших данных или истечении срока. Не создавать повторные одинаковые зоны и противоречивые активные сценарии по одной паре. Состояние и дедупликация должны переживать перезапуск.

## 8. ОСНОВНОЙ АНАЛИТИЧЕСКИЙ ДВИЖОК
Сохранить пять независимых семейств и веса: TREND до 2.5 (EMA20/50/200, Supertrend, ADX, DI); MOMENTUM до 2 (RSI, MACD, Stochastic, сила/скорость); VOLATILITY/LOCATION до 2 (Bollinger Bands, VWAP, ATR, положение в диапазоне); STRUCTURE до 2.5 (HH/HL/LH/LL, BOS, CHoCH, MSS, поддержка/сопротивление); PARTICIPATION до 1 (объём, relative volume, подтверждённая активность покупателей/продавцов).
Для финального сигнала нужно минимум 4 из 5 семейств, согласованных на обоих первичных закрытых таймфреймах 5M и 15M. На обоих кадрах Trend, Momentum и Participation должны подтверждать сторону; структура не должна противоречить кандидату. При противоположном 1H сохраняется порог 4/5 на каждом первичном кадре; усиливаются проверки структуры, подтверждённого импульса/отката, свободного пространства и Net R/R. Сохранить две последовательные закрытые 5M свечи и все остальные временные и риск-фильтры. 1M не является шестым семейством и не заменяет эти фильтры. Participation directional vote требует свежего подтверждённого Bybit aggressor trade flow; OHLCV/цвет свечи не заменяют поток. При конфликте или отсутствии потока голос Participation не учитывается.

## 9. ДОПОЛНИТЕЛЬНЫЕ ИСТОЧНИКИ АНАЛИТИКИ
Order Book, Open Interest, Funding Rate, ликвидации, крупные сделки, новости, Blockchain Data, Whale Activity и Liquidity Analysis дают дополнительный контекст. Ни один из этих источников не определяет направление финального сигнала самостоятельно и не заменяет пять семейств или MTF.

## 10. ФИНАЛЬНЫЕ ТОРГОВЫЕ СИГНАЛЫ
Финальная карточка содержит пару, LONG/SHORT, подтверждённую область входа, структурный Stop Loss, TP1/TP2/TP3, Risk/Reward с учётом комиссий, funding и slippage, причины подтверждения, структурное обоснование и статус.
Ориентиры минимальных целей: TP1 0.30%, TP2 0.50%, TP3 1.00%; TP2 Net R/R не ниже 1.50. Это минимальные ориентиры, не произвольные цели. TP рассчитываются по реальным структурным уровням. Если структура не даёт обоснованную цель или нужный Net R/R — сигнал отклоняется. Внутренний NO TRADE не отправляется пользователю.

## 11. TELEGRAM — ИНТЕРФЕЙС АГЕНТА
Разрешённые сообщения: PREPARED ENTRY ZONE, однократное ENTRY ZONE APPROACHING, LONG CONFIRMED, SHORT CONFIRMED, CANCELLED. Подготовительная зона и финальный сигнал визуально/смыслово различаются. Не отправлять NO TRADE, сырые ранние предупреждения, неподтверждённый DEVELOPING REVERSAL, слабые наблюдения, повторы или противоречивые сигналы. Approach/cancel/final события дедуплицируются и сохраняются через рестарт. Зона не является фактом исполнения ордера.

## 12. СОПРОВОЖДЕНИЕ ПОЗИЦИЙ
После финального сигнала пользователь может выбрать «ОТСЛЕЖИВАТЬ СИГНАЛ», затем «ОТКРЫЛ СДЕЛКУ» и ввести фактическую цену входа. Только после подтверждения начинается мониторинг. Сопровождать несколько позиций независимо: фактическая цена, SL, TP1/2/3, изменение структуры, ослабление движения и риск возврата прибыли. Защита прибыли ориентировочно после благоприятного движения около 2%, но зависит от волатильности и структуры. Агент не задаёт размер/плечо, не размещает, не меняет, не отменяет и не закрывает ордера. Рыночное касание уровня не доказывает фактическое исполнение или закрытие позиции.

## 13. MEMORY И СТАТИСТИКА
Сохранять историю прогнозов, импульсное направление, цели, зоны, invalidation, достижения целей, подтверждения откатов, отмены и причины, финальные сигналы и результаты мониторинга. Отдельно считать: точность направления импульса; точность целевой области; долю достигнутых зон; долю подтверждённых откатов; отмены; качество финальных сигналов; фактическое R/R. Не смешивать точность прогнозов с доходностью сделок. Восстанавливать состояние после перезапуска; Supabase используется для необходимых долговременных данных.

## 14. ТЕХНИЧЕСКАЯ АРХИТЕКТУРА
Сохранить действующую архитектуру: MAIN.PY — центральный координатор; NEWS.PY; MEMORY.PY; Order Book; Data Validator; Technical Analysis; Liquidity Analysis; Derivatives Analysis; Blockchain Analysis; Whale Analysis; Risk Engine; Decision Engine; Scenario Engine; Position Monitor; Telegram; System Health. Новый 1M forecast интегрируется в MAIN и текущие сценарии. Не создавать параллельный торговый движок, не переписывать проект с нуля и не удалять действующие аналитические модули.

## 15. ТЕХНИЧЕСКИЕ ОГРАНИЧЕНИЯ
Python-only для аналитики и решений. Без ChatGPT/Ollama/Llama/LLM для торговых решений. Только публичные данные Bybit USDT Perpetual для рыночного анализа. Запрещены private trading endpoints, доступ к кошельку, автоисполнение, автоуправление плечом/размером, автоматическое открытие/закрытие/изменение ордеров. Telegram — интерфейс, Supabase — долговременная память. Нужны восстановление после перезапуска, защита от дублей, контроль соединения/качества данных и непрерывная работа 24/7.

## 16. ОБЯЗАТЕЛЬНЫЕ ТЕСТЫ
Проверить все 19 сценариев: (1) вниз→LONG zone→target→откат вверх; (2) вверх→SHORT zone→target→откат вниз; (3) зона не достигнута; (4) invalidation пробит; (5) касание без отката; (6) смена импульса; (7) дедупликация уведомлений/зон; (8) конфликт активных сценариев; (9) восстановление после рестарта; (10) несколько позиций; (11) полный путь до Telegram/финального сигнала; (12) сохранение MTF/family/structure/risk; (13) 5M/15M согласованы при нейтральном 30M; (14) противоположный 1H допускается при базовых 4/5 и усиленных структурных/риск-фильтрах; (15) противоположные 2H/4H не блокируют; (16) противоположная структура 30M блокирует; (17) 5M/15M конфликт блокирует; (18) потеря соединения/устаревшие данные; (19) длительный soak test. Тесты не должны ослаблять фильтры ради количества сигналов.

## 17. ДОКУМЕНТАЦИЯ И СИНХРОНИЗАЦИЯ
Синхронизировать MASTER_TRADING_SPEC.md и MASTER_TRADING_SPEC.txt побайтно. MASTER_TRADING_LOGIC_COMPLIANCE.md, SPEC_COMPLIANCE_MATRIX.md, KRYPTOMAN_AUDIT.md, README.md, MICROSTRUCTURE_RELEASE_NOTES.md, TELEGRAM_SUPABASE_SETUP.md и остальные MD/TXT должны соответствовать этой спецификации и показывать фактический статус, не выдавая непроверенное за готовое. Сверять GitHub, активную ветку, Codespaces, Python, тесты и документы. Не удалять пользовательские данные, секреты, логи, runtime state, SQLite и рыночные артефакты. Не создавать ненужные копии.

## 18. КРИТЕРИИ ОКОНЧАТЕЛЬНОЙ ГОТОВНОСТИ
Готовность подтверждается только после полного аудита кода; компиляции; import MAIN; регрессии и 1M tests; контролируемой проверки Telegram; свежей read-only проверки Supabase; восстановления состояния; точного совпадения Git HEAD; согласованности MD/TXT; отсутствия дублирующих процессов; длительного 24/7 soak. Компиляция и тесты не доказывают прибыльность. Качество прогнозов оценивается на исторических и текущих данных без подглядывания в будущее.

## 19. ИТОГОВАЯ КОНЦЕПЦИЯ
KRYPTOMAN непрерывно сканирует рынок, динамически выбирает контракты, определяет старший контекст, прогнозирует 1M импульс, заранее рассчитывает противоположную зону, ждёт достижения и подтверждённого отката, проводит все строгие фильтры, выдаёт только качественные LONG/SHORT, сопровождает только подтверждённые пользователем позиции и сохраняет раздельную статистику.
LONG: прогноз движения вниз → предварительная LONG-зона → достижение цели → подтверждение отката вверх → LONG CONFIRMED.
SHORT: прогноз движения вверх → предварительная SHORT-зона → достижение цели → подтверждение отката вниз → SHORT CONFIRMED.
Главный принцип: прогнозировать, рассчитывать, ждать подтверждения и только затем принимать окончательное аналитическое решение.

ПРАВИЛА ПРИМЕНЕНИЯ
Любое изменение кода, тестов или документации должно соответствовать этой спецификации. Нельзя ослаблять фильтры, форсировать сигналы, подменять структурные цели фиксированными процентами или считать подготовленную зону фактом сделки. При отсутствии качественного сценария агент продолжает наблюдение молча.


---
АКТУАЛЬНЫЙ СТАТУС ДОКУМЕНТАЦИОННОГО ОБНОВЛЕНИЯ — 17.12.2026
Репозиторий: LucketMan/KRYPTOMAN
Рабочая ветка: feat/1m-impulse-forecast-entry
Последний проверенный HEAD до статусного обновления: be1833bc02a853236cb4683a148785060bd9152c
На родительском HEAD Codespaces sync run #257 (GitHub Actions run 50118287181) завершился SUCCESS: live /workspaces/KRYPTOMAN был переведён на точный SHA be1833bc02a853236cb4683a148785060bd9152c; 66 tracked files — MISSING 0, DIFFERENT 0; Python 3.14.2; compileall PASS; pytest 308 passed, 10 skipped, 14 subtests passed; MASTER_SPEC_MD_TXT_AUDIT PASS; import main PASS. Существующие untracked файлы, temporary operator log, artifacts/, логи, SQLite/runtime state, Runner и secrets сохранены; cleanup удалил 0 байт.
Это проверка родительского коммита, а не будущего коммита документации. После этого изменения необходимо повторно запустить Codespaces Apply/Sync + Full Audit и подтвердить точный новый HEAD. PR #55 остаётся Draft/open/unmerged; main остаётся на f516c9c62ead8dae5ba22257a661780a06594075.
Непройденные release gates: свежая контролируемая Telegram delivery; актуальная read-only Supabase проверка; out-of-sample/историческая оценка прогнозов и сигналов; Order Book legacy-score equivalence review; длительный 24/7 soak. Нельзя объявлять production-ready или прибыльность до закрытия этих проверок.
Ниже сохранённые старые статусы являются историческими записями. Они не заменяют этот статус и не изменяют нормативные требования MASTER TRADING SPEC.
---


КОНТРОЛЬНЫЕ ТЕРМИНЫ ДЛЯ АВТОПРОВЕРКИ
pullback; entry-zone; manual; waiting_for_pullback; лимитный ордер; вручную; PREPARED ENTRY ZONE; ENTRY ZONE APPROACHING; LONG CONFIRMED; SHORT CONFIRMED; invalidation; TP1; Telegram.


## Fibonacci entry-forecast implementation amendment — 17 December 2026
Fibonacci is integrated into the existing 1m forecast as an OPTIONAL confluence refinement, not as a direction vote or standalone target. Retracement candidates 0.382/0.500/0.618/0.786 are derived from supplied confirmed swing anchors only when the swing range is valid relative to ATR. A candidate may refine an already selected structural/liquidity target only when it is on the expected counter-impulse side and within 0.30 ATR of that target. The refined reference is a blend of the structure target and Fibonacci level; structure remains the primary anchor. No eligible confirmed swing or no nearby confluence means the original structural forecast remains unchanged and Fibonacci is marked unavailable/not used. Forecast output records all candidate levels, selected ratio/price and whether confluence was applied. Zone touch remains non-confirming; the existing later closed-candle pullback and full MTF/risk gates still control final LONG/SHORT.

This amendment is a code-level integration under test on branch `feat/fibonacci-entry-forecast-upgrade`; it is not evidence of improved win rate or profitability. Validate with unit/regression tests, chronological out-of-sample replay, fees/slippage and live shadow mode before enabling as production behavior.


Fibonacci Extension context levels 1.272 and 1.618 are also exposed by the existing forecast when confirmed swing anchors and ATR validity checks are available. They are diagnostic potential objective/context references only: they cannot create a trade direction, forecast target, TP, or signal on their own. Structural/liquidity target selection and all entry confirmation/risk gates retain priority.

Telegram PREPARED ENTRY ZONE now carries Fibonacci diagnostics when available: selected Retracement Confluence ratio/price and Extension 1.272/1.618 context prices. Missing confluence is omitted rather than presented as a signal. Extension values are explicitly context-only; structure and mandatory pullback/MTF/risk validation remain authoritative.

## 20. FINAL SCALPING ANALYSIS, INDICATOR ROLES AND ENTRY FORECAST — 17 DECEMBER 2026
This section clarifies the final user specification and is normative. It does not claim that every enhancement is already implemented or market-validated.

### Timeframe roles
- 4H/2H: global structure, major S/R, liquidity and room; context only, no automatic veto of a valid short scalp.
- 1H: medium context, countertrend risk and nearby opposing zones; risk context, not direction by itself.
- 30M: structural control (BOS/CHoCH/MSS); neutral is allowed; strong confirmed opposing structure requires WAIT/cancel.
- 15M: mandatory direction and structure confirmation.
- 5M: primary scalp direction. Final confirmation requires two sequential closed 5M candles.
- 1M: counter-impulse forecast, preliminary entry zone, exhaustion, pullback confirmation and timing only; cannot choose LONG/SHORT direction alone.

### Lean indicator inventory and independent evidence
- TREND: EMA20/50/200 and ADX+DI. Supertrend is optional only after controlled evidence; do not count EMA/ADX/Supertrend as independent correlated votes.
- MOMENTUM: RSI and MACD. Stochastic is optional timing only if tests prove incremental benefit. Avoid double-counting RSI/MACD as independent votes when they describe the same momentum.
- VOLATILITY/LOCATION: ATR, VWAP, Bollinger Bands. ATR normalizes volatility/stop distances; VWAP and Bollinger are context/location, never standalone reversal triggers.
- STRUCTURE: HH/HL/LH/LL, BOS, CHoCH, MSS, S/R and confirmed swing high/low; price structure outranks isolated indicators.
- PARTICIPATION: Volume, Relative Volume, buyer/seller activity, book depth, spread, liquidity. Order Book/OI/Funding/News/Blockchain/Whale data are context/risk filters, never sole direction drivers.
- Do not award multiple family votes to highly correlated measures. Missing/invalid/stale data is not positive confirmation.

### Fibonacci and forecast sequence
Retracement 0.382/0.500/0.618/0.786 and Extensions 1.272/1.618 use only confirmed meaningful impulse anchors. Fibonacci is optional confluence/location, not direction, independent target, guaranteed reversal, or mandatory signal vote. Combine with structure, S/R, VWAP, liquidity and participation; avoid random local swings and look-ahead. Current branch implementation refines only a pre-existing structural/liquidity target when Fib is within 0.30 ATR and on the expected counter-impulse side. Extensions remain context-only. Statistical benefit is unproven.
Required sequence: 1M IMPULSE FORECAST → FIBONACCI/STRUCTURAL ENTRY ZONE → ZONE APPROACH → IMPULSE EXHAUSTION → CLOSED-CANDLE PULLBACK CONFIRMATION → FULL MTF/STRUCTURE/FAMILY/RISK FILTERS → LONG/SHORT CONFIRMED.
LONG prepares below price after a forecast downward counter-impulse; SHORT prepares above price after forecast upward counter-impulse. Zone touch alone never confirms.

### Regime, impulse and breakout requirements
Regime labels: TRENDING, RANGING, VOLATILITY COMPRESSION, VOLATILITY EXPANSION, CHOPPY/CHAOTIC. In range, require stronger boundary structure and adequate room; in chaotic/spread-shock conditions suppress weak setups. Use closed candles and normalized evidence; regime cannot override hard gates.
Impulse quality must consider candle body/close vs ATR, multi-candle displacement/follow-through, acceleration/deceleration, relative volume/participation, consumed target room and opposing liquidity. One candle or one volume spike is insufficient.
False breakout checks distinguish wick penetration from closed-candle acceptance, assess hold/retest and return inside prior range, structure, participation and opposing-zone room. A level poke alone is not a signal.

### Entry, costs, quality score and Telegram
Every scenario has prepared zone, reference price, expected counter-impulse, expiry, invalidation, recalculation/cancel conditions. Reject stale zones, chased price, excessive spread/slippage and insufficient target room. SL is beyond structural invalidation with noise/ATR buffer. TP1/TP2/TP3 are structural/liquidity based; 0.30%/0.50%/1.00% are guides only, never forced. Net TP2 R/R >=1.50 after configured fees and conservative slippage. TP is reached only when observed market price actually touches it.
Internal Setup Quality Score 0–100 may summarize MTF, structure, impulse/pullback, regime, Fib confluence, room, liquidity/spread, net R/R and fakeout risk. It is diagnostic until out-of-sample calibrated; hard gates always override it.
Telegram allowlist: PREPARED ENTRY ZONE; one-time ENTRY ZONE APPROACHING; LONG CONFIRMED; SHORT CONFIRMED; CANCELLED only for a previously announced zone. No NO TRADE, raw 1M warning, weak/conflicting/developing signals or duplicate alerts. Messages distinguish forecast zone from confirmed entry and never imply execution.

### Validation / implementation status
Current PR #56 adds Fib confluence, extension context diagnostics and Telegram display with focused regression coverage. Existing 1M lifecycle and MTF hard gates are retained. The complete regime classifier, fully measured impulse-quality and false-breakout composites, calibrated score and chronological walk-forward/out-of-sample market evaluation are not yet certified complete. Do not claim improved accuracy or profitability before baseline-vs-upgrade testing with fees, funding, spread/slippage, TP1-before-SL, expectancy, PF, drawdown, MFE/MAE, zone forecast error/cancel/fake forecast rates and shadow-mode results.


## Implementation diagnostics added — 17 December 2026

The existing MAIN market-regime classifier now exposes explicit VOLATILITY_COMPRESSION, VOLATILITY_EXPANSION and CHOPPY_CHAOTIC classifications in addition to TRENDING, TRANSITIONAL, RANGING, SIDEWAYS and UNKNOWN. Classification uses closed 5m/15m ADX, Bollinger state, Keltner expansion, confirmed structure, participation, candle body/wick shape and directional-family conflict. 1m does not set regime or direction. Compression and clearly chaotic regimes retain conservative no-signal gates; expansion requires both primary frames to show expansion and breakout/participation context.

The unified MTF report now carries ATR/ATR-percent, Bollinger bounds and existing price-action diagnostics into 5m/15m frame records. A primary false-breakout rejection is flagged only when a confirmed breakout state is paired with an opposing closed candle, rejection wick, weak candle body and lack of participation/structural follow-through. A single wick, volume spike or zone touch is insufficient.

An internal 0–100 Setup Quality Score is emitted in the decision diagnostics. Its components include MTF alignment, independent family alignment, structure, impulse body/speed/acceleration/RVOL, forecast pullback state, regime, net TP2 R/R, spread and false-breakout risk penalty. It is explicitly heuristic, uncalibrated, not a probability, and cannot approve a signal or replace hard gates. Missing inputs are listed.

Regression tests cover compression, expansion, trend, choppy classification, rejection-pattern false breakout and non-trigger cases, and the diagnostic-only score contract. Passing offline tests does not establish historical predictive improvement or live profitability.