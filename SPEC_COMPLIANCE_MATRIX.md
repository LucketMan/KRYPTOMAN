# KRYPTOMAN — 14 December 2026 master-spec compliance matrix

Controlling source: [MASTER_TRADING_SPEC.md](MASTER_TRADING_SPEC.md). The plain-text equivalent is [MASTER_TRADING_SPEC.txt](MASTER_TRADING_SPEC.txt).

| Requirement | Implementation / verification |
|---|---|
| Dynamic top-10 Bybit USDT perpetual universe | Implemented: turnover, spread, executable depth, OI notional and activity ranking; no fixed-list fallback. |
| Eight configured timeframes | Implemented: 1m, 5m, 15m, 30m, 1h, 2h, 4h, 1d. |
| 1m timing / 1d context only | Implemented as veto-only. Qualified opposite 1m events reject the unified candidate before final validation, are checked again before Telegram enqueue, and cancel already-sent unentered conflicting cards. A manual fill already opened remains monitorable with an explicit warning. |
| TP monitor anti-false-hit arming | Implemented: each target must be armed by a fresh Last Price on its unhit side and crossed on a later quote; a first quote already beyond TP cannot emit a hit. |
| Post-entry reversal candle timing | Implemented: 5m/15m candles must have opened at or after the actual fill; candles that began before the fill are excluded. |
| Reversal state snapshot gating | Implemented: EARLY/DEVELOPING/CONFIRMED/CANCELLED transitions require a new closed 5m/15m primary snapshot; 1m-only updates cannot advance or clear state. |
| Five independent technical families | Implemented in `decisions.py`; caps 2.5 / 2.0 / 2.0 / 2.5 / 1.0; total 10. |
| Four of five families | Implemented in unified MTF consensus; every counted family requires at least two intraday timeframe confirmations. |
| 5m + 15m + 30m agreement | Enforced; mandatory data coverage and agreement fail closed. |
| 1h or 4h support | Enforced; 2h alone does not satisfy this gate. |
| Two consecutive closed 5m candles | Implemented with distinct contiguous timestamps and persisted confirmation state. |
| Opposing CHoCH veto | 30m/1h/2h/4h individually veto; both 5m and 15m together veto; 1m/1d are context only. |
| Missing/stale required data | Invalid snapshots are excluded; mandatory coverage and validated 5m execution reference fail closed. |
| Structural Entry and SL | Entry uses S/R or Fibonacci; SL must use a confirmed structural invalidation pivot with ATR/noise buffer. No structural pivot means NO TRADE; ATR-only SL is rejected. |
| Three structural TPs | Requires three distinct ordered S/R, swing or Fibonacci extension levels; no synthetic ATR/R-multiple targets. |
| TP minimum movement | 0.30% / 0.50% / 1.00%, rechecked after conservative tick rounding. |
| Costs and TP2 Net R/R | Taker fees, two-sided slippage and funding estimate included; TP2 Net R/R >= 1.50. Funding absence/invalidity blocks a new scenario. |
| Profit protection | Activates after approx. +2% favorable underlying move; records favorable price and peak net PnL; material giveback plus fresh technical threat required; alert-only. |
| One open position per symbol | **PASS** — confirmed OPEN position symbols are excluded from the entry scanner; same-symbol LONG and SHORT alerts and second registrations are suppressed until user-confirmed close. Position monitoring and reversal-risk alerts continue. |
| Telegram lifecycle | `ОТСЛЕЖИВАТЬ СИГНАЛ` -> manual fill -> `ОТКРЫЛ СДЕЛКУ` -> actual fill price -> position monitoring. |
| Concise Telegram signal | Shows symbol, side, Entry, SL, TP1-3, family count, directional confluence and 5m/15m/30m confirmation. |
| Supplemental feeds | Order Book, OI, funding, news, blockchain and whales are context only. Legacy Order Book score equivalence remains pending the user's reference implementation. |
| Manual execution boundary | No private Bybit account access, wallet access, sizing, leverage recommendation or order execution. |
| Telegram live identity | Previously **PASS** for `@KRYPTOMAN_AI_bot` and configured private destination. Recheck after any Telegram credential change. |
| Supabase live connection/schema | Earlier **PASS** in run `49541564427`; latest workflow `49783858756` did not connect because `KRYPTOMAN_SUPABASE_DB_URL` was not set in the Actions environment. Recheck the repository Actions secret. |
| Offline regression suite | **PASS** on the merged Codespaces source branch `port/kryptoman-full-source`: 252 passed, 10 skipped; Python compilation passed (run `49783858722`). |
| Codespaces source apply | Repair merged into `port/kryptoman-full-source` via PR #11 at `2a5d1560`; the running workspace still must pull the merge and restart MAIN. The last snapshot confirms the prior runtime was stale. |
| Historical signal quality / 24-7 soak | **NOT VERIFIED.** Required before production readiness. |

## Release decision

TP and reversal safeguards are merged into the Codespaces source branch `port/kryptoman-full-source` via PR #11. The running Codespace still must pull the merge and restart MAIN; live Telegram/Bybit incident replay remains pending. Earlier Codespaces and Supabase checks refer to a previous revision. Historical/backtest quality, live TP/reversal event verification and sustained 24/7 runtime remain unverified. KRYPTOMAN is **not production-certified**.
