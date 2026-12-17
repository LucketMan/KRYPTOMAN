# KRYPTOMAN — FINAL SCALPING SPECIFICATION IMPLEMENTATION AUDIT
Дата: 17.12.2026
Repo: LucketMan/KRYPTOMAN
Branch: feat/fibonacci-entry-forecast-upgrade
PR: #56 — OPEN, UNMERGED
Current source HEAD at audit start: d27e5eaeb11f549c83d208417cc1f485c7fc3df8
Main base: f516c9c62ead8dae5ba22257a661780a06594075

## Status truth
This file separates code present, focused-tested, documentation-only requirements and market validation not yet done. A requirement appearing in a specification is not proof it is implemented.

## Existing engine / safety
- Existing deterministic Python decision system and 1m forecast lifecycle are retained; no parallel engine.
- 1m forecast is a counter-impulse/pre-entry helper; final LONG/SHORT still depends on existing MTF, structure, family, pullback and risk gates.
- Existing lifecycle states include PREPARED, APPROACHING and WAITING_FOR_PULLBACK, with CONFIRMED/CANCELLED/EXPIRED terminal states.
- Zone touch alone does not confirm; a later closed 1m pullback candle is required in lifecycle logic and tests.
- Manual user trade management only. No exchange order execution, wallet access, LLM trade decision, automated position sizing or leverage selection.
- Existing 5m/15m and 30m structure rules, two closed 5m confirmation candles, and 4/5 family checks are covered by existing regression/spec tests. Full live data behavior remains unvalidated.

## Fibonacci feature currently added in PR #56
- Retracement 0.382, 0.500, 0.618, 0.786 exposed from supplied swing low/high anchors.
- Swing range must pass ATR bounds (0.50 ATR to 12 ATR); candidate must be on the expected counter-impulse side and within 0.30 ATR of an already selected structural/liquidity target.
- Structure remains primary; eligible Fib price is blended with the existing target. Fibonacci cannot create direction or target independently.
- No valid swings/confluence means structural forecast fallback; no Fib vote.
- Extensions 1.272 and 1.618 are diagnostic context only, not direction, forecast target, TP or signal.
- Telegram PREPARED ENTRY ZONE displays selected retracement confluence and extension context when available.
- Focused tests cover confluence, no-swing fallback, missing structural target, context-only extensions and Telegram visibility. Exact-head GitHub focused regression and position-risk regression both passed at 17f52fe344a81bfc1d000e2d1ca6743fc4f57b77; later documentation-only commits still require fresh exact-head checks.

## Required final spec — status matrix
| Requirement | Status at this branch | Evidence / next validation |
|---|---|---|
| 4H/2H global context, not automatic direction veto | Existing policy documented/tested; live validation pending | inspect current MAIN frame reports and replay |
| 1H risk context/countertrend checks | Existing policy implemented in prior feature branch | regression; live replay still pending |
| 30M structural veto only for confirmed opposing BOS/CHoCH/MSS | Existing policy implemented in prior feature branch | regression; live replay pending |
| 15M mandatory alignment and 5M primary direction | Existing policy implemented/tested | exact-head regression plus data replay |
| Two sequential closed 5M candles | Existing policy/tested | inspect live candle closure handling |
| 1M counter-impulse forecast, prepared zone, expiry/invalidation | Existing lifecycle implementation | lifecycle tests; restart/disconnect recovery needs live test |
| Confirmed swing Fib retracement confluence | Implemented in PR #56 | focused unit tests; historical/OOS test not done |
| Fib extensions context-only | Implemented in PR #56 | focused unit tests; TP independence must remain tested |
| EMA20/50/200, ADX/DI, RSI/MACD, ATR/VWAP/BB and structure/participation family roles | Existing indicator/family engine; avoid assuming every indicator independently votes | audit feature report fields and correlation weighting |
| Supertrend only if useful; Stochastic optional | Specification decision; use only if code and test evidence support | no unvalidated extra vote |
| Explicit market-regime classifier (trend/range/compression/expansion/chop) | Partially implemented: existing MAIN classifier returns SIDEWAYS, TRENDING, TRANSITIONAL or RANGING from 5m/15m ADX, Bollinger squeeze, volume ratio, structure/breakout and participation; it also persists sideways cooldown/recheck. Missing explicit VOLATILITY EXPANSION/CHOPPY-CHAOTIC labels and richer ATR percentile/efficiency-ratio/event-shock normalization | extend existing _classify_primary_market_regime in MAIN and add deterministic closed-candle classifier tests for compression/expansion/chaos, without replacing existing cooldown or hard gates |
| Impulse quality composite (ATR body/close, follow-through, RVOL, acceleration, consumed room) | Partially covered by existing gates; full spec composite not verified | audit report fields; implement missing diagnostics without duplicate votes |
| False-breakout acceptance/failed retest filter | Not verified as complete | code audit + wick/close/retest regression cases |
| Net fees/slippage/funding in R/R | Existing risk gates documented; live account rate and slippage model unverified | ensure actual configurable costs and test calculations |
| Net TP2 R/R >=1.50; structural TP1/2/3 | Existing policy/code gates; full market replay pending | regression for near opposing zones and actual TP touch |
| Setup Quality Score 0–100 | Not verified as implemented/calibrated | implement diagnostics only after feature coverage; calibrate OOS, hard gates override |
| Telegram allowlist, one-time zone approach, confirmed/cancel events | Existing lifecycle/Telegram controls; delivery/restart reliability not live-verified | test dedupe and controlled live delivery |
| Chronological walk-forward/OOS, old-vs-new, fees/slippage, MFE/MAE, TP1-before-SL, false forecast rates | Not completed | mandatory before any accuracy/profitability claim |
| Codespace exact SHA, full pytest, import, MD/TXT audit | Pending latest commit | self-hosted workflow must succeed and hash-match PR HEAD |
| 24/7 stability, Supabase/restart, fresh Bybit/Telegram shadow mode | Not completed | release gates; do not launch as production-ready |

## Hard prohibitions
- Do not let 1m choose direction or bypass MTF/structure gates.
- Do not weaken mandatory 5m/15m filters or two closed 5m confirmation candles.
- Do not count correlated indicators as independent confirmations.
- Do not force fixed TP percentages or Fib extensions as targets.
- Do not treat forecast-zone touch as confirmed entry or imply a trade was executed.
- Do not claim signal accuracy/profitability improvement without chronological out-of-sample and shadow-mode evidence.
- Preserve secrets, SQLite/Supabase state, logs, 1.txt, artifacts, virtualenv and runner data during Codespace sync/maintenance.

## Next engineering order
1. Inspect current feature report fields and the existing scoring path; identify indicator redundancy and stale/missing-data behavior.
2. Implement only missing regime/impulse-quality/false-breakout diagnostics in existing MAIN/decision path, with hard-gate tests.
3. Validate costs, TP-touch semantics, active-zone conflict/expiry/restart behavior.
4. Update the controlling MASTER MD/TXT and matching docs from measured implementation status, not from intended behavior.
5. Exact-HEAD GitHub regression, Codespace sync/hash, full pytest/compile/import, MD/TXT audit.
6. Historical chronological walk-forward and live shadow mode; only then evaluate whether accuracy improved.

**Release statement:** PR #56 adds Fibonacci confluence and Telegram diagnostics. The final spec is not yet fully implemented or market-validated. No production-readiness or profitability claim.
