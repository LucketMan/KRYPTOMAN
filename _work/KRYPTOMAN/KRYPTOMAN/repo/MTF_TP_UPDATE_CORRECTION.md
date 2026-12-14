# KRYPTONITE AI — MTF and take-profit policy correction

Date: 13 December 2026. Historical base: MAIN 3.2.35 and DECISIONS schema 4.1.5. The superseding TP floors are documented below for MAIN 3.2.36.

## Signal quality
- At least four of five independent technical evidence families must support the same direction. Three of five is insufficient.
- Each family must confirm on at least two intraday timeframes.
- 5m, 15m and 30m must agree directionally.
- At least 1h or 4h must support the candidate; 2h is additional context.
- Opposing CHoCH on 30m, 1h, 2h or 4h blocks a new scenario. Opposing CHoCH on both 5m and 15m also blocks.
- 1m is timing-only. 1d is context-only and cannot vote or veto.
- Existing two contiguous closed 5m candle temporal confirmation is preserved.

## Historical take-profit floors (superseded below)
- TP1 strictly greater than 0.50% from entry; exactly 0.50% was rejected.
- TP2 at least 0.80%.
- TP3 at least 1.30%.
- Percentages are measured from planned entry, not leverage or margin.
- Targets must be actual structural objectives, not synthetic ATR/R-multiple levels.
- All three targets must retain positive net reward after round-trip fees, slippage and funding; TP2 must also satisfy net R/R >= 1.50.
- Floors are rechecked after exchange tick-size rounding; if any target fails, the result is NO TRADE.

No win-rate improvement is claimed without historical backtesting. The agent remains analytical only; the user manually executes trades.

## Historical MAIN 3.2.35 — structural target horizon correction
The former 8x-ATR maximum distance could make the mandatory TP floors unreachable in low-volatility markets (ATR%=0.03% limited targets to 0.24%, below the former TP1>0.50% floor). MAIN searches confirmed opposing S/R pivots, swing pivots and typed Fibonacci extensions within max(8x ATR, 2% of entry); the 2% minimum search window prevents low-ATR truncation while retaining a bounded structural horizon. Structural-only targets must still pass positive net reward after fees/slippage/funding, TP1>=0.30%, TP2>=0.50%, TP3>=1.00%, TP2 net R/R>=1.50, tick-rounded revalidation, and late-entry/invalidation checks. The 4/5 MTF and Net R/R quality gates were not relaxed; no synthetic ATR target was added. The TP minimums were changed only by the explicit user policy update. A low-volatility regression test covers the failure mode.


## Superseding TP policy update — 13 Dec 2026

This section supersedes the earlier numeric floors above: TP1 >= 0.30%, TP2 >= 0.50%, TP3 >= 1.00%. These are underlying-price moves from planned entry, not leveraged ROI. The existing structural-level-only rule, positive net reward after fees/slippage/funding, TP2 Net R/R >= 1.50, conservative tick rounding/revalidation, late-entry rejection and NO TRADE on any failed gate remain mandatory.