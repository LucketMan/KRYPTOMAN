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
