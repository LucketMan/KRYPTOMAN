> **CURRENT PROJECT STATUS — 17 DECEMBER 2026 — KRYPTOMAN SCALPING / FIBONACCI ENTRY FORECAST**
> Repository: LucketMan/KRYPTOMAN. Working branch: feat/fibonacci-entry-forecast-upgrade. PR #56 is OPEN and UNMERGED. Fibonacci code was introduced and focused-tested at commit 17f52fe344a81bfc1d000e2d1ca6743fc4f57b77; later commits amend documentation/specification, so the current HEAD must be read from live PR metadata and revalidated. The branch contains substantial changes relative to main; inspect the full PR diff before merge.
> GitHub focused regression and position-risk/reversal regression both passed for this exact HEAD. The self-hosted Codespace sync workflow is pending; Codespace exact-HEAD hash audit, live full pytest/import/MD-TXT audit are NOT yet verified for this HEAD. Do not claim Codespace sync or full audit complete until a successful workflow confirms it.
> Fibonacci Retracement 0.382/0.500/0.618/0.786 is implemented as optional confluence refinement against an existing structure/liquidity target; Extension 1.272/1.618 are context-only diagnostics. Telegram prepared-zone Fib diagnostics are added. This is not proof of predictive improvement or profitability.
> Still unvalidated in market data: out-of-sample forecast/zone accuracy, regime classifier/score calibration, fee/slippage realism, live Telegram delivery, Supabase/restart recovery, order-book equivalence, and 24/7 soak. Manual execution only; no exchange trading API, LLM decisions, auto-orders, sizing or leverage selection.
> **Normative trading requirements:** MASTER_TRADING_SPEC.md and MASTER_TRADING_SPEC.txt are the single controlling rules. All other documents describe code, operations, tests or release status and may not weaken or override them. Historical status notes below are archival only.

---

> **HISTORICAL REPOSITORY STATUS — SUPERSEDED BY AUDIT UPDATE — 17 DECEMBER 2026 (PR #55, NOT YET MERGED OR VERIFIED IN CODESPACES)**
> Current review branch: `fix/scalping-rules-final-alignment`; HEAD `700c2601fe7239d0e703a801a69d0f3df1663ed7`. It includes current `main` at `f516c9c62ead8dae5ba22257a661780a06594075` (0 commits behind). PR #55 is open/draft. This revision aligns the 1h countertrend policy with the master requirement: keep 4/5 families on each closed 5m and 15m frame, require strengthened structure/impulse-pullback/room/Net R/R checks, and do not add a 5/5 gate. No CI run is recorded for this exact SHA; Codespaces exact-HEAD sync, full regression, MD/TXT audit and import check remain unverified. Historical snapshots below are archival, not proof for this revision. Release gates remain open: historical/out-of-sample signal quality, controlled Telegram delivery, current read-only Supabase/restart check, Order Book equivalence review and sustained 24/7 soak. Do not claim production readiness or profitability.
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
2. MTF: новая политика реализована в ветке fix/scalping-rules-final-alignment; обязательные кадры 5m/15m/30m, 1h/2h/4h не голосуют за направление.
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
The governing requirements are the current MASTER_TRADING_SPEC.md and MASTER_TRADING_SPEC.txt plus SIGNAL_ACCURACY_UPGRADE_SPEC.md/.txt. The existing deterministic 1m forecast lifecycle remains the single implementation. Fibonacci retracement 0.382/0.500/0.618/0.786 is now optional confluence refinement against an already selected confirmed structure/liquidity target (maximum separation 0.30 ATR); it never creates direction or target independently. Forecast records levels and confluence usage. Missing/ambiguous swings leave the structural forecast unchanged. No zone touch alone confirms a trade; closed-candle pullback and mandatory MTF/risk gates remain. New branch: feat/fibonacci-entry-forecast-upgrade. This change is under regression and market replay validation; do not claim profitability or predictive improvement until out-of-sample results are measured.


Fibonacci Extension context levels 1.272 and 1.618 are also exposed by the existing forecast when confirmed swing anchors and ATR validity checks are available. They are diagnostic potential objective/context references only: they cannot create a trade direction, forecast target, TP, or signal on their own. Structural/liquidity target selection and all entry confirmation/risk gates retain priority.

Telegram PREPARED ENTRY ZONE now carries Fibonacci diagnostics when available: selected Retracement Confluence ratio/price and Extension 1.272/1.618 context prices. Missing confluence is omitted rather than presented as a signal. Extension values are explicitly context-only; structure and mandatory pullback/MTF/risk validation remain authoritative.