# KRYPTOMAN source audit — 15 December 2026

## Scope and controlling specification
Audited the existing `kryptoman/adaptation` branch in `LucketMan/KRYPTOMAN`, its Python modules, regression tests, Markdown/TXT specifications, Supabase migration, and Codespaces apply workflow. The controlling policy remains [MASTER_TRADING_SPEC.md](MASTER_TRADING_SPEC.md), with a plain-text copy at [MASTER_TRADING_SPEC.txt](MASTER_TRADING_SPEC.txt). No new project or replacement architecture was created.

## Source compliance
- Dynamic Bybit USDT perpetual selection ranks the active universe and selects up to 10 symbols using turnover, spread, executable depth, OI notional and activity; no fixed-list fallback.
- All eight requested timeframes are configured. 1m is timing/context only and 1d does not vote on intraday direction.
- The five deterministic technical families are independently capped at 2.5 / 2.0 / 2.0 / 2.5 / 1.0 (10 total); correlated indicators are combined within their family.
- The unified MTF gate requires 4/5 families, each on at least two intraday frames, agreement on 5m/15m/30m, and support from 1h or 4h. Missing required frames fail closed.
- Temporal confirmation advances only on two distinct contiguous completed 5m candles and persists the sequence.
- Opposing CHoCH on 30m/1h/2h/4h individually vetoes; opposing CHoCH on both 5m and 15m also vetoes.
- Entry and all three TPs use real structural levels. TP travel floors 0.30% / 0.50% / 1.00%, conservative tick rounding, costs/funding and TP2 Net R/R >=1.50 are checked.
- **Correction:** a Stop Loss must be anchored to a confirmed structural invalidation pivot. ATR adds only a noise buffer; if no structural stop exists, the scenario is rejected rather than using an ATR-only fallback.
- Profit protection tracks favorable-price and net-PnL peaks, evaluates after about +2% favorable price movement and alerts only with material giveback plus a fresh technical threat. It never changes SL or executes trades.
- Multiple user-confirmed positions, including repeated positions on the same symbol/side, use independent IDs and persisted monitoring state.
- Telegram provides the watch-signal/manual-fill workflow and concise signal cards. Stopping monitoring does not close an exchange position.
- Order Book, OI, funding, blockchain, whales and news remain supplemental; they cannot create directional votes or trades. Exact legacy Order Book score equivalence remains pending the user's reference implementation.
- No private Bybit account access, wallet access, automatic orders, position sizing, leverage recommendation or LLM-based trade decisions.

## Regression and Codespaces verification
- Branch revision at audit start: `5a26394c0fdfda41863985b675fd78eacef185f9`; strict-stop correction is being validated in the following commit.
- Latest completed offline CI before the correction: **PASS**, 207 passed, 10 skipped.
- Latest Codespaces apply run: `49416131338`. File synchronization, dependency check, Python compilation and the full offline suite all completed successfully in `/workspaces/KRYPTOMAN`.
- Telegram identity check passed: `@KRYPTOMAN_AI_bot`; configured private chat and bot identity verified.
- The apply workflow is marked failed only because the final Supabase step rejected PostgreSQL authentication. This does not undo the already completed file synchronization or tests.

## Supabase status
**NOT VERIFIED.** The IPv4 Session Pooler is reachable, but PostgreSQL returns `password authentication failed for user "postgres"`. The expected Session Pooler login is project-specific (`postgres.<project-ref>`); the current secret is being presented as user `postgres`. Do not paste credentials into chat. Recheck the username and password in the repository Actions secret and Codespaces secret, then run the read-only `python tools/check_supabase.py`. The migration `supabase/migrations/0001_kryptoman_memory.sql` remains available; it must be applied in the dedicated KRYPTOMAN Supabase SQL Editor only after confirming the correct project.

## Files and cleanup
The repository tree contains the required Python modules, tests, SQL migration, workflows and current documentation. No tracked source module or document was identified as safe to delete. No project files were removed. Runtime secrets, `.env`, local SQLite data, Git metadata and runner credentials remain protected by the apply workflow.

## Remaining release gates
Historical/backtest signal quality, sustained 24/7 soak testing, live Telegram delivery after any credential changes, and Supabase authentication/schema verification remain open. Offline tests alone do not certify live trading readiness.

**Release status: NOT PRODUCTION-READY.**