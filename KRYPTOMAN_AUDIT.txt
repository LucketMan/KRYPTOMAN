# KRYPTOMAN AI — REPOSITORY AUDIT / 20.12.2026
Repository: LucketMan/KRYPTOMAN
Branch: main
Scope: runtime Python, minute-frame decision dependencies, Entry Zone, scenario lifecycle, Telegram, tests, README and MD/TXT policy.

## Confirmed defects found and source corrections
- Legacy _pullback_entry_candidates consumed 1m swing/pullback keys, minute ATR and 1m liquidity sweep levels to add/alter candidate zones. Replaced with validated MTF support/resistance and confirmed 5m+ swing candidates only.
- _entry_zone_confluence_sources added 1m swing/liquidity as entry confluence. Removed those sources; structural S/R, confirmed MTF swings and Fibonacci context remain.
- Scenario construction carried a 1m counter-impulse event, minute depth and candidate zone into the signal path. Removed that block and explicitly clear legacy pullback/early-warning context.
- Entry-zone width used atr14_1m when present. Changed to validated main MTF ATR only.
- Live scan had a timeframe == "1" branch aggregating 1m candles into 2m. Removed from active scan path.
- Position monitor could read persisted opposite-side 1m warning as a veto helper. Disabled the compatibility helper and removed minute-warning scan from runtime.
- Entry-confirmation text described a later 1m close after zone touch. Replaced with immediate actionable planned MTF zone wording; no candle/touch/retest requirement.
- Final scan log falsely stated 1m pullback confirmation was required. Corrected to required main-frame MTF (1h/30m/15m/5m) + fresh final structural/risk gate; 4h/2h are optional context.
- Regression tests had previously encoded 1m pullback/confirmation as expected behavior. Replaced with tests asserting minute fields are inert and MTF structure creates zones.

## Active architecture
- MAIN is the single scanner/decision engine.
- Main required trade frames are 1h, 30m, 15m, 5m; 4h/2h are optional context only and cannot gate a qualified scenario.
- impulse_forecast.py is a disabled compatibility module; it does not forecast or gate trades.
- Telegram sends only actionable LONG/SHORT cards. Separate ENTRY_APPROACH/proximity/zone-arrival notices are disabled; Entry Zone lifecycle tracking remains internal. No automatic execution or account access.
- Existing Data Validation, MTF, structure, cost, SL/TP, Net R/R, dedup and final gate remain in place. The final pre-Telegram gate now propagates rejection into report and persisted scenario status.

## Documentation
MASTER_TRADING_SPEC and README describe current behavior. Audit/compliance docs must distinguish current policy from historical notes. Any legacy text describing 1m/2m feed, 1m-to-2m aggregation, minute entry timing or 120-second minute lifecycle is archival and superseded, not a current requirement.

## Current limitations / honest status
- Structural direction and prospective zone are deterministic MTF inference, not a statistically calibrated probability forecast. forecast_probability and forecast_horizon_minutes remain uncalibrated/unset.
- A single public-data dry run may fail to produce a candidate because no current market setup passes the existing filters; this is not permission to loosen filters.
- Compile, full regression, fresh Bybit pipeline, Telegram final-signal simulation and Codespaces SHA synchronization must all pass on the same final commit before considering launch. This report does not claim profitability or production readiness.


## Validation snapshot — 20.12.2026
Verified source SHA at the time of this validation: 8ecf4d0346162a3394582d20f0b1b12393f2b9fc.

- Codespaces Apply workflow: SUCCESS; Python compile and MAIN import PASS.
- Full offline regression suite: 303 passed, 10 skipped, 14 subtests passed.
- Additional audit groups: 83 passed/1 skipped/14 subtests; 86 passed; 134 passed/9 skipped. The audit's tests-directory group also reported 57 passed. These are grouped suites and overlap with the full regression count; do not add them as unique tests.
- Fresh public Bybit one-cycle dry-run: PASS_PIPELINE_INVARIANTS. All six configured frames were present and fresh in that historical run; at that time the source treated 4h/2h as mandatory, a policy later superseded. Telegram and exchange orders were disabled.
- Important live dry-run result: no unified MTF candidate passed; Entry Zone was NOT_CREATED and result was SCENARIO_NOT_CREATED. This confirms pipeline invariants and fail-closed filters, not a successful live signal or Entry Zone forecast.
- Full Codespaces repository audit: SUCCESS. Reference HEAD and live HEAD both matched 8ecf4d0346162a3394582d20f0b1b12393f2b9fc; missing tracked files=0, different files=0, tracked worktree clean. Fourteen untracked/local runtime files were preserved.
- JSON valid files=2; JSONL valid files=1; 26 MD/TXT files valid UTF-8/nonempty; 5 paired MD/TXT docs checked; formatting/pair errors=0.
- Audit run: 50604803634. Apply run: 50604707873. Fresh market validation: 50604803569.

## Remaining release blockers
A live cycle has not yet produced a final approved scenario and Entry Zone. Multi-cycle scenario persistence/recalculation, final Telegram delivery end-to-end and statistically calibrated forecast probability/horizon remain unproven. Therefore this bot is not certified for production/24×7 trading and no profitability claim is made.


## Latest final-SHA verification — 20.12.2026 (supersedes earlier snapshot above)
Latest audited main SHA: 6ce6e8a78899c747ec9be6824204cccdf5c83215.

- Position risk/reversal regression workflow 50606616921: SUCCESS; compile core and test files, undefined-name check, and position-risk regression all passed.
- Full Codespaces repository audit 50606688895: SUCCESS. All job steps passed: refresh remote-main audit reference, live Codespaces repository audit, Python compile/MAIN import, MD/TXT spec alignment, JSON/JSONL/MD/TXT and paired-doc validation, regression groups 1–3, correction-entry/final-only Telegram regression, cleanup and runner maintenance.
- Codespaces finalize/sync workflow 50606666106: SUCCESS. Fast-forward to main, removed confirmed legacy KRYPTONITE artifact and old generated backups, read-only Telegram/Supabase preflight, post-sync compile and focused safety smoke tests passed.
- Fresh Bybit market validation dry-run 50606688941: SUCCESS. Verified applied revision and ran fresh public market data through real analysis/final gates. No actionable trade candidate/Entry Zone was generated in that cycle; no Telegram message or exchange order was sent. This is a pipeline/invariant pass, not an end-to-end signal proof.
- GitHub and live Codespaces repository audit were run against the same SHA; missing tracked files=0, differing tracked files=0 and tracked worktree clean (per audit workflow).

## Remaining limitations — not production certification
Live signal generation and Entry Zone output in a passing market cycle, repeated scenario lifecycle/invalidation, actual Telegram delivery, forecast probability/horizon calibration, profitability and long-term 24/7 reliability remain unverified. Keep all quality/risk filters intact; a no-candidate dry run is not a reason to weaken them. Automated repo checks passing does not prove a profitable or production-ready trading system.


## Final repository/Codespaces verification — 20.12.2026

Final documentation/repository SHA: fdf83a2c8b879ed1ca09e67f97912356ede84e44. The underlying audited trading-code SHA remains 6ce6e8a78899c747ec9be6824204cccdf5c83215; the commits after it were documentation and README alignment only.

- Full Codespaces repository audit run 50607355813: SUCCESS on final repository SHA. Live Codespaces HEAD and GitHub main HEAD matched exactly (fdf83a2c8b879ed1ca09e67f97912356ede84e44); source hash comparison PASS; tracked worktree clean; missing tracked files=0; differing tracked files=0.
- Audit passed Python compileall, MAIN import, MD/TXT spec alignment, JSON/JSONL/MD/TXT UTF-8/nonempty and paired-doc checks, regression groups 1–3, correction-entry/final-only Telegram regression group, cleanup and runner maintenance.
- Test groups reported 83 passed/1 skipped/14 subtests; 87 passed; 134 passed/9 skipped; tests/ 58 passed. Groups overlap and are not additive unique totals.
- Fresh public Bybit validation run 50607355765: SUCCESS / PASS_PIPELINE_INVARIANTS on the exact final SHA. 10 selected contracts were scanned across the six configured frames (4h, 2h, 1h, 30m, 15m, 5m) under the prior strict-six-frame policy; that requirement is now superseded. No candidate passed MTF/final filters; Entry Zone remained NOT_CREATED and result was SCENARIO_NOT_CREATED. This is a conservative rejection on current market data, not a successful live signal or forecast demonstration. Telegram and exchange orders were disabled; nothing was sent or executed.
- Current Codespaces has four local untracked policy/status MD/TXT files that the audit preserved rather than deleting; they are not part of GitHub main. Canonical tracked source and tracked documents match main. These local extra files should not be treated as repository source of truth.

## Release status
Static/code regressions and exact tracked GitHub↔Codespaces synchronization passed. However, a live approved LONG/SHORT with emitted Entry Zone, repeated multi-cycle scenario recalculation/invalidation, and real Telegram delivery have not been end-to-end demonstrated. Forecast probability/horizon calibration, profitability and 24/7 reliability remain unverified. Do not claim production certification or guaranteed profitable trading based on these checks.


## Prospective Entry Zone — latest source behavior
- MAIN now explicitly records `entry_zone_forecast_status=PROSPECTIVE_MTF_STRUCTURAL_PULLBACK`, the selected structural basis, and the four mandatory main frames; 4h/2h are optional context.
- `entry_zone_waits_for_touch` and `entry_zone_waits_for_minute_confirmation` are explicitly false: the calculated zone is planned before price touch and does not create a minute confirmation lifecycle.
- This is deterministic structural inference, not a statistically calibrated forecast. Probability and horizon remain unset; no win-rate or profitability guarantee is claimed.
- Existing approved MTF support/resistance and confirmed swing candidates, quality/Data Validation/structure/risk checks and fail-closed TP/SL logic are preserved. No thresholds were loosened.
- Repeated live signal delivery, statistical calibration and profitability remain separate production validation items; passing source tests does not establish them.


## Latest regression evidence (20.12.2026)
- Commit `4fafc4c01b2ba83670f623267a077bbf6166b96d`: Position risk and reversal regression workflow SUCCESS; compile checks passed; 314 unit tests passed with 10 skipped; 59 pytest tests passed.
- These automated suites verify code safety and minute-frame exclusion assertions, but do not prove that a live Bybit market produced a qualified signal, that Telegram delivered it end-to-end, or that forecast outcomes are profitable/calibrated.
- The full Codespaces parity audit must pass against the current main SHA before declaring GitHub/Codespaces synchronized.


## Current source correction — 20.12.2026 (latest code revision)

- Main trading admission now requires only 1h/30m/15m/5m. 4h/2h are optional context and cannot veto due to missing data, neutral direction, or direction-only disagreement.
- MTF direction scoring now uses the four main frames only; 4h/2h remain available for contextual report and structural candidate enrichment.
- The hard senior-structure conflict loop is restricted to 1h (a required main frame); 4h/2h no longer set hard higher-frame conflict or final-gate majority opposition.
- Per-frame MTF alignment now compares required main frames only and records 4h/2h separately as optional context, so their opposing direction does not poison a main-frame report.
- Final approval coverage and symbol preflight require 1h/30m/15m/5m only. The six-frame scan may still collect optional 4h/2h context when available.
- Entry Zone is prospective and the signal path does not wait for price touch, retest, reaction or minute confirmation. Entry confirmation compatibility hook is disabled.
- Added regression file tests/test_optional_context_timeframes_and_prospective_entry.py for absent, neutral and opposing 4h/2h context and disabled wait hook.
- Current source commit: 15769436cfd292d90d362a6178c3717549a8e547. Test execution, full action audit and live Codespaces parity are still PENDING; do not infer them from prior historical snapshots.
- Earlier audit sections and SHA snapshots are historical results from older code; they do not certify this new 4h/2h policy revision.


## Final code/test status for the current requirement set — 20.12.2026

- Main code revision: 2302afcb54578e2d321ec7ec8d12233274af62fa (KRYPTOMAN v3.2.37).
- Hidden signal-release dependency found and removed: Telegram eligibility previously required snapshot.entry_confirmation_state == CONFIRMED even though the entry-confirmation hook was disabled. This could silently prevent every approved prospective signal from reaching Telegram. Eligibility now checks a valid PROSPECTIVE_MTF_STRUCTURAL_PULLBACK zone with waits-for-touch/minute-confirmation explicitly false; snapshot state is PROSPECTIVE_ZONE_READY.
- Required timeframe admission is 1h/30m/15m/5m. 4h/2h are optional context and cannot hard-veto direction, Entry Zone, final approval or Telegram release due to absence, neutrality or direction-only disagreement. Opposing 4h/2h CHoCH/BOS remains diagnostic/context only; main-frame structure/risk checks remain.
- Entry Zone is calculated from validated main-frame support/resistance and confirmed 5m+ structure before price touch. The final signal path has no required touch/retest/reaction/minute-candle confirmation. A forecast-ready zone must have valid entry and low/high geometry.
- Optional 4h/2h support is surfaced as qualitative context confidence (SUPPORTIVE_4H_2H_CONTEXT / OPPOSING_4H_2H_CONTEXT / MIXED / NEUTRAL-UNAVAILABLE); this label is uncalibrated and informational only, not a probability or gate.
- GitHub regression workflow 50614037050 on the current code/tests: compile core modules PASS, compile regression files PASS, undefined-name check PASS, 315 tests PASS, 10 skipped.
- Codespaces sync/auxiliary regression/one-cycle public Bybit smoke on the exact final commit: pending final apply workflow. No live Telegram signal or exchange order was sent/executed.


## Current requirement-set implementation and verification (20.12.2026)

- Code: KRYPTOMAN v3.2.37; main.py source commit 2302afcb54578e2d321ec7ec8d12233274af62fa.
- Required trading frames: 1h/30m/15m/5m. 4h/2h are optional context only; no missing, neutral or direction-only disagreement is a hard signal gate.
- Entry Zone is prospective, calculated before market touch. No touch, retest, reaction or 1m/2m confirmation gate. The hidden Telegram gate requiring entry_confirmation_state=CONFIRMED was removed; valid prospective zone metadata now makes an approved scenario Telegram-eligible.
- Optional 4h/2h support/opposition is reported as qualitative context confidence; it is uncalibrated and does not change direction or admission.
- GitHub regression run 50614135320: core compile PASS, regression compile PASS, undefined-name check PASS, 315 tests PASS, 10 skipped.
- Final Codespaces source parity, auxiliary regressions and public Bybit one-cycle dry-run are pending the final apply workflow. No live Telegram signal or exchange order has been sent/executed.


## Final requirement-set verification — 20.12.2026

- Main trading logic source: 3d3a7e9e58756f02add20c9f80f26b829bcf66ef. Current repo/test/documentation HEAD at validation: ed801d8583a3239cda10b085ad8d1bafa6e2b476.
- Required trading frames 1h/30m/15m/5m; 4h/2h optional context only. Context support/opposition is reported qualitatively and never hard-gates direction, Entry Zone, approval or Telegram release.
- Entry Zone is prospective and sent before price touch when the scenario passes quality, structure, risk and data checks. Removed hidden Telegram eligibility requirement for entry_confirmation_state=CONFIRMED; valid prospective zone metadata now qualifies as PROSPECTIVE_ZONE_READY. No touch/retest/reaction/1m/2m confirmation gate.
- Added official Bybit api.bytick.com fallback after primary api.bybit.com failures; dynamic universe remains dynamic and no fixed-symbol fallback was added.
- GitHub regression run 50614978182: compile PASS, undefined-name check PASS, 316 tests PASS, 10 skipped.
- Codespaces apply run 50614978160: applied 79 files from exact current main commit ed801d8583a3239cda10b085ad8d1bafa6e2b476; Codespaces branch main and SYNCED_HEAD exact match.
- Codespaces offline regression: 306 passed, 10 skipped, 14 subtests passed. Correction-entry and auxiliary regressions: 68 passed. One-cycle public Bybit pipeline smoke: PASS; 10 contracts, 60 timeframe analyses, 10 unified reports, 0 failed analyses, coverage COMPLETE.
- Historical 20.12.2026 live scan notes above are archival. The 01.01.2027 three-cycle validation results are recorded below.


## Latest policy/documentation alignment — 20.12.2026
This section supersedes earlier conflicting active-policy wording and older pending/verified snapshots; those historical results apply only to their listed SHAs.
- Main trading frames are 1h/30m/15m/5m. 4h/2h are optional context only. 1m/2m are fully excluded from active trading decisions.
- Prospective Entry Zone is calculated from validated main-frame S/R and confirmed 5m+ structure before price touch. No touch, retest, reaction or minute confirmation is required for signal release.
- Existing Data Validation, quality, MTF, structure, freshness, cost, SL/TP, Net R/R, dedup and final gates remain. Telegram is final actionable LONG/SHORT only; user manually executes.
- Current verified code/test snapshot: ed801d8583a3239cda10b085ad8d1bafa6e2b476. GitHub run 50614978182: compile/undefined-name PASS, 316 tests PASS, 10 skipped. Codespaces apply 50614978160 applied 79 files at exact ed801; Codespaces offline tests 306 passed/10 skipped/14 subtests; correction-entry/auxiliary regression 68 passed; public Bybit pipeline smoke passed (10 contracts, 60 timeframe analyses, 10 reports, 0 failed analyses).
- The dry-run had no approved candidate/Entry Zone, no Telegram message and no exchange order. This does not prove a live signal can be delivered, forecast probability/horizon calibration, profitability or 24/7 reliability.
- Current GitHub docs alignment commits are newer than the verified Codespaces SHA. Codespaces must be reapplied/audited against the latest documentation HEAD before claiming full exact sync.


## Technical audit follow-up — 01.01.2027

Verified source HEAD: b17f618cb08f49a12ccebffc52c0cfd89f524d4d.

### Code corrections applied
- The Telegram gateway suppresses ENTRY_APPROACH/proximity/zone-arrival notices even for approved scenarios. Entry Zone lifecycle tracking remains internal; only final actionable LONG/SHORT signals are deliverable.
- Structural TP deduplication now enforces both exchange tick precision and a minimum 0.05% entry-price separation. The final pre-Telegram gate independently checks TP spacing.
- Scenario construction removes structural targets already crossed by live price and promotes the next unconsumed structural targets only when three future levels remain; otherwise it fails closed.
- Final pre-Telegram rejection now changes report final_approved to false, records REJECTED_FINAL_GATE and the exact reason, invalidates the persisted scenario, and prevents a misleading approved state.
- Fresh-market validation now performs three repeated scans rather than one and records final-gate rejection reasons.

### Verification on this HEAD
- Full Codespaces repository audit run 53156381888: PASS.
- 98 tracked safe project files checked; MISSING=0, DIFFERENT=0; GitHub reference HEAD and live Codespaces HEAD matched exactly.
- MAIN import and core compilation: PASS.
- MASTER_TRADING_SPEC Markdown/TXT alignment and JSON/JSONL/Markdown/TXT paired-document checks: PASS.
- Codespaces regression groups: 83 passed, 1 skipped, 14 subtests passed; 90 passed; 136 passed, 9 skipped; correction-entry and auxiliary tests: 66 passed. Total: 375 passed, 10 skipped, 14 subtests passed.
- Three-cycle public Bybit dry run in Codespaces: PASS_PIPELINE_INVARIANTS; 30 unified reports across 3 scans, 9 directional signal candidates, 0 final-approved scenarios, 0 Telegram messages, 0 exchange orders. All 9 candidates were rejected by the final market gate: 6 SHORT setups had structural support before TP1; 3 setups had already consumed at least 60% of the planned TP1 path. This is a safe no-signal result, not evidence of profitability.
- Hosted GitHub runner validation was blocked by HTTP 403 from both official Bybit REST hosts. The self-hosted Codespaces validation succeeded.

### Not yet proven / launch restriction
- No historical, fee-and-slippage-aware, no-lookahead profitability backtest has been completed. Forecast probabilities and horizons are not statistically calibrated.
- The three-cycle dry run intentionally isolates temporal confirmation and does not prove multi-candle confirmation, live Telegram delivery, future signal availability, or trading profitability.
- Do not launch for real-money trading on the strength of these technical checks alone. A separate historical replay and subsequent controlled Telegram delivery check are still required.


## Current HEAD audit correction — 01.01.2027

- Current GitHub main source HEAD at the start of this verification: 3605062ed54990a24275ab8c1dd41146e1befc3d.
- GitHub regression at that HEAD: compile and undefined-name checks PASS; 319 tests passed, 10 skipped; correction-entry/auxiliary regression: 66 passed.
- Full Codespaces audit run 53156571224 ended with startup_failure before any job started because the self-hosted runner did not start. Exact Codespaces sync at current source HEAD is NOT VERIFIED; last confirmed exact sync is older b17f618.
- The three-cycle public Bybit dry-run with 0 final-approved signals remains an older b17f618 result, not a current-HEAD dry-run.
- No .cmd or .bat files exist in the current GitHub tree. The project currently documents Python invocation in README; there is no separate CMD launcher to validate.
- Launch restriction remains: do not treat these tests as proof of profitability or live signal delivery. Current Codespaces sync/audit, a fresh market dry-run on the same SHA, historical no-lookahead replay with fees/slippage/funding, and controlled Telegram delivery verification remain outstanding.


## Latest source correction and full audit — 01.01.2027

- Active Python source change: 34954be38ed5b2fc4ca425eb18aca86deb2535c9. It adds alternate validated structural Entry Zone candidates after final-gate rejection for stale/consumed TP1 path, opposing support/resistance before TP1, or a stale/too-distant correction zone. Each alternate must pass the same final market gate; quality, MTF, structural, cost and Net R/R filters are not weakened.
- Dedicated regression test for reforecasting an alternate structural Entry Zone passed in test commit e184aff753a893b3ea3dac240d59af379dcbf1bc.
- Exact Codespaces audit run 53162025021 on e184aff: 98 safe files; MISSING=0; DIFFERENT=0; tracked worktree clean; 11 local extras preserved; 9 MD/TXT pairs byte-identical; 26 Markdown/TXT files non-empty UTF-8; both local Entry Zone MD/TXT pairs synchronized.
- Regression totals: 83 passed/1 skipped/14 subtests; 91 passed; 136 passed/9 skipped; correction-entry/Telegram 66 passed. Total 376 passed, 10 skipped, 14 subtests.
- Fresh public Bybit dry-run within Codespaces apply run 53161605822: 3 cycles, 30 reports, 11 symbols, 9 directional candidates, 9 prospective structural Entry Zones, 0 final-approved scenarios, 0 Telegram queue entries, 0 safety violations, 0 exchange orders. Telegram simulated; no external message sent. Temporal confirmation was not evaluated.
- The reforecast regression passed, but the live dry-run still produced no final-approved signal; some candidates remained too late at the final gate. No successful live reforecast or actionable signal was demonstrated.
- Historical no-lookahead replay with fees/slippage/funding, calibrated forecast probability/horizon, actual Telegram delivery and 24/7 reliability remain outstanding. Do not launch for real-money trading on technical checks alone.


## Latest exact-head verification — 01.01.2027

- Latest completed full Codespaces audit: run 53162569896; GitHub main and live Codespaces HEAD both c8f68bc1ea4e6b6987baddd5ff0345deef7cada0.
- 98 safe files inventoried; MISSING=0; DIFFERENT=0; tracked worktree clean; 11 local extras preserved.
- All 9 tracked MD/TXT pairs byte-identical; 26 Markdown/TXT files non-empty UTF-8; both local Entry Zone MD/TXT pairs checked and synchronized.
- MAIN/core compile and import passed; JSON/JSONL/Markdown/TXT validation passed. Regression groups: 83 passed/1 skipped/14 subtests; 91 passed; 136 passed/9 skipped; correction-entry/Telegram 66 passed. Total 376 passed, 10 skipped, 14 subtests.
- Latest public Bybit dry-run: run 53162569945 on the same HEAD; 3 cycles, 30 reports, 11 symbols, 12 directional candidates, 12 prospective structural Entry Zones, 0 final-approved signals, 0 Telegram queue entries, 0 safety violations, 0 exchange orders. Telegram simulated; no external message sent.
- Therefore technical and repository checks pass, but no actionable live signal was demonstrated. Historical no-lookahead replay with fees/slippage/funding, calibrated forecast probability/horizon, actual Telegram delivery, successful live reforecast and 24/7 reliability remain unverified. Do not launch for real-money trading.

## Superseding current-status addendum — 01.01.2027

This historical audit snapshot is superseded by the current MTF policy and verification state. The active role split is: 1h/15m provide weighted directional evidence (15m scenario anchor); 30m provides liquidity/levels and genuine structural-conflict checks; 5m provides execution/Entry Zone/SL/TP and five-family quality evidence, but is not a directional vote. 4h/2h are optional context; 1m/2m are excluded. Existing risk, Data Validation, structural, cost and Net R/R gates are retained.

The Codespaces apply workflow on parent revision `dd3098006f6c7676871191d5c3a7aa45a0c98903` passed compile, offline tests, correction-entry regressions and three-cycle public Bybit pipeline invariants. A subsequent MTF source refinement exposed and corrected a docstring syntax error and one regression fixture; current same-SHA validation is being rerun. The earlier hosted Bybit dry-run returned HTTP 403 from both official REST endpoints and is not valid market evidence. No external Telegram message or exchange order was sent in the dry-run. Historical replay, actual Telegram end-to-end delivery and long-duration reliability remain unverified. This document does not authorize launch.

## Latest exact-head verification — 01.01.2027

Verified GitHub/Codespaces HEAD: `49b4bf2f20dc220c1d7e58a5d687e5cba1bdde49`. Sync-finalize workflow `53170849554` and full Codespaces audit `53170878672` passed against this exact HEAD. The audit inventoried 98 safe files, with MISSING=0, DIFFERENT=0, matching reference/live HEAD, and a clean tracked worktree. Eleven local runtime/data/config extras were preserved. All 9 required MD/TXT pairs matched; 26 Markdown/TXT files were valid non-empty UTF-8; JSON/JSONL validation and MAIN import/compile passed.

Regression groups: 83 passed, 1 skipped, 14 subtests; 91 passed; 136 passed, 9 skipped; 72 passed. Total: 382 passed, 10 skipped, 14 subtests.

Fresh Bybit dry-run `53170878566`: 3 cycles, 30 reports, 11 distinct symbols; 12 preliminary approvals, 0 final-approved scenarios, 0 Telegram queue entries. Telegram and exchange orders were disabled. `temporal_gate_verified=false`, with 0 temporal observations and 0 required observations. This validates pipeline invariants only; it does not prove a live signal, temporal confirmation, profitability, or long-duration reliability. Historical no-lookahead replay and forecast calibration remain unverified. This audit is not production/real-money launch approval.


## Current verified repository / Codespaces checkpoint — 01.01.2027

This checkpoint supersedes all earlier status snapshots in this document. Exact verified GitHub main and live Codespaces HEAD at audit time: `9c144cbfb54e312d7bcceebca2e5a6d20b20fb80`.

- Codespaces sync-finalize workflow run `53180251272`: SUCCESS; live branch `main`, live HEAD exactly matches GitHub main.
- Full Codespaces repository audit run `53180282349`: SUCCESS on the same HEAD. Reference/live HEAD matched; source hash comparison passed; MISSING=0; DIFFERENT=0; tracked worktree clean.
- Audit inventory: 99 safe workspace files; 11 local-only runtime/data/config/runner-template extras were preserved rather than deleted. These include SQLite/runtime state, JSONL market/news logs and locks, local VS Code settings and runner templates. They are intentionally outside the tracked source tree.
- Documentation/format audit: all 9 required MD/TXT pairs byte-identical; 26 Markdown/TXT files valid, non-empty UTF-8; 2 JSON files and 2 JSONL files valid; FORMAT_DOC_ERRORS=[].
- Python compile and MAIN import passed. Regression groups: 83 passed / 1 skipped / 14 subtests; 93 passed; 134 passed / 9 skipped; 72 passed. Total: 382 passed, 10 skipped, 14 subtests.
- Telegram and Supabase read-only configuration preflight both exited 0. Codespaces focused safety regression group: 106 passed.
- Fresh public Bybit dry-run run `53180282401`: 3 scan cycles × 10 symbols = 30 reports; 14 directional candidates; 10 preliminary signal approvals; 14 structural Entry Zones observed; 0 final-approved signals; 0 Telegram queue entries; 0 exchange orders; 0 safety violations. Telegram delivery was simulated only; no external message was sent.
- Temporal confirmation was NOT verified: the three cycles reused the same closed 5m candle timestamp, temporal observations were 0, and `temporal_gate_verified=false`. Do not describe this as multi-cycle temporal validation.
- The dry-run proves pipeline invariants and successful market-data analysis only. It does not prove a correct live signal, forecast accuracy, win rate, profitability, real Telegram delivery or 24/7 reliability.

## Remaining release blockers

1. Complete historical no-lookahead replay with fees, spread, slippage and funding.
2. Calibrate forecast probability and horizon on a separate validation set; do not treat indicator dominance as success probability.
3. Verify true temporal confirmation across distinct closed-candle timestamps and normal scan intervals.
4. Diagnose why all 30 reports were rejected before final approval, including the 4-of-5 technical-family gate and final opposing-structure gate. Improve signal quality only through measured evidence; do not weaken safety gates to force signals.
5. Validate Entry Zone lifecycle, stale/consumed target handling, SL invalidation and TP reachability on historical and forward paper data.
6. Perform controlled end-to-end Telegram delivery verification and longer-duration 24/7 reliability testing.

No automated exchange execution, exchange orders or private account access were used. This checkpoint is not a profitability certification and does not authorize real-money trading.


## Latest post-documentation same-head verification — 01.01.2027

Verified code baseline and synchronized documentation HEAD: `e1d3c3e8ba0d59fa921b25123ba19fe5ad3dcbb7`.

- Codespaces sync-finalize run `53180963674`: SUCCESS; live branch `main`, exact HEAD synchronized.
- Full Codespaces repository audit run `53180993182`: SUCCESS on exact GitHub/Codespaces HEAD `e1d3c3e8ba0d59fa921b25123ba19fe5ad3dcbb7`.
- Source comparison: MISSING=0, DIFFERENT=0, source hash comparison PASS, tracked worktree CLEAN. Audit inventory: 99 safe workspace files; 11 local-only runtime/data/config/runner-template extras were preserved intentionally.
- All 9 required MD/TXT pairs byte-identical; 26 Markdown/TXT files valid, non-empty UTF-8; 2 JSON and 2 JSONL files valid; FORMAT_DOC_ERRORS=[].
- Python compile and MAIN import passed. Regression groups: 83 passed / 1 skipped / 14 subtests; 93 passed; 134 passed / 9 skipped; 72 passed. Total: 382 passed, 10 skipped, 14 subtests.
- Telegram and Supabase read-only configuration preflight: both exit 0. Post-sync focused safety smoke: 106 passed.
- Fresh public Bybit dry-run run `53180993161`: 3 scan cycles × 10 symbols = 30 reports; 16 directional candidates; 13 signal candidates; 3 final-approved cycle results representing one recurring HYPEUSDT LONG scenario; 1 simulated queue insertion; 0 external Telegram messages; 0 exchange orders; 0 safety violations.
- The same HYPEUSDT scenario repeated across all three cycles. The cycles used the same closed 5m candle timestamp; temporal observations remained 0 and `temporal_gate_verified=false`. This is not proof of multi-scan temporal confirmation. The strategy intentionally does not wait for two new 5m candles before creating a scalp scenario.
- This dry run validates the live-data pipeline and one simulated final-gate pass. It does not prove that the signal would win, that its SL/TP are statistically sound, or that Telegram delivery and long-duration reliability work in production.

## Outstanding work — do not treat as launch approval

1. Historical no-lookahead replay with fees, spread, slippage and funding.
2. Independent out-of-sample forecast calibration and per-symbol / per-direction performance statistics.
3. Review the repeated HYPEUSDT candidate and ensure duplicate suppression / signal lifecycle behaves correctly across actual scan intervals.
4. Validate Entry Zone freshness, SL structural invalidation, TP reachability and net execution costs using historical and forward paper results.
5. Controlled end-to-end Telegram delivery test and longer-duration 24/7 reliability test.

No exchange execution or private account access was used. This verification is not a profitability certification and does not authorize real-money trading.


## Current exact-head verification — 01.01.2027 (supersedes earlier status snapshots)

- Exact GitHub `main` and live Codespaces HEAD: `f2cf3277a539140ae4778a58b77584ccac8aa8d1`.
- Codespaces apply run `53187456905`: SUCCESS. Sync-finalize run `53187669405`: SUCCESS. Full Codespaces audit run `53187696808`: SUCCESS on the exact same HEAD. Position-risk/reversal regression run `53187456917`: SUCCESS.
- Workspace inventory: 99 safe files. Reference/live HEAD matched; MISSING=0; DIFFERENT=0; source-hash comparison PASS; tracked worktree CLEAN. Eleven local-only runtime/data/config/runner-template files were preserved intentionally.
- Documentation/format checks: all 9 required tracked MD/TXT pairs byte-identical; 26 Markdown/TXT files valid, non-empty UTF-8; 2 JSON and 2 JSONL files valid; FORMAT_DOC_ERRORS=[].
- Python compileall and MAIN import passed. Regression groups: 83 passed / 1 skipped / 14 subtests; 93 passed; 134 passed / 9 skipped; 72 passed. Total: 382 passed, 10 skipped, 14 subtests.
- Read-only Telegram configuration preflight passed (bot token/chat configured; polling enabled). Supabase read-only check established the PostgreSQL connection. No secrets were printed and no database data was changed.
- Fresh public Bybit dry-run `53187744756`: SUCCESS; 3 cycles, 30 reports, 11 distinct symbols, 8 directional/signal candidates and 8 prospective structural Entry Zone instances. One BANANAUSDT LONG passed the final gate and entered the simulated Telegram queue; the earlier same-symbol candidate was rejected as late after TP1 path consumption. Seven other candidate instances were rejected by the final gate. Zero external Telegram messages, zero exchange orders and zero safety violations.
- The three scans reused the same closed 5m candle timestamp; temporal observations=0, required observations=0 and `temporal_gate_verified=false`. This run does not demonstrate multi-snapshot temporal confirmation or profitability.
- Outstanding: historical no-lookahead replay with fees/spread/slippage/funding; independent holdout statistics and forecast calibration; Entry Zone/SL/TP lifecycle and execution-delay validation; controlled real Telegram delivery; long-duration 24/7 paper reliability.
- This technical audit is not profitability certification and does not authorize real-money trading.


## Latest verified trading-code baseline — 01.01.2027

- Verified trading-code HEAD: `bbd07c6eff69bdef4e171477908ec4aaa1b32fa2`. This follow-on documentation snapshot does not change runtime or trading-decision logic.
- Codespaces apply run `53190608044` (attempt 3): SUCCESS. Sync-finalize run `53190928297`: SUCCESS. Full Codespaces audit run `53190955277`: SUCCESS on exact HEAD `bbd07c6eff69bdef4e171477908ec4aaa1b32fa2`. Position-risk/reversal regression run `53190608058`: SUCCESS.
- Workspace inventory: 99 safe files. Reference/live HEAD matched; MISSING=0; DIFFERENT=0; source-hash comparison PASS; tracked worktree CLEAN. Eleven local-only runtime/data/config/runner-template files were preserved intentionally.
- The unnamed local file `-` was classified without exposing its contents: 2,474,745 bytes, valid UTF-8 text, 24,614 lines, not JSON/SQLite/ZIP/GZIP/PNG/PDF; its prefix identifies a Telegram identity-verification text artifact. It was preserved for owner review, not deleted. `run-helper.sh.template` is byte-identical to the active helper and was preserved as a local runner template; empty lock files are runtime coordination files.
- Documentation/format checks: 26 Markdown/TXT files valid, non-empty UTF-8; all 9 required tracked MD/TXT pairs byte-identical; 2 JSON and 2 JSONL files valid; FORMAT_DOC_ERRORS=[]. Two local Entry Zone MD/TXT pairs passed their dedicated content checks. All 9 tracked workflow YAML files were synchronized; core workflows were exercised, scheduled/manual maintenance workflows were not triggered.
- Python compileall and MAIN import passed. Regression groups: 83 passed / 1 skipped / 14 subtests; 94 passed; 134 passed / 9 skipped; 72 passed. Total: 383 passed, 10 skipped, 14 subtests.
- Read-only Telegram configuration preflight passed (chat ID present; polling enabled). Supabase read-only check established the PostgreSQL connection. No secrets were printed and no database data was changed.
- Codespaces apply smoke `53191562963` on documentation-only HEAD `66b2b8e`: 3 cycles, 30 reports, 10 symbols, 9 directional candidates, 3 preliminary signal candidates, 0 final approvals, 9 prospective Entry Zones, 0 simulated queue entries, 0 safety violations and 0 exchange orders. No external Telegram message was sent; the trading-Python baseline remains `bbd07c6`.
- The temporal state is now explicitly `NOT_REQUIRED_BY_POLICY` for directional candidates: the active policy does not wait for one/two newly closed 5m candles. The warning filter regression covers this state. All three scans reused the same closed 5m candle timestamp; multi-snapshot stability was not measured.
- A separate GitHub-hosted Bybit attempt returned HTTP 403 from primary and official fallback endpoints and produced zero reports. It is excluded from market evidence; the successful Codespaces smoke used live public Bybit data, not synthetic substitutes.
- Outstanding: historical no-lookahead replay with fees/spread/slippage/funding; independent holdout statistics and forecast calibration; Entry Zone/SL/TP lifecycle and execution-delay validation; controlled real Telegram delivery; long-duration 24/7 paper reliability.
- This technical audit is not profitability certification and does not authorize real-money trading.


## Follow-up live Bybit validation — 01.01.2027

- Fresh Codespaces dry-run `53191026039` completed successfully: 3 cycles, 30 reports, 11 distinct symbols, 5 preliminary signal candidates, 0 final-approved signals and 0 Telegram queue entries.
- The final gate rejected all five candidates. Examples include SOXLUSDT/STRKUSDT scenarios whose TP1 path was already consumed; no stale scenario was queued.
- Zero safety violations, zero exchange orders and zero external Telegram messages.
- Temporal state for directional candidates was `NOT_REQUIRED_BY_POLICY`; the same closed 5m candle timestamp was reused across cycles. This is not a multi-snapshot stability test and does not imply a mandatory temporal wait.


## Latest exact-head validation — 01.01.2027

- Documentation/workflow HEAD: `66b2b8e379c24094c7addb9d8320e3c6a5917d91`; trading-Python source baseline: `bbd07c6eff69bdef4e171477908ec4aaa1b32fa2` (no Python logic changes after this baseline).
- Codespaces apply `53191562963`, sync-finalize `53192035481`, full Codespaces audit `53192061881`, and position-risk regression `53191563076`: SUCCESS.
- Full audit: 99 safe workspace files; exact GitHub/Codespaces HEAD match; MISSING=0; DIFFERENT=0; tracked worktree clean; 11 local-only runtime/data/config extras preserved. The unnamed 2.47 MB UTF-8 file `-` (24,614 lines) begins with a Telegram identity-verification marker and remains preserved for owner review.
- All 9 required MD/TXT pairs byte-identical; 26 Markdown/TXT files valid non-empty UTF-8; 2 JSON and 2 JSONL files valid; FORMAT_DOC_ERRORS=[]. Python compileall and MAIN import passed.
- Regression groups: 83 passed / 1 skipped / 14 subtests; 94 passed; 134 passed / 9 skipped; 72 passed. Total: 383 passed, 10 skipped, 14 subtests.
- Latest dedicated public Bybit validation `53192148789`: SUCCESS; 3 cycles, 28 reports, 10 symbols, 8 directional candidates, 3 preliminary candidates, 0 final approvals, 8 prospective Entry Zones, 0 Telegram queue entries, 0 safety violations and 0 exchange orders. Two distinct closed 5m timestamps were observed across the cycles; temporal state was `NOT_REQUIRED_BY_POLICY`, so this did not test a temporal confirmation requirement.
- The apply smoke `53191562963` separately produced 30 reports and 0 final approvals; Telegram transport and exchange execution were disabled. No external message or order was sent.
- Earlier pre-fix snapshot `53189465443` on prior code/document revision `544ca624` did queue one simulated BANANAUSDT LONG at Net R/R 1.52838. This is historical evidence only and must not be attributed to the current `bbd07c6` source baseline.
- Hosted Bybit workflow `53190608101` returned HTTP 403 and produced no market evidence; no mock data was substituted. Codespaces public-data runs succeeded.
- Remaining blockers: historical no-lookahead replay with fees/spread/slippage/funding; independent holdout metrics and forecast calibration; Entry Zone/SL/TP lifecycle and execution-delay validation; real Telegram delivery; long-duration 24/7 paper reliability; owner review of the preserved local Telegram log.
- This audit is not profitability certification or real-money launch approval.

## Current repository/Codespaces verification addendum — 2027-01-02

This verification addendum supersedes earlier repository-sync and test-status snapshots in this file. It does not silently replace dated historical evidence or alter active trading-policy requirements.

- Exact GitHub `main`, audit-reference and live Codespaces HEAD at this audit: `62a9c5703e9b554b46fc2c19fd2d8d8328b7f2ac`.
- Codespaces apply `53287639378`, sync-finalize `53287817019`, and full Codespaces audit `53287838661`: SUCCESS on the same HEAD.
- Audit: 102 safe workspace files; source hash comparison PASS; MISSING=0; DIFFERENT=0; tracked worktree CLEAN; 14 local-only runtime/data/config/log/runner-template files preserved.
- Documentation/format validation: 27 non-empty UTF-8 Markdown/TXT files; all 9 required MD/TXT pairs byte-identical; 2 JSON and 2 JSONL files valid; FORMAT_DOC_ERRORS=[]. Python compileall and MAIN import passed.
- Regression groups: 84 passed / 1 skipped / 14 subtests; 94 passed; 134 passed / 9 skipped; 72 passed. Total: 384 passed, 10 skipped, 14 subtests.
- Public Bybit dry-run `53287895416`: 3 cycles, 29 reports, 10 symbols, 6 directional candidates, 3 preliminary candidates, 3 prospective structural Entry Zones, 0 final-approved scenarios, 0 simulated Telegram queue insertions, 0 external Telegram messages, 0 exchange orders and 0 safety violations. Two distinct closed 5m timestamps were observed; temporal confirmation is NOT_REQUIRED_BY_POLICY.
- Historical no-lookahead replay, independent holdout calibration/performance, Entry Zone/SL/TP lifecycle validation, real Telegram delivery and long-duration 24/7 paper reliability remain outstanding. This technical audit is not profitability certification or real-money launch approval.
