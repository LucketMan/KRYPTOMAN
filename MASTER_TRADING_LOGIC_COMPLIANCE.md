KRYPTOMAN — MASTER TRADING LOGIC COMPLIANCE
Дата: 17.12.2026
Единственный нормативный источник: MASTER_TRADING_SPEC.md и MASTER_TRADING_SPEC.txt (одинаковые требования и статусы; формат заголовков адаптирован к MD/TXT).

Требование: 1M forecast → prepared zone → zone touch → pullback confirmation → final gates.
Статус: Реализован в существующем MAIN pipeline и impulse_forecast.py; lifecycle tests существуют. Поведение подтверждалось тестами, но live predictive quality не доказана.

1. Динамический Bybit USDT Perpetual universe до 10 контрактов: в проекте есть market scanner/selection; полная live оценка устойчивости и качества отбора требует отдельной валидации.
2. MTF 4H/2H/1H/30M/15M/5M: действующие MTF/family/structure/risk gates сохранены; финальная проверка на реальных данных остаётся release gate.
3. 1M forecast: helper интегрирован в MAIN; без отдельного scanner/trading engine. LONG/SHORT зеркальны.
4. Prepared zone: структурная цель, зона и invalidation; уведомления дедуплицируются.
5. Pullback: touch candle исключена; последующая закрытая 1M свеча подтверждает follow-through. Касание само по себе не подтверждает вход.
6. Five families: TREND 2.5, MOMENTUM 2, VOLATILITY/LOCATION 2, STRUCTURE 2.5, PARTICIPATION 1; минимум 4/5. Participation directional vote основан на свежем aggressor trade flow; OHLCV не подменяет поток.
7. TP/fees: структурные SL/TP, ориентиры TP1 0.30%, TP2 0.50%, TP3 1.00%, TP2 Net R/R >=1.50; реальные fee/slippage/funding должны учитываться. Полная историческая эффективность не доказана.
8. Telegram: подготовительные, однократные approach/cancel и только подтверждённые LONG/SHORT. Контролируемая live delivery требует повторной проверки.
9. Position monitor: пользователь вручную подтверждает открытие и фактическую цену; агент не торгует. Текущая реальная работа с несколькими позициями требует runtime verification.
10. Memory: сценарии и статистика сохраняются; свежая Supabase read-only проверка и restart recovery остаются release gates.
11. Architecture/safety: существующий MAIN и модули сохранены; Python-only; нет private trading endpoints, wallet access или автоматического исполнения.
12. Tests: на родительском HEAD run #255 — 308 passed, 10 skipped, 14 subtests; compileall/import main PASS. Это не доказывает live reliability/profitability.
13. Operations: точный Codespaces/GitHub hash parity подтверждён на родительском HEAD; после текущего документационного commit требуется повторный sync/audit.
14. 24/7: длительный soak test не подтверждён.
Решение: НЕ production-certified до закрытия всех release gates. Не ослаблять фильтры ради увеличения числа сигналов.




---
АКТУАЛЬНЫЙ СТАТУС ДОКУМЕНТАЦИОННОГО ОБНОВЛЕНИЯ — 17.12.2026
Репозиторий: LucketMan/KRYPTOMAN
Рабочая ветка: feat/1m-impulse-forecast-entry
Последний проверенный HEAD до статусного обновления: be1833bc02a853236cb4683a148785060bd9152c
На родительском HEAD Codespaces sync run #257 (GitHub Actions run 50118287181) завершился SUCCESS: live /workspaces/KRYPTOMAN был переведён на точный SHA be1833bc02a853236cb4683a148785060bd9152c; 66 tracked files — MISSING 0, DIFFERENT 0; Python 3.14.2; compileall PASS; pytest 308 passed, 10 skipped, 14 subtests passed; MASTER_SPEC_MD_TXT_AUDIT PASS; import main PASS. Существующие untracked файлы, temporary operator log, artifacts/, логи, SQLite/runtime state, Runner и secrets сохранены; cleanup удалил 0 байт.
Это проверка родительского коммита, а не будущего коммита документации. После этого изменения необходимо повторно запустить Codespaces Apply/Sync + Full Audit и подтвердить точный новый HEAD. PR #54 остаётся Draft/open/unmerged; main остаётся на f516c9c62ead8dae5ba22257a661780a06594075.
Непройденные release gates: свежая контролируемая Telegram delivery; актуальная read-only Supabase проверка; out-of-sample/историческая оценка прогнозов и сигналов; Order Book legacy-score equivalence review; длительный 24/7 soak. Нельзя объявлять production-ready или прибыльность до закрытия этих проверок.
Ниже сохранённые старые статусы являются историческими записями. Они не заменяют этот статус и не изменяют нормативные требования MASTER TRADING SPEC.
---
