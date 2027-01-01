# KRYPTOMAN — CURRENT SPEC COMPLIANCE MATRIX
Date: 01.01.2027
Current GitHub main HEAD: 2331e3c1c974b2430efd5d66d943e994f72c7ef9
Active Python source code revision: 3605062ed54990a24275ab8c1dd41146e1befc3d (documentation-only commits since this source revision).
Codespaces exact sync at HEAD 40ed557: CONFIRMED (finalize 53157665565; full audit 53157690313 PASS).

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
| GitHub↔Codespaces sync | Exact HEAD match; MISSING=0, DIFFERENT=0; tracked worktree clean | PASS |

## Current test results
- Codespaces full audit run 53157690313: PASS.
- Codespaces regression: 83 passed, 1 skipped, 14 subtests; 90 passed; 136 passed, 9 skipped; correction-entry/Telegram: 66 passed. Total 375 passed, 10 skipped, 14 subtests.
- Current HEAD public Bybit dry-run 53157690447: 30 reports across 3 cycles, 11 unique symbols, 6 directional candidates, 1 final-approved HYPEUSDT scenario, 1 simulated Telegram queue entry, 0 safety violations, 0 exchange orders.
- Telegram was simulated; no external message was sent. Temporal confirmation was not evaluated.

## Remaining blockers
No successful final-approved signal or live Telegram delivery was demonstrated. Reforecast after a stale/consumed Entry Zone needs explicit multi-cycle tests and historical replay. Forecast probability/horizon calibration, profitability after costs and 24/7 reliability remain unverified. This matrix is not production certification.
