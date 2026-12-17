> **CURRENT SOURCE AUDIT — 17 DECEMBER 2026**
> Repository `LucketMan/KRYPTOMAN`; branch `fix/scalping-rules-final-alignment`; PR #55 is open/draft and unmerged. Source baseline `7568d0c9fb730e3a2399eedafe1708917ad91c5b` has successful GitHub focused regression and position-risk/reversal workflows on that exact SHA. This documentation/workflow update is a new revision and requires its own CI plus self-hosted Codespace exact-HEAD sync, full test run, import and MD/TXT audit before declaring complete or advising bot launch. The Codespace hash for this revision is not yet verified. Live Telegram/Bybit replay, out-of-sample signal quality, Order Book equivalence, fresh read-only Supabase/restart validation and sustained 24/7 soak remain release gates. No profitability or production-readiness claim.
> **Controlling trading rules:** `MASTER_TRADING_SPEC.md` and `.txt`. Older dated branch/HEAD/test/status blocks in this document are historical and superseded by this current audit note and the master spec. Normative policy: 5m direction + two closed candles; valid 15m must agree; 30m neutral allowed, strong confirmed opposing structure blocks; 1h risk context only with enhanced countertrend checks; 2h/4h context without automatic veto; 1m forecast → prepared zone → zone touch → later closed-candle pullback → existing MTF/family/structure/risk gates. Missing/invalid data never confirms. Structural Entry/SL/TP; Net TP2 R/R >=1.50 after costs; 4/5 families on both 5m and 15m; manual execution only; no exchange trading API, automatic order/position control, sizing or leverage. Telegram only approved zone/confirmed/cancel statuses, no raw 1m or NO TRADE spam.

> **CURRENT POLICY AUDIT — 17 DECEMBER 2026**
> Repository `LucketMan/KRYPTOMAN`; branch `fix/scalping-rules-final-alignment`; PR #55 is unmerged. This policy audit aligns the current documentation with the user's scalping rules. The updated commit requires exact-HEAD CI and Codespaces verification; it is not yet certified live-synced, production-ready, or profitable.
> **Normative rules:** 5m sets short-term direction on closed candles; two consecutive closed 5m candles confirm. 15m must be valid and agree; neutral/missing/opposite blocks. 30m structural control: neutral allowed, strong confirmed opposing BOS/CHoCH/MSS requires wait/cancel. 1h risk context, not a directional veto; opposing 1h permits countertrend only with 4/5 families on each primary frame, enhanced 5m/15m structure, confirmed 1m impulse/pullback, clear space to opposing zone, and TP2 Net R/R >=1.50 after costs. 2h/4h context only, no automatic veto. 1m forecasts counter-impulse, prepares zone/invalidation, then waits for zone touch and a later closed-candle pullback; never votes direction or emits final signal alone. Invalid/missing data is never confirmation. No thresholds weakened.
> Structural Entry/SL/TP1/2/3; 0.30%/0.50%/1.00% are guides only when structure allows; no artificial TP. Telegram statuses only: PREPARED ENTRY ZONE, one-time ENTRY ZONE APPROACHING, LONG CONFIRMED, SHORT CONFIRMED, and CANCELLED for a previously sent zone. No NO TRADE, raw 1m alerts, developing reversals, weak/conflicting signals or duplicates. Manual execution only; no exchange orders, wallet access, automated sizing/leverage, or automatic closing. Older status blocks are historical, not current verification.

---



> **HISTORICAL REPOSITORY STATUS — SUPERSEDED BY AUDIT UPDATE — 17 DECEMBER 2026 (PR #55, NOT YET MERGED OR VERIFIED IN CODESPACES)**
> Current review branch: `fix/scalping-rules-final-alignment`; HEAD `878e665bbcacc64fbfc9aa6f8b8bf424212e1d15`. It includes current `main` at `f516c9c62ead8dae5ba22257a661780a06594075` (0 commits behind). PR #55 is open/draft. This revision aligns the 1h countertrend policy with the master requirement: keep 4/5 families on each closed 5m and 15m frame, require strengthened structure/impulse-pullback/room/Net R/R checks, and do not add a 5/5 gate. No CI run is recorded for this exact SHA; Codespaces exact-HEAD sync, full regression, MD/TXT audit and import check remain unverified. Historical snapshots below are archival, not proof for this revision. Release gates remain open: historical/out-of-sample signal quality, controlled Telegram delivery, current read-only Supabase/restart check, Order Book equivalence review and sustained 24/7 soak. Do not claim production readiness or profitability.
KRYPTOMAN — SPEC COMPLIANCE MATRIX
Контролирующий документ: MASTER_TRADING_SPEC.md / MASTER_TRADING_SPEC.txt.
Статусы оценивают наличие кода/тестов, а не прибыльность.

| № | Требование | Статус реализации | Что подтверждено / что ещё нужно |
|---|---|---|---|
| 1 | Bybit USDT Perpetual, 24/7, динамический выбор до 10 контрактов | Частично / live не подтверждено | Сканер и runtime есть; нужен длительный live soak и аудит качества universe |
| 2 | Скальпинговая MTF политика: 5m направление + обязательный 15m; 30m структура; 1h риск; 2h/4h контекст; 1m вход | Изменено в fix/scalping-rules-final-alignment; CI pending | 30m neutral разрешён; 30m opposite BOS/CHoCH/MSS блокирует; 1h opposite сохраняет 4/5 primary families и требует усиленных structure/impulse/room/net-RR checks; 2h/4h не veto. Нужен полный regression/Codespaces audit |
| 3 | 1M impulse forecast | Реализовано в feature branch | impulse_forecast.py интегрирован в MAIN; lifecycle tests существуют |
| 4 | Предварительная противоположная entry zone | Реализовано | Структурные target/zone/invalidation и dedupe предусмотрены; predictive quality не доказана |
| 5 | Zone touch не равен подтверждению; pullback по закрытой свече | Реализовано и тестируется | Touch candle исключена; последующая закрытая 1M свеча подтверждает откат |
| 6 | Отмена/expiry/stale/conflict/restart | Частично / требуется live recovery check | Код lifecycle есть; проверить на live restart/disconnect |
| 7 | Five families и минимум 4/5 на обоих primary кадрах; при opposite 1h — 4/5 плюс усиленные структурные/риск-фильтры | Изменено в policy; CI pending | Новые тесты покрывают 4/5 primary consensus и контекстные veto; полный прогон ещё не выполнен |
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
The governing requirements are the current MASTER_TRADING_SPEC.md and MASTER_TRADING_SPEC.txt plus SIGNAL_ACCURACY_UPGRADE_SPEC.md/.txt. The existing deterministic 1m forecast lifecycle remains the single implementation. Fibonacci retracement 0.382/0.500/0.618/0.786 is now optional confluence refinement against an already selected confirmed structure/liquidity target (maximum separation 0.30 ATR); it never creates direction or target independently. Forecast records levels and confluence usage. Missing/ambiguous swings leave the structural forecast unchanged. No zone touch alone confirms a trade; closed-candle pullback and mandatory MTF/risk gates remain. New branch: feat/fibonacci-entry-forecast-upgrade. This change is under regression and market replay validation; do not claim profitability or predictive improvement until out-of-sample results are measured.


Fibonacci Extension context levels 1.272 and 1.618 are exposed when confirmed swing anchors and ATR validity checks are available. They are context-only and cannot independently create direction, forecast target, TP, or signal. Structural/liquidity target selection and all entry confirmation/risk gates retain priority.

Telegram PREPARED ENTRY ZONE carries Fibonacci diagnostics when available: selected Retracement Confluence ratio/price and Extension 1.272/1.618 context prices. Missing confluence is omitted, not fabricated. Extensions remain context-only; structure and mandatory pullback/MTF/risk validation retain authority.