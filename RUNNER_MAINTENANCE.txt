# STRICT CURRENT POLICY — 20 DECEMBER 2026 — FULL MINUTE-FRAME EXCLUSION

The only active trading frames are **4h → 2h → 1h → 30m → 15m → 5m**. 1m and 2m are
fully excluded, including optional refinement/context: they are not fetched or analyzed
for trade decisions and cannot influence direction, forecast, Entry Zone, confluence,
ATR/zone width, SL/TP, risk, confirmation, invalidation, signal release, delay, block,
cancel, Telegram or scenario state. No 1m→2m aggregation, minute lifecycle, candle-close
wait, minute retest or counter-impulse requirement exists. All later legacy sections in
this document that mention minute-frame trading inputs or minute confirmation are
historical only and superseded by this block.

MAIN is the sole engine. It proactively forecasts a structurally plausible pullback/retest
zone from validated six-frame MTF structure, confirmed 5m+ swings, support/resistance,
BOS/CHoCH/MSS, liquidity levels and volatility context. Entry Zone, structural SL and
real structural TP are calculated before price touches the zone; zone touch is not a
publication prerequisite. Preserve existing quality/data/MTF/risk filters. Telegram emits
only final actionable LONG/SHORT cards; user manually opens trades. No auto execution,
wallet access, leverage or position sizing. Do not claim production readiness or
profitability solely from unit tests.

---

# CURRENT TRADING DECISION POLICY — 2026-12-20

This document's operational/trading guidance is subordinate to the current KRYPTOMAN policy: only 4h → 2h → 1h → 30m → 15m → 5m may influence a trade. 1m and 2m are completely excluded from fetching, aggregation, direction, forecasting, Entry Zone, SL/TP, risk, confirmation, invalidation, signal gating or delay. No minute candle close or separate minute retest lifecycle is required.

MAIN is the sole deterministic decision engine; the predictive Entry Zone must be structurally grounded and calculated before price reaches it. Preserve all MTF, structure, data-validation and risk filters. Telegram scanner messages are final actionable LONG/SHORT only; no interim status, early-warning or zone-approach messages. User opens trades manually; no auto-execution, leverage or position sizing. For detailed policy, see README.md and MASTER_TRADING_SPEC.md.

---

# CURRENT CONTROLLING ENTRY-SEARCH POLICY — 20 DECEMBER 2026

This current rule supersedes older conflicting wording in this document and historical audit notes. KRYPTOMAN first approves main LONG/SHORT direction using senior-first MTF, structure and existing risk/final gates. It prospectively forecasts a correction and calculates Entry Zone from validated 1m data and completed 2m candles aggregated from consecutive 1m Bybit candles; a fully confirmed opposite 1m impulse is not a prerequisite. Search is bounded to 120 seconds/two completed 1m candles. Zone touch alone is not an entry: closed local correction exhaustion/rejection and continuation in the approved direction are required. Missed, expired or invalidated setups are recalculated from fresh data and never chased. Existing freshness, 5m/15m and senior structure, SL/TP, risk, Net RR, position/reversal, deduplication and FINAL SIGNAL GATE checks remain mandatory. Telegram emits only final approved LONG/SHORT. No second scanner, MAIN, parallel decision engine or separate 2m feed. This is not a profitability or paper-trading readiness claim.

---

# ACTIVE TRADING POLICY — 19 DECEMBER 2026

The sole active trading standard is MASTER_TRADING_SPEC.md / MASTER_TRADING_SPEC.txt: the user's nine-section rule “KRYPTOMAN AI — Правило поиска коррекционных импульсов для входа в основное движение”.

Active runtime interpretation:
- Main direction and structure follow 4h → 2h → 1h → 30m → 15m → 5m.
- 1m is limited to observed local counter-impulses, corrective structure, confirmed local extremes and refinement of a structural limit-entry zone. It never sets the main direction.
- A counter-move on 1m is not automatically a trend reversal or a reason to cancel the higher-timeframe scenario.
- Entry, SL and TP levels must be structurally grounded; ATR/volatility is context/buffer, not a substitute for structure. Fibonacci is used only when confirmed by structure.
- Preserve all existing MTF, technical-family, participation, data-quality, liquidity, structural and risk filters. Do not loosen them to increase signal count.
- Scanner Telegram may send only final approved LONG/SHORT cards. Prepared-zone, approach/touch, early-warning, intermediate-confirmation, missed-entry and internal NO TRADE events are not sent.
- Manual exchange actions only. Position-monitor events remain separate and require the user's explicit position confirmation.

Any following dated audit, status snapshot or legacy section that mentions the proactive 1m forecast lifecycle, mandatory 1m exhaustion/reclaim confirmation, prepared-zone/approach reminders or other conflicting behavior is historical and superseded. Do not treat those passages as current runtime requirements.

---

## HISTORICAL RECORDS — NOT ACTIVE POLICY

## Purpose
Prevent persistent GitHub Actions self-hosted Runner storage from filling with obsolete checkouts, generated Python caches, old diagnostic logs, and accumulated workflow artifacts.

This is disk/workspace maintenance. It does not clear or reset the bot's analytical memory in `memory.py`, Supabase records, or any trading state.

## Automatic schedule
- The self-hosted runner maintenance job runs daily and is also called after self-hosted apply, finalize, verify, market-validation, and audit jobs.
- Regenerable project caches (`__pycache__`, `.pytest_cache`, `.mypy_cache`, `.ruff_cache`, and `.pyc`) are removed after jobs.
- Inactive runner workspace checkouts are eligible for removal only after 24 hours without file activity.
- Runner diagnostic `.log` files older than 14 days are removed.
- The 50 MiB threshold is a warning threshold for stale disposable workspace residue, not a limit on the active project or the Runner's required tool cache.

## GitHub Actions artifacts
- KRYPTOMAN source snapshots and market-validation reports are retained for no more than 7 days.
- The hosted artifact-cleanup workflow runs weekly, deletes expired KRYPTOMAN diagnostic artifacts, and keeps at most the two newest artifacts per KRYPTOMAN artifact family.
- Other repository artifacts and workflow run logs are not deleted by this policy.

## Protected data
The maintenance script must preserve:
- Active `/workspaces/KRYPTOMAN` source and its `.git` metadata.
- `.env`, secrets, credentials, and Runner registration/configuration.
- Supabase and other database data.
- Project `logs/`, `artifacts/`, and persistent data directories.
- Python virtual environments, Runner installation, Runner `_tool` cache, and active job workspace/temp paths.

No broad `rm -rf` against the project, Runner root, `_work`, or `_tool` is permitted. The maintenance script is conservative: if a path cannot be verified as disposable and inside the expected boundary, it skips it.

## Verification
Every maintenance run prints the number of bytes removed and the cleanup categories. The workflow logs should be checked after the first run to confirm the actual `RUNNER_WORKSPACE` path and the 50 MiB warning behavior. Never interpret a successful cleanup run as proof that the bot's trading logic is correct.


---

KRYPTOMAN CURRENT BEHAVIORAL CONTRACT — 2026-12-19

This current contract is authoritative for runtime behavior. Any earlier conflicting trading rules in this document are HISTORICAL / SUPERSEDED. The detailed operator specification is the user-approved “PROACTIVE IMPULSE FORECAST & PRECISION SCALPING ENTRY SPECIFICATION”; the master Markdown and TXT copies must remain aligned in requirements and language-specific presentation.

REQUIRED EXISTING-BOT FLOW (no duplicate engine, bot, MAIN, or project):
MARKET REGIME → PROACTIVE IMPULSE FORECAST → DIRECTION/TARGET → ADAPTIVE ENTRY ZONE → PULLBACK MONITOR → EXHAUSTION/REJECTION → STRUCTURAL RECLAIM / CONFIRMED RETURN → FINAL ENTRY/RISK GATE → FINAL LONG/SHORT ONLY.

MANDATORY GUARDS:
- Keep all existing MTF, structural, data-quality, crowding/participation, risk and final Telegram gates strict; never bypass or weaken them to increase signal count.
- Required decision frames are fresh and valid 4h/2h/1h/30m/15m/5m. 5m/15m provide working direction; higher frames are mandatory regime/structure vetoes. A critical opposing BOS/MSS/CHoCH or strong structural conflict blocks unless a separately confirmed structural reversal qualifies.
- 1m is entry timing and counter-impulse/pullback lifecycle only; it cannot independently define global direction. Forecast and Entry Zone remain internal, not Telegram alerts. A zone touch alone is never a signal.
- Every final signal must revalidate fresh price/data, forecast identity/age, current MTF/structure, pullback confirmation, Entry Zone, late-entry risk, participation/crowding, opposing levels, structural SL, realistic TP1/2/3, and net R/R after fees/spread/slippage immediately before Telegram enqueue.
- Telegram emits only final LONG or SHORT. Never emit NO TRADE, preliminary forecast, developing/early/weak setup, or unconfirmed signal. No exchange order execution; user trades manually.
- Scenario expires/cancels on invalidation break, stale age, changed market regime/target, lost zone, opposing impulse/structure, or non-realistic TP1. Never chase price or manufacture TP/SL geometry.
- Probability figures are prohibited unless calibrated and tested on out-of-sample historical data. Directional score/confidence is not win probability.
- Validation must include historical replay without future-data leakage, TP1-before-SL, net results after costs, MAE/MFE, late-entry and false-forecast rates, separate LONG/SHORT/regime breakdown, tests for adverse cases and at least one valid setup. Offline unit tests alone do not certify profitability or 24/7 readiness.
- Codespace and GitHub source must be verified by exact HEAD and file hashes; compile, import, full regression, live Telegram, sustained runtime and historical performance are distinct release checks.

Do not create backup copies or duplicate documentation. Preserve secrets, user data, Supabase and Telegram identity/configuration.

## ACTIVE TRADING POLICY OVERRIDE — 2026-12-19
This current rule overrides any older or historical trading-policy statement in this document: KRYPTOMAN establishes the global direction from validated, senior-first MTF structure 4h → 2h → 1h → 30m → 15m → 5m. 1m has zero directional vote and is used only to detect/classify a local counter-impulse, correction and confirmed swing/liquidity endpoint for the prospective limit-entry zone. A final scanner LONG/SHORT is allowed only when the validated 1m corrective context and structural entry zone exist, the main MTF scenario remains intact, and all existing data, structure, liquidity, cost, SL/TP and Net R/R filters pass. Generic S/R or Fibonacci cannot replace a missing 1m correction-entry anchor. Ordinary 1m counter-movement does not flip or cancel the main trend; confirmed structural break does. Scanner Telegram sends final LONG/SHORT only; intermediate forecasts/zone states remain internal. No automatic exchange execution. Historical audit text below remains historical and is not a substitute for this active policy.
