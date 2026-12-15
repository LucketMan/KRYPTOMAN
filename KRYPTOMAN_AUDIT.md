# KRYPTOMAN source audit — 15 December 2026

## Scope and controlling specification
Audited branch `kryptoman/adaptation` in `LucketMan/KRYPTOMAN`, the Python source tree, regression tests, Markdown/TXT documentation, Supabase migration, and Codespaces apply workflow. The controlling policy is [MASTER_TRADING_SPEC.md](MASTER_TRADING_SPEC.md); [MASTER_TRADING_SPEC.txt](MASTER_TRADING_SPEC.txt) is its plain-text counterpart. KRYPTOMAN remains separate from the legacy KRYPTONITE project.

## Source and regression status
The branch contains the runtime modules, dedicated Telegram/Supabase integrations, migration, workflows and regression tests. The latest source revision audited is `6143225c8cf6e811f415b9c75f0497b2bd1a1ca8`.
- Dynamic Bybit USDT perpetual universe selects up to 10 symbols; no fixed-list fallback.
- Eight timeframes are configured: 1m, 5m, 15m, 30m, 1h, 2h, 4h and 1d. 1m is timing/context only; 1d is context only.
- Five deterministic technical families use caps 2.5 / 2.0 / 2.0 / 2.5 / 1.0; correlated indicators do not create extra votes.
- Unified MTF gate requires 4/5 aligned families, each counted family supported on at least two intraday frames, agreement on 5m/15m/30m, support from 1h or 4h, two distinct contiguous completed 5m candles, and the specified opposing-CHoCH vetoes.
- Missing, stale or invalid mandatory data fails closed. Entry, structural invalidation SL and all three TPs must be structurally justified. ATR may add a buffer but cannot replace the structural stop.
- TP travel floors are 0.30% / 0.50% / 1.00%; costs, funding, tick rounding and TP2 Net R/R >=1.50 are checked.
- Profit protection tracks favorable-price and net-PnL peaks and requires material giveback plus a fresh technical threat. It is alert-only.
- Multiple user-confirmed positions, including repeated positions on the same symbol/side, use independent IDs and persisted monitoring state.
- Telegram uses the watch-signal -> manual fill confirmation -> position monitoring flow. Stopping monitoring does not close an exchange position.
- Order Book, OI, funding, blockchain, whales and news are supplemental context only. Exact legacy Order Book score equivalence remains pending the user's reference implementation.
- No private Bybit account access, wallet access, automatic orders, position sizing, leverage recommendation or LLM-based trade decisions.

## Verification results
- Offline CI on revision `6143225c8cf6e811f415b9c75f0497b2bd1a1ca8`: **PASS** (215 passed, 10 skipped, 14 subtests passed); Python compilation and Ruff undefined-name checks passed.
- Previous Codespaces apply run `49418970444`: source synchronization, dependency installation, compilation and offline tests completed; run failed at the Supabase step before the database password was corrected.
- Telegram identity check previously passed for `@KRYPTOMAN_AI_bot` and the configured private destination.
- Supabase check rerun `49418771167` after the password/secret update: **PASS**. PostgreSQL connection established; required columns in `public.knowledge_memory` and `public.market_observations` verified; read permissions verified; no data changed. This check used source revision `9619c7b65f675e3acc1a2f0374ea5daba7b9e4ea`.
- Latest-branch Supabase verification after the password reset: **PASS** in run `49540179373` on revision `125e361ddff19bf1d4b8cce3e8832ebe6f6fe2d9`. PostgreSQL connection, required memory-table columns and read permissions all passed; no data was changed.
- Last successful Codespaces apply: run `49539568170` on revision `1f1cf997`: **PASS**. Later source/tooling commits are committed to the adaptation branch but their apply/snapshot runs remain queued while the self-hosted Codespaces runner is offline. The last successful apply verified compilation, offline tests, Telegram identity and Supabase connectivity/schema.

## Documentation audit and cleanup
The master Markdown and TXT specifications agree. README, compliance matrix, setup instructions and this audit are kept aligned with the controlling specification and live verification evidence. The standalone MTF correction note duplicates rules now incorporated into the master specification and is removed; the historical correction remains represented by the controlling specification and regression tests. No source module, test, migration or workflow was identified as safe to delete.

## Remaining release gates
Historical/backtest signal-quality evaluation and sustained 24/7 soak testing remain to be verified. Offline tests and database connectivity do not prove trading performance or 24/7 stability.

**Release status: NOT PRODUCTION-READY.**
