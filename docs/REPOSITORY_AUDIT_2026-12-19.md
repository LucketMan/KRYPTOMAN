# STRICT CURRENT POLICY — 20 DECEMBER 2026 — FULL MINUTE-FRAME EXCLUSION

The only active trading frames are **4h → 2h → 1h → 30m → 15m → 5m**. 1m and 2m are
fully excluded, including optional refinement/context: they are not fetched or analyzed
for trade decisions and cannot influence direction, forecast, Entry Zone, confluence,
ATR/zone width, SL/TP, risk, confirmation, invalidation, signal release, delay, block,
cancel, Telegram or scenario state. No 1m→2m aggregation, minute lifecycle, candle-close
wait, minute retest or counter-impulse requirement exists. All later legacy sections in
this document that mention minute-frame trading inputs or minute confirmation are
historical only and superseded by this block.

MAIN is the sole engine. It proactively forecasts a structurally plausible pullback/retest
zone from validated six-frame MTF structure, confirmed 5m+ swings, support/resistance,
BOS/CHoCH/MSS, liquidity levels and volatility context. Entry Zone, structural SL and
real structural TP are calculated before price touches the zone; zone touch is not a
publication prerequisite. Preserve existing quality/data/MTF/risk filters. Telegram emits
only final actionable LONG/SHORT cards; user manually opens trades. No auto execution,
wallet access, leverage or position sizing. Do not claim production readiness or
profitability solely from unit tests.

---

# CURRENT AUTHORITATIVE POLICY — 2026-12-20 (supersedes conflicting historical sections)

Runtime trading decisions use exactly **4h → 2h → 1h → 30m → 15m → 5m**. 1m and 2m are excluded: not fetched, aggregated, scored, used in direction, forecast, Entry Zone, SL/TP, risk, confirmation, invalidation, signal release, delay, block or cancel. No minute candle close/retest/recovery lifecycle is required.

MAIN remains the sole engine and must forecast direction plus a structurally grounded pullback/retest Entry Zone before price reaches it. Preserve all validated MTF, structure, data, financial and risk filters; do not lower them or invent levels. Recalculate/cancel only on relevant changes in the six active frames. Telegram sends final actionable LONG/SHORT only, with instrument, Entry Zone, entry reference, SL, TP1/2/3, rationale and key structure; no interim statuses/zone alerts. Manual trade opening only; no auto-execution, leverage or position sizing.

Historical content below is not proof of current compliance. Only fresh tests/audit on the latest commit can establish status.

---

# CURRENT ENTRY-ZONE POLICY — 20 DECEMBER 2026 (AUTHORITATIVE)

Direction is determined by the approved senior-first MTF analysis (4h → 2h → 1h → 30m → 15m → 5m) and existing technical-family, structure, data-quality and risk gates. A predictive limit-entry zone is calculated from validated MTF Support/Resistance and confirmed 5m+ swing structure. ATR is volatility-distance/zone-width context; Fibonacci is structural confluence only. A special counter-impulse, completed 1m/2m pattern, or local 1m pullback lifecycle is NOT a prerequisite to scenario creation or final LONG/SHORT approval.

1m/2m data, local liquidity and minute-observed counter-moves are excluded entirely; they cannot refine, vote, gate, or otherwise influence any trade decision. The zone must be technically grounded, fresh, not already passed, and compatible with structural SL/TP, fees/slippage/funding estimate and minimum Net R/R. If no valid structural entry, invalidation, targets, or risk geometry exists, reject rather than invent levels.

The existing MAIN pipeline remains the only decision engine. Final approved LONG/SHORT cards are sent to Telegram with the structural entry zone; all internal NO TRADE/diagnostics and interim zone events remain off Telegram. Manual exchange entry only; no auto-execution, leverage or position sizing. All historical sections below are subordinate to this policy wherever wording conflicts. This policy change does not claim profitability or production readiness.

# CURRENT ENTRY-ZONE POLICY — 20 DECEMBER 2026 (AUTHORITATIVE)

Direction is determined by the approved senior-first MTF analysis (4h → 2h → 1h → 30m → 15m → 5m) and existing technical-family, structure, data-quality and risk gates. A predictive limit-entry zone is calculated from validated MTF Support/Resistance and confirmed 5m+ swing structure. ATR is volatility-distance/zone-width context; Fibonacci is structural confluence only. A special counter-impulse, completed 1m/2m pattern, or local 1m pullback lifecycle is NOT a prerequisite to scenario creation or final LONG/SHORT approval.

1m/2m data, local liquidity and minute-observed counter-moves are excluded entirely; they cannot refine, vote, gate, or otherwise influence any trade decision. The zone must be technically grounded, fresh, not already passed, and compatible with structural SL/TP, fees/slippage/funding estimate and minimum Net R/R. If no valid structural entry, invalidation, targets, or risk geometry exists, reject rather than invent levels.

The existing MAIN pipeline remains the only decision engine. Final approved LONG/SHORT cards are sent to Telegram with the structural entry zone; all internal NO TRADE/diagnostics and interim zone events remain off Telegram. Manual exchange entry only; no auto-execution, leverage or position sizing. All historical sections below are subordinate to this policy wherever wording conflicts. This policy change does not claim profitability or production readiness.

# CURRENT CONTROLLING ENTRY-SEARCH POLICY — 20 DECEMBER 2026

This current rule supersedes any older conflicting entry-search wording in the historical audit/compliance material below: direction comes only from the approved senior-first MTF + existing structural/risk gates. The existing MAIN prospectively forecasts a correction and builds Entry Zone from validated 1m data plus completed 2m bars aggregated from consecutive 1m Bybit candles; a fully confirmed opposite 1m impulse is not a prerequisite. Search is bounded to 120 seconds/two completed 1m candles. Zone touch alone is not an entry: a closed local rejection/exhaustion and continuation in the approved direction are required. Expired/missed/invalidated scenarios are not chased. All existing freshness, 5m/15m and senior structure, SL/TP, risk, Net RR, position/reversal and Telegram dedup/final-gate checks remain mandatory. Telegram emits only final approved LONG/SHORT. No separate scanner, second MAIN, parallel decision engine, or 2m exchange feed is created. This does not claim profitability or paper-trading readiness.

---

# KRYPTOMAN — Repository and Codespaces audit

**Audit date:** 19 December 2026  
**Audited reference:** GitHub `main`, commit `6dece131f2d4c2681c4415556588b4142218e89e`  
**Scope:** repository inventory, all Python modules and tests, active trading specification, README and paired MD/TXT policy documents, GitHub Actions audit pipeline, live Codespaces synchronization, offline regression, and a public Bybit dry-run.

## Repository inventory

- Git tree: 80 entries including directories.
- Python files: 40 (runtime modules, tests, and utility scripts).
- Markdown/TXT documentation and requirements: 17 listed files.
- Runtime architecture is single-engine: `main.py` is the signal/scenario aggregator; `impulse_forecast.py` was inactive at the 19 Dec audit snapshot. The 20 Dec follow-up integrates it into MAIN as entry timing only; see the dated addendum below.
- No project source or documentation file was deleted during this audit. Historical audit notes and regression fixtures are retained because they preserve traceability and compatibility coverage.

## Active-policy/code alignment checked

- Senior-first main direction: 4h → 2h → 1h → 30m → 15m → 5m.
- 1m is limited to observed counter-impulse/correction context, confirmed local structure and structural limit-entry refinement; it cannot set the main trade direction.
- Final scanner LONG/SHORT requires the correction-entry anchor plus existing MTF, technical-family, structure, data-quality, liquidity, cost and risk checks.
- No universal fixed retracement, ATR-only entry, fabricated SL/TP, or weakened filters to increase signal frequency.
- Scanner Telegram is final LONG/SHORT only; intermediate scanner events and internal NO TRADE are not Telegram signal messages.
- Manual exchange actions only; no private account/wallet access or automated order execution. Position monitoring is separate and requires user confirmation.

## Fresh Codespaces audit

Full Codespaces audit workflow: https://github.com/LucketMan/KRYPTOMAN/actions/runs/50487981247

The workflow passed all steps on the exact reference commit, including:
- safe project file inventory/hash comparison and exact Git HEAD synchronization;
- clean tracked worktree check;
- Python compileall over root modules, tools, Supabase scripts and tests;
- importing MAIN successfully;
- master specification section/anchor checks;
- UTF-8/nonempty MD/TXT, JSON and JSONL validation and paired-document feature checks;
- all regression groups and correction-entry/final-only Telegram tests;
- conservative cache cleanup without deleting project sources, secrets, databases or runner installation.

Regression results:
- Group 1: 83 passed, 1 skipped, 14 subtests passed.
- Group 2: 86 passed.
- Group 3: 134 passed, 9 skipped.
- Correction-entry/Telegram suite: 81 passed.
- **Total: 384 passed, 10 skipped, 14 subtests passed.**

## Fresh public market-data dry-run

https://github.com/LucketMan/KRYPTOMAN/actions/runs/50487981184

Passed on the same commit. This is a one-cycle public-data dry-run, not a 24/7 soak test or a profitability evaluation. No exchange order was placed.

## Documentation finding and correction

`README.txt` had the same trading-policy coverage as `README.md`, but had lost Markdown code fences and differed in formatting/content length. It is synchronized to the current canonical README in this audit change.

Other paired historical audit/compliance documents retain dated supplemental records; their leading ACTIVE TRADING POLICY blocks explicitly declare the 19 December master specification authoritative and mark conflicting older passages as historical/superseded. Do not read old checkpoint descriptions as current runtime state.

## Release limitations

- Compilation, import and regression success do not prove future signal accuracy, profitability, Telegram delivery in live mode, Supabase availability under load, or 24/7 stability.
- Hosted GitHub public Bybit validation has previously returned HTTP 403 due to hosted network/access restrictions; Codespaces public market-data validation is the successful live-data check.
- No automated execution, live order test, or extended market soak was performed.

**Audit outcome:** source/Codespaces synchronization, compilation/import, specification/document checks and offline regressions passed. Only the README TXT formatting drift was corrected; no trading filters were weakened and no source modules were removed.


## 20 December 2026 — MAIN-integrated 1m entry confirmation

The active branch now connects `impulse_forecast.py` as a deterministic entry-timing helper inside `main.py`, not as a second scanner or directional engine. LONG/SHORT direction still comes only from the unified MTF decision. Prepared zone, approach, and zone-touch states remain internal and cannot send preliminary Telegram trade alerts. Final signal admission waits for the same MTF direction to complete the closed-1m-candle rejection/exhaustion then directional-break sequence, with the existing final market gate still required. Post-zone confirmation expires after two closed 1m candles (approximately two minutes); failure cancels the setup rather than chasing price. Runtime forecast state/statistics use the existing persisted runtime-state file. No trading execution, account access, amount sizing, or leverage setting is added. This is an implementation statement, not a performance claim; CI and live/paper validation remain required before deployment.


## 20 December 2026 — revised prospective 1m/2m entry-search audit

The 19 Dec baseline and earlier 20 Dec note are historical. The latest policy supersedes the requirement for a fully confirmed opposing 1m impulse before zone creation. MAIN derives completed 2m candles from validated consecutive 1m Bybit candles, adds their confirmed swing/ATR context to the existing impulse_forecast helper, and starts prospective entry search from approved MTF direction. Search is bounded to 120 seconds/two completed 1m candles; zone touch alone is not confirmation; the existing final MTF/risk/SL/TP/RR/position gates remain mandatory. Implementation is merged in main and synced through the existing Codespace apply workflow; current full regression, correction-entry tests and one-cycle public-market dry-run results are tracked by the latest Actions run. Temporal multi-scan confirmation is not evaluated by the one-cycle smoke test. No profitability claim.
