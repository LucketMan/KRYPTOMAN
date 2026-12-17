KRYPTOMAN — SPEC COMPLIANCE MATRIX
Контролирующий документ: MASTER_TRADING_SPEC.md / MASTER_TRADING_SPEC.txt.
Статусы оценивают код/тесты/синхронизацию, а не прибыльность.

| № | Требование | Статус реализации | Что подтверждено / что ещё нужно |
|---|---|---|---|
| 1 | Bybit USDT Perpetual, 24/7, динамический выбор до 10 контрактов | Код есть; live soak открыт | Проверить устойчивость universe и длительный live режим |
| 2 | 5m направление + обязательный 15m; 30m структура; 1h риск; 2h/4h контекст; 1m прогноз/вход | Реализовано; regression PASS | 30m neutral допустим; подтверждённая противоположная структура блокирует; 1h countertrend требует 5/5 на обоих primary кадрах; 2h/4h не veto |
| 3 | 1m impulse forecast → prepared zone → pullback | Реализовано в существующем MAIN | impulse_forecast.py, lifecycle/dedupe/invalidation/expiry и тесты |
| 4 | Предварительная противоположная entry zone | Реализовано | Структурные target/zone/invalidation; live predictive quality не доказана |
| 5 | Zone touch не равен подтверждению; pullback по закрытой свече | Реализовано и протестировано | Touch candle исключена; следующая закрытая 1m свеча подтверждает откат |
| 6 | Отмена/expiry/stale/conflict/restart | Код и regression есть; live recovery открыт | Нужен реальный restart/disconnect recovery check |
| 7 | Five families: 4/5 на 5m и 15m; при opposite 1h — 5/5 на обоих | Реализовано; regression PASS | Отсутствующие данные не считаются голосом |
| 8 | Participation только по подтверждённому aggressor flow | Реализовано и протестировано | OHLCV не заменяет trade flow; конфликт удерживает голос |
| 9 | Order Book/OI/Funding/news/whales/blockchain только контекст | Частично / equivalence pending | Открыт Order Book legacy-score equivalence review |
| 10 | Структурные SL/TP, fees, TP2 Net R/R >=1.50 | Gate logic есть; качество не доказано | Нужна историческая/out-of-sample оценка TP1-before-SL и net R/R |
| 11 | Telegram только разрешённые lifecycle/final events | Код реализован; live delivery не подтверждена | Контролируемый тест без спама/дублей |
| 12 | Ручное открытие, фактический entry, несколько позиций, no auto trading | Реализовано по архитектуре; runtime check открыт | Проверить несколько активных позиций |
| 13 | Memory, Supabase, restart recovery, статистика | Частично / свежая проверка открыта | Read-only Supabase и restore tests на текущем runtime |
| 14 | Существующая архитектура, Python-only, без LLM | Реализовано по структуре репозитория | Не создавать параллельный движок |
| 15 | 19 обязательных сценариев тестирования | Кодовая регрессия PASS; live/soak частично | 298 passed, 10 skipped, 14 subtests (focused #50127165564); Position Risk #50127165195: 271 tests / 10 skipped; live/recovery/soak остаются |
| 16 | MD/TXT, GitHub/Codespaces exact sync | PASS на текущем HEAD | Run #50127145526: exact HEAD 5c557614; 66 tracked, 0 missing/0 different; master MD/TXT audit PASS. This docs refresh requires its own exact-HEAD audit. |
| 17 | Полный release audit и 24/7 soak | Не завершено | Telegram, Supabase, Order Book equivalence, out-of-sample и soak остаются gates |
| 18 | Нет утверждений о гарантированной прибыльности | Соблюдается | Тесты и синхронизация не доказывают доходность |
| 19 | LONG/SHORT mirrored forecast lifecycle | Реализовано в коде/тестах; live quality pending | Нужны out-of-sample и live validation |

ИТОГ: НЕ PRODUCTION-READY. PR #54 остаётся Draft/unmerged; main не изменён. Эта матрица не разрешает ослаблять обязательные фильтры.
