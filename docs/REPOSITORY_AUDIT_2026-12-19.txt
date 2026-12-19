# KRYPTOMAN — Repository and Codespaces audit

**Audit date:** 19 December 2026  
**Audited reference:** GitHub `main`, commit `6dece131f2d4c2681c4415556588b4142218e89e`  
**Scope:** repository inventory, all Python modules and tests, active trading specification, README and paired MD/TXT policy documents, GitHub Actions audit pipeline, live Codespaces synchronization, offline regression, and a public Bybit dry-run.

## Repository inventory

- Git tree: 80 entries including directories.
- Python files: 40 (runtime modules, tests, and utility scripts).
- Markdown/TXT documentation and requirements: 17 listed files.
- Runtime architecture is single-engine: `main.py` is the signal/scenario aggregator; `impulse_forecast.py` is marked legacy/inactive and is not part of active signal admission. Do not reconnect it as a parallel prediction/Telegram lifecycle.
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
