# KRYPTONITE AI 3.2.36 — specification compliance matrix

| Requirement | Status | Notes |
|---|---|---|
| Dynamic Bybit USDT perpetual universe | Implemented | Up to 10 eligible symbols |
| Eight configured frames | Implemented | 1m/5m/15m/30m/1h/2h/4h/1d |
| 1m early event detection | Implemented | Dedicated Telegram warning; explicitly not entry permission |
| Unified per-symbol scenario | Implemented | One coherent scenario across frames |
| Five independent evidence families | Mandatory gate | At least 4/5 aligned; each family confirms on at least two intraday timeframes |
| Intraday confirmation | Mandatory gate | 5m/15m/30m agreement, plus 1h or 4h support; two contiguous closed 5m candles |
| Structure and data integrity | Mandatory gates | Opposing CHoCH on 30m/1h/2h/4h or both 5m/15m blocks; freshness and risk geometry |
| Take-profit floors | Mandatory gate | TP1 >= 0.30%, TP2 >= 0.50%, TP3 >= 1.00%; structural, net-profitable, tick-rounded |
| Net reward/risk >= 1.50 | Mandatory gate | TP2 net R/R after fees/slippage/funding |
| Orderbook secondary | Implemented | Cannot originate technical direction |
| CVD / Volume Delta | Implemented | One participation family; 5m only |
| Volume Profile | Context only | OHLCV typical-price approximation, not trade VPVR |
| Keltner | Implemented | Existing volatility/location family |
| Liquidity sweep / failed breakout | Implemented | Existing market-structure family |
| Sideways/no-trade suppression | Implemented | No forced trade in a confirmed range |
| Automatic order execution | Not implemented | User retains all trade control |
| Confirmed-position monitoring | Implemented | Explicit confirmation and actual fill price required |
| Opposite scenario while position exists | Implemented | User is told to close old position manually |
| Compact Telegram delivery | Implemented | Routine PnL and developing-warning noise suppressed |
| Telegram live soak | Pending observation | Offline tests do not certify live delivery |
| Long-duration stability soak | Pending observation | Must be observed after user launch |


## NEWS performance diagnostics 4.1.3
NEWS 4.1.3 applies bounded Stack Exchange collection, Google News consent circuit-breaking/caching, and background refresh in MAIN. The patch targets the causes observed in the live 507.30s cycle without weakening the 50% full-text quality gate or reclassifying snippets; live improvement remains unverified until the next runtime cycle.

## Historical MAIN 3.2.35 — structural target horizon correction
The former 8x-ATR maximum distance could make the mandatory TP floors unreachable in low-volatility markets (ATR%=0.03% limited targets to 0.24%, below the former TP1>0.50% floor). MAIN searches confirmed opposing S/R pivots, swing pivots and typed Fibonacci extensions within max(8x ATR, 2% of entry); the 2% minimum search window prevents low-ATR truncation while retaining a bounded structural horizon. Structural-only targets must still pass positive net reward after fees/slippage/funding, TP1>=0.30%, TP2>=0.50%, TP3>=1.00%, TP2 net R/R>=1.50, tick-rounded revalidation, and late-entry/invalidation checks. The 4/5 MTF and Net R/R quality gates were not relaxed; no synthetic ATR target was added. The TP minimums were changed only by the explicit user policy update. A low-volatility regression test covers the failure mode.
