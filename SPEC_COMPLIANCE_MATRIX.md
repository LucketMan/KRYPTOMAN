# KRYPTOMAN — CURRENT SPEC COMPLIANCE MATRIX
Date: 01.01.2027
Active Python source change: 34954be38ed5b2fc4ca425eb18aca86deb2535c9.
Dedicated reforecast regression test: e184aff753a893b3ea3dac240d59af379dcbf1bc.
The verification snapshot below predates this documentation status refresh.

## Compliance

| Requirement | Verification | Status |
|---|---|---|
| 1h/30m/15m/5m main frames | MTF policy tests and source audit | PASS |
| 4h/2h context only | MTF policy tests and dry-run diagnostics | PASS |
| 1m/2m completely excluded | Minute-frame exclusion tests and static checks | PASS |
| Prospective structural Entry Zone | 9 structural zones in latest three-cycle dry-run | PARTIAL — no final-approved signal |
| Entry Zone proximity notice | Separate ENTRY_APPROACH path and regression coverage | PARTIAL — external delivery untested |
| Structural SL/TP and Net R/R | Regression coverage and geometry invariants | PARTIAL — no final-approved signal in dry-run |
| Reforecast after stale/consumed path | Alternate validated structural candidates are retried through the final gate; dedicated regression passes | PARTIAL — live successful reforecast not demonstrated |
| Final gate/state consistency | 0 safety violations in three-cycle dry-run | PASS for tested invariants |
| Telegram final LONG/SHORT | Simulated queue had 0 accepted final signals | NOT DEMONSTRATED |
| Manual execution only | No orders, wallet, private API, sizing or leverage access | PASS |
| GitHub ↔ Codespaces sync | Exact HEAD match in latest completed audit; MISSING=0, DIFFERENT=0; tracked worktree clean | PASS for audited snapshot |

## Latest completed full Codespaces audit snapshot

- Run: 53162025021
- Audited source/live HEAD: e184aff753a893b3ea3dac240d59af379dcbf1bc
- 98 safe files inventoried; MISSING=0; DIFFERENT=0; tracked worktree clean; 11 local extras preserved.
- All 9 tracked MD/TXT pairs matched byte-for-byte; 26 Markdown/TXT files were non-empty UTF-8.
- Both local Entry Zone MD/TXT pairs were checked and synchronized.
- MAIN/core compile and import passed; JSON/JSONL/Markdown/TXT validation passed.
- Regression groups: 83 passed/1 skipped/14 subtests; 91 passed; 136 passed/9 skipped; correction-entry/Telegram 66 passed. Total 376 passed, 10 skipped, 14 subtests.

## Latest public Bybit dry-run

- Codespaces apply run: 53161605822, source snapshot e184aff.
- 3 cycles, 30 reports, 11 symbols, 9 directional candidates, 9 prospective structural Entry Zones.
- 0 final-approved signals, 0 Telegram queue entries, 0 safety violations, 0 exchange orders.
- Telegram was simulated; no external message was sent. Temporal confirmation was not evaluated.
- The alternate structural reforecast path is implemented and regression-tested, but the live dry-run still did not produce a final-approved signal. Some plans remained too late at the final gate.

## Remaining production blockers

- Historical no-lookahead replay with fees, slippage and funding has not been completed.
- Forecast probability and time horizon are not statistically calibrated.
- Actual Telegram delivery, longer multi-cycle scenario lifecycle/reforecasting and 24/7 reliability remain unverified.
- No profitability or accuracy guarantee is justified. Do not weaken filters to force more signals.
- The exact-head audit above predates this documentation status refresh; later documentation-only commits must be synced and audited before launch.

This matrix is not production certification.
