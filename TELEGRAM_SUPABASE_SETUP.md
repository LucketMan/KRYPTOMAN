# KRYPTOMAN — TELEGRAM / SUPABASE INTEGRATION
Date: 20.12.2026

## Telegram output policy
User-facing scanner Telegram is final actionable LONG or SHORT only. Required card: symbol, direction, Entry Zone, entry reference, structural SL, TP1/TP2/TP3, short MTF/structure rationale, key levels and expected scenario path.

Do not send NO TRADE, WATCH, DEVELOPING, EARLY MOVEMENT, weak/conflicting setups, zone approach/touch, minute warnings, forecast progress or internal diagnostics. Keep deduplication, stale scenario, direction conflict and fresh final-gate protections.

## Manual trading boundary
KRYPTOMAN does not place exchange orders, access wallet/private account data, set leverage or position size, or open/close trades automatically. User manually decides and opens trades. Position tracking starts only after user confirmation.

## Supabase
Supabase stores only configured project memory/runtime metadata. Connection checks must not expose secrets. Keep credentials in protected environment/secret storage, never commit live tokens, passwords or private IDs. Validate connection and schema separately from market analysis.

## Timeframe policy
Main working frames are 1h → 30m → 15m → 5m; 4h/2h are optional context only and cannot gate release. 1m and 2m are fully excluded, not optional refinement. No minute data, aggregation, confirmation, retest, delay, cancellation or scenario state may influence Telegram release.
