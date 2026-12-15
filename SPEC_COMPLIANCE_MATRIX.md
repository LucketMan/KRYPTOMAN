# KRYPTOMAN — 14 December 2026 master-spec compliance matrix

Controlling source: [MASTER_TRADING_SPEC.md](MASTER_TRADING_SPEC.md). The plain-text equivalent is [MASTER_TRADING_SPEC.txt](MASTER_TRADING_SPEC.txt).

| Requirement | Current implementation / status |
|---|---|
| Dynamic top-10 Bybit USDT perpetual universe | Implemented: turnover, spread, executable depth, OI notional and activity ranking; no fixed-list fallback. |
| Eight configured timeframes | Implemented: 1m, 5m, 15m, 30m, 1h, 2h, 4h, 1d. |
| 1m timing / 1d context only | Implemented; neither is an independent directional family vote. |
| Five independent technical families | Implemented in `decisions.py`; caps 2.5 / 2.0 / 2.0 / 2.5 / 1.0; total 10. |
| Four of five families | Implemented in unified MTF consensus; every counted family requires at least two intraday timeframe confirmations. |
| 5m + 15m + 30m agreement | Enforced; mandatory data coverage is {5, 15, 30}; disagreement/missing coverage fails closed. |
| 1h or 4h support | Enforced; 2h alone does not satisfy this gate. |
| Two consecutive closed 5m candles | Implemented with distinct contiguous timestamps and persisted confirmation state. |
| Opposing CHoCH veto | 30m/1h/2h/4h individually veto; both 5m and 15m together veto; 1m/1d are context only. |
| Missing/stale required data | Invalid snapshots are excluded; mandatory coverage and validated 5m execution reference fail closed. |
| Structural Entry and SL | Entry uses S/R or Fibonacci; SL must use a confirmed structural invalidation pivot with ATR/noise buffer. No structural pivot means NO TRADE; ATR-only SL is rejected. |
| Three structural TPs | Requires three distinct ordered S/R, swing or Fibonacci extension levels; no synthetic ATR/R-multiple targets. |
| TP minimum movement | 0.30% / 0.50% / 1.00%, rechecked after conservative tick rounding. |
| Costs and TP2 Net R/R | Taker fees, two-sided slippage and funding estimate included; TP2 Net R/R >= 1.50. Funding absence/invalidity blocks a new scenario. |
| Profit protection | Activates after approx. +2% favorable underlying move; records favorable price and peak net PnL; material giveback plus fresh technical threat required; alert-only. |
| Multiple positions on same symbol/side | Unique position IDs, separate monitoring state and per-position controls; no same-symbol registration restriction. |
| Telegram lifecycle | `ОТСЛЕЖИВАТЬ СИГНАЛ` -> manual fill -> `ОТКРЫЛ СДЕЛКУ` -> actual fill price -> position monitoring. |
| Concise Telegram signal | Shows symbol, side, Entry, SL, TP1-3, family count, directional confluence and 5m/15m/30m confirmation. |
| Supplemental feeds | Order Book, OI, funding, news, blockchain and whales are context only. Order Book's legacy-score equivalence remains pending the user's reference implementation. |
| Manual execution boundary | No private Bybit account access, wallet access, sizing, leverage recommendation or order execution. |
| Telegram live identity | **PASS** in Codespaces apply run `49418771115` for `@KRYPTOMAN_AI_bot` and configured private destination. |
| Supabase live connection/schema | **NOT VERIFIED.** IPv4 Session Pooler is reached, but PostgreSQL rejects authentication for effective user `postgres`; correct project-specific pooler username/password must be verified. Schema/migration status remains unknown. |
| Offline regression suite | **PASS** after strict-stop correction: **208 passed, 10 skipped** on revision `9619c7b65f675e3acc1a2f0374ea5daba7b9e4ea`. |
| Codespaces source apply | **SYNCED** at run `49418771115`: 51 tracked files copied/updated, 0 stale files removed, dependencies checked, Python compilation passed and 208 tests passed. Workflow conclusion is failure only at the final Supabase authentication check. |
| Historical signal quality / 24-7 soak | **NOT VERIFIED.** Required before production readiness. |

## Release decision

The source is synchronized to Codespaces and offline regression checks pass with 208 passed and 10 skipped. KRYPTOMAN is **not production-certified**: Supabase authentication/schema, historical/backtest quality, live Telegram delivery after credential changes and sustained 24/7 runtime remain open gates.