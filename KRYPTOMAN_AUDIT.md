# KRYPTOMAN source audit — 15 December 2026

## Scope and controlling specification
Audited branch `kryptoman/adaptation` in `LucketMan/KRYPTOMAN`, the Python source tree, regression tests, Markdown/TXT documentation, Supabase migration, and Codespaces apply workflow. The controlling policy is [MASTER_TRADING_SPEC.md](MASTER_TRADING_SPEC.md); [MASTER_TRADING_SPEC.txt](MASTER_TRADING_SPEC.txt) is its plain-text counterpart. KRYPTOMAN remains separate from the legacy KRYPTONITE project.

## Source and regression status
The branch contains the runtime modules, dedicated Telegram/Supabase integrations, migration, workflows and regression tests. The latest source revision audited is `965b63b2b5fd6be2888b3942c30d12acc01bb1ad`.
- Dynamic Bybit USDT perpetual universe selects up to 10 symbols; no fixed-list fallback.
- Eight timeframes are configured: 1m, 5m, 15m, 30m, 1h, 2h, 4h and 1d. 1m is timing/context only; 1d is context only.
- Five deterministic technical families use caps 2.5 / 2.0 / 2.0 / 2.5 / 1.0; correlated indicators do not create extra votes.
- Unified MTF gate requires 4/5 aligned families, each counted family supported on at least two intraday frames, agreement on 5m/15m/30m, support from 1h or 4h, two distinct contiguous completed 5m candles, and the specified opposing-CHoCH vetoes.
- Missing, stale or invalid mandatory data fails closed. Entry, structural invalidation SL and all three TPs must be structurally justified. ATR may add a buffer but cannot replace the structural stop.
- TP travel floors are 0.30% / 0.50% / 1.00%; costs, funding, tick rounding and TP2 Net R/R >=1.50 are checked.
- Profit protection tracks favorable-price and net-PnL peaks and requires material giveback plus a fresh technical threat. It is alert-only.
- Only one user-confirmed OPEN position per symbol is permitted. After fill confirmation, the symbol is excluded from new LONG/SHORT entry scanning until confirmed closure; position monitoring and reversal-risk alerts continue.
- Telegram uses the watch-signal -> manual fill confirmation -> position monitoring flow. Stopping monitoring does not close an exchange position.
- Order Book, OI, funding, blockchain, whales and news are supplemental context only. Exact legacy Order Book score equivalence remains pending the user's reference implementation.
- No private Bybit account access, wallet access, automatic orders, position sizing, leverage recommendation or LLM-based trade decisions.

## Verification results
- Offline CI on revision `965b63b2b5fd6be2888b3942c30d12acc01bb1ad`: **PASS** (218 passed, 10 skipped, 14 subtests passed); Python compilation and Ruff undefined-name checks passed.
- Previous Codespaces apply run `49418970444`: source synchronization, dependency installation, compilation and offline tests completed; run failed at the Supabase step before the database password was corrected.
- Telegram identity check previously passed for `@KRYPTOMAN_AI_bot` and the configured private destination.
- Supabase check rerun `49418771167` after the password/secret update: **PASS**. PostgreSQL connection established; required columns in `public.knowledge_memory` and `public.market_observations` verified; read permissions verified; no data changed. This check used source revision `9619c7b65f675e3acc1a2f0374ea5daba7b9e4ea`.
- Latest-branch Supabase verification: **PASS** in run `49541564427` on revision `965b63b2b5fd6be2888b3942c30d12acc01bb1ad`. PostgreSQL connection and read permissions passed; no data was changed.
- Latest Codespaces apply: run `49541564460` on revision `965b63b2b5fd6be2888b3942c30d12acc01bb1ad`: **PASS**. The latest source files were synchronized; compilation, offline tests, Telegram identity and Supabase connectivity/read permissions were verified. Codespaces snapshot run `49541565008` also completed successfully.

## Documentation audit and cleanup
The master Markdown and TXT specifications agree. README, compliance matrix, setup instructions and this audit are kept aligned with the controlling specification and live verification evidence. The standalone MTF correction note duplicates rules now incorporated into the master specification and is removed; the historical correction remains represented by the controlling specification and regression tests. No source module, test, migration or workflow was identified as safe to delete.

## Remaining release gates
Historical/backtest signal-quality evaluation and sustained 24/7 soak testing remain to be verified. Offline tests and database connectivity do not prove trading performance or 24/7 stability.

**Release status: NOT PRODUCTION-READY.**


## 16 December 2026 — TP first-crossing and pre-entry reversal gate

The earlier TP alert path was hardened further: each target must first be observed on the non-hit side of the actual fill, then be crossed on a later fresh Last Price poll. This prevents a target from being announced merely because the first quote received after confirmation is already beyond that target. The target must also be on the correct side of the actual fill; confirmation-time and already-hit flags are respected.

A second entry-safety gate now carries a qualified opposite-side 1m early event from the 1m scanner report into the unified symbol report. If that event opposes the candidate direction, `evaluate_signal_quality()` adds a blocking reason and the candidate becomes NO TRADE. The same event is separately delivered to Telegram through the deduplicated market-warning queue. It is not treated as an entry recommendation or a position-reversal alert.

The passing baseline CI on `fix/tp-fill-reversal-alerts` completed Python compilation and **238 offline tests (10 skipped)**. The pre-entry veto is an additional change on `fix/tp-fill-reversal-entry-gate`; its own full regression run is pending. No claim is made that the live bot in Codespaces has been updated or restarted. Keep live entries disabled until this branch's CI passes and the running Codespace is synchronized and verified.

**Release status: NOT PRODUCTION-READY pending branch CI, Codespaces synchronization, Telegram live verification, historical signal-quality review and 24/7 soak testing.**


## Merge record — 16 December 2026

The TP first-crossing safeguards and pre-entry opposite-1m veto were merged into `fix/position-risk-reversal` via PR #3. Merge commit: `f0372a271c6a6f86bab0d24ba4bf80fd52010a72`. The source branch's full offline CI completed successfully: **240 tests passed, 10 skipped**, and Python compilation passed. This merge updates the GitHub branch only; it does not prove that the user's active Codespace has pulled the commit or that the running Telegram process has restarted. Live Telegram delivery, active Codespace synchronization, historical signal-quality review and a 24/7 soak test remain outstanding.

**Runtime status: not yet verified in the active Codespace. Keep real entries disabled until synchronization and live checks are completed.**
