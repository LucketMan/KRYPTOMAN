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


## Latest validation snapshot (20.12.2026)
Source SHA verified: 8ecf4d0346162a3394582d20f0b1b12393f2b9fc
- Python compile / MAIN import: PASS
- Offline regression: 303 passed, 10 skipped, 14 subtests
- Full Codespaces repository audit: PASS
- GitHub/Codespaces HEAD match; missing files=0; different files=0; tracked worktree clean
- JSON/JSONL/MD/TXT format and paired docs: PASS (2 JSON, 1 JSONL, 26 docs, 5 pairs, no errors)
- Fresh Bybit pipeline dry-run: PASS invariants, six frames fresh, but no candidate/Entry Zone created and no Telegram sent
- Telegram final signal flow: regression PASS; actual live Telegram delivery not performed
- Forecast probability/horizon calibration and repeated live scenario lifecycle: NOT VERIFIED

Do not mark production readiness from these tests. No filters were weakened.
