# KRYPTOMAN — CURRENT SPEC COMPLIANCE MATRIX
Date: 01.01.2027
Authoritative policy: MASTER_TRADING_SPEC.md / MASTER_TRADING_SPEC.txt
Current source policy: weighted 1h/15m direction; 30m liquidity/levels and structural conflict; 5m execution/Entry Zone/SL/TP. Current repository HEAD is updated after this matrix snapshot; final same-SHA audit pending.

## Compliance

| Requirement | Verification | Status |
|---|---|---|
| 1h/15m directional scenario; 30m structure; 5m execution | MTF policy tests and source audit | FINAL AUDIT PENDING |
| 4h/2h context only | MTF policy tests and dry-run diagnostics | PASS |
| 1m/2m completely excluded | Minute-frame exclusion tests and static checks | PASS |
| Prospective structural Entry Zone | Latest dry run produced 12 prospective structural zones | PARTIAL — no final-approved signal |
| Entry Zone proximity notice | Separate ENTRY_APPROACH path and regression coverage | PARTIAL — external delivery untested |
| Structural SL/TP and Net R/R | Regression coverage and geometry invariants | PARTIAL — no final-approved signal in dry-run |
| Reforecast after stale/consumed path | Alternate validated structural candidates are retried through unchanged final gate; dedicated regression passes | PARTIAL — live successful reforecast not demonstrated |
| Final gate/state consistency | Dry-run recorded 0 safety violations | PASS for tested invariants |
| Telegram final LONG/SHORT | Simulated queue had 0 accepted final signals | NOT DEMONSTRATED |
| Manual execution only | No orders, wallet, private API, sizing or leverage access | PASS |
| GitHub ↔ Codespaces sync | Exact HEAD match; MISSING=0, DIFFERENT=0; tracked worktree clean | PASS for audited snapshot |

## Latest completed full Codespaces audit

- Run: 53162569896 (completed successfully on 01.01.2027).
- Audited source/live HEAD: c8f68bc1ea4e6b6987baddd5ff0345deef7cada0.
- 98 safe files inventoried; MISSING=0; DIFFERENT=0; tracked worktree clean; 11 local extras preserved.
- All 9 tracked MD/TXT pairs matched byte-for-byte; 26 Markdown/TXT files were non-empty UTF-8.
- Both local Entry Zone MD/TXT pairs were checked and synchronized.
- MAIN/core compile and import passed; JSON/JSONL/Markdown/TXT validation passed.
- Regression groups: 83 passed/1 skipped/14 subtests; 91 passed; 136 passed/9 skipped; correction-entry/Telegram 66 passed. Total 376 passed, 10 skipped, 14 subtests.

## Latest public Bybit dry-run

- Run: 53162569945, completed successfully on source HEAD c8f68bc1ea4e6b6987baddd5ff0345deef7cada0.
- 3 cycles, 30 reports, 11 symbols, 12 directional candidates, 12 prospective structural Entry Zones.
- 0 final-approved signals, 0 Telegram queue entries, 0 safety violations, 0 exchange orders.
- Telegram was simulated; no external message was sent. Temporal confirmation was not evaluated.
- The alternate structural reforecast path is implemented and regression-tested, but the live dry-run did not produce a final-approved signal or demonstrate a successful live reforecast.

## Remaining production blockers

- Historical no-lookahead replay with fees, slippage and funding has not been completed.
- Forecast probability and time horizon are not statistically calibrated.
- Actual Telegram delivery, longer multi-cycle scenario lifecycle/reforecasting and 24/7 reliability remain unverified.
- No profitability or accuracy guarantee is justified. Do not weaken filters to force more signals.
- This matrix is not production certification. Do not launch real-money trading based on technical checks alone.

## Current revision note — 01.01.2027
The active MTF implementation now derives direction from weighted 1h and 15m evidence, uses 15m as the scenario anchor, uses 30m for liquidity/levels and genuine structural-conflict checks, and uses 5m for execution/Entry Zone/SL/TP plus the five-family quality gate. Neither 30m nor 5m is a directional vote. The 4h/2h context remains optional; 1m/2m remain excluded. Current same-SHA full Codespaces audit is pending. The historical audit and dry-run details above are retained as historical evidence only.
