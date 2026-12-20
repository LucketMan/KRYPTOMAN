# KRYPTOMAN — CURRENT COMPLIANCE MATRIX
Date: 20.12.2026
Reference: MASTER_TRADING_SPEC.md

| Spec | Implementation / validation |
|---|---|
| 4h→2h→1h→30m→15m→5m only | MAIN active frame constants/weights require six frames; latest-SHA tests pending |
| 1m/2m cannot influence direction | minute frame not in active weighted MTF set |
| 1m/2m cannot influence Entry Zone/confluence | minute candidates and confluence removed |
| 1m/2m cannot influence zone width, SL/TP or risk | minute ATR removed from zone width; scenario calculations use MTF data |
| no minute confirmation, touch, retest or candle wait | active 1m-to-2m scan branch removed; entry text/gate updated; disabled helpers retained for compatibility |
| proactive zone before price touch | scenario builder uses structural S/R and 5m+ swings before final touch; end-to-end live proof pending |
| existing quality/data/MTF/structure filters preserved | no intentional threshold relaxation; regression audit required |
| structural SL and real TP1/2/3 | existing geometry/target checks retained; exact latest-SHA tests required |
| structure invalidation/recalculation | current MTF and fresh final market gate remain; repeated live lifecycle test pending |
| Telegram final LONG/SHORT only | final sender/dedupe retained; real transport simulated only in tests |
| manual execution | no exchange order/wallet/leverage/size execution |
| code, tests, docs synchronized | rewritten README/master spec/audit/compliance; latest Codespaces SHA audit pending |

Status is not declared fully compliant until every test and live-path check completes on the same SHA.
