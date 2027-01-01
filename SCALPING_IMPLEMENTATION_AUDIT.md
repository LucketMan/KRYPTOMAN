# KRYPTOMAN AI — CURRENT IMPLEMENTATION AUDIT
Date: 20.12.2026
Branch: main
Authoritative policy: MASTER_TRADING_SPEC.md / .txt
Current GitHub code/test snapshot: 3605062ed54990a24275ab8c1dd41146e1befc3d

## Active timeframe policy
- Main working frames: 1h, 30m, 15m, 5m.
- Optional context only: 4h and 2h; no absent, neutral or direction-only opposing context is a hard veto.
- 1m/2m are fully excluded from active trade logic and cannot influence direction, forecast, Entry Zone, zone width, entry reference, SL/TP, risk, filters, confirmation, invalidation, scenario state, Telegram or position monitor. Disabled legacy helpers are compatibility-only.

## Defects corrected in the active code path
- Removed 1m swing/pullback and liquidity-sweep candidates from Entry Zone generation.
- Removed minute swing/liquidity as entry confluence and 1m ATR from zone width.
- Removed minute report, early-warning and counter-impulse context from unified scenario construction.
- Removed active 1m-to-2m candle aggregation.
- Disabled counter-impulse validation/depth, persisted minute-warning veto and separate minute impulse lifecycle.
- Removed runtime minute early-warning scan/queue path.
- Replaced entry wording that implied later 1m retest/recovery with prospective structural MTF Entry Zone.
- Disabled legacy entry-confirmation hook and corrected Telegram eligibility: approved prospective zone metadata is sufficient; no CONFIRMED retest state is required.
- Removed 4h/2h as required direction/approval/final-gate coverage; main direction and required coverage use 1h/30m/15m/5m.
- Senior-frame hard structural veto now only applies to the required main-frame 1h structure; 4h/2h opposition remains contextual diagnostics.

## Active decision pipeline
MAIN remains the sole scanner and decision engine. Prospective entry candidates use validated main-frame support/resistance and confirmed 5m+ swing structure. Existing Data Validation, MTF, technical-family, genuine main-frame structural conflict, SL/TP, cost, Net R/R, freshness, dedup and final gates remain. Telegram is final actionable LONG/SHORT only. User executes manually; no exchange orders or private account access.

## Tests and verification
- Current GitHub HEAD 3605062: core compile PASS, undefined-name check PASS, 319 tests PASS, 10 skipped.
- Current GitHub correction-entry/auxiliary regression: 66 passed.
- Exact Codespaces sync/full audit at current HEAD: NOT VERIFIED. Workflow 53156571224 ended with startup_failure before any audit job started; last confirmed Codespaces revision remains b17f618.
- Three-cycle public Bybit dry-run passed only on b17f618: 30 reports, 0 analysis failures, 0 safety violations, 0 final-approved signals and 0 Telegram queue entries. It is not evidence of profitability or successful signal delivery.

## Limits
Structural forecast/Entry Zone is deterministic inference, not statistically calibrated probability or horizon. Actual Telegram delivery, repeated multi-cycle invalidation, profitability and 24/7 reliability are unverified. A no-signal dry run is not permission to loosen filters.


## Latest implementation verification — 01.01.2027

- Active Python source correction: 34954be38ed5b2fc4ca425eb18aca86deb2535c9. Final-gate stale-zone handling retries alternate validated structural entry candidates and reruns the unchanged final market gate; no filters are relaxed and no 1m/2m data is used.
- Dedicated alternate-entry reforecast regression passed in test commit e184aff753a893b3ea3dac240d59af379dcbf1bc.
- Latest exact-head Codespaces full audit: run 53162569896 on HEAD c8f68bc1ea4e6b6987baddd5ff0345deef7cada0. GitHub/live Codespaces HEAD matched; MISSING=0, DIFFERENT=0, tracked worktree clean; 11 local extras preserved; 9 MD/TXT pairs byte-identical; 26 Markdown/TXT files valid/non-empty UTF-8.
- Regression totals: 376 passed, 10 skipped, 14 subtests. Core compile/import and JSON/JSONL/MD/TXT validation passed.
- Latest three-cycle public Bybit dry-run: run 53162569945 on the same HEAD; 30 reports, 11 symbols, 12 directional candidates, 12 structural zones, 0 final-approved signals, 0 Telegram queue entries, 0 violations, 0 orders. Telegram simulated; no external delivery.
- No successful live reforecast or actionable signal was demonstrated. Historical no-lookahead replay, calibrated forecast performance, actual Telegram delivery and 24/7 reliability remain unverified. Not production-certified; do not launch real-money trading.

## Superseding current-status addendum — 01.01.2027

This historical audit snapshot is superseded by the current MTF policy and verification state. The active role split is: 1h/15m provide weighted directional evidence (15m scenario anchor); 30m provides liquidity/levels and genuine structural-conflict checks; 5m provides execution/Entry Zone/SL/TP and five-family quality evidence, but is not a directional vote. 4h/2h are optional context; 1m/2m are excluded. Existing risk, Data Validation, structural, cost and Net R/R gates are retained.

The Codespaces apply workflow on parent revision `dd3098006f6c7676871191d5c3a7aa45a0c98903` passed compile, offline tests, correction-entry regressions and three-cycle public Bybit pipeline invariants. A subsequent MTF source refinement exposed and corrected a docstring syntax error and one regression fixture; current same-SHA validation is being rerun. The earlier hosted Bybit dry-run returned HTTP 403 from both official REST endpoints and is not valid market evidence. No external Telegram message or exchange order was sent in the dry-run. Historical replay, actual Telegram end-to-end delivery and long-duration reliability remain unverified. This document does not authorize launch.

## Final same-HEAD verification — 01.01.2027

The current source and repository were audited on exact GitHub/Codespaces HEAD `622369228d7c20cf941e763e713125ffcaf53cff`. Full audit run `53169287346` passed: 98 safe files, MISSING=0, DIFFERENT=0, tracked worktree clean; 11 local runtime/data/config extras preserved; 9 tracked MD/TXT pairs byte-identical; 26 Markdown/TXT files valid, non-empty UTF-8. Python compile/import and JSON/JSONL/MD/TXT validation passed. Regression summary: 375 passed, 10 skipped, 14 subtests across the full audit groups. Codespaces apply `53169048562`, sync finalize `53169261600`, position-risk regression `53169048501` (71 passed), and fresh public Bybit dry-run `53169287269` all succeeded.

The Bybit dry-run covered 3 cycles × 10 symbols (30 reports); 4 directional candidates and 3 preliminary signal approvals appeared, but zero candidates passed the final pipeline gate. No Telegram message or exchange order was sent because the dry-run disabled both. This is correct fail-closed behavior, not a verified live signal. Historical no-lookahead replay, forecast calibration, real Telegram end-to-end delivery and long-duration reliability remain outstanding. This audit does not establish profitability or authorize real-money launch.

Current timeframe policy: weighted direction from 1h/15m with 15m scenario anchor; 30m liquidity/levels and structural-conflict checks; 5m execution/Entry Zone/SL/TP and five-family quality evidence. 30m/5m are not directional votes; 4h/2h are optional context; 1m/2m are excluded.


## Current repository and Codespaces checkpoint — 01.01.2027

The active source snapshot checked in this checkpoint is `88da5a371c789e078dade77b258503ada06f3181`. Codespaces apply workflow run `53169654331` completed successfully against that exact SHA. Its steps passed: source synchronization, Python core compilation, offline regression suites, correction-entry/auxiliary regression suite, three-cycle public Bybit dry-run and conservative runner maintenance.

Exact test output from the apply run: core/offline suite `310 passed, 10 skipped, 14 subtests passed`; auxiliary `tests/` suite `71 passed`. These results establish passing automated checks for this snapshot, not absence of all possible defects.

The public Bybit dry-run covered 3 scan cycles, 30 reports and 11 symbols. It observed 14 directional candidates and 9 preliminary signal candidates, but **0 final-approved scenarios**, **0 Telegram queue entries**, **0 external Telegram messages** and **0 exchange orders**. Telegram and orders were disabled in dry-run. `temporal_gate_verified=false`; temporal observations and required observations were both zero, so temporal confirmation was not tested. The run validates repeated-scan pipeline invariants only, not profitability, live signal delivery or multi-scan temporal confirmation.

The repository documentation and code must be considered aligned only after the subsequent documentation-only commit has also passed the automatic Codespaces apply, finalize-sync and exact-HEAD full-audit workflows. Older SHA/run snapshots elsewhere in this document are historical evidence, not current verification. Do not describe the system as production-certified or authorize real-money launch from compile/tests/dry-run alone.
