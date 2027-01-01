# KRYPTOMAN — CURRENT SPEC COMPLIANCE
Date: 01.01.2027
Authoritative policy: MASTER_TRADING_SPEC.md and MASTER_TRADING_SPEC.txt

## Current timeframe policy
- Directional scenario: weighted 1h/15m evidence, with 15m as the scenario anchor.
- 30m: liquidity/levels and genuine structural-conflict checks, not a directional vote.
- 5m: required execution/Entry Zone/SL/TP frame and five-family quality evidence, not a directional vote.
- Context only: 4h and 2h. They can enrich qualitative confidence/structure context but cannot gate direction, Entry Zone, approval or Telegram release by absence, neutrality or direction-only disagreement.
- 1m and 2m are fully excluded from active trading logic: direction, forecast, Entry Zone/candidate/confluence/width, entry reference, SL/TP, risk, quality/MTF, approval, final gate, invalidation, state, queue, dedupe, Telegram or position monitoring. Legacy helpers are inert compatibility only; no active path may consume minute data.

## Current signal/Entry Zone policy
MAIN is the single decision engine. It builds a prospective structural Entry Zone from validated main-frame support/resistance and confirmed 5m+ swings before price reaches the zone. Touch, retest, reaction, recovery, minute candle close or separate entry-confirmation state is not a release condition. The scenario still must pass existing Data Validation, quality/technical-family, MTF, structural-conflict, freshness, SL/TP, cost and Net R/R gates. Do not loosen gates or invent targets to increase signal count.

Telegram releases final actionable LONG/SHORT cards with instrument, direction, Entry Zone/entry reference, SL, TP1/2/3 and structural rationale. A separate informational ENTRY_APPROACH notice is allowed only for an already approved scenario; it is not an entry confirmation and cannot gate or modify a signal. No NO TRADE, WATCH, DEVELOPING, EARLY MOVEMENT or minute diagnostics. Manual trading only; no exchange order execution, wallet/private-account access, leverage or sizing.

## Latest verification — 01.01.2027

- Current source revision: `47711794b614b3e7aaf450021908fdb59b8d65d5`. The MTF policy now separates 1h/15m directional scoring from 30m structure/liquidity and 5m execution. Final same-SHA Codespaces audit is pending; historical run IDs below refer to older commits.
- Active Python source correction: 34954be38ed5b2fc4ca425eb18aca86deb2535c9. Alternate validated structural Entry Zone candidates are retried after stale/consumed TP1 path or opposing structural obstacle; each candidate must pass the unchanged final market gate.
- Dedicated reforecast regression is present in test commit e184aff753a893b3ea3dac240d59af379dcbf1bc.
- Latest exact-head Codespaces audit: run 53162569896 on c8f68bc1ea4e6b6987baddd5ff0345deef7cada0. GitHub and live Codespaces HEAD match; MISSING=0; DIFFERENT=0; tracked worktree clean; 11 local extras preserved.
- Documentation validation: 9 tracked MD/TXT pairs byte-identical; 26 Markdown/TXT files non-empty UTF-8; both local Entry Zone MD/TXT pairs checked and synchronized.
- Regression groups: 83 passed/1 skipped/14 subtests, 91 passed, 136 passed/9 skipped, correction-entry/Telegram 66 passed (376 passed, 10 skipped, 14 subtests). MAIN/core compile and import passed.
- Read-only live preflight: Telegram identity/destination PASS; Supabase connection and required schema/read permissions PASS.
- Fresh public Bybit dry-run run 53162569945: 3 cycles, 30 reports, 11 symbols, 12 directional candidates, 12 prospective structural Entry Zones, 0 final-approved signals, 0 Telegram queue entries, 0 safety violations, 0 exchange orders. Telegram simulated; no external message sent.

## Outstanding production blockers
- Historical no-lookahead replay with fees, slippage and funding has not been completed.
- Forecast probability and time horizon are not statistically calibrated.
- Actual Telegram delivery, longer multi-cycle scenario lifecycle/reforecasting, historical profitability and 24/7 reliability remain unverified. A single alternate-candidate reforecast regression is covered, but live successful reforecast was not demonstrated.
- No profitability or accuracy guarantee is justified. Do not loosen filters to force more signals.

## Forecast limitation
The forecast is deterministic structural inference, not a statistically calibrated probability model. Do not claim a proven hit rate, guaranteed zone touch or profitability.

## Release gate
A successful Codespaces apply or offline test is not a production certificate. The final current-SHA full repository audit, no-lookahead historical replay, and real Telegram end-to-end delivery remain required. Do not start real-money trading before those checks.

## Final verification snapshot — 01.01.2027

- Exact GitHub/Codespaces HEAD: `622369228d7c20cf941e763e713125ffcaf53cff`; live Codespaces HEAD matched exactly.
- Full Codespaces repository audit: run `53169287346` — success. 98 safe files inventoried; MISSING=0; DIFFERENT=0; tracked worktree clean; 11 local runtime/data/config extras preserved. All 9 tracked MD/TXT pairs byte-identical; 26 Markdown/TXT files valid, non-empty UTF-8.
- Codespaces apply: run `53169048562` — success. Compile/import, offline regressions, correction-entry/auxiliary tests and three-cycle public Bybit pipeline invariants passed. Codespaces Git sync finalize: run `53169261600` — success. Position risk/reversal regression: run `53169048501` — success (71 passed).
- Regression groups in the full audit: 83 passed/1 skipped/14 subtests; 90 passed; 136 passed/9 skipped; correction-entry/Telegram 66 passed. Audit summary: 375 passed, 10 skipped, 14 subtests.
- Fresh public Bybit dry-run: run `53169287269` — success; 3 cycles, 10 symbols, 30 reports. 4 directional candidates and 3 preliminary signal approvals were observed, but 0 passed the final pipeline gate. No Telegram messages or exchange orders were sent; both were disabled in dry-run.
- Active MTF roles: weighted direction from 1h/15m with 15m scenario anchor; 30m liquidity/levels and structural-conflict checks; 5m execution/Entry Zone/SL/TP and five-family quality evidence. 30m/5m are not directional votes; 4h/2h are optional context; 1m/2m are excluded.
- Historical no-lookahead replay, forecast calibration, actual Telegram end-to-end delivery and long-duration 24/7 reliability remain unverified. This audit is not proof of profitability and is not production/real-money launch approval.


## Current repository and Codespaces checkpoint — 01.01.2027

The active source snapshot checked in this checkpoint is `88da5a371c789e078dade77b258503ada06f3181`. Codespaces apply workflow run `53169654331` completed successfully against that exact SHA. Its steps passed: source synchronization, Python core compilation, offline regression suites, correction-entry/auxiliary regression suite, three-cycle public Bybit dry-run and conservative runner maintenance.

Exact test output from the apply run: core/offline suite `310 passed, 10 skipped, 14 subtests passed`; auxiliary `tests/` suite `71 passed`. These results establish passing automated checks for this snapshot, not absence of all possible defects.

The public Bybit dry-run covered 3 scan cycles, 30 reports and 11 symbols. It observed 14 directional candidates and 9 preliminary signal candidates, but **0 final-approved scenarios**, **0 Telegram queue entries**, **0 external Telegram messages** and **0 exchange orders**. Telegram and orders were disabled in dry-run. `temporal_gate_verified=false`; temporal observations and required observations were both zero, so temporal confirmation was not tested. The run validates repeated-scan pipeline invariants only, not profitability, live signal delivery or multi-scan temporal confirmation.

The repository documentation and code must be considered aligned only after the subsequent documentation-only commit has also passed the automatic Codespaces apply, finalize-sync and exact-HEAD full-audit workflows. Older SHA/run snapshots elsewhere in this document are historical evidence, not current verification. Do not describe the system as production-certified or authorize real-money launch from compile/tests/dry-run alone.
