# KRYPTOMAN — 14 December MTF, entry and target policy

## Mandatory MTF gate
- 5m, 15m and 30m must agree directionally.
- At least 1h or 4h must support the candidate; 2h alone is not sufficient.
- At least 4/5 independent technical families must align to the same side, with each counted family confirmed on at least two intraday frames.
- Two distinct, contiguous, completed 5m candles must confirm the same direction.
- Opposing CHoCH on any of 30m/1h/2h/4h blocks a new scenario. Opposing CHoCH on both 5m and 15m also blocks.
- 1m is timing-only; 1d is context-only. Missing/stale data is excluded and missing mandatory coverage fails closed.

## Entry and stop
- Entry requires a confirmed Support/Resistance or Fibonacci location; do not use a raw price/ATR placeholder as an approved entry.
- SL is structural and must include invalidation, swing structure, ATR/noise buffer and liquidity context.

## Take-profit geometry
- TP1 minimum underlying-price move: 0.30%.
- TP2 minimum underlying-price move: 0.50%.
- TP3 minimum underlying-price move: 1.00%.
- All targets must be real opposing structural levels: Support/Resistance, swing pivots or Fibonacci extensions. No synthetic ATR/R-multiple targets.
- Include taker fees, slippage and current funding. No fresh funding rate means NO TRADE.
- TP2 Net R/R must be >= 1.50 after costs.
- Recheck all target distances and ordering after exchange tick-size rounding.
- If entry, SL or any of the three structural targets is unavailable/invalid, return NO TRADE.
