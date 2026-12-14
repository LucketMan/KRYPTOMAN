# KRYPTOMAN source audit — 14 December 2026

## Controlling specification
The single controlling policy is [MASTER_TRADING_SPEC.md](MASTER_TRADING_SPEC.md), with a plain-text copy at [MASTER_TRADING_SPEC.txt](MASTER_TRADING_SPEC.txt). It adapts the user's KRYPTONITE AI requirements to the separate KRYPTOMAN deployment. Earlier permissive MTF rules are superseded.

## Source areas reviewed
Tracked source includes MAIN, Telegram, memory, news, Order Book, risk, data validation, decisions, models, Fibonacci, microstructure, blockchain, whale tracking, Supabase migration, workflows and regression tests.

## Trading policy in the adaptation branch
- Strict MTF policy: 5m/15m/30m directional agreement; 1h or 4h support; 4/5 independent technical families; each counted family supported by two intraday frames.
- Two distinct contiguous completed 5m candles are required. Opposing CHoCH on 30m/1h/2h/4h individually vetoes; opposing CHoCH on both 5m and 15m also vetoes. 1m is timing-only; 1d is context-only.
- Dynamic instrument selection is based on turnover, spread, executable depth, OI notional and activity; no fixed-list fallback.
- Structural Entry, structural invalidation SL and three ordered structural targets are required. TP floors are 0.30% / 0.50% / 1.00%; fees, slippage, funding, tick rounding and TP2 Net R/R >= 1.50 are checked.
- Profit protection records peak favorable price and peak net PnL, activates after about +2% favorable movement, and alerts only on material giveback plus a fresh technical threat. It never modifies SL or executes trades.
- Multiple independently confirmed positions on the same symbol/side are supported with unique IDs and separate persisted monitoring.
- Telegram uses the two-step watch-signal/manual-fill workflow and concise signal cards.
- No private Bybit account access, wallet access, automatic orders, position sizing, leverage recommendation or LLM-based trading decision.

## Supplemental data
Order Book remains in the project as optional context. MAIN starts the collector for the dynamically selected universe. Only fresh, synchronized, symbol-matched, complete depth may contribute bounded RISK context; it cannot vote directionally or replace technical families. Exact equivalence to the user's earlier Order Book scoring implementation is still pending receipt/comparison of that reference. News, blockchain and whale feeds remain supplemental and must not independently create direction.

## Verification state at this audit
- Offline CI for adaptation commit `bcbd836a07fa5afcad712e411a4c14d071eb166d`: **PASS** (Python compile and regression job).
- Latest recorded offline suite: **207 passed, 10 skipped**.
- Codespaces apply: **PENDING**. Several self-hosted Runner jobs are queued. The branch is not proof that the live working tree `/workspaces/KRYPTOMAN` has synchronized.
- Supabase: **NOT VERIFIED**. The Session Pooler was reached over IPv4, but PostgreSQL rejected authentication for effective user `postgres`; schema/migration status remains unknown.
- Telegram identity was previously verified; current live delivery should be rechecked after synchronization.
- Historical/backtest signal quality and 24/7 soak test: **NOT VERIFIED**.

## Files and cleanup
No tracked project source module was identified as disposable. The Python modules, tests, Supabase migration and current operational guides are retained. The Codespaces apply workflow removes only obsolete generated audit/diagnostic snapshots from the working directory; it preserves Git metadata, environment files, runner credentials, scripts and local data.

## Release status
**NOT PRODUCTION-READY YET.** Do not start relying on live trade signals until Codespaces synchronization, live Telegram, Supabase schema/connection, historical validation and a sustained 24/7 run are verified.
