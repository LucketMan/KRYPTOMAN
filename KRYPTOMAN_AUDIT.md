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
- Qualified market-wide early observations are delivered to Telegram once per episode when multiple technical families align with a structural, participation, or volatility event. They are explicitly labelled as early market context, not as a confirmed position reversal or entry instruction.
- A confirmed opposite thesis queues only one position-linked opposite-direction scan; it does not place or reverse an exchange order.

### 3. Position monitor could crash while waiting for fresh post-entry candles
The normal state `POST_ENTRY_CONFIRMATION_PENDING` was produced before the required post-fill candles existed, but its interpretation string was missing. That caused a KeyError during technical reassessment.

Correction:
- Added an explicit safe interpretation for the pending state. The monitor can remain pending while waiting for fully post-entry 5m/15m candles.

## Signal-quality and MTF review
The unified scanner continues to require the configured 4-of-5 technical-family consensus, primary 5m/15m/30m agreement, 1h-or-4h support, opposing-CHoCH vetoes, mandatory timeframe coverage, and two distinct contiguous completed 5m closes. The 1m frame remains timing/context only and the daily frame remains context only. Deterministic regression tests verify these gates, but they do not establish historical predictive accuracy or guarantee profitable signals.

## Verification
- Python compilation of `main.py`, `emergency_risk.py`, and `telegram.py`: **PASS**.
- Full unittest discovery on code revision `850d57d45e4a72899ca4a2e973814b77efa3fb7a`: **PASS — 242 tests, 10 skipped**. Skipped tests are optional blockchain tests; blockchain remains disabled by default.
- Regression coverage includes TP first-quote arming and later crossing, wrong-side/already-passed targets, one-way TP hit state, post-fill candle eligibility, 1m-only reversal rejection, primary-timeframe reversal progression, one-per-episode Telegram delivery, and the 4-of-5 MTF policy.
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
- A strong opposite-side 1m market event is delivered to Telegram and blocks a conflicting fresh LONG/SHORT candidate as NO TRADE.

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

## 16 December 2026 — pre-validation opposite-1m veto
- Added a fail-closed gate after the unified MTF report is built and before final validation/Telegram eligibility is calculated.
- If the active, persisted 1m early-market warning points opposite the unified LONG/SHORT candidate, the report and financial scenario are marked REJECTED / NO TRADE before Telegram queue processing. The 1m event remains veto-only; it cannot create a trade direction.
- Added deterministic regressions for an opposite LONG warning blocking a SHORT candidate and a same-direction warning not blocking the candidate.
- GitHub Actions run `49780750047` on `fix/prevalidation-opposite-1m-v2`: **PASS — 249 tests passed, 10 skipped; Python compilation passed**. Codespaces synchronization and live incident replay remain pending.
### 16 December 2026 — stale pre-entry card cancellation
- A qualified opposite 1m event now cancels unentered conflicting scenarios already delivered to Telegram and queues a `SCENARIO_CANCELLED` notice. The stale card must not be used to open a new position.
- A user who already opened manually can still report the actual fill for position monitoring; the preflight carries the cancellation reason as an explicit warning.
- GitHub Actions run `49782430172`: **PASS — 252 tests passed, 10 skipped; Python compilation passed**. Added tests cover cancellation scope, manual-fill monitoring preservation and the Telegram cancellation text.
- The live Codespaces workspace has not yet been synchronized with this branch. No live market incident replay has been performed.
### Exact Codespaces snapshot audit — 16 December 2026
- The Codespaces snapshot workflow `49779697282` copied 46 safe source files and created snapshot commit `e494c942f766c12f1de7d0d1079d799a947a1676` on `port/kryptoman-full-source`.
- Compared the 49-file snapshot tree with the reviewed repair tree. The changed set is limited to 16 files: runtime/Telegram code, related regression tests, the master specs/compliance docs, README/audit/setup/migration docs and the regression workflow. Other snapshot files were unchanged.
- The snapshot's `main.py` had a simple one-quote TP threshold check with no first-quote arming; `_emit_early_market_warnings()` explicitly kept 1m events local-only. The repair branch adds TP arming, delivered early warnings, pre-validation opposite-side veto and cancellation of stale unentered cards.
- GitHub Actions run `49782939983` on `fix/codespace-snapshot-repair`: **PASS — 252 tests passed, 10 skipped; Python compilation passed**.
- PR #11 merged these fixes into `port/kryptoman-full-source` at commit `2a5d1560363d012d610ea934efb6608fe3e99152`. The running Codespace still must pull this commit and restart MAIN. Live Telegram/Bybit incident replay remains pending.

**Current source status:** PR #11 merged into `port/kryptoman-full-source` (`2a5d1560`); CI run `49782939983` passed (252 tests, 10 skipped). The active Codespace filesystem and running Python process are not yet confirmed updated.

### Post-merge verification — 16 December 2026
- PR #11 is merged into `port/kryptoman-full-source` at `2a5d1560`; documentation status commit `e1fb7ec6` and CI branch-filter update `20908ae7` are present.
- Regression run `49783858722` on `port/kryptoman-full-source`: **PASS — 252 tests passed, 10 skipped; Python compilation passed**.
- Separate Supabase workflow run `49783858756` failed before connecting because `KRYPTOMAN_SUPABASE_DB_URL` was not set in the Actions environment. This is separate from the passing trading regression suite.
- The live Codespace still needs to pull the updated `port/kryptoman-full-source` branch and restart MAIN. Live Telegram/Bybit replay remains pending.