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
