# KRYPTOMAN — CURRENT SPEC COMPLIANCE
Date: 20.12.2026
Policy source: MASTER_TRADING_SPEC.md / .txt

| Requirement | Current implementation status |
|---|---|
| Six active frames 4h→2h→1h→30m→15m→5m | Configured in MAIN; test required on latest SHA |
| 1m/2m excluded from direction and MTF votes | Removed from active MTF frame set |
| 1m/2m excluded from Entry Zone candidates/confluence/width | Runtime source path corrected to MTF S/R, 5m+ swings and main MTF ATR |
| Minute confirmation/retest/aggregation lifecycle | Active scan aggregation removed; compatibility helpers disabled; no final gate wait |
| Structural prospective Entry Zone before touch | Existing MAIN scenario builder uses validated MTF levels and pre-entry final gate; live end-to-end still must verify |
| Existing data/quality/MTF/structure/risk gates retained | No thresholds intentionally loosened in this change |
| SL/TP structural, Net R/R/cost checks | Existing calculations/gates retained; tests on latest SHA pending |
| Telegram final LONG/SHORT only | Existing final-signal-only API retained; latest full delivery simulation pending |
| Scenario invalidation from six-frame structure | Existing MTF/fresh-price/final gate retained; repeated live scenario update test pending |
| Manual execution only | Exchange orders, wallet access, leverage and sizing remain disabled |
| Docs align with current policy | Core spec and README refreshed; legacy audit text explicitly superseded |
| GitHub/Codespaces exact SHA sync | Latest Apply workflow must pass; audit outcome pending |

No row marked PASS solely from an earlier commit's workflow.


## Correction forecast and counter-impulse policy
KRYPTOMAN estimates a plausible structural correction/pullback from the validated six-frame MTF scenario and calculates a prospective Entry Zone before price touches it. A completed or observed counter-impulse is not a prerequisite. 1m/2m counter-impulse, correction candles, retests and minute context are excluded entirely; no minute input can refine or gate the zone. The entry zone is anchored to validated MTF support/resistance and confirmed 5m+ swings.


## Prospective Entry Zone — latest source behavior
- MAIN now explicitly records `entry_zone_forecast_status=PROSPECTIVE_MTF_STRUCTURAL_PULLBACK`, the selected structural basis, and the six active frames in the scenario result.
- `entry_zone_waits_for_touch` and `entry_zone_waits_for_minute_confirmation` are explicitly false: the calculated zone is planned before price touch and does not create a minute confirmation lifecycle.
- This is deterministic structural inference, not a statistically calibrated forecast. Probability and horizon remain unset; no win-rate or profitability guarantee is claimed.
- Existing approved MTF support/resistance and confirmed swing candidates, quality/Data Validation/structure/risk checks and fail-closed TP/SL logic are preserved. No thresholds were loosened.
- Repeated live signal delivery, statistical calibration and profitability remain separate production validation items; passing source tests does not establish them.
