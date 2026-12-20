# KRYPTOMAN AI — PREDICTIVE ENTRY ZONE POLICY
Date: 20 December 2026

## Authoritative flow
APPROVED SENIOR-FIRST MTF DIRECTION → MTF STRUCTURAL ENTRY ZONE → LIVE SCENARIO / FRESHNESS / INVALIDATION MONITOR → EXISTING FINAL APPROVAL GATES → FINAL LONG/SHORT TELEGRAM CARD

## Direction
Main direction uses existing senior-first MTF: 4h → 2h → 1h → 30m → 15m → 5m. Existing 5m/15m family consensus, higher-timeframe support, structural conflicts, freshness, data validation and risk gates stay unchanged. 1m and 2m do not set direction and are not required for scenario creation, entry-zone calculation, or final signal approval. A lone 1m opposite move/developing warning is context only; only existing approved MTF/structural conflict rules can block.

## Entry-zone calculation
LONG searches below price for validated MTF support and confirmed swing-low levels. SHORT searches above price for validated MTF resistance and confirmed swing-high levels. Optional 1m swing/liquidity can refine the zone. Fibonacci is confluence only. ATR defines volatility-aware proximity, zone width and noise buffer, but cannot create standalone entry, stop or target. The zone must be fresh, technically grounded, not passed, and cancelled on genuine structural invalidation.

## Signal release
The approved MTF structural scenario and its own entry zone are primary. A separate 1m/2m forecast or local rejection/breakout sequence is optional and cannot revoke approved LONG/SHORT. Keep final checks for fresh ticker, current MTF, family votes, structural conflicts, scenario approval, entry/SL/TP geometry, TP1 not already reached, realistic zone distance, costs and minimum Net R/R. Telegram sends final LONG/SHORT only. User opens manually; no execution, sizing or leverage control.

## Regression requirements
- LONG support and SHORT resistance create entry candidates without 1m counter-impulse.
- Missing/unconfirmed 1m timing does not mutate final MTF approval.
- Lone opposing 1m developing warning is context, not veto.
- MTF structural conflicts, stale data, invalid structure, missing SL/TP, bad geometry and inadequate Net R/R still block.
- Internal scanner events never reach Telegram.
- Codespaces sync, compile, full offline regression and final Telegram queue/delivery checks pass before restart.

## Known audit items not automatically solved
Approximate OHLCV Volume Profile vs true volume-at-price; unavailable Trade Flow/CVD; News 403/404/429/timeouts; disabled Blockchain/on-chain context; 78 timeframe analyses vs 80 potential sets; 76–82 second full scan vs actual entry-zone refresh rate; Telegram queue/delivery verification after approval resumes; distant indicator/profile values requiring symbol/timeframe/window/formula validation. See implementation audit status document. No profitability claim.
