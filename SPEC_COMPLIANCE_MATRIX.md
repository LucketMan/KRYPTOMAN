# KRYPTOMAN — 14 December master-spec compliance matrix

| Requirement | Implementation / verification |
|---|---|
| Dynamic top-10 Bybit USDT perpetual universe | Implemented: turnover, spread, executable top-of-book depth, OI notional and activity ranking; no fixed-list fallback |
| Eight configured timeframes | Implemented: 1m, 5m, 15m, 30m, 1h, 2h, 4h, 1d |
| 1m timing / 1d context only | Implemented in shared MTF weights and reporting |
| Five independent technical families | Implemented in `decisions.py`; family caps 2.5 / 2.0 / 2.0 / 2.5 / 1.0, total 10 |
| Four of five families | Implemented: same-side family requirement, cross-timeframe family evidence |
| Two intraday frames per counted family | Implemented in shared MTF aggregation |
| 5m + 15m + 30m directional agreement | Enforced; mandatory coverage is {5,15,30} |
| 1h or 4h directional support | Enforced; 2h alone does not satisfy this gate |
| Two consecutive closed 5m candles | Implemented with distinct contiguous candle timestamps and persisted confirmation state |
| Opposing CHoCH veto | 30m/1h/2h/4h individually veto; both 5m and 15m together veto; 1m/1d are context only |
| Stale/missing data | Invalid/stale snapshots excluded; missing mandatory coverage fails closed |
| Structural entry, SL and three TPs | Structural entry required; structural SL/targets; no synthetic targets |
| Costs and TP floors | Fees/slippage/funding included; TP1 0.30%, TP2 0.50%, TP3 1.00% rechecked after tick rounding; TP2 Net R/R >=1.50 |
| Profit protection | Activates after approx. +2% favorable price move; records maximum favorable price; alerts only after material net giveback plus independent technical threat |
| Multiple positions on same symbol | Registration and scenario suppression guards removed; unique position IDs and per-position monitoring retained |
| Telegram two-step flow | Signal card -> ОТСЛЕЖИВАТЬ СИГНАЛ -> ОТКРЫЛ СДЕЛКУ -> actual fill price |
| Telegram concise card | Updated to show symbol, side, Entry, SL, TP1-3, family count, confluence, 5m+15m+30m confirmation and Net R/R |
| Entry lifecycle notifications | ENTRY_APPROACH / ENTRY_CONDITION_CONFIRMED / ENTRY_MISSED / SCENARIO_EXPIRED reduced to short actionable notices |
| Order Book | Collector enabled as optional context; fresh validated depth imbalance feeds bounded RISK context only. No directional vote. Legacy-score equivalence still awaits the user's reference example |
| News / blockchain / whales | Supplemental context; not standalone trade gates |
| Manual execution only | No private Bybit account access, sizing, leverage recommendation or order execution |
| Telegram live identity | Previously verified: @KRYPTOMAN_AI_bot and configured private chat |
| Supabase live connection/schema | NOT VERIFIED: Session Pooler reachable over IPv4; PostgreSQL rejected authentication for effective user `postgres`; schema check pending |
| Offline regression suite | **PASS** on adaptation branch: Python compile successful; 201 passed, 10 skipped |
| Codespaces source apply | Pending self-hosted Codespaces Runner workflow; do not assume working directory is synchronized until apply job succeeds |
| Historical signal-quality/backtest and 24/7 soak | Not yet verified; required before production readiness |
