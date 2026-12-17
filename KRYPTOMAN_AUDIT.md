# KRYPTOMAN AI — CURRENT AUDIT

Дата: 17.12.2026  
Нормативный источник торговых правил: только `MASTER_TRADING_SPEC.md` и `MASTER_TRADING_SPEC.txt`.

## Единая политика скальпинга

- **5m** задаёт краткосрочное направление LONG/SHORT по закрытым свечам; финальное подтверждение требует двух последовательных закрытых 5m свечей.
- **15m** обязательно подтверждает направление 5m. Противоположное, нейтральное, отсутствующее или невалидное состояние не подтверждает сценарий.
- **30m** — обязательная структурная проверка, не направленный голос. Нейтральность допустима. Подтверждённая противоположная структура BOS/CHoCH/MSS блокирует; один противоположный directional score без такого события не является автоматическим запретом.
- **1h** — фильтр риска, не обязательное согласование. При противоположном направлении контртрендовый scalp допускается только при усиленных фильтрах: 5/5 семейств на обоих 5m и 15m, две закрытые 5m свечи, отсутствие блокирующей структуры 30m, достаточное пространство до цели и TP2 Net R/R >=1.50 после расходов.
- **2h/4h** — глобальный контекст, уровни и препятствия. Не требуется directional support; автоматического veto нет.
- **1m** — прогноз counter-direction impulse, структурная target/entry zone и invalidation, затем touch → exhaustion → последующая закрытая 1m свеча подтверждает pullback. 1m не определяет направление и не создаёт финальный сигнал самостоятельно.
- Пять семейств: TREND, MOMENTUM, VOLATILITY/LOCATION, STRUCTURE, PARTICIPATION. Базово нужно 4/5 согласованных семейств отдельно на обоих primary frames; при opposite 1h — 5/5 на каждом.
- Отсутствующие, устаревшие или невалидные данные не считаются подтверждением. Структурные события проверяются по закрытым свечам; live Last Price используется для контроля касания/invalidation зоны.
- LONG/SHORT разрешается только после полного 1m forecast lifecycle и прохождения MTF, family, structure и risk gates. Entry/SL/TP структурные; TP2 Net R/R >=1.50 после расходов.
- Telegram: только PREPARED ENTRY ZONE, однократное ENTRY ZONE APPROACHING, LONG CONFIRMED, SHORT CONFIRMED и CANCELLED ранее опубликованной зоны. NO TRADE, сырые предупреждения, слабые, конфликтующие и повторные статусы остаются внутренними.
- Пользователь вручную управляет всеми ордерами и позициями. Автоматическое исполнение, wallet access, торговые API-права, автоматический размер/плечо/закрытие запрещены.

## Один агент — без копий

- Один действующий KRYPTOMAN agent и один существующий MAIN scan/decision pipeline.
- `impulse_forecast.py` — вызываемый MAIN helper/state machine, а не второй scanner, отдельный bot или параллельный trading engine.
- Все прогнозы, зоны, статусы и дедупликация проходят через существующие Scenario/Decision/Risk/Telegram/MEMORY интеграции.
- Старые KRYPTONITE компоненты не являются частью KRYPTOMAN runtime и не копируются в него.
- Не создавать дополнительные экземпляры агента, MAIN loop или Telegram bot.

## Проверенная ветка и Codespaces

- Repository: `LucketMan/KRYPTOMAN`.
- Branch: `feat/1m-impulse-forecast-entry`.
- Last verified HEAD: `5c557614962814eb98433a35eeb2eefa0f004c47`.
- Codespaces sync/full audit #50127145526: SUCCESS; exact HEAD; 66 tracked files, 0 missing, 0 different; 13 MD/TXT files inventoried; compileall PASS; pytest 298 passed, 10 skipped, 14 subtests; master MD/TXT audit PASS; `import main` PASS.
- Focused regression #50127165564: SUCCESS, 298 passed / 10 skipped / 14 subtests.
- Position Risk and Reversal #50127165195: SUCCESS, 271 tests / 10 skipped.
- PR #54: OPEN / DRAFT / UNMERGED. `main` unchanged at `f516c9c62ead8dae5ba22257a661780a06594075`.
- This documentation-only commit must receive a new exact-HEAD Codespaces sync/audit. Not production-certified.

## Открытые release gates

1. Out-of-sample and historical predictive-quality evaluation, including forecast-zone hit rate and TP1-before-SL.
2. Controlled live Telegram delivery and duplicate/status suppression.
3. Fresh read-only Supabase verification, pending-sync reconciliation and restart recovery.
4. Order Book legacy-score equivalence review.
5. Sustained 24/7 soak and runtime stability.

Зелёные тесты, компиляция и синхронизация не доказывают прибыльность, точность будущих прогнозов или production readiness.

## Документы

`MASTER_TRADING_SPEC.md` и `MASTER_TRADING_SPEC.txt` — единственная пара нормативной торговой спецификации. `MASTER_TRADING_LOGIC_COMPLIANCE.md` и `SPEC_COMPLIANCE_MATRIX.md` описывают её реализацию и тестовое покрытие. README, release notes, setup и runner документы описывают эксплуатацию. Исторические записи не могут переопределять текущие правила.