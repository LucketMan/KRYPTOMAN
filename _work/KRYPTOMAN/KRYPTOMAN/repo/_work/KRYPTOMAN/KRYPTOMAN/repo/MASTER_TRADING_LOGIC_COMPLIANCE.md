# KRYPTONITE AI — master trading logic compliance (3.2.36)

1. 1m early detection: monitor momentum shifts, micro-reversals, volume/impulse spikes, local breakouts/failures, liquidity sweeps and BOS/CHoCH/MSS changes without waiting for a 5m/15m close. An early warning is not permission to enter.
2. Timeframe roles: 1m timing-only; 5m main entry; 15m impulse confirmation; 30m mandatory structure; 1h or 4h must support direction; 2h adds context; 1d is context-only and never votes/vetoes. Existing settings are preserved.
3. Direction and impulse: RSI, EMA20/50/200, MACD, ADX and Supertrend are grouped into capped direction/momentum families; no indicator is an independent trade by itself.
4. Volatility/location: ATR, Bollinger, VWAP, Fibonacci location and Keltner context are grouped; correlated measures are not double-counted.
5. Participation: candle volume and Bybit public aggressor trade flow are one participation family. CVD and Volume Delta are two views of the same tape and never separate votes. Trade flow is attached only to 5m.
6. Market structure: confirmed swings, support/resistance, BOS/CHoCH/MSS and liquidity sweep/failed breakout share one structure family.
7. Approval: at least 4/5 independent families must align, each on at least two intraday frames; 5m/15m/30m agree; 1h or 4h supports; two contiguous closed 5m candles confirm. Opposing CHoCH on 30m/1h/2h/4h or both 5m/15m blocks.
8. Orderbook/context: orderbook is secondary only; stale or unsynchronized data cannot create/reverse technical direction. News, blockchain, whales, funding and OI are supporting context.
9. Sideways: no forced scenario in a range; re-evaluate after a meaningful range exit.
10. Execution/monitoring: no exchange orders are placed. A signal or entry-zone touch does not create a position. Only user confirmation with actual fill price starts monitoring. Opposite confirmed scenarios remain visible and instruct the user to close the previous position manually.
11. Take profit: TP1 >= 0.30%; TP2 >= 0.50%; TP3 >= 1.00%; real structural targets only; positive net reward after costs; TP2 net R/R >= 1.50; recheck after tick rounding or NO TRADE.
12. Telegram: compact actionable cards; routine PnL noise stays out of Telegram; 1m early warnings use a separate dedicated Telegram card and are not entry permission; diagnostics remain in logs. No automated close or reversal.


## NEWS performance diagnostics 4.1.3
NEWS 4.1.3 applies bounded Stack Exchange collection, Google News consent circuit-breaking/caching, and background refresh in MAIN. The patch targets the causes observed in the live 507.30s cycle without weakening the 50% full-text quality gate or reclassifying snippets; live improvement remains unverified until the next runtime cycle.

## Historical MAIN 3.2.35 — structural target horizon correction
The former 8x-ATR maximum distance could make the mandatory TP floors unreachable in low-volatility markets (ATR%=0.03% limited targets to 0.24%, below the former TP1>0.50% floor). MAIN searches confirmed opposing S/R pivots, swing pivots and typed Fibonacci extensions within max(8x ATR, 2% of entry); the 2% minimum search window prevents low-ATR truncation while retaining a bounded structural horizon. Structural-only targets must still pass positive net reward after fees/slippage/funding, TP1>=0.30%, TP2>=0.50%, TP3>=1.00%, TP2 net R/R>=1.50, tick-rounded revalidation, and late-entry/invalidation checks. The 4/5 MTF and Net R/R quality gates were not relaxed; no synthetic ATR target was added. The TP minimums were changed only by the explicit user policy update. A low-volatility regression test covers the failure mode.
