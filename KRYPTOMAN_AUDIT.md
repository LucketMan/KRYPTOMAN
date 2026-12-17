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
KRYPTOMAN AUDIT — ТЕКУЩЕЕ ДОПОЛНЕНИЕ 17.12.2026
Нормативный источник: MASTER_TRADING_SPEC.md/.txt. Все более ранние MTF-описания ниже — исторический архив, не действующие правила.
- 5m задаёт направление; 15m обязательно подтверждает.
- 30m — обязательная структурная проверка: нейтральность допустима; подтверждённый противоположный BOS/CHoCH/MSS блокирует.
- 1h — риск-контекст; противоположное направление допускается при 4/5 семейств на каждом 5m/15m кадре плюс усиленных структурных и риск-фильтрах и прохождении остальных risk gates.
- 2h/4h — контекст без обязательной поддержки и автоматического veto; 1m — прогноз импульса и точка входа.
- Рабочая ветка fix/scalping-rules-final-alignment (также PR #55 head ref feat/1m-impulse-forecast-entry). Последний известный HEAD 501c65d7fab01c24f39aaaf431cf8aac1ae7614a: regression исправляет одну ошибку ожидания диагностического поля. Последний Position Risk and Reversal и Codespaces sync завершились успешно; focused regression ещё выполняется. Новый exact-HEAD полный аудит ещё не завершён; production-ready не заявляется.
---

KRYPTOMAN AUDIT — АКТУАЛЬНОЕ ДОПОЛНЕНИЕ 17.12.2026
Нормативный источник: MASTER_TRADING_SPEC.md/.txt (19 разделов). Исторические блоки далее — архив; для текущего статуса ориентироваться на последний успешный Codespaces Full Audit для exact HEAD. После документационного commit 5f5eff3 workflow #256 обнаружил несоответствие заголовков/контрольных терминов master MD/TXT; исправление выполняется отдельным commit, поэтому HEAD 5f5eff3 нельзя считать прошедшим полный аудит. На предыдущем HEAD 2954930 run #255 прошёл: 308 passed, 10 skipped, 14 subtests, compileall, import main, 66 файлов hash matched, 0 bytes cleanup. Открытые release gates: Telegram live, Supabase read-only/restart recovery, out-of-sample, Order Book equivalence, 24/7 soak.

---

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

# KRYPTOMAN source audit — 16 December 2026

## Scope
Reviewed the live working source branch `fix/position-risk-reversal` in `LucketMan/KRYPTOMAN`. The audit covered actual-fill confirmation, TP target geometry and event generation, position-monitor persistence, post-entry technical assessment, reversal-state progression, Telegram system-event routing, the unified MTF decision gate, controlling specifications, regression tests and the CI workflow.

## Confirmed defects and corrections

### 1. False TP_HIT immediately after opening a position
The scenario-fill path could retain a target already crossed relative to the user-reported actual fill and record `tpN_hit_at_confirmation`. The monitor could then compare the current Last Price with all stored targets and announce a TP immediately after registration. A stale/mismatched first quote could also appear to cross a target before the monitor had observed the unhit side.

Corrections:
- A target on the wrong side of the actual user-reported fill is never eligible for a TP_HIT alert.
- Targets already marked hit at confirmation or in the live position state are skipped.
- Each target is armed only after a fresh Last Price is observed on its unhit side; only a later quote crossing that level can emit TP_HIT.
- If the first quote is already beyond a target, the monitor does not claim that it observed a new TP crossing.
- A newly reached TP is marked hit in the position record so it cannot be announced again.

### 2. Position reversal assessment could use pre-entry evidence
The previous post-entry check accepted a 5m/15m candle that began before the actual fill but closed after it. The reversal snapshot key also included 1m updates, allowing position-state progression/clearing to react to a new 1m candle even when primary 5m/15m candles had not changed.

Corrections:
- Position reversal confirmation now requires 5m and 15m candles that began at or after the actual fill.
- Position reversal stages advance only on a new 5m/15m snapshot, not on 1m-only updates.
- A 1m-only observation cannot independently create or confirm a position reversal.
- Historical note: the earlier implementation delivered qualified 1m observations to Telegram. This behaviour was removed on 16 December 2026 after operator feedback; current policy is local audit logging only. The opposite-side 1m veto remains active internally.
- A confirmed opposite thesis queues only one position-linked opposite-direction scan; it does not place or reverse an exchange order.

### 3. Position monitor could crash while waiting for fresh post-entry candles
The normal state `POST_ENTRY_CONFIRMATION_PENDING` was produced before the required post-fill candles existed, but its interpretation string was missing. That caused a KeyError during technical reassessment.

Correction:
- Added an explicit safe interpretation for the pending state. The monitor can remain pending while waiting for fully post-entry 5m/15m candles.

## Signal-quality and MTF review
The unified scanner continues to require the configured 4-of-5 technical-family consensus, primary 5m/15m/30m agreement, 1h-or-4h support, opposing-CHoCH vetoes, mandatory timeframe coverage, and two distinct contiguous completed 5m closes. Before entry, 1m separately forecasts the counter-direction impulse, prepares the structural opposite-side entry zone, and confirms the later pullback; it does not vote in the five-family MTF direction consensus. After a user-confirmed fill, position reversal warnings still require new closed 5m/15m evidence. The daily frame remains context only. Deterministic regression tests do not establish historical predictive accuracy or guarantee profitable signals.

## Verification
- Python compilation of `main.py`, `emergency_risk.py`, and `telegram.py`: **PASS**.
- Full unittest discovery on code revision `850d57d45e4a72899ca4a2e973814b77efa3fb7a`: **PASS — 242 tests, 10 skipped**. Skipped tests are optional blockchain tests; blockchain remains disabled by default.
- Regression coverage includes TP first-quote arming and later crossing, wrong-side/already-passed targets, one-way TP hit state, post-fill candle eligibility, 1m-only reversal rejection, primary-timeframe reversal progression, local-only early 1m observation logging with Telegram gateway suppression, and the 4-of-5 MTF policy.
- Master Markdown/TXT specifications, logic-compliance document, README and this audit have been aligned with the corrected behavior.

## Not yet verified
- The repository branch has been updated, but synchronization of these files into the running Codespaces workspace has not yet been confirmed.
- The already-running Python process has not been restarted on this source revision.
- A live Telegram dry run against the active bot and a live Bybit public-market soak have not been performed.
- Historical/backtest signal-quality evaluation and sustained 24/7 stability remain release gates.

**Release status: NOT PRODUCTION-READY. Do not use the runtime for real-money decisions until the Codespaces files are synchronized, the process is restarted, and the TP/reversal behavior is manually verified.**


## 16 December 2026 — post-entry candle and TP false-alert hardening

The active branch `fix/position-risk-reversal` now requires:
- A fresh Last Price on the unhit side of each valid TP to arm that target, followed by a later fresh quote crossing the target. A first quote already beyond TP cannot generate an immediate TP hit.
- Actual-fill geometry validation and one-way hit flags remain mandatory.
- Reversal evidence candles must have opened at or after the actual fill. A candle that began before the fill is not post-entry evidence, even if it closed after entry.
- Reversal stage transitions require a new 5m/15m primary snapshot; 1m-only changes cannot advance, confirm, or clear the position reversal state.
- Historical behaviour (superseded 16 December 2026): a strong opposite-side 1m event was delivered to Telegram. Current behaviour is local audit/runtime logging only; the internal opposite-side veto still blocks a conflicting fresh LONG/SHORT candidate as NO TRADE.

GitHub Actions run `49777061148` on the active branch: **PASS** — Python compilation passed; **242 tests passed, 10 optional blockchain tests skipped**. This is offline verification only. The active Codespace has not yet been confirmed synchronized or restarted; no live Telegram/Bybit incident replay has been performed. Historical signal-quality review and a 24/7 soak test remain release gates.

**Runtime status: not yet verified in the active Codespace. Keep real entries disabled until synchronization and live checks are completed.**

## 16 December 2026 — full tracked-file audit and stronger pre-entry reversal veto

### Repository inventory
- Audited branch: `fix/position-risk-reversal`, then created isolated fix branch `fix/strong-opposite-1m-gate`.
- Tracked repository inventory at audit start: **50 files** — 32 Python files, 11 Markdown/TXT/requirements documents, 4 GitHub Actions workflows, 1 SQL migration, and 2 configuration/ignore files.
- All 11 Markdown/TXT/requirements documents were fetched and reviewed, including both master-spec copies, compliance matrix, README, migration/setup notes and prior audit.
- The master Markdown and TXT specifications had a wording mismatch in section 13; the plain-text copy was aligned. Table/heading presentation remains intentionally plain text.

### Additional signal-quality defect
The 1m early-event detector previously required at least two aligned families plus a separate structure/liquidity/Keltner/volume event. A strong three-family momentum turn could therefore be missed when the candle, RSI and MACD had already aligned but no separate structure/participation/volatility event had printed.

### Changes on `fix/strong-opposite-1m-gate`
- Added a second fail-closed 1m event path: at least three independent families, score margin >=1.0, a closed candle in the event direction, RSI >=55 for LONG / <=45 for SHORT, and MACD histogram confirming the same direction.
- Added a final Telegram-enqueue guard: a persisted active opposite-side 1m warning blocks a normal conflicting LONG/SHORT scenario even if an earlier quality gate did not carry the warning through. The position-linked reversal-only scan remains a separate permitted path.
- Added regression tests for strong 1m momentum detection without a structure event and for the final dispatch veto.
- Updated the controlling master Markdown/TXT specifications, logic-compliance document, README and compliance matrix to describe the actual thresholds and final veto.

### Verification and deployment boundary
- The previous active-branch CI run `49777061148` passed compilation and **242 tests, 10 skipped** before these additional changes.
- GitHub Actions run `49778897183` on the isolated patch branch: **PASS** — compilation passed; **244 tests passed, 10 skipped**. Both newly added regressions passed.
- After merge, GitHub Actions run `49779237810` on `fix/position-risk-reversal`: **PASS** — compilation passed; **244 tests passed, 10 skipped**.
- This GitHub audit does **not** prove the live Codespaces filesystem is synchronized. The running Codespace, already-running Python process, Telegram delivery order and the user's exact incident have not been directly inspected or replayed.
- No historical/backtest evaluation can prove future signal accuracy. The bot must not be described as guaranteed accurate or production-ready based only on offline tests.

**Current status: additional 1m reversal safeguards are merged into `fix/position-risk-reversal` and offline CI passed; Codespaces synchronization, process restart and live incident replay remain pending.**


## 2026-12-16 — Post-entry Take-Profit confirmation fix

### Defect found
- Scenario-linked position confirmation classified TP levels already crossed by the user's actual fill as `tp*_hit_at_confirmation=True`.
- The position record copied those flags into `tp*_hit`, so a target reached before the position existed could be treated as an earned TP.
- This contradicted the controlling rule that TP success requires a fresh post-entry LAST_PRICE observation on the unhit side followed by a later crossing.

### Fix merged
- Pre-entry target crossings are now stored only as `tp*_preentry_crossed` diagnostics.
- New confirmed positions always start with TP1/TP2/TP3 unhit.
- Legacy runtime records with `tp*_hit_at_confirmation` are migrated back to unhit state and must re-arm from the unhit side before a later crossing can generate TP_HIT.
- Added three focused regressions and updated the late-manual-fill compliance test.
- PR #8 merged into `fix/position-risk-reversal` at merge commit `f3d0f31702746b62dc29cf138b2ce62fc2f30878`.
- GitHub Actions run `49780330423`: **PASS** — compilation and full regression suite; 247 tests ran, 10 optional blockchain tests skipped.

### Deployment boundary
- The repository branch contains the fix. The user's live Codespace has not yet been confirmed synchronized, and its running process has not been restarted.
- TP success still means the market's public LAST_PRICE reached/crossed the target after a fresh unhit-side observation; it does not prove the user's exchange order was filled or closed.


## 16 December 2026 — fresh Codespaces snapshot review

The uploaded snapshot was created at **2026-12-16 13:36:37 UTC**.

### Workspace state
- The Codespaces Git working tree is on branch `main`, HEAD `da0822b223923bec133e16d222ef6f9401e4fd84`.
- The KRYPTOMAN source files are present in the workspace but appear as untracked files relative to that old bootstrap commit.
- `CODESPACES_APPLIED_FIX_MANIFEST.txt` reports that 46 files were copied from `fix/position-risk-reversal` at commit `011f3a20`.
- The latest verified post-entry TP correction is later: PR #8 merge `f3d0f31702746b62dc29cf138b2ce62fc2f30878`, CI run `49780330423` (247 tests passed, 10 optional blockchain tests skipped). Therefore the uploaded workspace manifest does not prove that the latest TP correction is present.

### Existing apply workflow caution
- The workspace contains an untracked `.github/workflows/apply-adaptation-to-codespaces.yml` targeting the older branch `kryptoman/adaptation`, not the current canonical `fix/position-risk-reversal`.
- Its hard-coded cleanup list includes audit/snapshot files and old module names. Do not execute that workflow unchanged against the current workspace.
- The snapshot also contains active Runner internals, `_work`, `externals`, `_diag` and runtime logs. These are not safe to delete while the self-hosted Runner may be using them.

### Actions taken
- Updated `README.md`, `SPEC_COMPLIANCE_MATRIX.md` and `TELEGRAM_SUPABASE_SETUP.md` to report the 247-test latest CI result and the older Codespaces snapshot revision.
- Added a guarded Codespaces apply workflow on the canonical branch and a main-branch trigger. It backs up the workspace, copies tracked project files, preserves secrets/databases/Runner state, and does not delete files or start MAIN.
- No workflow run for the new trigger is visible yet. Consequently, the live Codespaces workspace has **not** been confirmed synchronized. No cleanup or bot restart has been performed.

**Current release gate:** synchronize the latest `fix/position-risk-reversal` source into `/workspaces/KRYPTOMAN`, verify the apply workflow and local compilation/tests, then perform controlled Telegram/Bybit checks. Do not start real-money trading based solely on repository CI.


## 16 December 2026 — remove non-actionable 1m Telegram notifications

- Operator requirement: no standalone 1m EARLY WARNING / DEVELOPING REVERSAL messages in Telegram. These are market observations, not actionable entry signals, and were creating notification noise.
- `main.py` `_emit_early_market_warnings()` now persists 1m event state and local audit records only; it reports `warnings_queued=0` and does not enqueue a Telegram message.
- `telegram.py` `send_system_event()` has a second fail-closed guard: `MARKET_EARLY_WARNING` returns `SUPPRESSED_NON_ACTIONABLE_EARLY_OBSERVATION` before message formatting or queue insertion.
- Regression tests in `test_signal_safety_regressions.py`, `test_telegram_event_regression.py` and `test_spec_compliance.py` assert local logging, zero queueing, and gateway suppression.
- The internal opposite-side 1m veto remains active before normal LONG/SHORT Telegram scenario enqueue; only the noisy standalone observation notification is disabled. Open-position reversal logic still relies on fresh closed 5m/15m evidence.
- `MASTER_TRADING_SPEC.md` and `MASTER_TRADING_SPEC.txt` now state the same policy. `MASTER_TRADING_LOGIC_COMPLIANCE.md`, `SPEC_COMPLIANCE_MATRIX.md` and `README.md` were aligned; no current normative document authorizes sending 1m early observations to Telegram.
- Verified Codespaces finalization run [49818857743](https://github.com/LucketMan/KRYPTOMAN/actions/runs/49818857743): workspace synchronized to `main` commit `d33ba8aa9d67a594d25338297f40b843225f2f68`; compilation passed; 237 tests passed, 10 skipped, 14 subtests passed; Telegram and Supabase read-only preflight both returned exit code 0.
- Remaining limitation: a previously claimed Telegram message cannot be recalled. The running bot must be restarted to load the synchronized code; historical signal quality and live 24/7 behaviour are not certified by offline tests.


## 16-Dec-2026 — Strong impulse signal-quality hardening (offline regression PASS)

The repeated user-reported failure mode is a short counter-move being promoted to SHORT shortly before a materially larger move in the opposite direction. This is a signal-quality defect, not a Telegram wording issue. The following fail-closed gates were added on branch `fix/strong-impulse-signal-quality`:

- MTF weights were rebalanced: 5m/15m reduced; 1h/2h/4h increased.
- A candidate now needs support from at least two available senior frames among 1h/2h/4h, including 1h or 4h. Two senior frames against the candidate veto the scenario.
- Both closed 5m and 15m frames must independently confirm Trend, Momentum and Participation in the same direction. Missing diagnostics or neutral/opposing confirmation returns NO TRADE.
- Existing 5m/15m/30m agreement, four-of-five family consensus, two closed 5m temporal confirmations, CHoCH vetoes, structural Entry/SL/TP and cost checks remain in force.
- Regression tests were updated for the stricter senior-frame and synchronized-impulse requirements.

This is a quality filter, not a forecast guarantee. It deliberately reduces signal frequency and may miss some fast reversals. GitHub Actions run `49823612461` passed Python compilation, undefined-name checks and 249 offline regression tests (10 optional skipped). The branch is not merged to main or applied to the active Codespace. Historical replay of the XAUUSDT and BARDUSDT incidents is still required before production use.


## 16-Dec-2026 — Active Codespace strong-impulse deployment and audit

- PR #13 merged into `main`; the strong-impulse gates are now the controlling source.
- Codespaces apply run `49825502757` copied 52 source/documentation files, compiled core Python modules, and passed 239 tests (10 skipped, 14 subtests).
- A subsequent apply run `49825699402` synchronized the finalizer safety change; compilation and the full root test suite passed again.
- Full live Codespaces audit run `49825537053`: 0 missing reference files; one temporary difference was the finalizer workflow, subsequently synchronized by run `49825699402`. It found 16 Markdown/TXT documents; the master MD and TXT specs each had 102 lines. Compile exit 0, root tests 239 passed / 10 skipped / 14 subtests, MAIN import PASS.
- Audit identified 591 additional workspace files, predominantly self-hosted Runner binaries/diagnostics, local SQLite databases, append-only logs, runtime state and generated manifests. These were not deleted because they are runner infrastructure or user/runtime data. Only generated Python/test caches were cleaned. The two explicitly identified obsolete bootstrap artifacts were removed only after exact marker/path verification.
- Automatic hard-reset finalizer was disabled; its workflow remains manual-only. This avoids races where a stale expected commit could abort a concurrent Codespaces synchronization.
- The active Codespace was synchronized from `main`; the bot was not started. Historical replay for XAUUSDT/BARDUSDT, Telegram live delivery, live price-path quality and sustained 24/7 stability remain unverified. Passing offline tests do not certify profitability or production readiness.


## 2026-12-16 — TP1 achievement notification correction

- Intermediate `PROFIT_MILESTONE` events are suppressed by the position Telegram event filter; an R-multiple milestone is not reported as an achieved trading target.
- The Telegram fallback label explicitly states that a profit milestone is not TP1.
- The specification defines TP1 achievement only as a fresh post-entry Last Price crossing of the TP1 level in the trade direction. A first monitoring quote already beyond TP1 does not prove a new crossing.
- This confirms market-price level crossing only; it does not claim that an exchange order filled or that profit was realized.
- Regression workflow passed after the filter and self-test expectation update. Codespaces synchronization of this correction is pending its apply workflow.


## 2026-12-16 — full Codespaces synchronization audit

- Full audit run [49828353119](https://github.com/LucketMan/KRYPTOMAN/actions/runs/49828353119) completed successfully against `main`.
- Repository inventory: 58 tracked tree entries. Live workspace inventory: 657 safe-to-list files after excluding secrets and selected runner internals.
- Reference comparison: 0 missing files; 1 differing file (`.github/workflows/full-codespaces-audit.yml`), which had been edited immediately before this audit. The workspace Git checkout reported `main...origin/main [behind 3]`; this is a commit-history difference and must not be repaired with a blind hard reset.
- Python compile passed; MAIN import passed; root regression suite passed: 239 passed, 10 skipped, 14 subtests. Master Markdown/TXT specs both have 111 lines.
- 601 untracked/extra workspace files were identified. They are predominantly Runner binaries and diagnostics, local databases, logs, lock/runtime state, `temporary operator log` and generated manifests. They were preserved because the audit cannot safely classify them as disposable. Duplicate content mostly belongs to Runner support files, logs and lock files.
- Added `_diag/` to `.gitignore` so Runner diagnostics are not accidentally committed. A follow-up apply is required after the README, ignore rule and apply-workflow trigger updates to make the repository and workspace content match again.
- No live bot process was started or stopped; no database, user log, secret or Runner component was deleted.


## 16 December 2026 — suppress premature open-position reversal alerts

- Operator requirement: Telegram must not announce EARLY or DEVELOPING reversal stages, and must not suggest closing a position when the market is merely unclear or one timeframe/indicator turns against the trade.
- Root cause found in the active code: `_filter_position_telegram_events()` allowed `REVERSAL_WARNING` at the DEVELOPING stage and passed `EXIT_WARNING` even when the market state was `MARKET_UNCLEAR`. The monitor also converted a thesis transition to MARKET_UNCLEAR into an EXIT_WARNING event.
- Corrected MAIN: only the position reversal state machine's `CONFIRMED` transition can pass `REVERSAL_WARNING`; EARLY, DEVELOPING and CANCELLED are internal only. Removed the MARKET_UNCLEAR-to-exit-notification path.
- Added a second fail-closed gate in `telegram.py`: EARLY_REVERSAL_WARNING and EXIT_WARNING are rejected; REVERSAL_WARNING requires `reversal_stage=CONFIRMED`, `technical_assessment.state=OPPOSITE_CONFIRMED`, and fresh post-entry 5m/15m confirmation.
- Updated `test_signal_safety_regressions.py`, `test_telegram_event_regression.py`, the controlling MD/TXT specifications, compliance document and compliance matrix.
- GitHub Actions run [49843567085](https://github.com/LucketMan/KRYPTOMAN/actions/runs/49843567085): **PASS** — compilation and undefined-name checks passed; 251 tests passed, 10 optional tests skipped.
- This verifies offline logic only. Historical signal replay, live Telegram delivery and active Codespace synchronization/restart remain unverified. No signal can be guaranteed to reach TP1; production readiness remains unverified.


## 16 December 2026 — final confirmed-reversal hardening and Codespaces apply

- PR #14, **KRYPTOMAN: precision, strict signals and confirmed-only reversal alerts**, was merged into `main` at merge commit `08815a0c6865e6c78ad5600514b91ad047abbc76`.
- The final reversal policy is enforced twice: MAIN sends only `REVERSAL_WARNING` when the staged state is `CONFIRMED`; the Telegram gateway independently requires `reversal_stage=CONFIRMED`, `technical_assessment.state=OPPOSITE_CONFIRMED` and `post_entry_confirmation_ready=true`. EARLY, DEVELOPING, MARKET_UNCLEAR and cancelled states are not exit notifications. The MARKET_UNCLEAR-to-exit path was removed.
- GitHub Actions regression run [49844252739](https://github.com/LucketMan/KRYPTOMAN/actions/runs/49844252739): **PASS** — core compilation, undefined-name checks and **251 tests passed, 10 optional blockchain tests skipped**.
- Codespaces apply run [49844252551](https://github.com/LucketMan/KRYPTOMAN/actions/runs/49844252551): **PASS** — copied 52 tracked project files from merge commit `08815a0c6865e6c78ad5600514b91ad047abbc76` into `/workspaces/KRYPTOMAN`, compiled core modules and passed **241 tests, 10 skipped, 14 subtests**. A backup was created at `/workspaces/KRYPTOMAN_BACKUP_before_sync_49844252551`.
- The Codespaces workflow inspected running KRYPTOMAN processes/services and found none; it did not start or stop the bot. Secrets, local databases, logs and self-hosted Runner internals were preserved.
- The master Markdown and TXT specifications both contain 113 lines. Their prose requirements are aligned; Markdown table syntax is represented as plain text in the TXT version.
- **Still not verified:** live Telegram delivery after this revision, replay of the user's XAUUSDT/BARDUSDT incidents, historical/backtest TP1-before-SL statistics, fresh Supabase connectivity on this exact revision, and sustained 24/7 operation. Passing offline tests does not guarantee TP1 or certify production readiness.


## 16 December 2026 — final Telegram precision and Codespaces verification

- PR #15 merged as commit `11ee2d594cd2c91e42616b903d66f38e213b92fa`.
- Telegram signal cards now format Entry Zone, SL and TP1-TP3 with up to 10 decimal places instead of Python's default six significant digits. This prevents low-priced contracts from displaying collapsed or ambiguous levels.
- Regression `test_telegram_signal_prices_preserve_low_price_precision` verifies 1000PEPEUSDT Entry Zone `0.003536 – 0.003538`, SL and all three TPs.
- Restored the emergency market-activity risk paragraph in `MASTER_TRADING_SPEC.txt`; MD and TXT now express the same reversal and emergency-risk policy. Both master specifications are dated 16 December 2026.
- GitHub Actions run [49844882448](https://github.com/LucketMan/KRYPTOMAN/actions/runs/49844882448): **PASS** — compilation and undefined-name checks passed; 252 tests passed, 10 optional tests skipped.
- Codespaces apply run [49845015154](https://github.com/LucketMan/KRYPTOMAN/actions/runs/49845015154): **PASS** — 52 tracked files copied from the merged main commit, core compilation passed, 242 tests passed, 10 skipped, 14 subtests passed. A pre-sync backup was created.
- Process inspection found no active KRYPTOMAN Python bot process or system service. No bot process was stopped or started.
- No tracked project file was deleted: the 52-file tree consists of active runtime modules, tests, migration/schema, docs and workflows. Runner internals, local databases, logs, secrets and unknown workspace files were preserved.
- Remaining release gates: historical/backtest signal replay, live Telegram delivery verification and sustained 24/7 soak test. Offline tests cannot guarantee TP1 or profitability.


## 16 December 2026 — preserve post-fill entry-quality warning

- A final gateway review found that suppressing all `EXIT_WARNING` events also suppressed a separate, valid warning emitted when the user's actual fill differs from the planned entry/SL/TP geometry.
- MAIN now emits this case as `ENTRY_QUALITY_WARNING`, not as a reversal-related `EXIT_WARNING`.
- Telegram has a dedicated event priority/title for `ENTRY_QUALITY_WARNING`; the fail-closed reversal gate continues to reject `EARLY_REVERSAL_WARNING` and `EXIT_WARNING`, and accepts `REVERSAL_WARNING` only with CONFIRMED + OPPOSITE_CONFIRMED post-entry MTF evidence.
- Added a gateway regression ensuring entry-quality warnings remain deliverable.


## 16 December 2026 — final PR #17 verification and Codespaces sync

- PR #17 merged as `e7251c1293091da4a773a002512b254c1dc9d59a`.
- GitHub Actions run [49847102569](https://github.com/LucketMan/KRYPTOMAN/actions/runs/49847102569): **PASS** — compile and undefined-name checks passed; 254 tests passed, 10 optional tests skipped.
- Codespaces apply run [49847270591](https://github.com/LucketMan/KRYPTOMAN/actions/runs/49847270591): **PASS** — 52 tracked files copied from the exact merged `main` commit; core modules compiled; 244 passed, 10 skipped, 14 subtests passed. Backup created at `/workspaces/KRYPTOMAN_BACKUP_before_sync_49847270591`.
- The bot process/service inspection returned no running KRYPTOMAN process or service. The workflow did not start or stop a bot.
- The confirmation-button recovery diagnostic now distinguishes already-attached keyboards, legacy sent cards without markup, and cards not marked SENT. It never sends a detached legacy keyboard.
- No tracked project files were deleted. The workspace's runner internals, databases, logs, secrets and unknown files remain preserved.
- Remaining unverified: historical signal replay/backtest quality, live Telegram event delivery and sustained 24/7 operation. Offline tests do not guarantee TP1 or profitability.

## 2026-12-16 — synchronized 5m/15m opposite-impulse veto merged

### Change
- PR #18 (`fix/primary-reversal-impulse-veto`) was reviewed and squash-merged into `main` as commit `cee50187a30ec8786e3ab154e665a0a1918de588`.
- `main.py` now carries per-frame price, EMA20/EMA50, RSI14, MACD histogram and Supertrend direction into the unified 5m/15m diagnostics.
- The signal-quality gate rejects a candidate when BOTH closed primary frames show price/EMA and MACD evidence against the candidate, plus at least one independent confirmation (EMA alignment, RSI regime or Supertrend). The rule is symmetric for LONG and SHORT and resolves to NO TRADE; it does not force the opposite side.
- Two symmetric regression tests were added to `test_signal_safety_regressions.py`.

### Verification
- GitHub Actions run `49852550110`: **PASS**. Checkout, dependency installation, core compilation, Ruff undefined-name checks and the complete unittest discovery step all completed successfully.
- Merge commit: `cee50187a30ec8786e3ab154e665a0a1918de588`.

### Remaining release gates — NOT VERIFIED by this change
- This patch addresses only one countertrend-signal failure mode. It does not certify the complete decision pipeline, entry revalidation, actual-fill handling, all Entry/SL/TP paths, monitor lifecycle, or the QQQUSDT historical replay.
- The active Codespaces workspace has not yet been confirmed synchronized to the merge commit. The Codespaces apply workflow must complete successfully and its manifest/commit must be checked before claiming synchronization.
- The user's requested 3m and 6h role descriptions differ from the repository's currently documented eight-frame configuration (1m, 5m, 15m, 30m, 1h, 2h, 4h, 1d). Do not silently add or remove timeframes; reconcile the controlling specification with the actual configured set before changing runtime configuration.
- Historical/backtest signal quality, live Telegram/Bybit replay and sustained 24/7 soak remain unverified. No production-readiness claim is permitted.

**Release status: NOT PRODUCTION-CERTIFIED. Keep real-money execution disabled.**

## 16 December 2026 — unified final decision gate merged

### Defect
The signal-quality function could return a rejected candidate while leaving its nested profitability scenario marked approved. The Telegram gateway also required the top-level and scenario approvals, so this was an inconsistent internal state rather than proof that a rejected signal had been delivered.

### Correction
- PR #19 merged into `main` as `0d9f0f043da5667a0cf67b75f82903bdb2988997`.
- When the mandatory signal-quality decision rejects a candidate, the nested scenario is now also forced to `approved=false`, `signal_approved=false`, and `scenario_status=REJECTED`.
- Rejection reasons are retained and deduplicated.
- Both bullish and bearish opposite-impulse regression cases now assert that a rejected candidate cannot retain an approved scenario.
- GitHub Actions run `49856001686` for PR #19 completed successfully (compile, undefined-name checks and full unittest discovery).

### Deployment
- The merge commit is in GitHub `main`.
- Codespaces apply must now be run against this merge commit and its resulting manifest/test output checked. Earlier successful apply runs were against the preceding commit and do not prove this merge is present in the workspace.
- Do not claim active Codespaces synchronization until the apply run explicitly reports commit `0d9f0f043da5667a0cf67b75f82903bdb2988997` and passes its offline tests.

### Remaining release gates
- Full QQQUSDT historical replay from the supplied 16 December 2026 log is not yet demonstrated.
- All 12 requested scenario classes have not yet been individually evidenced in test reports.
- Historical signal accuracy, drawdown, TP/SL distribution and sustained 24/7 stability are not established by unit tests.
- Actual exchange fill remains distinct from user-confirmed tracking; no exchange execution is enabled.

**Release status: NOT PRODUCTION-CERTIFIED. Keep real-money execution disabled.**


## 16 December 2026 — complete live Codespaces workspace audit and Git finalization

- Full audit workflow run [49857326805](https://github.com/LucketMan/KRYPTOMAN/actions/runs/49857326805) inspected the live workspace on runner `codespaces-696613`. At audit time, every tracked source file from GitHub was present (MISSING 0); only the audit workflow file differed because it had just been edited to launch the audit. The workspace Git branch was three commits behind and 17 tracked paths reflected newer copied source; this was a Git metadata lag, not missing source.
- Live compilation passed; `main.py` imported successfully; offline tests passed: **246 passed, 10 skipped, 14 subtests**.
- The master Markdown/TXT copies were compared: both had 120 lines and matching counts for LONG, SHORT, NO TRADE, TP1-TP3, required timeframe names, Last Price and reversal terms. Their presentation differs only where Markdown formatting is used.
- The live workspace contained local runtime state, SQLite databases, news archive, logs, runner binaries/diagnostics and the operator's `temporary operator log` log (about 5.3 MB). These were preserved, not treated as source files or deleted. Generated Python/test caches were safely removed by the audit workflow.
- Git finalization run [49857780889](https://github.com/LucketMan/KRYPTOMAN/actions/runs/49857780889) created a pre-finalization backup, moved Codespaces `main` to commit `6a8f478a7b7e0b4152795e9bf9dca71b2a95a042`, and confirmed a clean tracked working tree. The three local files `temporary operator log`, `CODESPACES_APPLIED_FIX_MANIFEST.txt` and `KRYPTOMAN_CODESPACE_VERIFICATION.txt` remained untracked and were preserved.
- Read-only live checks passed: Telegram bot identity/private destination; Supabase PostgreSQL connection, required `knowledge_memory` and `market_observations` columns, and read permissions. No database data was changed.
- The final post-sync compile and regression suite passed again: **246 passed, 10 skipped, 14 subtests**. No bot process was started and no exchange orders were placed.
- Local Codespaces logs, generated reports and `temporary operator log` are now ignored by Git to prevent accidental commits. No runtime database, market log or user diagnostic file was deleted.

**Release status remains NOT PRODUCTION-CERTIFIED.** Historical QQQUSDT replay, predictive signal-quality statistics, controlled live Telegram/Bybit incident replay and sustained 24/7 soak remain outstanding. Offline checks and configuration preflights do not prove profitable signals.


## Current verified state — 16 December 2026 (supersedes earlier deployment-status notes)

- PR #23, `Distinguish neutral 5m/15m participation from missing diagnostics`, is merged into `main` at `7ed7c533970ca01ef604dea450faa18407215570`.
- The fix records valid but weak/non-directional participation as NEUTRAL without creating a directional vote. Missing/invalid participation inputs remain absent and fail closed; neutral cannot satisfy the required 5m/15m same-side participation gate.
- GitHub Actions run [49876190354](https://github.com/LucketMan/KRYPTOMAN/actions/runs/49876190354) passed core compilation, undefined-name checks and 263 tests; 10 optional blockchain tests were skipped.
- Codespaces apply run [49876324319](https://github.com/LucketMan/KRYPTOMAN/actions/runs/49876324319) is queued. Workspace synchronization is NOT YET VERIFIED. Inspect the run's backup path, applied commit manifest, compile/test results and final Git status before claiming it is synchronized.
- The separate Codespaces snapshot run [49876269607](https://github.com/LucketMan/KRYPTOMAN/actions/runs/49876269607) targets the `port/kryptoman-full-source` working branch; it is not evidence that the canonical `main` source has been applied.
- The current patch does not prove that the historical QQQUSDT SHORT was correct or profitable. Historical replay, predictive performance statistics, live Telegram/Bybit incident replay and 24/7 soak remain release gates.
- No live trade, exchange order, Telegram test message or database write was performed by this regression run. Keep real-money use disabled until the remaining release gates pass.

Earlier dated entries below are retained as historical audit records; their branch names, test counts and deployment states are not current status.


## Latest repository and Codespaces audit status — 16 December 2026

- Canonical `main` is at `cf5253a8160d206fbd8e3a2ce6024116af879e88` after PR #23 (logic) and PR #26 (documentation) were merged.
- PR #23 regression: compilation and undefined-name checks passed; 263 tests passed, 10 optional blockchain tests skipped. PR #26 documentation-only regression also passed.
- A subsequent source commit `daca42f88514da8739438befd16dc626660d481d` improved three-cycle live-validation reporting: neutral participation state, correct symbol/candidate counts, and verification of three distinct closed 5m candles without changing trading gates.
- Codespaces apply run [49876962362](https://github.com/LucketMan/KRYPTOMAN/actions/runs/49876962362) is queued for the current main revision. The prior fresh Bybit validation run 49874298976 completed with a report-checker failure; details are recorded below. Revalidation run 49876774398 and current-main Codespaces apply run 49876962362 are queued.
- The repository contains 54 tracked files, including 9 Markdown documents, 1 master specification TXT, and requirements.txt. This is a repository inventory only; the live Codespace may contain additional runtime TXT/MD files.
- No live Codespaces inventory, document comparison against the live workspace, final Git status, or apply manifest has yet been obtained in this audit cycle. Do not mark workspace sync or cleanup complete.
- Preserve user data, logs, SQLite/Supabase state, credentials, Runner files and backups. Delete only files identified as generated caches or confirmed obsolete artifacts with exact evidence.
- Historical QQQUSDT replay, predictive performance, live Telegram/Bybit incident replay and 24/7 soak remain unverified. Production certification remains withheld.


## Fresh Bybit validation result — run 49874298976

The three-cycle public-Bybit dry run completed with a validation failure, not a trading signal failure: 30 unified reports were captured across three cycles, but the report validator incorrectly flagged duplicate symbols across different cycles and the top-level candidate summary did not match the per-cycle candidate counts. No candidate was approved; no Telegram notification or exchange order was sent. The report artifact is attached to run 49874298976. Source commit `daca42f88514da8739438befd16dc626660d481d` corrects per-cycle symbol/candidate accounting and checks three distinct closed 5m timestamps. Revalidation run [49876774398](https://github.com/LucketMan/KRYPTOMAN/actions/runs/49876774398) is queued; its result must be inspected before treating the three-cycle validation as passed.


## Latest audit update — 16 December 2026

- Current canonical main: `4696fde34947c1a0f5838ebfab0247840b4f55b4`.
- PR #23 participation diagnostics and PR #26 documentation alignment are merged. PR #28 is merged: preliminary timeframe-local warnings are preserved separately and cannot contradict a confirmed unified MTF decision; valid volume/source/senior-context warnings remain. PR #29 is merged: numeric timeframe settings are normalized to labels before coverage validation.
- Latest main regression run [49878242427](https://github.com/LucketMan/KRYPTOMAN/actions/runs/49878242427) passed. Latest three-cycle public-Bybit validation [49878242401](https://github.com/LucketMan/KRYPTOMAN/actions/runs/49878242401) is queued.
- Codespaces apply run [49878650342](https://github.com/LucketMan/KRYPTOMAN/actions/runs/49878650342) is queued for current main. It has not yet run on the self-hosted Codespaces runner.
- Repository source inventory: 54 tracked files, 9 Markdown documents and 1 master specification TXT (plus requirements.txt). Live Codespace inventory, extra runtime files, MD/TXT comparison, final Git status and sync manifest remain unverified.
- Run 49874298976 failed only its report-validation step: cross-cycle repeated symbols were incorrectly flagged and aggregate candidate counts did not reconcile. No signals were approved, no Telegram notifications were sent and no orders were placed. The corrected report logic is in main; revalidation remains queued.
- Preserve user logs, SQLite/Supabase state, credentials, Runner files and backups. No unknown file is to be deleted without exact identification and backup.
- Historical QQQUSDT replay, predictive performance, live event replay and 24/7 soak remain unverified. Production certification remains withheld.


## Historical QQQUSDT SHORT incident — log evidence and open review

The supplied 1 (8).txt records a QQQUSDT 5m SHORT approved and queued to Telegram. The scenario used entry 631.33, stop 631.90, TP1 628.82, TP2 626.97 and TP3 624.57, with reported reward/risk 1.6024. The log later records QQQUSDT SHORT SL_HIT at Mark 632.51. At approval, the report also contained a warning that the long/short account ratio (1.58398) was bullish against the SHORT bias and a weak-volume warning; the 5m family map showed market structure LONG while the unified MTF family consensus was SHORT. The report's higher-timeframe map had 1h NEUTRAL and 2h/4h SHORT, with the required 5m/15m/30m direction aligned.

This confirms a real losing signal and identifies a concrete review point: the opposing derivatives-ratio warning was non-blocking. The log excerpt does not provide a complete user fill/position-event chronology or enough post-entry candles to prove whether a stricter derivatives veto would have prevented the loss without suppressing valid setups. Do not silently change the threshold based on one trade. Replay the full sequence and add regression cases before changing this gate. The older preliminary WATCH/NO TRADE warning also appeared in the final warning list; the later unified-warning-scope fix separates preliminary warnings from final warnings.


## CURRENT AUDIT STATUS — 16 DECEMBER 2026

Repository audit/workflow revision: de598570428eab2081dca729bf55be7e604925f1 (PR #43 merged). Runtime source revision: e936f153f28b784f3a2c2bcc18666c7188aa485c; this revision preserves preliminary-warning diagnostics and does not change directional or quality thresholds.

- Latest main regression run 49882198197: compilation and undefined-name checks passed; 267 tests passed, 10 skipped. PR #43 regression run 49882704231 also passed all 267 tests (10 skipped).
- Latest self-hosted fresh Bybit validation run 49876774398: PASS for pipeline invariants on runtime revision 4696fde34947c1a0f5838ebfab0247840b4f55b4. Three cycles × 10 symbols = 30 unified reports; three distinct closed 5m timestamps; six directional candidate observations; two final approvals (SOXLUSDT LONG and SOXSUSDT SHORT); 28 rejected/NO TRADE; zero reported violations. Telegram delivery and exchange orders were disabled. This validates pipeline operation on that sample, not profitability or future signal accuracy.
- The live validation above predates runtime revision e936f15. A new self-hosted validation is configured to run after Codespaces finalization and has not yet completed on the latest source.
- Hosted Bybit validation run 49882198035: FAIL before symbol analysis in all three cycles; Bybit public dynamic-universe request returned HTTP 403, producing zero reports. This is an external-access failure, not a trading-logic pass/fail. A fixed-symbol fallback remains prohibited.
- Latest Codespaces apply run 49883657468 is queued for repository revision de598570. Finalization, live source-hash comparison, full Codespaces inventory, post-sync compile/tests, MD/TXT parity report and final Git status are still pending. Do not claim workspace synchronization until those checks finish.
- Snapshot run 49876269607 copied 49 safe files, but its manifest records old applied source 080d5565e9435614287e40bcd62e868d9417025e. The snapshot branch is not authoritative and must not be merged over main; the stale-snapshot guard is now in place.
- Repository inventory: 55 tracked files, including 9 Markdown documents and 1 master-spec TXT (requirements.txt is a dependency file, not a second specification). The Markdown/TXT master specifications have matching numbered sections and required trading concepts; the full Codespaces audit enforces this parity.
- Preserve databases, logs, ignored files, credentials, Runner internals, user-created files and backups. The audit reports protected runtime-directory counts without exposing their contents. Remove only generated caches and individually confirmed obsolete artifacts; do not delete unknown files.
- Historical QQQUSDT replay, out-of-sample predictive performance, live Telegram/Bybit incident replay and 24/7 soak remain NOT VERIFIED. Production certification remains withheld.

Earlier dated status blocks are historical records. This is the current authoritative status until a newer verified update supersedes it.

## CURRENT AUDIT STATUS — 17 DECEMBER 2026

Canonical GitHub main commit: faa6e450cc7d54b6f81d872f55ff30bebd229bb6.
Codespaces finalization run 50009253567 completed successfully: the live workspace was fast-forwarded to current main, its HEAD matched the repository, and the tracked working tree was clean. The run preserved the untracked artifacts/ directory and backups, removed only confirmed obsolete workflow copies and the legacy KRYPTONITE archive, and did not start or stop KRYPTOMAN.
Post-sync compileall and offline regression suite passed: 257 passed, 10 skipped, 14 subtests. Read-only Telegram identity/private-destination and Supabase connection/schema/read-permission preflights passed without sending a Telegram message or modifying database data.
The full live audit run 50009342516 is still QUEUED. Fresh Codespaces snapshot runs 50009595335 and 50010255406 are also QUEUED; no new artifact has yet been produced after the latest synchronization.
Last available snapshot: run 49876269607, artifact 17036288057, captured 16 December 2026. Its source compiles and its offline unittest suite passes: 262 passed, 10 skipped. Comparing the snapshot's 42 shared tracked source/test/document files against current main gives 28 exact Git-blob matches and 14 differences, with no missing shared paths. This proves that artifact is older than current main and must not be used as the current live-workspace hash audit.
The old snapshot contains separate operator logs operator diagnostic logs. Both were preserved; neither is source code or a proven disposable duplicate. No credential, runner, service, database, backup or user-log files were deleted during this audit.
Master trading spec Markdown/TXT copies carry the same policy and current-status text; TXT numbered sections use explicit РАЗДЕЛ/ПОДРАЗДЕЛ labels for the audit validator. No filter was loosened and no trading thresholds were changed as a result of offline tests.
Still NOT VERIFIED: full current Codespaces safe-file inventory/hash parity from a fresh artifact, historical QQQUSDT loss replay, predictive signal-quality and TP1-before-SL statistics, controlled live Telegram/Bybit incident replay, fresh market validation (the hosted attempt failed before analysis with Bybit HTTP 403), 24/7 soak, and legacy Order Book score equivalence.
No real-money execution or production certification is approved. Do not start MAIN until remaining release gates are complete.


## CURRENT AUDIT STATUS — 17 DECEMBER 2026 (LIVE UPDATE)

- Canonical GitHub `main` is commit `383c6d6d4e3f70d96dc1942fda93f7c35145b343`. The diff from its immediate audited parent `239af35672120bcc5c02f63a6907e1fbe4281c5a` is workflow-only; no trading/runtime source, tests, or trading thresholds changed in that commit.
- Full Codespaces audit run `50011428980` and Codespaces apply/sync run `50011488318` are queued. Latest snapshot run `50012558374` is also queued on the self-hosted Linux x64 runner; GitHub has not assigned a runner (runner ID 0, no runner name/steps). Therefore there is no fresh snapshot artifact and current Codespaces-to-main exact file/hash parity is NOT VERIFIED.
- The prior completed audit `50011310186` was on parent commit `239af356`: it reported safe source hashes MISSING 0 / DIFFERENT 0, clean tracked worktree, compile/import pass, and 257 passed / 10 skipped / 14 subtests. It is not a new verification of commit `383c6d6` or the current live workspace.
- Master spec Markdown and TXT are present and contain matching controlling trading rules; both include older status history. This entry supersedes earlier workspace/snapshot status claims for 17 December. Do not treat queued jobs as completed, and do not claim the Codespace has been changed by this chat until an apply run or fresh artifact proves it.
- Current release gates remain open: fresh workspace inventory/hash parity, fresh post-sync tests, historical QQQUSDT loss replay, measured signal quality and TP1-before-SL statistics, controlled live Telegram/Bybit incident replay, successful fresh market validation, sustained 24/7 soak, and Order Book legacy-score equivalence. No production certification; do not start MAIN for real-money decisions.


## Repository revision clarification — 17 December 2026

The trading/runtime source baseline audited here is commit 383c6d6d4e3f70d96dc1942fda93f7c35145b343. The subsequent audit-status documentation commits change documentation only; they do not alter Python runtime code, tests, trading logic or thresholds. GitHub main now contains those documentation updates. The self-hosted Codespaces audit/apply/snapshot jobs remain queued and the live workspace is not yet verified against the updated repository.

## CURRENT AUDIT UPDATE — 17 DECEMBER 2026 (FRESH CODESPACE CAPTURE + FIXES)

- Fresh Codespaces snapshot run 50013782568 succeeded; artifact 17095518973 (18.2 MB, 71 files). It captured live Codespace HEAD 239af35672120bcc5c02f63a6907e1fbe4281c5a while origin/main was 847f1565b9559a173abf5668037840ef60cd2f3b; workspace was 9 commits behind and had modified workflow/docs plus untracked artifacts. Exact parity with current main is NOT VERIFIED.
- The first snapshot artifact (run 50013236151, 44.8 MB, 332 files) included Codespaces host/runtime bin contents. Snapshot workflow was corrected to exclude root bin and now rebuilds its destination from scratch. A further privacy fix excludes runtime data/logs/backups/artifacts, SQLite/DB/lock/log files, operator diagnostic logs and runtime state from the public snapshot branch. These exclusions preserve the files in live Codespace; they only prevent publishing local runtime/user data. Cleanup snapshot run 50014372298 is queued, so removal from the public snapshot branch is not yet verified.
- Log temporary operator log audit found a QQQUSDT SHORT candidate at 631.26 approved despite a LONG market-structure family on closed 5m and a warning that structure did not confirm the direction; the tracked position later reported SL_HIT at 632.51. Runtime gate added: opposing market-structure family on either closed primary 5m/15m frame blocks the new candidate (NO TRADE). A targeted regression reproducing this conflict was added.
- Structural Stop Loss minimum was widened from 0.35 ATR to 0.75 ATR while keeping the stop anchored to a real structural invalidation pivot. This addresses stops placed too close to ordinary candle noise without loosening entry/confirmation filters.
- Regression runs 50014214930 and 50014231012 completed SUCCESS on the updated runtime. The captured older Codespace source separately passed compileall and 267 unittest cases, with 10 optional skips. Full current main test-suite and live Codespace hash parity still await the latest apply/audit workflow.
- temporary operator log contains early/developing observation records; these are local diagnostics, not proof of Telegram delivery. Telegram gateway regression tests cover suppression of early/developing/conflicting reversal events.
- NOT VERIFIED: current Codespace exact file/hash parity after sync, full audit on the latest applied commit, fresh live-market validation (current hosted dry-run still in progress; prior attempt returned Bybit HTTP 403), historical QQQUSDT replay beyond the logged event, measured signal quality/TP1-before-SL statistics, controlled live Telegram/Bybit incident replay, 24/7 soak, and Order Book legacy-score equivalence. No production certification; no real-money operation.

This update supersedes earlier 17 December entries that cite older commits, queued run IDs, or claim no new snapshot was available.


## LIVE AUDIT UPDATE — 17 DECEMBER 2026 (FRESH SNAPSHOT + CURRENT MAIN)

- Fresh Codespaces snapshot run 50013782568 completed successfully; artifact 17095518973 (18.2 MB, 71 files). It captured live Codespace HEAD 239af35672120bcc5c02f63a6907e1fbe4281c5a while origin/main was 847f1565b9559a173abf5668037840ef60cd2f3b. Workspace was 9 commits behind and had modified audit/spec/README/workflow files plus untracked artifacts. Exact Codespaces-to-current-main parity is NOT VERIFIED.
- Snapshot code compiles; offline tests in the captured workspace pass: 257 passed, 10 skipped, 14 subtests. This is a test of the captured older workspace, not current main and not live trading quality.
- Snapshot artifact still contains operator log temporary operator log and local data/ SQLite files. Do not publish or treat this artifact as a clean source-only snapshot. Later workflow changes exclude root bin, runtime data/logs/backups/artifacts and user logs/state; a new snapshot after those commits is still required to confirm exclusions.
- Current GitHub main includes the runtime changes in main.py: minimum structural stop buffer widened from 0.35 ATR to 0.75 ATR, and an opposing market-structure family on closed 5m or 15m is a hard NO TRADE veto. Regression tests were added. Position-risk regression run 50014231012 on commit fc8fa397 completed successfully. These changes do not certify profitability.
- Multiple Codespaces apply/audit/snapshot runs remain queued on the self-hosted runner. No current live workspace sync, exact safe-file hash parity, current-main full audit, historical QQQUSDT replay, live Telegram/Supabase check, 24/7 soak, or production readiness is confirmed. Do not start MAIN as a production trading service until release gates pass.
- This status supersedes earlier queued-run snapshots/status notes above; historical audit records remain for traceability.

---

HISTORICAL VERIFIED STATUS — 17 DECEMBER 2026 (baseline bf061c12; superseded by later repository state)

Canonical repository: LucketMan/KRYPTOMAN, branch main.
Source commit in that historical audit: bf061c12af0939d02f2bf53a83bf5711c8da9810.
Codespaces Apply run 50024129698 and Finalize run 50024403331 completed successfully on this commit. Full live Codespaces audit run 50024403302 completed successfully on the same commit.
At the time of that historical audit, live Codespaces HEAD and reference main HEAD both equalled bf061c12af0939d02f2bf53a83bf5711c8da9810. Safe tracked-source comparison: MISSING 0, DIFFERENT 0; SOURCE_HASH_COMPARISON=PASS; TRACKED_WORKTREE=CLEAN. Twenty-four extra untracked/local runtime files were preserved; they include SQLite databases, runtime state, market/news archives, logs, artifacts and Runner templates. They are not repository-source discrepancies and were not deleted.
Python compileall passed. Main-module import passed. Offline regression suite: 258 passed, 10 skipped, 14 subtests passed. Master trading specification Markdown/TXT alignment, numbered sections and current-status parity passed.
Fresh source-only Codespaces snapshot artifact: run 50024403302, artifact 17101088232, 668,374 bytes, 59 tracked source files. Runtime data, databases, logs, artifacts, secrets and Runner internals were excluded from the artifact and preserved in the live workspace.
Runner maintenance completed successfully. No project caches, stale workspaces or old diagnostic logs needed removal during this audit; zero bytes were removed by that run.
A duplicate full-audit run 50024467960 remains queued and is redundant; the completed audit above is authoritative for this commit. Fresh live-market validation run 50024403397 was still in progress at the time of this documentation update; its result must be checked separately.
NOT VERIFIED / RELEASE GATES: historical QQQUSDT loss replay against complete post-entry candles; out-of-sample predictive performance and TP1-before-SL statistics; controlled live Telegram/Bybit incident replay; successful fresh-market validation on the latest source; sustained 24/7 soak; and equivalence of the Order Book legacy scoring to the user's reference implementation.
Offline tests and a clean source sync do not prove profitability or production reliability. No production certification or real-money trading approval is claimed. Do not start MAIN as a production trading service until the remaining release gates are completed.


## HISTORICAL CODESPACES AUDIT SNAPSHOT — 17 DECEMBER 2026 (14:36 CET)

Repository main at the time of that historical snapshot: `7fde37746566bb8cf6db816315a29a462b952991` (`docs: remove stale deployment notes and align audit references`). GitHub Apply run `50025840006` completed successfully on this exact SHA using self-hosted Runner `codespaces-696613`. Its logs confirm that 59 safe tracked project files were applied in place, live Codespaces Git HEAD was set to this SHA, core Python modules compiled, and the offline suite passed: 258 passed, 10 skipped, 14 subtests passed. The workflow did not start or stop MAIN. It preserved .git, secrets, Supabase/database data, project logs/artifacts, virtual environments, Runner installation and caches; no full-project backup was created. Only regenerable project caches were removed.

The automatic Finalize, Full Audit and Fresh Market Validation workflows for this SHA were SKIPPED because this Apply run did not invoke the Finalize workflow. Therefore, a fresh live-workspace file inventory/hash audit and latest-SHA market validation have not yet been completed by those workflows. Do not label the full Codespaces audit as PASS solely from Apply.

The previous fresh public Bybit validation run `50024403397` completed successfully on runtime baseline `bf061c12af0939d02f2bf53a83bf5711c8da9810`. That baseline's Python runtime and trading logic are unchanged in `7fde377`; the later commits are documentation/workflow maintenance. Report: 3 cycles, 12 symbols, 30 market reports, 4 directional candidates, 1 signal candidate and 1 final approved scenario; 29 no-trade/rejected, zero validation violations, 0 exchange orders, and 0 Telegram notifications (dry-run suppression). This is a smoke test of the pipeline, not evidence of signal profitability or live Telegram delivery.

RELEASE GATES STILL OPEN: fresh safe-file/hash audit against this exact SHA; historical QQQUSDT loss replay against complete post-entry candles; out-of-sample predictive performance and TP1-before-SL statistics; controlled Telegram delivery and incident replay; sustained 24/7 soak; and equivalence of Order Book legacy scoring to the user's reference implementation. Offline tests and a successful dry-run do not certify profitability or production reliability. No real-money production approval is claimed.


## Pullback entry + Telegram lifecycle implementation update — 17 Dec 2026

The feature branch now carries confirmed 1m swing pivots from the actual timeframe analysis into the existing mtf_structural_levels report (swing_lows_1m / swing_highs_1m). _pullback_entry_candidates() consumes those levels only when the conservative countertrend-pullback context is validated; 1m pivots do not participate in direction votes. Existing S/R and Fibonacci candidate selection, structural SL/TP, fees, net R/R and final approval remain in force.

The existing one-shot scenario lifecycle alert ENTRY_APPROACH now includes current price and entry-zone bounds/reference price in the Telegram compact message. The runtime already tracks approach-notified state durably, and confirmed-position monitoring already emits one-shot TP1/TP2/TP3 crossing events after a fresh Last Price is observed on the unhit side. These are market-price observations, not proof of Bybit order fill or closure. No private API or order execution was added.

Regression coverage was extended in the existing pullback test module for the real MTF 1m pivot keys and Telegram approach-alert details. This change was merged to main at commit 770166931be88864a28cb0743ee5ebf569330691 on 17 Dec 2026. Regression workflow and Codespaces Apply/synchronization workflows completed successfully for that exact merge SHA. The fresh public-market dry-run is being validated separately; do not treat source sync or regression tests as proof of profitability or production reliability. Do not start MAIN as a production service solely on these results.


## 17 December 2026 — 1m impulse forecast feature branch update

The new task requires a complete pre-entry lifecycle, not merely the older 1m pivot-based pullback candidate:

1. Detect a counter-direction 1m impulse using the existing validated market report.
2. Calculate a structural target range and invalidation using local confirmed support/resistance/swing/liquidity levels and ATR buffers.
3. Before target touch, persist and send one deduplicated PREPARED ENTRY ZONE; send one ENTRY ZONE APPROACHING event on entering the approach buffer.
4. Zone touch arms the pullback watcher but does not confirm entry. The touch candle is excluded; one subsequent closed 1m candle must show a directional body and close beyond the touch candle's high (LONG) or low (SHORT) and beyond the prepared zone.
5. The final LONG/SHORT signal is blocked until that matching forecast state is CONFIRMED and every existing MTF, 4/5, Participation, structure, financial, target and risk gate passes.
6. Invalidation break, changed impulse, material target/invalidation revision, loss of senior MTF support or expiry cancels the pending zone.

Implementation started in isolated branch `feat/1m-impulse-forecast-entry`: added `impulse_forecast.py`, integrated the lifecycle into the existing MAIN scan, added Telegram prepared/approach event cards and LONG CONFIRMED / SHORT CONFIRMED final card labels, and added focused lifecycle tests. No parallel scanner, private Bybit access or order execution was introduced.

IMPORTANT VERIFICATION STATUS: the first Participation-only Action run failed because a test incorrectly expected four non-Participation families to be rejected; the assertion was corrected to verify that the required vote count remains 4 and no Participation vote is synthesized. The workflow was expanded to compile MAIN/Telegram and run Participation, existing pullback and new impulse lifecycle regressions. Its result must be checked before declaring this branch verified. The current feature branch is not merged. Codespaces exact source/hash parity for the new HEAD is NOT VERIFIED. Do not claim the live Codespace contains these changes until Apply → Finalize → Full Audit confirms it. No profitability or production-readiness claim is made.


## 17 December 2026 — 1m impulse lifecycle code review update

The first integration pass exposed a lifecycle edge case: the original 1m early-warning event can naturally disappear when the forecast impulse reaches its target. Treating that disappearance as an automatic cancellation would prevent the bot from observing the intended post-target pullback. MAIN now preserves an active watcher while the 5m/15m/30m and senior continuation context remains valid; a changed impulse direction or MTF conflict still cancels it. Missing/invalid 1m timing data or unavailable current price cancels an active zone rather than leaving it live indefinitely.

A second integration gap was closed: after the first subsequent closed 1m candle confirms the directional pullback beyond the touch candle's high (LONG) or low (SHORT) and beyond the prepared zone, MAIN transfers the forecast entry-zone reference into the existing pullback-entry context so the established entry calculator can use it. No alternate entry engine was added. The existing final family, MTF, structural SL/TP, fee/net-RR and risk gates remain mandatory. The final scenario preserves the exact prepared 1m zone bounds/midpoint and 1m approach buffer (no 5m-ATR re-sizing), carries forecast invalidation alongside structural SL, and suppresses/replay-blocks the legacy duplicate ENTRY_APPROACH alert.

Fresh recent-trade aggressor flow is now supplied to 1m, 5m and 15m microstructure analysis with 60-second / 300-second windows respectively. The 1m flow is context for the existing event classifier; Participation remains one family and requires validated flow.

Regression file tests/test_impulse_forecast_lifecycle.py now includes a case where the impulse warning fades after the zone is touched but the subsequent pullback is still confirmed. The Action workflow has been expanded to compile the runtime modules and run all three focused test modules. The last successful Action run #19 executed only the old Participation test path; it is not evidence that the updated lifecycle suite passed. A fresh run is required.

The self-hosted Action runner name codespaces-696613 is confirmed, but its log shows checkout under /workspaces/KRYPTOMAN/_work/KRYPTOMAN/KRYPTOMAN. This does not prove exact source/hash parity in the user's live /workspaces/KRYPTOMAN project root. Apply → Finalize → Full Audit remains pending. PR #55 is draft/unmerged; main remains unchanged.


## 17 December 2026 — live-price 1m lifecycle guard

The 1m state machine now checks fresh Last Price before the same-closed-candle early return. This prevents a live price entering the prepared zone or breaking invalidation from being ignored until the next candle close. A live touch only arms WAITING_FOR_PULLBACK; the touch candle is excluded; the first post-touch closed 1m candle must confirm follow-through beyond the touch candle's high (LONG) or low (SHORT). A live approach can issue the one-shot approaching notice before candle close. Mirrored same-candle LONG/SHORT tests cover approach, touch and invalidation. The previous full regression run passed 268 tests on commit 4882cf2; these latest intrabar changes require a fresh run before they can be called verified.


## 17 December 2026 — 1m forecast branch status (latest audit note)

- The authoritative three-stage 1m lifecycle is documented in both MASTER_TRADING_SPEC.md and MASTER_TRADING_SPEC.txt: forecast → prepared opposite entry zone → live touch → later closed-candle pullback confirmation.
- Existing MAIN pipeline integration uses validated 1m reports; higher timeframes remain context/risk and the existing 4/5-family and final structural risk gates are not weakened. No auto-execution, private exchange endpoint, sizing or leverage logic is added.
- Fresh Last Price checks now process approach/touch/invalidation before closed-candle deduplication. A touch only arms WAITING_FOR_PULLBACK; the touch candle itself is excluded, and the first subsequent closed 1m candle must show a directional body and close beyond the touch candle's high (LONG) or low (SHORT), as well as beyond the prepared zone. Per-symbol forecast accuracy/cancellation statistics are persisted.
- Latest lifecycle tests include LONG/SHORT mirror paths, unreached/expired zones, invalidation, changed impulse, touch without reversal, intrabar approach/touch, Telegram payload, and stats persistence across reload.
- Verification boundary: focused regression run #259 passed 308 tests (10 skipped, 14 subtests) on code commit ee35f64; DECISIONS self-tests passed. Position Risk and Reversal rerun #318 is pending. The last confirmed live Codespaces sync was 4e41d1e (compile and exact HEAD passed; full pytest was not run); the current sync workflow must verify the latest HEAD and complete full pytest/MD-TXT audit. PR #55 remains draft/unmerged; main is untouched. No production certification.


## 1m / senior MTF separation

The active early-warning record is no longer a last-stage veto. An unvalidated 1m counter-move is retained as a warning and cannot reverse or suppress the senior MTF direction; it only prevents creation of a prepared zone from that unvalidated observation. The final signal still requires a valid forecast lifecycle and all existing MTF, structure, cost and risk gates. A regression test checks that the removed veto is not reintroduced.


## Current scalping/Fibonacci policy amendment — 17 December 2026
The governing requirements are the current MASTER_TRADING_SPEC.md and MASTER_TRADING_SPEC.txt plus SIGNAL_ACCURACY_UPGRADE_SPEC.md/.txt. The existing deterministic 1m forecast lifecycle remains the single implementation. Fibonacci retracement 0.382/0.500/0.618/0.786 is now optional confluence refinement against an already selected confirmed structure/liquidity target (maximum separation 0.30 ATR); it never creates direction or target independently. Forecast records levels and confluence usage. Missing/ambiguous swings leave the structural forecast unchanged. No zone touch alone confirms a trade; closed-candle pullback and mandatory MTF/risk gates remain. New branch: feat/fibonacci-entry-forecast-upgrade. This change is under regression and market replay validation; do not claim profitability or predictive improvement until out-of-sample results are measured.


Fibonacci Extension context levels 1.272 and 1.618 are also exposed by the existing forecast when confirmed swing anchors and ATR validity checks are available. They are diagnostic potential objective/context references only: they cannot create a trade direction, forecast target, TP, or signal on their own. Structural/liquidity target selection and all entry confirmation/risk gates retain priority.

Telegram PREPARED ENTRY ZONE now carries Fibonacci diagnostics when available: selected Retracement Confluence ratio/price and Extension 1.272/1.618 context prices. Missing confluence is omitted rather than presented as a signal. Extension values are explicitly context-only; structure and mandatory pullback/MTF/risk validation remain authoritative.