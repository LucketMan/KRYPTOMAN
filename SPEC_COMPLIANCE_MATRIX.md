# KRYPTOMAN — CURRENT SPEC COMPLIANCE MATRIX
Date: 01.01.2027
Current GitHub source HEAD: 3605062ed54990a24275ab8c1dd41146e1befc3d
Codespaces exact sync at current HEAD: NOT VERIFIED (full audit workflow startup_failure; last confirmed Codespaces SHA is b17f618cb08f49a12ccebffc52c0cfd89f524d4d).

| Requirement | Current verification | Status |
|---|---|---|
| 1h/30m/15m/5m main frames | Codespaces compile/regression; MTF required frames [5,15,30,60] | PASS |
| 4h/2h context only | MTF policy tests and dry-run output | PASS |
| 1m/2m excluded | Minute-frame exclusion tests and static checks | PASS |
| Prospective structural Entry Zone | 12 zones in three-cycle dry-run | PARTIAL — no final-approved signal |
| Entry Zone proximity notice | Separate ENTRY_APPROACH code path and regressions | PARTIAL — external delivery untested |
| Structural SL/TP and Net R/R | Regression coverage and dry-run geometry invariants | PARTIAL — no final-approved signal |
| Reforecast after stale/consumed path | Target-crossing regression exists; consumed-path multi-cycle replay outstanding | OPEN |
| Final gate/state consistency | 0 safety violations in three-cycle dry-run | PASS for tested invariants |
| Telegram final LONG/SHORT | Simulated queue had 0 accepted final signals | NOT DEMONSTRATED |
| Manual execution only | No orders, wallet, private API, sizing or leverage access | PASS |
| GitHub↔Codespaces sync | Latest full audit could not start: self-hosted runner startup_failure | OPEN |

## Current test results
- Current GitHub HEAD regression: 319 passed, 10 skipped; compile and undefined-name checks PASS.
- Current GitHub correction-entry/auxiliary regression: 66 passed.
- Codespaces root regression at current HEAD: NOT RUN (runner startup_failure).
- Three-cycle public Bybit dry-run: 30 reports, complete coverage, 0 analysis failures, 0 safety violations.
- Outcome: 12 directional candidates, 9 preliminary approvals, 0 final approvals, 0 Telegram queue entries, 0 exchange orders.

## Remaining blockers
No successful final-approved signal or live Telegram delivery was demonstrated. Reforecast after a stale/consumed Entry Zone needs explicit multi-cycle tests and historical replay. Forecast probability/horizon calibration, profitability after costs and 24/7 reliability remain unverified. This matrix is not production certification.
