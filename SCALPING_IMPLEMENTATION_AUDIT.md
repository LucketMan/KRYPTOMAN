# KRYPTOMAN Scalping Implementation Audit — 18 December 2026

## Scope and baseline

Repository: `LucketMan/KRYPTOMAN`, branch `main`. This report records a source-level audit and changes made during the 18 December correction. It is not a profitability claim.

## Corrected runtime gates

- `_MTF_REQUIRED_TIMEFRAMES` is now `{5, 15}`. Universe preflight validates 5m and 15m primary data only; 30m/senior frames are not mandatory admission dependencies.
- `_evaluate_mtf_family_consensus()`: 5m is the primary scalp direction; 15m must confirm. Final directional score is anchored to 5m/15m. Neutral or directionally opposing 30m alone does not veto; only a strong 30m opposing structural break with structure-family opposition and at least 4/5 opposing families blocks.
- 1h/2h/4h are risk/context only. Missing, neutral, direction, senior CHoCH or senior majority alone do not automatically veto.
- The independent 4-of-5 technical-family requirement remains; each family can vote from either primary 5m or 15m, with overall frame direction aligned. This is a quality gate, not a candle timer.
- Removed the redundant final requirement that Trend, Momentum and Participation each individually confirm on BOTH primary frames. Data presence/validity, primary direction agreement, structure conflict and synchronized strong opposing impulse safety checks remain.
- Funding missing is now an explicit warning/unknown estimate, not an automatic rejection. Known funding is still included in scenario cost calculation.
- A validated opposing 1m event may be classified as corrective pullback; 1m structural swings are used to forecast a continuation entry zone. Signal lifecycle then waits for zone retest and a distinct later 1m recovery candle. No 5m entry confirmation/count is used.
- Validated pullback scenarios are exempt from the final generic opposite-1m-warning suppression; unvalidated opposing warnings still block.
- Telegram remains final approved LONG/SHORT only; no weak/developing/NO TRADE alerts.

## Remaining substantive gates (intentional risk controls)

- Core data validation, stale/missing required primary data, directional family consensus, strong structural contradictions and synchronized strong opposite impulse.
- Structural Entry, invalidation-based SL, real structure-based TP objectives, costs and TP2 net R/R floor. These can still reject setups where the geometry is not defensible; they were not replaced with arbitrary price/ATR targets.
- Entry lifecycle uses a 1m zone retest followed by a later, distinct 1m recovery candle. This is price-action confirmation, not a fixed-time delay.
- Sideways regime, risk limits, tick/quantity and final approval consistency remain checked.

## Documentation correction

README, MASTER_TRADING_SPEC.md/.txt, MASTER_TRADING_LOGIC_COMPLIANCE.md, SPEC_COMPLIANCE_MATRIX.md, KRYPTOMAN_AUDIT.md and docs/MIGRATION_PLAN.md now include the authoritative 18 December MTF scalp policy. Older statements in history sections are superseded by that policy; status claims must be refreshed after the final Codespaces audit.

## Verification still required

- Latest Codespaces Apply must finish on the final main SHA, compile core modules, and run the complete offline test suite.
- Legacy tests that encoded 30m/senior vetoes or two-frame participation stacking must be updated to assert the current policy.
- Fresh public Bybit dry-run should report symbol coverage, candidate counts, rejection reasons and approved LONG/SHORT count. This is diagnostic validation, not a profitability guarantee.
- Historical log replay should measure whether approved signals actually reach Telegram, zone approach, 1m confirmation and subsequent TP/SL events without false target claims or contradictory follow-up.
- No live production reliability or profitability is claimed from source edits or offline tests alone.


## 18 December 2026 — family-vote clarification

The 4-of-5 family rule counts a family with directional evidence on either primary 5m or 15m frame. The overall 5m and 15m directions still must agree; each individual family is not forced to duplicate its vote on both frames.


- The fresh-market dry-run harness (`tools/fresh_market_validation.py`) now runs three state-preserving scans without waiting for a 5m candle close or requiring distinct 5m timestamps; it verifies pipeline invariants and is not a profitability test.

## Supplemental Codespaces files — 18 December 2026 audit

- The tracked MAIN project suite passed: 258 passed, 10 skipped, 14 subtests; core Python compilation passed. The same results were independently reproduced against the Codespaces source snapshot and confirmed in Apply workflow `50382762544` on SHA `32f2b5eb506a53619151b7a81d5d301bf4db85f1`.
- Codespaces also contains preserved untracked local extras: `impulse_forecast.py` and `tests/` supplemental tests. These are not tracked by `main`, and MAIN does not import the separate forecast module as a second decision engine.
- Supplemental extras compile, but their separate pytest suite currently reports 38 passed and 7 failed. Failures include missing forecast-card diagnostics/Fibonacci fields, forecast-statistics persistence, and legacy participation evidence/family-gate assumptions. They are not represented as a passing release test suite. Apply workflow records the supplemental exit code and warning while preserving those local files; it does not let untracked legacy tests block tracked-source sync.
- These extra files remain preserved, not silently deleted. Their integration/removal should be a deliberate separate change; the canonical live decision/entry logic remains in MAIN.
- The current exact Codespaces sync is confirmed at SHA `32f2b5eb506a53619151b7a81d5d301bf4db85f1`. The next docs-only commit will require a fresh sync and final audit.
