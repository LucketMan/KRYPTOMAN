> Canonical sources: MASTER_TRADING_SPEC.md/.txt are the only trading specification; SCALPING_IMPLEMENTATION_AUDIT.md/.txt are the only current verification/status record. Keep this document implementation-, operations- or history-specific; do not copy the full rules or dated status snapshots. No parallel engine.

KRYPTOMAN current repository status, exact HEAD, CI/Codespace evidence and open release gates are maintained only in SCALPING_IMPLEMENTATION_AUDIT.md/.txt. The sole normative trading specification is MASTER_TRADING_SPEC.md and its plain-text counterpart MASTER_TRADING_SPEC.txt. This document contains implementation, operational or historical details and must not override those sources.

KRYPTOMAN — SPEC COMPLIANCE MATRIX
Контролирующий документ: MASTER_TRADING_SPEC.md / MASTER_TRADING_SPEC.txt.
Статусы оценивают наличие кода/тестов, а не прибыльность.

| № | Требование | Статус реализации | Что подтверждено / что ещё нужно |
|---|---|---|---|
| 1 | Bybit USDT Perpetual, 24/7, динамический выбор до 10 контрактов | Частично / live не подтверждено | Сканер и runtime есть; нужен длительный live soak и аудит качества universe |
| 2 | Скальпинговая MTF политика: 5m направление + обязательный 15m; 30m структура; 1h риск; 2h/4h контекст; 1m только timing | В существующей decision logic; 1m direction-gate decoupling реализован в fix/decouple-1m-direction-gate | 30m neutral разрешён; 30m opposite BOS/CHoCH/MSS блокирует; 1h opposite сохраняет 4/5 primary families и требует усиленных structure/impulse/room/net-RR checks; 2h/4h не veto. Exact-HEAD Codespace audit + 314 passed/10 skipped/14 subtests PASS; рыночная точность отдельно не подтверждена |
| 3 | 1M impulse forecast | Реализовано в feature branch | impulse_forecast.py интегрирован в MAIN; lifecycle tests существуют |
| 4 | Предварительная противоположная entry zone | Реализовано | Структурные target/zone/invalidation и dedupe предусмотрены; predictive quality не доказана |
| 5 | Zone touch не равен подтверждению; 1m pullback уточняет timing | Реализовано и тестируется | Touch candle исключена; последующая закрытая 1M свеча может подтвердить timing, но её отсутствие не блокирует независимо одобренное MTF-направление |
| 6 | Отмена/expiry/stale/conflict/restart | Частично / требуется live recovery check | Код lifecycle есть; проверить на live restart/disconnect |
| 7 | Five families и минимум 4/5 на обоих primary кадрах; при opposite 1h — 4/5 плюс усиленные структурные/риск-фильтры | В существующей decision logic; exact-HEAD regression PASS | Новые тесты покрывают 4/5 primary consensus и контекстные veto; полный Codespace regression выполнен: 314 passed, 10 skipped, 14 subtests |
| 8 | Participation только по подтверждённому aggressor flow | Реализовано и тестируется | OHLCV не заменяет trade flow; conflict withholds vote |
| 9 | Дополнительные источники — только контекст | Частично / equivalence pending | Order Book legacy-score equivalence review открыт |
| 10 | Структурные SL/TP, fees, TP2 Net R/R >=1.50 | Реализовано в gate logic; качество не доказано | Требуется историческая/out-of-sample TP1-before-SL и net-RR evaluation |
| 11 | Telegram только разрешённые lifecycle/final events | Код реализован; live delivery не подтверждена | Нужен контролируемый тест без спама/дублей |
| 12 | Ручное открытие, фактический entry, несколько позиций, no auto trading | Реализовано в архитектуре; runtime check открыт | Не использовать private endpoints; проверить несколько активных позиций |
| 13 | Memory, Supabase, restart recovery, раздельная статистика | Частично / свежая проверка открыта | Нужны read-only Supabase и restore tests на текущем runtime |
| 14 | Существующая архитектура, Python-only, без LLM | Реализовано по структуре репозитория | Не переписывать и не создавать параллельный движок |
| 15 | 14 обязательных сценариев тестирования | Частично | Текущая регрессия зелёная; отдельный soak/live/recovery набор ещё не подтверждён полностью |
| 16 | MD/TXT, GitHub/Codespaces exact sync | Родительский HEAD подтверждён; новый commit ожидает проверки | Run #255: 66 files, 0 missing/0 different; новый commit требует нового sync |
| 17 | Полный release audit и 24/7 soak | Не завершено | Telegram, Supabase, Order Book equivalence, out-of-sample и soak остаются release gates |
| 18 | Нет утверждений о гарантированной прибыльности | Соблюдается | Тесты и синхронизация не доказывают доходность |
| 19 | LONG/SHORT mirrored forecast lifecycle | Реализовано в коде/тестах; live quality pending | Полный lifecycle должен пройти свежую out-of-sample и live validation |

ИТОГ: НЕ PRODUCTION-READY. Не снимать Draft и не переносить в main до решения владельца и закрытия release gates. Эта матрица не разрешает ослаблять ни один обязательный фильтр.




---
АКТУАЛЬНЫЙ СТАТУС ДОКУМЕНТАЦИОННОГО ОБНОВЛЕНИЯ — 17.12.2026
Репозиторий: LucketMan/KRYPTOMAN
Рабочая ветка: feat/1m-impulse-forecast-entry
Родительский HEAD: 295493019088d1a991fc62f7335a294305e3fcdd
На родительском HEAD Codespaces sync run #255 (GitHub Actions run 50116945344) завершился SUCCESS: live /workspaces/KRYPTOMAN был переведён на точный SHA 295493019088d1a991fc62f7335a294305e3fcdd; 66 tracked files — MISSING 0, DIFFERENT 0; Python 3.14.2; compileall PASS; pytest 308 passed, 10 skipped, 14 subtests passed; MASTER_SPEC_MD_TXT_AUDIT PASS; import main PASS. Существующие untracked файлы, temporary operator log, artifacts/, логи, SQLite/runtime state, Runner и secrets сохранены; cleanup удалил 0 байт.
Это проверка родительского коммита, а не будущего коммита документации. После этого изменения необходимо повторно запустить Codespaces Apply/Sync + Full Audit и подтвердить точный новый HEAD. PR #55 остаётся Draft/open/unmerged; main остаётся на f516c9c62ead8dae5ba22257a661780a06594075.
Непройденные release gates: свежая контролируемая Telegram delivery; актуальная read-only Supabase проверка; out-of-sample/историческая оценка прогнозов и сигналов; Order Book legacy-score equivalence review; длительный 24/7 soak. Нельзя объявлять production-ready или прибыльность до закрытия этих проверок.
Ниже сохранённые старые статусы являются историческими записями. Они не заменяют этот статус и не изменяют нормативные требования MASTER TRADING SPEC.
---


## Current scalping/Fibonacci policy amendment — 17 December 2026
The only governing trading rules are in MASTER_TRADING_SPEC.md; MASTER_TRADING_SPEC.txt is its plain-text counterpart. Current implementation gaps and validation status are tracked in SCALPING_IMPLEMENTATION_AUDIT.md.


Fibonacci Extension context levels 1.272 and 1.618 are exposed when confirmed swing anchors and ATR validity checks are available. They are context-only and cannot independently create direction, forecast target, TP, or signal. Structural/liquidity target selection and all entry confirmation/risk gates retain priority.

Telegram PREPARED ENTRY ZONE carries Fibonacci diagnostics when available: selected Retracement Confluence ratio/price and Extension 1.272/1.618 context prices. Missing confluence is omitted, not fabricated. Extensions remain context-only; structure and mandatory pullback/MTF/risk validation retain authority.

## 1M direction/timing separation — current requirement (17.12.2026)
The 1m forecast/pullback lifecycle is an optional timing and entry-zone refinement. It cannot select LONG/SHORT and cannot veto a direction independently approved by the mandatory closed 5m/15m, two-closed-5m, family-consensus, structure, regime, data-quality, financial, fee/slippage and risk gates. Missing or unconfirmed 1m pullback must be reported as unconfirmed timing, never as a confirmed pullback. No other mandatory gate is relaxed. The older dated status blocks above are historical snapshots; current exact-HEAD evidence belongs in SCALPING_IMPLEMENTATION_AUDIT.md/.txt.