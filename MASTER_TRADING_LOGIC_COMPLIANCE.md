> Canonical sources: MASTER_TRADING_SPEC.md/.txt are the only trading specification; SCALPING_IMPLEMENTATION_AUDIT.md/.txt are the only current verification/status record. Keep this document implementation-, operations- or history-specific; do not copy the full rules or dated status snapshots. No parallel engine.

KRYPTOMAN current repository status, exact HEAD, CI/Codespace evidence and open release gates are maintained only in SCALPING_IMPLEMENTATION_AUDIT.md/.txt. The sole normative trading specification is MASTER_TRADING_SPEC.md and its plain-text counterpart MASTER_TRADING_SPEC.txt. This document contains implementation, operational or historical details and must not override those sources.

KRYPTOMAN — MASTER TRADING LOGIC COMPLIANCE
Дата: 17.12.2026
Единственный нормативный источник: MASTER_TRADING_SPEC.md и MASTER_TRADING_SPEC.txt.

НОВАЯ СКАЛЬПИНГОВАЯ ПОЛИТИКА MTF
- 1m: только прогноз импульса, подготовительная зона и точность входа; не голосует за направление.
- 5m: основной рабочий таймфрейм и направление сделки.
- 15m: обязательное подтверждение направления 5m; нейтральность или противоположное направление блокирует сценарий.
- 30m: обязательный структурный контроль; нейтральность допустима; противоположный подтверждённый BOS/CHoCH/MSS блокирует сценарий.
- 1h: дополнительный риск-контекст, не обязательное согласование. При противоположном 1h контртрендовый вход допускается при базовых 4/5 на каждом первичном кадре плюс усиленные проверки структуры, импульса/отката, пространства и Net R/R, двух закрытых 5m подтверждениях, отсутствии блокирующей 30m структуры и выполнении структурного пространства/Net R/R.
- 2h/4h: только глобальный контекст; не дают обязательной поддержки и не имеют автоматического veto.
- 1d: контекст без голосования и veto.

РЕАЛИЗАЦИЯ И ПРОВЕРКИ
1. Динамический Bybit USDT Perpetual universe до 10 контрактов: сканер/отбор существуют; live устойчивость и качество требуют отдельной валидации.
2. MTF: актуальная политика реализована в существующей ветке feat/fibonacci-entry-forecast-upgrade; обязательные кадры 5m/15m/30m, 1h/2h/4h не голосуют за направление.
3. 1m forecast: helper интегрирован в существующий MAIN pipeline через impulse_forecast.py; отдельного scanner/trading engine нет.
4. Prepared zone: структурная цель, зона и invalidation; lifecycle/dedupe предусмотрены.
5. Pullback: touch candle исключена; последующая закрытая 1m свеча подтверждает откат.
6. Five families: TREND 2.5, MOMENTUM 2, VOLATILITY/LOCATION 2, STRUCTURE 2.5, PARTICIPATION 1; минимум 4/5 на обоих первичных кадрах. При противоположном 1h сохраняется 4/5 на 5m и 15m плюс усиленные структурные и риск-фильтры.
7. Temporal confirmation: две последовательные закрытые 5m свечи.
8. TP/fees: структурные SL/TP, ориентиры TP1 0.30%, TP2 0.50%, TP3 1.00%, TP2 Net R/R >=1.50; полная историческая эффективность не доказана.
9. Telegram: подготовительные, однократные approach/cancel и только подтверждённые LONG/SHORT; live delivery требует проверки.
10. Position monitor: пользователь вручную подтверждает открытие и фактическую цену; агент не торгует.
11. Memory: сценарии и статистика сохраняются; свежая Supabase read-only проверка и restart recovery остаются release gates.
12. Architecture/safety: Python-only; нет private trading endpoints, wallet access или автоматического исполнения.
13. Tests: новые MTF/pullback regression cases добавлены в этой ветке; полный прогон и Codespaces sync ещё не подтверждены.
14. 24/7: длительный soak test не подтверждён.

СТАТУС: ИЗМЕНЕНИЯ В РАБОЧЕЙ ВЕТКЕ ОЖИДАЮТ CI/REGRESSION И CODESPACES FULL AUDIT. НЕ PRODUCTION-CERTIFIED. Тесты не доказывают прибыльность или live надёжность.


## Current scalping/Fibonacci policy amendment — 17 December 2026
The only governing trading rules are in MASTER_TRADING_SPEC.md; MASTER_TRADING_SPEC.txt is its plain-text counterpart. Current implementation gaps and validation status are tracked in SCALPING_IMPLEMENTATION_AUDIT.md.


Fibonacci Extension context levels 1.272 and 1.618 are also exposed by the existing forecast when confirmed swing anchors and ATR validity checks are available. They are diagnostic potential objective/context references only: they cannot create a trade direction, forecast target, TP, or signal on their own. Structural/liquidity target selection and all entry confirmation/risk gates retain priority.

Telegram PREPARED ENTRY ZONE now carries Fibonacci diagnostics when available: selected Retracement Confluence ratio/price and Extension 1.272/1.618 context prices. Missing confluence is omitted rather than presented as a signal. Extension values are explicitly context-only; structure and mandatory pullback/MTF/risk validation remain authoritative.