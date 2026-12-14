# KRYPTOMAN — signal policy and safety rules

1. **Market universe:** up to 10 eligible Bybit USDT linear perpetual contracts, selected from public market data.
2. **Timeframes:** 1m, 5m, 15m, 30m, 1h, 2h, 4h and 1d. 1m is timing/early-warning only; 1d is context-only.
3. **Unified scenario:** at most one coherent combined scenario per symbol. No independent contradictory per-timeframe trade cards.
4. **Evidence:** at least four of five independent technical evidence families must align. Correlated indicators are grouped and must not count as separate votes.
5. **Confirmation:** 5m/15m/30m direction agreement is mandatory; at least 1h or 4h must support the direction. The configured temporal confirmation and opposing-structure vetoes remain mandatory.
6. **Risk geometry:** structural stop and targets only; net reward/risk >= 1.50 after costs. TP floors are TP1 >= 0.30%, TP2 >= 0.50%, TP3 >= 1.00%, rechecked after tick rounding. Missing structure means NO TRADE.
7. **Order book:** disabled in the active KRYPTOMAN runtime by user choice; no WebSocket collector is started and no order-book data is used for signal decisions.
8. **External context:** news, funding, open interest, blockchain and whale activity are supporting context; unavailable sources are not fabricated or made mandatory.
9. **Position lifecycle:** signal or entry-zone touch does not create a position. Only explicit user confirmation with actual fill price starts monitoring.
10. **Execution:** no private Bybit account access and no automatic order placement, modification or closure. User manually opens and closes trades.
11. **Telegram:** private owner chat only; callbacks and commands are authorized against the configured private chat and user.
12. **Memory:** local SQLite is durable source; Supabase sync is queued/retryable and must target the dedicated KRYPTOMAN project.
