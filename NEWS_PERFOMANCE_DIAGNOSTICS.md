# KRYPTOMAN — NEWS / EXTERNAL CONTEXT DIAGNOSTICS
Date: 20.12.2026

## Trading policy
The only active trading frames are 4h → 2h → 1h → 30m → 15m → 5m. 1m/2m are fully excluded from any trading decision. News and external context cannot substitute for validated MTF structure or set trade direction by themselves.

## Data handling
- News, blockchain, derivatives, funding, open interest, long/short ratio and whale data are optional contextual sources.
- Unavailable, stale, partial, rate-limited, forbidden or malformed data must be reported honestly and treated as neutral context; do not fabricate confirmation.
- Keep HTTP timeout/retry and source validation bounded. External-source failures must not crash the core MTF pipeline or silently lower quality gates.
- Known funding may enter cost/risk estimates; unknown funding remains explicitly unavailable.

## Signal flow
MAIN remains the only decision engine. It creates a prospective Entry Zone from six-frame validated S/R and confirmed 5m+ swings, then applies existing structure, data, risk and Net R/R gates. Telegram receives only final actionable LONG/SHORT; no news/developing/zone/intermediate notifications.
