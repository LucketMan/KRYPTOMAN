KRYPTOMAN — MASTER TRADING LOGIC COMPLIANCE
Дата: 17.12.2026
Единственный нормативный источник: MASTER_TRADING_SPEC.md и MASTER_TRADING_SPEC.txt. Эти два файла содержат одинаковую обязательную скальпинговую политику.

НАПРАВЛЕНИЕ И ТАЙМФРЕЙМЫ
- 1m: только прогноз краткосрочного импульса, подготовительная зона и точность входа. Не определяет направление и не голосует в MTF.
- 5m: основной рабочий таймфрейм; задаёт LONG/SHORT.
- 15m: обязательное направленное подтверждение 5m. Противоположное или нейтральное/невалидное состояние блокирует сигнал.
- 30m: структурная проверка. Нейтральность допустима. Подтверждённый противоположный BOS/CHoCH/MSS блокирует; одно противоположное направление без структурного события не является автоматическим veto.
- 1h: дополнительный риск-контекст, не обязательное согласование. Если 1h против направления 5m/15m, контртрендовый scalp допускается только при 5/5 аналитических семейств на каждом из 5m и 15m, двух последовательных закрытых 5m свечах, отсутствии блокирующей структуры 30m, достаточном пространстве до цели и TP2 Net R/R >=1.50 после расходов.
- 2h/4h: глобальный контекст, уровни и препятствия; не требуют совпадения и не имеют самостоятельного veto.
- 1d: только контекст.

АНАЛИТИКА И ВХОД
- Пять семейств: TREND 2.5; MOMENTUM 2; VOLATILITY/LOCATION 2; STRUCTURE 2.5; PARTICIPATION 1.
- Базовый порог: минимум 4/5 согласованных семейств отдельно на обоих первичных кадрах 5m и 15m. При противоположном 1h — 5/5 на каждом.
- Отсутствующие/устаревшие/невалидные данные не считаются голосом.
- Сохраняются две последовательные закрытые 5m свечи. 1m прогноз не заменяет эти подтверждения.
- LONG: прогноз 1m вниз → структурная цель/invalidation → PREPARED ENTRY ZONE → касание зоны → завершение импульса → подтверждённый откат вверх на последующей закрытой 1m свече → все MTF/family/structure/risk gates → LONG CONFIRMED.
- SHORT: зеркальная последовательность.
- Касание зоны не подтверждает сделку; свеча касания исключается из подтверждения отката. Срок, invalidation, пересчёт, отмена и дедупликация обязательны.

РИСК, TELEGRAM И АВТОМАТИЗАЦИЯ
- Entry/SL/TP структурные; TP1/2/3 ориентиры 0.30/0.50/1.00% только если рынок предоставляет пространство; TP2 Net R/R >=1.50 после расходов.
- Telegram: только PREPARED ENTRY ZONE, однократное ENTRY ZONE APPROACHING, LONG CONFIRMED, SHORT CONFIRMED, CANCELLED ранее опубликованной зоны. NO TRADE/сырые предупреждения/развитие/дубли остаются внутренними.
- Пользователь вручную открывает и закрывает сделки; нет торговых API прав, автоисполнения, автоизменения плеча/размера или авто закрытия.

РЕАЛИЗАЦИЯ И ПРОВЕРКИ — 17.12.2026
1. Динамический Bybit USDT Perpetual universe до 10 контрактов: сканер есть; live устойчивость и качество требуют отдельной валидации.
2. MTF-политика реализована в существующем MAIN; нет второго сканера/движка.
3. 1m forecast lifecycle реализован в impulse_forecast.py и подключён к MAIN.
4. Prepared zone, invalidation, expiry, lifecycle/dedupe и pullback state покрыты регрессиями.
5. Five-family gate и усиленный 1h countertrend gate реализованы.
6. Последний независимо проверенный HEAD: 5c557614962814eb98433a35eeb2eefa0f004c47. Codespaces sync/full audit #50127145526 — SUCCESS на exact HEAD 5c557614962814eb98433a35eeb2eefa0f004c47: 66 tracked files, 0 missing, 0 different; 13 MD/TXT-документов учтены; compileall PASS; pytest 298 passed, 10 skipped, 14 subtests; master MD/TXT audit PASS; import main PASS. Focused regression #50127165564 — SUCCESS: 298 passed, 10 skipped, 14 subtests. Position Risk/Reversal #50127165195 — SUCCESS: 271 tests, 10 skipped. Новый документационный commit должен пройти отдельный exact-HEAD sync/audit.
7. Focused regression #50127165564 — SUCCESS: 298 passed, 10 skipped, 14 subtests. Position Risk/Reversal #50127165195 — SUCCESS: 271 tests, 10 skipped.
8. Открытые release gates: контролируемая Telegram delivery, свежая read-only Supabase проверка и restart recovery, out-of-sample оценка точности, Order Book legacy-score equivalence, длительный 24/7 soak.
9. PR #54 остаётся OPEN/DRAFT/UNMERGED; main не изменён.

СТАТУС: ЕДИНАЯ MTF-ПОЛИТИКА И MAIN PIPELINE ПРОВЕРЕНЫ; КОДОВАЯ РЕГРЕССИЯ И CODESPACES EXACT-HEAD SYNC PASS НА HEAD 5c557614. ЭТО ОБНОВЛЕНИЕ ДОКУМЕНТОВ ТРЕБУЕТ ПОВТОРНОГО SYNC/AUDIT. НЕ PRODUCTION-CERTIFIED.
