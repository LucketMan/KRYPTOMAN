> **CURRENT SOURCE AUDIT — 17 DECEMBER 2026**
> Repository `LucketMan/KRYPTOMAN`; branch `fix/scalping-rules-final-alignment`; PR #55 is open/draft and unmerged. Source baseline `7568d0c9fb730e3a2399eedafe1708917ad91c5b` has successful GitHub focused regression and position-risk/reversal workflows on that exact SHA. This documentation/workflow update is a new revision and requires its own CI plus self-hosted Codespace exact-HEAD sync, full test run, import and MD/TXT audit before declaring complete or advising bot launch. The Codespace hash for this revision is not yet verified. Live Telegram/Bybit replay, out-of-sample signal quality, Order Book equivalence, fresh read-only Supabase/restart validation and sustained 24/7 soak remain release gates. No profitability or production-readiness claim.
> **Controlling trading rules:** `MASTER_TRADING_SPEC.md` and `.txt`. Older dated branch/HEAD/test/status blocks in this document are historical and superseded by this current audit note and the master spec. Normative policy: 5m direction + two closed candles; valid 15m must agree; 30m neutral allowed, strong confirmed opposing structure blocks; 1h risk context only with enhanced countertrend checks; 2h/4h context without automatic veto; 1m forecast → prepared zone → zone touch → later closed-candle pullback → existing MTF/family/structure/risk gates. Missing/invalid data never confirms. Structural Entry/SL/TP; Net TP2 R/R >=1.50 after costs; 4/5 families on both 5m and 15m; manual execution only; no exchange trading API, automatic order/position control, sizing or leverage. Telegram only approved zone/confirmed/cancel statuses, no raw 1m or NO TRADE spam.

> **CURRENT POLICY AUDIT — 17 DECEMBER 2026**
> Repository `LucketMan/KRYPTOMAN`; branch `fix/scalping-rules-final-alignment`; PR #55 is unmerged. This policy audit aligns the current documentation with the user's scalping rules. The updated commit requires exact-HEAD CI and Codespaces verification; it is not yet certified live-synced, production-ready, or profitable.
> **Normative rules:** 5m sets short-term direction on closed candles; two consecutive closed 5m candles confirm. 15m must be valid and agree; neutral/missing/opposite blocks. 30m structural control: neutral allowed, strong confirmed opposing BOS/CHoCH/MSS requires wait/cancel. 1h risk context, not a directional veto; opposing 1h permits countertrend only with 4/5 families on each primary frame, enhanced 5m/15m structure, confirmed 1m impulse/pullback, clear space to opposing zone, and TP2 Net R/R >=1.50 after costs. 2h/4h context only, no automatic veto. 1m forecasts counter-impulse, prepares zone/invalidation, then waits for zone touch and a later closed-candle pullback; never votes direction or emits final signal alone. Invalid/missing data is never confirmation. No thresholds weakened.
> Structural Entry/SL/TP1/2/3; 0.30%/0.50%/1.00% are guides only when structure allows; no artificial TP. Telegram statuses only: PREPARED ENTRY ZONE, one-time ENTRY ZONE APPROACHING, LONG CONFIRMED, SHORT CONFIRMED, and CANCELLED for a previously sent zone. No NO TRADE, raw 1m alerts, developing reversals, weak/conflicting signals or duplicates. Manual execution only; no exchange orders, wallet access, automated sizing/leverage, or automatic closing. Older status blocks are historical, not current verification.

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