> **CURRENT PROJECT STATUS — 17 DECEMBER 2026 — KRYPTOMAN SCALPING / FIBONACCI ENTRY FORECAST**
> Repository: LucketMan/KRYPTOMAN. Working branch: feat/fibonacci-entry-forecast-upgrade. PR #56 is OPEN and UNMERGED. Fibonacci code was introduced and focused-tested at commit 17f52fe344a81bfc1d000e2d1ca6743fc4f57b77; later commits amend documentation/specification, so the current HEAD must be read from live PR metadata and revalidated. The branch contains substantial changes relative to main; inspect the full PR diff before merge.
> GitHub focused regression and position-risk/reversal regression both passed for this exact HEAD. The self-hosted Codespace sync workflow is pending; Codespace exact-HEAD hash audit, live full pytest/import/MD-TXT audit are NOT yet verified for this HEAD. Do not claim Codespace sync or full audit complete until a successful workflow confirms it.
> Fibonacci Retracement 0.382/0.500/0.618/0.786 is implemented as optional confluence refinement against an existing structure/liquidity target; Extension 1.272/1.618 are context-only diagnostics. Telegram prepared-zone Fib diagnostics are added. This is not proof of predictive improvement or profitability.
> Still unvalidated in market data: out-of-sample forecast/zone accuracy, regime classifier/score calibration, fee/slippage realism, live Telegram delivery, Supabase/restart recovery, order-book equivalence, and 24/7 soak. Manual execution only; no exchange trading API, LLM decisions, auto-orders, sizing or leverage selection.
> **Normative trading requirements:** MASTER_TRADING_SPEC.md and MASTER_TRADING_SPEC.txt are the single controlling rules. All other documents describe code, operations, tests or release status and may not weaken or override them. Historical status notes below are archival only.

---

> **HISTORICAL REPOSITORY STATUS — SUPERSEDED BY AUDIT UPDATE — 17 DECEMBER 2026 (PR #55, NOT YET MERGED OR VERIFIED IN CODESPACES)**
> Current review branch: `fix/scalping-rules-final-alignment`; HEAD `cac5428c18132209e1a452596f6a836b13af387c`. It includes current `main` at `f516c9c62ead8dae5ba22257a661780a06594075` (0 commits behind). PR #55 is open/draft. This revision aligns the 1h countertrend policy with the master requirement: keep 4/5 families on each closed 5m and 15m frame, require strengthened structure/impulse-pullback/room/Net R/R checks, and do not add a 5/5 gate. No CI run is recorded for this exact SHA; Codespaces exact-HEAD sync, full regression, MD/TXT audit and import check remain unverified. Historical snapshots below are archival, not proof for this revision. Release gates remain open: historical/out-of-sample signal quality, controlled Telegram delivery, current read-only Supabase/restart check, Order Book equivalence review and sustained 24/7 soak. Do not claim production readiness or profitability.
АКТУАЛЬНОЕ ПРАВИЛО ДОКУМЕНТАЦИИ — 17.12.2026
Контролирующая спецификация — MASTER_TRADING_SPEC.md/.txt. Исторические статусные записи в сохранённом ниже тексте являются архивом и не описывают текущее состояние. Текущий код/тест/синхронизация подтверждаются только последним успешным workflow для точного HEAD.

# HISTORICAL VERIFIED BASELINE — NOT CURRENT HEAD — 17 DECEMBER 2026

- Repository: `LucketMan/KRYPTOMAN`; active branch: `feat/1m-impulse-forecast-entry`.
- Verified baseline before this documentation-only refresh: `32dbd77b1cd5ce419c05f0163e8376e236fa743c`.
- Codespaces sync/audit run `50115691571`: SUCCESS; live Codespaces branch and HEAD matched this commit exactly.
- Codespaces audit: 66 tracked files, missing 0, different 0; 13 tracked MD/TXT documents inventoried. Existing untracked runtime files, `temporary operator log`, `artifacts/`, logs, SQLite/state files, Runner files and secrets were preserved.
- Live Codespaces checks: Python 3.14.2; compileall PASS; pytest 308 passed, 10 skipped, 14 subtests passed; master MD/TXT section/anchor audit PASS; `import main` PASS; tracked worktree clean.
- GitHub Actions on this baseline: focused regression run ID `50115702131` SUCCESS; position-risk regression run ID `50115702024` SUCCESS.
- `main` remains unchanged at `f516c9c62ead8dae5ba22257a661780a06594075`. PR #55 is OPEN, DRAFT and UNMERGED.
- Remaining release gates: out-of-sample predictive-quality evaluation, controlled Telegram delivery, fresh read-only Supabase verification, Order Book legacy-score equivalence review and sustained 24/7 soak. Passing tests and synchronization do not prove profitability or production readiness.
- No automatic exchange orders, wallet access, automatic sizing/leverage, or automatic position closing.
- Normative rule: `MASTER_TRADING_SPEC.md` and `MASTER_TRADING_SPEC.txt` are the sole controlling trading specification. Other documents may describe implementation, operations, tests or historical evidence, but must not add, weaken or contradict trading requirements. Older dated status snapshots below are historical and superseded.
- This is the verified baseline immediately before this documentation-only refresh. The new documentation commit must be re-synchronized and re-audited before its own HEAD is called verified.

---


# CURRENT REPOSITORY / CODESPACES STATUS — 17 DECEMBER 2026

> This is the historical status snapshot for an earlier branch revision. Older dated status notes below are historical records and are superseded where they conflict with this snapshot.

- Repository: `LucketMan/KRYPTOMAN`; branch: `feat/1m-impulse-forecast-entry`; current HEAD: `3cdfb4c25c29b1507807fb55837b621200475ed5`.
- Codespaces self-hosted sync/audit run #233 (`50115136516`) completed SUCCESS on this exact HEAD. Its steps passed: exact feature checkout, safe fast-forward of `/workspaces/KRYPTOMAN`, Python compilation, tracked-file hash/inventory audit, full regression plus master MD/TXT audit, safe cache/runner maintenance, and final exact-HEAD/artifact-preservation verification.
- Codespaces audit compared 66 tracked files; the workflow's hash/inventory step completed successfully. Existing user artifacts and runtime data are preserved; no project files were deleted as part of this status update.
- GitHub Actions focused regression run #272 (`50115147899`) and Position Risk and Reversal run #331 (`50115147712`) both completed SUCCESS on this exact HEAD.
- `main` remains unchanged at `f516c9c62ead8dae5ba22257a661780a06594075`. PR #55 remains OPEN, DRAFT and UNMERGED.
- Release gates still open: historical/out-of-sample predictive performance, controlled live Telegram delivery, fresh read-only Supabase connectivity, legacy Order Book score-equivalence review, and sustained 24/7 soak. Green CI and source synchronization do not establish profitability or production readiness.
- No exchange order execution, wallet access, automatic position sizing, leverage selection, or automatic position closing is permitted.

---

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

Verification updated 17 December 2026: on branch HEAD 93d236cb9f586e4c614e1308e53447da6d8183e4, focused regression run #262 passed 308 tests (10 skipped, 14 subtests), Position Risk and Reversal run #321 passed 272 tests (10 skipped), and live Codespaces sync/audit run ID 50112720501 passed. The live Codespace HEAD exactly matches the branch. Its full pytest passed 308 tests (10 skipped, 14 subtests), MAIN import and compile passed, and all 66 tracked files matched (13 tracked MD/TXT documents; no missing or differing files). These are offline/regression and synchronization checks, not profitability or 24/7 production proof. PR #55 remains draft/unmerged; main is unchanged.

## Current verification boundary — 17 December 2026

- Репозиторий: LucketMan/KRYPTOMAN. Рабочая ветка: feat/1m-impulse-forecast-entry. PR #55 остаётся Draft и НЕ объединён. main не изменён: f516c9c62ead8dae5ba22257a661780a06594075.
- Последний проверенный runtime/source HEAD: 93d236cb9f586e4c614e1308e53447da6d8183e4. После него были только документационные коммиты; торговый Python-код не менялся.
- GitHub Actions на проверенном HEAD 288486f2: focused regression run #270 — 308 passed, 10 skipped, 14 subtests passed; Position Risk and Reversal run #329 — 272 tests passed, 10 skipped. Python compile и Ruff undefined-name checks прошли; DECISIONS self-tests прошли.
- Последний завершённый live Codespaces audit: sync run #231 (ID 50114456299) на HEAD 288486f211983cea1401a2713f56003cc8864cb5 — SUCCESS. 66 tracked files: MISSING 0, DIFFERENT 0; compileall, import main, полный pytest 308 passed / 10 skipped / 14 subtests и MD/TXT section-anchor audit прошли. Существующие temporary operator log, artifacts/, логи, runtime state, SQLite, secrets и Runner-файлы сохранены.
- MASTER_TRADING_SPEC.txt приведён к содержанию MASTER_TRADING_SPEC.md в plain-text формате; нумерация разделов сохранена как РАЗДЕЛ. Явно зафиксировано, что лимитный ордер вручную выставляет только пользователь, а агент не создаёт, не изменяет и не отменяет биржевые ордера.
- Этот статусный блок фиксирует проверку на HEAD 288486f2. Настоящее документационное обновление само создаёт новый commit и запускает повторную синхронизацию; результат проверки нового SHA в этом блоке заранее не заявляется.
- Оставшиеся release gates: исторический QQQUSDT replay; out-of-sample оценка точности импульсов/зон и TP1-before-SL; контролируемая проверка Telegram delivery; read-only проверка Supabase; сверка Order Book legacy scoring с эталоном; длительный soak test 24/7.
- Offline tests и синхронизация не доказывают прибыльность, реальную доставку Telegram или production reliability. Не заявлять production-ready и не использовать для реальных торговых решений до закрытия release gates. Автоматическое исполнение ордеров запрещено.


## 17.12.2026 — Scalping timeframe policy
- 5m is the primary scalp direction; 15m is mandatory confirmation.
- 30m is a structural check; neutral is allowed; confirmed opposite BOS/CHoCH/MSS blocks.
- 1h is a risk context. Opposite 1h does not automatically veto, but retains the 4/5 family floor on both 5m and 15m and requires enhanced structure, confirmed impulse/pullback, room and net-R/R checks.
- 2h/4h are context only and have no automatic veto. 1m remains forecast/entry timing only.
- This policy change is in fix/scalping-rules-final-alignment and remains subject to full regression and Codespaces audit.


## Current scalping/Fibonacci policy amendment — 17 December 2026
The governing requirements are the current MASTER_TRADING_SPEC.md and MASTER_TRADING_SPEC.txt plus SIGNAL_ACCURACY_UPGRADE_SPEC.md/.txt. The existing deterministic 1m forecast lifecycle remains the single implementation. Fibonacci retracement 0.382/0.500/0.618/0.786 is now optional confluence refinement against an already selected confirmed structure/liquidity target (maximum separation 0.30 ATR); it never creates direction or target independently. Forecast records levels and confluence usage. Missing/ambiguous swings leave the structural forecast unchanged. No zone touch alone confirms a trade; closed-candle pullback and mandatory MTF/risk gates remain. New branch: feat/fibonacci-entry-forecast-upgrade. This change is under regression and market replay validation; do not claim profitability or predictive improvement until out-of-sample results are measured.


Fibonacci Extension context levels 1.272 and 1.618 are also exposed by the existing forecast when confirmed swing anchors and ATR validity checks are available. They are diagnostic potential objective/context references only: they cannot create a trade direction, forecast target, TP, or signal on their own. Structural/liquidity target selection and all entry confirmation/risk gates retain priority.

Telegram PREPARED ENTRY ZONE now carries Fibonacci diagnostics when available: selected Retracement Confluence ratio/price and Extension 1.272/1.618 context prices. Missing confluence is omitted rather than presented as a signal. Extension values are explicitly context-only; structure and mandatory pullback/MTF/risk validation remain authoritative.