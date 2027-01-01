# REPOSITORY AUDIT — POLICY CURRENT AS OF 20.12.2026
Repository: LucketMan/KRYPTOMAN
Branch: main
This current policy summary supersedes the older implementation details previously recorded under this filename.

## Trading timeframe policy
- Required main working frames: 1h, 30m, 15m, 5m.
- 4h and 2h: optional context only; neither may hard-gate direction, Entry Zone, approval or Telegram release because it is missing, neutral or direction-only opposed.
- 1m and 2m: fully excluded from active trading logic, including direction, forecast, Entry Zone, entry reference, zone width, SL/TP, risk, quality/MTF, approval, final gate, invalidation, state, queue, dedupe, Telegram or position monitoring. Legacy helpers are inert compatibility only.

## Entry and release
MAIN remains the only decision engine. It proactively calculates a structural Entry Zone from validated main-frame S/R and confirmed 5m+ swings before price touch. No touch, retest, reaction, recovery, minute candle close or separate entry-confirmation lifecycle is required to release an approved scenario. Preserve existing Data Validation, quality, MTF, structural-conflict, freshness, SL/TP, cost and Net R/R filters; reject invalid geometry rather than fabricate levels.

Telegram sends only final actionable LONG/SHORT with instrument, side, Entry Zone/entry reference, SL, TP1/2/3 and concise structural rationale. No NO TRADE/WATCH/DEVELOPING/EARLY/zone or minute warnings. User manually executes; no exchange order or private-account access.

## Verified code/test snapshot
- Current GitHub main source HEAD at the time of this audit: 3605062ed54990a24275ab8c1dd41146e1befc3d.
- GitHub regression on this SHA: compile PASS, undefined-name check PASS, 319 tests PASS, 10 skipped; correction-entry/auxiliary regression: 66 passed.
- The earlier Codespaces apply/full audit and three-cycle public Bybit dry-run were completed on older SHA b17f618, not current HEAD.

## Current sync and limitations
The full Codespaces audit for current GitHub source HEAD 3605062 ended with startup_failure before any audit job started because the self-hosted runner did not start. Exact GitHub↔Codespaces sync at current HEAD is therefore NOT VERIFIED; last confirmed Codespaces snapshot is b17f618. Current revision regression tests do not establish live Telegram delivery, repeated multi-cycle scenario recalculation/invalidation, forecast probability/horizon calibration, profitability or 24/7 reliability. Historical audit snapshots are not current certification.


## Superseding verification — 01.01.2027

The historical 20.12.2026 SHA and NOT VERIFIED Codespaces status above are archival only. They are superseded by the following completed checks:
- Latest completed exact-head Codespaces audit run 53162569896 verified GitHub and live Codespaces HEAD c8f68bc1ea4e6b6987baddd5ff0345deef7cada0 with MISSING=0, DIFFERENT=0 and tracked worktree clean; 11 local extras preserved.
- The documentation-only refresh now on main HEAD 9c6518d7e9af19dd871d6cda1060d959d6c7014b updates the current audit status and paired policy documents. All 9 tracked MD/TXT pairs currently have matching Git blob SHAs.
- Codespaces has not yet been verified against the later documentation-only HEAD 9c6518d7e9af19dd871d6cda1060d959d6c7014b. The post-refresh apply/finalize/full audit must complete successfully before claiming latest documentation sync.
- The latest same-source dry run (run 53162569945 on c8f68bc) produced 12 directional candidates and 12 prospective zones, but 0 final-approved signals and 0 Telegram queue entries. Telegram was simulated; no external message was sent.
- Historical no-lookahead replay, forecast calibration, real Telegram delivery, successful live reforecast and 24/7 reliability remain unverified. Do not launch for real-money trading.

## Superseding current-status addendum — 01.01.2027

This dated document remains as historical Entry Zone/repository policy evidence; its older snapshot does not certify the current implementation. Current role split: 1h/15m weighted directional scenario (15m anchor), 30m liquidity/levels and structural-conflict checks, 5m execution/Entry Zone/SL/TP and five-family quality evidence. 30m/5m are not directional votes. 4h/2h are optional context; 1m/2m are excluded. Existing risk and quality gates are not relaxed.

The parent Codespaces apply run on `dd3098006f6c7676871191d5c3a7aa45a0c98903` passed compile, offline regression, correction-entry regressions and three-cycle public Bybit pipeline invariants. The current source was refined afterwards and requires a final same-SHA audit. The hosted Bybit runner was blocked by HTTP 403 on both official endpoints; it produced no reports and cannot be treated as market evidence. Telegram and exchange orders were disabled during dry-run. No external Telegram delivery, historical no-lookahead replay, profitability or long-duration reliability has been demonstrated. Do not launch based on this historical document.

## Final same-HEAD verification — 01.01.2027

The active implementation and all synchronized files were audited on exact GitHub/Codespaces HEAD `622369228d7c20cf941e763e713125ffcaf53cff`. Full audit run `53169287346` passed: 98 safe files inventoried; MISSING=0; DIFFERENT=0; tracked worktree clean; 11 local runtime/data/config extras preserved; all 9 tracked MD/TXT pairs byte-identical; 26 Markdown/TXT files valid, non-empty UTF-8. Codespaces apply `53169048562`, sync finalize `53169261600`, and fresh Bybit dry-run `53169287269` succeeded. The dry-run covered 3 cycles × 10 symbols and passed pipeline invariants, but zero candidates passed the final pipeline gate; no Telegram messages or exchange orders were sent. This does not prove a live signal or profitability. Historical no-lookahead replay, forecast calibration, real Telegram end-to-end delivery and long-duration reliability remain outstanding; do not treat this historical policy document as production/real-money launch approval.

Current MTF role split: 1h/15m weighted directional scenario with 15m anchor; 30m liquidity/levels and structural-conflict checks; 5m execution/Entry Zone/SL/TP and five-family quality evidence. 30m/5m are not directional votes. 4h/2h are optional context; 1m/2m are excluded.
