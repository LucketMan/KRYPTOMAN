# KRYPTOMAN source audit — 16 December 2026

## Scope
Reviewed the runtime and tests on baseline branch `fix/position-risk-reversal`, then implemented corrections on isolated branch `fix/tp-fill-reversal-alerts`. The review covered the actual-fill confirmation path, TP event generation, position monitor persistence, post-entry technical assessment, reversal-state progression, Telegram system-event routing, the unified MTF decision gate, the controlling specification, and CI coverage.

## Confirmed defects and corrections

### 1. False TP_HIT immediately after opening a position
The scenario-fill path could retain a target already crossed relative to the user-reported actual fill and record `tpN_hit_at_confirmation`. The position monitor then compared the current Last Price with all stored targets without consistently excluding those already-passed levels. This allowed a stale or invalid target to be announced as reached immediately after registration.

Corrections:
- A target on the wrong side of the actual user-reported fill is never eligible for a TP_HIT alert.
- Targets already marked hit at confirmation or in the live position state are skipped.
- Each target is armed only after a fresh Last Price is observed on its unhit side; only a later quote crossing that level can emit TP_HIT.
- If the first quote is already beyond a target, the monitor does not claim that it observed a new TP crossing.
- A newly reached TP is marked hit in the position record so it cannot be announced again.

### 2. Position reversal assessment could use pre-entry evidence
The previous post-entry check accepted a 5m/15m candle that began before the actual fill but closed after it. The reversal snapshot key also included 1m updates, allowing the position-state progression/clearing logic to react to a new 1m candle even when the primary 5m/15m candles had not changed.

Corrections:
- Position reversal confirmation now requires 5m and 15m candles that began at or after the actual fill.
- Position reversal stages advance only on a new 5m/15m snapshot, not on 1m-only updates.
- A 1m-only observation cannot independently create or confirm a position reversal.
- Qualified market-wide early observations are now delivered to Telegram once per episode when multiple technical families align with a structural, participation, or volatility event. They are explicitly labelled as early market context, not as a confirmed position reversal or entry instruction.
- A confirmed opposite thesis queues only one position-linked opposite-direction scan; it does not place or reverse an exchange order.

### 3. Position monitor could crash while waiting for fresh post-entry candles
The normal state `POST_ENTRY_CONFIRMATION_PENDING` was produced before the required post-fill candles existed, but its interpretation string was missing from the state map. That caused a KeyError during technical reassessment.

Correction:
- Added an explicit safe interpretation for the pending state. The monitor can now remain in a pending state while waiting for fully post-entry 5m/15m candles.

## Signal-quality and MTF review
The unified scanner continues to require the configured 4-of-5 technical-family consensus, primary 5m/15m/30m agreement, 1h-or-4h support, the opposing-CHoCH vetoes, mandatory timeframe coverage, and two distinct contiguous completed 5m closes. The 1m frame remains timing/context only and the daily frame remains context only. The review did not establish historical predictive accuracy; passing deterministic tests is not proof that future trading signals will be profitable or exact.

## Regression coverage and verification
- Python compilation of `main.py`, `emergency_risk.py`, and `telegram.py`: **PASS**.
- Full unittest discovery on code revision `e1f8da6f7f4b33421c037fb810d74de3e94dd066`: **PASS — 240 tests, 10 skipped**. The skipped tests are optional blockchain tests; blockchain remains disabled by default.
- Regression coverage now includes TP first-quote arming and later crossing, wrong-side/stale targets, one-way TP hit state, post-fill candle eligibility, 1m-only reversal rejection, primary-timeframe reversal progression, one-per-episode Telegram delivery, and the 4-of-5 MTF policy.
- Master Markdown/TXT specifications, logic-compliance document, README and this audit have been aligned with the corrected behavior.

## Not yet verified
- These changes are on an isolated fix branch and have **not** been merged into the Codespaces working branch.
- The already-running Codespaces process has not been restarted on this source revision.
- A live Telegram dry run against the user's active bot and a live Bybit public-market soak have not been performed.
- Historical/backtest signal-quality evaluation and sustained 24/7 stability remain release gates.

**Release status: NOT PRODUCTION-READY. Do not use the current runtime for real-money decisions until the fix is merged, synchronized into Codespaces, restarted, and manually verified.**
