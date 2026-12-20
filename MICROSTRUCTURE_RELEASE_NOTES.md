# KRYPTOMAN — MICROSTRUCTURE MODULE NOTES
Date: 20.12.2026
Status: contextual analytics only

## Active trading timeframe policy
Main working frames: 1h, 30m, 15m, 5m. Optional context: 4h/2h only, not signal gates. 1m and 2m are completely excluded from active trading logic, including context/refinement, candle aggregation, counter-impulse, Entry Zone confluence/width, confirmation, risk, invalidation and signal lifecycle.

## Scope
Order book, trade flow, volume participation, liquidity and microstructure indicators may be used only when collected on/derived from supported main frames and validated by existing data contracts. They remain context and cannot alone set LONG/SHORT direction, create a zone, bypass MTF/structure gates or fabricate a target. Missing/stale/unavailable data must remain neutral or be rejected by the existing validator; do not synthesize values.

## Entry and risk
MAIN calculates the prospective structural Entry Zone from validated main-frame S/R and confirmed 5m+ swings before price touch. Main MTF ATR is zone-width context only. Minute ATR, minute swings and minute liquidity sweeps are not accepted as candidates or confluence. SL/TP are structure-based and subject to existing cost, Net R/R and risk gates.

## Compatibility
Old minute impulse and 1m-to-2m aggregation helpers are disabled compatibility stubs only. No active runtime scan or signal gate may call them.
