# KRYPTOMAN — NEWS / EXTERNAL CONTEXT DIAGNOSTICS
Date: 01.01.2027

## Trading policy
Main working frames are 1h → 30m → 15m → 5m. Optional contextual frames are 4h and 2h only; they may enrich regime/structure confidence but cannot gate a qualified signal by absence, neutrality or direction-only disagreement. 1m and 2m are fully excluded from trading logic.

## Data handling
- News, blockchain, derivatives, funding, open interest, long/short ratio and whale data are optional contextual sources.
- Unavailable, stale, partial, rate-limited, forbidden or malformed data must be reported honestly and treated as neutral context; do not fabricate confirmation.
- Keep HTTP timeout/retry and source validation bounded. External-source failures must not crash the core MTF pipeline or silently lower quality gates.
- Known funding may enter cost/risk estimates; unknown funding remains explicitly unavailable.

## Signal flow
MAIN remains the only decision engine. It calculates a prospective Entry Zone before price touch using validated main-frame S/R and confirmed 5m+ swings, then applies existing structure, data, quality, risk and Net R/R gates. Telegram receives final actionable LONG/SHORT. A separate informational ENTRY_APPROACH notice may be sent only for an already approved scenario; it cannot delay or gate the trade signal. No news/developing or internal diagnostic notifications.
