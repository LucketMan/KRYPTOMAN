# KRYPTOMAN AI — REPOSITORY AUDIT / 20.12.2026
Repository: LucketMan/KRYPTOMAN
Branch: main
Scope: runtime Python, minute-frame decision dependencies, Entry Zone, scenario lifecycle, Telegram, tests, README and MD/TXT policy.

## Confirmed defects found and source corrections
- Legacy _pullback_entry_candidates consumed 1m swing/pullback keys, minute ATR and 1m liquidity sweep levels to add/alter candidate zones. Replaced with validated MTF support/resistance and confirmed 5m+ swing candidates only.
- _entry_zone_confluence_sources added 1m swing/liquidity as entry confluence. Removed those sources; structural S/R, confirmed MTF swings and Fibonacci context remain.
- Scenario construction carried a 1m counter-impulse event, minute depth and candidate zone into the signal path. Removed that block and explicitly clear legacy pullback/early-warning context.
- Entry-zone width used atr14_1m when present. Changed to validated main MTF ATR only.
- Live scan had a timeframe == "1" branch aggregating 1m candles into 2m. Removed from active scan path.
- Position monitor could read persisted opposite-side 1m warning as a veto helper. Disabled the compatibility helper and removed minute-warning scan from runtime.
- Entry-confirmation text described a later 1m close after zone touch. Replaced with immediate actionable planned MTF zone wording; no candle/touch/retest requirement.
- Final scan log falsely stated 1m pullback confirmation was required. Corrected to six-frame MTF + fresh final structural/risk gate.
- Regression tests had previously encoded 1m pullback/confirmation as expected behavior. Replaced with tests asserting minute fields are inert and MTF structure creates zones.

## Active architecture
- MAIN is the single scanner/decision engine.
- Active analysis frames are exactly 4h, 2h, 1h, 30m, 15m, 5m.
- impulse_forecast.py is a disabled compatibility module; it does not forecast or gate trades.
- Telegram is final-signal only; no automatic execution or account access.
- Existing Data Validation, MTF, structure, cost, SL/TP, Net R/R, dedup and final gate remain in place.

## Documentation
MASTER_TRADING_SPEC and README describe current behavior. Audit/compliance docs must distinguish current policy from historical notes. Any legacy text describing 1m/2m feed, 1m-to-2m aggregation, minute entry timing or 120-second minute lifecycle is archival and superseded, not a current requirement.

## Current limitations / honest status
- Structural direction and prospective zone are deterministic MTF inference, not a statistically calibrated probability forecast. forecast_probability and forecast_horizon_minutes remain uncalibrated/unset.
- A single public-data dry run may fail to produce a candidate because no current market setup passes the existing filters; this is not permission to loosen filters.
- Compile, full regression, fresh Bybit pipeline, Telegram final-signal simulation and Codespaces SHA synchronization must all pass on the same final commit before considering launch. This report does not claim profitability or production readiness.
