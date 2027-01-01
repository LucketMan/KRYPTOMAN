# KRYPTOMAN — CURRENT SPEC COMPLIANCE MATRIX
Date: 01.01.2027
Authoritative policy: MASTER_TRADING_SPEC.md / MASTER_TRADING_SPEC.txt
Current trading-code revision: `b4222e6171f25471b2fb3250de1cd43907c6d328`; exact repository/Codespaces HEAD audited: `622369228d7c20cf941e763e713125ffcaf53cff`. Full audit run `53169287346` passed.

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

## Final same-HEAD verification — 01.01.2027

The current source and repository were audited on exact GitHub/Codespaces HEAD `622369228d7c20cf941e763e713125ffcaf53cff`. Full audit run `53169287346` passed: 98 safe files, MISSING=0, DIFFERENT=0, tracked worktree clean; 11 local runtime/data/config extras preserved; 9 tracked MD/TXT pairs byte-identical; 26 Markdown/TXT files valid, non-empty UTF-8. Python compile/import and JSON/JSONL/MD/TXT validation passed. Regression summary: 375 passed, 10 skipped, 14 subtests across the full audit groups. Codespaces apply `53169048562`, sync finalize `53169261600`, position-risk regression `53169048501` (71 passed), and fresh public Bybit dry-run `53169287269` all succeeded.

The Bybit dry-run covered 3 cycles × 10 symbols (30 reports); 4 directional candidates and 3 preliminary signal approvals appeared, but zero candidates passed the final pipeline gate. No Telegram message or exchange order was sent because the dry-run disabled both. This is correct fail-closed behavior, not a verified live signal. Historical no-lookahead replay, forecast calibration, real Telegram end-to-end delivery and long-duration reliability remain outstanding. This audit does not establish profitability or authorize real-money launch.

Current timeframe policy: weighted direction from 1h/15m with 15m scenario anchor; 30m liquidity/levels and structural-conflict checks; 5m execution/Entry Zone/SL/TP and five-family quality evidence. 30m/5m are not directional votes; 4h/2h are optional context; 1m/2m are excluded.


## Current repository and Codespaces checkpoint — 01.01.2027

The active source snapshot checked in this checkpoint is `88da5a371c789e078dade77b258503ada06f3181`. Codespaces apply workflow run `53169654331` completed successfully against that exact SHA. Its steps passed: source synchronization, Python core compilation, offline regression suites, correction-entry/auxiliary regression suite, three-cycle public Bybit dry-run and conservative runner maintenance.

Exact test output from the apply run: core/offline suite `310 passed, 10 skipped, 14 subtests passed`; auxiliary `tests/` suite `71 passed`. These results establish passing automated checks for this snapshot, not absence of all possible defects.

The public Bybit dry-run covered 3 scan cycles, 30 reports and 11 symbols. It observed 14 directional candidates and 9 preliminary signal candidates, but **0 final-approved scenarios**, **0 Telegram queue entries**, **0 external Telegram messages** and **0 exchange orders**. Telegram and orders were disabled in dry-run. `temporal_gate_verified=false`; temporal observations and required observations were both zero, so temporal confirmation was not tested. The run validates repeated-scan pipeline invariants only, not profitability, live signal delivery or multi-scan temporal confirmation.

The repository documentation and code must be considered aligned only after the subsequent documentation-only commit has also passed the automatic Codespaces apply, finalize-sync and exact-HEAD full-audit workflows. Older SHA/run snapshots elsewhere in this document are historical evidence, not current verification. Do not describe the system as production-certified or authorize real-money launch from compile/tests/dry-run alone.
