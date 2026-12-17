> **CURRENT SOURCE AUDIT — 17 DECEMBER 2026**
> Repository `LucketMan/KRYPTOMAN`; branch `fix/scalping-rules-final-alignment`; PR #55 is open/draft and unmerged. Source baseline `7568d0c9fb730e3a2399eedafe1708917ad91c5b` has successful GitHub focused regression and position-risk/reversal workflows on that exact SHA. This documentation/workflow update is a new revision and requires its own CI plus self-hosted Codespace exact-HEAD sync, full test run, import and MD/TXT audit before declaring complete or advising bot launch. The Codespace hash for this revision is not yet verified. Live Telegram/Bybit replay, out-of-sample signal quality, Order Book equivalence, fresh read-only Supabase/restart validation and sustained 24/7 soak remain release gates. No profitability or production-readiness claim.
> **Controlling trading rules:** `MASTER_TRADING_SPEC.md` and `.txt`. Older dated branch/HEAD/test/status blocks in this document are historical and superseded by this current audit note and the master spec. Normative policy: 5m direction + two closed candles; valid 15m must agree; 30m neutral allowed, strong confirmed opposing structure blocks; 1h risk context only with enhanced countertrend checks; 2h/4h context without automatic veto; 1m forecast → prepared zone → zone touch → later closed-candle pullback → existing MTF/family/structure/risk gates. Missing/invalid data never confirms. Structural Entry/SL/TP; Net TP2 R/R >=1.50 after costs; 4/5 families on both 5m and 15m; manual execution only; no exchange trading API, automatic order/position control, sizing or leverage. Telegram only approved zone/confirmed/cancel statuses, no raw 1m or NO TRADE spam.

> **CURRENT POLICY AUDIT — 17 DECEMBER 2026**
> Repository `LucketMan/KRYPTOMAN`; branch `fix/scalping-rules-final-alignment`; PR #55 is unmerged. This policy audit aligns the current documentation with the user's scalping rules. The updated commit requires exact-HEAD CI and Codespaces verification; it is not yet certified live-synced, production-ready, or profitable.
> **Normative rules:** 5m sets short-term direction on closed candles; two consecutive closed 5m candles confirm. 15m must be valid and agree; neutral/missing/opposite blocks. 30m structural control: neutral allowed, strong confirmed opposing BOS/CHoCH/MSS requires wait/cancel. 1h risk context, not a directional veto; opposing 1h permits countertrend only with 4/5 families on each primary frame, enhanced 5m/15m structure, confirmed 1m impulse/pullback, clear space to opposing zone, and TP2 Net R/R >=1.50 after costs. 2h/4h context only, no automatic veto. 1m forecasts counter-impulse, prepares zone/invalidation, then waits for zone touch and a later closed-candle pullback; never votes direction or emits final signal alone. Invalid/missing data is never confirmation. No thresholds weakened.
> Structural Entry/SL/TP1/2/3; 0.30%/0.50%/1.00% are guides only when structure allows; no artificial TP. Telegram statuses only: PREPARED ENTRY ZONE, one-time ENTRY ZONE APPROACHING, LONG CONFIRMED, SHORT CONFIRMED, and CANCELLED for a previously sent zone. No NO TRADE, raw 1m alerts, developing reversals, weak/conflicting signals or duplicates. Manual execution only; no exchange orders, wallet access, automated sizing/leverage, or automatic closing. Older status blocks are historical, not current verification.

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

## АКТУАЛЬНЫЙ СТАТУС — 17 ДЕКАБРЯ 2026

- Репозиторий: LucketMan/KRYPTOMAN. Рабочая ветка: feat/1m-impulse-forecast-entry. PR #55 остаётся Draft и НЕ объединён. main не изменён: f516c9c62ead8dae5ba22257a661780a06594075.
- Последний проверенный runtime/source HEAD: 93d236cb9f586e4c614e1308e53447da6d8183e4. После него были только документационные коммиты; торговый Python-код не менялся.
- GitHub Actions на проверенном HEAD 288486f2: focused regression run #270 — 308 passed, 10 skipped, 14 subtests passed; Position Risk and Reversal run #329 — 272 tests passed, 10 skipped. Python compile и Ruff undefined-name checks прошли; DECISIONS self-tests прошли.
- Последний завершённый live Codespaces audit: sync run #231 (ID 50114456299) на HEAD 288486f211983cea1401a2713f56003cc8864cb5 — SUCCESS. 66 tracked files: MISSING 0, DIFFERENT 0; compileall, import main, полный pytest 308 passed / 10 skipped / 14 subtests и MD/TXT section-anchor audit прошли. Существующие temporary operator log, artifacts/, логи, runtime state, SQLite, secrets и Runner-файлы сохранены.
- MASTER_TRADING_SPEC.txt приведён к содержанию MASTER_TRADING_SPEC.md в plain-text формате; нумерация разделов сохранена как РАЗДЕЛ. Явно зафиксировано, что лимитный ордер вручную выставляет только пользователь, а агент не создаёт, не изменяет и не отменяет биржевые ордера.
- Этот статусный блок фиксирует проверку на HEAD 288486f2. Настоящее документационное обновление само создаёт новый commit и запускает повторную синхронизацию; результат проверки нового SHA в этом блоке заранее не заявляется.
- Оставшиеся release gates: исторический QQQUSDT replay; out-of-sample оценка точности импульсов/зон и TP1-before-SL; контролируемая проверка Telegram delivery; read-only проверка Supabase; сверка Order Book legacy scoring с эталоном; длительный soak test 24/7.
- Offline tests и синхронизация не доказывают прибыльность, реальную доставку Telegram или production reliability. Не заявлять production-ready и не использовать для реальных торговых решений до закрытия release gates. Автоматическое исполнение ордеров запрещено.

# KRYPTOMAN AI

KRYPTOMAN is a deterministic Python analytical agent for Bybit USDT linear perpetual markets. Its controlling trading policy is [MASTER_TRADING_SPEC.md](MASTER_TRADING_SPEC.md); [MASTER_TRADING_SPEC.txt](MASTER_TRADING_SPEC.txt) is the plain-text counterpart.

The agent dynamically selects up to 10 suitable contracts, evaluates eight timeframes, forms one unified LONG/SHORT/NO TRADE decision per symbol, and monitors only positions explicitly confirmed by the user. NO TRADE and preliminary/developing observations are internal only. Telegram trade cards are LONG/SHORT only.

## Controlling trading rules

- Dynamic universe: up to 10 contracts ranked by turnover, spread, executable depth, open-interest notional, activity and intraday suitability. No fixed-list fallback.
- Timeframes: 1m, 5m, 15m, 30m, 1h, 2h, 4h and 1d. The 1m frame runs a separate deterministic micro-impulse forecast (impulse direction, structural target zone and invalidation) and confirms the subsequent pullback; it does not vote in the five-family MTF direction consensus. The 1d frame is context only.
- A counter-direction 1m impulse may prepare an entry when closed 5m and 15m agree and 30m has no confirmed opposite BOS/CHoCH/MSS. Neutral 30m is allowed. 1h opposition is a risk condition, not an automatic veto; retain the 4/5 family floor on both 5m and 15m and enforce enhanced structure, confirmed impulse/pullback, opposing-zone room and net-R/R checks. 2h/4h are context only and cannot veto by themselves.
- The 1m lifecycle is IMPULSE FORECAST → PREPARED ENTRY ZONE → ZONE APPROACH/TOUCH → PULLBACK CONFIRMATION. A downward 1m impulse prepares a LONG zone; an upward impulse prepares a SHORT zone. The target and invalidation must come from validated 1m structure/liquidity levels with ATR noise buffers; no arbitrary percentage target is allowed. A prepared zone is advisory, deduplicated and persisted; touch alone never confirms entry. If Last Price touches intrabar, the in-progress touch candle is excluded from confirmation; the first subsequent closed 1m candle must close beyond the touch candle's high (LONG) or low (SHORT) and beyond the prepared zone boundary to confirm the pullback. Final LONG/SHORT is withheld until that confirmation and every existing MTF, family, structure, financial and risk gate passes. User manually places the limit order in Bybit.
- Approved scenario monitoring sends one deduplicated Telegram alert when price first approaches/touches its entry zone, including current price and zone bounds. Scenario cancellation, expiry and missed-entry notices remain event-driven.
- The 1m forecast Telegram states are `PREPARED ENTRY ZONE`, `ENTRY ZONE APPROACHING` and `CANCELLED`; the final trade card is `LONG CONFIRMED` or `SHORT CONFIRMED`. No automatic order placement or fill inference is performed.
- After the user confirms an actual position fill, monitoring sends TP1/TP2/TP3 alerts only after a fresh Last Price is first observed on the unhit side and then crosses each target. Each target alert is one-shot; observed price reaching a target does not prove order fill or position closure.
- Five independent technical families: TREND (2.5), MOMENTUM (2.0), VOLATILITY/LOCATION (2.0), STRUCTURE (2.5), PARTICIPATION (1.0).
- A qualified entry requires 4/5 same-side families on both 5m and 15m, mandatory 5m/15m directional agreement, a valid 30m structural snapshot, independent Trend + Momentum + Participation confirmation on both closed primary frames, and two distinct contiguous completed 5m candles. If 1h opposes, the 4/5 floor remains on both 5m and 15m, with enhanced structure and risk checks. 2h/4h support is not required. Missing or stale required data fails closed.
- A confirmed opposite BOS/CHoCH/MSS on 30m or paired opposite CHoCH on both 5m and 15m vetoes the entry. Opposing 1h/2h/4h context is reported as risk, not an automatic veto. Final checks are repeated before Telegram enqueue.
- Entry, SL and TP1/TP2/TP3 must be structurally justified and include fees, slippage and funding. TP2 net R/R must be at least 1.50 after costs and tick rounding. No synthetic targets.
- TP notifications require a fresh Last Price observed on the unhit side followed by a later crossing. A first quote already beyond a target cannot trigger an immediate TP alert.
- Position reversal requires fresh post-entry closed 5m/15m evidence and full opposite MTF confirmation. EARLY, DEVELOPING, MARKET_UNCLEAR and cancelled states remain internal.
- Profit protection is advisory only. KRYPTOMAN never places, modifies or closes exchange orders.

## Runtime modules

- `main.py` — dynamic universe, scanner, unified MTF decision, structural scenario geometry and position monitoring.
- `decisions.py` — five capped technical families and preliminary scoring.
- `telegram.py` — private-owner delivery, signal tracking and manual entry confirmation.
- `risk.py`, `emergency_risk.py` — market risk and position-risk monitoring.
- `orderbook.py` — optional synchronized depth context; not a standalone directional vote.
- `memory.py` — local-first SQLite memory with queued synchronization to the dedicated Supabase database.
- `news.py`, `blockchain.py`, `whales.py` — optional contextual sources, never standalone trade triggers.
- `data_validator.py`, `adapter.py`, `models.py`, `fibonacci.py`, `microstructure.py` — validated data contracts and market-structure analysis.

## Telegram position workflow

1. Receive a qualified LONG or SHORT card.
2. Press **ОТСЛЕЖИВАТЬ СИГНАЛ**.
3. After manually opening the exchange position, press **ОТКРЫЛ СДЕЛКУ** and enter the actual fill price.
4. KRYPTOMAN tracks that confirmed position. It does not set leverage/size, execute orders, modify SL, or close positions. Stopping monitoring does not close an exchange position.

## Configuration

Telegram environment variables:
- `KRYPTOMAN_TELEGRAM_BOT_TOKEN`
- `KRYPTOMAN_TELEGRAM_CHAT_ID`
- `KRYPTOMAN_TELEGRAM_ALLOWED_USER_IDS` (optional)
- `KRYPTOMAN_TELEGRAM_POLLING=true`
- `KRYPTOMAN_TELEGRAM_STATE_DB=data/kryptoman_telegram.sqlite3`

Supabase:
- Set `KRYPTOMAN_SUPABASE_DB_URL` to the Session Pooler URI for the dedicated KRYPTOMAN Supabase project.
- Apply `supabase/migrations/0001_kryptoman_memory.sql` in the Supabase SQL Editor.
- Run `python tools/check_supabase.py` for the read-only connection/schema check.

Never paste credentials into chat or commit them to Git. GitHub Actions repository secrets do not automatically appear in an interactive Codespace terminal; see [TELEGRAM_SUPABASE_SETUP.md](TELEGRAM_SUPABASE_SETUP.md).

## Install, verify and run

```bash
python -m pip install -r requirements.txt
python -m compileall -q .
python -m pytest -q
python main.py
```

Run `python main.py` only when intentionally starting the agent. Compilation, imports and offline tests do not start it. A passing offline suite does not establish live signal quality, profitability, Telegram delivery, Supabase availability or 24/7 stability.

## Safety boundaries

- Public Bybit market data only; no private exchange account or wallet access.
- No automatic exchange execution, order modification/closure, position sizing or leverage recommendations.
- No LLM/Ollama/ChatGPT API in trading decisions.
- No real credentials, local SQLite databases, Runner credentials or runtime logs in Git.
- Keep the original KRYPTONITE agent and repository separate and unchanged.

## Historical verified repository and Codespaces snapshots

## HISTORICAL CODESPACES AUDIT SNAPSHOT — 17 DECEMBER 2026 (14:36 CET; NOT CURRENT HEAD)

Repository main at the time of that historical snapshot: `7fde37746566bb8cf6db816315a29a462b952991` (`docs: remove stale deployment notes and align audit references`). GitHub Apply run `50025840006` completed successfully on this exact SHA using self-hosted Runner `codespaces-696613`. Its logs confirm that 59 safe tracked project files were applied in place, live Codespaces Git HEAD was set to this SHA, core Python modules compiled, and the offline suite passed: 258 passed, 10 skipped, 14 subtests passed. The workflow did not start or stop MAIN. It preserved .git, secrets, Supabase/database data, project logs/artifacts, virtual environments, Runner installation and caches; no full-project backup was created. Only regenerable project caches were removed.

The automatic Finalize, Full Audit and Fresh Market Validation workflows for this SHA were SKIPPED because this Apply run did not invoke the Finalize workflow. Therefore, a fresh live-workspace file inventory/hash audit and latest-SHA market validation have not yet been completed by those workflows. Do not label the full Codespaces audit as PASS solely from Apply.

The previous fresh public Bybit validation run `50024403397` completed successfully on runtime baseline `bf061c12af0939d02f2bf53a83bf5711c8da9810`. That baseline's Python runtime and trading logic are unchanged in `7fde377`; the later commits are documentation/workflow maintenance. Report: 3 cycles, 12 symbols, 30 market reports, 4 directional candidates, 1 signal candidate and 1 final approved scenario; 29 no-trade/rejected, zero validation violations, 0 exchange orders, and 0 Telegram notifications (dry-run suppression). This is a smoke test of the pipeline, not evidence of signal profitability or live Telegram delivery.

RELEASE GATES STILL OPEN: fresh safe-file/hash audit against this exact SHA; historical QQQUSDT loss replay against complete post-entry candles; out-of-sample predictive performance and TP1-before-SL statistics; controlled Telegram delivery and incident replay; sustained 24/7 soak; and equivalence of Order Book legacy scoring to the user's reference implementation. Offline tests and a successful dry-run do not certify profitability or production reliability. No real-money production approval is claimed.

Further audit detail and historical findings are recorded in [KRYPTOMAN_AUDIT.md](KRYPTOMAN_AUDIT.md). The open requirements and evidence matrix are in [SPEC_COMPLIANCE_MATRIX.md](SPEC_COMPLIANCE_MATRIX.md). Runner storage rules are in [RUNNER_MAINTENANCE.md](RUNNER_MAINTENANCE.md).


## 1m impulse-forecast implementation status — feature branch

The current feature branch adds `impulse_forecast.py` as a deterministic state-machine helper called by the existing MAIN scan. It consumes validated 1m reports, confirmed swing/support/resistance/liquidity levels, ATR and the existing conservative MTF countertrend classifier. It persists each forecast episode, sends one-shot prepared/approaching/cancelled events, and requires a later closed-candle pullback break before the final signal can pass. The forecast target is preferred as the entry candidate only after confirmation.

This implementation is isolated in `feat/1m-impulse-forecast-entry` and is not merged into `main`. Focused regression execution and the fresh Codespaces source/hash audit are release gates; do not treat a branch commit or an offline test as production approval.


### 1m forecast lifecycle — latest branch integration

The impulse watcher now keeps monitoring after the initial 1m warning fades, provided the senior MTF continuation structure remains valid. It cancels on changed impulse direction, MTF conflict, invalidation, material target/invalidation revision or missing/stale 1m timing data. After the first subsequent closed 1m candle confirms a directional close beyond the touch candle's high (LONG) or low (SHORT) and beyond the prepared zone, the forecast target is passed into the existing pullback-entry builder. The final scenario preserves the exact prepared 1m zone bounds/midpoint and 1m approach buffer (no 5m-ATR re-sizing), carries forecast invalidation alongside structural SL, and suppresses the legacy duplicate ENTRY_APPROACH alert; all existing final quality and risk gates still apply.

Recent Bybit aggressor prints are now supplied to 1m (60-second window), 5m and 15m (300-second windows). This does not create an additional technical family or allow OHLCV candle direction to substitute for trade flow. The updated focused workflow still needs a fresh green run; live Codespaces root hash parity is not verified. PR #55 remains draft and unmerged.


Live 1m monitoring also checks fresh Last Price before closed-candle deduplication: approaching and zone-touch states can update during the current candle, while a touch only arms the watcher. The touch candle is excluded; the first subsequent closed 1m candle must confirm follow-through beyond the touch candle's high (LONG) or low (SHORT). Invalidation breaks cancel immediately from fresh live price, with closed-candle OHLC as a second check. New same-candle LONG/SHORT tests cover these transitions; the latest code changes are awaiting a fresh regression and Codespaces sync.


## 17 December 2026 — current 1m forecast implementation status

The feature branch now contains the three-stage 1m forecast lifecycle in the existing MAIN pipeline, with structural/ATR target and invalidation, one-shot prepared/approaching/cancelled events, live Last Price zone-touch/invalidation checks, closed-candle pullback confirmation, persisted per-symbol accuracy counters and Telegram formatting. The final candidate still passes through existing MTF, 4/5-family, risk, structural SL/TP and Net RR gates; an unvalidated opposite 1m warning is context only and cannot veto the senior MTF direction. Focused run #259 on code commit ee35f64 passed 308 tests (10 skipped, 14 subtests); the Position Risk and Reversal rerun #318 is pending. The last confirmed Codespaces sync is 4e41d1e (compile and exact HEAD passed, but full pytest was not run); the latest branch sync/audit is queued. PR #55 remains draft/unmerged, main unchanged, and no production or profitability claim is made.


An unvalidated 1m counter-move cannot veto the senior MTF direction or suppress a final signal by itself. It only prevents that observation from creating a prepared entry zone; the separate confirmed forecast lifecycle and all existing final gates remain mandatory.


## Current scalping/Fibonacci policy amendment — 17 December 2026
The governing requirements are the current MASTER_TRADING_SPEC.md and MASTER_TRADING_SPEC.txt plus SIGNAL_ACCURACY_UPGRADE_SPEC.md/.txt. The existing deterministic 1m forecast lifecycle remains the single implementation. Fibonacci retracement 0.382/0.500/0.618/0.786 is now optional confluence refinement against an already selected confirmed structure/liquidity target (maximum separation 0.30 ATR); it never creates direction or target independently. Forecast records levels and confluence usage. Missing/ambiguous swings leave the structural forecast unchanged. No zone touch alone confirms a trade; closed-candle pullback and mandatory MTF/risk gates remain. New branch: feat/fibonacci-entry-forecast-upgrade. This change is under regression and market replay validation; do not claim profitability or predictive improvement until out-of-sample results are measured.


Fibonacci Extension context levels 1.272 and 1.618 are also exposed by the existing forecast when confirmed swing anchors and ATR validity checks are available. They are diagnostic potential objective/context references only: they cannot create a trade direction, forecast target, TP, or signal on their own. Structural/liquidity target selection and all entry confirmation/risk gates retain priority.

Telegram PREPARED ENTRY ZONE now carries Fibonacci diagnostics when available: selected Retracement Confluence ratio/price and Extension 1.272/1.618 context prices. Missing confluence is omitted rather than presented as a signal. Extension values are explicitly context-only; structure and mandatory pullback/MTF/risk validation remain authoritative.