# KRYPTOMAN — microstructure capabilities

- Bybit public recent-trade aggressor flow, signed volume delta and sampled CVD.
- CVD and volume delta are two views of one PARTICIPATION family, not separate votes.
- Keltner channel expansion contributes within VOLATILITY/LOCATION context.
- Confirmed liquidity sweeps and failed breakouts contribute within STRUCTURE.
- Volume Profile POC/VAH/VAL/HVN/LVN uses an OHLCV candle-range volume-distribution approximation (volume is allocated across each candle's Low–High range); it is not trade-level VPVR and remains context-only.
- Structural stop/target geometry retains noise buffers, minimum distances and net reward/risk checks.
- Order Book source code and WebSocket collector are active for the dynamically selected universe. Fresh, synchronized, symbol-matched depth imbalance is passed into bounded RISK context only; DECISIONS does not count it as a family or directional vote. The exact equivalence to the legacy scoring implementation still awaits comparison with the user's reference example. A missing/stale book cannot independently create LONG/SHORT or veto an otherwise valid technical setup.
- No private exchange endpoints or order execution.

## 17 December 2026 — Participation vote integrity

- DECISIONS now requires fresh Bybit aggressor trade-flow delta for a directional Participation vote.
- OHLCV candle direction and volume magnitude are context only; no fallback directional vote is allowed when trade flow is unavailable.
- Conflicting candle direction withholds the Participation vote.
- The 4/5 family threshold and all MTF gates are unchanged.
- Regression tests: tests/test_participation_trade_flow.py.


## 17 December 2026 — 1m impulse forecast inputs

The feature branch uses the existing 1m validated market report, confirmed local swing/support/resistance levels, liquidity context and ATR noise buffers to calculate a counter-direction impulse target and invalidation. Volume, VWAP, candle body/wicks, price speed and available trade-flow/order-book data are corroborating context; no single indicator can create a forecast. A missing structural target or invalidation fails closed. The helper is integrated into MAIN and does not add a separate scanner or directional family vote. Regression and Codespaces parity remain pending.


## 17 December 2026 — 1m / 5m / 15m recent aggressor-flow integration

The existing recent-trade snapshot is now passed into microstructure analysis for 1m, 5m and 15m. The 1m Participation window is 60 seconds; 5m and 15m use a 300-second window. Freshness and minimum-trade validation remain enforced by analyze_trade_flow; missing/stale/insufficient flow contributes no directional Participation vote. Candle volume and colour remain context only. This supplies the 1m impulse classifier with short-window trade-flow context without adding a sixth family or allowing Order Book to vote directionally.

The 1m forecast lifecycle remains isolated in feature branch feat/1m-impulse-forecast-entry. Full lifecycle tests and exact live Codespaces hash parity are still pending a fresh Action run and Apply → Finalize → Full Audit chain.


## 17 December 2026 — current implementation and verification boundary

The 1m forecast helper is integrated into the existing MAIN scan and consumes validated 1m structure, swing/support/resistance and liquidity levels, ATR and corroborating volume/VWAP/trade-flow/order-book context. It does not create a sixth technical family or a parallel engine. The lifecycle sends PREPARED ENTRY ZONE, one-shot ENTRY ZONE APPROACHING and CANCELLED events; fresh Last Price is checked for live approach/touch/invalidation, while final pullback confirmation requires a later closed 1m candle. Forecast statistics are persisted per symbol. Existing MTF/4-of-5/final risk and structural SL/TP gates remain mandatory. No orders are placed automatically.

Verification updated 17 December 2026: on branch HEAD 93d236cb9f586e4c614e1308e53447da6d8183e4, focused regression run #262 passed 308 tests (10 skipped, 14 subtests), Position Risk and Reversal run #321 passed 272 tests (10 skipped), and live Codespaces sync/audit run ID 50112720501 passed. The live Codespace HEAD exactly matches the branch. Its full pytest passed 308 tests (10 skipped, 14 subtests), MAIN import and compile passed, and all 66 tracked files matched (13 tracked MD/TXT documents; no missing or differing files). These are offline/regression and synchronization checks, not profitability or 24/7 production proof. PR #54 remains draft/unmerged; main is unchanged.

## Current verification boundary — 17 December 2026

- Репозиторий: LucketMan/KRYPTOMAN. Рабочая ветка: feat/1m-impulse-forecast-entry. PR #54 остаётся Draft и НЕ объединён. main не изменён: f516c9c62ead8dae5ba22257a661780a06594075.
- Проверенный runtime/source HEAD: 93d236cb9f586e4c614e1308e53447da6d8183e4. Последующие коммиты до f9bcd066 — документационные обновления; торговый Python-код после проверенного source HEAD не менялся.
- GitHub Actions на проверенном HEAD f9bcd066: focused regression run #267 — 308 passed, 10 skipped, 14 subtests passed; Position Risk and Reversal run #326 — 272 tests passed, 10 skipped. Python compile и Ruff undefined-name checks прошли; DECISIONS self-tests прошли.
- Последний подтверждённый аудит живого Codespaces выполнен на HEAD f9bcd066 (sync run #229, ID 50113904783): 66 tracked files, MISSING 0, DIFFERENT 0; compileall, import main, полный pytest 308 passed / 10 skipped / 14 subtests и MD/TXT section-anchor audit прошли. Существующие 1.txt, artifacts/, логи, runtime state, SQLite, secrets и Runner-файлы сохранены.
- Это обновление синхронизирует содержимое MASTER_TRADING_SPEC.txt с MASTER_TRADING_SPEC.md, сохраняя plain-text формат заголовков. После этого документационного коммита потребуется новый Codespaces sync/hash audit; до его успешного завершения точное совпадение нового HEAD с Codespaces не заявляется.
- Более ранние датированные статусы внутри документов являются историческими записями проверок на соответствующих SHA. Этот блок — действующий статус на момент его подготовки.
- Оставшиеся release gates: исторический QQQUSDT replay; out-of-sample оценка точности импульсов/зон и TP1-before-SL; контролируемая проверка Telegram delivery; read-only проверка Supabase; сверка Order Book legacy scoring с эталоном; длительный soak test 24/7.
- Offline tests и синхронизация не доказывают прибыльность, реальную доставку Telegram или production reliability. Не заявлять production-ready и не использовать для реальных торговых решений до закрытия release gates. Автоматическое исполнение ордеров запрещено.
